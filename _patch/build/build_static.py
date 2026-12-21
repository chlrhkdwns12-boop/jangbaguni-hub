#!/usr/bin/env python3
"""
큐레이션 허브 정적 HTML 생성기 — data/products.json → index.html

  python3 build/build_static.py           # index.html 의 생성 구간을 다시 쓴다
  python3 build/build_static.py --check   # 생성 구간이 JSON 과 어긋나면 exit 1 (CI·검수용)

생성 구간
  1) 상품 카드      <!-- cards:start --> ... <!-- cards:end -->
  2) 컬렉션 탭      <!-- tabs:start --> ... <!-- tabs:end -->
  3) 히어로 통계    <!-- stats:start --> ... <!-- stats:end -->
  4) JSON-LD        <script type="application/ld+json"> ... </script>

왜 정적으로 굽는가
  검색 로봇(특히 네이버 예티)이 JS 실행 없이도 상품명·가격·고지를 읽을 수 있어야 한다.
  링크만 바뀔 때는 이 스크립트를 돌릴 필요가 없다 — app.js 가 실행 시 data/products.json 을
  읽어 카드의 링크·상태·가격을 갱신한다. (상품을 추가·삭제할 때만 이 스크립트를 돌린다.)

표준 라이브러리만 사용 (외부 패키지 0).
"""
import argparse
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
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


SITE = _find_site(HERE)
DATA = os.path.join(SITE, "data", "products.json")
INDEX = os.path.join(SITE, "index.html")

