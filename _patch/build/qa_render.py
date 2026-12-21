#!/usr/bin/env python3
"""
로컬 HTTP 서버 + Playwright 실제 렌더 검수 (데스크톱 1440×900 · 모바일 390×844)

  LD_LIBRARY_PATH=work/.browserlibs/root/usr/lib/x86_64-linux-gnu python3 build/qa_render.py

검사 항목
  1) 콘솔 에러 0 · 페이지 예외 0 · 실패한 요청 0
  2) 카드 8개 렌더 · 컬렉션 필터 · 가격대 필터 · 검색 · 정렬 · 빈 결과 상태
  3) 상·하단 대가성 고지가 실제 DOM 텍스트로 존재
  4) 모바일 1열 · 가로 스크롤 0 (네이버 수집 반려 사유)
  5) 모든 상품 링크 https + rel="sponsored nofollow noopener" + target=_blank
  6) 정적 HTML과 data/products.json 의 링크 일치 (JS 실행 후)

미리보기 캡처에는 검수용 한글 폰트(나눔고딕)를 /__fonts/ 경로로 주입한다.
배포본은 웹폰트를 쓰지 않고 시스템 폰트 스택을 그대로 쓴다(0KB).
결과: work/coupang-partners/qa_report.json · 스크린샷 site32_preview_desktop.png / site32_preview_mobile.png
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_static  # noqa: E402  (사이트 경로 해석 공유)
SITE = build_static.SITE
ROOT = SITE if os.path.basename(SITE) != "site" else os.path.dirname(SITE)
FONT_DIR = os.path.join(os.path.dirname(ROOT), ".browserlibs", "fonts")
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"

DISCLOSURE = "이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

# 검수용 폰트 주입 (배포본 CSS에는 없음)
FONT_CSS = """
/* 검수용: 시스템에 설치된 한글 폰트로 렌더 (배포본 CSS 아님) */
body, body * { font-family: "NanumGothic", "Noto Sans CJK KR", sans-serif !important; }
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=SITE, **kw)

    def translate_path(self, path):
        clean = path.split("?", 1)[0]
        if clean.startswith("/__fonts/"):
            return os.path.join(FONT_DIR, clean[len("/__fonts/"):])
        if clean == "/__og.html":
            return os.path.join(HERE, "og.html")
        return super().translate_path(path)

    def log_message(self, *args):
        pass


