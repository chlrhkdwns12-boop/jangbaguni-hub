#!/usr/bin/env python3
"""
SEO P0 검증 스크립트 — JSON-LD 유효성 · sitemap · 메타 · 컬렉션 정적 페이지 · A9 표기.

  python3 build/check_seo.py

검사 항목
  1) index.html JSON-LD: ItemList 32건 · Product(sku·brand 32/32·offers)
     offers: price·priceCurrency·priceValidUntil·availability·url·itemCondition 전부 schema.org 정합
  2) pending url(#product_id) 앵커가 index.html 에 실제 존재
  3) sitemap.xml 13 URL(loc) · lastmod 2026-12-19 · 실제 파일 존재(404 없음) · 컬렉션 페이지 canonical 일치
  4) 컬렉션 정적 페이지 11개: title/description 고유·길이 · CollectionPage JSON-LD · 고지 · 링크 속성
  5) naver-site-verification placeholder 가 index.html·notice/index.html 2곳에 유지
  6) A9 '천연펄프 100%' 잔재 0 (사이트 전체 텍스트 파일)
표준 라이브러리만 사용.
"""
import html as html_lib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_static  # noqa: E402  (사이트 경로 해석 공유)
SITE = build_static.SITE
ROOT = SITE if os.path.basename(SITE) != "site" else os.path.dirname(SITE)
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
DISCLOSURE = "이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
NAVER_PLACEHOLDER = "NAVER_SITE_VERIFICATION_CODE_PLACEHOLDER"
SCHEMA_AVAIL = {
    "https://schema.org/InStock",
    "https://schema.org/OutOfStock",
    "https://schema.org/Discontinued",
    "https://schema.org/PreOrder",
    "https://schema.org/BackOrder",
}
LASTMOD = "2026-12-19"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail) if detail else ""))


def read(rel):
    with open(os.path.join(SITE, rel), encoding="utf-8") as f:
        return f.read()


def ld_json(text, label):
    blocks = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', text, re.S)
    if len(blocks) != 1:
        return None, f"{label}: ld+json 블록 {len(blocks)}개"
    try:
        return json.loads(blocks[0]), ""
    except Exception as e:  # noqa: BLE001
        return None, f"{label}: JSON 파싱 실패 {e}"


