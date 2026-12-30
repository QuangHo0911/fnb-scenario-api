from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from fnb_scenario_api.adapters import (
    GoogleMapsReviewAdapter,
    canonicalize_google_maps_url,
    strip_author_pii_fields,
)
from fnb_scenario_api.connectors.google_maps_client import (
    SourceBlockedError,
    detect_block_signal,
    fetch_public_place_page,
    load_snapshot_reviews,
    parse_preview_place_rpc,
)


def test_strip_author_pii_fields_and_verbatim_mapping():
    adapter = GoogleMapsReviewAdapter(
        place_defaults={
            "business_name": "The Workshop Coffee",
            "place_id": "ChIJdyfroEYvdTER2m7eTz44Bns",
            "business_url_raw": (
                "https://www.google.com/maps/place/The+Workshop+Coffee/"
                "@10.7734764,106.7056037,17z/data=!3m1!4b1"
                "?hl=en-US&entry=ttu&g_ep=abc&utm_source=share&fbclid=xyz#reviews"
            ),
            "location": "HCM",
            "district": "Quận 1",
            "raw_category": "Cafe",
            "raw_secondary_categories": ["Brunch restaurant", "Coffee shop"],
        }
    )
    raw = {
        "author_name": "Should Be Stripped",
        "profile_url": "https://www.google.com/maps/contrib/123456",
        "avatar_url": "https://lh3.googleusercontent.com/avatar.png",
        "reviewer_id": "rev_uid_999",
        "user_id": "uid_888",
        "data_review_id": "dom_id_777",
        "rating": 5,
        "published_at_raw": "a week ago",
        "text_original": "Exact raw text.\nSecond line untouched!",
    }
    stripped = strip_author_pii_fields(raw)
    assert "author_name" not in stripped
    assert "profile_url" not in stripped
    assert "avatar_url" not in stripped
    assert "reviewer_id" not in stripped
    assert "user_id" not in stripped
    assert "data_review_id" not in stripped

    item = adapter.to_ingest_item(raw)
    assert item.business_id == "ChIJdyfroEYvdTER2m7eTz44Bns"
    assert item.business_url == (
        "https://www.google.com/maps/place/The+Workshop+Coffee/@10.7734764,106.7056037,17z/data=!3m1!4b1"
    )
    # Relative date text MUST NOT be fabricated into an ISO timestamp.
    assert item.published_at is None
    assert item.review_external_id is None
    assert item.text_original == "Exact raw text.\nSecond line untouched!"
    assert item.rating == 5


def test_iso_published_at_parsed_when_explicit():
    adapter = GoogleMapsReviewAdapter(
        place_defaults={
            "business_name": "Cafe ISO",
            "location": "HAN",
            "raw_category": "Cafe",
        }
    )
    item = adapter.to_ingest_item(
        {
            "rating": 4,
            "published_at": "2026-12-20T10:15:00Z",
            "text_original": "Good coffee and helpful staff at the counter.",
        }
    )
    assert item.published_at == datetime(2026, 12, 20, 10, 15, tzinfo=UTC)


def test_canonicalize_url_blocks_sensitive_params():
    with pytest.raises(ValueError):
        canonicalize_google_maps_url("https://www.google.com/maps/place/Test/?api_key=SECRET")


def test_parse_preview_place_rpc_minimal():
    payload = ')]}\'\n[null,[],null,null,null,null,[null,null,null,null,[null,null,null,null,null,null,null,4.4],null,null,null,null,null,null,"The Workshop Coffee",null,["Cafe","Coffee shop"]'
    # Pad to index 78
    arr = [None] * 80
    arr[4] = [None] * 7 + [4.4]
    arr[11] = "The Workshop Coffee"
    arr[13] = ["Cafe", "Brunch restaurant"]
    arr[39] = "Tầng 2, 27 Ngô Đức Kế, Sài Gòn, Hồ Chí Minh 700000, Vietnam"
    arr[78] = "ChIJdyfroEYvdTER2m7eTz44Bns"
    import json

    raw = ")]}'\n" + json.dumps([None] * 6 + [arr])
    parsed = parse_preview_place_rpc(raw)
    assert parsed["business_name"] == "The Workshop Coffee"
    assert parsed["place_id"] == "ChIJdyfroEYvdTER2m7eTz44Bns"
    assert parsed["raw_category"] == "Cafe"
    assert parsed["raw_secondary_categories"] == ["Brunch restaurant"]
    assert parsed["overall_rating"] == 4.4


