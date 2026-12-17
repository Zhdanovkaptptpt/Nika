import unittest
from datetime import date
from decimal import Decimal
from models import Product, CartItem, Customer, Order
from engine import ConfigRegistry, PricingEngine

class TestDiscountEngine(unittest.TestCase):
    def setUp(self):
        self.registry = ConfigRegistry()
        self.registry.load(
            discounts=[
                {"type": "percent", "value": 10, "name": "Обычная 10%"},
                {"type": "fixed", "value": 500, "threshold": 3000, "name": "500 от 3000"},
                {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
                {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность"},
                {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"},
                {"type": "firstOrder", "percent": 10, "name": "Первый заказ"}
            ],
            promos=[
                {"code": "PROMO20", "type": "percent", "value": 20, "isActive": True},
                {"code": "FIX500", "type": "fixed", "value": 500, "threshold": 2000, "isActive": True, "expiryDate": date(2026, 12, 31)},
                {"code": "EXPIRED", "type": "percent", "value": 50, "isActive": True, "expiryDate": date(2020, 1, 1)}
            ]
        )
        self.engine = PricingEngine(self.registry)

    def _make_order(self, items, delivery=500, is_first=False, last_purchase=None, promo=None):
        cust = Customer("c1", last_purchase, is_first)
        return Order("o1", cust, items, promo, date(2026, 12, 18), Decimal(str(delivery)))

    def test_1_percent_applied(self):
        items = [CartItem(Product("1", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.appliedDiscounts[0].amount, Decimal("100.00"))
        self.assertEqual(res.finalTotal, Decimal("900.00"))

    def test_1_percent_not_applied_zero_sum(self):
        items = []
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(len(res.appliedDiscounts), 0)

    def test_2_fixed_applied(self):
        items = [CartItem(Product("2", "Товар", Decimal("4000"), "A"), 1)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertTrue(any(d.name == "500 от 3000" for d in res.appliedDiscounts))

    def test_2_fixed_not_applied_below_threshold(self):
        items = [CartItem(Product("2", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertFalse(any(d.name == "500 от 3000" for d in res.appliedDiscounts))

    def test_3_three_for_two(self):
        items = [CartItem(Product("3", "Книга", Decimal("1000"), "Книги"), 3)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.appliedDiscounts[0].name, "3 по цене 2")
        self.assertEqual(res.appliedDiscounts[0].amount, Decimal("1000.00"))

    def test_3_three_for_two_not_applied(self):
        items = [CartItem(Product("3", "Книга", Decimal("1000"), "Книги"), 2)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertFalse(any(d.name == "3 по цене 2" for d in res.appliedDiscounts))

    def test_4_promo_vs_percent(self):
        items = [CartItem(Product("4", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, promo="PROMO20", delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.appliedDiscounts[0].name, "Промокод PROMO20")
        self.assertEqual(res.appliedDiscounts[0].amount, Decimal("200.00"))

    def test_4_expired_promo_not_applied(self):
        items = [CartItem(Product("4", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, promo="EXPIRED", delivery=0)
        res = self.engine.calculate(order)
        self.assertFalse(any("EXPIRED" in d.name for d in res.appliedDiscounts))

    def test_4_unknown_promo_not_applied(self):
        items = [CartItem(Product("4", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, promo="UNKNOWN", delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(len(res.appliedDiscounts), 1)

    def test_5_loyalty_applied(self):
        items = [CartItem(Product("5", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, last_purchase=date(2026, 12, 1), delivery=0)
        res = self.engine.calculate(order)
        self.assertTrue(any(d.name == "Лояльность" for d in res.appliedDiscounts))

    def test_5_loyalty_not_applied_old_purchase(self):
        items = [CartItem(Product("5", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, last_purchase=date(2026, 10, 1), delivery=0)
        res = self.engine.calculate(order)
        self.assertFalse(any(d.name == "Лояльность" for d in res.appliedDiscounts))

    def test_6_free_delivery_applied(self):
        items = [CartItem(Product("6", "Товар", Decimal("8000"), "A"), 1)]
        order = self._make_order(items, delivery=500)
        res = self.engine.calculate(order)
        self.assertTrue(any(d.name == "Бесплатная доставка" for d in res.appliedDiscounts))

    def test_6_free_delivery_not_applied_equal(self):
        items = [CartItem(Product("6", "Товар", Decimal("5556"), "A"), 1)]
        order = self._make_order(items, delivery=500)
        res = self.engine.calculate(order)
        self.assertFalse(any(d.name == "Бесплатная доставка" for d in res.appliedDiscounts))

    def test_7_first_order_applied(self):
        items = [CartItem(Product("7", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, is_first=True, delivery=0)
        res = self.engine.calculate(order)
        self.assertTrue(any(d.name == "Первый заказ" for d in res.appliedDiscounts))

    def test_7_first_order_not_applied(self):
        items = [CartItem(Product("7", "Товар", Decimal("1000"), "A"), 1)]
        order = self._make_order(items, is_first=False, delivery=0)
        res = self.engine.calculate(order)
        self.assertFalse(any(d.name == "Первый заказ" for d in res.appliedDiscounts))

    def test_8_three_for_two_then_percent(self):
        items = [CartItem(Product("8", "Книга", Decimal("1000"), "Книги"), 3)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.finalTotal, Decimal("1800.00"))

    def test_9_lower_bound(self):
        registry = ConfigRegistry()
        registry.load(
            discounts=[{"type": "fixed", "value": 500, "threshold": 50, "name": "500 от 50"}],
            promos=[]
        )
        engine = PricingEngine(registry)
        items = [CartItem(Product("9", "Товар", Decimal("100"), "A"), 1)]
        order = Order("9", Customer("c1", None, False), items, None, date(2026, 12, 18), Decimal("0"))
        res = engine.calculate(order)
        self.assertGreaterEqual(res.finalTotal, Decimal("0.00"))

    def test_10_rounding_half_to_even(self):
        items = [CartItem(Product("10", "Товар", Decimal("1000.15"), "A"), 1)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.appliedDiscounts[0].amount, Decimal("100.02"))

    def test_11_breakdown_order(self):
        items = [CartItem(Product("11", "Книга", Decimal("1000"), "Книги"), 3)]
        order = self._make_order(items, delivery=0)
        res = self.engine.calculate(order)
        self.assertEqual(res.appliedDiscounts[0].name, "3 по цене 2")
        self.assertEqual(res.appliedDiscounts[1].name, "Обычная 10%")

if __name__ == '__main__':
    unittest.main()