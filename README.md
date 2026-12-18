# 장바구니 — 큐레이션 허브 (정적 사이트 배포 패키지)

2026-12-18 · **통합 32종(1차 8 + 2차 저가 12 + 2차 중·고가 12)** · GitHub Pages 무료 배포용 · 외부 유료 API·DB 0원

---

## 1. 이 폴더가 뭔가

| 항목 | 내용 |
|---|---|
| 사이트 | `index.html` 한 장 + `notice/` 안내 페이지 + `404.html` |
| 상품 | `data/products.json` 하나가 정본. 링크·가격·상태는 이 파일만 고치면 화면에 반영된다 |
| 디자인 | C팀 UI 시안 v1(딥그린 `#123B34` / 종이톤 `#FBFBF8`) 그대로 + 컬렉션 11개 색값 |
| 기술 | HTML+CSS+JS · 프레임워크 0 · 웹폰트 0 · 외부 요청 0 (HTML+CSS+JS+JSON 합계 253KB) |

> 2026-12-18 업데이트 — **U1~U5 전환율 개선 + 제품 스니펫(JSON-LD) 보완** 반영. 아래 §3-2 참고.

```
site/
├─ index.html            홈 (상품 32장 · 컬렉션 탭 12개 · 필터 · 검색 · 정렬 · 기준 안내)
├─ styles.css            전체 스타일 (반응형: 데스크톱 4열 / 모바일 1열)
├─ app.js                data/products.json 동기화 + 필터·검색·정렬
├─ data/products.json    ★ 상품 정본 32종 (링크만 바꾸면 즉시 반영)
├─ notice/index.html     대가성 고지·가격 표기 기준·이미지 원칙
├─ 404.html              오류 페이지
├─ assets/og-cover.png   OG 이미지 1200×630 (자체 제작)
├─ robots.txt            수집 허용 + Sitemap
├─ sitemap.xml           홈 + 안내 2개 URL
├─ .nojekyll             GitHub Pages 밑줄 폴더 이슈 방지 (필수)
└─ README.md             이 문서
```

### 1-1. 컬렉션 11개와 상품 수

| 컬렉션 | 상품 | 컬렉션 | 상품 |
|---|---|---|---|
| 살림 | 3 | 반려 | 2 |
| 식탁 | 7 | 주방 | 2 |
| 옷장 | 2 | 뷰티 | 2 |
| 가전 | 5 | 디지털 | 1 |
| 건강 | 5 | 유아 | 1 |
| 차량 | 2 | **합계** | **32** |

- 상품이 0건인 컬렉션은 탭을 만들지 않는다(빌드 규칙). 지금은 11개 모두 상품이 있다.

---

## 2. 배포 (약 10분)

1. GitHub에 **공개 저장소**를 하나 만든다 (예: `coupang-partners-hub`).
2. 이 폴더의 **내용물 전체**를 저장소 루트에 올린다 (`.nojekyll` 포함 — 숨김 파일이라 빠지기 쉽다).
   ```
   git init && git add -A && git commit -m "장바구니 허브 v2 (32종)"
   git branch -M main && git remote add origin <저장소 주소> && git push -u origin main
   ```
3. 저장소 → Settings → Pages → Source: `Deploy from a branch` / Branch: `main` / Folder: `/ (root)` → Save.
4. 1~2분 뒤 `https://<계정>.github.io/coupang-partners-hub/` 가 열린다.

### 2-1. 배포 전 반드시 바꿔야 하는 2가지

| # | 대상 | 방법 |
|---|---|---|
| 1 | **사이트 주소** — 지금은 `https://USERNAME.github.io/coupang-partners-hub/` 플레이스홀더 | `python3 build/set_site_url.py --url https://내계정.github.io/coupang-partners-hub/` (index·notice·sitemap·robots·products.json 한 번에 교체) |
| 2 | **검색 등록 코드** — `GOOGLE_SITE_VERIFICATION_CODE_PLACEHOLDER` / `NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER` | 구글 서치콘솔·네이버 서치어드바이저에서 받은 코드로 `index.html`·`notice/index.html`의 `content="..."` 두 곳을 바꾼다 |

- 쿠팡파트너스 **활동 채널**에 이 주소를 등록해야 최종승인 반려를 피할 수 있다(A팀 확인 항목).
- 배포 후 `robots.txt`·`sitemap.xml`이 200으로 열리는지, 홈·안내 페이지가 목록에 뜨는지 확인한다.

---

## 3. 상품 링크 32개를 받았을 때 (JSON만 고치면 끝)

