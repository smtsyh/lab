"""회원 등급별 할인율과 회원가 계산. 화면 코드는 모두 여기를 거친다."""

from django.conf import settings


def discount_rate(tier):
    """회원 등급의 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_price(price, tier):
    """정가에서 등급의 할인율만큼 깎고 10원 미만을 버린 회원가(원)."""
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10


def unit_price(price, tier):
    """장바구니 · 주문에 쓰는 단가. 할인이 없는 등급은 정가 그대로, 그 밖은 회원가."""
    if discount_rate(tier) == 0:
        return price
    return member_price(price, tier)
