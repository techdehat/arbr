"""Tests for arbr.writer — ARBRWriter."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from arbr import (
    ARBRWriter,
    DataSource,
    Insight,
    MoneyAmount,
    Recommendation,
    RecommendationConstraints,
    TrustSignal,
)


@pytest.fixture
def writer() -> ARBRWriter:
    w = ARBRWriter()
    w.set_title("Test Report")
    w.set_created_by("unit_test")
    return w


@pytest.fixture
def sample_insight() -> Insight:
    return Insight(
        type="price_gap_alert",
        severity="medium",
        finding={"gap": 2.94, "direction": "above_market"},
        description="Test product is above market",
    )


@pytest.fixture
def sample_recommendation() -> Recommendation:
    return Recommendation(
        action_type="price_adjustment",
        action="reduce_price",
        product_sku="PROD-001",
        product_name="Test Product",
        current_price=MoneyAmount(amount=349.99),
        new_price=MoneyAmount(amount=339.99),
        reasoning="Match market average",
        confidence=0.87,
        constraints=RecommendationConstraints(
            min_price=300.00,
            max_price=400.00,
            min_margin_percent=18.0,
        ),
    )


class TestARBRWriterBasic:
    def test_to_bytes_creates_valid_zip(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes()
        assert zipfile.is_zipfile(io.BytesIO(data))

    def test_zip_contains_manifest(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            assert "manifest.json" in zf.namelist()

    def test_zip_structure(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            assert "manifest.json" in names
            assert "insights/structured.json" in names
            assert "actions/recommendations.json" in names
            assert "provenance/sources.json" in names
            assert "trust/confidence.json" in names

    def test_manifest_title(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            manifest = json.loads(zf.read("manifest.json"))
            assert manifest["title"] == "Test Report"
            assert manifest["created_by"] == "unit_test"


class TestARBRWriterInsights:
    def test_add_insight(
        self, writer: ARBRWriter, sample_insight: Insight
    ) -> None:
        writer.add_insight(sample_insight)
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            insights = json.loads(zf.read("insights/structured.json"))
            assert len(insights) == 1
            assert insights[0]["type"] == "price_gap_alert"

    def test_multiple_insights(self, writer: ARBRWriter) -> None:
        for sev in ["low", "medium", "high"]:
            writer.add_insight(
                Insight(type="test", severity=sev, finding={"level": sev})
            )
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            insights = json.loads(zf.read("insights/structured.json"))
            assert len(insights) == 3


class TestARBRWriterRecommendations:
    def test_add_recommendation(
        self, writer: ARBRWriter, sample_recommendation: Recommendation
    ) -> None:
        writer.add_recommendation(sample_recommendation)
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            recs = json.loads(zf.read("actions/recommendations.json"))
            assert len(recs) == 1
            assert recs[0]["action"] == "reduce_price"


class TestARBRWriterSigning:
    def test_unsigned_no_signatures(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes(sign=False)
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            assert "provenance/signatures.json" not in zf.namelist()

    def test_signed_has_signatures(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes(sign=True)
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            assert "provenance/signatures.json" in zf.namelist()
            sig = json.loads(zf.read("provenance/signatures.json"))
            assert sig["algorithm"] == "Ed25519"
            assert "public_key" in sig
            assert "signature" in sig
            assert "content_hash" in sig


class TestARBRWriterSave:
    def test_save_creates_file(self, writer: ARBRWriter, tmp_path: Path) -> None:
        out = writer.save(tmp_path / "test.arbr")
        assert out.exists()
        assert out.suffix == ".arbr"

    def test_save_creates_parent_dirs(
        self, writer: ARBRWriter, tmp_path: Path
    ) -> None:
        out = writer.save(tmp_path / "deep" / "nested" / "report.arbr")
        assert out.exists()

    def test_save_normalizes_extension(
        self, writer: ARBRWriter, tmp_path: Path
    ) -> None:
        out = writer.save(tmp_path / "report.txt")
        assert out.suffix == ".arbr"


class TestARBRWriterHumanSummary:
    def test_human_summary_included(self, writer: ARBRWriter) -> None:
        writer.set_human_summary("# Summary\n\nThis is a test")
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            assert "human/summary.md" in zf.namelist()
            summary = zf.read("human/summary.md").decode()
            assert "This is a test" in summary

    def test_no_summary_by_default(self, writer: ARBRWriter) -> None:
        data = writer.to_bytes()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            assert "human/summary.md" not in zf.namelist()
