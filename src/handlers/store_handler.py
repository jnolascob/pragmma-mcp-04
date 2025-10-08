from typing import Dict, Any
from decimal import Decimal
from src.services.database import db
from src.utils.validators import (
    ProductSearchRequest,
    OrderCreateRequest,
    CustomQueryRequest
)
from src.utils.logging import get_logger

logger = get_logger(__name__)

class StoreHandler:
    """Handler para operaciones de la tienda"""
    
    async def search_products(
        self,
        category: str = None,
        min_price: float = None,
        max_price: float = None,
        in_stock_only: bool = False,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Busca productos con filtros"""
        try:
            # Validar inputs
            request = ProductSearchRequest(
                category=category,
                min_price=min_price,
                max_price=max_price,
                in_stock_only=in_stock_only,
                limit=limit
            )
            
            # Construir query
            query = "SELECT * FROM products WHERE 1=1"
            params = []
            
            if request.category:
                params.append(request.category)
                query += f" AND category = ${len(params)}"
            
            if request.min_price:
                params.append(request.min_price)
                query += f" AND price >= ${len(params)}"
            
            if request.max_price:
                params.append(request.max_price)
                query += f" AND price <= ${len(params)}"
            
            if request.in_stock_only:
                query += " AND stock > 0"
            
            params.append(request.limit)
            query += f" ORDER BY name LIMIT ${len(params)}"
            
            # Ejecutar
            products = await db.fetch_all(query, *params)
            
            return {
                "success": True,
                "count": len(products),
                "products": products
            }
            
        except ValueError as e:
            return {"success": False, "error": f"Validación: {str(e)}"}
        except Exception as e:
            logger.error(f"Error en search_products: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_product_by_id(self, product_id: int) -> Dict[str, Any]:
        """Obtiene un producto por ID"""
        try:
            product = await db.fetch_one(
                "SELECT * FROM products WHERE id = $1",
                product_id
            )
            
            if not product:
                return {"success": False, "error": "Producto no encontrado"}
            
            return {
                "success": True,
                "product": product
            }
            
        except Exception as e:
            logger.error(f"Error en get_product_by_id: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def create_order(
        self,
        customer_name: str,
        customer_email: str,
        items: list
    ) -> Dict[str, Any]:
        """Crea una nueva orden"""
        try:
            # Validar inputs
            request = OrderCreateRequest(
                customer_name=customer_name,
                customer_email=customer_email,
                items=items
            )
            
            # Calcular total
            total = Decimal('0')
            for item in request.items:
                product = await db.fetch_one(
                    "SELECT price, stock FROM products WHERE id = $1",
                    item['product_id']
                )
                
                if not product:
                    return {"success": False, "error": f"Producto {item['product_id']} no encontrado"}
                
                if product['stock'] < item['quantity']:
                    return {"success": False, "error": f"Stock insuficiente para producto {item['product_id']}"}
                
                total += Decimal(str(product['price'])) * item['quantity']
            
            # Crear orden
            order = await db.fetch_one(
                """
                INSERT INTO orders (customer_name, customer_email, total_amount, status)
                VALUES ($1, $2, $3, 'pending')
                RETURNING *
                """,
                request.customer_name,
                request.customer_email,
                total
            )
            
            # Crear items de orden
            for item in request.items:
                product = await db.fetch_one(
                    "SELECT price FROM products WHERE id = $1",
                    item['product_id']
                )
                
                subtotal = Decimal(str(product['price'])) * item['quantity']
                
                await db.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal)
                    VALUES ($1, $2, $3, $4, $5)
                    """,
                    order['id'],
                    item['product_id'],
                    item['quantity'],
                    product['price'],
                    subtotal
                )
            
            logger.info(f"Orden creada: ID {order['id']}")
            
            return {
                "success": True,
                "order": order,
                "message": f"Orden #{order['id']} creada exitosamente"
            }
            
        except ValueError as e:
            return {"success": False, "error": f"Validación: {str(e)}"}
        except Exception as e:
            logger.error(f"Error en create_order: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_orders(self, status: str = None) -> Dict[str, Any]:
        """Lista órdenes con filtro opcional de status"""
        try:
            if status:
                orders = await db.fetch_all(
                    "SELECT * FROM orders WHERE status = $1 ORDER BY created_at DESC",
                    status
                )
            else:
                orders = await db.fetch_all(
                    "SELECT * FROM orders ORDER BY created_at DESC"
                )
            
            return {
                "success": True,
                "count": len(orders),
                "orders": orders
            }
            
        except Exception as e:
            logger.error(f"Error en get_orders: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def execute_custom_query(self, query: str) -> Dict[str, Any]:
        """Ejecuta una query SELECT personalizada"""
        try:
            # Validar
            request = CustomQueryRequest(query=query)
            
            # Ejecutar
            results = await db.fetch_all(request.query)
            
            return {
                "success": True,
                "row_count": len(results),
                "data": results
            }
            
        except ValueError as e:
            return {"success": False, "error": f"Validación: {str(e)}"}
        except Exception as e:
            logger.error(f"Error en execute_custom_query: {str(e)}")
            return {"success": False, "error": str(e)}

# Instancia global
store_handler = StoreHandler()