from pydantic import BaseModel, Field


class ResolveLocationRequest(BaseModel):
    locationText: str = Field(min_length=1)


class ResolveLocationResponse(BaseModel):
    locationText: str
    mapX: float | None
    mapY: float | None
    confidence: float
    source: str

