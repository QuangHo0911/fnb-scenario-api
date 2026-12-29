from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..schemas import RawReviewIngestItem


class BaseReviewAdapter(ABC):
    """Chuẩn chuyển đổi payload thô (đã bỏ PII tác giả) từ nguồn review về RawReviewIngestItem."""

    platform: str = "google_maps"

    @abstractmethod
    def to_ingest_item(self, raw_record: dict[str, Any]) -> RawReviewIngestItem:
        """Convert 1 raw record into a validated, PII-free RawReviewIngestItem."""
