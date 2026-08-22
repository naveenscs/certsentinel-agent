import ssl
import socket
from datetime import datetime, timezone
from typing import Dict, Any
from cryptography import x509
from cryptography.hazmat.backends import default_backend


class TLSProber:
    """Probes TLS/mTLS targets and extracts X.509 certificate metrics and handshake telemetry."""

    def __init__(self, host: str, port: int = 443, timeout: float = 5.0):
        self.host = host
        self.port = port
        self.timeout = timeout

    def probe_endpoint(self) -> Dict[str, Any]:
        """Performs socket probe and returns raw certificate telemetry and status."""
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE  # Fetch cert details even if untrusted

        telemetry = {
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
                    
                    # Compute expiration
                    not_after = cert.not_valid_after_utc if hasattr(cert, 'not_valid_after_utc') else cert.not_valid_after.replace(tzinfo=timezone.utc)
                    now = datetime.now(timezone.utc)
                    days_remaining = (not_after - now).days

                    # Extract Subject Alternative Names
                    sans = []
                    try:
                        ext = cert.extensions.get_extension_for_oid(x509.ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
                        sans = ext.value.get_values_for_type(x509.DNSName)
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
        except Exception as e:
            telemetry["status"] = "HANDSHAKE_FAILED"
            telemetry["handshake_error"] = str(e)

        return telemetry
