from pydantic import BaseModel

from app.schemas.common import AccessibilityStatus, VisitLevel


class ScoreAccessibilityRequest(BaseModel):
    requiredConditions: list[str] | dict[str, str] | str = []
    statuses: dict[str, str] | str
    strictRequiredOnly: bool | str = False


class ScoreAccessibilityResponse(BaseModel):
    score: int
    visitLevel: VisitLevel
    riskFactors: list[str]
    bestFor: list[str]
    missingFields: list[str]
    excluded: bool
    excludeReason: str | None
