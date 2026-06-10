from app.services.scoring import score_accessibility


def test_score_excludes_required_unavailable_condition() -> None:
    result = score_accessibility(
        ["restroom"],
        {
            "route": "가능",
            "elevator": "가능",
            "restroom": "불가",
            "babycar": "확인 필요",
            "pet": "확인 필요",
        },
    )

    assert result["excluded"] is True
    assert result["visitLevel"] == "추천 제외"


def test_score_maps_alias_required_conditions() -> None:
    result = score_accessibility(
        ["pet_allowed", "장애인 화장실"],
        {
            "route": "가능",
            "elevator": "가능",
            "restroom": "가능",
            "babycar": "확인 필요",
            "pet": "불가",
        },
    )

    assert result["excluded"] is True
    assert result["excludeReason"] == "필수 조건 'pet'이 불가로 확인되었습니다."


def test_score_strict_required_only_excludes_confirmation_needed() -> None:
    result = score_accessibility(
        ["restroom"],
        {
            "route": "가능",
            "elevator": "가능",
            "restroom": "확인 필요",
            "babycar": "가능",
            "pet": "가능",
        },
        strict_required_only=True,
    )

    assert result["excluded"] is True
    assert result["visitLevel"] == "추천 제외"
    assert result["missingFields"] == ["restroom"]


def test_score_strict_required_only_allows_limited_pet_condition() -> None:
    result = score_accessibility(
        ["pet_allowed"],
        {
            "route": "확인 필요",
            "elevator": "확인 필요",
            "restroom": "확인 필요",
            "babycar": "확인 필요",
            "pet": "제한적 가능",
        },
        strict_required_only=True,
    )

    assert result["excluded"] is False
    assert result["visitLevel"] == "방문 전 확인 필요"
