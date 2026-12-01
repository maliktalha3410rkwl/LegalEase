import os
from pathlib import Path
from dotenv import load_dotenv

basedir = Path(__file__).resolve().parent
load_dotenv(basedir / '.env')

def _normalize_db_url(url: str) -> str:
    """Use the psycopg2 driver for PostgreSQL URLs (Render gives postgres:// or postgresql://)."""
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url
class Config:
    """Base application configuration."""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production-12345')
    
    # Database configuration: defaults to SQLite if DATABASE_URL not set
    # Compatible with MySQL: mysql+pymysql://user:pass@localhost:3306/legalease_pk
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv(
    'DATABASE_URL',
    f"sqlite:///{basedir / 'legalease_pk.db'}"
    ))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # AI Configuration (Groq primary, Gemini secondary/fallback)
    AI_PRIMARY_PROVIDER = os.getenv('AI_PRIMARY_PROVIDER', 'groq').strip().lower()
    GROQ_API_KEY = os.getenv('GROQ_API_KEY', '').strip()
    GROQ_MODEL = os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b').strip()
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-1.5-flash').strip()
    
    # Security & Sessions
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 7200  # 2 hours
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    
    # App-specific
    APP_NAME = "LegalEase PK"
    TARGET_COUNTRY = "Pakistan"
    DEFAULT_LANGUAGE = os.getenv('DEFAULT_LANGUAGE', 'en')
    
    # Fonts
    FONTS_DIR = basedir / 'app' / 'static' / 'fonts'
    WINDOWS_FONT_DIR = Path('C:/Windows/Fonts')


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class TestingConfig(Config):
    """Testing configuration with in-memory SQLite and disabled CSRF."""
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    SECRET_KEY = 'test-secret-key'
    GROQ_API_KEY = ''
    GEMINI_API_KEY = ''


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
