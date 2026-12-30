from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from fnb_scenario_api.db.base import Base, create_db_engine, create_session_factory
from fnb_scenario_api.db.models import (
    Category,
    IngestionQuarantine,
    RawReview,
    Scenario,
    ScenarioReview,
    SourceCategoryMapping,
)
from fnb_scenario_api.db.seed import seed_core_vn_categories


def test_alembic_upgrade_downgrade_cycle(tmp_path: Path):
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file}"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        expected = set(Base.metadata.tables.keys())
        assert expected.issubset(tables)
        assert expected == {
            "categories",
            "source_category_mappings",
            "raw_reviews",
            "ingestion_quarantine",
            "scenarios",
            "scenario_reviews",
        }
        with engine.connect() as conn:
            mc = MigrationContext.configure(
                conn, opts={"compare_type": True, "compare_server_default": True}
            )
            assert compare_metadata(mc, Base.metadata) == []
            scm_fks = inspect(conn).get_foreign_keys("source_category_mappings")
            rr_fks = inspect(conn).get_foreign_keys("raw_reviews")
            assert scm_fks[0]["options"]["ondelete"] == "RESTRICT"
            assert rr_fks[0]["options"]["ondelete"] == "RESTRICT"
            scm_idx = {i["name"] for i in inspect(conn).get_indexes("source_category_mappings")}
            assert "ix_source_category_mappings_category_code" in scm_idx
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine = create_db_engine(db_url)
    try:
        tables_after_down = set(inspect(engine).get_table_names()) - {"alembic_version"}
        assert tables_after_down == set()
    finally:
        engine.dispose()

    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        tables_after_reup = set(inspect(engine).get_table_names())
        assert set(Base.metadata.tables.keys()).issubset(tables_after_reup)
    finally:
        engine.dispose()


def test_populated_upgrade_0001_to_0002_and_downgrade(tmp_path: Path):
    db_file = tmp_path / "populated_mig.db"
    db_url = f"sqlite:///{db_file}"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(cfg, "0001_initial_schema")
    eng = create_db_engine(db_url)
    sf = create_session_factory(eng)
    try:
        with sf() as s:
            seed_core_vn_categories(s)
            now_iso = "2026-12-29 12:00:00.000000"
            s.execute(
                text(
                    "INSERT INTO raw_reviews ("
                    "id, platform, place_id, business_name, location, district, address, "
                    "raw_category, raw_secondary_categories_json, primary_category_code, "
                    "secondary_category_codes_json, review_external_id, dedupe_key, text_original, "
                    "language, rating, published_at, fetched_at, quality_score, score_breakdown_json, "
                    "detected_aspects_json, detected_journey_stages_json, filter_status, "
                    "reject_reasons_json, created_at, updated_at"
                    ") VALUES ("
                    "'rev_pop_1', 'google_maps', NULL, 'Cafe A', 'HCM', NULL, NULL, "
                    "'Cafe', '[]', 'gcid:cafe', '[]', NULL, 'd_pop_1', 'Great coffee and staff.', "
                    "'unknown', 4, NULL, :now, 80, '{}', '[]', '[]', 'accepted', '[]', :now, :now"
                    ")"
                ),
                {"now": now_iso},
            )
            s.execute(
                text(
                    "INSERT INTO scenarios ("
                    "id, scenario_title, business_name, primary_category_code, "
                    "secondary_category_codes_json, location, district, scenario_description, "
                    "sentiment, rating_avg, aspects_json, journey_stages_json, "
                    "highlights_likes_json, highlights_dislikes_json, quality_score, "
                    "review_count_used, is_synthesized, source_platform, place_id, "
                    "published_from, published_to, created_at, updated_at"
                    ") VALUES ("
                    "'scn_pop_1', 'Good coffee scenario', 'Cafe A', 'gcid:cafe', "
                    "'[]', 'HCM', NULL, 'Good coffee and friendly staff. Quick service and fair price.', "
                    "'positive', NULL, '[]', '[]', '[]', '[]', 80, 1, 0, 'google_maps', NULL, "
                    "NULL, NULL, :now, :now"
                    ")"
                ),
                {"now": now_iso},
            )
            s.add(ScenarioReview(scenario_id="scn_pop_1", raw_review_id="rev_pop_1", role="primary"))
            s.add(
                IngestionQuarantine(
                    raw_review_id="rev_pop_1",
                    mapping_id=1,
                    platform="google_maps",
                    raw_category="Cafe",
                    reason="TEST",
                    status="resolved",
                )
            )
            s.commit()
    finally:
        eng.dispose()

    command.upgrade(cfg, "head")
    eng = create_db_engine(db_url)
    try:
        with eng.connect() as conn:
            assert conn.execute(text("PRAGMA foreign_key_check")).fetchall() == []
            assert conn.execute(text("SELECT COUNT(*) FROM scenarios")).scalar() == 1
            assert conn.execute(text("SELECT COUNT(*) FROM raw_reviews")).scalar() == 1
            assert conn.execute(text("SELECT COUNT(*) FROM scenario_reviews")).scalar() == 1
    finally:
        eng.dispose()

    command.downgrade(cfg, "0001_initial_schema")
    command.upgrade(cfg, "head")


def test_postgres_offline_sql_downgrade_fk_names(capsys):
    # NEW-02: offline PostgreSQL downgrade emits DROP CONSTRAINT for fk_*_categories (not *_fkey).
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", "postgresql://user:pass@localhost:5432/fnb_db")
    command.downgrade(cfg, "0002_hardening_constraints:0001_initial_schema", sql=True)
    sql_out = capsys.readouterr().out
    assert "DROP CONSTRAINT fk_raw_reviews_primary_category_code_categories" in sql_out
    assert "DROP CONSTRAINT fk_source_category_mappings_category_code_categories" in sql_out
    assert "_fkey" not in sql_out


