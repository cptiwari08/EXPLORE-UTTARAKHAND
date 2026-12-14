from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AliasChoices, Field

class Settings(BaseSettings):
    database_url: str = "sqlite:///./local.db"
    jwt_secret: str = "unsafe-development-secret-change-me"
    admin_name: str = Field(default="admin", validation_alias=AliasChoices("ADMIN_NAME", "ADMIN_EMAIL"))
    admin_password: str = "admin"
    frontend_origin: str = "http://localhost:5173"
    backend_public_url: str = "http://localhost:8000"
    support_phone: str = "+918077490417"
    support_whatsapp: str = "918077490417"
    support_email: str = "hello@example.com"
    advance_percent: int = 25
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    mail_from: str = ""
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_api_version: str = "v22.0"
    whatsapp_template_name: str = "booking_update"
    whatsapp_template_language: str = "en"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
