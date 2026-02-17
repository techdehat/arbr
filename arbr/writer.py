"""ARBRWriter — create and save .arbr files.

Usage::

    from arbr import ARBRWriter, Insight, Recommendation

    writer = ARBRWriter()
    writer.set_title("Pricing Analysis")
    writer.add_insight(Insight(type="price_gap", severity="medium", finding={"gap": 2.94}))
    writer.save("pricing.arbr", sign=True)
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization
import hashlib

from arbr.models import (
    ARBRManifest,
    DataSource,
    Insight,
    Recommendation,
    TrustSignal,
)


class ARBRWriter:
    """Build and serialize an .arbr file (ZIP container with JSON contents)."""

    def __init__(self) -> None:
        self._manifest = ARBRManifest()
        self._insights: list[Insight] = []
        self._recommendations: list[Recommendation] = []
        self._data_sources: list[DataSource] = []
        self._trust_signal: TrustSignal | None = None
        self._human_summary: str | None = None
        self._private_key: Ed25519PrivateKey | None = None
        self._public_key: Ed25519PublicKey | None = None

    # -- Setters ------------------------------------------------------------ #

    def set_title(self, title: str) -> "ARBRWriter":
        self._manifest.title = title
        return self

    def set_created_by(self, creator: str) -> "ARBRWriter":
        self._manifest.created_by = creator
        return self

    def set_description(self, description: str) -> "ARBRWriter":
        self._manifest.description = description
        return self

    def add_tag(self, tag: str) -> "ARBRWriter":
        self._manifest.tags.append(tag)
        return self

    def add_insight(self, insight: Insight) -> "ARBRWriter":
        self._insights.append(insight)
        return self

    def add_recommendation(self, recommendation: Recommendation) -> "ARBRWriter":
        self._recommendations.append(recommendation)
        return self

    def add_data_source(self, source: DataSource) -> "ARBRWriter":
        self._data_sources.append(source)
        return self

    def set_trust_signal(self, trust: TrustSignal) -> "ARBRWriter":
        self._trust_signal = trust
        return self

    def set_human_summary(self, markdown: str) -> "ARBRWriter":
        self._human_summary = markdown
        return self

    def set_signing_key(self, private_key: Ed25519PrivateKey) -> "ARBRWriter":
        """Use an externally-provided private key for signing."""
        self._private_key = private_key
        self._public_key = private_key.public_key()
        return self

    # -- Key helpers -------------------------------------------------------- #

    @staticmethod
    def generate_key_pair() -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
        """Generate a new Ed25519 key pair."""
        private = Ed25519PrivateKey.generate()
        return private, private.public_key()

    # -- Serialization ------------------------------------------------------ #

    def _serialize_json(self, obj: Any) -> str:
        """Serialize a Pydantic model or plain dict to pretty JSON."""
        if hasattr(obj, "model_dump"):
            data = obj.model_dump(mode="json")
        elif isinstance(obj, list):
            data = [
                i.model_dump(mode="json") if hasattr(i, "model_dump") else i
                for i in obj
            ]
        else:
            data = obj
        return json.dumps(data, indent=2, default=str)

    def _build_content_map(self) -> dict[str, str]:
        """Build the ZIP entry name → JSON content mapping."""
        self._manifest.insight_count = len(self._insights)
        self._manifest.recommendation_count = len(self._recommendations)
        self._manifest.updated_at = datetime.now(timezone.utc)

        entries: dict[str, str] = {}

        # Manifest
        entries["manifest.json"] = self._serialize_json(self._manifest)

        # Insights
        entries["insights/structured.json"] = self._serialize_json(self._insights)
        metrics = []
        for ins in self._insights:
            for m in ins.metrics:
                metrics.append(m.model_dump(mode="json"))
        entries["insights/metrics.json"] = self._serialize_json(metrics)

        # Actions
        entries["actions/recommendations.json"] = self._serialize_json(
            self._recommendations
        )
        constraints = [
            {"recommendation_id": r.id, **r.constraints.model_dump(mode="json")}
            for r in self._recommendations
        ]
        entries["actions/constraints.json"] = self._serialize_json(constraints)

        # Provenance
        entries["provenance/sources.json"] = self._serialize_json(self._data_sources)

        # Trust
        if self._trust_signal:
            entries["trust/confidence.json"] = self._serialize_json(self._trust_signal)
        else:
            entries["trust/confidence.json"] = self._serialize_json(
                TrustSignal(confidence_score=0.0)
            )

        # Human-readable (optional)
        if self._human_summary:
            entries["human/summary.md"] = self._human_summary

        return entries

    def _sign_content(self, content_bytes: bytes) -> dict[str, str]:
        """Sign the hash of content bytes and return the signature record."""
        if self._private_key is None:
            self._private_key, self._public_key = self.generate_key_pair()

        digest = hashlib.sha256(content_bytes).digest()
        signature = self._private_key.sign(digest)

        pub_bytes = self._public_key.public_bytes(  # type: ignore[union-attr]
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )

        return {
            "algorithm": "Ed25519",
            "public_key": pub_bytes.hex(),
            "content_hash": hashlib.sha256(content_bytes).hexdigest(),
            "signature": signature.hex(),
            "signed_at": datetime.now(timezone.utc).isoformat(),
        }

    # -- Save --------------------------------------------------------------- #

    def save(
        self,
        path: str | Path,
        *,
        sign: bool = False,
    ) -> Path:
        """Serialize and write the .arbr file.

        Args:
            path: Destination file path (extension will be normalized to .arbr).
            sign: If ``True``, cryptographically sign the file with Ed25519.

        Returns:
            Resolved ``Path`` to the written file.
        """
        path = Path(path)
        if path.suffix != ".arbr":
            path = path.with_suffix(".arbr")
        path.parent.mkdir(parents=True, exist_ok=True)

        entries = self._build_content_map()

        # Build the ZIP
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, content in entries.items():
                zf.writestr(name, content)

        content_bytes = buf.getvalue()

        # Optionally sign
        if sign:
            sig_record = self._sign_content(content_bytes)
            # Re-create ZIP with signature included
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for name, content in entries.items():
                    zf.writestr(name, content)
                zf.writestr(
                    "provenance/signatures.json",
                    json.dumps(sig_record, indent=2),
                )

        path.write_bytes(buf.getvalue())
        return path.resolve()

    def to_bytes(self, *, sign: bool = False) -> bytes:
        """Return the .arbr content as raw bytes without writing to disk."""
        entries = self._build_content_map()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, content in entries.items():
                zf.writestr(name, content)

        if sign:
            content_bytes = buf.getvalue()
            sig_record = self._sign_content(content_bytes)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for name, content in entries.items():
                    zf.writestr(name, content)
                zf.writestr(
                    "provenance/signatures.json",
                    json.dumps(sig_record, indent=2),
                )

        return buf.getvalue()
