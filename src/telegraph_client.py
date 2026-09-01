"""Telegraph client for CertSentinel — Track 3 consume + direct miner fallback."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, Optional

import httpx


DEFAULT_MINER_BASE_URL = os.getenv(
    "MINER_BASE_URL",
    "https://telegraph-miner-node.onrender.com",
)
DEFAULT_ENGINE_URL = os.getenv(
    "TELEGRAPH_ENGINE_URL",
    "https://devnode.telegraphprotocol.com",
)
# engine_first | engine_only | direct
DEFAULT_CONSUME_MODE = os.getenv("TELEGRAPH_CONSUME_MODE", "engine_first")
DEFAULT_MINER_ID = os.getenv("TELEGRAPH_MINER_ID", "")
DEFAULT_PAYMENT_HEADER = os.getenv("TELEGRAPH_PAYMENT_HEADER", "")


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    text = text.strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def _message_text(payload: Dict[str, Any]) -> str:
    out = payload.get("output")
    if isinstance(out, str) and out.strip():
        return out.strip()
    result = payload.get("result")
    if isinstance(result, str) and result.strip():
        return result.strip()
    if isinstance(result, dict):
        for key in ("output", "answer", "text", "content"):
            val = result.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        choices = result.get("choices")
        if isinstance(choices, list) and choices:
            msg = choices[0].get("message") if isinstance(choices[0], dict) else None
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"].strip()
    choices = payload.get("choices") or []
    if choices:
        msg = choices[0].get("message") or {}
        content = msg.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
    return ""


def _diagnosis_prompt(telemetry: Dict[str, Any]) -> str:
    return (
        "You are an expert PKI/mTLS SRE. Analyze this TLS probe telemetry and reply "
        "with ONLY a JSON object (no markdown fences) using keys: "
        "root_cause (string), recommended_action (string), confidence (0-1 number), "
        "gitops_patch (string unified-diff hint or empty). "
        f"Telemetry:\n{json.dumps(telemetry, indent=2, default=str)}"
    )


class TelegraphClient:
    """Prefer Engine /ask consume path; fall back to live miner HTTPS."""

    def __init__(
        self,
        miner_base_url: Optional[str] = None,
        *,
        engine_url: Optional[str] = None,
        consume_mode: Optional[str] = None,
        miner_id: Optional[str] = None,
        payment_header: Optional[str] = None,
        timeout: float = 90.0,
    ):
        self.miner_base_url = (miner_base_url or DEFAULT_MINER_BASE_URL).rstrip("/")
        self.engine_url = (engine_url or DEFAULT_ENGINE_URL).rstrip("/")
        self.consume_mode = (consume_mode or DEFAULT_CONSUME_MODE).strip().lower()
        self.miner_id = (miner_id if miner_id is not None else DEFAULT_MINER_ID).strip()
        self.payment_header = (
            payment_header if payment_header is not None else DEFAULT_PAYMENT_HEADER
        ).strip()
        self.endpoint = f"{self.miner_base_url}/v1/chat/completions"
        self.timeout = timeout

    async def _engine_ask(self, query: str) -> Dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.payment_header:
            headers["X-PAYMENT"] = self.payment_header

        started = time.perf_counter()
        auto_url = f"{self.engine_url}/engine/v1/ask"
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            try:
                resp = await client.post(auto_url, json={"query": query}, headers=headers)
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                try:
                    data = resp.json()
                except Exception:
                    data = {"raw": resp.text[:2000]}
                if resp.is_success:
                    text = _message_text(data if isinstance(data, dict) else {})
                    if text:
                        return {
                            "ok": True,
                            "consume_path": "engine_ask",
                            "url": auto_url,
                            "elapsed_ms": elapsed_ms,
                            "text": text,
                            "raw": data,
                            "error": None,
                        }
                if resp.status_code == 402:
                    return {
                        "ok": False,
                        "consume_path": "engine_ask",
                        "url": auto_url,
                        "elapsed_ms": elapsed_ms,
                        "text": "",
                        "raw": data,
                        "error": "engine_ask_payment_required_402",
                    }
                auto_err = f"HTTP {resp.status_code}"
            except Exception as exc:  # noqa: BLE001
                auto_err = str(exc)
                elapsed_ms = int((time.perf_counter() - started) * 1000)

            if not self.miner_id:
                return {
                    "ok": False,
                    "consume_path": "engine_ask",
                    "url": auto_url,
                    "elapsed_ms": elapsed_ms,
                    "text": "",
                    "raw": None,
                    "error": auto_err,
                }

            direct_url = f"{self.engine_url}/engine/v1/ask/{self.miner_id}"
            body = {
                "method": "POST",
                "endpoint": "/v1/chat/completions",
                "payload": {
                    "messages": [{"role": "user", "content": query}],
                    "max_tokens": 1024,
                    "temperature": 0.2,
                },
            }
            try:
                resp = await client.post(direct_url, json=body, headers=headers)
                elapsed_ms = int((time.perf_counter() - started) * 1000)
                try:
                    data = resp.json()
                except Exception:
                    data = {"raw": resp.text[:2000]}
                if resp.is_success:
                    text = _message_text(data if isinstance(data, dict) else {})
                    if text:
                        return {
                            "ok": True,
                            "consume_path": "engine_ask_direct",
                            "url": direct_url,
                            "elapsed_ms": elapsed_ms,
                            "text": text,
                            "raw": data,
                            "error": None,
                        }
                return {
                    "ok": False,
                    "consume_path": "engine_ask_direct",
                    "url": direct_url,
                    "elapsed_ms": elapsed_ms,
                    "text": "",
                    "raw": data,
                    "error": f"auto_failed={auto_err}; direct=HTTP {resp.status_code}",
                }
            except Exception as exc:  # noqa: BLE001
                return {
                    "ok": False,
                    "consume_path": "engine_ask_direct",
                    "url": direct_url,
                    "elapsed_ms": int((time.perf_counter() - started) * 1000),
                    "text": "",
                    "raw": None,
                    "error": f"auto_failed={auto_err}; direct={exc}",
                }

    async def _direct_miner(self, query: str) -> Dict[str, Any]:
        body = {
            "messages": [{"role": "user", "content": query}],
            "temperature": 0.2,
            "max_tokens": 1024,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(self.endpoint, json=body)
                response.raise_for_status()
                data = response.json()
            except Exception as exc:
                try:
                    alt = f"{self.miner_base_url}/chat"
                    response = await client.post(alt, json=body)
                    response.raise_for_status()
                    data = response.json()
                    self.endpoint = alt
                except Exception as exc2:
                    return {
                        "ok": False,
                        "consume_path": "direct_miner",
                        "url": self.endpoint,
                        "text": "",
                        "raw": None,
                        "error": f"{exc}; fallback: {exc2}",
                    }

        text = _message_text(data if isinstance(data, dict) else {})
        return {
            "ok": bool(text),
            "consume_path": "direct_miner",
            "url": self.endpoint,
            "text": text,
            "raw": data,
            "error": None if text else "empty_miner_response",
        }

    async def diagnose_telemetry(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        query = _diagnosis_prompt(telemetry)
        mode = self.consume_mode
        engine_result: Optional[Dict[str, Any]] = None

        if mode in ("engine_first", "engine_only", "engine"):
            engine_result = await self._engine_ask(query)
            if engine_result.get("ok") and engine_result.get("text"):
                return self._pack(engine_result)

        if mode == "engine_only":
            return {
                "status": "ERROR",
                "error": (engine_result or {}).get("error") or "engine_only_failed",
                "consume_path": (engine_result or {}).get("consume_path") or "engine_ask",
                "miner_endpoint": (engine_result or {}).get("url") or self.engine_url,
                "raw_response": "",
                "root_cause": None,
                "recommended_action": None,
                "confidence": 0.0,
                "gitops_patch": "",
            }

        direct = await self._direct_miner(query)
        if direct.get("ok"):
            packed = self._pack(direct)
            if engine_result and not engine_result.get("ok"):
                packed["engine_fallback_from"] = engine_result.get("error")
            return packed

        return {
            "status": "ERROR",
            "error": direct.get("error")
            or (engine_result or {}).get("error")
            or "diagnosis_failed",
            "consume_path": direct.get("consume_path") or "direct_miner",
            "miner_endpoint": direct.get("url") or self.endpoint,
            "raw_response": "",
            "root_cause": None,
            "recommended_action": None,
            "confidence": 0.0,
            "gitops_patch": "",
        }

    def _pack(self, result: Dict[str, Any]) -> Dict[str, Any]:
        raw = result.get("text") or ""
        parsed = _extract_json_object(raw) or {}
        confidence = parsed.get("confidence", 0)
        try:
            confidence_f = float(confidence) if confidence is not None else 0.0
        except (TypeError, ValueError):
            confidence_f = 0.0
        return {
            "status": "SUCCESS",
            "consume_path": result.get("consume_path"),
            "miner_endpoint": result.get("url") or self.endpoint,
            "raw_response": raw,
            "root_cause": parsed.get("root_cause"),
            "recommended_action": parsed.get("recommended_action"),
            "confidence": confidence_f,
            "gitops_patch": parsed.get("gitops_patch") or "",
            "parsed": bool(parsed),
        }
