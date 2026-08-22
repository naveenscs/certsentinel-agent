"""Telegraph miner client for CertSentinel (Track 3 → Track 1 demand)."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, Optional

import httpx


DEFAULT_MINER_BASE_URL = os.getenv(
    "MINER_BASE_URL",
    "https://telegraph-miner-node.onrender.com",
)


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Best-effort parse of a JSON object from miner prose."""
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
    """Prefer Telegraph `output`, then OpenAI-style choices."""
    out = payload.get("output")
    if isinstance(out, str) and out.strip():
        return out.strip()
    choices = payload.get("choices") or []
    if choices:
        msg = choices[0].get("message") or {}
        content = msg.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
    return ""


class TelegraphClient:
    """Dispatch TLS telemetry to a live Telegraph CHAT_COMPLETION miner."""

    def __init__(self, miner_base_url: Optional[str] = None, timeout: float = 90.0):
        base = (miner_base_url or DEFAULT_MINER_BASE_URL).rstrip("/")
        self.miner_base_url = base
        # Prefer OpenAI-compatible path; /chat is a YAML alias on many miners.
        self.endpoint = f"{base}/v1/chat/completions"
        self.timeout = timeout

    async def diagnose_telemetry(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """Send probe telemetry; return structured diagnosis + raw miner text."""
        system_prompt = (
            "You are an expert PKI/mTLS SRE. "
            "Analyze the TLS probe telemetry and reply with ONLY a JSON object "
            "(no markdown fences) using these keys:\n"
            '  "root_cause": string,\n'
            '  "recommended_action": string (concrete steps),\n'
            '  "confidence": number between 0 and 1,\n'
            '  "gitops_patch": string (unified-diff style config hint, or empty).\n'
            "Be accurate and concise. Prefer general certificate/TLS facts."
        )
        user_content = (
            "Analyze this TLS/mTLS telemetry and return the JSON object:\n"
            f"{json.dumps(telemetry, indent=2, default=str)}"
        )
        # Model id is ignored by many Telegraph miners; omit brittle legacy ids.
        body = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.2,
            "max_tokens": 1024,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(self.endpoint, json=body)
                response.raise_for_status()
                data = response.json()
            except Exception as exc:
                # Fallback to /chat alias once
                try:
                    alt = f"{self.miner_base_url}/chat"
                    response = await client.post(alt, json=body)
                    response.raise_for_status()
                    data = response.json()
                    self.endpoint = alt
                except Exception as exc2:
                    return {
                        "status": "ERROR",
                        "error": f"{exc}; fallback: {exc2}",
                        "miner_endpoint": self.endpoint,
                        "raw_response": "",
                        "root_cause": None,
                        "recommended_action": None,
                        "confidence": 0.0,
                        "gitops_patch": "",
                    }

        raw = _message_text(data if isinstance(data, dict) else {})
        parsed = _extract_json_object(raw) or {}
        confidence = parsed.get("confidence", data.get("confidence") if isinstance(data, dict) else 0)
        try:
            confidence_f = float(confidence) if confidence is not None else 0.0
        except (TypeError, ValueError):
            confidence_f = 0.0

        return {
            "status": "SUCCESS",
            "miner_endpoint": self.endpoint,
            "raw_response": raw,
            "root_cause": parsed.get("root_cause"),
            "recommended_action": parsed.get("recommended_action"),
            "confidence": confidence_f,
            "gitops_patch": parsed.get("gitops_patch") or "",
            "parsed": bool(parsed),
        }
