"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다(지금 화면의 장바구니 값을 베끼지 않는다).
테스트 이름의 번호(test_c1_…)는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        self.product = make_product("호두 깜빠뉴", make_category("식빵", "bread"), price=4350)

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_matches_detail_and_order(self):
        # Given: 골드 등급, 호두 깜빠뉴(4,350원) 2개 — 규칙(P2 · P3)으로 단가 4,350 × 90 ÷ 100 = 3,915 → 3,910원, 합계 3,910 × 2 = 7,820원
        # When: 상세 → 장바구니 → 주문을 연다
        seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 (둘 다 규칙 값)
        with self.subTest("장바구니 단가 = 상세 회원가"):
            self.assertEqual(seen["cart_unit"], seen["detail"])
        with self.subTest("장바구니 단가 = 규칙으로 계산한 3,910원"):
            self.assertEqual(seen["cart_unit"], "3,910원")
        with self.subTest("장바구니 줄 금액 = 7,820원"):
            self.assertEqual(seen["cart_line"], "7,820원")
        with self.subTest("장바구니 합계 = 주문 금액"):
            self.assertEqual(seen["cart_total"], seen["order_total"])
        with self.subTest("주문 금액 = 7,820원"):
            self.assertEqual(seen["order_total"], "7,820원")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_setting(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다 — 규칙으로 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 15%
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 등급 · 2개로 다섯 곳을 연다
            seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")
        report = follow_report(seen)
        # Then: 목록 · 상세 · 장바구니 · 주문 · 헤더 배너가 모두 15% 값을 보인다 (5/5)
        for screen, (follows, shown) in report.items():
            with self.subTest(screen=screen):
                self.assertTrue(follows, f"{screen}: 보인 값 「{shown}」 — {describe_follow(report)}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_one_setting_read_no_hardcoding(self):
        # Given: 앱 코드(catalog/ · templates/)  When: 설정 참조와 하드코딩 위치를 찾는다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        with self.subTest("설정 참조 1곳"):
            self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조: {found['setting_reads']}")
        with self.subTest("하드코딩 0곳"):
            self.assertEqual(found["literals"], [], f"하드코딩: {found['literals']}")
