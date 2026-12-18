#!/usr/bin/env python3
"""
컬렉션 정적 페이지 생성기 + sitemap.xml 갱신 — data/products.json → site/c/<id>/index.html

  python3 build/build_collections.py           # c/<id>/index.html 11개 + sitemap.xml 생성
  python3 build/build_collections.py --check   # 생성 결과가 정본과 어긋나면 exit 1

배경 (BTEAM_4CHANNEL_OPS_PLAN §3-2 S3·S4)
  · 기존 허브는 홈·notice 2개 URL뿐이고 컬렉션 11개는 탭(button)+?c= 라 색인 경로가 없었다.
  · GitHub Pages 정적 호스팅에서 404가 나지 않는 실제 존재하는 페이지만 생성한다. (c/<id>/index.html)
  · 검색 로봇이 JS 없이도 읽도록 각 컬렉션의 상품명·규격·가격·대가성 고지를 정적 HTML에 담는다.
  · sitemap.xml 에는 실제 파일이 있는 URL 만 넣는다: 홈 · notice/ · c/<id>/ 11개 = 13개.

표준 라이브러리만 사용.
"""
import argparse
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_static  # noqa: E402  (ICONS·ARROW·esc·search_hint 재사용·SITE 해석 공유)


def _find_site(start):
    """build/ 폴더 위치에서 사이트 루트를 찾는다.
    작업 환경: <repo>/build → <repo>/site
    배포 저장소(_patch/build): <repo>/_patch/build → <repo> (index.html 이 있는 곳)
    """
    for p in (os.path.dirname(start), os.path.dirname(os.path.dirname(start))):
        cand = os.path.join(p, "site")
        if os.path.exists(os.path.join(cand, "data", "products.json")):
            return cand
        if os.path.exists(os.path.join(p, "data", "products.json")):
            return p
    return os.path.join(os.path.dirname(start), "site")


SITE = build_static.SITE
ROOT = os.path.dirname(SITE) if os.path.basename(SITE) == "site" else SITE
DATA = os.path.join(SITE, "data", "products.json")
SITEMAP = os.path.join(SITE, "sitemap.xml")
LASTMOD = "2026-12-19"

esc = build_static.esc
ARROW = build_static.ARROW
ICONS = build_static.ICONS

DISCLOSURE = "이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect width='32' height='32' rx='8' fill='%23123B34'/%3E%3Cpath d='M9 12h14l-1.4 10.2a2 2 0 0 1-2 1.8h-7.2a2 2 0 0 1-2-1.8z' "
           "fill='none' stroke='%23FBFBF8' stroke-width='1.8'/%3E%3Cpath d='M12.5 12a3.5 3.5 0 0 1 7 0' fill='none' "
           "stroke='%23FBFBF8' stroke-width='1.8'/%3E%3C/svg%3E")
BRAND_SVG = ('<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.7" '
             'stroke-linecap="round" stroke-linejoin="round"><path d="M5 8h14l-1.3 10.1a2 2 0 0 1-2 1.9H8.3a2 2 0 0 1-2-1.9z"/>'
             '<path d="M9 8a3 3 0 0 1 6 0"/></svg>')

