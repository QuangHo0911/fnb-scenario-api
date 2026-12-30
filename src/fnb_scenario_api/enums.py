from __future__ import annotations

from enum import StrEnum


class LocationCode(StrEnum):
    HCM = "HCM"
    HAN = "HAN"
    DAD = "DAD"


class Sentiment(StrEnum):
    NEGATIVE = "negative"
    MIXED = "mixed"
    POSITIVE = "positive"


class ReviewLanguage(StrEnum):
    VI = "vi"
    EN = "en"
    MIXED = "mixed"
    ZH = "zh"
    JA = "ja"
    KO = "ko"
    DE = "de"
    FR = "fr"
    RU = "ru"
    TH = "th"
    OTHER = "other"
    UNKNOWN = "unknown"


class TranslationStatus(StrEnum):
    NOT_NEEDED = "not_needed"
    PENDING = "pending"
    TRANSLATED = "translated"


class ReviewFilterStatus(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    QUARANTINED = "quarantined"


class MappingStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    IGNORED = "ignored"


class QuarantineStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    IGNORED = "ignored"


class ScenarioReviewRole(StrEnum):
    PRIMARY = "primary"
    SUPPORTING = "supporting"
    CONTRAST = "contrast"


class AspectTag(StrEnum):
    FOOD_QUALITY = "food_quality"
    BEVERAGE = "beverage"
    SERVICE = "service"
    WAIT_TIME = "wait_time"
    AMBIENCE = "ambience"
    MUSIC_ACOUSTIC = "music_acoustic"
    PRICING_VALUE = "pricing_value"
    SEATING_FLOW = "seating_flow"
    HYGIENE = "hygiene"
    RESERVATION = "reservation"


class JourneyStage(StrEnum):
    DISCOVERY = "discovery"
    ARRIVAL_GREETING = "arrival_greeting"
    SEATING = "seating"
    ORDERING = "ordering"
    WAITING = "waiting"
    CONSUMPTION = "consumption"
    AMBIENCE_LIVE = "ambience_live"
    PAYMENT = "payment"
    DEPARTURE = "departure"
    POST_VISIT = "post_visit"
