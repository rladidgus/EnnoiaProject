from fastapi.testclient import TestClient

from app.main import app
from app.api.routes.barrier_free import should_use_keyword_search

client = TestClient(app)


def test_resolve_location_fallback() -> None:
    response = client.post("/tools/location/resolve", json={"locationText": "서울역"})
    assert response.status_code == 200
    data = response.json()
    assert data["locationText"] == "서울역"
    assert data["mapX"] == 126.9707
    assert data["mapY"] == 37.5547
    assert data["source"] == "fallback"


def test_resolve_yongsan_and_war_memorial_fallbacks() -> None:
    yongsan_response = client.post("/tools/location/resolve", json={"locationText": "용산역"})
    assert yongsan_response.status_code == 200
    yongsan_data = yongsan_response.json()
    assert yongsan_data["source"] == "fallback"
    assert yongsan_data["mapX"] == 126.9646
    assert yongsan_data["mapY"] == 37.5299

    memorial_response = client.post("/tools/location/resolve", json={"locationText": "전쟁기념관"})
    assert memorial_response.status_code == 200
    memorial_data = memorial_response.json()
    assert memorial_data["source"] == "fallback"
    assert memorial_data["mapX"] == 126.9770
    assert memorial_data["mapY"] == 37.5369


def test_resolve_location_unknown() -> None:
    # If Kakao key is valid, it might resolve, otherwise it should fail/fallback gracefully
    response = client.post("/tools/location/resolve", json={"locationText": "이세상에없는주소지123"})
    assert response.status_code == 200
    data = response.json()
    assert data["locationText"] == "이세상에없는주소지123"
    # Should either resolve (if Kakao API works and returns something) or fail gracefully
    assert data["source"] in ("kakao_local", "failed", "fallback")


def test_score_accessibility() -> None:
    payload = {
        "requiredConditions": ["route", "restroom"],
        "statuses": {
            "route": "가능",
            "elevator": "가능",
            "restroom": "가능",
            "babycar": "가능",
            "pet": "가능",
        },
    }
    response = client.post("/tools/accessibility/score", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "score" in data
    assert data["visitLevel"] == "안심 방문 가능"
    assert data["missingFields"] == []
    assert data["excluded"] is False


def test_score_accessibility_accepts_stringified_connector_values() -> None:
    payload = {
        "requiredConditions": "[\"restroom\"]",
        "statuses": "{\"route\":\"가능\",\"elevator\":\"가능\",\"restroom\":\"확인 필요\",\"babycar\":\"가능\",\"pet\":\"가능\"}",
        "strictRequiredOnly": "true",
    }
    response = client.post("/tools/accessibility/score", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["visitLevel"] == "추천 제외"
    assert data["excluded"] is True
    assert data["excludeReason"] == "필수 조건 'restroom'이 가능으로 확인되지 않았습니다."


def test_barrier_free_search_real() -> None:
    # Seoul Station coordinates
    payload = {
        "mapX": 126.9707,
        "mapY": 37.5547,
        "radius": 1000,
        "numOfRows": 5,
    }
    response = client.post("/tools/barrier-free/search", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "places" in data
    # Real API might return places if service key is active and valid
    if data["places"]:
        place = data["places"][0]
        assert "contentId" in place
        assert "title" in place


def test_barrier_free_search_accepts_keyword_without_coordinates() -> None:
    payload = {
        "mapX": None,
        "mapY": None,
        "radius": 1000,
        "numOfRows": "20",
        "keyword": "동대문디자인플라자",
    }
    response = client.post("/tools/barrier-free/search", json=payload)
    assert response.status_code == 200
    assert "places" in response.json()


def test_barrier_free_search_returns_empty_without_keyword_or_coordinates() -> None:
    payload = {
        "mapX": None,
        "mapY": None,
        "radius": 1000,
        "numOfRows": 20,
        "keyword": None,
    }
    response = client.post("/tools/barrier-free/search", json=payload)
    assert response.status_code == 200
    assert response.json() == {"places": []}


def test_pet_tour_detail_fallback() -> None:
    # Try searching for a place that won't match to verify fallback output
    payload = {
        "contentId": "invalid_id_99999",
        "title": "가상테스트관광지123",
    }
    response = client.post("/tools/pet-tour/detail", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["matchType"] == "none"
    assert data["petAllowedStatus"] == "확인 필요"


def test_keyword_search_ignores_station_or_region_anchors() -> None:
    assert should_use_keyword_search("전쟁기념관") is True
    assert should_use_keyword_search("서울역") is False
    assert should_use_keyword_search("부산역") is False
    assert should_use_keyword_search("강남구") is False
