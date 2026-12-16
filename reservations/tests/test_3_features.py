"""문제 3 픽업 예약 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이고, notes/keep-3.md의 정답 데이터셋과 규칙 · 결정 테이블로 정했다.
화면에 보이는 글자(reserve의 결과 문구 · 「예약 현황」 표)와 저장된 수(saved_counts)로만 확인한다.
테스트 이름의 번호(test_rp3_…)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.

지금 시각은 reservations/tests/flow.py의 frozen_now로 2026-12-01(화) 14:00(서울)에 고정한다
(앱이 timezone.localtime()으로 읽으므로 django.utils.timezone.now를 바꿔 끼우는 이 방법이 통한다).
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개). 픽업 날짜는 화~토요일로 잡는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupCase(TestCase):
    """본점 · 호두 깜빠뉴(한도 12개) · 지금 2026-12-01(화) 14:00 — 회귀 · 재현 테스트가 함께 쓴다."""

    def setUp(self):
        self.enterContext(frozen_now(NOW))
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.category = make_category("빵", "bread")
        self.product = make_product("호두 깜빠뉴", self.category, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def clear(self):
        Reservation.objects.all().delete()  # 알림도 함께 지워진다

    def prior(self, when, quantity, product=None):
        """이미 있던 예약 하나(픽업 일시는 서울 시각 '2026-12-02 11:00')."""
        Reservation.objects.create(
            store=self.store, product=product or self.product, quantity=quantity, pickup_at=at(when), created_at=at(NOW)
        )

    def book(self, quantity, date, time, slug=SLUG):
        return reserve(self.client, self.store, slug, quantity, date, time)

    def assertOutcome(self, result, expected, before):
        """expected가 「예약 완료」면 접수 + 예약 1건 · 알림 1건 추가, 아니면 그 안내 그대로 + 아무것도 저장하지 않음."""
        after = saved_counts()
        if expected == DONE:
            self.assertTrue(result["ok"], f"규칙으로는 받아야 하는데 화면 「{result['message']}」")
            self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")
            self.assertEqual(after["reservations"], before["reservations"] + 1, "예약이 1건 늘어야 한다")
            self.assertEqual(after["notifications"], before["notifications"] + 1, "알림이 1건 늘어야 한다")
        else:
            self.assertEqual(result["message"], expected, f"규칙으로 계산한 안내 「{expected}」 · 화면 「{result['message']}」")
            self.assertEqual(after, before, "거절하면 아무것도 저장하지 않는다")

    def status_rows(self):
        """「예약 현황」 표(#reservation-status)를 읽는다: 행마다 {date, store, product, total, limit, state}."""
        html = self.client.get("/reservations/new/").content.decode("utf-8")
        table = re.search(r'<table[^>]*id="reservation-status"[^>]*>(.*?)</table>', html, flags=re.S).group(1)
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S):
            cells = re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', tr, flags=re.S)
            if cells:
                rows.append({k: " ".join(re.sub(r"<[^>]+>", "", v).split()) for k, v in cells})
        return rows, html


