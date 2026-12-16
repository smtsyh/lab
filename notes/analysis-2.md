# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

분석 스킬: `analyze-cause`(문제 2 담당 서브에이전트가 분석, 메인이 코드로 대조 확인). 코드는 고치지 않았다.
기록: `harness/CONTRACT-2.md` 「문제 기록」(재현 · 원인 분석 추천안 · 「영향 범위」 앞 세 칸)

## 코드를 따라간 길 (골드 · 호두 깜빠뉴 4,350원 · 2개)

| 화면 | 코드 | 계산 | 값 |
|---|---|---|---|
| 상세 | `catalog/shop_views.py:14-19` | 설정 10% → 4,350×90//100 = 3,915 → 10원 미만 버림 | 3,910원 |
| 목록 | `templates/catalog/product_list.html:22` → `catalog/templatetags/member.py:14-18` | 상세와 같은 식 | 3,910원 |
| 장바구니 | `catalog/shop_views.py:70` | `Decimal(4350 * 0.9 = 3915.0).quantize(Decimal("1E1"), ROUND_HALF_UP)` → 10원 단위 **반올림** | 단가 3,920원 · 합계 7,840원 |
| 주문 완료 | `catalog/shop_views.py:92` | `int(4350 * 0.9) // 10 * 10` → 버림 | 단가 3,910원 · 금액 7,820원 |
| 헤더 배너 | `templates/partials/header_extra.html:11` | 문구가 직접 적혀 있다 | 「골드 회원 10% 할인」 |

## 원인 후보와 숫자 대조

| 후보 | 3,910(상세 · 주문) | 3,920(장바구니) | 판정 |
|---|---|---|---|
| 1. 장바구니만 `0.9` 하드코딩에 10원 단위 반올림, 나머지는 버림 | 맞음 | 맞음(3,915 → 반올림 3,920) | **원인** |
| 2. 할인율 설정값이 화면마다 다르다 | 설명 못 함(설정은 `bakery/settings.py:69`에 하나뿐) | 설명 못 함 | 기각 |
| 3. 상세가 틀렸다 | 규칙 P2: 4,350×90÷100 = 3,915 → 버림 3,910. 상세는 규칙과 같다 | — | 기각(틀린 곳은 장바구니) |

- 재현 기록(`harness/results/2/measure-repro.json` · `CONTRACT-2.md` 재현 표)의 다섯 값이 모두 후보 1의 계산과 맞는다.
- 합계: 장바구니 3,920×2 = 7,840, 주문 3,910×2 = 7,820.
- 추측: `4350 * 0.9`가 3915.0이 되는 부동소수점 값은 `python`으로 3915.0임을 메인이 확인했다. 3,920이 화면에서 실제로 관측된 값과 맞는다.

## 원인

회원가 계산이 화면 코드 네 곳에 따로 복사되어 있다(`shop_views.py:17-19` · `:70` · `:92`, `member.py:16-18`). 장바구니(70줄)와 주문(92줄)은 설정 대신 `0.9`를 직접 쓰고, 끝자리 처리도 장바구니는 반올림, 주문은 버림으로 서로 다르다. 배너는 할인율 문구를 직접 적어 두었다.

## 할인율을 15%로 바꾸려면 (지금 코드)

| 구분 | 위치 | 15%를 따라가나 |
|---|---|---|
| 설정 한 줄(운영팀 몫, 제약 3) | `bakery/settings.py:69` | — |
| 설정을 읽는 곳 2곳 | `catalog/shop_views.py:17` · `catalog/templatetags/member.py:16` | 따라간다 |
| 따로 고쳐야 하는 하드코딩 3곳 | `catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11` | 따라가지 않는다 |

- 설정 1 + 하드코딩 3 = **4곳**이다. 측정 출력의 「15%로 바꿀 곳 4」와 같다.
- 10원 미만 버림 규칙의 복사본도 네 곳이다(`shop_views.py:19` · `:70` · `:92`, `member.py:18`).

## 방법 두 가지

| | 방법 A: 제자리 수정 | 방법 B: 공용 함수(추천) |
|---|---|---|
| 바꿀 파일 | `shop_views.py`(70 · 92줄) · 배너 템플릿 | `catalog/pricing.py`(새) · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html` |
| 효과 | 장바구니 · 주문 단가가 맞아진다 | 계산이 한 곳이 된다. 설정 참조 1곳 · 하드코딩 0곳 |
| 위험 | 설정 참조 4곳, 버림 규칙 복사본 4곳이 남아 제약 1 · 2를 어긴다 | 파일이 많다. 금액 형식과 화면 구성은 그대로 둔다(제약 4) |

추천은 B다. `catalog/pricing.py`에 할인율 읽기와 10원 미만 버림을 한 곳으로 모으고, 배너는 같은 곳에서 읽은 할인율을 `context_processors.py`의 `member`로 넘겨 템플릿이 `{{ 숫자 }}% 할인`으로 쓴다.

## 수정 범위

- 수정 파일(5개): `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`(제약 3) · `catalog/views.py` · `product_list.html` · `product_detail.html` · `cart.html` · `order_complete.html` · `catalog/models.py` · `bakery_format.py` · `reservations/` 전체 · 테스트 · `harness/` · `docs/` · seed · `bakery/diagnostics.py`
- 함께 영향받는 화면: 목록 · 상세 · 장바구니 · 주문 완료 · **모든 화면의 머리글 배너**. `templates/base.html:57`이 `header_extra.html`을 포함하므로, `base.html`을 쓰는 예약 화면(`templates/reservations/new.html` · `done.html`)에도 머리글이 나온다.

## 알림

- `notes/keep-2.md`에 없는 영향 기능: 장바구니 줄 금액 · 합계(P3), 주문 완료 단가 · 금액, 배너의 할인율이 적용 할인율과 같다(P4), 목록 표의 회원가 칸, 모든 화면의 등급 이름 · 회원가 칸 표시 여부(새 기능). 이 기능들도 테스트로 지켜야 한다.
- `keep-2.md` 예시의 정답 데이터셋(4,350원 일반 → 4,350원 · 골드 → 3,910원)은 규칙 P2 계산과 일치한다.
- 새 파일 `catalog/pricing.py`를 수정 파일에 넣은 것은 담당의 판단이다(사람이 승인해야 한다). 새 파일이 부담스러우면 함수를 `member.py`나 `shop_views.py`에 두는 변형(파일 4개)도 있다.
- 추측: 배너 할인율을 컨텍스트로 넘기는 방식 대신 템플릿 필터로 넘기는 대안은 비교하지 않았다.
