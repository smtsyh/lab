"""문제 2 회원가 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이고, notes/keep-2.md의 정답 데이터셋 그대로다
(정답 데이터셋 한 줄 = subTest 한 행). 화면에 보이는 글자로만 확인하고, 함수 이름이나 쿼리 모양은 보지 않는다.
장바구니 단가 · 합계처럼 지금 틀리게 나오는 값은 여기에 넣지 않는다 — test_2_problem.py(재현)가 맡는다.
테스트 이름의 번호(test_p2_…)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


def order_with(client, tier, items):
    """등급을 고르고 (상품, 수량) 목록을 담아 주문한 뒤 주문 완료 화면의 줄 금액과 주문 금액 글자를 읽는다."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for product, quantity in items:
        client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
    page = client.post("/order/", follow=True).content.decode("utf-8")
    lines = {row["slug"]: row["line_total"] for row in _rows(page, "data-line")}
    return lines, _text(page, "order-total")


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.category = make_category("식빵", "bread")

    def product(self, price):
        return make_product("호두 깜빠뉴", self.category, price=price)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        # 정답 데이터셋: (정가, 등급, 수량, 목록 · 상세 · 장바구니 단가 · 주문 단가, 줄 금액, 배너)
        rows = (
            (4350, "basic", 2, "4,350원", "8,700원", ""),  # 정가 4,350원 일반 등급 → 4,350원
            (2995, "basic", 3, "2,995원", "8,985원", ""),  # 일반 등급 2,995원 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
        )
        for price, tier, quantity, unit, line, banner in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                product = self.product(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 일반 등급으로 다섯 곳을 연다
                # Then: 목록 · 상세 · 장바구니 · 주문 단가가 모두 정가, 줄 금액 · 합계 · 주문 금액은 정가 × 수량, 배너 없음
                self.assertEqual(
                    (seen["list"], seen["detail"], seen["cart_unit"], seen["order_unit"]), (unit,) * 4
                )
                self.assertEqual((seen["cart_line"], seen["cart_total"], seen["order_total"]), (line,) * 3)
                self.assertEqual(seen["banner"], banner)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_gold_same_product_sees_member_price(self):
        # 정답 데이터셋: 같은 상품(정가 4,350원)을 골드 등급으로 → 3,910원 (정가가 그대로 보이지 않는다)
        product = self.product(4350)  # Given: 정가 4,350원 상품
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 등급으로 연다
        # Then: 정가 4,350원이 아니라 회원가 3,910원이 목록 · 상세 · 주문에 보인다
        self.assertEqual((seen["list"], seen["detail"], seen["order_unit"]), ("3,910원",) * 3)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floor_to_ten_won(self):
        # 정답 데이터셋: 정가 4,350원(버릴 끝자리 있음) → 3,910원 / 정가 5,000원(버릴 끝자리 없음) → 4,500원
        for price, expected in ((4350, "3,910원"), (5000, "4,500원")):
            with self.subTest(price=price):
                product = self.product(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 등급으로 연다
                # Then: 상세 · 목록 · 주문 단가에 보이는 회원가 글자 (4,350 → 3,915는 반올림 3,920이 아니라 버림 3,910)
                self.assertEqual(seen["detail"], expected)
                self.assertEqual(seen["list"], expected)
                self.assertEqual(seen["order_unit"], expected)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_gold_cart_unit_when_no_remainder(self):
        # 정답 데이터셋: 정가 5,000원(버릴 끝자리 없음) → 4,500원 — 장바구니도 지금 맞는 값(끝자리 있는 4,350원은 재현 테스트 C1)
        product = self.product(5000)  # Given: 정가 5,000원 상품
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 등급으로 장바구니까지 연다
        self.assertEqual(seen["cart_unit"], "4,500원")  # Then: 장바구니 단가

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_line_and_total(self):
        walnut, plain = self.product(4350), self.product(5000)  # Given: 회원가 3,910원 · 4,500원이 되는 두 상품
        # 정답 데이터셋 한 줄 = 한 행: (담을 상품 수량, 상품별 줄 금액, 주문 금액)
        rows = (
            ("3,910원 2개", [(walnut, 2)], ["7,820원"], "7,820원"),  # 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원
            ("3,910원 2개 + 4,500원 1개", [(walnut, 2), (plain, 1)], ["7,820원", "4,500원"], "12,320원"),  # → 주문 금액 12,320원
        )
        for label, items, line_totals, order_total in rows:
            with self.subTest(order=label):
                lines, total = order_with(self.client, "gold", items)  # When: 골드 등급으로 담아 주문한다
                # Then: 주문 완료 화면의 줄 금액과 주문 금액
                self.assertEqual([lines[product.slug] for product, _ in items], line_totals)
                self.assertEqual(total, order_total)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # 정답 데이터셋: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
        product = self.product(4350)  # Given: 상품 하나, 설정 할인율은 10%
        seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 등급으로 상세를 연다
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")  # Then: 배너 문구

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-002
    def test_p4_banner_on_every_screen(self):
        # 정답 데이터셋(더한 행): 배너는 머리글에 있어 다른 화면에서도 같은 문구로 보이고, 일반 등급에는 없다
        self.product(4350)  # Given: 상품이 있는 상태
        for tier, expected in (("gold", "골드 회원 10% 할인"), ("basic", "")):
            for url in ("/", "/products/", "/cart/"):
                with self.subTest(tier=tier, url=url):
                    set_tier(self.client, tier)  # When: 등급을 고르고 화면을 연다
                    html = self.client.get(url).content.decode("utf-8")
                    self.assertEqual(_text(html, "member-banner"), expected)  # Then: 배너 문구
