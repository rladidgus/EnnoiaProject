import urllib.parse
import httpx


class KtoClient:
    def __init__(self, service_key: str | None, base_url: str) -> None:
        self.service_key = urllib.parse.unquote(service_key) if service_key else None
        self.base_url = base_url.rstrip("/")

    async def get(self, path: str, params: dict[str, object]) -> dict[str, object]:
        if not self.service_key:
            raise RuntimeError("KTO service key is not configured.")

        query = {**params, "serviceKey": self.service_key, "_type": "json"}
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{self.base_url}/{path.lstrip('/')}", params=query)
            response.raise_for_status()
            return response.json()