def test_db_hardening_constraints_timezone_json_and_passive_deletes(tmp_path: Path):
    db_url = f"sqlite:///{tmp_path / 'constraints.db'}"
    eng = create_db_engine(db_url)
    Base.metadata.create_all(eng)
    sf = create_session_factory(eng)
    try:
        # CHK1-02: UTCDateTime converts +07:00 to aware UTC on SQLite round-trip.
        with sf() as s:
            s.add(Category(category_code="gcid:cafe", name_en="Cafe", name_vi="Cà phê"))
            dt_vn = datetime(2026, 12, 1, 17, 0, 0, tzinfo=timezone(timedelta(hours=7)))
            s.add(
                RawReview(
                    id="r_tz",
                    business_name="Cafe TZ",
                    location="HCM",
                    raw_category="Cafe",
                    primary_category_code="gcid:cafe",
                    dedupe_key="d_tz",
                    text_original="Nice coffee and fast service.",
                    published_at=dt_vn,
                    filter_status="accepted",
                    quality_score=80,
                )
            )
            s.commit()

        with sf() as s:
            r = s.get(RawReview, "r_tz")
            assert r is not None and r.published_at is not None
            assert r.published_at.tzinfo == UTC
            assert r.published_at == datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)
            assert r.created_at.tzinfo == UTC

        # CHK1-04: passive_deletes="all" raises DB IntegrityError instead of AssertionError.
        with sf() as s:
            s.add(
                Scenario(
                    id="s_fk",
                    scenario_title="Scenario FK test",
                    business_name="Cafe TZ",
                    primary_category_code="gcid:cafe",
                    location="HCM",
                    scenario_description="Good coffee and friendly staff. Quick service and fair price.",
                    sentiment="positive",
                    quality_score=80,
                    review_count_used=1,
                    is_synthesized=False,
                )
            )
            s.flush()
            s.add(ScenarioReview(scenario_id="s_fk", raw_review_id="r_tz", role="primary"))
            s.commit()

        with sf() as s:
            s.delete(s.get(RawReview, "r_tz"))
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()

        # CHK1-07: ON DELETE RESTRICT on raw_reviews.primary_category_code & source_category_mappings.category_code
        with sf() as s:
            s.add(
                SourceCategoryMapping(
                    platform="google_maps",
                    raw_category="Cafe",
                    raw_category_norm="cafe",
                    category_code="gcid:cafe",
                    status="approved",
                )
            )
            s.commit()
        with sf() as s:
            s.delete(s.get(Scenario, "s_fk"))
            s.commit()
        with sf() as s:
            s.delete(s.get(Category, "gcid:cafe"))
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()

        # CHK1-05: JSON(none_as_null=True) never persists JSON literal 'null'; UPDATE/Core None fails NOT NULL.
        with sf() as s:
            s.add(
                RawReview(
                    id="r_null_json",
                    business_name="Cafe Null",
                    location="HCM",
                    raw_category="Cafe",
                    dedupe_key="d_null_json",
                    text_original="Null json test",
                    score_breakdown_json=None,  # type: ignore[arg-type]
                )
            )
            s.commit()
            stored = s.execute(
                text("SELECT score_breakdown_json FROM raw_reviews WHERE id = 'r_null_json'")
            ).scalar()
            assert stored == "{}"
        with sf() as s:
            r_null = s.get(RawReview, "r_null_json")
            assert r_null is not None
            r_null.score_breakdown_json = None  # type: ignore[assignment]
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()
        with sf() as s:
            with pytest.raises(IntegrityError):
                s.execute(
                    RawReview.__table__.insert().values(
                        id="r_core_null",
                        platform="google_maps",
                        business_name="Cafe Null",
                        location="HCM",
                        raw_category="Cafe",
                        raw_secondary_categories_json=[],
                        secondary_category_codes_json=[],
                        dedupe_key="d_core_null",
                        text_original="Null json core",
                        language="en",
                        fetched_at=datetime.now(UTC),
                        sub_ratings_json={},
                        review_attributes_json={},
                        image_count=0,
                        quality_score=0,
                        score_breakdown_json=None,
                        detected_aspects_json=[],
                        detected_journey_stages_json=[],
                        filter_status="rejected",
                        reject_reasons_json=[],
                        created_at=datetime.now(UTC),
                        updated_at=datetime.now(UTC),
                    )
                )
            s.rollback()

        # CHK1-06: CHECK constraints reject invalid location/rating/quality_score/status/counts/synth.
        with sf() as s:
            s.add(
                RawReview(
                    id="r_bad_chk",
                    business_name="Bad",
                    location="SGN",
                    raw_category="Cafe",
                    dedupe_key="d_bad_chk",
                    text_original="Bad loc",
                    rating=99,
                    quality_score=-5,
                    filter_status="bogus",
                )
            )
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()

        with sf() as s:
            s.add(
                Scenario(
                    id="s_bad_chk",
                    scenario_title="Bad synth scenario",
                    business_name="Cafe TZ",
                    primary_category_code="gcid:cafe",
                    location="HCM",
                    scenario_description="Good coffee and friendly staff. Quick service and fair price.",
                    sentiment="positive",
                    quality_score=80,
                    review_count_used=1,
                    is_synthesized=True,
                )
            )
            with pytest.raises(IntegrityError):
                s.commit()
            s.rollback()
    finally:
        eng.dispose()
