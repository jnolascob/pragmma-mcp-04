import asyncpg
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager
from src.config import settings
from src.utils.logging import get_logger

logger = get_logger(__name__)

class DatabaseService:
    """Servicio de base de datos con connection pooling"""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
    
    async def initialize(self):
        """Inicializa el connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                settings.database_url,
                min_size=settings.db_pool_min_size,
                max_size=settings.db_pool_max_size,
                command_timeout=30
            )
            
            logger.info(f"Connection pool creado (min={settings.db_pool_min_size}, max={settings.db_pool_max_size})")
            
            # Verificar conexión
            async with self.pool.acquire() as conn:
                version = await conn.fetchval('SELECT version()')
                logger.info(f"Conectado a: PostgreSQL")
            
        except Exception as e:
            logger.error(f"Error al conectar con la base de datos: {str(e)}")
            raise
    
    async def close(self):
        """Cierra el connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Connection pool cerrado")
    
    @asynccontextmanager
    async def acquire(self):
        """Obtiene una conexión del pool"""
        if not self.pool:
            raise RuntimeError("Database pool no inicializado")
        
        async with self.pool.acquire() as connection:
            yield connection
    
    async def fetch_all(self, query: str, *args) -> List[Dict[str, Any]]:
        """Ejecuta query y retorna todos los resultados"""
        async with self.acquire() as conn:
            rows = await conn.fetch(query, *args)
            result = [dict(row) for row in rows]
            
            logger.info(f"Query ejecutada: {len(result)} filas retornadas")
            return result
    
    async def fetch_one(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """Ejecuta query y retorna un solo resultado"""
        async with self.acquire() as conn:
            row = await conn.fetchrow(query, *args)
            
            if row:
                return dict(row)
            return None
    
    async def execute(self, query: str, *args) -> str:
        """Ejecuta query sin retornar resultados"""
        async with self.acquire() as conn:
            result = await conn.execute(query, *args)
            logger.info(f"Query ejecutada: {result}")
            return result

# Instancia global
db = DatabaseService()