ICONS = {
    # 상품별 아이콘 (이미지 대체 — 자체 제작 벡터, 파트너스 이미지 아님)
    "tissue": '<rect x="3.5" y="9.5" width="17" height="9.5" rx="2"/><path d="M9 9.5c0-2.4 1.3-3.6 3-3.6s3 1.2 3 3.6"/>',
    "bedding": '<path d="M3.5 18v-5.5h17V18"/><path d="M3.5 18v2"/><path d="M20.5 18v2"/><path d="M6.5 12.5V9.2a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v3.3"/>',
    "underwear": '<path d="M9.2 4.2 5 6.6l1.5 3.3 2.2-1v11h6.6v-11l2.2 1L19 6.6l-4.2-2.4a2.8 2.8 0 0 1-5.6 0z"/>',
    "jacket": '<path d="M9.2 4.2 5 6.6l1.5 3.3 2.2-1v11h6.6v-11l2.2 1L19 6.6l-4.2-2.4a2.8 2.8 0 0 1-5.6 0z"/><path d="M12 7.6v12.3"/>',
    "dumpling": '<path d="M3.8 15.2a8.2 6.4 0 0 1 16.4 0z"/><path d="M3.8 15.2h16.4"/><path d="M9 10.6v.7"/><path d="M12 9.8v.7"/><path d="M15 10.6v.7"/>',
    "steak": '<path d="M6.2 8.2h11.6a2 2 0 0 1 2 2v3.6a2 2 0 0 1-2 2H6.2a2 2 0 0 1-2-2V10.2a2 2 0 0 1 2-2z"/><path d="M14.6 10.8a2.2 2.2 0 0 0 0 4"/>',
    "humidifier": '<path d="M12 4.2c2.8 3.2 5 5.9 5 8.6a5 5 0 0 1-10 0c0-2.7 2.2-5.4 5-8.6z"/><path d="M9.6 13.4a2.6 2.6 0 0 0 2.4 2.4"/>',
    "heater": '<rect x="4.2" y="5.5" width="15.6" height="9" rx="2"/><path d="M8 14.5v4"/><path d="M12 14.5v4"/><path d="M16 14.5v4"/>',
    "living": '<rect x="9" y="2.5" width="6" height="3" rx="1"/><path d="M7.5 5.5h9V19a2 2 0 0 1-2 2h-5a2 2 0 0 1-2-2z"/><path d="M10.5 10.5h3"/>',
    "table": '<path d="M3.5 11h17"/><path d="M4.5 11a7.5 7.5 0 0 0 15 0"/><path d="M9.5 7.5c0-1.2 1.1-1.6 1.1-2.8"/><path d="M13.5 7.5c0-1.2 1.1-1.6 1.1-2.8"/>',
    "closet": '<path d="M12 3.2a2.3 2.3 0 0 1 2.3 2.3c0 1.5-1.5 1.7-1.5 2.9"/><path d="M12 8.6 3.9 15.2A1.7 1.7 0 0 0 5 18.1h14a1.7 1.7 0 0 0 1.1-2.9z"/>',
    "appliance": '<rect x="6.5" y="9" width="11" height="8" rx="2.2"/><path d="M9.5 9V4.5"/><path d="M14.5 9V4.5"/><path d="M12 17v3.5"/>',
    "health": '<path d="M12 3.2c3 3.4 6 6.6 6 10a6 6 0 0 1-12 0c0-3.4 3-6.6 6-10z"/><path d="M9.5 14.5a2.6 2.6 0 0 0 2.5 2"/>',
    "vehicle": '<path d="M4 15.5l1.7-5.3A2.2 2.2 0 0 1 7.8 8.7h8.4a2.2 2.2 0 0 1 2.1 1.5l1.7 5.3"/><path d="M3.5 15.5h17V19h-17z"/><circle cx="7.6" cy="19.4" r="1.5"/><circle cx="16.4" cy="19.4" r="1.5"/>',

    # ---- 2차 24종 추가분 (자체 제작 벡터 · 파트너스 이미지 아님) ----
    "noodle": '<path d="M3.8 13.2h16.4c0 3.7-3.7 6.4-8.2 6.4s-8.2-2.7-8.2-6.4z"/><path d="M8.2 12.6 10.8 5.2"/><path d="M12.6 12.6 15.2 5.2"/>',
    "pad": '<rect x="4.8" y="7.8" width="14.4" height="10.4" rx="2"/><path d="M7.4 12.4c1.5-1.4 3 1.4 4.6 0s3.1 1.4 4.6 0"/>',
    "spray": '<path d="M9 9.6h5.2a1.6 1.6 0 0 1 1.6 1.6v7.6a1.6 1.6 0 0 1-1.6 1.6H9a1.6 1.6 0 0 1-1.6-1.6v-7.6A1.6 1.6 0 0 1 9 9.6z"/><path d="M10.2 9.6V6.6h3.4v3"/><path d="M13.6 6.6h2.8"/><circle cx="18.6" cy="4.6" r="0.9"/><circle cx="20.6" cy="7.4" r="0.9"/><circle cx="18.6" cy="10" r="0.9"/>',
    "dashcam": '<rect x="3.8" y="8.2" width="12.4" height="7.4" rx="2.2"/><circle cx="10" cy="11.9" r="2.2"/><path d="M16.2 10.6h3.2a1.4 1.4 0 0 1 1.4 1.4v2.6"/><path d="M6.6 15.6v2.4"/>',
    "softener": '<path d="M10 3.4h4v2.3l1.7 1.4a2 2 0 0 1 .7 1.6V18a2 2 0 0 1-2 2H9.6a2 2 0 0 1-2-2V8.7a2 2 0 0 1 .7-1.6L10 5.7z"/><path d="M8.2 12.4c1.3-1 2.7 1 4 0s2.6 1 3.8 0"/>',
    "citrus": '<circle cx="12" cy="13.8" r="6"/><path d="M12 7.8V6.2"/><path d="M12.8 8.4c2.2-2.4 5-2.2 6-.8-1.5 1.8-4 2-6 .8z"/>',
    "milk": '<path d="M7.6 8.6 10 3.6h4l2.4 5"/><path d="M7.6 8.6h8.8v10.4a1.6 1.6 0 0 1-1.6 1.6H9.2a1.6 1.6 0 0 1-1.6-1.6z"/><path d="M10.2 12.4h3.6"/>',
    "can": '<ellipse cx="12" cy="7.4" rx="6" ry="2.2"/><path d="M6 7.4v9.2c0 1.2 2.7 2.2 6 2.2s6-1 6-2.2V7.4"/><path d="M9.2 12.4h5.6"/>',
    "coffee": '<path d="M4.8 9.6h11.6l-1 7.2a2.4 2.4 0 0 1-2.4 2.1H8.2a2.4 2.4 0 0 1-2.4-2.1z"/><path d="M16.4 11.2h1.5a1.7 1.7 0 0 1 0 3.4h-1.5"/><path d="M8.6 6.4c0-1 1-1.2 1-2.2"/><path d="M12 6.4c0-1 1-1.2 1-2.2"/>',
    "pill": '<rect x="9.2" y="2.8" width="5.6" height="18.4" rx="2.8"/><path d="M9.2 12h5.6"/>',
    "stick": '<path d="M8.4 6.2 9.8 3.4h4.4l1.4 2.8v12.4a1.6 1.6 0 0 1-1.6 1.6H10a1.6 1.6 0 0 1-1.6-1.6z"/><path d="M8.4 9.4h7.2"/>',
    "pouch": '<path d="M6.6 7.4h10.8v10.2a2 2 0 0 1-2 2H8.6a2 2 0 0 1-2-2z"/><path d="M6.6 7.4 7.8 4.2h8.4l1.2 3.2"/><path d="M9.4 12.8h5.2"/>',
    "toothbrush": '<path d="M9.6 3.6h3.2v3.2H9.6z"/><path d="M9.6 5.2h3.2"/><path d="M10.2 6.8h2v4.2c0 .8-.4 1.2-1 1.2s-1-.4-1-1.2z"/><path d="M9.4 12.4h3.6v7.2a1.6 1.6 0 0 1-1.6 1.6h-.4a1.6 1.6 0 0 1-1.6-1.6z"/><path d="M9.4 15.2h3.6"/>',
    "beauty": '<path d="M12 20.4v-6.8"/><path d="M12 13.6c-3.4.4-5.6-1.4-5.6-4.4 3.2-.2 5.6 1.4 5.6 4.4z"/><path d="M12 11.4c.4-3 2.6-4.6 5.6-4.4 0 3-2.2 4.8-5.6 4.4z"/>',
    "kitchen": '<path d="M5.6 10.6h12.8v6.4a2.4 2.4 0 0 1-2.4 2.4H8a2.4 2.4 0 0 1-2.4-2.4z"/><path d="M4.4 10.6h15.2"/><path d="M12 4.6v3.2"/><path d="M4.8 13.8H3.2"/><path d="M19.2 13.8h1.6"/>',
    "pet": '<circle cx="8" cy="9" r="1.7"/><circle cx="12" cy="7.2" r="1.7"/><circle cx="16" cy="9" r="1.7"/><path d="M12 11.4c2.6 0 4.6 1.9 4.6 4.1 0 1.8-1.6 2.9-3.3 2.4a4.4 4.4 0 0 0-2.6 0c-1.7.5-3.3-.6-3.3-2.4 0-2.2 2-4.1 4.6-4.1z"/>',
    "digital": '<rect x="7.4" y="2.8" width="9.2" height="18.4" rx="2.4"/><path d="M10.6 5.4h2.8"/><path d="M12 17.6h.01"/>',
    "cream": '<rect x="6.6" y="8.2" width="10.8" height="10" rx="2.4"/><path d="M8.4 8.2V6.4A1.4 1.4 0 0 1 9.8 5h4.4a1.4 1.4 0 0 1 1.4 1.4v1.8"/><path d="M9.6 12.6h4.8"/>',
    "battery": '<rect x="6" y="4.6" width="12" height="16.8" rx="2.6"/><path d="M12.9 8.6 10.2 13.1h2.6l-1.2 3.9"/>',
    "kettle": '<path d="M8 9.2h8l1.4 9a1.8 1.8 0 0 1-1.8 2H8.4a1.8 1.8 0 0 1-1.8-2z"/><path d="M8 9.2 5.6 6.6h2.6"/><path d="M17.2 10.6c1.8 0 2.6 1 2.4 2.4-.2 1.2-1 1.8-2.2 1.9"/><path d="M9.4 9.2V7.4h5.2v1.8"/>',
    "pan": '<circle cx="10.8" cy="12.6" r="6.4"/><circle cx="10.8" cy="12.6" r="3.6"/><path d="M17.2 12.6h4.2"/>',
    "petfood": '<path d="M4.6 12.4h14.8c0 3.7-3.3 6.4-7.4 6.4s-7.4-2.7-7.4-6.4z"/><circle cx="9.2" cy="9.2" r="1.2"/><circle cx="12.6" cy="8" r="1.2"/><circle cx="15.6" cy="9.4" r="1.2"/>',
    "airfryer": '<rect x="5.4" y="7.6" width="13.2" height="13" rx="2.2"/><path d="M8.8 7.6V4.8h6.4v2.8"/><path d="M5.4 15.2h13.2"/><path d="M10.2 17.4h3.6"/>',
    "purifier": '<path d="M3.8 7.8h9.4a2.2 2.2 0 1 0-2.2-2.2"/><path d="M3.8 11.8h12.4a2.3 2.3 0 1 1-2.3 2.3"/><path d="M3.8 15.8h6"/><path d="M17.4 7.2h2.8"/>',
    "vacuum": '<circle cx="12" cy="12.4" r="7.6"/><circle cx="12" cy="12.4" r="2.4"/><path d="M12 4.8v2"/><path d="M18.6 15.6h-1.6"/>',
    "baby": '<path d="M8.6 9.6h6.8v8.2a2.6 2.6 0 0 1-2.6 2.6h-1.6a2.6 2.6 0 0 1-2.6-2.6z"/><path d="M10 9.6V6.4h4v3.2"/><path d="M11 6.4c0-1.6 2-1.6 2 0"/><path d="M9.4 13.6h2"/><path d="M9.4 16.4h2"/>',
}

