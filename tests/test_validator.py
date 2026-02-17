"""Tests for arbr.validator — ARBRValidator."""

from __future__ import annotations

import io
import json
import zipfile

import pytest

from arbr import (
    ARBRValidator,
    ARBRWriter,
    Insight,
    MoneyAmount,
    Recommendation,
    RecommendationConstraints,
    TrustSignal,
)


def _make_valid_bytes(*, sign: bool = True) -> bytes:
    w = ARBRWriter()
    w.set_title("Validator Test")
    w.set_created_by("test_validator")
    w.add_insight(
        Insight(type="test_alert", severity="medium", finding={"value": 1})
    )
    w.add_recommendation(
        Recommendation(
            action_type="price_adjustment",
            action="reduce_price",
            confidence=0.85,
        )
    )
    w.set_trust_signal(TrustSignal(confidence_score=0.90))
    return w.to_bytes(sign=sign)


class TestARBRValidatorValid:
    def test_valid_signed_file(self) -> None:
        result = ARBRValidator().validate(_make_valid_bytes(sign=True))
        assert result.is_valid

    def test_valid_unsigned_file(self) -> None:
        result = ARBRValidator().validate(_make_valid_bytes(sign=False))
        # Should be valid but with a warning about missing signature
        assert result.is_valid
        assert any("not signed" in w.lower() for w in result.warnings)


class TestARBRValidatorInvalid:
    def test_corrupted_file(self) -> None:
        result = ARBRValidator().validate(b"not a zip file at all")
        assert not result.is_valid

    def test_tampered_content(self) -> None:
        """Modify ZIP content after signing → signature mismatch."""
        data = _make_valid_bytes(sign=True)
        buf = io.BytesIO(data)

        # Re-create the ZIP with a tampered manifest
        out = io.BytesIO()
        with zipfile.ZipFile(buf) as zf_in:
            with zipfile.ZipFile(out, "w") as zf_out:
                for name in zf_in.namelist():
                    content = zf_in.read(name)
                    if name == "manifest.json":
                        manifest = json.loads(content)
                        manifest["title"] = "TAMPERED TITLE"
                        content = json.dumps(manifest).encode()
                    zf_out.writestr(name, content)

        result = ARBRValidator().validate(out.getvalue())
        assert not result.is_valid
        errors_text = " ".join(result.errors).lower()
        assert "hash mismatch" in errors_text or "tampered" in errors_text

    def test_missing_file(self) -> None:
        result = ARBRValidator().validate("nonexistent_file.arbr")
        assert not result.is_valid


class TestARBRValidatorConfidence:
    def test_below_threshold(self) -> None:
        validator = ARBRValidator(min_confidence=0.95)
        result = validator.validate(_make_valid_bytes(sign=True))
        # confidence is 0.90, threshold is 0.95 → error
        assert not result.is_valid
        assert any("confidence" in e.lower() for e in result.errors)

    def test_above_threshold(self) -> None:
        validator = ARBRValidator(min_confidence=0.80)
        result = validator.validate(_make_valid_bytes(sign=True))
        assert result.is_valid


class TestARBRValidatorFreshness:
    def test_fresh_data_passes(self) -> None:
        # Data was just created, should pass any reasonable threshold
        validator = ARBRValidator(max_age_seconds=3600)
        result = validator.validate(_make_valid_bytes())
        # No freshness warnings expected for just-created data
        freshness_warnings = [w for w in result.warnings if "hours old" in w.lower()]
        assert len(freshness_warnings) == 0


class TestARBRValidatorSchemas:
    def test_schema_validation_details(self) -> None:
        result = ARBRValidator().validate(_make_valid_bytes())
        assert "insight_count" in result.details
        assert "recommendation_count" in result.details
        assert result.details["insight_count"] == 1
        assert result.details["recommendation_count"] == 1
