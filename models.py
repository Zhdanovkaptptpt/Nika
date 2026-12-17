from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional
from decimal import Decimal, ROUND_HALF_EVEN

def round_money(val):
    return Decimal(str(val)).quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)

@dataclass
class Product:
    id: str
    name: str
    basePrice: Decimal
    category: str

@dataclass
class CartItem:
    product: Product
    quantity: int

@dataclass
class Customer:
    id: str
    lastPurchaseDate: Optional[date]
    isFirstOrder: bool

@dataclass
class Order:
    id: str
    customer: Customer
    items: List[CartItem]
    promoCode: Optional[str]
    createdAt: date
    deliveryCost: Decimal

@dataclass
class AppliedDiscount:
    name: str
    amount: Decimal
    reason: str

@dataclass
class DiscountContext:
    order: Order
    current_items_total: Decimal
    current_delivery_cost: Decimal
    applied_discounts: List[AppliedDiscount] = field(default_factory=list)
    promo_info: Optional[dict] = None

@dataclass
class PricingResult:
    baseTotal: Decimal
    appliedDiscounts: List[AppliedDiscount]
    finalTotal: Decimal