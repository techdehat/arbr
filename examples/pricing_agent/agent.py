"""Pricing Agent — reads ARBR reports, validates, and executes recommendations.

Can operate in two modes:
  1. **One-shot** – process a single .arbr file.
  2. **Watch** – monitor a directory for new .arbr files (using watchdog).
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arbr import (
    ARBRReader,
    ARBRValidator,
    ARBRWriter,
    DataSource,
    Insight,
    InsightContext,
    Recommendation,
    TrustSignal,
    ValidationResult,
)


class PricingAgent:
    """Autonomous pricing agent that processes ARBR reports."""

    def __init__(self, output_dir: str | Path = "output") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.validator = ARBRValidator(max_age_seconds=86400)
        self.actions_log: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ #
    # Process a single report
    # ------------------------------------------------------------------ #

    def process_report(self, arbr_path: str | Path) -> dict[str, Any]:
        """Process a single ARBR file end-to-end.

        Returns a summary dict with validation, actions taken, and audit path.
        """
        arbr_path = Path(arbr_path)
        result_summary: dict[str, Any] = {"file": str(arbr_path)}

        # 1. Validate
        validation = self.validator.validate(arbr_path)
        result_summary["validation"] = {
            "is_valid": validation.is_valid,
            "errors": validation.errors,
            "warnings": validation.warnings,
            "details": validation.details,
        }

        if not validation.is_valid:
            result_summary["status"] = "rejected"
            return result_summary

        # 2. Read
        reader = ARBRReader(arbr_path)
        result_summary["manifest"] = {
            "title": reader.title,
            "created_by": reader.created_by,
            "confidence": reader.confidence,
        }

        # 3. Process recommendations
        recommendations = reader.get_recommendations()
        actions: list[dict[str, Any]] = []

        for rec in recommendations:
            action_record = self._process_recommendation(rec)
            actions.append(action_record)
            self.actions_log.append(action_record)

        result_summary["actions"] = actions
        result_summary["status"] = "processed"

        # 4. Generate audit trail
        audit_path = self._create_audit_trail(reader, actions)
        result_summary["audit_file"] = str(audit_path)

        return result_summary

    # ------------------------------------------------------------------ #
    # Internal
    # ------------------------------------------------------------------ #

    def _process_recommendation(self, rec: Recommendation) -> dict[str, Any]:
        """Evaluate and (mock) execute a recommendation."""
        record: dict[str, Any] = {
            "recommendation_id": rec.id,
            "action_type": rec.action_type,
            "action": rec.action,
            "product_sku": rec.product_sku,
            "product_name": rec.product_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        if rec.current_price and rec.new_price:
            record["current_price"] = rec.current_price.amount
            record["new_price"] = rec.new_price.amount
            record["price_change"] = round(
                rec.new_price.amount - rec.current_price.amount, 2
            )

        auto = rec.is_auto_executable()
        record["auto_executable"] = auto
        record["confidence"] = rec.confidence

        if auto:
            # Mock execution
            record["executed"] = True
            record["execution_result"] = "success"
            record["execution_note"] = (
                f"Price changed from ${rec.current_price.amount:.2f} → "
                f"${rec.new_price.amount:.2f}"
                if rec.current_price and rec.new_price
                else "Action executed"
            )
        else:
            record["executed"] = False
            record["execution_result"] = "pending_approval"
            record["execution_note"] = (
                "Requires manual approval "
                f"(confidence={rec.confidence:.0%}, "
                f"approval_required={rec.constraints.approval_required})"
            )

        return record

    def _create_audit_trail(
        self,
        source_reader: ARBRReader,
        actions: list[dict[str, Any]],
    ) -> Path:
        """Generate an audit-trail .arbr file documenting the actions taken."""
        writer = ARBRWriter()
        writer.set_title(f"Pricing Decision Audit — {source_reader.title}")
        writer.set_created_by("arbr-pricing-agent v0.1")
        writer.set_description(
            f"Audit trail for automated pricing decisions based on "
            f"'{source_reader.title}'"
        )
        writer.add_tag("audit")
        writer.add_tag("pricing_decision")

        for action in actions:
            status = "executed" if action.get("executed") else "pending_approval"
            writer.add_insight(
                Insight(
                    type="action_audit",
                    severity="low",
                    finding={
                        "action": action.get("action"),
                        "product_sku": action.get("product_sku"),
                        "status": status,
                        "price_change": action.get("price_change"),
                        "confidence": action.get("confidence"),
                    },
                    context=InsightContext(
                        trigger="automated_pricing_agent",
                    ),
                    description=action.get("execution_note", ""),
                )
            )

        writer.add_data_source(
            DataSource(
                type="arbr_report",
                name=source_reader.title,
                description="Source ARBR report that triggered these decisions",
            )
        )

        writer.set_trust_signal(
            TrustSignal(
                confidence_score=source_reader.confidence,
                data_quality_score=1.0,
                validation_results=["Automated audit — agent-generated"],
            )
        )

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return writer.save(self.output_dir / f"pricing_decision_{today}.arbr", sign=True)

    # ------------------------------------------------------------------ #
    # Watch mode (optional live demo)
    # ------------------------------------------------------------------ #

    def watch(self, directory: str | Path) -> None:  # pragma: no cover
        """Watch *directory* for new .arbr files and process them."""
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler, FileCreatedEvent
        except ImportError:
            print("watchdog is required for watch mode: pip install watchdog")
            return

        agent = self

        class Handler(FileSystemEventHandler):
            def on_created(self, event: FileCreatedEvent) -> None:  # type: ignore[override]
                if not event.is_directory and event.src_path.endswith(".arbr"):
                    time.sleep(0.5)  # wait for write to complete
                    print(f"\n📂 New file detected: {event.src_path}")
                    result = agent.process_report(event.src_path)
                    print(json.dumps(result, indent=2, default=str))

        observer = Observer()
        observer.schedule(Handler(), str(directory), recursive=False)
        observer.start()
        print(f"👀 Watching {directory} for new .arbr files ... (Ctrl+C to stop)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        observer.join()
