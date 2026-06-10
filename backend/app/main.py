import json
import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import accessibility, barrier_free, health, location, pet_tour

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")


class UnpackEnnoiaASGIMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "POST":
            async def custom_receive():
                message = await receive()
                if message["type"] == "http.request":
                    body = message.get("body", b"")
                    if body:
                        try:
                            body_json = json.loads(body.decode("utf-8"))
                            if isinstance(body_json, dict) and len(body_json) == 1 and "value" in body_json:
                                inner_value = body_json["value"]
                                if isinstance(inner_value, str):
                                    try:
                                        inner_json = json.loads(inner_value)
                                        message["body"] = json.dumps(inner_json).encode("utf-8")
                                    except json.JSONDecodeError:
                                        pass
                                elif isinstance(inner_value, dict):
                                    message["body"] = json.dumps(inner_value).encode("utf-8")
                        except Exception:
                            pass
                return message

            await self.app(scope, custom_receive, send)
            return

        await self.app(scope, receive, send)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Ennoia Barrier-Free Tool API",
        description="Tool API server for barrier-free travel recommendations.",
        version="0.1.0",
    )

    app.add_middleware(UnpackEnnoiaASGIMiddleware)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        body = await request.body()
        logger.error(f"Validation error: {exc.errors()}")
        logger.error(f"Request body: {body.decode('utf-8', errors='ignore')}")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": exc.errors(), "body": body.decode("utf-8", errors="ignore")},
        )

    app.include_router(health.router)
    app.include_router(location.router, prefix="/tools/location", tags=["location"])
    app.include_router(barrier_free.router, prefix="/tools/barrier-free", tags=["barrier-free"])
    app.include_router(pet_tour.router, prefix="/tools/pet-tour", tags=["pet-tour"])
    app.include_router(accessibility.router, prefix="/tools/accessibility", tags=["accessibility"])
    return app


app = create_app()




