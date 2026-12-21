---
title: "쿠팡파트너스 허브 F5·SEO 후속 패치 — 배포·검수 안내 (README_PATCH)"
kind: deployment-note
date: 2026-12-19
---

# 허브 F5 · SEO 후속 패치 — 배포 안내

이 폴더는 **라이브 전체 배포본**이다(2026-12-19 21:30 라이브 스냅샷 · 커밋 `80ef2ab` + 이번 F5·SEO 후속 패치).
그대로 GitHub `chlrhkdwns12-boop/jangbaguni-hub` 저장소 루트에 덮어써 push 하면 된다.

- 저장소: `chlrhkdwns12-boop/jangbaguni-hub` (공개 · GitHub Pages · `main` / `root`)
- 라이브: https://chlrhkdwns12-boop.github.io/jangbaguni-hub/
- 배포 후 1~2분 내 반영. 확인: 히어로 아래 **`이번 주 먼저 볼 3종`** 띠 · `index.html` 카드 32 · `sitemap.xml` URL 13

---

## 1. 무엇이 바뀌었나 (요약)

| # | 파일 | 변경 | 항목 |
|---|---|---|---|
| 1 | `index.html` · `styles.css` | 히어로 바로 아래 **`이번 주 먼저 볼 3종`(F5) 띠** — 3종 칩(`#product_id` 앵커) + 각 1차 직링크(`쿠팡에서 보기`) + 한 줄 이유 + 선정 기준·고지. 데스크톱 3열 / 모바일 1열 | **F5** |
| 2 | `app.js` | F5 칩 클릭 시 대상 카드가 필터에 가려져 있으면 필터를 풀고 그 카드로 이동 | F5 |
| 3 | `data/products.json` | `site.weekly_picks` 신규(이번 주 3종 `["appliance-0108","table-0106","closet-0104"]` · 이유 · 기준 · 교체 주기). **상품 32종 필드·값·순서는 그대로** | F5 |
| 4 | `index.html` · `notice/index.html` | `naver-site-verification` placeholder 를 **주석 안으로** 이동(실제 메타태그 출력 중단). A1 코드 수령 시 주석 해제 + 값 교체 | SEO 후속 |
| 5 | `styles.css` | `.card{scroll-margin-top}` — 앵커 착지 시 상단 고정 바(173px)에 카드 제목이 가리지 않게 · `.card:target` 강조 · `scroll-behavior:smooth` | F5·앵커 |
| 6 | 검사 스크립트 | `check_content.py` 84→**91항목**(F5 7항목 추가) · `check_seo.py` 29→**37항목**(F5·주석 확인·깨진 링크 0·전 페이지 canonical/OG) · `qa_render.py` 39→**48항목**(F5 렌더 8항목 + 스크린샷) | QA |

- **변경 없음(라이브와 바이트 동일)**: `robots.txt` · `sitemap.xml`(lastmod 2026-12-19 유지) · `404.html` · `c/<id>/index.html` 11개 · `assets/og-cover.png` · `.nojekyll`
- 이번 주 F5 선정 3종과 근거 · C팀 동기화용 내용 · 직링크 우선 요청 리스트: `_patch/hub_sync/CHANGES_F5_2026-12-19.md`
- 이전 SEO P0 변경 내역: `_patch/hub_sync/CHANGES_2026-12-19.md`

---

## 2. ★ 네이버 소유확인 코드 — A팀이 받은 즉시 (A1 대기)

지금은 두 파일 모두 placeholder 가 **주석 안**에 있다(검색엔진에 잘못된 토큰이 메타태그로 나가지 않도록).

```
index.html         : <!-- A1 대기 … \n<meta name="naver-site-verification" content="NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER" />\n-->
notice/index.html  : 위와 같은 3줄 주석
```

코드를 받으면 주석을 풀고 `content` 값만 바꾼다. 저장소 루트에서 아래를 실행(코드 2곳 동시 반영):