ARROW = ('<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" '
         'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         '<path d="M9 5l7 7-7 7"/></svg>')

STATUS_BADGE = {
    "pending": ("badge-pending", "링크 준비중"),
    "active": None,
    "sold_out": ("badge-soldout", "품절"),
    "expired": ("badge-expired", "판매 종료"),
}


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def won(n):
    return f"{int(n):,}원" if isinstance(n, (int, float)) else ""


def search_blob(p, col):
    parts = [p.get("title"), p.get("title_short"), p.get("why_line"), p.get("sub_category"),
             col.get("name") if col else "", " ".join(p.get("tags") or []),
             " ".join(p.get("specs") or []), p.get("coupang_search")]
    return re.sub(r"\s+", " ", " ".join(x for x in parts if x)).strip().lower()


def search_hint(p):
    kw = (p.get("coupang_search") or "").strip()
    return "쿠팡 홈으로 이동 → 검색창에 '" + kw + "'" if kw else "쿠팡 홈으로 이동"


def card_html(p, col, idx):
    color = (col or {}).get("color", "#123B34")
    sub = p.get("sub_category") or ""
    label = f"{(col or {}).get('name', '')}{' · ' + sub if sub else ''}"
    status = p.get("link_status", "pending")
    fallback = p.get("fallback_link") or ""
    href = p.get("link") if (status in ("active", "sold_out") and p.get("link")) else fallback
    badge = STATUS_BADGE.get(status, STATUS_BADGE["pending"])
    if badge:
        badge_html = (f'<span class="badge {badge[0]}" data-role="status">{esc(badge[1])}</span>')
    else:
        badge_html = '<span class="badge" data-role="status" hidden></span>'

    hint = search_hint(p)
    if status == "active":
        note = "쿠팡 상품 페이지로 이동 (새 창)"
        btn_label = "쿠팡에서 보기"
    elif status == "sold_out":
        note = "품절 · 판매처에서 확인"
        btn_label = "판매처 확인"
    elif status == "expired":
        note = "판매 종료 · " + hint
        btn_label = "쿠팡에서 찾기"
    else:
        note = "링크 준비중 · " + hint
        btn_label = "쿠팡에서 찾기"

    specs = "".join(f"<li>{esc(s)}</li>" for s in (p.get("specs") or []))
    caution = f'<p class="caution">{esc(p["caution"])}</p>' if p.get("caution") else ""
    price_disp = p.get("price_display") or (won(p.get("price")) or "가격 확인 필요")
    checked = p.get("price_checked_at") or ""
    price_small = f'{esc(p.get("price_note") or "조회 시점 기준")}{" · " + esc(checked) if checked else ""}'
    kw = (p.get("coupang_search") or "").strip()
    if kw:
        srch = (f'<p class="srch"><span class="srch-label">검색어</span><span class="srch-word">{esc(kw)}</span>'
                f'<button class="srch-copy" type="button" data-copy="{esc(kw)}" aria-label="{esc(p.get("title"))} 쿠팡 검색어 복사">복사</button></p>')
    else:
        srch = '<p class="srch" hidden><span class="srch-label">검색어</span><span class="srch-word"></span></p>'

    return f"""        <article class="card" id="{esc(p['product_id'])}" data-id="{esc(p['product_id'])}" data-collection="{esc(p['collection'])}"
          data-price="{esc(p.get('price') if p.get('price') is not None else '')}" data-fee="{esc(p.get('estimated_fee_krw') or 0)}"
          data-priority="{idx}" data-status="{esc(status)}" data-search="{esc(search_blob(p, col))}"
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
          </div>
        </article>"""


def tabs_html(data, counts):
    out = []
    used = [c for c in data["collections"] if counts.get(c["id"], 0) > 0]
    total = sum(counts.values())
    out.append(f'<button class="tab" type="button" data-collection="all" aria-pressed="true">전체 <span class="n" data-count="all">{total}</span></button>')
    for c in used:
        out.append(f'<button class="tab" type="button" data-collection="{esc(c["id"])}" aria-pressed="false">{esc(c["name"])} <span class="n" data-count="{esc(c["id"])}">{counts[c["id"]]}</span></button>')
    return "\n".join("        " + line for line in out)


def stats_html(data, counts):
    total = sum(counts.values())
    used = sum(1 for v in counts.values() if v > 0)
    window = data["site"].get("price_check_window_short")
    if not window:
        window = data["site"].get("price_check_window", "").replace("2026-", "").replace(" ~ ", "~").replace("12-", "")
    rows = [
        ("상품", f"<b>{total}</b>종"),
        ("컬렉션", f"<b>{used}</b>개"),
        ("가격 확인", f"<b>{esc(window)}</b>"),
        ("갱신", "<b>매주 금요일</b>"),
    ]
    return "\n".join(f'      <div class="stat"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in rows)


AVAILABILITY = {
    "active": "https://schema.org/InStock",
    "pending": "https://schema.org/InStock",
    "sold_out": "https://schema.org/OutOfStock",
    "expired": "https://schema.org/Discontinued",
}


def offer_url(p, site):
    status = p.get("link_status", "pending")
    if status in ("active", "sold_out") and p.get("link"):
        return p["link"]
    return site.get("base_url", "") + "#" + p["product_id"]


def jsonld(data, counts):
    cols = {c["id"]: c for c in data["collections"]}
    site = data["site"]
    items = []
    for i, p in enumerate(data["products"], start=1):
        col = cols.get(p["collection"], {})
        desc = " · ".join(p.get("specs") or []) or (p.get("why_line") or "")
        status = p.get("link_status", "pending")
        node = {
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Product",
                "name": p.get("title"),
                "description": desc,
                "category": f"{col.get('ko_full', '')} > {p.get('sub_category', '')}".strip(" >"),
                "sku": p.get("product_id"),
            },
        }
        if p.get("brand"):
            node["item"]["brand"] = {"@type": "Brand", "name": p["brand"]}
        offer = {
            "@type": "Offer",
            "price": p.get("price"),
            "priceCurrency": "KRW",
            "priceValidUntil": site.get("price_valid_until") or "2026-12-25",
            "availability": AVAILABILITY.get(status, "https://schema.org/InStock"),
            "url": offer_url(p, site),
            "itemCondition": "https://schema.org/NewCondition",
        }
        node["item"]["offers"] = offer
        items.append(node)
    doc = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": site.get("seo_title") or "장바구니 — 큐레이션 허브",
        "description": site.get("seo_description") or "",
        "numberOfItems": len(items),
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "url": site.get("base_url", ""),
        "itemListElement": items,
    }
    return json.dumps(doc, ensure_ascii=False, indent=2)


