from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    kto_barrier_free_service_key: str | None = None
    kto_pet_tour_service_key: str | None = None
    kakao_rest_api_key: str | None = None
    ennoia_api_key: str | None = None
    ennoia_workspace_id: str | None = None
    ennoia_agent_id: str | None = None

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore")


settings = Settings()

