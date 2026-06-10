import json

from fastapi import APIRouter

from app.schemas.accessibility import ScoreAccessibilityRequest, ScoreAccessibilityResponse
from app.services.scoring import score_accessibility

router = APIRouter()


def parse_required_conditions(value: list[str] | dict[str, str] | str) -> list[str]:
    if isinstance(value, dict):
        return list(value.keys())
    if isinstance(value, list):
        return value
    if not value.strip():
        return []

    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return [condition.strip() for condition in value.split(",") if condition.strip()]

    if isinstance(parsed, dict):
        return list(parsed.keys())
    if isinstance(parsed, list):
        return [str(condition) for condition in parsed]
    if isinstance(parsed, str) and parsed.strip():
        return [parsed.strip()]
    return []


def parse_statuses(value: dict[str, str] | str) -> dict[str, str]:
    if isinstance(value, dict):
        return value
    if not value.strip():
        return {}

    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return {}

    if not isinstance(parsed, dict):
        return {}
    return {str(key): str(status) for key, status in parsed.items()}


def parse_bool(value: bool | str) -> bool:
    if isinstance(value, bool):
        return value
    return value.strip().lower() in ("true", "1", "yes", "y")


@router.post("/score", response_model=ScoreAccessibilityResponse)
async def score(request: ScoreAccessibilityRequest) -> ScoreAccessibilityResponse:
    req_conds = parse_required_conditions(request.requiredConditions)
    statuses = parse_statuses(request.statuses)
    strict_required_only = parse_bool(request.strictRequiredOnly)
    result = score_accessibility(req_conds, statuses, strict_required_only)
    return ScoreAccessibilityResponse(**result)
