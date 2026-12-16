# 문제 2 코드 리뷰 (review-diff · 기준선 baseline-2)

결론: 필수 수정 0건. `[범위]`는 문제 3 작업물과 `CLAUDE.md`가 baseline-2 뒤에 바뀐 탓에 실패로 나온다(문제 2 수정과 무관).

| 구분 | 확인한 것 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「수정 파일」 5개 안에만 있나 | 통과 | `catalog/pricing.py`(새) · `shop_views.py` · `templatetags/member.py` · `context_processors.py` · `header_extra.html`뿐 |
| 범위 | 테스트 · 검증 도구 · seed · `bakery/settings.py` · `docs/` 그대로인가 | 통과 | diff에 없음. 설정값 10% 그대로(제약 3) |
| 기능 | 영향 기능마다 테스트가 있고 통과하나 | 통과 | `[영향 범위] … 테스트가 없는 기능 0개` · `[회귀 테스트] 4개 중 4개 통과` |
| 기능 | 금액 형식 · 화면 구성 그대로(제약 4) | 통과 | 템플릿 변경은 `header_extra.html:11`의 배너 숫자뿐 |
| 요청 | 모든 화면의 금액이 같다 | 통과 | `[재현 테스트] 3개 중 3개 통과` · 장바구니 단가 3,910원 · 상세 3,910원 |
| 요청 | 설정 한 곳만 바꾸면 다섯 화면이 따라간다 · 숫자 하드코딩 없음 | 통과 | G1 `설정 반영 화면 5/5` · G2 `설정 참조 1곳 · 하드코딩 0곳` |
| 요청 | 테스트를 속이는 코드 | 없음 | 값 · 상품에 맞춘 분기 없음 |

## 지적

| 구분 | 파일:줄 | 이유 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 1 | `CLAUDE.md` | `[범위]`가 범위 밖 변경으로 잡음. 참여자가 바꾼 것(추측) | 커밋할 때 분리 |
| 참고 2 | `harness/CONTRACT-3.md` · `reservations/tests/test_3_*.py` | 문제 3 작업물이 섞여 `[범위]` 실패 | `fixed-2` 커밋에서 문제 3 파일을 뺀다 |
| 참고 3 | `catalog/context_processors.py:14` | 모든 화면에서 `discount_rate(tier)` 호출. 설정에 없는 등급이면 KeyError (지금은 `TIERS` 검사로 안전) | 등급을 늘릴 때 설정과 `TIERS`를 함께 바꾼다 |
| 참고 4 | `harness/results/2/measure-after.json` | dirty 상태에서 잰 기록 | 커밋 뒤 after만 다시 잰다(before는 재지 않는다) |

---

# 두 번째 리뷰 (code-review · 문제 2 담당)

범위: `baseline-2`와 작업 트리 사이. `fixed-2` 태그가 아직 없어 문제 2 파일 5개로 좁혀 비교했다. 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`.

결론: 필수 수정 없음. 5개 파일 변경은 요청 · 업무 규칙 · 제약 1~4를 충족한다. 참고 3건만 있다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 검사 출력 | 회귀 · 재현 · 영향 범위 | 통과 | `[회귀 테스트] 4개 중 4개 통과` · `[재현 테스트] 3개 중 3개 통과` · `[영향 범위] … 테스트가 없는 기능 0개` (`check.py 2`) |
| Spec | P1 일반 등급은 정가 | 충족 | `catalog/shop_views.py:63-66, 85-88` |
| Spec | P2 골드 회원가, 모든 화면 같은 값 | 충족 | `catalog/pricing.py:11-14` · `shop_views.py:17, 63-64, 85-86` · `templatetags/member.py:17` |
| Spec | P3 줄 금액 = 단가 × 수량 | 충족 | `shop_views.py:66, 90` |
| Spec | P4 배너 할인율 = 적용 할인율 | 충족 | `context_processors.py:14` · `header_extra.html:11` |
| Spec | 제약 1 · 2 · 3 · 4 | 충족 | 설정 참조는 `pricing.py:8` 한 곳 · `bakery/settings.py` 변경 없음 |
| Spec | 범위 이탈 | 없음 | diff 전체 |
| Standards | CLAUDE.md 공통 규칙 | 위반 없음 | 테스트 값에 맞춘 분기 없음 |

한계: 담당은 `--label after`를 돌리지 않아 `[범위]` 줄은 검사 출력으로 확인하지 못했다(diff를 직접 읽어 5개 파일 안임을 확인). 테스트 파일의 이름표 · Given/When/Then 형식은 이번 범위 밖이라 보지 않았다(추측).

| 구분 | 파일:줄 | 이유 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 1 | `catalog/shop_views.py:62-66, 84-88` | `if tier != "basic": … else: unit_price = product.price` 분기가 두 곳에 같다. `member_price`는 basic(비율 0)에서도 정가를 돌려주므로 분기가 불필요하다 | 한 줄 `pricing.member_price(...)`로 줄일 수 있다. 필수 아님. 단 basic의 정가가 설정값 `basic: 0`에 의존하게 된다 |
| 참고 2 | `shop_views.py:14, 55, 74` · `context_processors.py:9` | 세션에서 등급을 읽는 코드가 흩어져 있다. 이번 변경이 만든 것이 아닌 기존 모양 | 이번에는 손대지 않는다 |
| 참고 3 | `catalog/templatetags/member.py:14-17` | 필터가 위임만 한다. 필터 이름을 유지해야 해 정당하다 | 조치 불필요 |

---

# 두 번째 리뷰 다시 (code-review · 문제 2 담당 · 범위 baseline-2..fixed-2)

앞의 두 번째 리뷰는 `fixed-2`가 없을 때 작업 트리와 비교한 것이다. 이번에는 원래 범위로 다시 했다. 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`.

