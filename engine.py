from decimal import Decimal, ROUND_HALF_EVEN
from models import Order, PricingResult, DiscountContext, round_money, AppliedDiscount
from discounts import (
    DiscountStrategy, PercentDiscount, FixedDiscount,
    ThreeForTwoDiscount, LoyaltyDiscount,
    FreeDeliveryDiscount, FirstOrderDiscount
)


class ConfigRegistry:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.discounts_config = []
            cls._instance.promo_codes = []
        return cls._instance

    def load(self, discounts, promos):
        self.discounts_config = discounts
        self.promo_codes = promos


class DiscountFactory:
    @staticmethod
    def create(config):
        t = config['type']
        if t == 'percent': return PercentDiscount(config['value'], config['name'])
        if t == 'fixed': return FixedDiscount(config['value'], config.get('threshold', 0), config['name'])
        if t == 'threeForTwo': return ThreeForTwoDiscount(config['category'], config['name'])
        if t == 'loyalty': return LoyaltyDiscount(config['percent'], config['days'], config['name'])
        if t == 'freeDelivery': return FreeDeliveryDiscount(config['threshold'], config['name'])
        if t == 'firstOrder': return FirstOrderDiscount(config['percent'], config['name'])
        raise ValueError(f"Неизвестный тип скидки: {t}")


class PricingEngine:
    def __init__(self, registry: ConfigRegistry):
        self.registry = registry

    def calculate(self, order: Order) -> PricingResult:
        items_total = sum(i.product.basePrice * i.quantity for i in order.items)
        ctx = DiscountContext(order, items_total, order.deliveryCost)

        promo = next((p for p in self.registry.promo_codes
                      if p['code'] == order.promoCode and p.get('isActive', True)), None)
        if promo and promo.get('expiryDate') and order.createdAt > promo['expiryDate']:
            promo = None
        ctx.promo_info = promo

        strategies = [DiscountFactory.create(c) for c in self.registry.discounts_config]

        for phase in [1, 2, 3, 4]:
            phase_strategies = [s for s in strategies if s.phase == phase]
            if phase == 1:
                for s in phase_strategies: self._try_apply(s, ctx)
            elif phase == 2:
                self._apply_percent_phase(phase_strategies, ctx)
            elif phase == 3:
                self._apply_fixed_phase(phase_strategies, ctx)
            elif phase == 4:
                for s in phase_strategies: self._try_apply(s, ctx)

        final_total = round_money(ctx.current_items_total + ctx.current_delivery_cost)
        base_total = round_money(items_total + order.deliveryCost)
        return PricingResult(base_total, ctx.applied_discounts, final_total)

    def _try_apply(self, strategy, ctx):
        res = strategy.apply(ctx)
        if res and res.amount > 0:
            ctx.applied_discounts.append(res)

    def _apply_percent_phase(self, strategies, ctx):
        independent = [s for s in strategies if isinstance(s, (LoyaltyDiscount, FirstOrderDiscount))]
        regular_percents = [s for s in strategies if isinstance(s, PercentDiscount)]

        best_regular = None
        max_regular_amount = Decimal('0')
        for s in regular_percents:
            potential = round_money(ctx.current_items_total * s.percent / 100)
            if potential > max_regular_amount:
                max_regular_amount = potential
                best_regular = s

        promo_percent = None
        if ctx.promo_info and ctx.promo_info['type'] == 'percent':
            promo_percent = PercentDiscount(ctx.promo_info['value'], f"Промокод {ctx.promo_info['code']}")
            potential_promo = round_money(ctx.current_items_total * promo_percent.percent / 100)
            if potential_promo >= max_regular_amount and potential_promo > 0:
                self._try_apply(promo_percent, ctx)
            elif best_regular and max_regular_amount > 0:
                self._try_apply(best_regular, ctx)
        elif best_regular and max_regular_amount > 0:
            self._try_apply(best_regular, ctx)

        for s in independent:
            self._try_apply(s, ctx)

    def _apply_fixed_phase(self, strategies, ctx):
        for s in strategies:
            self._try_apply(s, ctx)
        if ctx.promo_info and ctx.promo_info['type'] == 'fixed':
            promo_fixed = FixedDiscount(ctx.promo_info['value'], ctx.promo_info.get('threshold', 0),
                                        f"Промокод {ctx.promo_info['code']}")
            self._try_apply(promo_fixed, ctx)