def replace_block(text, name, body):
    start = f"<!-- {name}:start"
    end = f"<!-- {name}:end -->"
    s = text.index(start)
    line_start = text.rfind("\n", 0, s) + 1
    indent = text[line_start:s]
    s_end = text.index("-->", s) + 3
    e = text.index(end)
    return text[:s_end] + "\n" + body + "\n" + indent + text[e:]


def replace_jsonld(text, body):
    pat = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
    return pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(3), text, count=1)


def colfoot_html(data, counts):
    out = ['<span class="foot-coll-label">컬렉션</span>']
    for c in data["collections"]:
        if counts.get(c["id"], 0) > 0:
            out.append(f'<a href="c/{esc(c["id"])}/">{esc(c["name"])} {counts[c["id"]]}</a>')
    return "\n".join("        " + line for line in out)


# ---------- F5 — '이번 주 먼저 볼 3종' 띠 ----------
PICK_EXCLUDED_COLLECTIONS = ("health",)  # 건강기능식품·효능 표기 제한 컬렉션은 선정 제외


def pick3_items(data):
    """이번 주 먼저 볼 3종을 고른다.
    ① site.weekly_picks.items 가 3개(중복 0·실재)이면 그 순서대로.
    ② 없으면 자동: active 직링크 + 건강 컬렉션 제외 → 가격 내림차순(같으면 수수료) 상위 3.
    """
    by_id = {p["product_id"]: p for p in data["products"]}
    wp = (data.get("site") or {}).get("weekly_picks") or {}
    ids = list(wp.get("items") or [])
    if len(ids) == 3 and len(set(ids)) == 3 and all(i in by_id for i in ids):
        return [by_id[i] for i in ids], wp
    pool = [p for p in data["products"]
            if p.get("link_status") == "active" and p.get("collection") not in PICK_EXCLUDED_COLLECTIONS]
    pool.sort(key=lambda p: (p.get("price") or 0, p.get("estimated_fee_krw") or 0), reverse=True)
    return pool[:3], wp


