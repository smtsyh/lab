# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 요청 주소 → 뷰 → 템플릿 → 모델 순서로 읽었다.

## 1. 왜 느린가

### 코드를 따라간 길

1. 주소: `catalog/urls.py:9` `products/` → `catalog.views.product_list`
2. 뷰: `catalog/views.py:29` `Product.objects.filter(is_active=True).order_by(...)` — `select_related` · `prefetch_related`가 없다. 목록 쿼리 1번에 상품 행만 가져온다.
3. 템플릿: `templates/catalog/product_list.html:17` 상품마다 한 줄씩 돌면서 상품 객체의 값을 다시 읽는다.
4. 모델: 그 값을 읽을 때마다 쿼리가 나간다.

| 줄 | 읽는 값 | 쿼리가 나가는 이유 | 상품 1개당 쿼리 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 뷰에서 `select_related("category")`를 안 해서 종류를 행마다 따로 읽는다 | 1 |
| `product_list.html:23` → `catalog/models.py:54` | `ingredient_names` | `self.ingredients.order_by("name")`는 새 쿼리다 | 1 |
| `product_list.html:24` → `catalog/models.py:62` | `stock_total` | `self.stocks.filter(...).aggregate(...)`는 새 쿼리다 | 1 |
| `product_list.html:27` → `catalog/models.py:68` | `rating_summary` (같은 줄에서 **2번** 부른다: `{% if … == '리뷰 없음' %}`와 `{{ … }}`) | 부를 때마다 `self.reviews.filter(...).aggregate(...)`가 나간다 | 2 |
| | | 합계 | **5** |

상품과 무관하게 나가는 쿼리:

- 상품 목록 쿼리 1번 (`views.py:29`). `{{ products|length }}`(`product_list.html:5`)가 쿼리셋을 한 번 채우고 `{% for %}`가 그 결과를 다시 쓰므로 목록 쿼리는 1번이다.
- 종류 필터의 `category_nav()` 1번 (`views.py:37`, 정의 `views.py:9`)
- `?category=`가 있을 때만 `get_object_or_404(Category, …)` 1번 (`views.py:33`)
- 회원 등급은 `signed_cookies` 세션이라(`bakery/settings.py:31`) 쿼리가 나가지 않는다. `catalog/context_processors.py`도 쿼리가 없다.

### 계산 vs 측정 (`harness/results/1/measure-repro.json`)

| 화면 | 상품 수 | 읽은 대로 계산 | 잰 쿼리 수 | 맞나 |
|---|---|---|---|---|
| `?category=cake` | 20 | 5 × 20 + 3 = 103 | 103 | 맞다 |
| `?category=bread` | 120 | 5 × 120 + 3 = 603 | 603 | 맞다 |
| 전체 | 600 | 5 × 600 + 2 = 3,002 | 3,002 | 맞다 |

계산이 세 화면 모두 정확히 맞아서 원인으로 본다. 고정 쿼리가 2개 또는 3개로 다른 까닭도 종류를 고른 화면에서만 `get_object_or_404`가 한 번 더 나가기 때문이다.

시간은 쿼리 수에 비례한다: 2,257.5ms ÷ 3,002 ≈ 0.75ms, 448.3ms ÷ 603 ≈ 0.74ms, 98.3ms ÷ 103 ≈ 0.95ms. 쿼리 하나의 값은 같고 개수만 상품 수만큼 늘어난다.

**원인(한 줄):** 상품 목록에서 상품마다 종류 · 재료 · 재고 · 리뷰(2번)를 따로 읽는 N+1 쿼리다. 뷰가 연관 데이터를 미리 가져오지 않고, 모델의 세 값이 호출마다 새 쿼리를 만든다.

## 2. 어떻게 고치나 — 방법 두 가지

