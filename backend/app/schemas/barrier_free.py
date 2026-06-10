from pydantic import BaseModel, Field

from app.schemas.common import AccessibilityStatus


class BarrierFreeSearchRequest(BaseModel):
    mapX: float | None = None
    mapY: float | None = None
    radius: int = Field(default=3000, ge=1)
    numOfRows: int = Field(default=20, ge=1, le=500)
    keyword: str | None = None



class BarrierFreePlace(BaseModel):
    contentId: str
    contentTypeId: str | None = None
    title: str
    addr1: str | None = None
    mapX: float | None = None
    mapY: float | None = None
    distance: int | None = None


class BarrierFreeSearchResponse(BaseModel):
    places: list[BarrierFreePlace]


class BarrierFreeDetailRequest(BaseModel):
    contentId: str = Field(min_length=1)


class BarrierFreeNormalized(BaseModel):
    routeStatus: AccessibilityStatus
    elevatorStatus: AccessibilityStatus
    restroomStatus: AccessibilityStatus
    babycarStatus: AccessibilityStatus


class BarrierFreeEvidence(BaseModel):
    route: str | None = None
    elevator: str | None = None
    restroom: str | None = None
    babycar: str | None = None


class BarrierFreeDetailResponse(BaseModel):
    contentId: str
    route: str | None = None
    elevator: str | None = None
    restroom: str | None = None
    babycar: str | None = None
    normalized: BarrierFreeNormalized
    evidence: BarrierFreeEvidence