# 컬렉션별 고유 title(60자 이내)·description(80~140자). 상품명·규격은 정본(products.json) 기준.
SEO = {
    "living": {
        "title": "살림 추천 — 화장지 30롤·차렵이불 Q·섬유유연제 1L×2 비교",
        "desc": "살림 3종(크리넥스 화장지 30롤·바숨 차렵이불 Q·다우니 섬유유연제 1L×2)을 규격과 조회 시점 가격으로 비교했습니다. 가격 확인일과 대가성 고지를 카드마다 표기합니다.",
    },
    "table": {
        "title": "식탁 추천 — 왕교자·한우·신라면·제주감귤·커피 7종 비교",
        "desc": "식탁 7종(비비고 왕교자·한우 선물세트·신라면·제주감귤 5kg·멸균우유·참치·스타벅스 캡슐)의 규격과 조회 시점 가격을 정리했습니다. 가격 확인일을 함께 표기합니다.",
    },
    "closet": {
        "title": "옷장 추천 — 마른파이브 기모내의·네파 경량구스다운 비교",
        "desc": "옷장 2종(마른파이브 히트터치 기모내의 세트·네파 투부스 경량구스 다운자켓 7L72020)의 사이즈 표기와 소재를 정리했습니다. 가격은 조회 시점 기준입니다.",
    },
    "appliance": {
        "title": "가전 추천 — 코드제로 R5·퓨리케어·온수매트·가습기 5종",
        "desc": "가전 5종(LG 코드제로 R5 R585WKA·LG 퓨리케어 AS186HWWA·일월 온수매트·듀플렉스 가습기·루니엘 에어프라이어)을 규격과 조회 시점 가격으로 비교했습니다.",
    },
    "health": {
        "title": "건강 추천 — 비타민C·락토핏·오메가3·홍삼정·전동칫솔 5종",
        "desc": "건강 5종(고려은단 비타민C 180정·락토핏 골드 80포·스포츠리서치 오메가3 180정·정관장 홍삼정 30회분·오랄비 D100)을 정·포 수와 용량으로 정리했습니다.",
    },
    "vehicle": {
        "title": "차량 추천 — 파인뷰 X4K 블랙박스·불스원 김서림방지 2종",
        "desc": "차량 2종(파인뷰 X4K UHD 2채널 블랙박스 32GB·불스원 레인OK 김서림방지 스프레이 280ml)의 규격과 조회 시점 가격을 정리했습니다. 가격 확인일을 함께 표기합니다.",
    },
    "pet": {
        "title": "반려 추천 — 탐사 배변패드 100매·로얄캐닌 미니 인도어 8kg",
        "desc": "반려 2종(탐사 베이직 배변패드 100개입·로얄캐닌 미니 인도어 8kg)의 1매당·kg당 단가와 규격 표기를 정리했습니다. 가격은 조회 시점 기준입니다.",
    },
    "kitchen": {
        "title": "주방 추천 — 한경희 전기포트 1.7L·테팔 프라이팬 2종세트",
        "desc": "주방 2종(한경희 전기포트 HEK-B176 1.7L·테팔 인덕션 후라이팬 2종세트)의 용량·재질·구성 표기를 정리했습니다. 가격은 조회 시점 기준이며 결제 화면과 다를 수 있습니다.",
    },
    "beauty": {
        "title": "뷰티 추천 — 닥터지 시카 크림·에스트라 아토베리어365 비교",
        "desc": "뷰티 2종(닥터지 레드 블레미쉬 시카 수딩크림 50ml×2·에스트라 아토베리어365 크림 플러스 90ml)의 용량과 구성 표기를 정리했습니다. 가격은 조회 시점 기준입니다.",
    },
    "digital": {
        "title": "디지털 추천 — 샤오미 67W 보조배터리 20000mAh PB2067",
        "desc": "디지털 1종(샤오미 67W 케이블 일체형 보조배터리 20000mAh PB2067)의 용량·출력·규격 표기를 정리했습니다. 가격은 조회 시점 기준이며 대가성 고지를 표기합니다.",
    },
    "baby": {
        "title": "유아 추천 — 하기스 매직컴포트 밴드형 4단계 348매 비교",
        "desc": "유아 1종(하기스 2026 매직컴포트 밴드형 4단계 348매)의 1매당 단가와 단계·체중 기준 표기를 정리했습니다. 가격은 조회 시점 기준이며 대가성 고지를 표기합니다.",
    },
}


