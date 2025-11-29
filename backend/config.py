import os
from typing import List
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

class Settings:
    # Database Configuration
    MONGO_URL: str = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    DB_NAME: str = os.environ.get('DB_NAME', 'swifthire_db')
    
    # Redis Configuration
    REDIS_URL: str = os.environ.get('REDIS_URL', 'redis://localhost:6379')
    
    # API Configuration
    CORS_ORIGINS: List[str] = os.environ.get('CORS_ORIGINS', '*').split(',')
    
    # LLM Configuration
    EMERGENT_LLM_KEY: str = os.environ.get('EMERGENT_LLM_KEY', '')
    OPENAI_API_KEY: str = os.environ.get('OPENAI_API_KEY', '')
    ANTHROPIC_API_KEY: str = os.environ.get('ANTHROPIC_API_KEY', '')
    
    # Cache Configuration
    CACHE_TTL_JOB_SEARCH: int = int(os.environ.get('CACHE_TTL_JOB_SEARCH', '1800'))  # 30 minutes
    CACHE_TTL_JOB_EXPLANATION: int = int(os.environ.get('CACHE_TTL_JOB_EXPLANATION', '7200'))  # 2 hours
    CACHE_TTL_USER_PROFILE: int = int(os.environ.get('CACHE_TTL_USER_PROFILE', '3600'))  # 1 hour
    
    # Performance Configuration
    SLOW_QUERY_THRESHOLD: float = float(os.environ.get('SLOW_QUERY_THRESHOLD', '1.0'))  # 1 second
    MAX_PERFORMANCE_SAMPLES: int = int(os.environ.get('MAX_PERFORMANCE_SAMPLES', '1000'))
    
    # Compliance Configuration
    RATE_LIMIT_REQUESTS: int = int(os.environ.get('RATE_LIMIT_REQUESTS', '10'))
    RATE_LIMIT_WINDOW_MINUTES: int = int(os.environ.get('RATE_LIMIT_WINDOW_MINUTES', '60'))
    ROBOTS_CACHE_HOURS: int = int(os.environ.get('ROBOTS_CACHE_HOURS', '24'))
    
    # Security Configuration
    SESSION_EXPIRE_DAYS: int = int(os.environ.get('SESSION_EXPIRE_DAYS', '7'))
    
    # Application Configuration
    APP_NAME: str = "SwiftHire"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "AI Job Intelligence & Application Copilot"
    
    class Config:
        case_sensitive = True

settings = Settings()