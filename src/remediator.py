"""Remediation helpers — draft GitOps patches from miner diagnosis (no live ACME)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from rich.console import Console

console = Console()

DEFAULT_THRESHOLD = float(os.getenv("REMEDIATION_CONFIDENCE_THRESHOLD", "0.80"))
DEFAULT_PATCH_PATH = Path("gitops_remediation.patch")


class AutoRemediator:
    """Writes a draft remediation patch from Telegraph miner output.

    This does **not** renew certificates via ACME/EJBCA or reload Envoy/Nginx.
    Those remain roadmap items. v1 produces a reviewable GitOps-style patch file.
    """

    def __init__(
        self,
        dry_run: bool = False,
        confidence_threshold: float = DEFAULT_THRESHOLD,
        patch_path: Path | str = DEFAULT_PATCH_PATH,
    ):
        self.dry_run = dry_run
        self.confidence_threshold = confidence_threshold
        self.patch_path = Path(patch_path)

    def execute_remediation(self, diagnosis: Dict[str, Any]) -> bool:
        """Persist a draft patch when diagnosis looks usable."""
        console.print("[bold blue][CertSentinel Remediation][/bold blue] Drafting GitOps patch...")

        if diagnosis.get("status") != "SUCCESS":
            console.print(f"[red]Cannot remediate: miner status={diagnosis.get('status')} "
                          f"error={diagnosis.get('error')}[/red]")
            return False

        raw = diagnosis.get("raw_response") or ""
        root = diagnosis.get("root_cause") or "(see raw response)"
        action = diagnosis.get("recommended_action") or "(see raw response)"
        patch_body = diagnosis.get("gitops_patch") or ""
        confidence = float(diagnosis.get("confidence") or 0.0)

        console.print(f"[green]Confidence:[/green] {confidence:.2f} "
                      f"(threshold {self.confidence_threshold:.2f})")
        console.print(f"[green]Root cause:[/green] {root}")
        console.print(f"[green]Recommended action:[/green] {action}")
        if raw and not diagnosis.get("parsed"):
            console.print(f"[yellow]Unparsed miner text:[/yellow]\n{raw}\n")

        if confidence < self.confidence_threshold and diagnosis.get("parsed"):
            console.print(
                f"[yellow]Confidence below threshold — writing patch anyway for human review "
                f"(set REMEDIATION_CONFIDENCE_THRESHOLD to adjust).[/yellow]"
            )

        if self.dry_run:
            console.print("[yellow]Dry-run: skipping patch file write.[/yellow]")
            return True

        content = [
            "# CertSentinel draft remediation patch",
            "# Source: Telegraph Protocol miner diagnosis",
            "# WARNING: Review before applying. This agent does not auto-apply ACME or reload proxies.",
            f"# miner_endpoint: {diagnosis.get('miner_endpoint', '')}",
            f"# confidence: {confidence:.4f}",
            "#",
            f"# root_cause: {root}",
            f"# recommended_action: {action}",
            "#",
            "",
        ]
        if patch_body:
            content.append(str(patch_body).rstrip() + "\n")
        else:
            content.append("# (No structured gitops_patch from miner — raw diagnosis below)\n")
            content.append(raw.rstrip() + "\n")

        self.patch_path.write_text("\n".join(content), encoding="utf-8")
        console.print(
            f"[bold green]✓ Wrote draft patch:[/bold green] {self.patch_path.resolve()}"
        )
        return True
