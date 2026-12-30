from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+psycopg2://hearth_admin:hearth_secret_pass@db:5432/hearth_db"
    SECRET_KEY: str = "dev_secret_key_change_in_prod"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
