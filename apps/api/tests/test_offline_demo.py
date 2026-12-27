"""Focused tests for the 4-subject x 3-language stateless offline synthetic demo."""
import asyncio
import json

import httpx
import pytest

from app import offline_demo
from app.insights import Complete
from app.main import app
from app.offline_demo import (
    CANDIDATE_STATUS_LABEL,
    LANGUAGES,
    OFFLINE_DEMO_LABEL,
    TOPICS,
    build_offline_demo,
)


async def _get(url: str) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        return await client.get(url)


ALL_COMBOS = [(topic, lang) for topic in TOPICS for lang in LANGUAGES]


@pytest.mark.parametrize("topic,lang", ALL_COMBOS)
def test_all_twelve_combinations_are_valid_deterministic_and_independent(topic, lang):
    first = build_offline_demo(topic=topic, lang=lang)
    second = build_offline_demo(topic=topic, lang=lang)
    assert first == second

    assert first["label"] == OFFLINE_DEMO_LABEL
    assert first["topic"] == topic
    assert first["language"] == lang
    assert first["source"]["quote"]
    assert first["source"]["page"] == 1
    assert first["lesson"]["title"]
    assert len(first["lesson"]["paragraphs"]) >= 2
    assert first["lesson"]["definition"]
    assert len(first["lesson"]["worked"]) >= 1
    assert len(first["lesson"]["terms"]) >= 2

    # Candidate gating disclosure
    if topic in ("ohms_law", "limiting_reactant"):
        assert first["status"] == "candidate_offline_only"
        assert first["statusLabel"] == CANDIDATE_STATUS_LABEL
    else:
        assert first["status"] == "active"
        assert first["statusLabel"] == "Active"

    # Baseline and reassessment scenarios must be distinct
    base_scen = first["scenarios"]["bridgecheck"]
    back_scen = first["scenarios"]["bridgeback"]
    assert base_scen != back_scen
    assert first["bridgecheck"]["prompt"] != first["bridgeback"]["prompt"]

    # Real MockProvider findings must match validated Complete Insights contract
    insights = Complete.model_validate_json(json.dumps(first["insights"]))
    assert insights.topic == topic
    assert insights.language == lang
    assert insights.baseline.concept == first["bridgecheck"]["finding"]["concept"]["score"]
    assert insights.baseline.terminology == first["bridgecheck"]["finding"]["terminology"]["score"]
    assert insights.baseline.outcome == first["bridgecheck"]["finding"]["outcome"]
    assert insights.reassessment.concept == first["bridgeback"]["finding"]["concept"]["score"]
    assert insights.reassessment.terminology == first["bridgeback"]["finding"]["terminology"]["score"]
    assert insights.reassessment.outcome == first["bridgeback"]["finding"]["outcome"]
    assert first["bridgecheck"]["finding"]["provider"] == "synthetic-lookup"
    assert first["bridgeback"]["finding"]["provider"] == "synthetic-lookup"


def test_default_query_matches_osmosis_en():
    default = asyncio.run(_get("/offline-demo"))
    explicit = asyncio.run(_get("/offline-demo?topic=osmosis&lang=en"))
    assert default.status_code == 200
    assert explicit.status_code == 200
    assert default.json() == explicit.json()
    data = default.json()
    assert data["topic"] == "osmosis"
    assert data["language"] == "en"
    assert data["intervention"] == {
        "choice": "both",
        "format": "story",
        "completed": ["concept", "term_only"],
    }


@pytest.mark.parametrize(
    "query",
    [
        "?topic=biology",
        "?topic=binary_search",
        "?lang=fr",
        "?topic=ohms_law&lang=de",
        "?topic=",
        "?lang=",
    ],
)
def test_invalid_query_parameters_return_422(query):
    response = asyncio.run(_get(f"/offline-demo{query}"))
    assert response.status_code == 422


@pytest.mark.parametrize("topic,lang", ALL_COMBOS)
def test_scores_derive_from_mock_provider_not_hardcoded_outcomes(topic, lang, monkeypatch):
    calls = []
    real_provider = offline_demo.MockProvider

    class SpyProvider(real_provider):
        def extract(self, answers, reference):
            calls.append((answers.concept_id, answers.application, answers.terminology))
            return super().extract(answers, reference)

    monkeypatch.setattr(offline_demo, "MockProvider", SpyProvider)
    data = build_offline_demo(topic=topic, lang=lang)
    assert len(calls) == 2
    assert calls[0][0] == topic
    assert calls[1][0] == topic
    assert calls[0][1] == data["bridgecheck"]["responses"]["application"]
    assert calls[1][1] == data["bridgeback"]["responses"]["application"]
