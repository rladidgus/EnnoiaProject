from app.schemas.common import AccessibilityStatus

WEIGHTS = {
    "route": 25,
    "elevator": 20,
    "restroom": 25,
    "babycar": 15,
    "pet": 15,
}

STATUS_RATIOS: dict[AccessibilityStatus, float] = {
    "가능": 1.0,
    "제한적 가능": 0.6,
    "확인 필요": 0.3,
    "불가": 0.0,
}

RISK_MESSAGES = {
    "route": "진입로 또는 경사로 정보는 방문 전 확인이 필요합니다.",
    "elevator": "엘리베이터 또는 리프트 정보는 방문 전 확인이 필요합니다.",
    "restroom": "장애인 화장실 정보는 방문 전 확인이 필요합니다.",
    "babycar": "유모차 또는 휠체어 대여 여부는 방문 전 확인이 필요합니다.",
    "pet": "반려동물 동반 가능 구역과 제한사항은 방문 전 확인이 필요합니다.",
}

BEST_FOR_BY_CONDITION = {
    "route": "휠체어 이용자",
    "elevator": "휠체어 이용자",
    "restroom": "고령자",
    "babycar": "영유아 동반자",
    "pet": "반려동물 동반자",
}


KEY_MAPPING = {
    "routeStatus": "route",
    "elevatorStatus": "elevator",
    "restroomStatus": "restroom",
    "babycarStatus": "babycar",
    "petAllowedStatus": "pet",
    "route": "route",
    "elevator": "elevator",
    "restroom": "restroom",
    "babycar": "babycar",
    "pet": "pet",
}

CONDITION_KEYWORDS = {
    "route": (
        "route",
        "ramp",
        "entrance",
        "low_walking_burden",
        "short_distance",
        "경사로",
        "진입로",
        "이동 부담",
        "짧은 이동",
        "보행",
    ),
    "elevator": (
        "elevator",
        "lift",
        "엘리베이터",
        "승강기",
        "리프트",
    ),
    "restroom": (
        "restroom",
        "toilet",
        "bathroom",
        "장애인 화장실",
        "화장실",
    ),
    "babycar": (
        "babycar",
        "stroller",
        "wheelchair_rental",
        "유모차",
        "휠체어 대여",
        "대여",
    ),
    "pet": (
        "pet",
        "pet_allowed",
        "dog",
        "companion_animal",
        "반려동물",
        "강아지",
        "애견",
    ),
}


def normalize_condition_key(condition: str) -> str | None:
    condition_text = condition.strip().lower()
    for standard_key, keywords in CONDITION_KEYWORDS.items():
        if any(keyword.lower() in condition_text for keyword in keywords):
            return standard_key
    return None


def strict_condition_satisfied(condition: str, status: str) -> bool:
    if condition == "pet":
        return status in ("가능", "제한적 가능")
    return status == "가능"


def score_accessibility(
    required_conditions: list[str],
    statuses: dict[str, str],
    strict_required_only: bool = False,
) -> dict[str, object]:
    # Normalize statuses
    normalized_statuses = {}
    for k, v in statuses.items():
        standard_key = KEY_MAPPING.get(k)
        if standard_key and v in ("가능", "제한적 가능", "확인 필요", "불가"):
            normalized_statuses[standard_key] = v

    normalized_required = []
    for condition in required_conditions:
        normalized_condition = normalize_condition_key(condition)
        if normalized_condition and normalized_condition not in normalized_required:
            normalized_required.append(normalized_condition)

    excluded_condition = next(
        (condition for condition in normalized_required if normalized_statuses.get(condition) == "불가"),
        None,
    )
    strict_excluded_condition = next(
        (
            condition
            for condition in normalized_required
            if strict_required_only
            and not strict_condition_satisfied(
                condition,
                normalized_statuses.get(condition, "확인 필요"),
            )
        ),
        None,
    )

    score = 0
    for condition, weight in WEIGHTS.items():
        status = normalized_statuses.get(condition, "확인 필요")
        score += round(weight * STATUS_RATIOS[status])

    missing_fields = [
        condition
        for condition in WEIGHTS
        if normalized_statuses.get(condition, "확인 필요") == "확인 필요"
    ]

    risk_factors = [
        RISK_MESSAGES[condition]
        for condition in WEIGHTS
        for status in [normalized_statuses.get(condition, "확인 필요")]
        if condition in RISK_MESSAGES and status in ("제한적 가능", "확인 필요")
    ]

    best_for = sorted(
        {
            BEST_FOR_BY_CONDITION[condition]
            for condition, status in normalized_statuses.items()
            if condition in BEST_FOR_BY_CONDITION and status == "가능"
        }
    )

    if excluded_condition:
        visit_level = "추천 제외"
        excluded = True
        exclude_reason = f"필수 조건 '{excluded_condition}'이 불가로 확인되었습니다."
    elif strict_excluded_condition:
        visit_level = "추천 제외"
        excluded = True
        exclude_reason = f"필수 조건 '{strict_excluded_condition}'이 가능으로 확인되지 않았습니다."
    elif score >= 85:
        visit_level = "안심 방문 가능"
        excluded = False
        exclude_reason = None
    elif score >= 70:
        visit_level = "동행 시 방문 가능"
        excluded = False
        exclude_reason = None
    elif score >= 55:
        visit_level = "부분 방문 가능"
        excluded = False
        exclude_reason = None
    else:
        visit_level = "방문 전 확인 필요"
        excluded = False
        exclude_reason = None

    return {
        "score": min(score, 100),
        "visitLevel": visit_level,
        "riskFactors": risk_factors,
        "bestFor": best_for,
        "missingFields": missing_fields,
        "excluded": excluded,
        "excludeReason": exclude_reason,
    }
