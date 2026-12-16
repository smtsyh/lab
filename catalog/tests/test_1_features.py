"""문제 1 상품 목록 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이고, notes/keep-1.md의 정답 데이터셋 그대로다.
화면에 보이는 글자(read_rows)와 저장된 데이터로만 확인하고, 쿼리 모양이나 함수 이름은 보지 않는다.
테스트 이름의 번호(test_r4_…)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_products, make_store
from catalog.tests.pages import by_name, names, read_rows


class ProductListFeatureTest(TestCase):
    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    def row_count_text(self, url="/products/"):
        html = self.client.get(url).content.decode("utf-8")
        match = re.search(r'id="row-count">([^<]*)<', html)
        return match.group(1) if match else None

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        match = re.search(r'리뷰 <span class="muted">([^<]*)</span>', html)
        return match.group(1) if match else None

    def same(self, actual, expected, label):
        self.assertEqual(actual, expected, f"{label} — 화면 「{actual}」 · 규칙으로 계산한 값 「{expected}」")

    def cell(self, product_name, column, url="/products/"):
        return by_name(self.rows(url))[product_name][column]

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake")
        for i in range(1, 6):
            make_product(f"판매 중 {i}", cake)
        make_product("판매 중지 상품", cake, is_active=False)
        shown = names(self.rows())
        self.same(len(shown), 5, "판매 중 5개 + 판매 중지 1개 → 줄 수(개)")
        self.assertNotIn("판매 중지 상품", shown, "판매 중지 상품이 목록에 보인다")
        self.same(self.row_count_text(), "5개", "판매 중 5개 + 판매 중지 1개 → 제목 옆 상품 수")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        # 식빵(2)을 케이크(1)보다 먼저 등록하고, 상품도 이름순과 다르게 등록한다
        bread = make_category("식빵", "bread", display_order=2)
        cookie = make_category("쿠키", "cookie", display_order=3)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("가나 쿠키", cookie)
        make_product("호두 롤", cake)
        make_product("레몬 파운드 케이크", cake)
        make_product("녹차 롤", cake)
        make_product("레몬 롤케이크", cake)
        expected = ["녹차 롤", "레몬 롤케이크", "레몬 파운드 케이크", "호두 롤", "우유 식빵", "가나 쿠키"]
        self.same(names(self.rows()), expected, "종류 순서(케이크 1 · 식빵 2 · 쿠키 3) 다음 상품명 가나다순 → 나열 순서")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_three_four_five(self):
        cake = make_category("케이크", "cake")
        make_product("재료 5개", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("재료 4개", cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        make_product("재료 3개", cake, ingredients=["버터", "밀가루", "달걀"])
        self.same(self.cell("재료 3개", "ingredients"), "달걀, 밀가루, 버터", "재료 3개 → 재료 칸")
        self.same(self.cell("재료 4개", "ingredients"), "달걀, 밀가루, 버터 외 1개", "재료 4개 → 재료 칸")
        self.same(self.cell("재료 5개", "ingredients"), "달걀, 밀가루, 버터 외 2개", "재료 5개(넣은 순서 호두 · 버터 · …) → 재료 칸")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_open_stores_only(self):
        cake = make_category("케이크", "cake")
        hq, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("영업 3 4 휴업 10", cake, stocks=[(hq, 3), (gangnam, 4), (suwon, 10)])
        make_product("영업 0 휴업 5", cake, stocks=[(suwon, 5)])
        make_product("영업 1", cake, stocks=[(hq, 1)])
        make_product("영업 재고 0", cake, stocks=[(hq, 0)])
        make_product("재고 기록 없음", cake)
        self.same(self.cell("영업 3 4 휴업 10", "stock"), "7개", "본점 3 + 강남점 4 + 수원점(휴업) 10 → 재고 칸")
        self.same(self.cell("영업 0 휴업 5", "stock"), "품절", "영업 매장 0 + 휴업 매장 5 → 재고 칸")
        self.same(self.cell("영업 1", "stock"), "1개", "영업 매장 재고 1개 → 재고 칸")
        self.same(self.cell("영업 재고 0", "stock"), "품절", "영업 매장 재고 0개 → 재고 칸")
        self.same(self.cell("재고 기록 없음", "stock"), "품절", "매장 재고 기록 없음 → 재고 칸")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_average_and_rounding(self):
        cake = make_category("케이크", "cake")
        make_product("올림 4.25", cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("평균 4.2", cake, reviews=[4, 4, 4, 4, 5])
        make_product("올림 3.75", cake, reviews=[3, 4, 4, 4])
        make_product("리뷰 1개", cake, reviews=[5])
        make_product("리뷰 0개", cake)
        self.same(self.cell("올림 4.25", "rating"), "4.3 (4)", "보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점(평균 4.25) → 별점 칸")
        self.same(self.cell("평균 4.2", "rating"), "4.2 (5)", "보이는 리뷰 4 · 4 · 4 · 4 · 5점(평균 4.2) → 별점 칸")
        self.same(self.cell("올림 3.75", "rating"), "3.8 (4)", "보이는 리뷰 3 · 4 · 4 · 4점(평균 3.75) → 별점 칸")
        self.same(self.cell("리뷰 1개", "rating"), "5.0 (1)", "리뷰 1개(5점) → 별점 칸")
        self.same(self.cell("리뷰 0개", "rating"), "리뷰 없음", "리뷰 0개 → 별점 칸")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake")
        make_product("고구마 롤케이크", cake, slug="cake-001")
        row = by_name(self.rows())["고구마 롤케이크"]
        self.same(row["href"], "/products/cake-001/", "slug가 cake-001인 상품명의 링크 주소")
        response = self.client.get(row["href"])
        self.same(response.status_code, 200, "링크를 따라간 상세 화면의 응답 코드")
        self.assertContains(response, '<h1 id="product-name">고구마 롤케이크</h1>', msg_prefix="상세 제목이 그 상품 이름이 아니다")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake")
        hq, gangnam = make_store("본점"), make_store("강남점")
        stocked = make_product("재고 상품", cake, stocks=[(hq, 3), (gangnam, 4)])
        reviewed = make_product("리뷰 상품", cake, reviews=[4])
        self.same(self.cell("재고 상품", "stock"), "7개", "본점 3 + 강남점 4 → 바꾸기 전 재고 칸")
        self.same(self.cell("리뷰 상품", "rating"), "4.0 (1)", "리뷰 4점 1개 → 바꾸기 전 별점 칸")
        Stock.objects.filter(store=hq, product=stocked).update(quantity=8)
        Review.objects.create(product=reviewed, rating=5)
        self.same(self.cell("재고 상품", "stock"), "12개", "본점 재고 3 → 8로 바꾼 뒤 다시 열기(8 + 4) → 재고 칸")
        self.same(self.cell("리뷰 상품", "rating"), "4.5 (2)", "5점 리뷰를 더한 뒤 다시 열기(평균 4.5) → 별점 칸")

    # 기능: 상품 상세의 별점도 목록과 같은 값으로 보인다
    def test_r8_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake")
        rated = make_product("별점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])
        unrated = make_product("리뷰 없는 상품", cake)
        self.same(self.detail_rating(rated), "4.3 (4)", "보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점 → 상세 리뷰 머리")
        self.same(self.cell("별점 상품", "rating"), self.detail_rating(rated), "같은 상품의 목록 별점 칸 · 상세 리뷰 머리")
        self.same(self.detail_rating(unrated), "리뷰 없음", "리뷰 0개 → 상세 리뷰 머리")

    # 기능: 종류를 고르면 그 종류의 판매 중 상품만 보인다
    def test_r9_category_filter(self):
        cake = make_category("케이크", "cake", display_order=1)
        bread = make_category("식빵", "bread", display_order=2)
        make_product("케이크 A", cake)
        make_product("케이크 B", cake)
        make_product("식빵 A", bread)
        self.same(names(self.rows("/products/?category=cake")), ["케이크 A", "케이크 B"], "케이크 2개 + 식빵 1개, 케이크를 고른 목록")
        make_product("판매 중지 케이크", cake, is_active=False)
        self.same(names(self.rows("/products/?category=cake")), ["케이크 A", "케이크 B"], "판매 중지 케이크 1개를 더한 뒤 케이크를 고른 목록")
        self.same(self.client.get("/products/?category=없는종류").status_code, 404, "없는 종류를 고른 화면의 응답 코드")

    # 기능: 여러 상품이 있어도 재료 · 재고 · 별점이 상품별로 맞게 붙는다
    def test_r10_values_attach_to_own_product(self):
        cake = make_category("케이크", "cake")
        hq, gangnam = make_store("본점"), make_store("강남점")
        make_product("상품 A", cake, ingredients=["밀가루", "달걀"], stocks=[(hq, 3), (gangnam, 4)], reviews=[5, 5])
        make_product("상품 B", cake, ingredients=["버터"], stocks=[(hq, 1)], reviews=[3])
        rows = by_name(self.rows())
        self.same((rows["상품 A"]["ingredients"], rows["상품 A"]["stock"], rows["상품 A"]["rating"]),
                  ("달걀, 밀가루", "7개", "5.0 (2)"), "상품 A(영업 매장 3 · 4, 리뷰 5점 2개) → 재료 · 재고 · 별점 칸")
        self.same((rows["상품 B"]["ingredients"], rows["상품 B"]["stock"], rows["상품 B"]["rating"]),
                  ("버터", "1개", "3.0 (1)"), "상품 B(영업 매장 1, 리뷰 3점 1개) → 재료 · 재고 · 별점 칸")

    # 기능: 여러 상품이 있어도 재료 · 재고 · 별점이 상품별로 맞게 붙는다
    def test_r10_stock_and_reviews_do_not_multiply(self):
        cake = make_category("케이크", "cake")
        hq, gangnam = make_store("본점"), make_store("강남점")
        make_product("매장 2곳 리뷰 3개", cake, ingredients=["밀가루", "버터", "달걀"],
                     stocks=[(hq, 2), (gangnam, 3)], reviews=[5, 5, 5])
        row = by_name(self.rows())["매장 2곳 리뷰 3개"]
        self.same(row["stock"], "5개", "영업 매장 2곳(2 · 3) × 리뷰 3개 → 재고 칸")
        self.same(row["rating"], "5.0 (3)", "영업 매장 2곳 × 리뷰 5점 3개 → 별점 칸")
        self.same(row["ingredients"], "달걀, 밀가루, 버터", "재료 3개 × 매장 2곳 × 리뷰 3개 → 재료 칸")

    # 기능: 보이는 리뷰가 하나도 없으면(전부 숨김) 「리뷰 없음」이다
    def test_r11_all_hidden_reviews(self):
        cake = make_category("케이크", "cake")
        make_product("숨김만", cake, reviews=[(1, True)])
        make_product("숨김과 보이는 리뷰", cake, reviews=[(1, True), 5])
        self.same(self.cell("숨김만", "rating"), "리뷰 없음", "숨김 리뷰 1점 1개만 → 별점 칸")
        self.same(self.cell("숨김과 보이는 리뷰", "rating"), "5.0 (1)", "숨김 1점 + 보이는 5점 → 별점 칸")

    # 기능: 판매 중인 상품이 없으면 「판매 중인 상품이 없습니다.」 한 줄이 보인다
    def test_r12_empty_list_message(self):
        cake = make_category("케이크", "cake")
        make_product("판매 중지 상품", cake, is_active=False)
        response = self.client.get("/products/")
        self.same(len(read_rows(response.content)), 0, "판매 중 0개 + 판매 중지 1개 → 상품 줄 수(개)")
        self.assertContains(response, "판매 중인 상품이 없습니다.", msg_prefix="안내 문구가 보이지 않는다")
        self.same(self.row_count_text(), "0개", "판매 중 0개 → 제목 옆 상품 수")

    # 기능: 판매 중인 상품은 페이지를 나누지 않고 한 화면에 모두 보인다
    def test_r13_all_products_on_one_screen(self):
        make_products(25)
        self.same(len(self.rows()), 25, "판매 중 25개 → 한 화면의 줄 수(개)")
        self.same(self.row_count_text(), "25개", "판매 중 25개 → 제목 옆 상품 수")
