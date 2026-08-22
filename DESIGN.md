# CertSentinel Agent - Architecture & System Design

## System Overview
CertSentinel is an autonomous Zero-Trust PKI & mTLS Certificate Lifecycle Agent built for Track 3 of the Telegraph Protocol Hackathon. It bridges low-level network telemetry with decentralized AI inference, continuously auditing mTLS/TLS endpoints, diagnosing root-cause certificate anomalies, and executing auto-remediation (cert renewal requests, GitOps patch generation, and proxy config reloads).

---

## Architecture Diagram

+-----------------------------------------------------------------------------------+
|                                 CertSentinel Agent                                |
+-----------------------------------------------------------------------------------+
|                                  |                                 |
v                                  v                                 v
+--------------+                +-------------------+             +-------------------+
|  Subsystem 1 |                |    Subsystem 2    |             |    Subsystem 3    |
| Security &   |                | Telegraph Verified|             | Autonomous        |
| Telemetry    |                | Inference Engine  |             | Remediation       |
| Scanner      |                | (ERC-8183 / HTTP) |             | Executor          |
+--------------+                +-------------------+             +-------------------+

OpenSSL s_client              - Formats telemetry              - ACME / CMPv2 cert

X.509 Chain Parser              into CHAT_COMPLETION             renewal

Envoy/mTLS log reader           payloads                       - GitOps PR generator

Cipher/SAN auditor            - Queries live Telegraph         - Kubernetes secret /
Miners                           Nginx config reloader
+-----------------------------------------------------------------------------------+

## Core Components

1. **Telemetry & Handshake Prober (`src/prober.py`)**
   * Establishes live SSL/TLS socket connections to target endpoints.
   * Parses X.509 certificate attributes (`notAfter`, Subject Alternative Names, Issuer, Serials).
   * Identifies broken chains, expired certificates, and missing SAN extensions.

2. **Telegraph Inference Bridge (`src/telegraph_client.py`)**
   * Formats raw diagnostic transcripts into structured payloads.
   * Calls active Telegraph Miners (`/v1/chat/completions`) using standard `CHAT_COMPLETION` intent.
   * Extracts verified root-cause analysis, confidence scores, and structured fix plans.

3. **Autonomous Remediation Engine (`src/remediator.py`)**
   * Evaluates diagnostic confidence scores against configurable safety thresholds (default `0.80`).
   * Generates GitOps unified diffs for Nginx/Envoy proxy setups.
   * Executes zero-touch cert renewal triggers and updates local deployment manifests.

---

## Data Flow Pipeline
1. **Trigger**: Scheduled CLI daemon or CI/CD workflow invokes `prober.py`.
2. **Scan**: Raw socket inspection captures handshake telemetry or X.509 expiration state.
3. **Inference Request**: `telegraph_client.py` transmits telemetry to the Telegraph Miner network.
4. **Verified Diagnosis**: Telegraph Miner returns a structured JSON payload containing root cause and remediation steps.
5. **Auto-Remediation**: `remediator.py` generates git patches, updates local manifests, and logs actions.
