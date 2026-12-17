# 장바구니 — 큐레이션 허브 (정적 사이트 배포 패키지)

2026-12-18 · 확정 8종 · GitHub Pages 무료 배포용 · 외부 유료 API·DB 0원

---

## 1. 이 폴더가 뭔가

| 항목 | 내용 |
|---|---|
| 사이트 | `index.html` 한 장 + `notice/` 안내 페이지 + `404.html` |
| 상품 | `data/products.json` 하나가 원본. 링크·가격·상태는 이 파일만 고치면 화면에 반영된다 |
| 디자인 | C팀 UI 시안 v1(딥그린 `#123B34` / 종이톤 `#FBFBF8`) 그대로 |
| 기술 | HTML+CSS+JS · 프레임워크 0 · 웹폰트 0 · 외부 요청 0 (페이지 4개 합계 78KB) |

```
site/
├─ index.html            홈 (상품 8장 · 필터 · 검색 · 정렬 · 기준 안내)
├─ styles.css            전체 스타일 (반응형: 데스크톱 4열 / 모바일 1열)
├─ app.js                data/products.json 동기화 + 필터·검색·정렬
├─ data/products.json    ★ 상품 원본 (링크만 바꾸면 즉시 반영)
├─ notice/index.html     대가성 고지·가격 표기 기준·이미지 원칙
├─ 404.html              오류 페이지
├─ assets/og-cover.png   OG 이미지 1200×630 (자체 제작)
├─ robots.txt            수집 허용 + Sitemap
├─ sitemap.xml           홈 + 안내 2개 URL
├─ .nojekyll             GitHub Pages 밑줄 폴더 이슈 방지 (필수)
└─ README.md             이 문서
```

---

## 2. 배포 (약 10분)

1. GitHub에 **공개 저장소**를 하나 만든다 (예: `coupang-partners-hub`).
2. 이 폴더의 **내용물 전체**를 저장소 루트에 올린다 (`.nojekyll` 포함 — 숨김 파일이라 빠지기 쉽다).
   ```
   git init && git add -A && git commit -m "장바구니 허브 v1"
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

## 3. 상품 링크 8개를 받았을 때 (JSON만 고치면 끝)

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

### 3-1. 상품을 추가·삭제할 때만 (선택)

정적 HTML(검색 로봇이 읽는 부분)도 함께 갱신해야 한다.

```bash
python3 build/build_static.py          # index.html 카드·탭·통계·JSON-LD 재생성
python3 build/build_static.py --check  # JSON과 HTML이 어긋나면 exit 1
```

---

## 4. 검수 (다시 돌리고 싶을 때)

```bash
# 1) 콘텐츠·규정·SEO 정적 검사 (42항목)
python3 build/check_content.py

# 2) 링크 치환 시나리오 검증 (JSON만 고치면 화면이 따라오는지)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/test_link_swap.py

# 3) 실제 렌더 검수 + 미리보기 캡처 (데스크톱 1440×900 · 모바일 390×844)
LD_LIBRARY_PATH=../.browserlibs/root/usr/lib/x86_64-linux-gnu \
FONTCONFIG_FILE=../.browserlibs/fonts.conf python3 build/qa_render.py
```

- 결과: `../qa_report.json`, 미리보기: `../site_preview_desktop.png` · `../site_preview_mobile.png`
- 미리보기 캡처에는 검수 환경 한글 폰트(나눔고딕)를 임시 주입한다. **배포본은 웹폰트를 쓰지 않는다**(0KB, 시스템 스택).

---

## 5. 규정·표기 원칙 (이 패키지에 반영된 것)

- **대가성 고지 3중**: 모든 페이지 최상단 고지 바 + 화면 하단 고정 고지 바 + 카드마다 `파트너스` 배지, 푸터에 전문.
  문구는 `이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.` (조건부 표현 없음)
- **가격**: 카드마다 `조회 시점 기준 · YYYY-MM-DD` 표기. 가격·순위를 단정하는 표현 0건(자동 검사).
- **이미지**: 파트너스 제공 이미지만 허용. 현재 8종 모두 이미지가 없어 **자체 제작 컬렉션 아이콘**으로 표시하며, 이미지 태그가 없다(깨진 이미지 0).
- **클릭 유도 금지**: 버튼 문구는 `쿠팡에서 보기` 고정. 구매를 재촉하는 문구 없음.
- **링크 속성**: 모든 상품 링크 `rel="sponsored nofollow noopener"` + `target="_blank"`.
- **건강·질병 효과 표현 금지**: 가습기·침구·온수매트 카피에 효과를 암시하는 문구 없음.

---

## 6. 확인이 필요한 것 (이 패키지에 반영하지 못한 것)

| # | 항목 | 상태 |
|---|---|---|
| 1 | 상품 링크 8건 | **미발급** — `pending` + 예비 홈 링크로 동작. 링크 수령 즉시 §3 방식으로 치환 |
| 2 | 파트너스 제공 상품 이미지 | **없음** — 컬렉션 아이콘으로 표시 중. 이미지 URL을 받으면 `image_url`에 넣고 `index.html` 카드만 갱신(빌드 필요) |
| 3 | 가격 재확인 | 2026-12-15~18 조회 값. 링크 발급 시점에 파트너스 화면 값으로 갱신 권장 |
| 4 | 검색 등록 코드 | 플레이스홀더 — A팀 발급 후 치환 |
| 5 | 사이트 주소 | 플레이스홀더 — 저장소 확정 후 §2-1 |
| 6 | 컬렉션 「건강」·「차량」 | 이번 기수 0건이라 탭을 만들지 않음. 상품이 들어오면 자동으로 탭이 생긴다(빌드 후) |

---

*제작: B팀(@jun999) · 검수: check_content.py 42항목 PASS / qa_render.py 28항목 PASS · 2026-12-18*