def pick3_html(data, cols):
    picks, wp = pick3_items(data)
    title = wp.get("title") or "이번 주 먼저 볼 3종"
    reason = wp.get("reason") or "직링크가 연결된 고단가 3종 — 카드를 눌러 바로 확인"
    rule = wp.get("rule") or "active 직링크 우선 · 가격·건당 수수료 상위 · 건강기능식품(건강 컬렉션) 제외"
    items = []
    for rank, p in enumerate(picks, start=1):
        col = cols.get(p.get("collection"), {})
        color = col.get("color", "#123B34")
        sub = p.get("sub_category") or ""
        label = f"{col.get('name', '')}{' · ' + sub if sub else ''}"
        name = p.get("title_short") or p.get("title") or ""
        price_disp = p.get("price_display") or (won(p.get("price")) or "가격 확인 필요")
        status = p.get("link_status", "pending")
        href = p["link"] if (status in ("active", "sold_out") and p.get("link")) else (p.get("fallback_link") or "")
        buy_label = {"active": "쿠팡에서 보기", "sold_out": "판매처 확인"}.get(status, "쿠팡에서 찾기")
        items.append(f'''      <li class="pick3-item" style="--c:{esc(color)}">
        <a class="pick3-chip" href="#{esc(p['product_id'])}" data-pick="{esc(p['product_id'])}">
          <span class="pick3-top"><span class="pick3-rank" aria-hidden="true">{rank}</span><span class="pick3-label">{esc(label)}</span></span>
          <span class="pick3-name">{esc(name)}</span>
          <span class="pick3-row"><span class="pick3-price">{esc(price_disp)}</span><span class="pick3-go" aria-hidden="true">카드 보기{ARROW}</span></span>
        </a>
        <a class="pick3-buy" href="{esc(href)}" target="_blank" rel="sponsored nofollow noopener" data-status="{esc(status)}" aria-label="{esc(p.get('title'))} — {esc(buy_label)} (새 창)">{buy_label}</a>
      </li>''')
    return (f'''    <div class="pick3-head">
      <h2 id="pick3-title">{esc(title)}</h2>
      <p class="pick3-reason">{esc(reason)}</p>
    </div>
    <ol class="pick3-list">
{chr(10).join(items)}
    </ol>
    <p class="pick3-foot">선정 기준: {esc(rule)} · 매주 월요일 오전 갱신. 이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>''')


