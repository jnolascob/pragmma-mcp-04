from pydantic import BaseModel, validator, Field
from typing import Optional, List
from decimal import Decimal

class ProductSearchRequest(BaseModel):
    """Validación para búsqueda de productos"""
    category: Optional[str] = Field(None, max_length=100)
    min_price: Optional[Decimal] = Field(None, ge=0)
    max_price: Optional[Decimal] = Field(None, ge=0)
    in_stock_only: bool = False
    limit: int = Field(default=20, ge=1, le=100)
    
    @validator('max_price')
    def validate_price_range(cls, v, values):
        if v and 'min_price' in values and values['min_price']:
            if v < values['min_price']:
                raise ValueError("max_price debe ser mayor que min_price")
        return v

class OrderCreateRequest(BaseModel):
    """Validación para crear orden"""
    customer_name: str = Field(..., min_length=2, max_length=200)
    customer_email: str = Field(..., max_length=200)
    items: List[dict] = Field(..., min_items=1)
    
    @validator('customer_email')
    def validate_email(cls, v):
        if '@' not in v or '.' not in v:
            raise ValueError("Email inválido")
        return v.lower()
    
    @validator('items')
    def validate_items(cls, v):
        for item in v:
            if 'product_id' not in item or 'quantity' not in item:
                raise ValueError("Cada item debe tener product_id y quantity")
            if item['quantity'] < 1:
                raise ValueError("Quantity debe ser al menos 1")
        return v

class CustomQueryRequest(BaseModel):
    """Validación para queries personalizadas"""
    query: str = Field(..., min_length=1, max_length=5000)
    
    @validator('query')
    def validate_safe_query(cls, v):
        v_lower = v.lower().strip()
        
        # Solo permitir SELECT
        if not v_lower.startswith('select'):
            raise ValueError("Solo se permiten queries SELECT")
        
        # Bloquear operaciones peligrosas
        dangerous = ['drop', 'delete', 'update', 'insert', 'alter', 
                    'truncate', 'create', 'exec', '--', '/*', '*/']
        
        for word in dangerous:
            if word in v_lower:
                raise ValueError(f"Operación no permitida: {word}")
        
        return v