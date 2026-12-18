---
title: "쿠팡파트너스 허브 SEO P0 패치 — 배포·검수 안내 (README_PATCH)"
kind: deployment-note
date: 2026-12-19
---

# 허브 SEO P0 패치 — 배포 안내

이 폴더는 **라이브 사이트 전체 배포본**이다(2026-12-19 08:08 라이브 스냅샷 + 이번 패치).
그대로 GitHub `chlrhkdwns12-boop/jangbaguni-hub` 저장소 루트에 덮어써 push 하면 된다.

- 저장소: `chlrhkdwns12-boop/jangbaguni-hub` (공개 · GitHub Pages · `main` / `root`)
- 라이브: https://chlrhkdwns12-boop.github.io/jangbaguni-hub/
- 배포 후 1~2분 내 반영. 확인: `index.html` 카드 32 · `sitemap.xml` URL 13 · `/c/living/` 200

---

## 1. 무엇이 바뀌었나 (요약)

| # | 파일 | 변경 | SEO 항목 |
|---|---|---|---|
| 1 | `data/products.json` | A9 "천연펄프 100%" → "천연펄프" · `brand` 누락 2종(`living-0102` 바숨 · `table-0004` 제주감귤) 보완 | S2·A9 |
| 2 | `index.html` | JSON-LD 전 32종 `offers`에 `availability: InStock` + `url` (active 7 직링크 / pending 25 `#product_id`) · `sku` 32/32 · `brand` 32/32 | **S2 P0** |
| 3 | `index.html` | 카드에 `id="<product_id>"` — JSON-LD `url` 앵커가 실제 착지 · 정적 카드에 검색어 줄 | S2 보조 |
| 4 | `sitemap.xml` | URL 2 → 13(홈·notice·컬렉션 11) · `lastmod` 2026-12-19 | **S3 P0** |
| 5 | `c/<id>/index.html` 신규 11개 | 컬렉션 정적 페이지(고유 title/description/canonical/OG·`CollectionPage` JSON-LD·상품 카드·고지) | S4 |
| 6 | `index.html` 푸터 · `styles.css` | 컬렉션 내부 링크 11개(내부 링크 그래프) | S5 |
| 7 | `assets/og-cover.png` | 공유 미리보기 "8선" → "32선" | 부수 수정 |
| 8 | `robots.txt` | `Disallow: /_patch/` · `Disallow: /README_PATCH.md` 2줄 추가(이 패키지의 `_patch/` 폴더가 색인되지 않도록). `Sitemap:` 줄은 그대로 |  |

자세한 상품별 변경(상품 ID·변경 항목·적용 시점)은 `_patch/hub_sync/CHANGES_2026-12-19.md`.

---

## 2. ★ 네이버 소유확인 코드 — A팀이 받은 즉시 딱 1줄 교체 (A1 대기)

현재 두 파일 모두 placeholder 그대로다(구조는 유지, 값만 바꾸면 된다).

```
index.html       12행:  <meta name="naver-site-verification" content="NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER" />
notice/index.html 12행:  <meta name="naver-site-verification" content="NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER" />
```

코드를 받으면 위 **2곳의 `content="..."` 값만** 네이버 서치어드바이저가 준 문자열로 바꾼다(따옴표·공백 그대로, 2곳 동일 값).

```bash
# 저장소 루트에서 (코드 예: 7f3c1a9e2b...)
CODE='네이버가_준_코드'
sed -i "s/NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER/$CODE/g" index.html notice/index.html
grep -n "naver-site-verification" index.html notice/index.html   # 2곳이 바뀌었는지 확인
git add index.html notice/index.html && git commit -m "네이버 서치어드바이저 소유확인 코드 반영" && git push
```

→ push 1~2분 뒤 네이버 서치어드바이저에서 **소유확인 → `sitemap.xml` 제출**(`https://chlrhkdwns12-boop.github.io/jangbaguni-hub/sitemap.xml`) → RSS 제출은 선택.

> 컬렉션 페이지 11개에는 네이버 메타를 넣지 않았다(홈 소유확인으로 사이트 전체가 검증된다). 홈·notice 2곳만 교체하면 끝.

---

## 3. 배포 전 자체 확인 (선택, 30초)