def test_detect_block_signal_and_fail_closed_fetch():
    assert detect_block_signal(status_code=429, final_url="https://www.google.com/maps") is not None
    assert detect_block_signal(final_url="https://www.google.com/sorry/index?continue=x") is not None
    assert detect_block_signal(body_text="Please verify you are human to continue") is not None
    assert detect_block_signal(body_text="You're seeing a limited view of Google Maps") is not None
    assert detect_block_signal(status_code=200, final_url="https://www.google.com/maps", body_text="Cafe") is None

    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Too many requests")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(SourceBlockedError) as exc:
            fetch_public_place_page("https://www.google.com/maps/place/Test", client=client)
        assert "429" in exc.value.reason
    finally:
        client.close()


def test_strip_author_pii_fields_recursive_normalized_and_non_string_keys():
    raw = {
        "authorName": "Synthetic Name",
        "profilePhotoUrl": "https://example.test/avatar.png",
        "data-review-id": "dom-123",
        "contrib_id": "cid-456",
        "contributor_url": "https://example.test/c/1",
        "avatar": "https://example.test/a.png",
        123: "keep_scalar",
        456: {"reviewerId": "drop-nested-int-key", "note": "ok"},
        "meta": {
            "author_name": "Drop Nested",
            "userId": "u-1",
            "kept": True,
            "nested_list": [
                {"profileUrl": "https://example.test/u", "score": 5},
                ("keep", {"AUTHOR_URL": "https://example.test/a", "ok": 1}),
            ],
        },
        "text_original": "Clean review body",
    }
    cleaned = strip_author_pii_fields(raw)
    assert cleaned == {
        123: "keep_scalar",
        456: {"note": "ok"},
        "meta": {
            "kept": True,
            "nested_list": [
                {"score": 5},
                ("keep", {"ok": 1}),
            ],
        },
        "text_original": "Clean review body",
    }
    # Original input dict must not be mutated
    assert "authorName" in raw
    assert "author_name" in raw["meta"]


def test_adapter_rejects_string_secondary_categories_and_attaches_utc_to_naive_iso():
    adapter = GoogleMapsReviewAdapter(
        place_defaults={
            "business_name": "Synthetic Cafe",
            "location": "HCM",
            "raw_category": "Cafe",
        }
    )
    item = adapter.to_ingest_item(
        {
            "rating": 5,
            "published_at": "2026-12-20",
            "text_original": "Clean coffee and fast counter service.",
        }
    )
    assert item.published_at == datetime(2026, 12, 20, 0, 0, tzinfo=UTC)

    with pytest.raises(ValueError, match="raw_secondary_categories"):
        adapter.to_ingest_item(
            {
                "rating": 5,
                "raw_secondary_categories": "Bakery",
                "text_original": "Clean coffee and fast counter service.",
            }
        )


def test_detect_block_signal_hardening_and_query_stripping():
    # 401 and 451 must block and strip query strings from echoed URL
    reason_401 = detect_block_signal(
        status_code=401,
        final_url="https://www.google.com/maps/place/Test?token=SECRET_Q&foo=bar",
    )
    assert reason_401 is not None
    assert "401" in reason_401
    assert "SECRET_Q" not in reason_401
    assert "https://www.google.com/maps/place/Test" in reason_401

    reason_451 = detect_block_signal(
        status_code=451,
        final_url="https://www.google.com/maps/place/Test?sig=XYZ",
    )
    assert reason_451 is not None
    assert "451" in reason_451
    assert "XYZ" not in reason_451

    # accounts.google.com & consent.google.com redirects must block without echoing query string
    for host in ("accounts.google.com", "consent.google.com"):
        reason = detect_block_signal(
            status_code=200,
            final_url=f"https://{host}/ServiceLogin?continue=SECRET_CONT",
        )
        assert reason is not None
        assert host in reason
        assert "SECRET_CONT" not in reason

    # HTML-escaped limited view beyond 20 KB must still be detected
    padded_body = ("<div>ok</div>" * 3000) + "<p>You&#39;re seeing a limited view of Google Maps</p>"
    assert len(padded_body) > 35_000
    reason_html = detect_block_signal(status_code=200, body_text=padded_body)
    assert reason_html is not None
    assert "limited view" in reason_html.lower()

    # fetch_public_place_page strips query string from SourceBlockedError.url too
    def handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="Forbidden")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(SourceBlockedError) as exc:
            fetch_public_place_page("https://www.google.com/maps/place/Test?key=SECRET", client=client)
        assert "SECRET" not in exc.value.reason
        assert "SECRET" not in (exc.value.url or "")
    finally:
        client.close()


def test_load_snapshot_reviews_rejects_non_positive_max_reviews(tmp_path: Path):
    snap = tmp_path / "snap.json"
    snap.write_text('{"place": {}, "reviews": []}', encoding="utf-8")
    for bad in (0, -1, False):
        with pytest.raises(ValueError, match="max_reviews"):
            load_snapshot_reviews(snap, max_reviews=bad)
