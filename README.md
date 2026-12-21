# 장바구니 — 큐레이션 허브 (정적 사이트 배포 패키지)

2026-12-19 갱신 · **통합 32종(1차 8 + 2차 저가 12 + 2차 중·고가 12)** · GitHub Pages 무료 배포용 · 외부 유료 API·DB 0원

> 이번 갱신의 변경·배포·검수 안내는 **`README_PATCH.md`** 를 먼저 읽는다(F5 '이번 주 먼저 볼 3종' 띠 · SEO 후속 · 네이버 코드 위치 · rollback).

---

## 1. 이 폴더가 뭔가

| 항목 | 내용 |
|---|---|
| 사이트 | `index.html` 홈(하이라이트 띠 **`이번 주 먼저 볼 3종`** 포함) + `c/<id>/` 컬렉션 11페이지 + `notice/` 안내 + `404.html` |
| 상품 | `data/products.json` 하나가 정본. 링크·가격·상태·주간 3종(`site.weekly_picks`)은 이 파일만 고치면 화면에 반영된다 |
| 디자인 | C팀 UI 시안 v1(딥그린 `#123B34` / 종이톤 `#FBFBF8`) 그대로 + 컬렉션 11개 색값 |
| 기술 | HTML+CSS+JS · 프레임워크 0 · 웹폰트 0 · 외부 요청 0 (홈 HTML+CSS+JS+JSON 합계 **267.8KB**, 컬렉션 페이지 평균 16.3KB) |

```
site/
├─ index.html            홈 (F5 '이번 주 먼저 볼 3종' 띠 · 상품 32장 · 컬렉션 탭 12개 · 필터 · 검색 · 정렬 · 기준 안내)
├─ c/<id>/index.html     ★ 컬렉션 정적 페이지 11개 (살림·식탁·옷장·가전·건강·차량·반려·주방·뷰티·디지털·유아)
├─ styles.css            전체 스타일 (반응형: 데스크톱 4열 / 모바일 1열)
├─ app.js                data/products.json 동기화 + 필터·검색·정렬
├─ data/products.json    ★ 상품 정본 32종 (링크만 바꾸면 즉시 반영)
├─ notice/index.html     대가성 고지·가격 표기 기준·이미지 원칙
├─ 404.html              오류 페이지
├─ assets/og-cover.png   OG 이미지 1200×630 (자체 제작)
├─ robots.txt            수집 허용 + Sitemap
├─ sitemap.xml           홈 + 안내 + 컬렉션 11 = 13 URL (lastmod 2026-12-19)
├─ .nojekyll             GitHub Pages 밑줄 폴더 이슈 방지 (필수)
├─ README_PATCH.md       ★ 이번 패치 배포·검수·rollback 안내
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

### 2-1. 배포 전 확인 (주소·검색 코드)

| # | 대상 | 상태 |
|---|---|---|
| 1 | **사이트 주소** — `site.base_url` = `https://chlrhkdwns12-boop.github.io/jangbaguni-hub/` | **반영됨** (canonical·og:url·JSON-LD·sitemap·robots·컬렉션 11페이지 전부 같은 주소). 주소가 바뀌면 `python3 build/set_site_url.py --url …` 실행 후 `build_static.py`·`build_collections.py` 재실행 |
| 2 | **구글 서치콘솔** `UFTfoIYdx-…` | **반영됨** |
| 3 | **네이버 서치어드바이저** — `NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER` | **대기** — A팀 코드 수령 후 `index.html`·`notice/index.html` 2곳. `README_PATCH.md` §2 참고 |

- 쿠팡파트너스 **활동 채널**에 이 주소를 등록해야 최종승인 반려를 피할 수 있다(A팀 확인 항목).
- 배포 후 `robots.txt`·`sitemap.xml`이 200으로 열리는지, 홈·안내·컬렉션 페이지가 목록에 뜨는지 확인한다.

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
| `pending` | 카드 노출 + **링크 준비중** 배지 + 예비 홈 링크(`site.default_link`)로 연결 |
| `active` | 카드 노출 + 해당 상품 링크로 연결 (배지 사라짐) |
| `sold_out` | 카드 유지 + **품절** 배지, 버튼 `판매처 확인` |
| `expired` | 카드 흐림 + **판매 종료** 배지 |

- 상품별 검색어는 `coupang_search` 필드에 들어 있다. 링크 발급 화면에서 그대로 쓰면 된다.
- pending 카드는 버튼이 **쿠팡에서 찾기**로 바뀌고, 안내 줄에 `쿠팡 홈으로 이동 → 검색창에 '<검색어>'`가 붙는다(검색어 복사 버튼 포함).
- 2차 24종의 표시가는 C팀 `○원대` 표기를 허브 규칙(조회 시점 값 + 확인일)에 맞춰 숫자로 옮겼다. 금액은 C팀 원본 값 그대로다.

### 3-1. 정적 HTML 다시 굽기 (링크만 바꿀 때는 불필요)

링크·상태·가격만 바꿀 때는 `data/products.json` 만 저장하면 화면이 따라온다(앱이 실행 시 JSON을 읽어 카드를 갱신).
**카드 문구·검색어·순서·컬렉션, 상품 추가/삭제**처럼 정적 HTML에 박히는 값이 바뀌면 다시 굽는다.

```bash
python3 build/build_static.py             # index.html 카드·탭·통계·F5 띠·푸터 컬렉션 링크·JSON-LD 재생성
python3 build/build_static.py --check      # JSON과 HTML이 어긋나면 exit 1
python3 build/build_collections.py         # c/<id>/ 11페이지 + sitemap.xml 재생성
python3 build/build_collections.py --check
```