def card_html(p, col):
    color = (col or {}).get("color", "#123B34")
    sub = p.get("sub_category") or ""
    label = f"{(col or {}).get('name', '')}{' · ' + sub if sub else ''}"
    status = p.get("link_status", "pending")
    fallback = p.get("fallback_link") or ""
    href = p.get("link") if (status in ("active", "sold_out") and p.get("link")) else fallback
    if status == "active":
        badge_html = '<span class="badge" data-role="status" hidden></span>'
        note = "쿠팡 상품 페이지로 이동 (새 창)"
        btn_label = "쿠팡에서 보기"
    elif status == "sold_out":
        badge_html = '<span class="badge badge-soldout" data-role="status">품절</span>'
        note = "품절 · 판매처에서 확인"
        btn_label = "판매처 확인"
    elif status == "expired":
        badge_html = '<span class="badge badge-expired" data-role="status">판매 종료</span>'
        note = "판매 종료 · " + build_static.search_hint(p)
        btn_label = "쿠팡에서 찾기"
    else:
        badge_html = '<span class="badge badge-pending" data-role="status">링크 준비중</span>'
        note = "링크 준비중 · " + build_static.search_hint(p)
        btn_label = "쿠팡에서 찾기"

    specs = "".join(f"<li>{esc(s)}</li>" for s in (p.get("specs") or []))
    caution = f'<p class="caution">{esc(p["caution"])}</p>' if p.get("caution") else ""
    price_disp = p.get("price_display") or build_static.won(p.get("price")) or "가격 확인 필요"
    checked = p.get("price_checked_at") or ""
    price_small = f'{esc(p.get("price_note") or "조회 시점 기준")}{" · " + esc(checked) if checked else ""}'
    kw = (p.get("coupang_search") or "").strip()
    srch = (f'<p class="srch"><span class="srch-label">검색어</span><span class="srch-word">{esc(kw)}</span></p>'
            if kw else "")
    return f"""        <article class="card" id="{esc(p['product_id'])}" data-status="{esc(status)}"
          style="--c:{esc(color)}">
          <div class="thumb">
            <span class="thumb-icon" aria-hidden="true"><svg viewBox="0 0 24 24">{ICONS.get(p.get('icon') or p['collection'], ICONS['living'])}</svg></span>
            <div class="badges">
              <span class="badge badge-partner">파트너스</span>
              {badge_html}
            </div>
            <span class="thumb-label">{esc(label)}</span>
          </div>
          <div class="card-body">
            <h3>{esc(p.get('title'))}</h3>
            <p class="why">{esc(p.get('why_line'))}</p>
            <ul class="specs">{specs}</ul>
            {caution}
            <p class="price">{esc(price_disp)}<small>{price_small}</small></p>
            {srch}
            <a class="btn" href="{esc(href)}" target="_blank" rel="sponsored nofollow noopener"
               data-status="{esc(status)}" aria-label="{esc(p.get('title'))} — {esc(btn_label)} (새 창)"><span class="btn-label">{btn_label}</span>{ARROW}</a>
            <p class="linknote">{esc(note)}</p>
            <p class="linknote"><a href="../../#{esc(p['product_id'])}">전체 허브에서 이 상품 카드 보기</a></p>
          </div>
        </article>"""


def tabs_html(data, counts, current):
    out = [f'        <a class="tab" href="../../">전체 <span class="n">32</span></a>']
    for c in data["collections"]:
        if not counts.get(c["id"]):
            continue
        cur = ' aria-current="page"' if c["id"] == current else ""
        out.append(f'        <a class="tab" href="../{esc(c["id"])}/"{cur}>{esc(c["name"])} <span class="n">{counts[c["id"]]}</span></a>')
    return "\n".join(out)


