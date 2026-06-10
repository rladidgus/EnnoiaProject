import logging
from fastapi import APIRouter

from app.core.settings import settings
from app.schemas.barrier_free import (
    BarrierFreeDetailRequest,
    BarrierFreeDetailResponse,
    BarrierFreePlace,
    BarrierFreeSearchRequest,
    BarrierFreeSearchResponse,
)
from app.services.normalization import normalize_accessibility_text
from app.tools.kto_client import KtoClient

logger = logging.getLogger("app")


router = APIRouter()

barrier_free_client = KtoClient(
    service_key=settings.kto_barrier_free_service_key,
    base_url="http://apis.data.go.kr/B551011/KorWithService2",
)


def should_use_keyword_search(keyword: str | None) -> bool:
    if not keyword:
        return False

    keyword = keyword.strip()
    if not keyword:
        return False

    regional_suffixes = ("역", "동", "구", "시", "군", "읍", "면", "리")
    if keyword.endswith(regional_suffixes):
        return False

    return True


@router.post("/search", response_model=BarrierFreeSearchResponse)
async def search_barrier_free_places(
    request: BarrierFreeSearchRequest,
) -> BarrierFreeSearchResponse:
    try:
        if should_use_keyword_search(request.keyword):
            params = {
                "MobileOS": "ETC",
                "MobileApp": "EnnoiaApp",
                "keyword": request.keyword,
                "numOfRows": min(request.numOfRows, 20),
                "pageNo": 1,
            }
            response = await barrier_free_client.get("searchKeyword2", params)
        else:
            if request.mapX is None or request.mapY is None:
                return BarrierFreeSearchResponse(places=[])
            params = {
                "MobileOS": "ETC",
                "MobileApp": "EnnoiaApp",
                "mapX": request.mapX,
                "mapY": request.mapY,
                "radius": request.radius,
                "numOfRows": min(request.numOfRows, 20),
                "pageNo": 1,
            }
            response = await barrier_free_client.get("locationBasedList2", params)
        print(f"KTO Search Response: {response}", flush=True)
        body = response.get("response", {}).get("body", {})
        if not body:
            return BarrierFreeSearchResponse(places=[])

        items_container = body.get("items", {})
        if not items_container or not isinstance(items_container, dict):
            return BarrierFreeSearchResponse(places=[])

        items = items_container.get("item", [])
        if isinstance(items, dict):
            items = [items]

        places = []
        for item in items:
            places.append(
                BarrierFreePlace(
                    contentId=str(item.get("contentid")),
                    contentTypeId=str(item.get("contenttypeid")) if item.get("contenttypeid") else None,
                    title=str(item.get("title")),
                    addr1=str(item.get("addr1")) if item.get("addr1") else None,
                    mapX=float(item.get("mapx")) if item.get("mapx") else None,
                    mapY=float(item.get("mapy")) if item.get("mapy") else None,
                    distance=int(float(item.get("dist"))) if item.get("dist") else None,
                )
            )
        return BarrierFreeSearchResponse(places=places)
    except Exception as e:
        logger.exception("Error in search_barrier_free_places")
        return BarrierFreeSearchResponse(places=[])


@router.post("/detail", response_model=BarrierFreeDetailResponse)
async def get_barrier_free_detail(
    request: BarrierFreeDetailRequest,
) -> BarrierFreeDetailResponse:
    try:
        params = {
            "MobileOS": "ETC",
            "MobileApp": "EnnoiaApp",
            "contentId": request.contentId,
        }
        response = await barrier_free_client.get("detailWithTour2", params)
        body = response.get("response", {}).get("body", {})
        items_container = body.get("items", {}) if body else {}
        items = items_container.get("item", []) if isinstance(items_container, dict) else []
        if isinstance(items, dict):
            items = [items]

        if items:
            item = items[0]
            fields = {
                "route": item.get("route"),
                "elevator": item.get("elevator"),
                "restroom": item.get("restroom"),
                "babycar": item.get("stroller") or item.get("babycar"),
            }
        else:
            fields = {"route": None, "elevator": None, "restroom": None, "babycar": None}
    except Exception as e:
        logger.exception("Error in get_barrier_free_detail")
        fields = {"route": None, "elevator": None, "restroom": None, "babycar": None}

    return BarrierFreeDetailResponse(
        contentId=request.contentId,
        route=fields["route"],
        elevator=fields["elevator"],
        restroom=fields["restroom"],
        babycar=fields["babycar"],
        normalized={
            "routeStatus": normalize_accessibility_text(fields["route"]),
            "elevatorStatus": normalize_accessibility_text(fields["elevator"]),
            "restroomStatus": normalize_accessibility_text(fields["restroom"]),
            "babycarStatus": normalize_accessibility_text(fields["babycar"]),
        },
        evidence=fields,
    )