def main():
    data = json.loads(read("data/products.json"))
    site = data["site"]
    base = site["base_url"]
    products = data["products"]
    cols = {c["id"]: c for c in data["collections"]}
    counts = {}
    for p in products:
        counts[p["collection"]] = counts.get(p["collection"], 0) + 1
    idx = read("index.html")
    notice = read("notice/index.html")

    # ---------- 1) index JSON-LD ----------
    doc, err = ld_json(idx, "index")
    check("JSON-LD 파싱(단일 블록) · @context schema.org", doc is not None and doc.get("@context") == "https://schema.org", err)
    doc = doc or {}
    items = doc.get("itemListElement") or []
    check("JSON-LD @type ItemList · numberOfItems 32 · url == base_url",
          doc.get("@type") == "ItemList" and doc.get("numberOfItems") == 32
          and len(items) == 32 and doc.get("url") == base,
          f'{doc.get("@type")} / {doc.get("numberOfItems")} / {doc.get("url")}')
    check("JSON-LD 32 Product · 이름·sku·순서가 products.json 과 일치",
          [e.get("item", {}).get("name") for e in items] == [p["title"] for p in products]
          and [e.get("item", {}).get("sku") for e in items] == [p["product_id"] for p in products]
          and [e.get("position") for e in items] == list(range(1, 33))
          and all(e.get("item", {}).get("@type") == "Product" for e in items))

    bad = []
    for e, p in zip(items, products):
        it = e["item"]
        o = it.get("offers") or {}
        brand = it.get("brand") or {}
        want_status = p["link_status"]
        want_avail = {"active": "https://schema.org/InStock",
                      "pending": "https://schema.org/InStock",
                      "sold_out": "https://schema.org/OutOfStock",
                      "expired": "https://schema.org/Discontinued"}.get(want_status, "https://schema.org/InStock")
        want_url = (p["link"] if (want_status in ("active", "sold_out") and p.get("link"))
                    else base + "#" + p["product_id"])
        if not it.get("name") or not it.get("description") or not it.get("category"):
            bad.append((p["product_id"], "name/description/category 누락"))
        if not (isinstance(brand, dict) and brand.get("@type") == "Brand" and brand.get("name") and brand["name"] == p.get("brand")):
            bad.append((p["product_id"], f"brand {brand} != {p.get('brand')}"))
        if o.get("@type") != "Offer":
            bad.append((p["product_id"], "offer @type"))
        if o.get("price") != p["price"] or not isinstance(o.get("price"), int):
            bad.append((p["product_id"], f"price {o.get('price')} != {p['price']}"))
        if o.get("priceCurrency") != "KRW":
            bad.append((p["product_id"], "currency"))
        if o.get("priceValidUntil") != site.get("price_valid_until"):
            bad.append((p["product_id"], f"priceValidUntil {o.get('priceValidUntil')}"))
        if o.get("availability") not in SCHEMA_AVAIL or o.get("availability") != want_avail:
            bad.append((p["product_id"], f"availability {o.get('availability')} != {want_avail}"))
        if o.get("url") != want_url:
            bad.append((p["product_id"], f"url {o.get('url')} != {want_url}"))
        if o.get("itemCondition") != "https://schema.org/NewCondition":
            bad.append((p["product_id"], "itemCondition"))
    check("offers 32/32 — Offer·price·KRW·priceValidUntil·availability·url·itemCondition 정합", not bad, bad[:3])
    check("availability 32/32 유효한 schema.org 값 (InStock 32)",
          sum(1 for e in items if e["item"]["offers"]["availability"] == "https://schema.org/InStock") == 32)
    check("brand 32/32 (@type Brand · name 비어 있지 않음)",
          sum(1 for e in items if isinstance(e["item"].get("brand"), dict)
              and e["item"]["brand"].get("@type") == "Brand" and e["item"]["brand"].get("name")) == 32)
    check("active 7 offer url = 직링크 · pending 25 offer url = 허브 #product_id",
          sum(1 for p, e in zip(products, items) if p["link_status"] == "active" and e["item"]["offers"]["url"] == p["link"]) == 7
          and sum(1 for p, e in zip(products, items)
                  if p["link_status"] == "pending" and e["item"]["offers"]["url"] == base + "#" + p["product_id"]) == 25)

    # ---------- 2) 앵커 실재 ----------
    anchors = set(re.findall(r'<article class="card" id="([^"]+)"', idx))
    want_anchors = {p["product_id"] for p in products}
    check("모든 상품 앵커 id = product_id (32/32, 중복 0)",
          anchors == want_anchors and len(re.findall(r'<article class="card" id="', idx)) == 32,
          sorted(want_anchors - anchors)[:5])

    # ---------- 3) sitemap ----------
    try:
        sm = ET.parse(os.path.join(SITE, "sitemap.xml")).getroot()
        sm_ok = True
    except Exception as e:  # noqa: BLE001
        sm, sm_ok = None, False
        check("sitemap.xml 파싱", False, e)
    if sm_ok:
        check("sitemap 루트 urlset · sitemaps.org 스키마",
              sm.tag == NS + "urlset")
        urls = sm.findall(NS + "url")
        locs = [u.findtext(NS + "loc") for u in urls]
        lastmods = [u.findtext(NS + "lastmod") for u in urls]
        freqs = [u.findtext(NS + "changefreq") for u in urls]
        prios = [u.findtext(NS + "priority") for u in urls]
        want_locs = [base, base + "notice/"] + [f"{base}c/{c}/" for c in cols if counts.get(c)]
        check("sitemap URL 13개 — 홈 · notice/ · 컬렉션 11 (중복 0)",
              len(locs) == 13 and len(set(locs)) == 13 and locs == want_locs,
              f"{len(locs)}개")
        check("sitemap lastmod 전부 2026-12-19", set(lastmods) == {LASTMOD}, sorted(set(lastmods)))
        check("sitemap changefreq/priority 유효값",
              all(f in ("always", "hourly", "daily", "weekly", "monthly", "yearly", "never") for f in freqs)
              and all(0.0 <= float(v) <= 1.0 for v in prios))
        check("sitemap URL 에 #조각·쿼리 없음", all("#" not in l and "?" not in l for l in locs))
        missing, canon_bad = [], []
        for loc in locs:
            rel = loc[len(base):]
            if rel == "":
                path = os.path.join(SITE, "index.html")
            elif rel.endswith("/"):
                path = os.path.join(SITE, rel, "index.html")
            else:
                path = os.path.join(SITE, rel)
            if not os.path.exists(path):
                missing.append(rel or "/")
                continue
            if rel:
                body = open(path, encoding="utf-8").read()
                m = re.search(r'<link rel="canonical" href="([^"]+)"', body)
                if not m or m.group(1) != loc:
                    canon_bad.append((rel, m.group(1) if m else None))
        check("sitemap 13/13 실제 파일 존재 (GitHub Pages 404 없음)", not missing, missing)
        check("sitemap loc == 각 페이지 canonical", not canon_bad, canon_bad)

    # ---------- 4) 컬렉션 정적 페이지 ----------
    titles, descs = [], []
    c_bad, c_ld_bad, c_link_bad, c_robots_bad, c_h1_bad = [], [], [], [], []
    for cid, c in cols.items():
        if not counts.get(cid):
            continue
        rel = f"c/{cid}/index.html"
        if not os.path.exists(os.path.join(SITE, rel)):
            c_bad.append((cid, "파일 없음"))
            continue
        body = read(rel)
        t = re.search(r"<title>(.*?)</title>", body, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', body, re.S)
        if not t or not d:
            c_bad.append((cid, "title/description 없음"))
            continue
        t, d = html_lib.unescape(t.group(1)), html_lib.unescape(d.group(1))
        titles.append(t)
        descs.append(d)
        if len(t) > 60 or not (80 <= len(d) <= 140):
            c_bad.append((cid, f"title {len(t)}자 / desc {len(d)}자"))
        if 'name="robots" content="index,follow' not in body:
            c_robots_bad.append(cid)
        if len(re.findall(r"<h1[\s>]", body)) != 1:
            c_h1_bad.append(cid)
        if DISCLOSURE not in body or 'class="disclosure-bar"' not in body or 'class="disclosure-bottom"' not in body:
            c_bad.append((cid, "대가성 고지 누락"))
        if f'<link rel="canonical" href="{base}c/{cid}/"' not in body:
            c_bad.append((cid, "canonical"))
        prods = [p for p in products if p["collection"] == cid]
        for p in prods:
            if f'id="{p["product_id"]}"' not in body:
                c_bad.append((cid, f'상품 앵커 {p["product_id"]}'))
            if p["title"] not in html_lib.unescape(body):
                c_bad.append((cid, f'상품명 {p["product_id"]}'))
        # 링크 속성
        for m in re.finditer(r"<a\b[^>]*>", body):
            tag = m.group(0)
            if "link.coupang.com" in tag and 'rel="sponsored nofollow noopener"' not in tag:
                c_link_bad.append((cid, tag[:120]))
            if "link.coupang.com" in tag and 'target="_blank"' not in tag:
                c_link_bad.append((cid, "target"))
        # 외부 요청 0
        exts = [u for u in re.findall(r'(?:src|href)="(https?://[^"]+)"', body)
                if not u.startswith("https://link.coupang.com") and not u.startswith(base)]
        if exts:
            c_bad.append((cid, f"외부 링크 {exts[:2]}"))
        if "<img" in body:
            c_bad.append((cid, "img 태그"))
        # JSON-LD
        ld, lderr = ld_json(body, cid)
        if ld is None:
            c_ld_bad.append((cid, lderr))
        else:
            me = ld.get("mainEntity", {})
            ok = (ld.get("@context") == "https://schema.org" and ld.get("@type") == "CollectionPage"
                  and ld.get("url") == f"{base}c/{cid}/"
                  and me.get("@type") == "ItemList" and me.get("numberOfItems") == len(prods)
                  and [x.get("name") for x in me.get("itemListElement", [])] == [p["title"] for p in prods]
                  and all(x.get("url") == f"{base}#{p['product_id']}" for x, p in zip(me.get("itemListElement", []), prods))
                  and ld.get("breadcrumb", {}).get("@type") == "BreadcrumbList")
            if not ok:
                c_ld_bad.append((cid, "CollectionPage/ItemList 불일치"))
    check("컬렉션 페이지 11개 — title <=60자 · description 80~140자", not c_bad, c_bad[:4])
    check("컬렉션 페이지 title 11개 고유 · 홈 제목과 다름",
          len(titles) == 11 and len(set(titles)) == 11 and site["seo_title"] not in titles)
    check("컬렉션 페이지 description 11개 고유 · 홈 설명과 다름",
          len(descs) == 11 and len(set(descs)) == 11 and site["seo_description"] not in descs)
    check("컬렉션 페이지 JSON-LD CollectionPage·ItemList 정합", not c_ld_bad, c_ld_bad[:3])
    check("컬렉션 페이지 상품 링크 rel/target 속성", not c_link_bad, c_link_bad[:3])
    check("컬렉션 페이지 robots index,follow · h1 1개",
          not c_robots_bad and not c_h1_bad, f"robots={c_robots_bad} h1={c_h1_bad}")

    # 홈 푸터 → 컬렉션 내부 링크
    footer_links = re.findall(r'<a href="c/([a-z]+)/">', idx)
    check("홈 푸터 컬렉션 링크 11개 (내부 링크 그래프)",
          set(footer_links) == {cid for cid in cols if counts.get(cid)} and len(footer_links) == 11,
          footer_links)

    # ---------- 5) 검색 소유확인 ----------
    check("google-site-verification 실제 코드 (placeholder 아님)",
          'name="google-site-verification" content="UFTfoIYdx-' in idx
          and 'GOOGLE_SITE_VERIFICATION_CODE_PLACEHOLDER' not in idx
          and 'GOOGLE_SITE_VERIFICATION_CODE_PLACEHOLDER' not in notice)
    # A1 대기 — placeholder 는 주석 안에만 둔다(실제 메타태그로 내보내지 않음 → 잘못된 소유확인 토큰이 색인에 남지 않음)
    naive_meta = '<meta name="naver-site-verification" content="' + NAVER_PLACEHOLDER + '" />'
    no_comment_idx = re.sub(r'<!--.*?-->', '', idx, flags=re.S)
    no_comment_notice = re.sub(r'<!--.*?-->', '', notice, flags=re.S)
    check("naver-site-verification placeholder 유지 — index·notice 2곳, 주석 안에만(실제 메타태그 0)",
          idx.count(NAVER_PLACEHOLDER) == 1 and notice.count(NAVER_PLACEHOLDER) == 1
          and naive_meta in idx and naive_meta in notice
          and 'naver-site-verification' not in no_comment_idx
          and 'naver-site-verification' not in no_comment_notice
          and idx.count('<!--') >= 1,
          f"idx comment={idx.count('<!--')} / notice comment={notice.count('<!--')}")
    check("placeholder 'USERNAME' 잔재 0 (index·notice·sitemap·robots·products.json)",
          all("USERNAME" not in read(r) for r in ("index.html", "notice/index.html", "sitemap.xml", "robots.txt", "data/products.json")))

    # ---------- 6) A9 표기 통일 ----------
    # 문서(.md)는 "변경 전 → 변경 후"를 설명하며 옛 표기를 인용할 수 있으므로 제외한다.
    text_exts = (".html", ".json", ".js", ".css", ".xml", ".txt")
    hits = []
    for dirpath, dirnames, filenames in os.walk(SITE):
        # _patch/ 는 배포 메모·이전 상태 사본(site_before)이라 검사 대상에서 뺀다.
        dirnames[:] = [d for d in dirnames if d not in ("_patch", "build", "verify_link_swap")]
        for fn in filenames:
            if not fn.endswith(text_exts):
                continue
            fp = os.path.join(dirpath, fn)
            with open(fp, encoding="utf-8", errors="ignore") as f:
                for i, line in enumerate(f, 1):
                    if re.search(r"천연펄프\s*100\s*%", line):
                        hits.append(f"{os.path.relpath(fp, SITE)}:{i}")
    check("A9 — '천연펄프 100%' 잔재 0 (HTML·JSON·JS·CSS·XML·TXT 전체)", not hits, hits[:5])
    a9_ok = ("천연펄프 · 무형광" in read("index.html") and "천연펄프 · 무형광" in read("data/products.json")
             and "천연펄프 · 무형광" in read("c/living/index.html"))
    check("A9 — '천연펄프 · 무형광' 반영 (index·products.json·c/living)", a9_ok)

    # ---------- 6-1) F5 — '이번 주 먼저 볼 3종' 띠 ----------
    wp = site.get("weekly_picks") or {}
    wp_ids = wp.get("items") or []
    by_id = {p["product_id"]: p for p in products}
    wp_ok = (len(wp_ids) == 3 and len(set(wp_ids)) == 3 and all(i in by_id for i in wp_ids)
             and all(by_id[i].get("link_status") == "active" and by_id[i].get("collection") != "health"
                     for i in wp_ids)
             and all((by_id[a].get("price") or 0) >= (by_id[b].get("price") or 0)
                     for a, b in zip(wp_ids, wp_ids[1:])))
    check("F5 weekly_picks 3종 — 실재·중복 0·active 직링크·건강 컬렉션 제외·가격 내림차순",
          wp_ok, f"{wp_ids}")
    m_pick = re.search(r'<!-- pick3:start.*?-->(.*?)<!-- pick3:end -->', idx, re.S)
    pick_block = m_pick.group(1) if m_pick else ""
    chip_hrefs = re.findall(r'<a class="pick3-chip" href="#([a-z0-9-]+)" data-pick="([a-z0-9-]+)">', pick_block)
    check("F5 띠 — 칩 3개 · href #product_id == data-pick == weekly_picks",
          len(chip_hrefs) == 3 and [h[0] for h in chip_hrefs] == wp_ids
          and [h[1] for h in chip_hrefs] == wp_ids
          and all(h[0] == h[1] and f'id="{h[0]}"' in idx for h in chip_hrefs),
          f"{chip_hrefs}")
    buy_pairs = re.findall(r'<a class="pick3-buy" href="([^"]+)" target="_blank" rel="sponsored nofollow noopener" data-status="([^"]+)"', pick_block)
    check("F5 띠 — 직링크 3개가 각 상품 active link 와 일치 · rel/target 속성",
          len(buy_pairs) == 3
          and [b[0] for b in buy_pairs] == [by_id[i]["link"] for i in wp_ids]
          and all(b[1] == "active" for b in buy_pairs))
    pick_text = html_lib.unescape(re.sub(r'<[^>]+>', ' ', pick_block))
    check("F5 띠 — 제목·이유·선정 기준·공정위 고지 문구 포함 · 홈 h1 1개·h2에 pick3",
          'id="pick3-title">' + (wp.get("title") or '') in pick_block
          and (wp.get("reason") or '') in pick_text
          and '선정 기준' in pick_text
          and DISCLOSURE in pick_text
          and len(re.findall(r'<h1[\s>]', idx)) == 1
          and 'id="pick3-title"' in idx and idx.index('id="pick3-title"') < idx.index('id="catalog-title"'))

    # ---------- 6-2) 깨진 링크·이미지 0 (사이트 전체) ----------
    pages = ["index.html", "notice/index.html", "404.html"] + [f"c/{cid}/index.html" for cid in cols if counts.get(cid)]
    broken, bad_ext, img_tags = [], [], []
    allowed_hosts = {"link.coupang.com"}
    base_host = base.split("/")[2]
    base_path = "/" + base.split("/", 3)[3]
    for rel in pages:
        body = read(rel)
        page_dir = os.path.dirname(os.path.join(SITE, rel))
        for attr, val in re.findall(r'\b(href|src)="([^"]+)"', body):
            val = html_lib.unescape(val)
            if val.startswith(("data:", "mailto:", "javascript:", "tel:")):
                continue
            if val.startswith("#"):
                continue
            if re.match(r"^https?://", val):
                host = val.split("/")[2]
                if host not in allowed_hosts | {base_host}:
                    bad_ext.append((rel, val[:80]))
                continue
            if val.startswith("/"):
                if val.startswith(base_path):
                    val = "/" + val[len(base_path):]
                else:
                    bad_ext.append((rel, val[:80]))
                    continue
                target = os.path.join(SITE, val.lstrip("/"))
            else:
                path_part = val.split("#")[0].split("?")[0]
                if not path_part:
                    continue
                target = os.path.normpath(os.path.join(page_dir, path_part))
            if val.endswith("/") or os.path.isdir(target):
                target = os.path.join(target, "index.html")
            if not os.path.isfile(target):
                broken.append((rel, val[:80]))
        for m in re.finditer(r'<img\b[^>]*>', body):
            img_tags.append((rel, m.group(0)[:80]))
    check("깨진 내부 링크·이미지 0 — 홈·notice·404·컬렉션 11페이지 전수",
          not broken, broken[:5])
    check("외부 링크는 link.coupang.com 또는 자사 주소만 (<img> 태그 0)",
          not bad_ext and not img_tags, f"ext={bad_ext[:3]} img={img_tags[:2]}")
    check("OG·Twitter 이미지 파일 실재 (assets/og-cover.png)",
          os.path.getsize(os.path.join(SITE, "assets", "og-cover.png")) > 0
          and all('property="og:image" content="' + base + 'assets/og-cover.png"' in read(r) for r in pages if r != "404.html"))

    # ---------- 6-3) canonical · OG · 메타 정합 (전 페이지) ----------
    meta_bad = []
    for rel in pages:
        body = read(rel)
        if rel == "404.html":
            if 'name="robots" content="noindex' not in body:
                meta_bad.append((rel, "robots noindex"))
            continue
        page_url = base + ("" if rel == "index.html" else rel.rsplit("index.html", 1)[0])
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', body)
        ogurl = re.search(r'<meta property="og:url" content="([^"]+)"', body)
        ttl = re.search(r'<title>(.*?)</title>', body, re.S)
        ogt = re.search(r'<meta property="og:title" content="(.*?)"', body, re.S)
        desc = re.search(r'<meta name="description" content="(.*?)"', body, re.S)
        ogd = re.search(r'<meta property="og:description" content="(.*?)"', body, re.S)
        tcard = re.search(r'<meta name="twitter:card" content="summary_large_image"', body)
        if not canon or canon.group(1) != page_url:
            meta_bad.append((rel, "canonical"))
        if not ogurl or ogurl.group(1) != page_url:
            meta_bad.append((rel, "og:url"))
        if not (ttl and ogt and html_lib.unescape(ttl.group(1)) == html_lib.unescape(ogt.group(1))):
            meta_bad.append((rel, "og:title != title"))
        if not (desc and ogd and desc.group(1).strip() and ogd.group(1).strip()):
            meta_bad.append((rel, "og:description 없음"))
        if not tcard:
            meta_bad.append((rel, "twitter:card"))
    check("canonical·og:url = 페이지 주소 · og:title = title · og:description 존재 · twitter:card (12페이지)",
          not meta_bad, meta_bad[:4])

    # ---------- 7) 금칙어(홈·컬렉션) ----------
    sys.path.insert(0, HERE)
    import check_content  # noqa: E402
    banned_hits = []
    scan_files = ["index.html", "notice/index.html", "404.html"] + [
        f"c/{cid}/index.html" for cid in cols if counts.get(cid)]
    for rel in scan_files:
        body = read(rel)
        for label, pattern in check_content.BANNED:
            for i, line in enumerate(body.splitlines(), 1):
                m = re.search(pattern, line)
                if m:
                    banned_hits.append(f"{rel}:{i} {label} “{m.group(0)}”")
    check("금칙어 0 — 홈·notice·404·컬렉션 11페이지", not banned_hits, banned_hits[:3])
    check("대가성 고지 전문 — index · notice · 컬렉션 전부",
          all(DISCLOSURE in read(r) for r in ["index.html", "notice/index.html"] + [
              f"c/{cid}/index.html" for cid in cols if counts.get(cid)]))

    fail = 0
    for name, ok, detail in results:
        print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail and not ok else (f"  [{detail}]" if detail and ok and len(detail) < 60 else "")))
        if not ok:
            fail += 1
    print(f"\n총 {len(results)}건 · FAIL {fail}건")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