| | 방법 A: 미리 가져오고 모델 값을 그 결과로 계산 | 방법 B: 뷰에서 한 번에 계산해 템플릿에 넘김 |
|---|---|---|
| 내용 | 뷰에 `select_related("category")` + `prefetch_related("ingredients", "stocks__store", "reviews")`. 모델의 `ingredient_names` · `stock_total` · `rating_summary`가 `.all()`로 가져온 결과를 파이썬에서 정렬 · 합산 · 평균한다 | 뷰가 같은 prefetch를 하고 상품마다 값을 계산해 행 목록으로 만들어 넘긴다. 템플릿이 `product.xxx` 대신 그 행의 값을 쓴다 |
| 바꾸는 파일 | `catalog/models.py` · `catalog/views.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 쿼리 수 | 상품 수와 무관: 상품 1 + 종류 필터 1 + prefetch 3(재료 · 재고(+매장) · 리뷰) 안팎 = 6~7개 (`G1`의 8개 이하) | 같다 |
| 화면 값 | 같은 규칙 코드(R3 · R4 · R5)를 그 자리에서 고친다 | R3 · R4 · R5 계산을 뷰에 다시 써야 한다(모델에 같은 규칙이 두 군데 생긴다) |
| 위험 | `rating_summary`는 상품 상세도 쓴다(`product_detail.html:21`). 상세는 prefetch가 없으므로 `.all()`이 쿼리 1번으로 같은 값을 준다 | 목록 템플릿 구조가 바뀌어 `data-col` 칸을 잘못 옮길 수 있다 |
| 제약 | 쿼리셋 prefetch는 요청마다 다시 읽는다. 결과를 저장하지 않으므로 제약 2 · R7을 지킨다. 한 화면에 모두 보인다(제약 1) | 같다 |

**추천: 방법 A.** 둘 다 파일은 2개지만 A는 템플릿이 그대로라 화면 값과 `data-col` 구조가 바뀔 여지가 없고, R3 · R4 · R5 규칙이 모델 한 곳에만 있다. 대신 모델의 `rating_summary`가 상세 화면과 공유되는 점을 테스트로 지켜야 한다.

고칠 때 주의할 점:

- 파이썬에서 평균을 낼 때 R5의 반올림은 `ROUND_HALF_UP`을 그대로 쓴다(`round()`는 4.25 → 4.2로 규칙과 다르다).
- 재료는 이름 가나다순, 재고는 `store.is_open`이 참인 것만 더한다. `prefetch`한 데이터는 `.filter()` · `.order_by()`를 쓰면 prefetch를 버리고 새 쿼리가 나가므로 `.all()`만 쓴다.
- 숨김 리뷰(`is_hidden=True`)는 평균과 개수에서 뺀다. prefetch는 `Prefetch("reviews", queryset=Review.objects.filter(is_hidden=False))`로 줄여도 된다(수정 단계에서 정한다).
- `@property`를 `cached_property`로 바꿔 요청 사이에 값을 남기면 안 된다(R7). 상품 객체는 요청마다 새로 만들어지므로 요청 안에서 한 번만 계산하는 것은 괜찮다.

## 3. 어디까지 영향이 가나

바꿀 코드마다 쓰는 곳을 검색했다(`ingredient_names | stock_total | rating_summary | category_nav | product_list.html`).

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 화면 · 기능 |
|---|---|---|
| `catalog/views.py:product_list` | `catalog/urls.py:9` | 상품 목록의 모든 줄(전체 · 종류 선택) |
| `catalog/models.py:Product.ingredient_names` | `product_list.html:23`만 | 목록의 주요 재료 칸(R3) |
| `catalog/models.py:Product.stock_total` | `product_list.html:24`만 | 목록의 재고 칸(R4) |
| `catalog/models.py:Product.rating_summary` | `product_list.html:27`(2번), **`product_detail.html:21`** | 목록의 별점 칸(R5), **상품 상세의 리뷰 머리 별점** |

- 함께 영향받는 화면: **상품 상세 `/products/<slug>/`** (`rating_summary`를 쓴다). 상세는 재료 · 재고를 `shop_views.py:24-26`에서 따로 쿼리해서 `ingredient_names` · `stock_total`과 무관하다.
- `category_nav()`(`views.py:9`)는 홈(`views.py:22`)도 쓰지만 이번에 바꾸지 않는다.
- 상품 목록은 회원가 칸(`show_member_price`)과 `member_price` 필터가 있으나 이번 요청 밖이다(`notes/problems.md` 제외 범위).
- 예약 화면(`reservations/views.py:21`)은 `Product`를 따로 쿼리하고 위 세 값을 쓰지 않으므로 영향이 없다.

### 지킬 기능 후보 (`notes/keep-1.md`에 없는 것 포함)

| 기능 | 체크리스트(`keep-1.md`)에 있나 |
|---|---|
| 판매 중인 상품만 보인다(R1) | 예시 한 줄만 있고 이 기능은 없다 — 더해야 한다 |
| 종류 순서 · 상품명 가나다순 나열(R2) — 뷰의 `order_by`를 건드리므로 | 없다 |
| 주요 재료 3개까지 · 「외 N개」(R3) ★ | 없다 |
| 재고는 영업 매장만 더하고 0이면 「품절」(R4) ★ | 「재고가 없으면 품절」(예시)만 있다. 휴업 매장 제외 기능이 빠져 있다 |
| 평균 별점은 숨김 리뷰를 빼고 반올림(R5) ★ | 없다 |
| 상품 상세의 별점 — **상세 화면도 같은 `rating_summary`를 쓴다** ★ | 없다. 새 기능이다 |
| 상품명을 누르면 상세로 간다(R6) | 없다 |
| 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다(R7) ★ — 미리 가져오기가 값을 남기지 않는지 | 없다 |
| 판매 중인 상품을 한 화면에 모두 보인다(제약 1) | 없다 |
| 종류 필터에 판매 중 상품 수가 보인다 — `category_nav()`는 안 바꾸지만 같은 화면 | 없다 |

## 4. 기록 위치

- `harness/CONTRACT-1.md` 「문제 기록」의 「원인 분석 추천안」 여섯 항목과 「영향 범위」 표 앞 세 칸에 위 결과를 적었다.