def main():
    from playwright.sync_api import sync_playwright

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)

    report = {"ok": True, "checks": [], "console_errors": [], "page_errors": [], "failed_requests": []}

    def check(name, passed, detail=""):
        report["checks"].append({"name": name, "ok": bool(passed), "detail": detail})
        if not passed:
            report["ok"] = False

    def preview_font(page):
        page.add_style_tag(content=FONT_CSS)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(250)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---------- 데스크톱 1440×900 ----------
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        page.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
        page.on("requestfailed", lambda r: report["failed_requests"].append(r.url))
        page.goto(BASE + "/", wait_until="networkidle")

        check("title", page.title().startswith("장바구니"), page.title())
        check("h1 한 개", page.locator("h1").count() == 1, str(page.locator("h1").count()))

        total = page.locator("#grid .card").count()
        visible = page.locator("#grid .card:not([hidden])").count()
        check("카드 32개 렌더", total == 32 and visible == 32, f"total={total} visible={visible}")

        note = page.locator("#result-note").inner_text()
        check("결과 요약 문구", "총 32개" in note and "링크 준비중 25개" in note, note)

        hrefs = page.eval_on_selector_all(
            "#grid .card .btn",
            "els => els.map(e => [e.getAttribute('href'), e.getAttribute('rel'), e.getAttribute('target'), e.closest('.card').dataset.status])")
        bad = [h for h in hrefs if not (h[0] or "").startswith("https://")
               or h[1] != "sponsored nofollow noopener" or h[2] != "_blank"]
        check("상품 링크 속성(https·sponsored·새 창)", not bad, json.dumps(bad, ensure_ascii=False))

        active_links = {h[0] for h in hrefs if h[3] == "active"}
        pending_links = {h[0] for h in hrefs if h[3] == "pending"}
        check("active 7 직링크 · pending 25 예비 홈 링크",
              len(active_links) == 7 and pending_links == {"https://link.coupang.com/a/jy1yV9NbOu"}
              and not (active_links & pending_links),
              f"active={len(active_links)} pending={len(pending_links)}")

        anchors = page.eval_on_selector_all("#grid .card", "els => els.map(e => e.id)")
        check("카드 앵커 id = product_id (32개, 고유)", len(anchors) == 32 and len(set(anchors)) == 32, str(len(set(anchors))))

        # ---------- F5 — '이번 주 먼저 볼 3종' 띠 ----------
        f5 = json.load(open(os.path.join(SITE, "data", "products.json"), encoding="utf-8"))
        f5_wp = f5["site"]["weekly_picks"]
        f5_ids = f5_wp["items"]
        f5_by = {p["product_id"]: p for p in f5["products"]}
        pick = page.locator(".pick3")
        check("F5 띠 노출 — 제목·이유 문구",
              pick.count() == 1 and pick.locator("#pick3-title").inner_text().strip() == "이번 주 먼저 볼 3종"
              and f5_wp["reason"] in pick.inner_text(),
              pick.locator(".pick3-head").inner_text().replace("\n", " ")[:80])
        pick_box = pick.bounding_box() or {}
        cat_box = page.locator("#catalog-title").bounding_box() or {}
        check("F5 띠가 히어로 바로 아래·첫 화면(1440×900) 안",
              pick_box.get("y", 9e9) < cat_box.get("y", 0) and pick_box.get("y", 9e9) + 40 < 900,
              f"y={pick_box.get('y')} catalogY={cat_box.get('y')}")
        chips = page.eval_on_selector_all(
            ".pick3 .pick3-chip",
            "els => els.map(e => [e.getAttribute('href'), e.dataset.pick, e.querySelector('.pick3-name').textContent, e.querySelector('.pick3-price').textContent])")
        check("F5 칩 3개 — href=#product_id·이름·가격 일치",
              len(chips) == 3 and [c[0] for c in chips] == ["#" + i for i in f5_ids]
              and [c[1] for c in chips] == f5_ids
              and [c[2] for c in chips] == [f5_by[i]["title_short"] for i in f5_ids]
              and [c[3] for c in chips] == [f5_by[i]["price_display"] for i in f5_ids],
              json.dumps(chips, ensure_ascii=False)[:160])
        buys = page.eval_on_selector_all(
            ".pick3 .pick3-buy",
            "els => els.map(e => [e.getAttribute('href'), e.getAttribute('rel'), e.getAttribute('target')])")
        check("F5 직링크 3개 = active link · sponsored·새 창",
              len(buys) == 3 and [b[0] for b in buys] == [f5_by[i]["link"] for i in f5_ids]
              and all(b[1] == "sponsored nofollow noopener" and b[2] == "_blank" for b in buys),
              json.dumps(buys, ensure_ascii=False)[:160])
        # 칩 클릭 → #product_id 앵커로 이동, 상단 고정 바(고지+헤더+탭)에 제목이 가리지 않음
        page.click('.pick3-chip[data-pick="table-0106"]')
        page.wait_for_timeout(800)
        tb = page.evaluate("() => document.querySelector('.topbar').getBoundingClientRect().bottom")
        cb = page.evaluate("() => { const r = document.getElementById('table-0106').getBoundingClientRect(); return {top: r.top, bottom: r.bottom}; }")
        check("F5 칩 클릭 → #table-0106 앵커 이동 · 카드가 상단 바에 가리지 않음",
              page.url.endswith("#table-0106") and cb["top"] >= tb - 1 and cb["top"] < 900,
              f"hash={page.url.split('#')[-1]} cardTop={cb['top']:.0f} topbarBottom={tb:.0f}")
        check("F5 앵커 착지 카드 :target 강조",
              page.evaluate("() => document.getElementById('table-0106').matches(':target')"))
        # 필터에 가려진 카드여도 칩을 누르면 필터를 풀고 그 카드로 이동
        page.fill("#q", "가습기")
        page.wait_for_timeout(150)
        hidden_before = page.evaluate("() => document.getElementById('appliance-0108').hidden")
        page.click('.pick3-chip[data-pick="appliance-0108"]')
        page.wait_for_timeout(800)
        shown_after = page.locator("#grid .card:not([hidden])").count()
        check("F5 필터 중 칩 클릭 → 필터 해제 후 카드로 이동",
              bool(hidden_before) and shown_after == 32
              and page.evaluate("() => !document.getElementById('appliance-0108').hidden"),
              f"hiddenBefore={hidden_before} shownAfter={shown_after}")
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(150)

        body_text = page.locator("body").inner_text()
        check("상단 대가성 고지", "쿠팡 파트너스 활동" in page.locator(".disclosure-bar").inner_text())
        check("하단 고정 고지", "쿠팡 파트너스 활동" in page.locator(".disclosure-bottom").inner_text())
        check("푸터 전문 고지", DISCLOSURE in body_text)
        check("가격 조회 시점 표기", body_text.count("조회 시점 기준") >= 32, str(body_text.count("조회 시점 기준")))

        page.click('.tab[data-collection="living"]')
        page.wait_for_timeout(150)
        check("살림 필터 = 3개", page.locator("#grid .card:not([hidden])").count() == 3,
              str(page.locator("#grid .card:not([hidden])").count()))
        check("살림 필터 URL", "c=living" in page.url, page.url)
        page.click('.tab[data-collection="all"]')
        page.wait_for_timeout(120)

        # 컬렉션 11개 탭을 모두 눌러 카드 수가 데이터와 일치하는지 전수 확인
        data_json = json.load(open(os.path.join(SITE, "data", "products.json"), encoding="utf-8"))
        expect_counts = {}
        for prod in data_json["products"]:
            expect_counts[prod["collection"]] = expect_counts.get(prod["collection"], 0) + 1
        tab_ids = page.eval_on_selector_all("#tabs .tab", "els => els.map(e => e.dataset.collection)")
        expect_tabs = ["all"] + [c["id"] for c in data_json["collections"] if expect_counts.get(c["id"])]
        check("탭 구성 = 전체 + 컬렉션 11개", tab_ids == expect_tabs, f"{len(tab_ids)}개 {tab_ids}")
        tab_bad = []
        for cid, n in expect_counts.items():
            page.click(f'.tab[data-collection="{cid}"]')
            page.wait_for_timeout(90)
            got = page.locator("#grid .card:not([hidden])").count()
            if got != n:
                tab_bad.append((cid, n, got))
        check("컬렉션 탭별 카드 수 = 데이터", not tab_bad, json.dumps(tab_bad, ensure_ascii=False))
        page.click('.tab[data-collection="all"]')
        page.wait_for_timeout(120)

        page.click('.chip[data-band="high"]')
        page.wait_for_timeout(150)
        high = page.eval_on_selector_all("#grid .card:not([hidden])", "els => els.map(e => Number(e.dataset.price))")
        check("10만 원 이상 필터", all(v >= 100000 for v in high) and len(high) == 5, f"{len(high)}개")
        page.click('.chip[data-band="all"]')
        page.wait_for_timeout(120)

        page.click('.chip[data-band="low"]')
        page.wait_for_timeout(150)
        low = page.eval_on_selector_all("#grid .card:not([hidden])", "els => els.map(e => Number(e.dataset.price))")
        check("2만 원 이하 필터", all(v <= 20000 for v in low) and len(low) == 11, f"{len(low)}개")
        page.click('.chip[data-band="all"]')
        page.wait_for_timeout(120)

        page.fill("#q", "가습기")
        page.wait_for_timeout(150)
        found = page.locator("#grid .card:not([hidden])").count()
        check("검색 '가습기' = 1개", found == 1, str(found))
        page.fill("#q", "참치")
        page.wait_for_timeout(150)
        found2 = page.locator("#grid .card:not([hidden])").count()
        check("검색 '참치' = 1개", found2 == 1, str(found2))
        page.fill("#q", "")
        page.wait_for_timeout(120)

        page.select_option("#sort", "price-asc")
        page.wait_for_timeout(200)
        prices = page.eval_on_selector_all("#grid .card:not([hidden])", "els => els.map(e => Number(e.dataset.price))")
        check("가격 낮은 순 정렬", prices == sorted(prices), str(prices))
        page.select_option("#sort", "fee")
        page.wait_for_timeout(200)
        fees = page.eval_on_selector_all("#grid .card:not([hidden])", "els => els.map(e => Number(e.dataset.fee))")
        check("수익 기여 순 정렬", fees == sorted(fees, reverse=True), str(fees))
        page.select_option("#sort", "default")
        page.wait_for_timeout(150)

        page.fill("#q", "존재하지않는상품zzz")
        page.wait_for_timeout(150)
        check("빈 결과 안내", page.locator("#empty").is_visible())
        page.fill("#q", "")
        page.wait_for_timeout(150)

        data = json.load(open(os.path.join(SITE, "data", "products.json"), encoding="utf-8"))
        dom_links = page.evaluate(
            "() => [...document.querySelectorAll('#grid .card')].map(c => [c.dataset.id, c.querySelector('.btn').href])")
        dom_map = dict(dom_links)
        mismatch = []
        for prod in data["products"]:
            want = prod.get("link") if (prod.get("link_status") in ("active", "sold_out") and prod.get("link")) \
                else prod.get("fallback_link")
            got = dom_map.get(prod["product_id"], "")
            if want and got != want:
                mismatch.append({"id": prod["product_id"], "want": want, "got": got})
        check("JSON↔DOM 링크 일치", not mismatch, json.dumps(mismatch, ensure_ascii=False))

        page.goto(BASE + "/notice/", wait_until="networkidle")
        check("고지 페이지 h1", "대가성 고지" in page.locator("h1").inner_text())
        check("고지 페이지 수수료 문구", DISCLOSURE in page.locator("body").inner_text())

        # ---------- 컬렉션 정적 페이지 11개 (SEO P0) ----------
        data_json = json.load(open(os.path.join(SITE, "data", "products.json"), encoding="utf-8"))
        expect_counts = {}
        for prod in data_json["products"]:
            expect_counts[prod["collection"]] = expect_counts.get(prod["collection"], 0) + 1
        col_bad = []
        for cid, n in expect_counts.items():
            page.goto(f"{BASE}/c/{cid}/", wait_until="networkidle")
            cards = page.locator(".grid .card").count()
            h1n = page.locator("h1").count()
            title = page.title()
            if cards != n or h1n != 1 or "장바구니" in title[:0] or not title:
                col_bad.append((cid, n, cards, h1n, title[:40]))
            if DISCLOSURE not in page.locator("body").inner_text():
                col_bad.append((cid, "고지 누락"))
            cur = page.evaluate("() => document.querySelector('.tab[aria-current=\"page\"]')?.textContent.trim() || ''")
            if not cur:
                col_bad.append((cid, "현재 탭 표시 없음"))
        check("컬렉션 페이지 11개 — 카드 수·h1·고지·현재 탭", not col_bad, json.dumps(col_bad, ensure_ascii=False))

        # 컬렉션 페이지 탭 내비게이션(링크)으로 다른 컬렉션 이동
        page.goto(f"{BASE}/c/living/", wait_until="networkidle")
        page.click('.tab[href="../table/"]')
        page.wait_for_load_state("networkidle")
        check("컬렉션 탭 링크 이동 (살림 → 식탁)", page.url.rstrip('/').endswith('/c/table'), page.url)

        # 홈 푸터 → 컬렉션 링크
        page.goto(BASE + "/", wait_until="networkidle")
        page.click('.foot-colls a[href="c/health/"]')
        page.wait_for_load_state("networkidle")
        check("홈 푸터 컬렉션 링크 (건강)", page.url.rstrip('/').endswith('/c/health'), page.url)

        # ?q= · #product_id 딥링크
        page.goto(BASE + "/?q=R585WKA", wait_until="networkidle")
        page.wait_for_timeout(200)
        qn = page.locator("#grid .card:not([hidden])").count()
        check("?q=R585WKA 딥링크 = 1개", qn == 1, str(qn))
        page.goto(BASE + "/#appliance-0005", wait_until="networkidle")
        check("#product_id 앵커 대상 존재", page.locator("#appliance-0005").count() == 1)

        mono = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True)
        mono.goto(f"{BASE}/c/appliance/", wait_until="networkidle")
        ov = mono.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check("컬렉션 페이지 모바일 가로 스크롤 0", ov <= 0, f"overflow={ov}px")
        mono.close()

        # 데스크톱 미리보기
        page.goto(BASE + "/", wait_until="networkidle")
        preview_font(page)
        # F5 검수용 스크린샷 (2배율 · 첫 화면과 띠 부분)
        shot = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        shot.goto(BASE + "/", wait_until="networkidle")
        preview_font(shot)
        shot.wait_for_timeout(200)
        shot.screenshot(path=os.path.join(ROOT, "site_f5_desktop_viewport.png"))
        shot.locator(".pick3").screenshot(path=os.path.join(ROOT, "site_f5_desktop_strip.png"))
        shot.close()
        # 미리보기에서만 하단 고정 바를 문서 끝에 붙인다(전체 페이지 캡처에서 화면 중간에 겹치는 것 방지)
        page.add_style_tag(content=".disclosure-bottom{position:static}")
        page.screenshot(path=os.path.join(ROOT, "site32_preview_desktop.png"), full_page=True)

        # ---------- 모바일 390×844 ----------
        m = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                             is_mobile=True, has_touch=True)
        m.on("console", lambda msg: report["console_errors"].append("[mobile] " + msg.text) if msg.type == "error" else None)
        m.on("pageerror", lambda e: report["page_errors"].append("[mobile] " + str(e)))
        m.goto(BASE + "/", wait_until="networkidle")
        m.wait_for_timeout(250)
        cols = m.evaluate("() => getComputedStyle(document.getElementById('grid')).gridTemplateColumns.split(' ').length")
        check("모바일 1열", cols == 1, f"columns={cols}")
        overflow = m.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check("모바일 가로 스크롤 0", overflow <= 0, f"overflow={overflow}px")
        check("모바일 카드 32개", m.locator("#grid .card").count() == 32)
        m_top = m.evaluate("() => { const r = document.querySelector('.pick3').getBoundingClientRect(); return {top: r.top, bottom: r.bottom, w: r.width}; }")
        check("모바일 F5 띠 — 3종 노출·띠 시작이 첫 화면 안·가로 넘침 없음",
              m.locator(".pick3 .pick3-item").count() == 3
              and m.locator(".pick3-chip").count() == 3
              and m.locator(".pick3-buy").count() == 3
              and m_top["w"] <= 390 and m_top["top"] < 844,
              json.dumps(m_top))
        preview_font(m)
        m.wait_for_timeout(200)
        m.screenshot(path=os.path.join(ROOT, "site_f5_mobile_viewport.png"))
        m.locator(".pick3").screenshot(path=os.path.join(ROOT, "site_f5_mobile_strip.png"))
        m.add_style_tag(content=".disclosure-bottom{position:static}")
        m.screenshot(path=os.path.join(ROOT, "site32_preview_mobile.png"), full_page=True)

        # ---------- OG 이미지 1200×630 ----------
        # 2배로 그린 뒤 1200×630으로 줄여 한글 획을 매끄럽게 만든다(PIL 있으면).
        og = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=2)
        og.goto(BASE + "/__og.html", wait_until="load")
        preview_font(og)
        og.wait_for_timeout(400)
        os.makedirs(os.path.join(SITE, "assets"), exist_ok=True)
        og_path = os.path.join(SITE, "assets", "og-cover.png")
        raw_path = os.path.join(ROOT, "tmp", "og-cover@2x.png")
        os.makedirs(os.path.join(ROOT, "tmp"), exist_ok=True)
        og.screenshot(path=raw_path)
        try:
            from PIL import Image  # 검수 환경에만 있는 선택 의존성
            im = Image.open(raw_path).convert("RGB")
            im = im.resize((1200, 630), Image.LANCZOS)
            im.save(og_path, optimize=True)
        except Exception:  # noqa: BLE001  (PIL 없으면 원본 유지)
            os.replace(raw_path, og_path)
        check("OG 이미지 생성", os.path.exists(og_path))
        try:
            from PIL import Image  # noqa: E402
            w, h = Image.open(og_path).size
        except Exception:  # noqa: BLE001
            w, h = 0, 0
        check("OG 이미지 1200×630 · 300KB 이하",
              (w, h) == (1200, 630) and os.path.getsize(og_path) <= 300 * 1024,
              f"{w}×{h} · {os.path.getsize(og_path) / 1024:.1f}KB")

        browser.close()

    httpd.shutdown()

    report["weight"] = {
        "index.html": os.path.getsize(os.path.join(SITE, "index.html")),
        "styles.css": os.path.getsize(os.path.join(SITE, "styles.css")),
        "app.js": os.path.getsize(os.path.join(SITE, "app.js")),
        "page_total": sum(os.path.getsize(os.path.join(SITE, f))
                          for f in ("index.html", "styles.css", "app.js", "data/products.json")),
        "collection_avg": round(sum(os.path.getsize(os.path.join(SITE, "c", d, "index.html"))
                                    for d in os.listdir(os.path.join(SITE, "c")))
                                / len(os.listdir(os.path.join(SITE, "c")))),
    }
    report["console_errors"] = [e for e in report["console_errors"] if e]
    report["failed_requests"] = [r for r in report["failed_requests"] if "favicon" not in r]

    check("콘솔 에러 0", not report["console_errors"], json.dumps(report["console_errors"], ensure_ascii=False))
    check("페이지 예외 0", not report["page_errors"], json.dumps(report["page_errors"], ensure_ascii=False))
    check("실패 요청 0", not report["failed_requests"], json.dumps(report["failed_requests"], ensure_ascii=False))
    check("페이지 무게 300KB 이하", report["weight"]["page_total"] < 300 * 1024,
          f"{report['weight']['page_total'] / 1024:.1f}KB")

    with open(os.path.join(ROOT, "qa_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    for c in report["checks"]:
        print(("PASS  " if c["ok"] else "FAIL  ") + c["name"] + (f"  [{c['detail'][:120]}]" if c["detail"] else ""))
    print("\n콘솔 에러:", report["console_errors"] or "없음")
    print("페이지 예외:", report["page_errors"] or "없음")
    print("실패 요청:", report["failed_requests"] or "없음")
    print("무게:", {k: f"{v/1024:.1f}KB" for k, v in report["weight"].items()})
    print("\n종합:", "PASS" if report["ok"] else "FAIL")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