def collection_page(data, col, products, counts, cols_by_id):
    site = data["site"]
    base = site["base_url"]
    cid = col["id"]
    n = len(products)
    seo = SEO.get(cid) or {
        "title": f"{col['name']} 추천 — {n}종 규격과 조회 시점 가격 비교",
        "desc": f"{col['name']} 컬렉션 {n}종을 규격과 조회 시점 가격으로 정리했습니다. 카드마다 가격 확인일과 대가성 고지를 표기합니다.",
    }
    title = seo["title"]
    desc = seo["desc"]
    url = f"{base}c/{cid}/"
    window = site.get("price_check_window_short", "")
    checked_window = site.get("price_check_window", "")
    cards = "\n".join(card_html(p, col) for p in products)

    itemlist = {
        "@type": "ItemList",
        "numberOfItems": n,
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "url": f"{base}#{p['product_id']}",
                "name": p["title"],
            }
            for i, p in enumerate(products, start=1)
        ],
    }
    doc = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "description": desc,
        "url": url,
        "isPartOf": {"@type": "WebSite", "name": site.get("brand", "장바구니"), "url": base},
        "breadcrumb": {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": site.get("brand", "장바구니"), "item": base},
                {"@type": "ListItem", "position": 2, "name": col["name"], "item": url},
            ],
        },
        "mainEntity": itemlist,
    }
    ld = json.dumps(doc, ensure_ascii=False, indent=2)

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{esc(url)}" />
<meta name="robots" content="index,follow,max-image-preview:large" />
<meta name="theme-color" content="{esc(col.get('color', '#123B34'))}" />
<meta name="google-site-verification" content="UFTfoIYdx-MRHoFGFJt1UqS5kmsNMZnygmLbBD4OSe0" />

<!-- OpenGraph / Twitter Card -->
<meta property="og:type" content="website" />
<meta property="og:site_name" content="장바구니" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{esc(url)}" />
<meta property="og:image" content="{esc(base)}assets/og-cover.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="장바구니 — 이번 주 장바구니 32선" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(title)}" />
<meta name="twitter:description" content="{esc(desc)}" />
<meta name="twitter:image" content="{esc(base)}assets/og-cover.png" />

<link rel="stylesheet" href="../../styles.css" />
<link rel="icon" href="{FAVICON}" />

<script type="application/ld+json">
{ld}
</script>
</head>
<body>
<a class="skip" href="#main">본문으로 바로가기</a>

<div class="topbar">
  <div class="disclosure-bar" role="note" aria-label="대가성 고지">
    <p class="d-main"><b>고지</b> {DISCLOSURE}</p>
    <p class="d-sub">가격·재고는 조회 시점 기준이며 결제 화면과 다를 수 있습니다.</p>
  </div>

  <header class="site-head">
    <div class="wrap head-row">
      <a class="brand" href="../../">
        <span class="brand-mark" aria-hidden="true">
          {BRAND_SVG}
        </span>
        <span class="brand-text">장바구니 <small>큐레이션 허브</small></span>
      </a>
      <a class="backlink" href="../../">&larr; 전체 32종 보기</a>
    </div>
    <nav class="tabs" aria-label="컬렉션 선택">
      <div class="wrap tabs-row">
{tabs_html(data, counts, cid)}
      </div>
    </nav>
  </header>
</div>

<main id="main">
  <section class="hero wrap">
    <p class="eyebrow">컬렉션 · {esc(col['name'])} · {n}종</p>
    <h1>{esc(col['name'])} 추천 {n}종<br /><span>{esc(col.get('persona_line', ''))}</span></h1>
    <p class="lead">{esc(desc)} 가격은 {esc(checked_window)} 조회 값이며({esc(window)} 확인) 카드마다 확인 날짜와 대가성 고지를 표기합니다.</p>
    <dl class="stats">
      <div class="stat"><dt>컬렉션</dt><dd><b>{esc(col['name'])}</b></dd></div>
      <div class="stat"><dt>상품</dt><dd><b>{n}</b>종</dd></div>
      <div class="stat"><dt>가격 확인</dt><dd><b>{esc(window)}</b></dd></div>
      <div class="stat"><dt>갱신</dt><dd><b>매주 금요일</b></dd></div>
    </dl>
  </section>

  <section class="wrap catalog" aria-labelledby="catalog-title">
    <div class="catalog-head">
      <h2 id="catalog-title">{esc(col['name'])} 상품 {n}종</h2>
      <p class="catalog-note">가격은 조회 시점 기준 · {esc(window)} 확인</p>
    </div>
    <div class="grid">
{cards}
    </div>
  </section>

  <section class="wrap criteria" aria-labelledby="other-title">
    <h2 id="other-title">다른 컬렉션과 안내</h2>
    <p class="criteria-lead"><a href="../../">전체 32종 장바구니 허브</a>에서 11개 컬렉션을 한 화면에 볼 수 있습니다. 가격·재고 표기 기준과 대가성 고지는 <a href="../../notice/">운영 안내</a>에 정리했습니다.</p>
    <ul class="doc">
      <li><a href="../../notice/#disclosure">대가성 고지와 수수료 기준</a></li>
      <li><a href="../../notice/#price">가격·재고 표기 기준</a></li>
      <li><a href="../../notice/#image">이미지·콘텐츠 사용 원칙</a></li>
    </ul>
  </section>
