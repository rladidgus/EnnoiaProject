from app.schemas.common import AccessibilityStatus

POSITIVE_KEYWORDS = ("있음", "설치", "가능", "이용 가능", "대여 가능", "구비", "마련")
LIMITED_KEYWORDS = ("일부", "보조", "문의", "제한", "사전", "조건부", "보호자")
NEGATIVE_KEYWORDS = ("없음", "불가", "미설치", "이용 불가", "대여 불가")


def normalize_accessibility_text(text: str | None) -> AccessibilityStatus:
    if text is None or text.strip() == "":
        return "확인 필요"

    if any(keyword in text for keyword in NEGATIVE_KEYWORDS):
        return "불가"
    if any(keyword in text for keyword in LIMITED_KEYWORDS):
        return "제한적 가능"
    if any(keyword in text for keyword in POSITIVE_KEYWORDS):
        return "가능"
    return "확인 필요"


def normalize_pet_text(text: str | None) -> AccessibilityStatus:
    return normalize_accessibility_text(text)

