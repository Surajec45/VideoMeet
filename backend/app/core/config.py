import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # Database
    database_url: str

    # JWT
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    
    # Storage
    storage_provider: str = "local"
    local_storage_path: str = "./storage"
    
    # Transcription
    transcription_mode: str = "mock"  # 'whisper' or 'mock'
    
    # Google Cloud Speech-to-Text
    google_application_credentials: str = ""  # Path to service account JSON
    google_speech_model: str = "medical_dictation"  # or "latest_long" for general use
    google_speech_language: str = "en-US"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Email
    mail_username: str = "user@gmail.com"
    mail_password: str = "password"
    mail_from: str = "user@gmail.com"
    mail_port: int = 587
    mail_server: str = "smtp.gmail.com"
    mail_starttls: bool = True
    mail_ssl_tls: bool = False
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
