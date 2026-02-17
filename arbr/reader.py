"""ARBRReader — load and query .arbr files.

Usage::

    from arbr import ARBRReader

    report = ARBRReader("pricing.arbr")
    for rec in report.get_recommendations():
        if rec.is_auto_executable():
            print(f"Execute: {rec.action}")
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from arbr.models import (
    ARBRManifest,
    DataSource,
    Insight,
    Recommendation,
    TrustSignal,
)


class ARBRReadError(Exception):
    """Raised when an .arbr file cannot be read or is structurally invalid."""


class ARBRReader:
    """Parse and query an .arbr file."""

    def __init__(self, source: str | Path | bytes) -> None:
        """Open an .arbr file from a path or raw bytes.

        Args:
            source: File path ``str | Path`` or raw ``bytes``.
        """
        if isinstance(source, (str, Path)):
            source = Path(source)
            if not source.exists():
                raise FileNotFoundError(f"ARBR file not found: {source}")
            raw = source.read_bytes()
        elif isinstance(source, bytes):
            raw = source
        else:
            raise TypeError(f"Expected str, Path, or bytes; got {type(source)}")

        self._raw = raw
        self._entries: dict[str, str] = {}
        self._load(raw)

    # -- Internal ----------------------------------------------------------- #

    def _load(self, raw: bytes) -> None:
        """Extract and cache all ZIP entries."""
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                for name in zf.namelist():
                    self._entries[name] = zf.read(name).decode("utf-8")
        except zipfile.BadZipFile as exc:
            raise ARBRReadError("Not a valid .arbr (ZIP) file") from exc

    def _json(self, entry: str) -> Any:
        """Parse a JSON entry, returning ``None`` if it doesn't exist."""
        content = self._entries.get(entry)
        if content is None:
            return None
        return json.loads(content)

    # -- Public accessors --------------------------------------------------- #

    def get_manifest(self) -> ARBRManifest:
        data = self._json("manifest.json")
        if data is None:
            raise ARBRReadError("Missing manifest.json")
        return ARBRManifest.model_validate(data)

    def get_insights(self) -> list[Insight]:
        data = self._json("insights/structured.json")
        if data is None:
            return []
        return [Insight.model_validate(d) for d in data]

    def get_recommendations(self) -> list[Recommendation]:
        data = self._json("actions/recommendations.json")
        if data is None:
            return []
        return [Recommendation.model_validate(d) for d in data]

    def get_data_sources(self) -> list[DataSource]:
        data = self._json("provenance/sources.json")
        if data is None:
            return []
        return [DataSource.model_validate(d) for d in data]

    def get_trust_signal(self) -> TrustSignal | None:
        data = self._json("trust/confidence.json")
        if data is None:
            return None
        return TrustSignal.model_validate(data)

    def get_signatures(self) -> dict[str, Any] | None:
        return self._json("provenance/signatures.json")

    def get_human_summary(self) -> str | None:
        return self._entries.get("human/summary.md")

    def get_constraints(self) -> list[dict[str, Any]]:
        data = self._json("actions/constraints.json")
        return data if data else []

    def get_metrics(self) -> list[dict[str, Any]]:
        data = self._json("insights/metrics.json")
        return data if data else []

    # -- Convenience properties -------------------------------------------- #

    @property
    def title(self) -> str:
        return self.get_manifest().title

    @property
    def confidence(self) -> float:
        ts = self.get_trust_signal()
        return ts.confidence_score if ts else 0.0

    @property
    def created_at(self) -> datetime:
        return self.get_manifest().created_at

    @property
    def created_by(self) -> str:
        return self.get_manifest().created_by

    @property
    def is_signed(self) -> bool:
        return "provenance/signatures.json" in self._entries

    @property
    def raw_entries(self) -> dict[str, str]:
        """All raw ZIP entry contents keyed by path."""
        return dict(self._entries)

    @property
    def file_list(self) -> list[str]:
        return list(self._entries.keys())

    def size_bytes(self) -> int:
        return len(self._raw)