```bash
python3 - <<'EOF'
import re
code = '네이버가_준_코드'
for p in ('index.html', 'notice/index.html'):
    s = open(p, encoding='utf-8').read()
    s2 = re.sub(r'<!-- A1 대기.*?-->\n', f'<meta name="naver-site-verification" content="{code}" />\n', s, flags=re.S)
    assert s != s2, p
    open(p, 'w', encoding='utf-8').write(s2)
EOF
grep -n "naver-site-verification" index.html notice/index.html   # 2곳 모두 실제 meta 태그인지 확인
git add index.html notice/index.html && git commit -m "네이버 서치어드바이저 소유확인 코드 반영" && git push
```

→ push 1~2분 뒤 네이버 서치어드바이저에서 **소유확인 → `sitemap.xml` 제출**(`https://chlrhkdwns12-boop.github.io/jangbaguni-hub/sitemap.xml`) → RSS 제출은 선택.

> 컬렉션 페이지 11개에는 네이버 메타를 넣지 않았다(홈 소유확인으로 사이트 전체가 검증된다). 홈·notice 2곳만 교체하면 끝.

---

## 3. F5 3종 교체 — 매주 월요일 오전 (C팀 5채널 주간 추천 3종과 동시)

1. `data/products.json` → `site.weekly_picks.items` 를 이번 주 3종 `product_id` 로 교체(순서=순번), `week_of`·`updated_at`·`reason` 갱신.
   - `items` 가 없거나 잘못되면 빌드는 자동으로 **active + 건강 컬렉션 제외 → 가격·수수료 상위 3종**을 고른다.
   - 선정 기준: **active 직링크 우선 · 가격·건당 수수료 상위 · 건강기능식품(건강 컬렉션) 제외**.
2. `python3 _patch/build/build_static.py` → 띠 재생성 (`<!-- pick3:start -->…<!-- pick3:end -->` 구간은 손으로 고치지 않는다)
3. `python3 _patch/build/check_content.py && python3 _patch/build/check_seo.py` → FAIL 0 확인 → push.
4. C팀에 `hub_sync/CHANGES_F5_<날짜>.md` + 같은 `data/products.json` 스냅샷을 공유한다.

> 직링크가 새로 발급되면(`pending → active`) 그 상품은 곧바로 교체 후보다. 현재 1순위 대기: `appliance-0005`(LG 코드제로 R5) · `appliance-0004`(LG 퓨리케어 360도 Hit) · `vehicle-0002`(파인뷰 X4K).

---

## 4. 배포 전 자체 확인 (선택, 30초)

```bash
# 저장소 루트(= 이 폴더)에서
python3 _patch/build/check_content.py     # 콘텐츠·규정·F5·JSON-LD·sitemap 91항목 (배포 저장소엔 C팀 원자료 data/batch2 가 없어 원자료 대조 6항목은 SKIP → 85항목 실행)
python3 _patch/build/check_seo.py         # JSON-LD·sitemap·F5·깨진 링크·canonical/OG 37항목
python3 _patch/build/build_static.py --check
python3 _patch/build/build_collections.py --check
```

전부 `FAIL 0건` 이면 그대로 push. (파이썬 표준 라이브러리만 사용, 설치 필요 없음)

---

## 5. 배포 후 확인 체크리스트

| # | 확인 | 기대값 |
|---|---|---|
| 1 | `https://…/jangbaguni-hub/` | 200 · 히어로 아래 `이번 주 먼저 볼 3종` 띠(3종: 온수매트·한우·네파) · 카드 32 · 상단·하단 고지 정상 |
| 2 | 띠의 `카드 보기 ›` / 칩 클릭 | `#appliance-0108` · `#table-0106` · `#closet-0104` 카드로 이동(상단 바에 제목이 가리지 않음) |
| 3 | 띠의 `쿠팡에서 보기` | `https://link.coupang.com/a/jzmQHIPe0G` · `…/jznGTINfHM` · `…/jzmtUYFFEy` (각 상품 직링크) |
| 4 | `https://…/c/living/` `/c/appliance/` | 200 · 카드 수 정상(살림 3 · 가전 5) |
| 5 | `https://…/sitemap.xml` | URL 13개 · `lastmod` 2026-12-19 |
| 6 | `https://…/robots.txt` | `Sitemap:` 라인 유지 · `Disallow: /_patch/` |
| 7 | `https://…/#appliance-0005` | 해당 카드로 이동 |
| 8 | 구글 서치콘솔 → URL 검사 → `index.html` | `offers` 32개 인식 · 리치 결과 "상품" 감지 |
| 9 | 네이버 서치어드바이저 | A1 코드 반영 후 소유확인 완료 → 사이트맵 제출 |

