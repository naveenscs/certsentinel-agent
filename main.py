"""CertSentinel CLI — TLS probe → Telegraph miner diagnosis → draft GitOps patch."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

import click
from dotenv import load_dotenv
from rich.console import Console

from src.prober import TLSProber
from src.remediator import AutoRemediator
from src.telegraph_client import DEFAULT_MINER_BASE_URL, TelegraphClient

load_dotenv()
console = Console()


def _miner_url(cli_value: str | None) -> str:
    return (cli_value or os.getenv("MINER_BASE_URL") or DEFAULT_MINER_BASE_URL).rstrip("/")


def _print_diagnosis(diagnosis: dict) -> None:
    console.print("\n[bold]Miner diagnosis[/bold]")
    console.print(
        json.dumps(
            {
                "status": diagnosis.get("status"),
                "miner_endpoint": diagnosis.get("miner_endpoint"),
                "parsed": diagnosis.get("parsed"),
                "confidence": diagnosis.get("confidence"),
                "root_cause": diagnosis.get("root_cause"),
                "recommended_action": diagnosis.get("recommended_action"),
                "error": diagnosis.get("error"),
            },
            indent=2,
        )
    )
    raw = diagnosis.get("raw_response") or ""
    if raw:
        console.print("\n[dim]raw_response[/dim]")
        console.print(raw)


@click.group()
def cli():
    """CertSentinel — Zero-Trust TLS/mTLS audit agent using Telegraph miners (Track 3)."""


@cli.command("audit")
@click.option("--host", required=True, help="Target host to probe.")
@click.option("--port", default=443, show_default=True, help="TLS port.")
@click.option(
    "--miner-url",
    default=None,
    help=f"Telegraph miner base URL (default: env MINER_BASE_URL or {DEFAULT_MINER_BASE_URL}).",
)
@click.option("--auto-fix", is_flag=True, help="Write a draft GitOps remediation patch.")
@click.option("--dry-run", is_flag=True, help="With --auto-fix, print plan but do not write patch.")
def audit(host: str, port: int, miner_url: str | None, auto_fix: bool, dry_run: bool):
    """Probe a host, diagnose via Telegraph miner, optionally draft a patch."""
    url = _miner_url(miner_url)
    console.print(f"[bold cyan]CertSentinel audit[/bold cyan] {host}:{port}")
    console.print(f"[dim]miner[/dim] {url}")

    telemetry = TLSProber(host=host, port=port).probe_endpoint()
    console.print("[yellow]Telemetry[/yellow]")
    console.print(json.dumps(telemetry, indent=2, default=str))

    diagnosis = asyncio.run(TelegraphClient(miner_base_url=url).diagnose_telemetry(telemetry))
    _print_diagnosis(diagnosis)

    if auto_fix:
        AutoRemediator(dry_run=dry_run).execute_remediation(diagnosis)


@cli.command("simulate-failure")
@click.option(
    "--type",
    "failure_type",
    default="expired_cert",
    show_default=True,
    type=click.Choice(["expired_cert", "missing_san", "hostname_mismatch"], case_sensitive=False),
    help="Synthetic failure scenario.",
)
@click.option("--miner-url", default=None, help="Telegraph miner base URL.")
@click.option("--auto-fix", is_flag=True, help="Write a draft GitOps remediation patch.")
@click.option("--dry-run", is_flag=True, help="With --auto-fix, do not write patch file.")
def simulate_failure(failure_type: str, miner_url: str | None, auto_fix: bool, dry_run: bool):
    """Run a synthetic incident through the miner (no live probe)."""
    url = _miner_url(miner_url)
    console.print(f"[bold magenta]Simulate failure[/bold magenta] type={failure_type}")
    console.print(f"[dim]miner[/dim] {url}")

    scenarios = {
        "expired_cert": {
            "target": "payment-gateway.internal:9443",
            "status": "HANDSHAKE_FAILED",
            "handshake_error": "certificate has expired",
            "days_until_expiration": -3,
            "cert_info": {
                "subject": "CN=payment-gateway.internal",
                "issuer": "CN=Enterprise Intermediate CA",
                "not_after": "2026-08-01T00:00:00+00:00",
                "sans": ["payment-gateway.internal"],
            },
        },
        "missing_san": {
            "target": "api.mesh.local:8443",
            "status": "CONNECTED",
            "handshake_error": None,
            "days_until_expiration": 40,
            "cert_info": {
                "subject": "CN=api",
                "issuer": "CN=Internal CA",
                "not_after": "2026-12-01T00:00:00+00:00",
                "sans": [],
            },
        },
        "hostname_mismatch": {
            "target": "www.example.com:443",
            "status": "HANDSHAKE_FAILED",
            "handshake_error": "hostname 'www.example.com' doesn't match 'cdn.example.net'",
            "days_until_expiration": 90,
            "cert_info": {
                "subject": "CN=cdn.example.net",
                "issuer": "CN=Public CA",
                "not_after": "2026-12-31T00:00:00+00:00",
                "sans": ["cdn.example.net"],
            },
        },
    }
    telemetry = scenarios[failure_type.lower()]
    console.print("[yellow]Synthetic telemetry[/yellow]")
    console.print(json.dumps(telemetry, indent=2))

    diagnosis = asyncio.run(TelegraphClient(miner_base_url=url).diagnose_telemetry(telemetry))
    _print_diagnosis(diagnosis)

    if auto_fix:
        AutoRemediator(dry_run=dry_run).execute_remediation(diagnosis)


@cli.command("remediate")
@click.option(
    "--incident-file",
    "incident_file",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Path to incident JSON (see examples/sample_incident.json).",
)
@click.option("--miner-url", default=None, help="Telegraph miner base URL.")
@click.option("--dry-run", is_flag=True, help="Diagnose only; do not write patch.")
def remediate(incident_file: Path, miner_url: str | None, dry_run: bool):
    """Diagnose an incident JSON file and draft a remediation patch."""
    url = _miner_url(miner_url)
    telemetry = json.loads(incident_file.read_text(encoding="utf-8"))
    console.print(f"[bold cyan]Remediate incident[/bold cyan] {incident_file}")
    console.print(f"[dim]miner[/dim] {url}")

    diagnosis = asyncio.run(TelegraphClient(miner_base_url=url).diagnose_telemetry(telemetry))
    _print_diagnosis(diagnosis)

    AutoRemediator(dry_run=dry_run).execute_remediation(diagnosis)


if __name__ == "__main__":
    cli()
