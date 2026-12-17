from datetime import date
from decimal import Decimal
from models import Product, CartItem, Customer, Order
from engine import ConfigRegistry, PricingEngine

def print_result(result):
    print(f"  Базовая сумма: {result.baseTotal}")
    print(f"  Применённые скидки:")
    for d in result.appliedDiscounts:
        print(f"    - {d.name}: -{d.amount} ({d.reason})")
    print(f"  ИТОГО К ОПЛАТЕ: {result.finalTotal}")

def make_engine():
    registry = ConfigRegistry()
    registry.load(
        discounts=[
            {"type": "percent", "value": 10, "name": "Осенняя распродажа 10%"},
            {"type": "fixed", "value": 500, "threshold": 3000, "name": "500 от 3000"},
            {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
            {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность 5%"},
            {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"},
            {"type": "firstOrder", "percent": 10, "name": "Первый заказ 10%"}
        ],
        promos=[
            {"code": "PROMO20", "type": "percent", "value": 20, "isActive": True},
            {"code": "FIX500", "type": "fixed", "value": 500, "threshold": 2000, "isActive": True, "expiryDate": date(2026, 12, 31)},
            {"code": "EXPIRED", "type": "percent", "value": 50, "isActive": True, "expiryDate": date(2020, 1, 1)}
        ]
    )
    return PricingEngine(registry)

engine = make_engine()

# ЗАДАНИЕ 1: Процентная скидка
print("\n=== ЗАДАНИЕ 1: Процентная скидка 10% ===")
print("ДАНО: 1 товар по 2000 руб")
items = [CartItem(Product("1", "Товар", Decimal("2000"), "A"), 1)]
order = Order("1", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("300"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 2: Фиксированная скидка
print("\n=== ЗАДАНИЕ 2: Фиксированная скидка 500 от 3000 ===")
print("ДАНО: 1 товар по 4000 руб")
items = [CartItem(Product("2", "Товар", Decimal("4000"), "A"), 1)]
order = Order("2", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("0"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 3: 3 по цене 2
print("\n=== ЗАДАНИЕ 3: 3 по цене 2 ===")
print("ДАНО: 3 книги по 1000 руб")
items = [CartItem(Product("3", "Книга", Decimal("1000"), "Книги"), 3)]
order = Order("3", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("0"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 4: Промокод
print("\n=== ЗАДАНИЕ 4: Промокод PROMO20 (20%) ===")
print("ДАНО: 1 товар по 1000 руб, промокод PROMO20")
items = [CartItem(Product("4", "Товар", Decimal("1000"), "A"), 1)]
order = Order("4", Customer("c1", None, False), items, "PROMO20", date(2026, 12, 18), Decimal("0"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 5: Лояльность
print("\n=== ЗАДАНИЕ 5: Лояльность 5% ===")
print("ДАНО: покупка 15 дней назад")
items = [CartItem(Product("5", "Товар", Decimal("1000"), "A"), 1)]
order = Order("5", Customer("c1", date(2026, 12, 3), False), items, None, date(2026, 12, 18), Decimal("0"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 6: Бесплатная доставка
print("\n=== ЗАДАНИЕ 6: Бесплатная доставка ===")
print("ДАНО: товар 8000 руб, доставка 500 руб")
items = [CartItem(Product("6", "Товар", Decimal("8000"), "A"), 1)]
order = Order("6", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("500"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 7: Первый заказ
print("\n=== ЗАДАНИЕ 7: Первый заказ 10% ===")
print("ДАНО: isFirstOrder = True")
items = [CartItem(Product("7", "Товар", Decimal("1000"), "A"), 1)]
order = Order("7", Customer("c1", None, True), items, None, date(2026, 12, 18), Decimal("0"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 8: Комбинация
print("\n=== ЗАДАНИЕ 8: ВСЕ СКИДКИ ===")
print("ДАНО: 3 книги по 2000, первый заказ, покупка 10 дней назад, промокод PROMO20")
book = Product("8", "Книга", Decimal("2000"), "Книги")
items = [CartItem(book, 3)]
order = Order("8", Customer("c1", date(2026, 12, 8), True), items, "PROMO20", date(2026, 12, 18), Decimal("600"))
print_result(engine.calculate(order))

# ЗАДАНИЕ 9: Нижняя граница
print("\n=== ЗАДАНИЕ 9: Скидка не уходит в минус ===")
print("ДАНО: товар 100 руб, фиксированная скидка 500 от 50")
registry2 = ConfigRegistry()
registry2.load(
    discounts=[{"type": "fixed", "value": 500, "threshold": 50, "name": "500 от 50"}],
    promos=[]
)
engine2 = PricingEngine(registry2)
items = [CartItem(Product("9", "Товар", Decimal("100"), "A"), 1)]
order = Order("9", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("0"))
print_result(engine2.calculate(order))

print("\n" + "="*60)
print("ВСЕ ЗАДАНИЯ ВЫПОЛНЕНЫ")
print("="*60)