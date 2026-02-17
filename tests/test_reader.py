"""Tests for arbr.reader — ARBRReader."""

from __future__ import annotations

import pytest

from arbr import (
    ARBRReader,
    ARBRReadError,
    ARBRWriter,
    DataSource,
    Insight,
    MoneyAmount,
    Recommendation,
    RecommendationConstraints,
    TrustSignal,
)


def _make_sample_bytes(*, sign: bool = False) -> bytes:
    """Create a sample .arbr file in memory."""
    w = ARBRWriter()
    w.set_title("Reader Test Report")
    w.set_created_by("test_reader")
    w.add_insight(
        Insight(
            id="insight_test_001",
            type="price_gap_alert",
            severity="high",
            finding={"gap": 5.0, "direction": "above_market"},
            description="Product X is 5% above market",
        )
    )
    w.add_recommendation(
        Recommendation(
            id="action_test_001",
            action_type="price_adjustment",
            action="reduce_price",
            product_sku="SKU-001",
            product_name="Product X",
            current_price=MoneyAmount(amount=100.0),
            new_price=MoneyAmount(amount=95.0),
            reasoning="Match market",
            confidence=0.90,
            constraints=RecommendationConstraints(min_price=80.0, max_price=120.0),
        )
    )
    w.add_data_source(
        DataSource(id="src_test_001", type="api", name="Test API")
    )
    w.set_trust_signal(TrustSignal(confidence_score=0.92, data_quality_score=0.95))
    w.set_human_summary("# Test Summary")
    return w.to_bytes(sign=sign)


class TestARBRReaderBasic:
    def test_load_from_bytes(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        assert reader.title == "Reader Test Report"

    def test_load_from_path(self, tmp_path) -> None:
        p = tmp_path / "test.arbr"
        p.write_bytes(_make_sample_bytes())
        reader = ARBRReader(p)
        assert reader.title == "Reader Test Report"

    def test_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            ARBRReader("nonexistent.arbr")

    def test_invalid_zip(self) -> None:
        with pytest.raises(ARBRReadError):
            ARBRReader(b"this is not a zip file")


class TestARBRReaderInsights:
    def test_get_insights(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        insights = reader.get_insights()
        assert len(insights) == 1
        assert insights[0].id == "insight_test_001"
        assert insights[0].type == "price_gap_alert"

    def test_insight_severity(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        assert reader.get_insights()[0].severity.value == "high"


class TestARBRReaderRecommendations:
    def test_get_recommendations(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        recs = reader.get_recommendations()
        assert len(recs) == 1
        assert recs[0].action == "reduce_price"

    def test_recommendation_auto_executable(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        rec = reader.get_recommendations()[0]
        assert rec.is_auto_executable() is True

    def test_recommendation_prices(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        rec = reader.get_recommendations()[0]
        assert rec.current_price.amount == 100.0
        assert rec.new_price.amount == 95.0


class TestARBRReaderMetadata:
    def test_trust_signal(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        ts = reader.get_trust_signal()
        assert ts is not None
        assert ts.confidence_score == 0.92

    def test_confidence_property(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        assert reader.confidence == 0.92

    def test_data_sources(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        sources = reader.get_data_sources()
        assert len(sources) == 1
        assert sources[0].name == "Test API"

    def test_human_summary(self) -> None:
        reader = ARBRReader(_make_sample_bytes())
        assert reader.get_human_summary() == "# Test Summary"

    def test_signatures_unsigned(self) -> None:
        reader = ARBRReader(_make_sample_bytes(sign=False))
        assert reader.is_signed is False

    def test_signatures_signed(self) -> None:
        reader = ARBRReader(_make_sample_bytes(sign=True))
        assert reader.is_signed is True


class TestARBRReaderRoundTrip:
    def test_round_trip(self) -> None:
        """Write → Read → verify content matches."""
        w = ARBRWriter()
        w.set_title("Round-Trip Test")
        w.add_insight(Insight(type="anomaly", severity="low", finding={"value": 42}))
        w.add_recommendation(
            Recommendation(
                action_type="alert",
                action="send_notification",
                confidence=0.75,
            )
        )

        raw = w.to_bytes()
        reader = ARBRReader(raw)

        assert reader.title == "Round-Trip Test"
        assert len(reader.get_insights()) == 1
        assert reader.get_insights()[0].finding["value"] == 42
        assert len(reader.get_recommendations()) == 1
        assert reader.get_recommendations()[0].action == "send_notification"

    def test_round_trip_file(self, tmp_path) -> None:
        w = ARBRWriter()
        w.set_title("File Round-Trip")
        w.add_insight(Insight(type="trend", severity="medium", finding={}))
        path = w.save(tmp_path / "rt.arbr")

        reader = ARBRReader(path)
        assert reader.title == "File Round-Trip"
        assert len(reader.get_insights()) == 1
