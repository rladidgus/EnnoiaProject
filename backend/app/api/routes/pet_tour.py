from fastapi import APIRouter

from app.core.settings import settings
from app.schemas.pet_tour import PetTourDetailRequest, PetTourDetailResponse
from app.services.normalization import normalize_pet_text
from app.tools.kto_client import KtoClient

router = APIRouter()

pet_tour_client = KtoClient(
    service_key=settings.kto_pet_tour_service_key,
    base_url="http://apis.data.go.kr/B551011/KorPetTourService2",
)


@router.post("/detail", response_model=PetTourDetailResponse)
async def get_pet_tour_detail(request: PetTourDetailRequest) -> PetTourDetailResponse:
    item = None
    match_type = "none"
    match_confidence = 0.0

    # 1. Search by contentId first
    if request.contentId:
        try:
            params = {
                "MobileOS": "ETC",
                "MobileApp": "EnnoiaApp",
                "contentId": request.contentId,
            }
            response = await pet_tour_client.get("detailPetTour2", params)
            body = response.get("response", {}).get("body", {})
            items_container = body.get("items", {}) if body else {}
            items = items_container.get("item", []) if isinstance(items_container, dict) else []
            if isinstance(items, dict):
                items = [items]
            if items:
                item = items[0]
                match_type = "contentId"
                match_confidence = 1.0
        except Exception:
            pass

    # 2. If contentId search failed or not provided, try title search
    if not item and request.title:
        try:
            params = {
                "MobileOS": "ETC",
                "MobileApp": "EnnoiaApp",
                "keyword": request.title,
                "numOfRows": 10,
                "pageNo": 1,
            }
            response = await pet_tour_client.get("searchKeyword2", params)
            body = response.get("response", {}).get("body", {})
            items_container = body.get("items", {}) if body else {}
            items = items_container.get("item", []) if isinstance(items_container, dict) else []
            if isinstance(items, dict):
                items = [items]

            best_match = None
            best_confidence = 0.0
            for search_item in items:
                title_match = (
                    request.title in search_item.get("title", "")
                    or search_item.get("title", "") in request.title
                )
                if not title_match:
                    continue

                confidence = 0.5
                if request.addr1 and search_item.get("addr1"):
                    addr_clean1 = request.addr1.split()[0]
                    addr_clean2 = search_item.get("addr1").split()[0]
                    if addr_clean1 == addr_clean2:
                        confidence += 0.3

                if request.mapX and request.mapY and search_item.get("mapx") and search_item.get("mapy"):
                    dist_sq = (request.mapX - float(search_item["mapx"])) ** 2 + (
                        request.mapY - float(search_item["mapy"])
                    ) ** 2
                    if dist_sq < 0.0001:
                        confidence += 0.1

                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = search_item

            if best_match and best_confidence >= 0.7:
                matched_id = str(best_match.get("contentid"))
                params = {
                    "MobileOS": "ETC",
                    "MobileApp": "EnnoiaApp",
                    "contentId": matched_id,
                }
                response = await pet_tour_client.get("detailPetTour2", params)
                body = response.get("response", {}).get("body", {})
                items_container = body.get("items", {}) if body else {}
                items = items_container.get("item", []) if isinstance(items_container, dict) else []
                if isinstance(items, dict):
                    items = [items]
                if items:
                    item = items[0]
                    match_type = "name_address_coordinate"
                    match_confidence = best_confidence
        except Exception:
            pass

    if item:
        acmpy_type = item.get("acmpyType")
        pet_limit = item.get("petLimit")
        acmpy_rgs = item.get("acmpyRgs")
        acmpy_place = item.get("acmpyPlace")

        if acmpy_type and pet_limit:
            pet_name = f"{acmpy_type} ({pet_limit})"
        elif acmpy_type:
            pet_name = acmpy_type
        else:
            pet_name = pet_limit or "정보 없음"

        relis_metm_parts = []
        if acmpy_rgs:
            relis_metm_parts.append(f"규정: {acmpy_rgs}")
        if acmpy_place:
            relis_metm_parts.append(f"장소: {acmpy_place}")
        relis_metm = ", ".join(relis_metm_parts) if relis_metm_parts else None

        raw_status_text = f"{acmpy_type or ''} {pet_limit or ''} {acmpy_rgs or ''}".strip()
        pet_allowed_status = normalize_pet_text(raw_status_text)
        if pet_allowed_status == "확인 필요" and (acmpy_type or acmpy_rgs or pet_limit):
            pet_allowed_status = "제한적 가능"

        evidence = {
            "acmpyType": acmpy_type,
            "petLimit": pet_limit,
            "acmpyRgs": acmpy_rgs,
            "acmpyPlace": acmpy_place,
        }
    else:
        pet_name = None
        relis_metm = None
        pet_allowed_status = "확인 필요"
        evidence = {"pet": "반려동물 동반여행 API에서 매칭되는 정보를 찾지 못함"}

    return PetTourDetailResponse(
        contentId=request.contentId or (str(item.get("contentid")) if item else None),
        matchType=match_type,
        matchConfidence=match_confidence,
        petName=pet_name,
        relisMetm=relis_metm,
        petAllowedStatus=pet_allowed_status,
        evidence=evidence,
    )


