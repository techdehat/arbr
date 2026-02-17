"""ARBR CLI — command-line tools for working with .arbr files.

Usage::

    arbr validate pricing.arbr
    arbr view pricing.arbr
    arbr extract --insights pricing.arbr
    arbr to-markdown pricing.arbr
    arbr create --template pricing_analysis output.arbr
    arbr sign pricing.arbr --key private_key.pem
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

# Make sure the project root is on sys.path when invoked via `python -m cli.arbr_cli`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arbr import (
    ARBRReader,
    ARBRValidator,
    ARBRWriter,
    DataSource,
    Insight,
    Recommendation,
    TrustSignal,
)

console = Console()


# --------------------------------------------------------------------------- #
# Group
# --------------------------------------------------------------------------- #

@click.group()
@click.version_option("0.1.0", prog_name="arbr")
def cli() -> None:
    """ARBR — Agent-Readable Business Reports CLI."""


# --------------------------------------------------------------------------- #
# validate
# --------------------------------------------------------------------------- #

@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--max-age", default=86400, help="Max data age in seconds (default 24h)")
@click.option("--min-confidence", default=0.0, type=float, help="Minimum confidence threshold")
def validate(file: str, max_age: int, min_confidence: float) -> None:
    """Validate an ARBR file (structure, schema, signature)."""
    validator = ARBRValidator(max_age_seconds=max_age, min_confidence=min_confidence)
    result = validator.validate(file)

    if result.is_valid:
        console.print(f"[green]✅ {file} is valid[/]")
    else:
        console.print(f"[red]❌ {file} has validation errors[/]")

    if result.errors:
        console.print("\n[bold red]Errors:[/]")
        for e in result.errors:
            console.print(f"  • {e}")

    if result.warnings:
        console.print("\n[bold yellow]Warnings:[/]")
        for w in result.warnings:
            console.print(f"  • {w}")

    if result.details:
        console.print("\n[dim]Details:[/]")
        for k, v in result.details.items():
            console.print(f"  {k}: {v}")

    raise SystemExit(0 if result.is_valid else 1)


# --------------------------------------------------------------------------- #
# view
# --------------------------------------------------------------------------- #

@cli.command()
@click.argument("file", type=click.Path(exists=True))
def view(file: str) -> None:
    """View a human-readable summary of an ARBR file."""
    reader = ARBRReader(file)
    manifest = reader.get_manifest()

    console.print(
        Panel(
            f"[bold]{manifest.title}[/]\n"
            f"[dim]Version {manifest.version} • Schema {manifest.arbr_schema_version}[/]",
            border_style="bright_cyan",
        )
    )

    # Metadata table
    meta = Table(box=box.SIMPLE, show_header=False)
    meta.add_column("Key", style="bold")
    meta.add_column("Value")
    meta.add_row("Created by", manifest.created_by)
    meta.add_row("Created at", str(manifest.created_at))
    meta.add_row("Signed", "Yes" if reader.is_signed else "No")
    meta.add_row("Size", f"{reader.size_bytes() / 1024:.1f} KB")

    ts = reader.get_trust_signal()
    if ts:
        meta.add_row("Confidence", f"{ts.confidence_score:.0%}")
        meta.add_row("Data quality", f"{ts.data_quality_score:.0%}")
    console.print(meta)

    # Insights
    insights = reader.get_insights()
    if insights:
        console.print(f"\n[bold]Insights ({len(insights)}):[/]")
        for ins in insights:
            sev_colors = {"low": "green", "medium": "yellow", "high": "red", "critical": "bold red"}
            color = sev_colors.get(ins.severity.value, "white")
            console.print(
                f"  [{color}]● {ins.severity.value.upper()}[/] "
                f"{ins.type} — {ins.description or ins.id}"
            )

    # Recommendations
    recs = reader.get_recommendations()
    if recs:
        console.print(f"\n[bold]Recommendations ({len(recs)}):[/]")
        for rec in recs:
            auto = "✅ auto" if rec.is_auto_executable() else "❌ manual"
            console.print(
                f"  • [{rec.priority.value.upper()}] {rec.action_type}: "
                f"{rec.action} ({auto}, {rec.confidence:.0%})"
            )
            if rec.current_price and rec.new_price:
                console.print(
                    f"    ${rec.current_price.amount:.2f} → ${rec.new_price.amount:.2f}"
                )

    # Human summary
    summary = reader.get_human_summary()
    if summary:
        console.print(f"\n[bold]Human Summary:[/]\n{summary}")


# --------------------------------------------------------------------------- #
# extract
# --------------------------------------------------------------------------- #

@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--insights", "section", flag_value="insights", help="Extract insights")
@click.option("--recommendations", "section", flag_value="recommendations", help="Extract recommendations")
@click.option("--sources", "section", flag_value="sources", help="Extract data sources")
@click.option("--trust", "section", flag_value="trust", help="Extract trust signal")
@click.option("--manifest", "section", flag_value="manifest", help="Extract manifest")
def extract(file: str, section: str | None) -> None:
    """Extract specific sections from an ARBR file as JSON."""
    reader = ARBRReader(file)

    if section == "insights":
        data = [i.model_dump(mode="json") for i in reader.get_insights()]
    elif section == "recommendations":
        data = [r.model_dump(mode="json") for r in reader.get_recommendations()]
    elif section == "sources":
        data = [s.model_dump(mode="json") for s in reader.get_data_sources()]
    elif section == "trust":
        ts = reader.get_trust_signal()
        data = ts.model_dump(mode="json") if ts else {}
    elif section == "manifest":
        data = reader.get_manifest().model_dump(mode="json")
    else:
        console.print("[yellow]Specify a section: --insights, --recommendations, --sources, --trust, --manifest[/]")
        return

    click.echo(json.dumps(data, indent=2, default=str))


# --------------------------------------------------------------------------- #
# to-markdown
# --------------------------------------------------------------------------- #

@cli.command("to-markdown")
@click.argument("file", type=click.Path(exists=True))
def to_markdown(file: str) -> None:
    """Convert an ARBR file to human-readable Markdown."""
    reader = ARBRReader(file)
    manifest = reader.get_manifest()

    lines: list[str] = [
        f"# {manifest.title}",
        "",
        f"**Version**: {manifest.version}  ",
        f"**Created by**: {manifest.created_by}  ",
        f"**Created at**: {manifest.created_at}  ",
        f"**Signed**: {'Yes' if reader.is_signed else 'No'}  ",
        "",
    ]

    ts = reader.get_trust_signal()
    if ts:
        lines += [
            "## Trust",
            "",
            f"- Confidence: {ts.confidence_score:.0%}",
            f"- Data quality: {ts.data_quality_score:.0%}",
            f"- Methodology: {ts.methodology or 'N/A'}",
            "",
        ]

    insights = reader.get_insights()
    if insights:
        lines += [f"## Insights ({len(insights)})", ""]
        for ins in insights:
            lines.append(
                f"- **[{ins.severity.value.upper()}]** {ins.type}: "
                f"{ins.description or json.dumps(ins.finding)}"
            )
        lines.append("")

    recs = reader.get_recommendations()
    if recs:
        lines += [f"## Recommendations ({len(recs)})", ""]
        for rec in recs:
            auto = "auto-executable" if rec.is_auto_executable() else "manual"
            lines.append(
                f"- **[{rec.priority.value.upper()}]** {rec.action_type}: "
                f"{rec.action} ({auto}, confidence {rec.confidence:.0%})"
            )
            if rec.current_price and rec.new_price:
                lines.append(
                    f"  - Price: ${rec.current_price.amount:.2f} → "
                    f"${rec.new_price.amount:.2f}"
                )
            if rec.reasoning:
                lines.append(f"  - Reason: {rec.reasoning}")
        lines.append("")

    sources = reader.get_data_sources()
    if sources:
        lines += [f"## Data Sources ({len(sources)})", ""]
        for src in sources:
            lines.append(f"- **{src.name}** ({src.type}): {src.description or 'N/A'}")
        lines.append("")

    summary = reader.get_human_summary()
    if summary:
        lines += ["---", "", summary]

    click.echo("\n".join(lines))


# --------------------------------------------------------------------------- #
# create
# --------------------------------------------------------------------------- #

@cli.command()
@click.argument("output", type=click.Path())
@click.option(
    "--template",
    type=click.Choice(["pricing_analysis", "sales_report", "inventory_check"]),
    default="pricing_analysis",
    help="Report template",
)
def create(output: str, template: str) -> None:
    """Create a new ARBR file from a template."""
    writer = ARBRWriter()

    if template == "pricing_analysis":
        writer.set_title("Pricing Analysis Template")
        writer.set_description("Template for competitive pricing analysis reports")
        writer.add_tag("pricing")
        writer.add_insight(
            Insight(type="price_gap_alert", severity="medium", finding={"gap": 0.0})
        )
        writer.add_recommendation(
            Recommendation(
                action_type="price_adjustment",
                action="review_pricing",
                reasoning="Template — fill in actual data",
            )
        )
    elif template == "sales_report":
        writer.set_title("Sales Report Template")
        writer.set_description("Template for periodic sales performance reports")
        writer.add_tag("sales")
    elif template == "inventory_check":
        writer.set_title("Inventory Check Template")
        writer.set_description("Template for inventory level monitoring")
        writer.add_tag("inventory")

    writer.set_trust_signal(TrustSignal(confidence_score=0.0, data_quality_score=0.0))
    path = writer.save(output)
    console.print(f"[green]✅ Template created:[/] {path}")


# --------------------------------------------------------------------------- #
# sign
# --------------------------------------------------------------------------- #

@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--key", type=click.Path(exists=True), default=None, help="Ed25519 private key (PEM)")
def sign(file: str, key: str | None) -> None:
    """Sign an ARBR file with an Ed25519 key."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives import serialization as ser

    reader = ARBRReader(file)
    if reader.is_signed:
        console.print("[yellow]File is already signed. Creating new signature...[/]")

    # Rebuild the file with signing
    writer = ARBRWriter()
    manifest = reader.get_manifest()
    writer.set_title(manifest.title)
    writer.set_created_by(manifest.created_by)
    if manifest.description:
        writer.set_description(manifest.description)
    for tag in manifest.tags:
        writer.add_tag(tag)
    for ins in reader.get_insights():
        writer.add_insight(ins)
    for rec in reader.get_recommendations():
        writer.add_recommendation(rec)
    for src in reader.get_data_sources():
        writer.add_data_source(src)
    ts = reader.get_trust_signal()
    if ts:
        writer.set_trust_signal(ts)
    summary = reader.get_human_summary()
    if summary:
        writer.set_human_summary(summary)

    if key:
        pem_bytes = Path(key).read_bytes()
        private_key = ser.load_pem_private_key(pem_bytes, password=None)
        if not isinstance(private_key, Ed25519PrivateKey):
            console.print("[red]Key must be Ed25519[/]")
            raise SystemExit(1)
        writer.set_signing_key(private_key)

    out = writer.save(file, sign=True)
    console.print(f"[green]✅ File signed:[/] {out}")


# --------------------------------------------------------------------------- #
# __init__ for package + direct `python -m cli.arbr_cli`
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    cli()
