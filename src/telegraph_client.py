import httpx
from typing import Dict, Any


class TelegraphClient:
    """Client for dispatching security diagnostic prompts to Telegraph Protocol Miners."""

    def __init__(self, miner_base_url: str):
        self.miner_base_url = miner_base_url.rstrip("/")
        self.endpoint = f"{self.miner_base_url}/v1/chat/completions"

    async def diagnose_telemetry(self, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """Sends telemetry to Telegraph Miner and extracts structured diagnosis."""
        system_prompt = (
            "You are an expert PKI/mTLS SRE Security Agent. "
            "Analyze the provided TLS probe telemetry and output a structured JSON response containing:\n"
            "1. 'root_cause': Detailed diagnosis\n"
            "2. 'recommended_action': Specific step-by-step fix\n"
            "3. 'confidence': Float between 0.0 and 1.0\n"
            "4. 'gitops_patch': Suggested configuration patch"
        )

        user_content = f"Analyze this TLS/mTLS telemetry payload:\n{telemetry}"

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.2
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                response = await client.post(self.endpoint, json=payload)
                response.raise_for_status()
                data = response.json()
                
                content = data["choices"][0]["message"]["content"]
                return {
                    "raw_response": content,
                    "miner_endpoint": self.endpoint,
                    "status": "SUCCESS"
                }
            except Exception as e:
                return {
                    "status": "ERROR",
                    "error": str(e),
                    "miner_endpoint": self.endpoint
                }
