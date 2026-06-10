from typing import Literal

from pydantic import BaseModel

from app.schemas.common import AccessibilityStatus

MatchType = Literal["contentId", "name_address_coordinate", "none"]


class PetTourDetailRequest(BaseModel):
    contentId: str | None = None
    title: str | None = None
    addr1: str | None = None
    mapX: float | None = None
    mapY: float | None = None


class PetTourDetailResponse(BaseModel):
    contentId: str | None
    matchType: MatchType
    matchConfidence: float
    petName: str | None
    relisMetm: str | None
    petAllowedStatus: AccessibilityStatus
    evidence: dict[str, str | None]

