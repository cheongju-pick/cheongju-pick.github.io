#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IndexNow 제출 스크립트 — sitemap.xml의 모든 URL을 api.indexnow.org/IndexNow 로 보낸다.

- 루트에 있는 32자 hex 키 파일({key}.txt)을 찾아 key·keyLocation 으로 사용한다.
- 사용: python3 scripts/indexnow.py            (실제 제출)
        python3 scripts/indexnow.py --dry-run  (보낼 내용만 확인)
- 성공 기준: HTTP 200(제출 완료) 또는 202(키 검증 대기 접수)
"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "cheongju-pick.github.io"
SITE = "https://" + HOST
ENDPOINT = "https://api.indexnow.org/IndexNow"


def find_key():
    keys = [p for p in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem)]
    if len(keys) != 1:
        raise SystemExit(f"루트에서 32자 hex 키 파일을 1개 찾지 못했습니다: {[p.name for p in keys]}")
    key = keys[0].read_text(encoding="utf-8").strip()
    if key != keys[0].stem:
        raise SystemExit(f"키 파일 내용이 파일명과 다릅니다: {keys[0].name}")
    return key


def sitemap_urls():
    xml = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    return [u.strip() for u in urls if u.strip().startswith(SITE + "/")]


def main():
    dry = "--dry-run" in sys.argv
    key = find_key()
    urls = sitemap_urls()
    payload = {
        "host": HOST,
        "key": key,
        "keyLocation": f"{SITE}/{key}.txt",
        "urlList": urls,
    }
    print(f"IndexNow 대상 {len(urls)}개 URL · keyLocation {payload['keyLocation']}")
    if dry:
        print(json.dumps(payload, ensure_ascii=False)[:500])
        return
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        ENDPOINT, data=data, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            code = res.status
            body = res.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code = e.code
        body = e.read().decode("utf-8", "replace")
    print(f"HTTP {code} · {body[:300]}")
    if code in (200, 202):
        print("OK · IndexNow 접수 완료")
        return
    raise SystemExit(1)


if __name__ == "__main__":
    main()