- 2차 원자료 사본: `../data/batch2/wave1.json`(저가 12종) · `wave2.json`(중·고가 12종)
- `merge_batch2.py`는 **원자료에서 32종을 처음 조립할 때만** 쓴다. 라이브 필드(직링크·발급일)가 있는 정본에는 `--force` 없이 쓰지 않는다(덮으면 링크가 사라진다). `--check`는 2차 24종의 가격·수수료·구성이 C팀 원자료와 맞는지만 대조한다.
- `merge_batch2.py`는 교차 추천의 `product_id`를 상품명과 대조해 교정한다. C팀 wave1 원본에 있던 오기 9건은 `_readme.cross_reference_fix.corrections`에 기록돼 있다.
- 컬렉션 페이지 문구(title·description·h1)는 `build/build_collections.py`의 `SEO` 사전에서 고친다(상품 카드는 JSON에서 자동).

---

## 4. 검수 (다시 돌리고 싶을 때)

```bash
# 1) 콘텐츠·규정·SEO 정적 검사 (91항목 — 32종 구성·교차 추천·JSON-LD offers·sitemap 404·컬렉션 페이지·F5 띠 포함)
python3 build/check_content.py

# 2) SEO P0·F5 검사 (37항목 — JSON-LD 유효성·sitemap 13 URL·컬렉션 11페이지 메타/JSON-LD/링크·A9·F5·깨진 링크 0·canonical/OG)
python3 build/check_seo.py

# 3) 링크 치환 시나리오 검증 (JSON만 고치면 화면이 따라오는지)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/test_link_swap.py

# 4) 실제 렌더 검수 + 미리보기 캡처 (데스크톱 1440×900 · 모바일 390×844 · 컬렉션 11페이지)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/qa_render.py
```

- 결과: `../qa_report.json`, 미리보기: `../site32_preview_desktop.png` · `../site32_preview_mobile.png` · F5 스크린샷: `../site_f5_desktop_viewport.png` · `../site_f5_desktop_strip.png` · `../site_f5_mobile_viewport.png` · `../site_f5_mobile_strip.png`
- 렌더 검수는 **컬렉션 탭 11개를 모두 눌러** 카드 수가 정본과 맞는지, 컬렉션 페이지 11개가 각각 독립 주소로 렌더되는지까지 확인한다.
- 미리보기 캡처에는 검수 환경 한글 폰트(나눔고딕)를 임시 주입한다. **배포본은 웹폰트를 쓰지 않는다**(0KB, 시스템 스택).
- `qa_render.py`는 `assets/og-cover.png`를 `build/og.html`에서 다시 그린다(2배 렌더 → LANCZOS 리샘플, 1200×630).

---

## 5. 규정·표기 원칙 (이 패키지에 반영된 것)

- **대가성 고지 3중**: 모든 페이지 최상단 고지 바 + 화면 하단 고정 고지 바 + 카드마다 `파트너스` 배지, 푸터에 전문. F5 띠 하단에도 고지 문구 1줄.
  문구는 `이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.` (조건부 표현 없음)
- **가격**: 카드마다 `조회 시점 기준 · YYYY-MM-DD` 표기(확인일 2026-12-08~18). 가격·순위를 단정하는 표현 0건(자동 검사).
- **이미지**: 파트너스 제공 이미지만 허용. 현재 32종 모두 이미지가 없어 **자체 제작 아이콘 38종**으로 표시하며, 이미지 태그가 없다(깨진 이미지 0).
- **클릭 유도 금지**: 버튼 문구는 `쿠팡에서 보기` 고정. 구매를 재촉하는 문구 없음.
- **링크 속성**: 모든 상품 링크 `rel="sponsored nofollow noopener"` + `target="_blank"`.
- **건강·뷰티·유아 표현**: 영양제·홍삼·크림·사료는 정·포 수, 용량, 사용 순서만 쓴다. 효과를 암시하는 문구 0건(자동 검사).
- **상품별 주의 문구**: 자동차 유리 전용, 멸균 우유, 교체모 별매, 물걸레 별도 모델, 필터 정보 미확인 등은 카드에 `caution` 줄로 남겼다.

---

## 6. 확인이 필요한 것 (이 패키지에 반영하지 못한 것)

| # | 항목 | 상태 |
|---|---|---|
| 1 | 상품 링크 32건 | **active 7 / pending 25** — 1차 7종만 발급(2026-12-18 09:56, A팀). 나머지 25종은 `pending` + 예비 홈 링크. 발급 즉시 §3 방식으로 치환 |
| 2 | 파트너스 제공 상품 이미지 | **없음** — 자체 아이콘으로 표시 중. 이미지 URL을 받으면 `image_url`에 넣고 `index.html` 카드만 갱신(빌드 필요) |
| 3 | 가격 재확인 | 2026-12-08~18 조회 값. `table-0007`(12-08)은 12-22에 14일, `appliance-0005`·`0004`(12-14) 12-28, `baby-0001`(12-15) 12-29 도래 — 주간 갱신에서 재확인 |
| 4 | 네이버 검색 등록 코드 | **placeholder(주석 상태)** — A팀 A1 코드 수령 후 `index.html`·`notice/index.html` 2곳 주석 해제 + 치환(`README_PATCH.md` §2) |
| 5 | 사이트 주소 | **반영됨** — `https://chlrhkdwns12-boop.github.io/jangbaguni-hub/` (§2-1) |
| 6 | 로얄캐닌 라인 표기 | 단가 집계 사이트 상품명이 `로얄캐닌 8kg`까지만 확인돼, 미니 인도어 여부는 링크에서 확인해야 한다 |

---

*제작: B팀(@jun999) · 2026-12-19 F5·SEO 후속 패치 검수: check_content.py 91항목 PASS / check_seo.py 37항목 PASS / qa_render.py 48항목 PASS / test_link_swap.py 5항목 PASS*
