# 기능 · 코드 · 테스트 매핑

수정한 파일의 영향 범위 테스트만 골라 돌리기 위한 표다. 두 담당이 직접 쓰지 않고, 두 보고를 받아 메인 대화가 한 번에 적는다(CLAUDE.md 「공통 규칙」). ID 규칙은 CLAUDE.md 「이름 규칙」 · 「ID 규칙」을 따른다.

- 이번 판은 문제 2 · 3의 원인 분석 결과다. **문제 1 기능은 아직 넣지 않았다**(ID 규칙이 문제 2 · 3부터라서 문제 1 기능에는 ID가 없다).
- 「테스트」 칸은 3단계(테스트 만들기)에서 `T-…` ID와 테스트 이름으로 채운다.
- 「공용」 = 모든 화면(또는 여러 문제의 화면)이 실행하는 코드. 이 코드를 고치면 그 문제의 테스트 전부와 다른 문제의 「공용」 테스트도 돌린다.
- ★ = 이번 수정의 영향을 받는 기능, ⚠ = 지금 틀리게 나오는 기능(재현 테스트가 맡는다).
- ID 번호는 기능이 속한 업무 규칙 번호 순서를 따랐다(`keep-2.md` 예시 `F-PRICING-001` · `F-PRICING-004`, `keep-3.md` 예시 `F-PICKUP-002`와 맞춘다). 지운 ID는 다시 쓰지 않는다.
- 「검증 기준 번호」의 P · RP는 `docs/rules-N.md`의 규칙 번호다. 재현 측정 줄의 C1 · C2는 문제 3 측정 항목 이름이다. 검증 기준 「지킬 기능」 표가 아직 비어 있어 표의 번호는 3단계에서 맞춘다.

## 문제 2 — 회원가 (DOMAIN: PRICING)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| ★ F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `cart_view` · `order_create` · `catalog/templatetags/member.py:member_price` | (3단계) | P1 |
| ★ F-PRICING-002 | 상품 상세에서 골드 회원가를 보여 준다 | `catalog/shop_views.py:product_detail` | (3단계) | P2 |
| ★ F-PRICING-003 | 상품 목록 표의 골드 회원가 칸 | `catalog/templatetags/member.py:member_price` (`templates/catalog/product_list.html:22`) | (3단계) | P2 |
| ★ F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html:11` · `catalog/context_processors.py:member` — **공용**(머리글: `templates/base.html:57`) | (3단계) | P4 |
| ★ ⚠ F-PRICING-005 | 장바구니의 단가 · 줄 금액 · 합계는 골드 회원가로 계산한다 | `catalog/shop_views.py:cart_view` (70줄) | (3단계) | P2 · P3 |
| ★ F-PRICING-006 | 주문 완료 화면의 단가 · 금액과 저장되는 주문 줄은 골드 회원가로 계산한다 | `catalog/shop_views.py:order_create` (92줄) · `order_complete` (`templates/catalog/order_complete.html:12-19`) | (3단계) | P2 · P3 |
| F-PRICING-007 | 머리글에서 등급(일반 · 골드)을 고르고, 화면에 등급 이름과 회원가 칸 표시 여부가 넘어간다 | `catalog/shop_views.py:set_tier` · `catalog/context_processors.py:member` — **공용**(모든 화면이 실행) | (3단계) | 새 기능 |
| F-COMMON-001 | 금액은 「3,910원」 형식으로 보인다 | `catalog/templatetags/bakery_format.py` (`won` 필터) — **공용**(추측: 파일 내용은 열어 확인하지 못했다) | (3단계) | 제약 4 |

## 문제 3 — 픽업 예약 (DOMAIN: PICKUP)

접수 판단은 모두 `reservations/views.py:reservation_new` 한 함수의 if 사슬이다. 코드 칸의 줄은 이 분석 때의 줄이다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| ★ ⚠ F-PICKUP-001 | 휴무 요일에는 거절하고 휴무가 아닌 요일은 받는다 | `reservations/views.py:reservation_new` (51~52줄) | (3단계) | RP1 · C1 |
| ★ F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` (54~59줄) | (3단계) | RP2 |
| ★ F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` (60~61줄) | (3단계) | RP3 |
| ★ F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` (49~50줄) | (3단계) | RP4 |
| ★ F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` (47~48줄) | (3단계) | RP5 |
| ★ ⚠ F-PICKUP-006 | 하루 한도는 시각이 달라도 그날 합계로 세고, 넘으면 남은 수량을 안내하며 거절한다 | `reservations/views.py:reservation_new` (63~70줄) | (3단계) | RP6 · C2 |
| ★ F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` (47~70줄, if-elif 순서) | (3단계) | PRIO |
| ★ F-PICKUP-008 | 규칙을 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장하고 확인 번호를 보여 준다 | `reservations/views.py:reservation_new` (78~84줄) · `reservations/models.py:Reservation.confirmation_code` | (3단계) | OK |
| F-PICKUP-009 | 입력이 잘못되면 확인해 달라는 안내(400)가 나온다 | `reservations/views.py:reservation_new` (30~39줄) | (3단계) | 새 기능(추측: 검증 기준 번호 미확인) |
| ★ F-PICKUP-010 | 예약 화면 아래 「예약 현황」 표에 날짜 · 합계 · 한도 초과가 보인다 | `reservations/status.py:daily_status` (`reservations/models.py:PickupSetting.label` 포함) | (3단계) | 새 기능 |

## 이번 판에서 ID를 주지 않은 인접 기능

- 장바구니 담기 · 비우기(`catalog/shop_views.py:cart_add` · `cart_clear`): 이번 수정이 건드리지 않는다. 문제 1 기능과 함께 ID 체계를 정할 때 넣는다.
- 문제 1 기능 전부(`notes/keep-1.md`): ID 미부여.

## 코드 → 영향 기능 (선별 돌리기용)

| 고친 파일 | 돌릴 기능 |
|---|---|
| `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` | F-PRICING-001 ~ 003 · 005 · 006 · F-COMMON-001 |
| `catalog/context_processors.py` · `templates/partials/header_extra.html` | F-PRICING-004 · 007 **+ 머리글이 나오는 모든 화면**(예약 화면 F-PICKUP-* 포함) |
| `reservations/views.py` | F-PICKUP-001 ~ 010 |
