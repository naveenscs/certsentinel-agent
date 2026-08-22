import asyncio
import json
import click
from rich.console import Console

from src.prober import TLSProber
from src.telegraph_client import TelegraphClient
from src.remediator import AutoRemediator

console = Console()


@click.group()
def cli():
    """CertSentinel Agent - Autonomous Zero-Trust PKI & mTLS Lifecycle Agent."""
    pass


@cli.command()
@click.option("--host", required=True, help="Target host address to probe.")
@click.option("--port", default=443, help="TLS/mTLS port.")
@click.option("--miner-url", default="http://localhost:8000", help="Telegraph Miner Base URL.")
@click.option("--auto-fix", is_flag=True, help="Automatically execute remediation if anomalies are found.")
def audit(host: str, port: int, miner_url: str, auto_fix: bool):
    """Probes a target endpoint, diagnoses defects via Telegraph, and optionally auto-fixes."""
    console.print(f"[bold cyan]Starting CertSentinel Audit on {host}:{port}...[/bold cyan]")
    
    # 1. Probe target
    prober = TLSProber(host=host, port=port)
    telemetry = prober.probe_endpoint()
    console.print("[yellow]Telemetry captured:[/yellow]")
    console.print(json.dumps(telemetry, indent=2))

    # 2. Query Telegraph Miner
    console.print(f"\n[cyan]Dispatching telemetry to Telegraph Miner at {miner_url}...[/cyan]")
    client = TelegraphClient(miner_base_url=miner_url)
    diagnosis = asyncio.run(client.diagnose_telemetry(telemetry))

    # 3. Remediate if requested
    if auto_fix:
        remediator = AutoRemediator(dry_run=False)
        remediator.execute_remediation(diagnosis)


@cli.command()
@click.option("--type", "failure_type", default="expired_cert", help="Failure scenario type.")
@click.option("--miner-url", default="http://localhost:8000", help="Telegraph Miner Base URL.")
@click.option("--auto-fix", is_flag=True, help="Trigger automatic remediation.")
def simulate_failure(failure_type: str, miner_url: str, auto_fix: bool):
    """Simulates an mTLS/PKI incident scenario for demonstration purposes."""
    console.print(f"[bold magenta]Simulating mTLS Failure Scenario: '{failure_type}'...[/bold magenta]")
    
    mock_telemetry = {
        "target": "payment-gateway.internal:9443",
        "status": "HANDSHAKE_FAILED",
        "handshake_error": "SSL_ERROR_SYSCALL: x509 certificate expired or missing SAN extension",
        "days_until_expiration": -1,
        "cert_info": {
            "subject": "CN=payment-gateway.internal",
            "issuer": "CN=Enterprise Intermediate CA 2",
            "sans": []
        }
    }

    client = TelegraphClient(miner_base_url=miner_url)
    diagnosis = asyncio.run(client.diagnose_telemetry(mock_telemetry))

    if auto_fix:
        remediator = AutoRemediator(dry_run=False)
        remediator.execute_remediation(diagnosis)


@cli.command()
@click.option("--incident-file", required=True, help="Path to incident JSON file.")
@click.option("--miner-url", default="http://localhost:8000", help="Telegraph Miner Base URL.")
def remediate(incident_file: str, miner_url: str):
    """Processes an incident log file and generates remediation patches."""
    with open(incident_file, "r") as f:
        telemetry = json.load(f)

    client = TelegraphClient(miner_base_url=miner_url)
    diagnosis = asyncio.run(client.diagnose_telemetry(telemetry))

    remediator = AutoRemediator(dry_run=False)
    remediator.execute_remediation(diagnosis)


if __name__ == "__main__":
    cli()