`data/products.json`에서 해당 상품의 **`link`** 를 넣고 **`link_status`** 를 `pending` → `active`로 바꾼다.
`data/products.json`은 서버에서 실행 시점에 읽히므로, **HTML을 다시 굽지 않아도** 새로 고치면 바로 반영된다.

```json
{
  "product_id": "living-0101",
  "link": "https://link.coupang.com/a/발급받은링크",
  "link_status": "active",
  "link_issued_by": "A팀(최광준 님 계정)",
  "link_issued_at": "2026-12-19T10:00:00+09:00",
  "price": 16000,
  "price_checked_at": "2026-12-19"
}
```

| `link_status` | 화면 |
|---|---|
| `pending` | 카드 노출 + **링크 준비중** 배지 + 버튼 **쿠팡에서 찾기**(예비 홈 링크) + 검색어 복사 안내 |
| `active` | 카드 노출 + 해당 상품 링크로 연결 (배지 사라짐) · 버튼 `쿠팡에서 보기` |
| `sold_out` | 카드 유지 + **품절** 배지, 버튼 `판매처 확인` |
| `expired` | 카드 흐림 + **판매 종료** 배지, 버튼 `쿠팡에서 찾기` |

- 상품별 검색어는 `coupang_search` 필드에 들어 있다. 카드에 `검색어: …` 한 줄로 표시되고 옆의 **복사** 버튼으로 클립보드에 담긴다. 링크 발급 화면에서 그대로 쓰면 된다.
- 2차 24종의 표시가는 C팀 `○원대` 표기를 허브 규칙(조회 시점 값 + 확인일)에 맞춰 숫자로 옮겼다. 금액은 C팀 원본 값 그대로다.

### 3-1. 상품을 추가·삭제할 때만 (선택)

정적 HTML(검색 로봇이 읽는 부분)도 함께 갱신해야 한다.

```bash
python3 build/merge_batch2.py          # 1차 8 + 2차 24 → data/products.json (원자료에서 재생성)
python3 build/merge_batch2.py --check  # 정본이 원자료와 어긋나면 exit 1
python3 build/build_static.py          # index.html 카드·탭·통계·JSON-LD 재생성
python3 build/build_static.py --check  # JSON과 HTML이 어긋나면 exit 1
```

- 2차 원자료 사본: `../data/batch2/wave1.json`(저가 12종) · `wave2.json`(중·고가 12종)
- `merge_batch2.py`는 교차 추천의 `product_id`를 상품명과 대조해 교정한다. C팀 wave1 원본에 있던 오기 9건은 `_readme.cross_reference_fix.corrections`에 기록돼 있다.

---

### 3-2. 2026-12-18 반영분 (U1~U5 · 제품 스니펫)

| # | 항목 | 구현 |
|---|---|---|
| U1 | pending 카드 문구 | 버튼 `쿠팡에서 찾기`, 안내 `링크 준비중 · 쿠팡 홈으로 이동 → 검색창에 '<검색어>'` |
| U2 | 상단 배치 | `products` 배열 순서 = 카드 추천순. **1차 직링크 active 7종 → 15만 원 이상 3종(로봇청소기·공기청정기·블랙박스) → 나머지 가격 낮은 순** |
| U3 | `?q=` 딥링크 | `/?q=로봇청소기` 로 열면 검색 필터가 바로 적용되고 검색창에도 값이 들어간다. 검색 입력 시 주소의 `q` 도 갱신(`?c=` 와 동일 방식) |
| U4 | 검색어 표시 | 모든 카드에 `검색어: …` (모델명 포함, 두 줄까지 표시) |
| U5 | 원클릭 복사 | `복사` 버튼 → 클립보드 + `복사됨` 라벨·토스트. 클립보드 API 가 막힌 환경은 임시 textarea 방식으로 대체 |
| SEO | 제품 스니펫 | `Product` 마다 `offers`(price·priceCurrency·priceValidUntil) + `sku`·`brand`·`description`. **active 상품만** `availability: InStock`·`url`(직링크). pending 은 판매처 URL·재고를 지어내지 않는다. `aggregateRating`·`review` 는 실제 값이 없어 넣지 않음 |

- `priceValidUntil` 은 `site.price_valid_until`(현재 `2026-12-25`, 다음 갱신일) 한 곳에서 관리한다. 지난 날짜가 되면 Google 이 "유효기간이 지난 가격"으로 경고하므로 갱신할 때 함께 올린다.

## 4. 검수 (다시 돌리고 싶을 때)