</main>

<footer class="site-foot">
  <div class="wrap">
    <div class="foot-top">
      <div class="foot-brand">
        <span class="brand-mark" aria-hidden="true">
          {BRAND_SVG.replace('width="22" height="22"', 'width="20" height="20"')}
        </span>
        <div>
          <p class="foot-name">장바구니 <span>큐레이션 허브</span></p>
          <p class="foot-note">2026년 12월 18일 · 통합 32종 · 가격 확인 12.8~18</p>
        </div>
      </div>
      <nav class="foot-links" aria-label="안내">
        <a href="../../">홈</a>
        <a href="../../notice/">대가성 고지·운영 안내</a>
        <a href="../../notice/#price">가격 표기 기준</a>
        <a href="../../sitemap.xml">사이트맵</a>
      </nav>
    </div>
    <div class="foot-disclosure">
      <p><b>대가성 고지</b> {DISCLOSURE} 상품 가격·재고·할인율은 조회 시점 기준이며 결제 화면과 다를 수 있습니다. 상품 이미지는 쿠팡파트너스가 제공하는 이미지를 그대로 사용하며, 제공 이미지가 없는 상품은 컬렉션 아이콘으로 표시합니다.</p>
    </div>
  </div>
</footer>

<div class="disclosure-bottom" role="note" aria-label="대가성 고지 요약">
  <div class="wrap db-row">
    <p>{DISCLOSURE}</p>
    <a href="../../notice/#disclosure">안내</a>
  </div>
</div>
</body>
</html>
"""


def sitemap_xml(data, counts):
    base = data["site"]["base_url"]
    urls = [
        (base, "weekly", "1.0"),
        (f"{base}notice/", "monthly", "0.5"),
    ]
    for c in data["collections"]:
        if counts.get(c["id"]):
            urls.append((f"{base}c/{c['id']}/", "weekly", "0.7"))
    rows = []
    for loc, freq, prio in urls:
        rows.append(
            "  <url>\n"
            f"    <loc>{esc(loc)}</loc>\n"
            f"    <lastmod>{LASTMOD}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            "  </url>"
        )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def build():
    data = json.load(open(DATA, encoding="utf-8"))
    cols = {c["id"]: c for c in data["collections"]}
    counts = {}
    for p in data["products"]:
        counts[p["collection"]] = counts.get(p["collection"], 0) + 1
    pages = {}
    for c in data["collections"]:
        cid = c["id"]
        prods = [p for p in data["products"] if p["collection"] == cid]
        if not prods:
            continue
        pages[os.path.join(SITE, "c", cid, "index.html")] = collection_page(data, c, prods, counts, cols)
    return pages, sitemap_xml(data, counts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    pages, sm = build()
    drift = []
    for path, body in pages.items():
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != body:
            drift.append(os.path.relpath(path, SITE))
    if not os.path.exists(SITEMAP) or open(SITEMAP, encoding="utf-8").read() != sm:
        drift.append("sitemap.xml")

    if args.check:
        if drift:
            print("DRIFT:", ", ".join(drift), "→ python3 build/build_collections.py 를 실행하세요.")
            sys.exit(1)
        print(f"OK: 컬렉션 페이지 {len(pages)}개 + sitemap.xml == data/products.json")
        return

    for path, body in pages.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write(sm)
    print(f"컬렉션 페이지 {len(pages)}개 + sitemap.xml 갱신 완료")


if __name__ == "__main__":
    main()
