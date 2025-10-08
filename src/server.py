import asyncio
import json
from typing import Any, Dict, List
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent


from src.config import settings
from src.handlers.store_handler import store_handler
from src.services.database import db
from src.middleware.auth import auth
from src.utils.logging import setup_logging, get_logger


# Setup logging
main_logger = setup_logging(settings.log_level)
logger = get_logger(__name__)


class MCPStoreServer:
   """Servidor MCP para gestión de tienda"""
  
   def __init__(self):
       self.server = Server("mcp-store-server")
       self._register_handlers()
  
   def _register_handlers(self):
       """Registra los tools disponibles"""
      
       @self.server.list_tools()
       async def list_tools() -> List[Tool]:
           return [
               Tool(
                   name="search_products",
                   description="Busca productos en el inventario con filtros opcionales",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "category": {
                               "type": "string",
                               "description": "Categoría del producto"
                           },
                           "min_price": {
                               "type": "number",
                               "description": "Precio mínimo"
                           },
                           "max_price": {
                               "type": "number",
                               "description": "Precio máximo"
                           },
                           "in_stock_only": {
                               "type": "boolean",
                               "description": "Solo mostrar productos en stock",
                               "default": False
                           },
                           "limit": {
                               "type": "integer",
                               "description": "Límite de resultados",
                               "default": 20
                           }
                       }
                   }
               ),
               Tool(
                   name="get_product",
                   description="Obtiene detalles de un producto específico por ID",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "product_id": {
                               "type": "integer",
                               "description": "ID del producto"
                           }
                       },
                       "required": ["product_id"]
                   }
               ),
               Tool(
                   name="create_order",
                   description="Crea una nueva orden de compra",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "customer_name": {
                               "type": "string",
                               "description": "Nombre del cliente"
                           },
                           "customer_email": {
                               "type": "string",
                               "description": "Email del cliente"
                           },
                           "items": {
                               "type": "array",
                               "description": "Lista de items a ordenar",
                               "items": {
                                   "type": "object",
                                   "properties": {
                                       "product_id": {"type": "integer"},
                                       "quantity": {"type": "integer"}
                                   }
                               }
                           }
                       },
                       "required": ["customer_name", "customer_email", "items"]
                   }
               ),
               Tool(
                   name="list_orders",
                   description="Lista todas las órdenes, opcionalmente filtradas por status",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "status": {
                               "type": "string",
                               "description": "Filtrar por status (pending, completed, cancelled)",
                               "enum": ["pending", "completed", "cancelled"]
                           }
                       }
                   }
               ),
               Tool(
                   name="execute_query",
                   description="Ejecuta una query SQL personalizada (solo SELECT)",
                   inputSchema={
                       "type": "object",
                       "properties": {
                           "query": {
                               "type": "string",
                               "description": "Query SQL (debe comenzar con SELECT)"
                           }
                       },
                       "required": ["query"]
                   }
               )
           ]
      
       @self.server.call_tool()
       async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
           try:
               # Autenticación
            #    api_key = auth.extract_from_args(arguments)
            #    if not auth.validate(api_key):
            #        return [TextContent(
            #            type="text",
            #            text=json.dumps({
            #                "success": False,
            #                "error": "Autenticación fallida. Proporciona una API key válida."
            #            }, indent=2)
            #        )]
              
               logger.info(f"Tool ejecutado: {name}")
              
               # Ejecutar tool
               result = await self._execute_tool(name, arguments)
              
               return [TextContent(
                   type="text",
                   text=json.dumps(result, indent=2, default=str)
               )]
              
           except Exception as e:
               logger.error(f"Error en tool {name}: {str(e)}")
               return [TextContent(
                   type="text",
                   text=json.dumps({
                       "success": False,
                       "error": str(e)
                   }, indent=2)
               )]
  
   async def _execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
       """Ejecuta el tool correspondiente"""
      
       if name == "search_products":
           return await store_handler.search_products(**arguments)
      
       elif name == "get_product":
           return await store_handler.get_product_by_id(arguments["product_id"])
      
       elif name == "create_order":
           return await store_handler.create_order(**arguments)
      
       elif name == "list_orders":
           return await store_handler.get_orders(arguments.get("status"))
      
       elif name == "execute_query":
           return await store_handler.execute_custom_query(arguments["query"])
      
       else:
           raise ValueError(f"Tool desconocido: {name}")
  
   async def run(self):
       """Inicia el servidor MCP"""
      
       logger.info("=" * 60)
       logger.info("Iniciando MCP Store Server")
       logger.info("=" * 60)
      
       try:
           # Inicializar base de datos
           logger.info("Conectando a Supabase...")
           await db.initialize()
           logger.info("✓ Conexión exitosa")
          
           logger.info("Servidor listo para recibir conexiones")
           logger.info("=" * 60)
          
           # Ejecutar servidor
           async with stdio_server() as (read_stream, write_stream):
               await self.server.run(
                   read_stream,
                   write_stream,
                   self.server.create_initialization_options()
               )
      
       except Exception as e:
           logger.error(f"Error del servidor: {str(e)}")
           raise
      
       finally:
           logger.info("Cerrando servidor...")
           await db.close()
           logger.info("Servidor detenido")


async def main():
   """Punto de entrada"""
   server = MCPStoreServer()
   await server.run()


if __name__ == "__main__":
   asyncio.run(main())