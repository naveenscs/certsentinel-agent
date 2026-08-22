"""Active TLS probe — extracts X.509 fields and handshake status."""

from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone
from typing import Any, Dict, List

from cryptography import x509
from cryptography.hazmat.backends import default_backend


class TLSProber:
    """Probe a TLS endpoint and return certificate telemetry for miner diagnosis."""

    def __init__(self, host: str, port: int = 443, timeout: float = 5.0):
        self.host = host
        self.port = port
        self.timeout = timeout

    def probe_endpoint(self) -> Dict[str, Any]:
        """Return handshake status + leaf certificate summary (verify disabled for audit)."""
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE

        telemetry: Dict[str, Any] = {
            "target": f"{self.host}:{self.port}",
            "status": "UNKNOWN",
            "cert_info": {},
            "handshake_error": None,
            "days_until_expiration": None,
        }

        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
                with context.wrap_socket(sock, server_hostname=self.host) as ssock:
                    der_cert = ssock.getpeercert(binary_form=True)
                    if not der_cert:
                        telemetry["status"] = "NO_CERTIFICATE"
                        return telemetry

                    cert = x509.load_der_x509_certificate(der_cert, default_backend())
                    not_after = (
                        cert.not_valid_after_utc
                        if hasattr(cert, "not_valid_after_utc")
                        else cert.not_valid_after.replace(tzinfo=timezone.utc)
                    )
                    now = datetime.now(timezone.utc)
                    days_remaining = (not_after - now).days

                    sans: List[str] = []
                    try:
                        ext = cert.extensions.get_extension_for_oid(
                            x509.ExtensionOID.SUBJECT_ALTERNATIVE_NAME
                        )
                        sans = list(ext.value.get_values_for_type(x509.DNSName))
                    except Exception:
                        pass

                    telemetry["status"] = "CONNECTED"
                    telemetry["days_until_expiration"] = days_remaining
                    telemetry["cert_info"] = {
                        "subject": cert.subject.rfc4514_string(),
                        "issuer": cert.issuer.rfc4514_string(),
                        "not_after": not_after.isoformat(),
                        "sans": sans,
                        "serial_number": str(cert.serial_number),
                    }
        except Exception as exc:
            telemetry["status"] = "HANDSHAKE_FAILED"
            telemetry["handshake_error"] = str(exc)

        return telemetry
