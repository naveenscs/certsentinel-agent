# CertSentinel Agent 🛡️
> Autonomous Zero-Trust PKI & mTLS Certificate Lifecycle & Incident Response Agent powered by Telegraph Protocol Verified Inference.

CertSentinel bridges low-level network security telemetry with decentralized AI inference. It monitors TLS/mTLS infrastructure, feeds complex cryptographic handshake failures and X.509 chain defects into Telegraph Protocol miners, and executes verifiable auto-remediation actions.

---

## 🌟 Why CertSentinel?

In modern Zero-Trust architectures and microservice meshes, Mutual TLS (mTLS) failures cause severe production outages. Cryptic errors like `X509_V_ERR_UNABLE_TO_GET_ISSUER_CERT_LOCALLY` or unexpected SAN extension mismatches take hours of manual SRE debugging.

CertSentinel automates this entire cycle:
1. **Active Probing**: Direct socket-level TLS/mTLS inspection.
2. **Verifiable Reasoning**: Uses Telegraph Protocol's decentralized inference network for root-cause diagnosis.
3. **Autonomous Remediation**: Generates config patches, re-issues certificates via ACME/EJBCA protocols, and reloads edge proxies.

---

## 🚀 Quickstart & Setup

### Prerequisites
- Python 3.10+
- An active Telegraph Miner base URL (e.g., `https://integrate.telegraphprotocol.com` or local miner on `http://localhost:8000`)

### Installation

```bash
# Clone the repository
git clone [https://github.com/your-username/certsentinel-agent.git](https://github.com/your-username/certsentinel-agent.git)
cd certsentinel-agent

# Set up virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