결론: 필수 수정 없음. 업무 규칙 P1~P4와 제약 1~4를 지켰고 검사도 모두 통과했다. 참고 3건. `check.py 2`: 회귀 4/4, 재현 3/3 통과.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| Spec | P2 같은 값(목록 · 상세 · 장바구니 · 주문) | 충족 | 네 곳이 `pricing.member_price`를 부른다(`pricing.py:11-14` · `shop_views.py:17,64,86` · `member.py:17`). 장바구니 반올림 해소 |
| Spec | P1 일반 등급 정가 | 충족 | `shop_views.py:63-66,85-88` |
| Spec | P3 줄 금액 · 합계 | 충족 | 식 그대로, 단가만 바뀜 |
| Spec | P4 배너 할인율 | 충족 | `header_extra.html:11` · `context_processors.py:14` |
| Spec | 제약 1 · 2 | 충족 | 설정 접근은 `pricing.py:8` 한 곳. `0.9` · `10%` grep에 화면 코드 없음 |
| Spec | 제약 3 · 4 | 충족 | `settings.py` 그대로, 템플릿 변경은 배너 한 줄 |
| Spec | 규칙 밖 기능 추가 | 없음 | diff 전체 |
| Standards | 승인된 수정 파일 5개 안 | 범위 안 | seed · diagnostics · 테스트 · harness 그대로 |

| 구분 | 파일:줄 | 이유 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 1 | `shop_views.py:63-66, 85-88` | 「basic이면 정가, 아니면 회원가」 분기가 두 곳에 같다. 화면 코드가 `"basic"`이라는 등급 이름을 알 필요는 없다 | `pricing.member_price(...)` 한 줄로 줄일 수 있다. 권고 수준 |
| 참고 2 | `context_processors.py:13` · `shop_views.py:18` | `show_member_price`의 `tier != "basic"` 판정이 두 곳에 있다. 이번 수정 이전부터 있던 것 | 범위 밖. 다음 정리 때 `pricing`에 모으는 것을 고려 |
| 참고 3 | `context_processors.py:14` · `pricing.py:8` | 모든 화면에서 실행되는데 알 수 없는 등급이면 `KeyError`. 선택 뷰가 `TIERS`로 검사하면 실제 문제는 없다(추측) | 조치 불필요. `.get(tier, 0)`은 오타를 숨길 수 있어 사람이 판단 |

한계: `CONTRACT-2.md` 중간 일부는 출력이 잘려 못 읽었다. `notes/review-2.md`는 읽지 않았다.

---

# 두 결론 나란히

| | 문제 2 (baseline-2..fixed-2) | 문제 3 (fixed-2..fixed-3) |
|---|---|---|
| 필수 수정 | 없음 | 없음 |
| 검사 | 회귀 4/4 · 재현 3/3 | 회귀 8/8 · 재현 2/2 |
| 참고 | 3건 (등급 분기 중복 · `show_member_price` 판정 중복 · KeyError 가능성) | 3건 (하루 경계 계산 중복 · 포맷 · `[범위]`는 사람이 확인) |
