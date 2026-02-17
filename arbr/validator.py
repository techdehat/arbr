"""ARBRValidator — verify signatures, schemas, and data quality of .arbr files.

Usage::

    from arbr import ARBRValidator

    result = ARBRValidator().validate("pricing.arbr")
    if result.is_valid:
        print("File is valid!")
    else:
        for err in result.errors:
            print(f"  ERROR: {err}")
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from pydantic import BaseModel, Field

from arbr.reader import ARBRReader, ARBRReadError
from arbr.schema import validate_against_schema


class ValidationResult(BaseModel):
    """Outcome of an ARBR file validation run."""

    is_valid: bool = True
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        self.is_valid = False

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


class ARBRValidator:
    """Validate .arbr files for structural integrity, schema compliance,
    signature authenticity, and data quality."""

    def __init__(
        self,
        *,
        max_age_seconds: int = 86400,  # 24 h
        min_confidence: float = 0.0,
    ) -> None:
        self.max_age_seconds = max_age_seconds
        self.min_confidence = min_confidence

    # --------------------------------------------------------------------- #
    # Public
    # --------------------------------------------------------------------- #

    def validate(self, source: str | Path | bytes) -> ValidationResult:
        """Run all validation checks and return a ``ValidationResult``."""
        result = ValidationResult()

        # 1. Structural / parse check
        try:
            reader = ARBRReader(source)
        except (ARBRReadError, FileNotFoundError) as exc:
            result.add_error(f"File load error: {exc}")
            return result

        # 2. Manifest schema
        self._check_manifest(reader, result)

        # 3. Insight schemas
        self._check_insights(reader, result)

        # 4. Recommendation schemas
        self._check_recommendations(reader, result)

        # 5. Signature verification
        self._check_signature(source, reader, result)

        # 6. Data freshness
        self._check_freshness(reader, result)

        # 7. Confidence threshold
        self._check_confidence(reader, result)

        return result

    # --------------------------------------------------------------------- #
    # Checks
    # --------------------------------------------------------------------- #

    def _check_manifest(self, reader: ARBRReader, result: ValidationResult) -> None:
        try:
            manifest = reader.get_manifest()
            errors = validate_against_schema(
                manifest.model_dump(mode="json"), "manifest"
            )
            for e in errors:
                result.add_error(f"Manifest schema: {e}")
            result.details["manifest"] = {
                "title": manifest.title,
                "version": manifest.version,
            }
        except Exception as exc:
            result.add_error(f"Manifest parse error: {exc}")

    def _check_insights(self, reader: ARBRReader, result: ValidationResult) -> None:
        insights = reader.get_insights()
        for i, ins in enumerate(insights):
            errors = validate_against_schema(
                ins.model_dump(mode="json"), "insight"
            )
            for e in errors:
                result.add_error(f"Insight[{i}] schema: {e}")
        result.details["insight_count"] = len(insights)

    def _check_recommendations(
        self, reader: ARBRReader, result: ValidationResult
    ) -> None:
        recs = reader.get_recommendations()
        for i, rec in enumerate(recs):
            errors = validate_against_schema(
                rec.model_dump(mode="json"), "recommendation"
            )
            for e in errors:
                result.add_error(f"Recommendation[{i}] schema: {e}")
        result.details["recommendation_count"] = len(recs)

    def _check_signature(
        self,
        source: str | Path | bytes,
        reader: ARBRReader,
        result: ValidationResult,
    ) -> None:
        sig_data = reader.get_signatures()
        if sig_data is None:
            result.add_warning("File is not signed")
            result.details["signature"] = "unsigned"
            return

        try:
            # Re-build the unsigned ZIP to compute expected hash
            raw = self._get_raw_bytes(source)
            unsigned_bytes = self._strip_signatures(raw)
            expected_hash = hashlib.sha256(unsigned_bytes).hexdigest()

            stored_hash = sig_data.get("content_hash", "")
            if expected_hash != stored_hash:
                result.add_error(
                    "Content hash mismatch — file may have been tampered with"
                )
                result.details["signature"] = "hash_mismatch"
                return

            # Verify Ed25519 signature
            pub_hex: str = sig_data["public_key"]
            sig_hex: str = sig_data["signature"]

            pub_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
            digest = hashlib.sha256(unsigned_bytes).digest()
            pub_key.verify(bytes.fromhex(sig_hex), digest)

            result.details["signature"] = "valid"
        except InvalidSignature:
            result.add_error("Cryptographic signature is invalid")
            result.details["signature"] = "invalid"
        except Exception as exc:
            result.add_error(f"Signature verification error: {exc}")
            result.details["signature"] = "error"

    def _check_freshness(self, reader: ARBRReader, result: ValidationResult) -> None:
        try:
            manifest = reader.get_manifest()
            ts = manifest.updated_at or manifest.created_at
            age = (datetime.now(timezone.utc) - ts).total_seconds()
            result.details["age_seconds"] = int(age)
            if age > self.max_age_seconds:
                result.add_warning(
                    f"Data is {int(age / 3600)} hours old "
                    f"(threshold: {self.max_age_seconds // 3600}h)"
                )
        except Exception:
            result.add_warning("Could not determine data freshness")

    def _check_confidence(self, reader: ARBRReader, result: ValidationResult) -> None:
        ts = reader.get_trust_signal()
        if ts is None:
            result.add_warning("No trust signal present")
            return
        result.details["confidence"] = ts.confidence_score
        if ts.confidence_score < self.min_confidence:
            result.add_error(
                f"Confidence {ts.confidence_score:.0%} below threshold "
                f"{self.min_confidence:.0%}"
            )

    # --------------------------------------------------------------------- #
    # Helpers
    # --------------------------------------------------------------------- #

    @staticmethod
    def _get_raw_bytes(source: str | Path | bytes) -> bytes:
        if isinstance(source, bytes):
            return source
        return Path(source).read_bytes()

    @staticmethod
    def _strip_signatures(raw: bytes) -> bytes:
        """Re-create the ZIP without the signatures entry."""
        buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as zf_in:
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf_out:
                for name in zf_in.namelist():
                    if name == "provenance/signatures.json":
                        continue
                    zf_out.writestr(name, zf_in.read(name))
        return buf.getvalue()
