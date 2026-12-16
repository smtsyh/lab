"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮기지 않는다.
테스트 이름의 번호(test_c1_…)는 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
공통 조건과 도우미는 test_3_features.py의 PickupCase(지금 2026-12-01(화) 14:00 고정, 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 한도 12개).
"""

from reservations.tests.flow import saved_counts
from reservations.tests.test_3_features import DONE, MSG_QTY, PickupCase, msg_over


class PickupProblemTest(PickupCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c1_closed_weekday_rejected_other_days_accepted(self):
        closed = "선택한 날({})은 본점 휴무일입니다."
        # (휴무 요일 0=월 … 6=일, 픽업 날짜, 시각, 수량, 정답) — 요일: 12-05 토 · 12-06 일 · 12-07 월
        rows = (
            (0, "2026-12-07", "11:00", 2, closed.format("월요일")),  # 월요일 휴무: 월요일은 거절
            (0, "2026-12-06", "11:00", 2, DONE),  # 월요일 휴무: 일요일은 받는다
            (6, "2026-12-06", "11:00", 2, closed.format("일요일")),  # 일요일 휴무: 일요일은 거절
            (6, "2026-12-05", "11:00", 2, DONE),  # 일요일 휴무: 토요일은 받는다
            (5, "2026-12-05", "11:00", 2, closed.format("토요일")),  # 토요일 휴무: 토요일은 거절
            (5, "2026-12-06", "11:00", 2, DONE),  # 토요일 휴무: 일요일은 받는다
            (0, "2026-12-07", "07:00", 2, closed.format("월요일")),  # 휴무가 영업시간 안내보다 먼저(제약 1)
            (0, "2026-12-07", "11:00", 11, MSG_QTY),  # 수량 안내가 휴무보다 먼저(제약 1)
        )
        for weekday, date, time, quantity, expected in rows:
            with self.subTest(closed_weekday=weekday, date=date, time=time, quantity=quantity):
                self.clear()  # Given: 예약이 없고, 본점의 휴무 요일이 weekday
                setting = self.store.pickup_setting
                setting.closed_weekday = weekday
                setting.save()
                before = saved_counts()
                result = self.book(quantity, date, time)  # When: 그 날짜로 예약한다
                self.assertOutcome(result, expected, before)  # Then: 휴무 안내 + 저장 0건, 또는 예약 완료

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-010 · T-PICKUP-010-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        # (이미 있던 예약 [(일시, 수량)], 이번 일시, 수량, 정답) — 한도 12개
        rows = (
            ([("2026-12-02 11:00", 10)], "12:00", 3, msg_over(2)),  # 10 + 3 > 12
            ([("2026-12-02 11:00", 10)], "12:00", 2, DONE),  # 10 + 2 = 12 딱 채운다
            ([("2026-12-02 08:00", 10)], "19:30", 3, msg_over(2)),  # 서울 날짜 기준: 하루의 처음과 끝도 같은 날
            ([("2026-12-02 08:00", 6), ("2026-12-02 19:30", 5)], "12:00", 2, msg_over(1)),  # 앞뒤 시각 합 11 + 2 > 12
            ([("2026-12-03 11:00", 10)], "12:00", 10, DONE),  # 다른 날 예약은 세지 않는다
        )
        for prior, time, quantity, expected in rows:
            with self.subTest(prior=prior, time=time, quantity=quantity):
                self.clear()  # Given: 12-02의 먼저 있던 예약들(시각이 다르다)
                for when, count in prior:
                    self.prior(when, count)
                before = saved_counts()
                result = self.book(quantity, "2026-12-02", time)  # When: 12-02 다른 시각에 예약한다
                self.assertOutcome(result, expected, before)  # Then: 남은 수량 안내 + 저장 0건, 또는 예약 완료
