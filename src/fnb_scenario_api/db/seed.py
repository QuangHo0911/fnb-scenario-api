from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..enums import MappingStatus
from ..normalize import normalize_category_key
from .models import Category, SourceCategoryMapping

# Phase 1 MVP: 3 core VN categories matching prompt & README examples.
# Phase 2 expands to full ~500+ GBP gcid:* taxonomy via POST /v1/categories/bulk-import.
CORE_VN_CATEGORIES: tuple[dict[str, str], ...] = (
    {
        "category_code": "gcid:cafe",
        "name_en": "Cafe",
        "name_vi": "Quán cà phê",
        "places_api_type": "cafe",
        "group_name": "food_and_drink",
        "source": "seed_core_vn",
    },
    {
        "category_code": "gcid:steak_house",
        "name_en": "Steak house",
        "name_vi": "Nhà hàng bít tết",
        "places_api_type": "steak_house",
        "group_name": "food_and_drink",
        "source": "seed_core_vn",
    },
    {
        "category_code": "gcid:live_music_bar",
        "name_en": "Live music bar",
        "name_vi": "Quán bar nhạc sống",
        "places_api_type": "live_music_venue",
        "group_name": "food_and_drink",
        "source": "seed_core_vn",
    },
)

CORE_VN_ALIASES: tuple[tuple[str, str], ...] = (
    ("gcid:cafe", "gcid:cafe"),
    ("Cafe", "gcid:cafe"),
    ("Coffee shop", "gcid:cafe"),
    ("Quán cà phê", "gcid:cafe"),
    ("Cà phê", "gcid:cafe"),
    ("gcid:steak_house", "gcid:steak_house"),
    ("Steak house", "gcid:steak_house"),
    ("Steakhouse", "gcid:steak_house"),
    ("Nhà hàng bít tết", "gcid:steak_house"),
    ("Quán bít tết", "gcid:steak_house"),
    ("gcid:live_music_bar", "gcid:live_music_bar"),
    ("Live music bar", "gcid:live_music_bar"),
    ("Quán bar nhạc sống", "gcid:live_music_bar"),
    ("Bar nhạc sống", "gcid:live_music_bar"),
)


def seed_core_vn_categories(session: Session) -> int:
    """Idempotently seed the 3 initial core VN F&B categories and their Google Maps aliases."""
    created = 0
    for item in CORE_VN_CATEGORIES:
        existing = session.get(Category, item["category_code"])
        if existing is None:
            session.add(Category(**item, is_active=True))
            created += 1

    session.flush()

    for raw_label, category_code in CORE_VN_ALIASES:
        norm = normalize_category_key(raw_label)
        stmt = select(SourceCategoryMapping).where(
            SourceCategoryMapping.platform == "google_maps",
            SourceCategoryMapping.raw_category_norm == norm,
        )
        if session.scalar(stmt) is None:
            session.add(
                SourceCategoryMapping(
                    platform="google_maps",
                    raw_category=raw_label,
                    raw_category_norm=norm,
                    category_code=category_code,
                    status=MappingStatus.APPROVED.value,
                    review_count=0,
                )
            )

    session.commit()
    return created
