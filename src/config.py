from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Configuración de la aplicación"""
    
    # Database
    database_url: str
    db_pool_min_size: int = 5
    db_pool_max_size: int = 10
    
    # Security
    secret_key: str
    api_key: str
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Instancia global
settings = Settings()