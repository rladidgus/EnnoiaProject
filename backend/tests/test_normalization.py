from app.services.normalization import normalize_accessibility_text


def test_normalize_empty_text_requires_confirmation() -> None:
    assert normalize_accessibility_text(None) == "확인 필요"
    assert normalize_accessibility_text("") == "확인 필요"


def test_normalize_negative_has_priority() -> None:
    assert normalize_accessibility_text("장애인 화장실 없음") == "불가"


def test_normalize_positive_text() -> None:
    assert normalize_accessibility_text("주출입구에 경사로가 설치되어 있음") == "가능"

