from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .config import Settings, get_settings
from .db import Base, create_db_engine, create_session_factory, seed_core_vn_categories
from .routes import businesses, categories, health, ingestion, reviews, scenarios


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    engine = create_db_engine(cfg.database_url)
    session_factory = create_session_factory(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if cfg.auto_create_schema:
            Base.metadata.create_all(bind=engine)
        if cfg.auto_seed_categories:
            with session_factory() as session:
                seed_core_vn_categories(session)
        yield
        engine.dispose()

    app = FastAPI(
        title="fnb-scenario-api",
        version="0.1.0",
        description=(
            "API tổng hợp CX scenarios F&B tại HCM, HAN, DAD theo kiến trúc 2 lớp "
            "(raw_reviews -> scenario_reviews -> scenarios), chuẩn hóa tiếng Việt "
            "và danh mục Google Business Profile (gcid:*) động."
        ),
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.include_router(health.router)
    app.include_router(categories.router)
    app.include_router(reviews.router)
    app.include_router(businesses.router)
    app.include_router(ingestion.router)
    app.include_router(scenarios.router)
    return app


app = create_app()
