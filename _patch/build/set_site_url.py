#!/usr/bin/env python3
"""
사이트 주소(플레이스홀더)를 한 번에 교체한다.

  python3 build/set_site_url.py --url https://myorg.github.io/coupang-partners-hub/

교체 대상: index.html · notice/index.html · sitemap.xml · robots.txt · data/products.json(site.base_url)
  - canonical / og:url / og:image / twitter:image / JSON-LD url / sitemap loc / robots Sitemap
  - 끝에 슬래시(/)가 없으면 붙인다.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_static  # noqa: E402  (사이트 경로 해석 공유)
SITE = build_static.SITE
ROOT = SITE if os.path.basename(SITE) != "site" else os.path.dirname(SITE)
FILES = ["index.html", "notice/index.html", "sitemap.xml", "robots.txt", "data/products.json"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True, help="예: https://myorg.github.io/coupang-partners-hub/")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    new = args.url.strip()
    if not new.startswith("https://"):
        print("https:// 로 시작하는 주소만 넣으세요 (GitHub Pages 는 https).")
        return 1
    if not new.endswith("/"):
        new += "/"

    data_path = os.path.join(SITE, "data", "products.json")
    data = json.load(open(data_path, encoding="utf-8"))
    old = data["site"]["base_url"]
    if old == new:
        print("이미 같은 주소입니다:", new)
        return 0

    changed = {}
    for rel in FILES:
        path = os.path.join(SITE, rel)
        text = open(path, encoding="utf-8").read()
        n = text.count(old)
        if rel == "data/products.json":
            data["site"]["base_url"] = new
            if not args.dry_run:
                json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            changed[rel] = 1
            continue
        if n and not args.dry_run:
            open(path, "w", encoding="utf-8").write(text.replace(old, new))
        changed[rel] = n

    print(("(dry-run) " if args.dry_run else "") + f"{old} → {new}")
    for rel, n in changed.items():
        print(f"  {rel}: {n}곳")

    # 반영 확인: 이전 주소가 남아 있으면 실패, 'USERNAME' 플레이스홀더가 남아 있으면 경고
    stale = [rel for rel in FILES if not args.dry_run and old in open(os.path.join(SITE, rel), encoding="utf-8").read()]
    if stale:
        print("교체되지 않은 파일:", ", ".join(stale))
        return 1
    if "USERNAME" in new:
        print("주의: 주소에 아직 USERNAME 플레이스홀더가 들어 있습니다. 저장소 주소로 다시 실행하세요.")
    print("교체 완료 · 남은 플레이스홀더 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main())
