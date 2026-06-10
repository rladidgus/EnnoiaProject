from typing import Literal

AccessibilityStatus = Literal["가능", "제한적 가능", "확인 필요", "불가"]
VisitLevel = Literal[
    "안심 방문 가능",
    "동행 시 방문 가능",
    "부분 방문 가능",
    "방문 전 확인 필요",
    "추천 제외",
]

