#!/usr/bin/env python3
"""
콘텐츠·규정·SEO 정적 검사 (서버 없이 파일만 검사) — 렌더 검수(qa_render.py)와 별개로 돌린다.

  python3 build/check_content.py

검사: 금칙어 0 · 대가성 고지 3중 · 가격 표기 · 데이터 정합(수수료 계산·링크 상태·교차 추천)
      · 32종 구성(1차 8 + 2차 12 + 12)과 중복 0 · 컬렉션 11개
      · SEO 메타·JSON-LD(32건)·sitemap·robots
표준 라이브러리만 사용.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_static  # noqa: E402  (사이트 경로 해석 공유)
SITE = build_static.SITE
ROOT = SITE if os.path.basename(SITE) != "site" else os.path.dirname(SITE)
BATCH2 = os.path.join(ROOT, "data", "batch2")

DISCLOSURE = "이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

BATCH1_IDS = ["living-0101", "living-0102", "closet-0103", "closet-0104",
              "table-0105", "table-0106", "appliance-0107", "appliance-0108"]
TOTAL = 32

# 표시광고·플랫폼 금칙 패턴 (정규식)
BANNED = [
    ("가격 단정", r"최저가|최저\s*가격|역대급|최대\s*할인"),
    ("순위 단정", r"(?<![\d])1\s*위|판매\s*1\s*위|국내\s*1\s*위|업계\s*1\s*위|유일한|국내\s*최초"),
    ("효능·의료", r"치료|효능|아토피|비염|천식|피부\s*질환|다이어트|면역력"),
    ("보증·과장", r"100\s*%\s*(만족|보장|효과)|완벽|무조건|부작용\s*없|최고급|프리미엄급|명품"),
    ("클릭 유도", r"지금\s*클릭|클릭하세요|서둘러|서두르|한정\s*수량|놓치지\s*마|바로\s*구매"),
    ("요금·가격 단정", r"전기세\s*(0|없|안)|전기요금\s*(0|없|안)|반값|공짜"),
    ("조건부 대가성", r"지급받을\s*수|소정의\s*(금액|수수료)"),
    ("후기 표기", r"내돈내산"),
]

FILES = ["index.html", "notice/index.html", "app.js", "data/products.json", "404.html", "README.md"]

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))


def read(rel):
    with open(os.path.join(SITE, rel), encoding="utf-8") as f:
        return f.read()


def tokens(text):
    return [t.strip("×+") for t in re.split(r"[\s()\[\]/·,]+", text or "") if len(t.strip("×+")) >= 3]


def main():
    data = json.loads(read("data/products.json"))
    site = data["site"]
    products = data["products"]
    by_id = {p["product_id"]: p for p in products}

    # 1) 금칙어
    for label, pattern in BANNED:
        hits = []
        rx = re.compile(pattern)
        for rel in FILES:
            path = os.path.join(SITE, rel)
            if not os.path.exists(path):
                continue
            for i, line in enumerate(read(rel).splitlines(), 1):
                for m in rx.finditer(line):
                    hits.append(f"{rel}:{i} “{m.group(0)}”")
        check(f"금칙어 0 — {label}", not hits, "; ".join(hits[:5]))

    # 2) 대가성 고지
    for rel in ("index.html", "notice/index.html"):
        check(f"대가성 고지 전문 — {rel}", DISCLOSURE in read(rel))
    check("대가성 고지 — JSON hub_badge", site["disclosure"]["hub_badge"] == DISCLOSURE)
    idx = read("index.html")
    check("상단 고지 바", 'class="disclosure-bar"' in idx and "쿠팡 파트너스 활동" in idx)
    check("하단 고정 고지 바", 'class="disclosure-bottom"' in idx)
    check("카드마다 파트너스 배지", idx.count("badge-partner") == len(products), str(idx.count("badge-partner")))

    # 2-1) F5 — '이번 주 먼저 볼 3종' 띠 (2026-12-19)
    wp = site.get("weekly_picks") or {}
    wp_ids = wp.get("items") or []
    wp_ok = (len(wp_ids) == 3 and len(set(wp_ids)) == 3
             and all(i in by_id for i in wp_ids)
             and all(by_id[i].get("link_status") == "active" for i in wp_ids)
             and all(by_id[i].get("collection") != "health" for i in wp_ids)
             and all((by_id[a].get("price") or 0) >= (by_id[b].get("price") or 0)
                     for a, b in zip(wp_ids, wp_ids[1:])))
    check("F5 weekly_picks 3종 — active 직링크·건강 컬렉션 제외·가격 내림차순", wp_ok, str(wp_ids))
    m_pick = re.search(r'<!-- pick3:start.*?-->(.*?)<!-- pick3:end -->', idx, re.S)
    pick_block = m_pick.group(1) if m_pick else ""
    check("F5 띠 생성 구간 존재 · 제목 '이번 주 먼저 볼 3종'",
          bool(m_pick) and 'id="pick3-title"' in pick_block and '이번 주 먼저 볼 3종' in pick_block)
    chip_ids = re.findall(r'<a class="pick3-chip" href="#([a-z0-9-]+)" data-pick="([a-z0-9-]+)">', pick_block)
    check("F5 칩 3개 · href #product_id == data-pick == weekly_picks · 카드 앵커 실재",
          len(chip_ids) == 3 and [c[0] for c in chip_ids] == wp_ids and [c[1] for c in chip_ids] == wp_ids
          and all(f'<article class="card" id="{i}"' in idx for i in wp_ids),
          str(chip_ids))
    names = re.findall(r'<span class="pick3-name">(.*?)</span>', pick_block)
    prices = re.findall(r'<span class="pick3-price">(.*?)</span>', pick_block)
    want_names = [by_id[i].get("title_short") for i in wp_ids]
    want_prices = [by_id[i].get("price_display") for i in wp_ids]
    check("F5 칩 이름·가격이 products.json 과 일치", names == want_names and prices == want_prices,
          f"{names} / {prices}")
    ranks = re.findall(r'<span class="pick3-rank" aria-hidden="true">(\d+)</span>', pick_block)
    check("F5 순번 1·2·3", ranks == ["1", "2", "3"], str(ranks))
    buys = re.findall(r'<a class="pick3-buy" href="([^"]+)" target="_blank" rel="sponsored nofollow noopener" data-status="([^"]+)"', pick_block)
    check("F5 직링크 3개 = 각 상품 active link · https·sponsored·새 창",
          len(buys) == 3 and [b[0] for b in buys] == [by_id[i]["link"] for i in wp_ids]
          and all(b[1] == "active" and b[0].startswith("https://link.coupang.com/") for b in buys),
          str([b[0][:40] for b in buys]))
    check("F5 띠 안에 공정위 고지 문구 · 선정 기준 문구",
          DISCLOSURE in pick_block and "선정 기준" in pick_block and (wp.get("reason") or "") in pick_block)

    # 3) 가격 표기
    bad_price = [p["product_id"] for p in products
                 if "조회 시점 기준" not in p.get("price_note", "") or not p.get("price_checked_at")]
    check("가격마다 '조회 시점 기준' + 확인일", not bad_price, str(bad_price))
    check("가격 확인일 표기(카드)", idx.count("조회 시점 기준 · 20") == len(products),
          str(idx.count("조회 시점 기준 · 20")))
    bad_date = [(p["product_id"], p["price_checked_at"]) for p in products
                if not re.fullmatch(r"20\d{2}-\d{2}-\d{2}", p.get("price_checked_at") or "")]
    check("확인일 형식 YYYY-MM-DD", not bad_date, str(bad_date[:5]))
    check("확인일이 가격 확인 구간 안", all(
        site["price_check_window"].split(" ~ ")[0] <= p["price_checked_at"]
        <= "2026-" + site["price_check_window"].split(" ~ ")[1] for p in products),
        site["price_check_window"])

    # 4) 데이터 정합
    required = ["product_id", "collection", "title", "title_short", "why_line", "specs",
                "price", "price_display", "price_note", "commission_rate_pct",
                "estimated_fee_krw", "link_status", "fallback_link", "updated_at", "checked_source"]
    missing = [(p.get("product_id"), k) for p in products for k in required if not p.get(k) and k != "price"]
    check("상품 필수 필드", not missing, str(missing[:5]))

    def half_up(v):
        return int(v + 0.5)

    fee_bad = [p["product_id"] for p in products
               if p["estimated_fee_krw"] != half_up(p["price"] * p["commission_rate_pct"] / 100)]
    check("건당 수수료 계산 일치(단가×3%)", not fee_bad, str(fee_bad))
    link_bad = [p["product_id"] for p in products
                if p["link_status"] == "pending" and (p.get("link") or p["fallback_link"] != site["default_link"])]
    check("pending 상품은 예비 홈 링크만 사용", not link_bad, str(link_bad))
    active_ids = [p["product_id"] for p in products if p["link_status"] == "active"]
    link_bad_active = [p["product_id"] for p in products
                       if p["link_status"] == "active"
                       and not (str(p.get("link") or "").startswith("https://link.coupang.com/")
                                and p.get("link_issued_by") and p.get("link_issued_at"))]
    check("active 7 · pending 25 (라이브 정본)",
          len(active_ids) == 7 and sum(1 for p in products if p["link_status"] == "pending") == 25,
          f"active={len(active_ids)} pending={sum(1 for p in products if p['link_status'] == 'pending')}")
    check("active 상품은 직링크·발급 정보 보유", not link_bad_active, str(link_bad_active))
    check("모든 상품 brand 값 보유", all(p.get("brand") for p in products),
          str([p["product_id"] for p in products if not p.get("brand")]))
    check("A9 '천연펄프 100%' 잔재 0 (모든 상품·사이트)",
          not any(re.search(r"천연펄프\s*100\s*%", json.dumps(p, ensure_ascii=False)) for p in products)
          and "천연펄프 100%" not in idx and "천연펄프" in json.dumps(products, ensure_ascii=False),
          "")

    # 5) 32종 구성 · 중복 · 컬렉션
    ids = [p["product_id"] for p in products]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    check("product_id 중복 0", not dup, str(dup))
    check("총 32종", len(products) == TOTAL, str(len(products)))
    check("1차 8종 보존", all(i in by_id for i in BATCH1_IDS),
          str([i for i in BATCH1_IDS if i not in by_id]))
    waves = {}
    for p in products:
        w = p.get("wave") or "b1"
        waves[w] = waves.get(w, 0) + 1
    check("구성 8 + 12 + 12", waves == {"b1": 8, "w1": 12, "w2": 12}, str(waves))
    titles = [p["title"] for p in products]
    dup_t = sorted({t for t in titles if titles.count(t) > 1})
    check("상품명 중복 0", not dup_t, str(dup_t))
    check("교체 상품 반영(바숨 차렵이불 Q)", any("바숨" in p["title"] for p in products))
    check("교체 전 상품 제거(파르페)", not any("파르페" in p["title"] or "알레르망" in p["title"] for p in products))

    colls = [c["id"] for c in data["collections"]]
    counts = {}
    for p in products:
        counts[p["collection"]] = counts.get(p["collection"], 0) + 1
    check("컬렉션 11개 정의", len(colls) == 11, str(len(colls)))
    check("컬렉션 참조 정상", all(p["collection"] in colls for p in products), str(colls))
    check("상품 0건 컬렉션 없음", all(counts.get(c) for c in colls), str(counts))
    check("컬렉션별 합 = 32", sum(counts.values()) == TOTAL, str(counts))
    check("컬렉션 색값 전부 지정", all(re.fullmatch(r"#[0-9A-Fa-f]{6}", c.get("color", "")) for c in data["collections"]))
    tabs = re.findall(r'data-collection="([a-z]+)"', idx)
    expected_tabs = ["all"] + [c for c in colls if counts.get(c)]
    check("탭 = 전체 + 상품 있는 컬렉션", [t for t in tabs if t in expected_tabs][:len(expected_tabs)] == expected_tabs
          and len(set(tabs)) == len(expected_tabs), str(sorted(set(tabs))))

    # 6) 2차 24종 교차 추천 정합 (C팀 오기 9건 교정 확인)
    cross_bad = []
    for p in products:
        c = p.get("cross_recommend")
        if not c:
            continue
        ref = str(c.get("product_id") or "")
        if ref.startswith("collection:"):
            if ref.split(":", 1)[1] not in colls:
                cross_bad.append((p["product_id"], ref, "없는 컬렉션"))
            continue
        tgt = by_id.get(ref)
        if not tgt:
            cross_bad.append((p["product_id"], ref, "없는 상품"))
            continue
        key = max(tokens(c.get("title", "")), key=len, default="")
        if key and key not in tgt["title"]:
            cross_bad.append((p["product_id"], ref, f"{key} ≠ {tgt['title'][:20]}"))
    check("교차 추천 product_id↔상품명 정합(24종)", not cross_bad, str(cross_bad[:5]))

    fix = data["_readme"]["cross_reference_fix"]
    check("C팀 정정 반영 — 루니엘 교차 추천 = appliance-0003",
          by_id["table-0003"]["cross_recommend"]["product_id"] == "appliance-0003"
          and by_id["living-0003"]["cross_recommend"]["product_id"] == "appliance-0003",
          f'{by_id["table-0003"]["cross_recommend"]["product_id"]} / {by_id["living-0003"]["cross_recommend"]["product_id"]}')
    check("C팀 정정 반영 — 원래 값 보존(product_id_original)",
          by_id["table-0003"]["cross_recommend"].get("product_id_original") == "kitchen-0002")
    check("정본 ID 확인 — kitchen-0002 = 테팔, appliance-0003 = 루니엘",
          "테팔" in by_id["kitchen-0002"]["title"] and "루니엘" in by_id["appliance-0003"]["title"])
    check("정정 내역 9건 기록", len(fix.get("corrections", [])) == 9, str(len(fix.get("corrections", []))))

    # 7) C팀 원자료와 금액·수량 대조
    #    배포 저장소에는 원자료(data/batch2)가 없다 → 있으면 대조, 없으면 건너뛴다(라이브 정본 검사에는 영향 없음).
    raw_waves = (("w1", os.path.join(BATCH2, "wave1.json")), ("w2", os.path.join(BATCH2, "wave2.json")))
    if not all(os.path.exists(pth) for _t, pth in raw_waves):
        print(f"SKIP  C팀 원자료 대조 — {BATCH2} 없음 (배포 저장소)")
        raw_waves = ()
    for tag, path in raw_waves:
        src = json.load(open(path, encoding="utf-8"))
        src_by = {q["product_id"]: q for q in src["products"]}
        diff = [(pid, q["price"], by_id[pid]["price"], q["estimated_fee_krw"], by_id[pid]["estimated_fee_krw"])
                for pid, q in src_by.items()
                if by_id[pid]["price"] != q["price"] or by_id[pid]["estimated_fee_krw"] != q["estimated_fee_krw"]]
        check(f"C팀 {tag} 가격·수수료 원본 일치", not diff, str(diff[:3]))
        check(f"C팀 {tag} 12종 전부 반영", all(pid in by_id for pid in src_by), str([p for p in src_by if p not in by_id]))
        fee = sum(q["estimated_fee_krw"] for q in src["products"])
        check(f"C팀 {tag} 수수료 합계 = {src['wave']['fee_sum_krw']:,}원", fee == src["wave"]["fee_sum_krw"], str(fee))
    check("32종 수수료 합계 기록 일치",
          site["commission_sum_note"].startswith(f"32종 1건씩 판매 시 건당 수수료 합계 {sum(p['estimated_fee_krw'] for p in products):,}원"),
          site["commission_sum_note"])

    # 8) SEO
    checks = {
        "google-site-verification": 'name="google-site-verification"',
        "naver-site-verification": 'name="naver-site-verification"',
        "canonical": 'rel="canonical"',
        "og:title": 'property="og:title"',
        "og:description": 'property="og:description"',
        "og:image": 'property="og:image"',
        "twitter:card": 'name="twitter:card"',
        "description": 'name="description"',
    }
    for label, token in checks.items():
        check(f"메타 — {label}", token in idx)
    title = re.search(r"<title>(.*?)</title>", idx, re.S).group(1)
    check("title 60자 이내", len(title) <= 60, f"{len(title)}자 {title}")
    check("title == site.seo_title", title == site["seo_title"], title)
    desc = re.search(r'<meta name="description" content="(.*?)"', idx, re.S).group(1)
    check("description 80~140자", 80 <= len(desc) <= 140, f"{len(desc)}자")
    check("description == site.seo_description", desc == site["seo_description"])

    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', idx, re.S).group(1)
    doc = json.loads(ld)
    check("JSON-LD 파싱", doc.get("@type") == "ItemList")
    check("JSON-LD 상품 32건", len(doc.get("itemListElement", [])) == TOTAL and doc.get("numberOfItems") == TOTAL,
          f'{len(doc.get("itemListElement", []))} / {doc.get("numberOfItems")}')
    check("JSON-LD Product 타입", all(e["item"]["@type"] == "Product" for e in doc["itemListElement"]))
    check("JSON-LD 상품명이 products.json 과 일치",
          [e["item"]["name"] for e in doc["itemListElement"]] == [p["title"] for p in products])
    ld_items = doc["itemListElement"]
    offer_bad = []
    for e, p in zip(ld_items, products):
        it = e["item"]
        o = it.get("offers") or {}
        want_url = (p["link"] if (p["link_status"] in ("active", "sold_out") and p.get("link"))
                    else site["base_url"] + "#" + p["product_id"])
        if (o.get("@type") != "Offer" or o.get("price") != p["price"]
                or o.get("priceCurrency") != "KRW"
                or o.get("priceValidUntil") != site.get("price_valid_until", "2026-12-25")
                or o.get("availability") != "https://schema.org/InStock"
                or o.get("url") != want_url
                or o.get("itemCondition") != "https://schema.org/NewCondition"):
            offer_bad.append((p["product_id"], o))
    check("JSON-LD offers 32/32 — price·KRW·priceValidUntil·availability·url",
          not offer_bad, str(offer_bad[:2]))
    check("JSON-LD sku 32/32 == product_id", all(e["item"].get("sku") == p["product_id"]
          for e, p in zip(ld_items, products)))
    brand_bad = [(p["product_id"], (e["item"].get("brand") or {}).get("name"), p.get("brand"))
                 for e, p in zip(ld_items, products)
                 if not isinstance(e["item"].get("brand"), dict)
                 or e["item"]["brand"].get("@type") != "Brand"
                 or e["item"]["brand"].get("name") != p.get("brand")]
    check("JSON-LD brand 32/32 (누락 2종 포함) == products.json brand", not brand_bad, str(brand_bad[:2]))

    sm = ET.parse(os.path.join(SITE, "sitemap.xml")).getroot()
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    locs = [el.text for el in sm.iter(ns + "loc")]
    lastmods = [el.text for el in sm.iter(ns + "lastmod")]
    base = site["base_url"]
    check("sitemap URL 13건 (홈·notice·컬렉션 11)", len(locs) == 13, str(len(locs)))
    check("sitemap lastmod 전부 2026-12-19", set(lastmods) == {"2026-12-19"}, str(sorted(set(lastmods))))
    check("sitemap 이 base_url 기준", all(l.startswith(base) for l in locs), str(locs))
    sm_missing = []
    for l in locs:
        rel = l[len(base):].split("#")[0].split("?")[0]
        target = os.path.join(SITE, rel, "index.html") if (rel == "" or rel.endswith("/")) else os.path.join(SITE, rel)
        if not os.path.exists(target):
            sm_missing.append((l, rel))
    check("sitemap URL 이 실제 존재하는 파일 (404 없음)", not sm_missing, str(sm_missing))
    check("robots.txt Sitemap 라인", "Sitemap: " + base + "sitemap.xml" in read("robots.txt"))
    check("OG 이미지 파일 존재", os.path.exists(os.path.join(SITE, "assets", "og-cover.png")))
    pending_n = sum(1 for p in products if p["link_status"] == "pending")
    check("결과 요약 문구(정적) 32개 · 링크 준비중 25개",
          f"총 {TOTAL}개 · 링크 준비중 {pending_n}개" in idx, f"pending={pending_n}")
    check("컬렉션 정적 페이지 11개 존재 + 홈 푸터 링크",
          all(os.path.exists(os.path.join(SITE, "c", c, "index.html")) for c in colls)
          and all(f'href="c/{c}/"' in idx for c in colls), str(colls))
    stale8 = [rel for rel in ("index.html", "notice/index.html", "404.html") if "8선" in read(rel)]
    check("1차 표기('8선') 잔재 0", not stale8, str(stale8))

    # 9) 외부 의존 0 (원격 스크립트·폰트·이미지 링크)
    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', idx)
    ext = [u for u in ext if not u.startswith("https://link.coupang.com") and not u.startswith(base)]
    check("외부 스크립트·폰트 요청 0", not ext, str(ext[:5]))
    check("이미지 태그 0(파트너스 이미지 준비 전)", "<img" not in idx)
    check("아이콘 32종 전부 렌더", idx.count('<span class="thumb-icon"') == TOTAL,
          str(idx.count('<span class="thumb-icon"')))
    sys.path.insert(0, os.path.join(ROOT, "build"))
    import build_static  # noqa: E402  (아이콘 사전 대조용)
    missing_icon = [(p["product_id"], p.get("icon")) for p in products
                    if p.get("icon") and p["icon"] not in build_static.ICONS]
    check("상품 아이콘이 아이콘 사전에 존재", not missing_icon, str(missing_icon))
    used_icons = {p["icon"] for p in products if p.get("icon")} | set(colls)
    check("아이콘 미사용 0 (상품 아이콘 + 컬렉션 기본 아이콘)",
          set(build_static.ICONS) == used_icons,
          str(sorted(set(build_static.ICONS) ^ used_icons)))
    check("컬렉션 11개 모두 기본 아이콘 보유", all(c in build_static.ICONS for c in colls),
          str([c for c in colls if c not in build_static.ICONS]))

    fail = 0
    for name, ok, detail in results:
        print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))
        if not ok:
            fail += 1
    print(f"\n총 {len(results)}건 · FAIL {fail}건")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
