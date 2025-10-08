import hashlib
from typing import Dict, Any, Optional
from src.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

class AuthMiddleware:
    """Middleware de autenticación con API Key"""
    
    def __init__(self):
        # Guardar hash de la API key
        self.api_key_hash = hashlib.sha256(
            settings.api_key.encode()
        ).hexdigest()
    
    def validate(self, api_key: Optional[str]) -> bool:
        """Valida la API key proporcionada"""
        if not api_key:
            logger.warning("Request sin API key")
            return False
        
        # Comparar hashes
        provided_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        if provided_hash != self.api_key_hash:
            logger.warning("API key inválida")
            return False
        
        logger.info("API key validada correctamente")
        return True
    
    def extract_from_args(self, arguments: Dict[str, Any]) -> Optional[str]:
        """Extrae y remueve la API key de los argumentos"""
        return arguments.pop('api_key', None)

# Instancia global
auth = AuthMiddleware()