```bash
# 저장소 루트(= 이 폴더)에서
python3 _patch/build/check_content.py     # 콘텐츠·규정·JSON-LD·sitemap 84항목
python3 _patch/build/check_seo.py         # JSON-LD 유효성·sitemap 404·컬렉션 페이지 29항목
```

둘 다 `FAIL 0건` 이면 그대로 push. (파이썬 표준 라이브러리만 사용, 설치 필요 없음)

---

## 4. 배포 후 확인 체크리스트

| # | 확인 | 기대값 |
|---|---|---|
| 1 | `https://…/jangbaguni-hub/` | 200 · 카드 32 · 상단·하단 고지 정상 |
| 2 | `https://…/jangbaguni-hub/c/living/` | 200 · "살림 추천 3종" · 카드 3 |
| 3 | `/c/appliance/` `/c/table/` `/c/baby/` | 200 · 각 5·7·1종 |
| 4 | `https://…/sitemap.xml` | URL 13개 · `lastmod` 2026-12-19 |
| 5 | `https://…/robots.txt` | `Sitemap:` 라인 유지 |
| 6 | `https://…/#appliance-0005` | 해당 카드로 이동 |
| 7 | 구글 서치콘솔 → URL 검사 → `index.html` | `offers` 32개 인식(리치 결과 "상품" 감지) |
| 8 | 네이버 서치어드바이저 | 소유확인 완료 → 사이트맵 제출 |

---

## 5. 되돌리기 (rollback)

이 패치 직전 라이브 상태는 `_patch/hub_sync/site_before_2026-12-19/` 에 그대로 들어 있다.

```bash
# 저장소 루트에서
rsync -a --delete _patch/hub_sync/site_before_2026-12-19/ ./ --exclude _patch
git add -A && git commit -m "rollback: 2026-12-19 SEO 패치 이전 상태로 복구" && git push
```

---

## 6. 다음 갱신부터 (매주 금요일 루틴)

```bash
# 1) 라이브 products.json 을 정본으로 내려받아 수정 (가격·링크·상태·검색어)
# 2) 정적 HTML 다시 굽기
python3 _patch/build/build_static.py        # 홈 카드·탭·통계·JSON-LD
python3 _patch/build/build_collections.py   # 컬렉션 11페이지 + sitemap.xml
# 3) 검수
python3 _patch/build/check_content.py && python3 _patch/build/check_seo.py
```

- `build/*.py` 는 `site/data/products.json` 기준으로 HTML을 다시 만든다. **HTML을 손으로 고치지 말 것**(생성 구간 `<!-- cards:start -->`·`<!-- tabs:start -->`·`<!-- colfoot:start -->`·JSON-LD).
- `sitemap.xml` 의 `lastmod` 는 `build/build_collections.py` 의 `LASTMOD` 상수로 관리한다(현재 `2026-12-19`).
- `build/merge_batch2.py` 는 C팀 원자료에서 32종을 **처음 조립할 때만** 쓴다. 라이브 필드가 있는 정본에는 `--force` 없이 쓰지 않는다(직링크 소실 방지).
- `build/qa_render.py` 는 검수용 Playwright 스크립트다(배포본에는 영향 없음). 실행하면 `qa_report.json`·`site32_preview_*.png` 가 저장소에 생기고 `assets/og-cover.png` 를 다시 그리므로, **push 전에 생긴 파일은 지운다**(`rm -f qa_report.json site32_preview_*.png`).

---

## 7. 검수 결과 (2026-12-19 B팀)

| 검사 | 결과 |
|---|---|
| `check_content.py` | **84항목 PASS** (기존 76항목 + 라이브 정본·JSON-LD offers·sitemap 404·컬렉션 페이지 8항목) |
| `check_seo.py` (신규) | **29항목 PASS** — JSON-LD 32/32 offers 정합 · sitemap 13 URL 실파일 존재 · 컬렉션 11페이지 메타/JSON-LD/링크 |
| `qa_render.py` (Playwright) | **39항목 PASS** — 데스크톱 1440×900 · 모바일 390×844 · 컬렉션 11페이지 렌더 · 콘솔/예외/실패요청 0 · 258.6KB |
| `test_link_swap.py` | **5항목 PASS** — JSON만 고치면 화면이 즉시 따라오는지 |
| `build_static.py --check` / `build_collections.py --check` | PASS (정적 HTML == products.json) |

상세: `_patch/hub_sync/QA_REPORT_2026-12-19.md`
