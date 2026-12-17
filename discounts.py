from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN
from models import DiscountContext, AppliedDiscount, round_money

class DiscountStrategy(ABC):
    phase = 0
    @abstractmethod
    def apply(self, ctx: DiscountContext) -> AppliedDiscount:
        pass

class PercentDiscount(DiscountStrategy):
    phase = 2
    def __init__(self, percent, name):
        self.percent = Decimal(str(percent))
        self.name = name
    def apply(self, ctx):
        if ctx.current_items_total <= 0: return None
        amount = round_money(ctx.current_items_total * self.percent / 100)
        if amount > 0:
            ctx.current_items_total -= amount
            return AppliedDiscount(self.name, amount, f"Скидка {self.percent}%")
        return None

class FixedDiscount(DiscountStrategy):
    phase = 3
    def __init__(self, value, threshold, name):
        self.value = Decimal(str(value))
        self.threshold = Decimal(str(threshold))
        self.name = name
    def apply(self, ctx):
        if ctx.current_items_total >= self.threshold:
            amount = min(self.value, ctx.current_items_total)
            if amount > 0:
                ctx.current_items_total -= amount
                return AppliedDiscount(self.name, amount, f"Фиксированная скидка от {self.threshold}")
        return None

class ThreeForTwoDiscount(DiscountStrategy):
    phase = 1
    def __init__(self, category, name):
        self.category = category
        self.name = name
    def apply(self, ctx):
        cat_items = [i for i in ctx.order.items if i.product.category == self.category]
        if not cat_items: return None
        prices = []
        for item in cat_items:
            prices.extend([item.product.basePrice] * item.quantity)
        prices.sort()
        free_count = len(prices) // 3
        if free_count == 0: return None
        amount = round_money(sum(prices[:free_count]))
        if amount > 0:
            ctx.current_items_total -= amount
            return AppliedDiscount(self.name, amount, f"Категория {self.category}: {free_count} шт. бесплатно")
        return None

class LoyaltyDiscount(DiscountStrategy):
    phase = 2
    def __init__(self, percent, days, name):
        self.percent = Decimal(str(percent))
        self.days = days
        self.name = name
    def apply(self, ctx):
        last = ctx.order.customer.lastPurchaseDate
        if not last or last > ctx.order.createdAt: return None
        diff_days = (ctx.order.createdAt - last).days
        if diff_days <= self.days:
            amount = round_money(ctx.current_items_total * self.percent / 100)
            if amount > 0:
                ctx.current_items_total -= amount
                return AppliedDiscount(self.name, amount, f"Последняя покупка была {diff_days} дней назад")
        return None

class FreeDeliveryDiscount(DiscountStrategy):
    phase = 4
    def __init__(self, threshold, name):
        self.threshold = Decimal(str(threshold))
        self.name = name
    def apply(self, ctx):
        if ctx.current_items_total > self.threshold and ctx.current_delivery_cost > 0:
            amount = ctx.current_delivery_cost
            ctx.current_delivery_cost = Decimal('0')
            return AppliedDiscount(self.name, amount, f"Сумма товаров > {self.threshold}, доставка бесплатна")
        return None

class FirstOrderDiscount(DiscountStrategy):
    phase = 2
    def __init__(self, percent, name):
        self.percent = Decimal(str(percent))
        self.name = name
    def apply(self, ctx):
        if ctx.order.customer.isFirstOrder:
            amount = round_money(ctx.current_items_total * self.percent / 100)
            if amount > 0:
                ctx.current_items_total -= amount
                return AppliedDiscount(self.name, amount, "Скидка за первый заказ 10%")
        return None