---

## 6. 되돌리기 (rollback)

이 패치 직전 라이브 상태는 커밋 **`80ef2ab`**(SEO P0 패치)다. 저장소에서:

```bash
# F5 패치 커밋만 되돌리기
git revert --no-edit <F5 패치 커밋 해시> && git push

# 또는 80ef2ab 상태로 파일 되돌리기
git checkout 80ef2ab -- . && git commit -m "rollback: 2026-12-19 F5 패치 이전(80ef2ab)으로 복구" && git push
```

- B팀 작업 환경에는 패치 전 라이브 스냅샷이 `work/coupang-partners/hub_sync/live_2026-12-19_2130/` 에 있다(패키지에는 포함하지 않음 — 구버전 `site_before_*` 제외 지침).

---

## 7. 다음 갱신부터 (매주 금요일 루틴)

```bash
# 1) 라이브 products.json 을 정본으로 내려받아 수정 (가격·링크·상태·검색어 → 필요 시 weekly_picks)
# 2) 정적 HTML 다시 굽기
python3 _patch/build/build_static.py        # 홈 카드·탭·통계·F5 띠·푸터 컬렉션 링크·JSON-LD
python3 _patch/build/build_collections.py   # 컬렉션 11페이지 + sitemap.xml
# 3) 검수
python3 _patch/build/check_content.py && python3 _patch/build/check_seo.py
```

- `build/*.py` 는 `data/products.json` 기준으로 HTML을 다시 만든다. **HTML을 손으로 고치지 말 것**(생성 구간 `<!-- cards:start -->`·`<!-- tabs:start -->`·`<!-- colfoot:start -->`·`<!-- pick3:start -->`·JSON-LD).
- `sitemap.xml` 의 `lastmod` 는 `build/build_collections.py` 의 `LASTMOD` 상수로 관리한다(현재 `2026-12-19`).
- `build/merge_batch2.py` 는 C팀 원자료에서 32종을 **처음 조립할 때만** 쓴다(이번 패치의 `_patch/build` 에는 포함하지 않았다 — 라이브 정본에는 불필요).
- `build/qa_render.py` 는 검수용 Playwright 스크립트다(배포본에는 영향 없음). 실행하면 `qa_report.json`·`site32_preview_*.png`·`site_f5_*.png` 가 생기고 `assets/og-cover.png` 를 다시 그리므로, **push 전에 생긴 파일은 지운다**.

---

## 8. 검수 결과 (2026-12-19 B팀 · F5 패치)

| 검사 | 결과 |
|---|---|
| `check_content.py` | **91항목 PASS / FAIL 0** (기존 84 + F5 7항목 · 배포 저장소에서는 원자료 대조 6항목 SKIP = 85항목 실행) |
| `check_seo.py` | **37항목 PASS / FAIL 0** (기존 29 + F5 4항목 + 네이버 주석 확인 + 깨진 링크 0 + 전 페이지 canonical/OG) |
| `qa_render.py` (Playwright) | **48항목 PASS / FAIL 0** — 데스크톱 1440×900 · 모바일 390×844 · F5 칩 앵커·필터 해제·직링크·고지 · 콘솔/예외/실패요청 0 · 267.8KB |
| `test_link_swap.py` | **5항목 PASS / FAIL 0** |
| `build_static.py --check` / `build_collections.py --check` | PASS (정적 HTML == products.json) |

상세: `_patch/hub_sync/QA_REPORT_F5_2026-12-19.md` · 스크린샷 `_patch/hub_sync/screenshots/site_f5_*.png`