class PickupFeatureTest(PickupCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_reservation_saved_with_notification(self):
        # 정답 데이터셋: 수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건
        for date, time, quantity in (("2026-12-02", "11:00", 2),):
            with self.subTest(date=date, time=time, quantity=quantity):
                self.clear()  # Given: 아무 예약도 없는 상태에서 규칙을 모두 지키는 입력
                before = saved_counts()
                result = self.book(quantity, date, time)  # When: 예약하기
                self.assertOutcome(result, DONE, before)  # Then: 「예약 완료: 확인 번호 P…」 · 예약 1건 · 알림 1건
                code = result["message"].rsplit(" ", 1)[1]
                saved = Reservation.objects.get()
                self.assertEqual(code, saved.confirmation_code, "화면의 확인 번호는 저장된 예약의 번호다")
                self.assertEqual(saved.quantity, quantity, "저장된 수량")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours(self):
        rows = (  # 정답 데이터셋 한 줄 = subTest 한 행: (픽업 시각, 정답)
            ("19:30", DONE),
            ("19:31", MSG_HOURS),
            ("08:00", DONE),
            ("07:59", MSG_HOURS),
        )
        for time, expected in rows:
            with self.subTest(time=time):
                self.clear()  # Given: 예약이 없는 수요일(12-02), 2개
                before = saved_counts()
                result = self.book(2, "2026-12-02", time)  # When: 그 시각으로 예약한다
                self.assertOutcome(result, expected, before)  # Then: 완료 또는 영업시간 안내 + 저장 수

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_from_now(self):
        rows = (  # 지금 = 12-01(화) 14:00
            ("16:00", DONE),
            ("15:59", MSG_LEAD),
        )
        for time, expected in rows:
            with self.subTest(time=time):
                self.clear()  # Given: 예약이 없는 오늘(12-01), 2개
                before = saved_counts()
                result = self.book(2, "2026-12-01", time)  # When: 오늘 그 시각으로 예약한다
                self.assertOutcome(result, expected, before)  # Then: 완료 또는 2시간 안내

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days(self):
        rows = (  # 오늘 = 12-01 → 7일째 = 12-08(화)
            ("2026-12-08", DONE),
            ("2026-12-09", MSG_DAYS),
        )
        for date, expected in rows:
            with self.subTest(date=date):
                self.clear()  # Given: 예약이 없는 상태, 11:00 2개
                before = saved_counts()
                result = self.book(2, date, "11:00")  # When: 그 날짜로 예약한다
                self.assertOutcome(result, expected, before)  # Then: 완료 또는 7일 안내

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = ((1, DONE), (10, DONE), (11, MSG_QTY), (0, MSG_QTY))
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                self.clear()  # Given: 예약이 없는 수요일(12-02) 11:00
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", "11:00")  # When: 그 수량으로 예약한다
                self.assertOutcome(result, expected, before)  # Then: 완료 또는 수량 안내

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_daily_limit_remaining_quantity(self):
        other = make_product("우유 식빵", self.category, slug="milk-bread")  # 한도 행이 없는 상품(기본 한도 20개)
        # (이미 있던 예약 [(상품, 일시, 수량)], 이번 상품, 일시, 수량, 정답)
        rows = (
            ([("walnut", "2026-12-02 11:00", 10)], SLUG, "11:00", 3, msg_over(2)),  # 10 + 3 > 12
            ([("walnut", "2026-12-02 11:00", 10)], SLUG, "11:00", 2, DONE),  # 10 + 2 = 12 딱 채운다
            ([("walnut", "2026-12-02 11:00", 12)], SLUG, "11:00", 1, msg_over(0)),  # 이미 가득
            ([("walnut", "2026-12-03 11:00", 10)], SLUG, "11:00", 10, DONE),  # 다른 날 예약은 세지 않는다
            ([("other", "2026-12-02 11:00", 10)], SLUG, "11:00", 10, DONE),  # 다른 상품 예약은 세지 않는다
            ([("other", "2026-12-02 11:00", 18)], "milk-bread", "11:00", 2, DONE),  # 기본 한도 20: 18 + 2
            ([("other", "2026-12-02 11:00", 18)], "milk-bread", "11:00", 3, msg_over(2)),  # 18 + 3 > 20
        )
        for prior, slug, time, quantity, expected in rows:
            with self.subTest(prior=prior, slug=slug, time=time, quantity=quantity):
                self.clear()  # Given: 먼저 있던 예약들
                for who, when, count in prior:
                    self.prior(when, count, self.product if who == "walnut" else other)
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", time, slug)  # When: 12-02에 예약한다
                self.assertOutcome(result, expected, before)  # Then: 완료 또는 남은 수량 안내

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # 제약 1: 수량(RP5) → 날짜 범위(RP4) → 휴무(RP1) → 영업시간(RP2) → 2시간(RP3) → 한도(RP6)
        # (이미 있던 예약 [(일시, 수량)], 이번 날짜, 시각, 수량, 정답)
        rows = (
            ([], "2026-12-09", "07:00", 11, MSG_QTY),  # 수량 + 날짜 + 시각 → 수량
            ([], "2026-12-09", "07:00", 2, MSG_DAYS),  # 날짜 + 시각 → 날짜 범위
            ([], "2026-12-01", "07:00", 2, MSG_HOURS),  # 시각 + 2시간(이미 지남) → 영업시간
            ([("2026-12-01 15:00", 10)], "2026-12-01", "15:00", 3, MSG_LEAD),  # 2시간 + 한도 → 2시간
        )
        for prior, date, time, quantity, expected in rows:
            with self.subTest(prior=prior, date=date, time=time, quantity=quantity):
                self.clear()  # Given: 먼저 있던 예약(있으면)과 여러 규칙을 함께 어기는 입력
                for when, count in prior:
                    self.prior(when, count)
                before = saved_counts()
                result = self.book(quantity, date, time)  # When: 예약한다
                self.assertOutcome(result, expected, before)  # Then: 우선순위가 가장 높은 안내 하나, 저장 없음

    # 기능: 예약 현황 표에 날짜 · 합계 · 한도 초과가 보인다 (ST) · F-PICKUP-008 · T-PICKUP-008-FUNC-001
    def test_st_status_table_rows(self):
        other = make_product("우유 식빵", self.category, slug="milk-bread")  # 한도 행이 없는 상품(기본 한도 20개)
        label = "본점 (08:00~20:00, 월요일 휴무)"
        wal = {"store": label, "product": "호두 깜빠뉴"}
        milk = {"store": label, "product": "우유 식빵"}
        # (이미 있던 예약 [(상품, 일시, 수량)], 화면의 표 행)
        rows = (
            ([], []),
            ([("walnut", "2026-12-02 11:00", 7), ("walnut", "2026-12-02 14:00", 5)],
             [{**wal, "date": "12-02(수)", "total": "12개", "limit": "12개", "state": "정상"}]),  # 시각이 달라도 날짜별 합계, 한도 딱 = 정상
            ([("walnut", "2026-12-02 11:00", 7), ("walnut", "2026-12-02 14:00", 6)],
             [{**wal, "date": "12-02(수)", "total": "13개", "limit": "12개", "state": "한도 초과"}]),  # 한도 + 1 = 한도 초과
            ([("walnut", "2026-12-02 08:00", 3)],
             [{**wal, "date": "12-02(수)", "total": "3개", "limit": "12개", "state": "정상"}]),  # 서울 08:00은 서울 날짜로 센다
            ([("walnut", "2026-12-03 11:00", 2), ("walnut", "2026-12-02 11:00", 4)],
             [{**wal, "date": "12-02(수)", "total": "4개", "limit": "12개", "state": "정상"},
              {**wal, "date": "12-03(목)", "total": "2개", "limit": "12개", "state": "정상"}]),  # 날짜마다 한 행
            ([("other", "2026-12-02 11:00", 20)],
             [{**milk, "date": "12-02(수)", "total": "20개", "limit": "20개", "state": "정상"}]),  # 한도 행이 없으면 기본 20개
            ([("other", "2026-12-02 11:00", 21)],
             [{**milk, "date": "12-02(수)", "total": "21개", "limit": "20개", "state": "한도 초과"}]),
        )
        for prior, expected in rows:
            with self.subTest(prior=prior):
                self.clear()  # Given: 저장된 예약들
                for who, when, count in prior:
                    self.prior(when, count, self.product if who == "walnut" else other)
                seen, html = self.status_rows()  # When: 예약 화면을 연다
                self.assertEqual(seen, expected, "「예약 현황」 표의 행")  # Then: 날짜 · 합계 · 한도 · 상태
                if not expected:
                    self.assertIn("아직 예약이 없습니다.", html)

    # 기능: 예약하면 예약 현황 표의 합계가 바로 늘어난다 (ST) · F-PICKUP-008 · T-PICKUP-008-INT-001
    def test_st_status_grows_after_reserving(self):
        self.clear()  # Given: 예약이 없는 상태
        first = self.book(2, "2026-12-02", "11:00")  # When: 12-02 11:00에 2개, 이어서 12:00에 3개를 예약한다
        second = self.book(3, "2026-12-02", "12:00")
        self.assertTrue(first["ok"] and second["ok"], f"둘 다 받아야 한다: {first['message']} / {second['message']}")
        seen, _ = self.status_rows()
        self.assertEqual(  # Then: 한 행으로 합쳐 5개, 한도 12개, 정상
            [(r["date"], r["total"], r["limit"], r["state"]) for r in seen],
            [("12-02(수)", "5개", "12개", "정상")],
        )
