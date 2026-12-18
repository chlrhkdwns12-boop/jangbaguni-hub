"""링크 치환 시나리오 검증 — JSON만 고쳤을 때 화면이 즉시 따라오는지 확인한다.

  python3 build/test_link_swap.py

사이트 사본에서 pending 상품(table-0003)을 active 로 바꾸고(더미 링크), 브라우저에서
① 버튼 href 가 바뀌는지 ② '링크 준비중' 배지가 사라지는지 ③ 안내 문구가 바뀌는지 확인한다.
"""
import http.server
import json
import os
import shutil
import socketserver
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_static  # noqa: E402  (사이트 경로 해석 공유)
SRC = build_static.SITE
ROOT = SRC if os.path.basename(SRC) != "site" else os.path.dirname(SRC)
TMP = os.path.join(ROOT, "verify_link_swap")
PORT = 8791
NEW_LINK = "https://link.coupang.com/a/TESTLINK01"
TARGET = "table-0003"  # 라이브 정본 기준 pending 상품


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=TMP, **kw)

    def log_message(self, *a):
        pass


def main():
    from playwright.sync_api import sync_playwright

    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(SRC, TMP)

    path = os.path.join(TMP, "data", "products.json")
    data = json.load(open(path, encoding="utf-8"))
    for p in data["products"]:
        if p["product_id"] == TARGET:
            p["link"] = NEW_LINK
            p["link_status"] = "active"
            p["link_issued_by"] = "A팀(테스트)"
            p["link_issued_at"] = "2026-12-19T10:00:00+09:00"
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)

    ok = True
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="networkidle")
        pg.wait_for_timeout(300)
        card = pg.locator(f'#grid .card[data-id="{TARGET}"]')
        href = card.locator(".btn").get_attribute("href")
        badge_hidden = card.locator('[data-role="status"]').get_attribute("hidden")
        note = card.locator(".linknote").inner_text()
        status = card.get_attribute("data-status")
        note_all = pg.locator("#result-note").inner_text()

        checks = [
            ("active 상품 링크 반영", href == NEW_LINK, href),
            ("'링크 준비중' 배지 숨김", badge_hidden is not None, str(badge_hidden)),
            ("카드 상태 active", status == "active", status),
            ("안내 문구 교체", "쿠팡 상품 페이지로 이동" in note, note),
            ("요약 '링크 준비중 24개'", "링크 준비중 24개" in note_all, note_all),
        ]
        for name, passed, detail in checks:
            print(("PASS  " if passed else "FAIL  ") + name + f"  [{detail}]")
            ok = ok and passed
        b.close()
    httpd.shutdown()
    shutil.rmtree(TMP)
    print("\n종합:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