def build(data):
    cols = {c["id"]: c for c in data["collections"]}
    counts = {}
    for p in data["products"]:
        counts[p["collection"]] = counts.get(p["collection"], 0) + 1
    cards = "\n".join(card_html(p, cols.get(p["collection"]), i) for i, p in enumerate(data["products"]))
    html_out = open(INDEX, encoding="utf-8").read()
    html_out = replace_block(html_out, "tabs", tabs_html(data, counts))
    html_out = replace_block(html_out, "stats", stats_html(data, counts))
    html_out = replace_block(html_out, "cards", cards)
    if "<!-- colfoot:start" in html_out:
        html_out = replace_block(html_out, "colfoot", colfoot_html(data, counts))
    if "<!-- pick3:start" in html_out:
        html_out = replace_block(html_out, "pick3", pick3_html(data, cols))
    html_out = replace_jsonld(html_out, jsonld(data, counts))
    return html_out, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    data = json.load(open(DATA, encoding="utf-8"))
    new_html, counts = build(data)
    cur = open(INDEX, encoding="utf-8").read()

    if args.check:
        if new_html.strip() != cur.strip():
            print("DRIFT: index.html 정적 구간이 data/products.json 과 다릅니다. build/build_static.py 를 실행하세요.")
            sys.exit(1)
        print(f"OK: index.html == data/products.json (상품 {sum(counts.values())}건 · 컬렉션 {len(counts)}개)")
        return

    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(new_html)
    print(f"index.html 갱신 완료 · 상품 {sum(counts.values())}건 · 컬렉션 {len(counts)}개 {dict(counts)}")


if __name__ == "__main__":
    main()