```bash
# 1) 콘텐츠·규정·SEO 정적 검사 (104항목 — 제품 스니펫·검색어 복사·딥링크·상단 배치 포함)
python3 build/check_content.py

# 2) 링크 치환 시나리오 검증 (JSON만 고치면 화면이 따라오는지)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/test_link_swap.py

# 3) 실제 렌더 검수 + 미리보기 캡처 (데스크톱 1440×900 · 모바일 390×844)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/qa_render.py
```

- 결과: `../qa_report.json`, 미리보기: `../site32_preview_desktop.png` · `../site32_preview_mobile.png`
- 렌더 검수는 **컬렉션 탭 11개를 모두 눌러** 카드 수가 정본과 맞는지, `?q=` 딥링크·복사 버튼이 실제로 동작하는지까지 확인한다.
- 이 검수 도구는 2026-12-18 U1~U5 반영 이전에 만든 `merge_batch2.py`(원자료 재생성)와 달리, 지금은 `products.json` 순서가 추천순이라 `merge_batch2.py --check` 는 DRIFT 로 뜬다. **이미 반영된 정본을 원자료로 되돌리지 않는다**(순서·검색어가 초기화된다). 상품 추가·삭제 때만 수동으로 맞춘다.
- 미리보기 캡처에는 검수 환경 한글 폰트(나눔고딕)를 임시 주입한다. **배포본은 웹폰트를 쓰지 않는다**(0KB, 시스템 스택).

---

## 5. 규정·표기 원칙 (이 패키지에 반영된 것)

- **대가성 고지 3중**: 모든 페이지 최상단 고지 바 + 화면 하단 고정 고지 바 + 카드마다 `파트너스` 배지, 푸터에 전문.
  문구는 `이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.` (조건부 표현 없음)
- **가격**: 카드마다 `조회 시점 기준 · YYYY-MM-DD` 표기(확인일 2026-12-08~18). 가격·순위를 단정하는 표현 0건(자동 검사).
- **이미지**: 파트너스 제공 이미지만 허용. 현재 32종 모두 이미지가 없어 **자체 제작 아이콘 38종**으로 표시하며, 이미지 태그가 없다(깨진 이미지 0).
- **클릭 유도 금지**: 버튼 문구는 링크가 있으면 `쿠팡에서 보기`, 링크가 없으면 `쿠팡에서 찾기` 로 고정(검색어 복사 안내 동반). 구매를 재촉하는 문구 없음.
- **링크 속성**: 모든 상품 링크 `rel="sponsored nofollow noopener"` + `target="_blank"`.
- **건강·뷰티·유아 표현**: 영양제·홍삼·크림·사료는 정·포 수, 용량, 사용 순서만 쓴다. 효과를 암시하는 문구 0건(자동 검사).
- **상품별 주의 문구**: 자동차 유리 전용, 멸균 우유, 교체모 별매, 물걸레 별도 모델, 필터 정보 미확인 등은 카드에 `caution` 줄로 남겼다.

---

## 6. 확인이 필요한 것 (이 패키지에 반영하지 못한 것)

| # | 항목 | 상태 |
|---|---|---|
| 1 | 상품 링크 32건 | **1차 7종 연결 완료(`active`)** · 듀플렉스 가습기(0107)는 링크 도착지 상품 불일치로 `pending` 유지 · 2차 24종 `pending` + 예비 홈 링크 유지 — 2026-12-18 |
| 2 | 파트너스 제공 상품 이미지 | **없음** — 자체 아이콘으로 표시 중. 이미지 URL을 받으면 `image_url`에 넣고 `index.html` 카드만 갱신(빌드 필요) |
| 3 | 가격 재확인 | 2026-12-08~18 조회 값. 스타벅스 캡슐(12-08)과 하기스(12-15)는 조회일이 가장 오래됐다. 링크 발급 시점에 파트너스 화면 값으로 갱신 권장 |
| 4 | 검색 등록 코드 | 구글 서치콘솔 코드 반영 완료 · 네이버 서치어드바이저는 미발급(플레이스홀더) |
| 5 | 사이트 주소 | 반영 완료 — `https://chlrhkdwns12-boop.github.io/jangbaguni-hub/` |
| 6 | 로얄캐닌 라인 표기 | 단가 집계 사이트 상품명이 `로얄캐닌 8kg`까지만 확인돼, 미니 인도어 여부는 링크에서 확인해야 한다 |

---

*제작: B팀(@jun999) · 검수: check_content.py 76항목 PASS / qa_render.py 32항목 PASS / test_link_swap.py 5항목 PASS · 2026-12-18*
