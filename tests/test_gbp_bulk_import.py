import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from fnb_scenario_api.config import Settings
from fnb_scenario_api.hard_gates import validate_category_code
from fnb_scenario_api.main import create_app

DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "fnb_scenario_api"
    / "db"
    / "data"
    / "gbp_fnb_categories.json"
)


def test_gbp_dataset_integrity_and_core_coverage():
    doc = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    assert doc["license"] == "CC BY 4.0"
    assert "lobstrio" in doc["source"]
    items = doc["items"]
    assert len(items) == doc["count"]
    assert len(items) >= 500

    codes = [validate_category_code(it["category_code"]) for it in items]
    assert len(codes) == len(set(codes))
    for required in (
        "gcid:cafe",
        "gcid:steak_house",
        "gcid:live_music_bar",
        "gcid:live_music_venue",
        "gcid:seafood_restaurant",
        "gcid:bubble_tea_store",
        "gcid:night_club",
        "gcid:japanese_izakaya_restaurant",
        "gcid:hot_pot_restaurant",
        "gcid:vietnamese_restaurant",
    ):
        assert required in codes


def test_gbp_bulk_import_idempotent_on_migrated_db(tmp_path: Path):
    db_file = tmp_path / "gbp_import.db"
    db_url = f"sqlite:///{db_file}"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")

    items = json.loads(DATASET_PATH.read_text(encoding="utf-8"))["items"]
    app = create_app(
        Settings(database_url=db_url, auto_create_schema=False, auto_seed_categories=True)
    )
    with TestClient(app) as client:
        # Initially only the 3 starter core VN categories exist
        initial = client.get("/v1/categories").json()
        assert len(initial) == 3

        # Run 1: creates all remaining 530, updates the 3 starter categories
        r1 = client.post(
            "/v1/categories/bulk-import",
            json={"items": items, "auto_create_aliases": True},
        )
        assert r1.status_code == 200, r1.text
        b1 = r1.json()
        assert b1["created"] == len(items) - 3
        assert b1["updated"] == 3
        assert b1["total_received"] == len(items)

        cats_after = client.get("/v1/categories").json()
        assert len(cats_after) == len(items)

        # Accent-insensitive Vietnamese search works across imported taxonomy
        hits = client.get("/v1/categories", params={"q": "hai san"}).json()
        assert any(c["category_code"] == "gcid:seafood_restaurant" for c in hits)

        # Run 2: 100% idempotent
        r2 = client.post(
            "/v1/categories/bulk-import",
            json={"items": items, "auto_create_aliases": True},
        )
        assert r2.status_code == 200, r2.text
        b2 = r2.json()
        assert b2["created"] == 0
        assert b2["updated"] == len(items)
        assert b2["aliases_created"] == 0
