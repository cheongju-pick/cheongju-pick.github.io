#!/usr/bin/env python3
"""정적 검사: 데이터 형식, 중복 id, 링크 도메인, 필수 파일."""
import json, os, re, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []

CATS = ("food", "cafe", "bar", "medical", "pharmacy", "mart", "outing", "life")
REGIONS = ("sangdang", "seowon", "heungdeok", "cheongwon")
PROVINCES = ("cheongju", "seoul", "gyeonggi", "incheon", "chungbuk", "chungnam", "daejeon", "sejong",
             "gangwon", "jeonbuk", "jeonnam", "gwangju", "gyeongbuk", "daegu", "gyeongnam", "busan",
             "ulsan", "jeju")
DEAL_CATS = ("living", "food", "baby", "appliance")
BUS_GROUPS = ("express", "metro", "trunk", "branch", "circle", "call")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def load(name):
    with open(os.path.join(BASE, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


places = load("places")["items"]
outing = load("outing")["items"]
deals = load("deals")
news = load("news")
meta = load("meta")
bus = load("bus")

# ── 생활정보 장소 ─────────────────────────────
ids = set()
for p in places:
    for k in ("id", "name", "cat", "region", "addr", "lat", "lng"):
        if not p.get(k):
            errors.append(f"{p.get('name', '?')}: {k} 없음")
    if p["id"] in ids:
        errors.append(f"중복 id: {p['id']}")
    ids.add(p["id"])
    if p["cat"] not in CATS or p["cat"] == "outing":
        errors.append(f"{p['name']}: 알 수 없는 cat {p['cat']} (outing 은 outing.json)")
    if p["region"] not in REGIONS:
        errors.append(f"{p['name']}: 알 수 없는 region {p['region']}")
    if p["cat"] in ("food", "cafe", "bar") and not p.get("phone"):
        dessert = p.get("kakaoId") and any(k in (p.get("sub") or "") for k in ("아이스크림", "젤라또", "빙수", "요거트"))
        if dessert:
            warnings.append(f"{p['name']}: 전화번호 없음 (카카오맵 등록·영업 확인, 공개 번호 없음)")
        else:
            errors.append(f"{p['name']}: 식당·카페·술집은 전화번호 필요")
    if p.get("hours"):
        if set(p["hours"].keys()) != set(DAYS):
            errors.append(f"{p['name']}: 요일 키가 7개가 아님")
        for d in DAYS:
            v = (p.get("hours") or {}).get(d)
            if v is None:
                errors.append(f"{p['name']}: {d} 시간 없음")
                continue
            if v and (len(v) not in (2, 4) or not re.fullmatch(r"\d{2}:\d{2}", v[0]) or not re.fullmatch(r"\d{2}:\d{2}", v[1])):
                errors.append(f"{p['name']}: {d} 형식 오류 {v}")
            if v and len(v) >= 2 and v[0] == v[1]:
                warnings.append(f"{p['name']}: {d} 오픈과 마감이 같음")
    if p.get("map") and not p["map"].startswith("http"):
        warnings.append(f"{p['name']}: 지도 링크가 http로 시작하지 않음")
    if p.get("province"):
        errors.append(f"{p['name']}: 생활정보 장소에 province 가 있음 (outing 으로 옮기세요)")

# ── 아이랑·나들이 ─────────────────────────────
oids = set()
for p in outing:
    for k in ("id", "name", "addr"):
        if not p.get(k):
            errors.append(f"outing {p.get('name', '?')}: {k} 없음")
    if p["id"] in oids:
        errors.append(f"중복 outing id: {p['id']}")
    oids.add(p["id"])
    if p.get("cat") != "outing":
        errors.append(f"outing {p['name']}: cat 이 outing 이 아님")
    if p.get("province") not in PROVINCES:
        errors.append(f"outing {p['name']}: 알 수 없는 province {p.get('province')}")
    if not p.get("lat") or not p.get("lng"):
        warnings.append(f"outing {p['name']}: 좌표 없음")

# ── 특가 ──────────────────────────────────────
for key in ("disclosure", "priceNote", "updated", "updatedLabel", "items"):
    if not deals.get(key):
        errors.append(f"deals.{key} 없음")
for it in deals["items"]:
    if not re.match(r"^https://link\.coupang\.com/a/", it["link"]):
        errors.append(f"{it['name']}: 쿠팡 파트너스 링크 아님 {it['link']}")
    if it["price"] >= it["original"]:
        errors.append(f"{it['name']}: 할인가가 정가보다 큼")
    if it.get("cat") not in DEAL_CATS:
        errors.append(f"{it['name']}: 알 수 없는 특가 cat {it.get('cat')}")
    pct = round((1 - it["price"] / it["original"]) * 100)
    if abs(pct - it["discount"]) > 2:
        warnings.append(f"{it['name']}: 표기 할인율 {it['discount']}% vs 계산 {pct}%")

# ── 소식 ──────────────────────────────────────
for n in news["items"]:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", n.get("date", "")):
        errors.append(f"소식 날짜 형식: {n.get('title')}")
    for k in ("link", "link2"):
        if n.get(k) and not n[k].startswith("http"):
            errors.append(f"{n['title']}: {k} 형식 오류")

# ── 개발 소식 ─────────────────────────────────
dev_items = [n for n in news["items"] if n.get("dev")]
if len(dev_items) < 6:
    errors.append(f"개발 소식이 {len(dev_items)}건 (최소 6건 필요)")
for n in dev_items:
    if n["dev"] not in ("confirmed", "planned"):
        errors.append(f"개발 소식 {n.get('title')}: dev 값 오류 {n.get('dev')}")
    if n.get("cat") != "개발":
        errors.append(f"개발 소식 {n.get('title')}: cat 은 '개발'")
    tag = "[개발 확정]" if n["dev"] == "confirmed" else "[개발 예정"
    if not n.get("title", "").startswith(tag):
        errors.append(f"개발 소식 {n.get('title')}: 제목에 {tag} 표기 없음")
    if not n.get("meta"):
        errors.append(f"개발 소식 {n.get('title')}: 위치(구·동) 정보 없음")
    if not str(n.get("link", "")).startswith("http"):
        errors.append(f"개발 소식 {n.get('title')}: 출처 링크 없음")
    if len(n.get("summary", "")) < 80:
        errors.append(f"개발 소식 {n.get('title')}: 내용이 너무 짧음")

# ── 청약·분양 소식 ─────────────────────────
CY_KINDS = ("cheongyak", "lease", "upcoming")
CY_LINK_HOSTS = ("applyhome.co.kr", "apply.lh.or.kr", "cheongju.go.kr", "cjhousewell.co.kr")

news_ids = set()
for n in news["items"]:
    if n.get("id") in news_ids:
        errors.append(f"소식 중복 id: {n.get('id')}")
    news_ids.add(n.get("id"))

cy_items = [n for n in news["items"] if n.get("kind") or n.get("cat") == "청약"]
if len(cy_items) < 6:
    errors.append(f"청약·분양 소식이 {len(cy_items)}건 (최소 6건 필요)")
for n in cy_items:
    title = n.get("title", "?")
    if n.get("cat") != "청약":
        errors.append(f"청약 소식 {title}: cat 은 '청약'")
    if n.get("kind") not in CY_KINDS:
        errors.append(f"청약 소식 {title}: kind 값 오류 {n.get('kind')}")
    for k in ("region", "scale", "schedule"):
        if not n.get(k):
            errors.append(f"청약 소식 {title}: {k} 없음")
    if len(n.get("summary", "")) < 80:
        errors.append(f"청약 소식 {title}: 내용이 너무 짧음")
    link = str(n.get("link", ""))
    if not link.startswith("http"):
        errors.append(f"청약 소식 {title}: 공고 링크 없음")
    elif not any(h in link for h in CY_LINK_HOSTS):
        errors.append(f"청약 소식 {title}: 출처가 청약홈·LH·청주시가 아님 {link}")
    if n.get("kind") == "upcoming":
        chip = n.get("chip") or {}
        if not chip.get("top") or not chip.get("main"):
            errors.append(f"청약 소식 {title}: 분양 예정은 chip(top·main) 필요")
        if n.get("soon") or n.get("hot"):
            warnings.append(f"청약 소식 {title}: 분양 예정인데 임박 표시가 있음")
    else:
        if n.get("chip"):
            errors.append(f"청약 소식 {title}: 확정 일정 항목에 chip 이 있음")

# ── 별점 (카카오맵 기준) ─────────────────────
for p in places + outing:
    r = p.get("rating")
    if r is None:
        if p.get("ratingCount") is not None:
            errors.append(f"{p['name']}: 별점 없음인데 ratingCount 있음")
        continue
    if p.get("ratingSource") != "kakao":
        errors.append(f"{p['name']}: 별점 출처가 kakao 가 아님")
    if not (0 < r <= 5):
        errors.append(f"{p['name']}: 별점 범위 오류 {r}")
    if p.get("ratingCount") is None or p["ratingCount"] < 0:
        errors.append(f"{p['name']}: 후기 수 오류 {p.get('ratingCount')}")
    if not p.get("kakaoId"):
        warnings.append(f"{p['name']}: 카카오 장소 ID 없음")

# ── 주유소 최저가 (오피넷) ─────────────────────
gas_path = os.path.join(BASE, "data", "gas.json")
gas = None
if not os.path.exists(gas_path):
    errors.append("data/gas.json 없음 (scripts/fetch_gas.py 실행)")
else:
    gas = load("gas")
    for key in ("updated", "source", "products", "gus", "counts", "items"):
        if not gas.get(key):
            errors.append(f"gas.{key} 없음")
    prod_keys = {p["key"] for p in gas.get("products", [])}
    if prod_keys != {"gasoline", "diesel", "premium", "lpg"}:
        errors.append(f"gas.products 유종 키 오류: {sorted(prod_keys)}")
    gu_keys = {g["key"] for g in gas.get("gus", [])}
    if gu_keys != {"sangdang", "seowon", "heungdeok", "cheongwon"}:
        errors.append(f"gas.gus 구 키 오류: {sorted(gu_keys)}")
    gids = set()
    for g in gas.get("items", []):
        name = g.get("name", "?")
        for k in ("id", "name", "addr", "guKey", "brand"):
            if not g.get(k):
                errors.append(f"주유소 {name}: {k} 없음")
        if g.get("id") in gids:
            errors.append(f"주유소 id 중복: {g.get('id')}")
        gids.add(g.get("id"))
        if g.get("guKey") not in gu_keys:
            errors.append(f"주유소 {name}: guKey {g.get('guKey')} 오류")
        prices = g.get("prices") or {}
        if not prices:
            errors.append(f"주유소 {name}: 가격 없음")
        for pk, pv in prices.items():
            if pk not in prod_keys:
                errors.append(f"주유소 {name}: 알 수 없는 유종 {pk}")
            elif not isinstance(pv, int) or not (500 <= pv <= 4000):
                errors.append(f"주유소 {name}: {pk} 가격 이상 {pv}")
            elif pk not in (g.get("dates") or {}):
                warnings.append(f"주유소 {name}: {pk} 신고일 없음")
        lat, lng = g.get("lat"), g.get("lng")
        if not (lat and lng):
            warnings.append(f"주유소 {name}: 좌표 없음")
        elif not (36.3 <= lat <= 37.0 and 127.2 <= lng <= 127.9):
            errors.append(f"주유소 {name}: 좌표가 청주 밖({lat}, {lng})")
    if gas.get("counts", {}).get("total") != len(gas.get("items", [])):
        errors.append("gas.counts.total 과 items 수가 다름")

# ── 전기차 충전소 (카카오맵·환경공단) ──────────
ev_path = os.path.join(BASE, "data", "ev.json")
if not os.path.exists(ev_path):
    errors.append("data/ev.json 없음 (scripts/fetch_ev.py 실행)")
else:
    ev = load("ev")
    for key in ("updated", "updatedLabel", "source", "gus", "types", "counts", "items"):
        if not ev.get(key):
            errors.append(f"ev.{key} 없음")
    ev_gu_keys = {g["key"] for g in ev.get("gus", [])}
    if ev_gu_keys != {"sangdang", "seowon", "heungdeok", "cheongwon"}:
        errors.append(f"ev.gus 구 키 오류: {sorted(ev_gu_keys)}")
    type_codes = {t["code"] for t in ev.get("types", [])}
    eids = set()
    for e in ev.get("items", []):
        name = e.get("name", "?")
        for k in ("id", "name", "addr", "gu", "guKey", "lat", "lng"):
            if not e.get(k):
                errors.append(f"충전소 {name}: {k} 없음")
        if e.get("id") in eids:
            errors.append(f"충전소 id 중복: {e.get('id')}")
        eids.add(e.get("id"))
        if e.get("guKey") not in ev_gu_keys:
            errors.append(f"충전소 {name}: guKey {e.get('guKey')} 오류")
        lat, lng = e.get("lat"), e.get("lng")
        if not (lat and lng):
            errors.append(f"충전소 {name}: 좌표 없음")
        elif not (36.0 <= lat <= 37.1 and 127.1 <= lng <= 127.9):
            errors.append(f"충전소 {name}: 좌표가 청주 밖({lat}, {lng})")
        if not isinstance(e.get("n"), int) or e.get("n", 0) < 1:
            errors.append(f"충전소 {name}: 충전기 수 오류 {e.get('n')}")
        types = e.get("types") or {}
        if not types:
            errors.append(f"충전소 {name}: 충전기 타입 없음")
        if sum(types.values()) != e.get("n"):
            errors.append(f"충전소 {name}: 타입 합계와 n 이 다름")
        for code in types:
            if code not in type_codes:
                warnings.append(f"충전소 {name}: ev.types 에 없는 코드 {code}")
    cnt = ev.get("counts", {})
    if cnt.get("total") != len(ev.get("items", [])):
        errors.append("ev.counts.total 과 items 수가 다름")
    if sum((cnt.get("byGu") or {}).values()) != cnt.get("total"):
        errors.append("ev.counts.byGu 합계와 total 이 다름")
    if len(ev.get("items", [])) < 300:
        errors.append(f"충전소가 {len(ev.get('items', []))}곳 (최소 300곳 필요)")

# ── 수소충전소 (한국석유관리원 수소유통정보시스템) ──
h2_path = os.path.join(BASE, "data", "h2.json")
if not os.path.exists(h2_path):
    errors.append("data/h2.json 없음 (scripts/fetch_h2.py 실행)")
else:
    h2 = load("h2")
    for key in ("updated", "updatedLabel", "source", "gus", "counts", "lowest", "items"):
        if not h2.get(key):
            errors.append(f"h2.{key} 없음")
    h2_gu_keys = {g["key"] for g in h2.get("gus", [])}
    if h2_gu_keys != {"sangdang", "seowon", "heungdeok", "cheongwon"}:
        errors.append(f"h2.gus 구 키 오류: {sorted(h2_gu_keys)}")
    hids = set()
    for s in h2.get("items", []):
        name = s.get("name", "?")
        for k in ("id", "name", "addr", "gu", "guKey", "lat", "lng"):
            if not s.get(k):
                errors.append(f"수소충전소 {name}: {k} 없음")
        if s.get("id") in hids:
            errors.append(f"수소충전소 id 중복: {s.get('id')}")
        hids.add(s.get("id"))
        if s.get("guKey") not in h2_gu_keys:
            errors.append(f"수소충전소 {name}: guKey {s.get('guKey')} 오류")
        lat, lng = s.get("lat"), s.get("lng")
        if isinstance(lat, (int, float)) and isinstance(lng, (int, float)):
            if not (36.0 <= lat <= 37.1 and 127.1 <= lng <= 127.9):
                errors.append(f"수소충전소 {name}: 좌표가 청주 밖({lat}, {lng})")
        price = s.get("price")
        if price is None:
            warnings.append(f"수소충전소 {name}: 판매가 없음")
        elif not isinstance(price, int) or not (1000 <= price <= 20000):
            errors.append(f"수소충전소 {name}: 판매가 이상 {price}")
        if not s.get("hoursText"):
            warnings.append(f"수소충전소 {name}: 운영시간 없음")
        if not s.get("type"):
            errors.append(f"수소충전소 {name}: 유형(단독/복합) 없음")
    cnt = h2.get("counts", {})
    if cnt.get("total") != len(h2.get("items", [])):
        errors.append("h2.counts.total 과 items 수가 다름")
    if sum((cnt.get("byGu") or {}).values()) != cnt.get("total"):
        errors.append("h2.counts.byGu 합계와 total 이 다름")
    priced = [s["price"] for s in h2.get("items", []) if s.get("price")]
    lo = h2.get("lowest") or {}
    if priced and lo.get("price") != min(priced):
        errors.append("h2.lowest.price 가 실제 최저가와 다름")
    if len(h2.get("items", [])) < 5:
        errors.append(f"수소충전소가 {len(h2.get('items', []))}곳 (최소 5곳 필요)")
    elif len(h2.get("items", [])) < 8:
        warnings.append(f"수소충전소가 {len(h2.get('items', []))}곳 (2026-12 기준 8곳)")

# ── 버스 ──────────────────────────────────────
for key in ("updated", "quickLinks", "groups", "items"):
    if not bus.get(key):
        errors.append(f"bus.{key} 없음")
for l in bus.get("quickLinks", []):
    if not str(l.get("url", "")).startswith("http"):
        errors.append(f"버스 바로가기 링크 오류: {l.get('label')}")
group_keys = {g["key"] for g in bus.get("groups", [])}
for g in bus.get("groups", []):
    if g["key"] not in BUS_GROUPS:
        errors.append(f"버스 그룹 키 오류: {g['key']}")
bno = set()
for b in bus.get("items", []):
    if not b.get("no"):
        errors.append("버스 노선번호 없음")
    if b["no"] in bno:
        errors.append(f"버스 노선 중복: {b['no']}")
    bno.add(b["no"])
    if b.get("group") not in group_keys:
        errors.append(f"{b.get('no')}: 버스 group {b.get('group')} 이 groups 에 없음")
    for k in ("from", "to"):
        if not b.get(k):
            errors.append(f"{b.get('no')}: {k} 없음")
    for k in ("first", "last"):
        v = b.get(k)
        if v and not re.fullmatch(r"\d{2}:\d{2}", v):
            errors.append(f"{b.get('no')}: {k} 형식 오류 {v}")
    rev = b.get("reverse")
    if rev:
        for k in ("first", "last"):
            v = rev.get(k)
            if v and not re.fullmatch(r"\d{2}:\d{2}", v):
                errors.append(f"{b.get('no')}: reverse.{k} 형식 오류 {v}")
    if not b.get("links") or not str(b["links"].get("bis", "")).startswith("http"):
        errors.append(f"{b.get('no')}: 실시간 조회 링크 없음")

# 읍면 콜버스는 전화 호출번호가 있어야 한다
if not bus.get("callPhone"):
    errors.append("bus.callPhone (콜버스 콜센터 번호) 없음")
for b in bus.get("items", []):
    if b.get("group") == "call":
        ph = b.get("phone") or bus.get("callPhone")
        if not ph:
            errors.append(f"콜버스 {b.get('no')}: 전화번호 없음")
        elif not re.fullmatch(r"\d{3,4}-\d{3,4}-?\d{0,4}", str(ph)):
            warnings.append(f"콜버스 {b.get('no')}: 전화번호 형식 확인 {ph}")

# ── 길찾기 링크 (카카오맵 · 네이버지도 · 티맵) ─────
from urllib.parse import quote


def navi_urls(p):
    """js/app.js 의 naviLinks() 와 같은 규칙으로 링크를 만든다."""
    name = quote(p["name"], safe="")
    lat, lng = p["lat"], p["lng"]
    return {
        "kakao": f"https://map.kakao.com/link/to/{name},{lat},{lng}",
        "naver": f"https://m.map.naver.com/appLink.naver?elng={lng}&elat={lat}&eText={name}&menu=route&routeType=1&pathType=0&appMenu=route&app=Y&appmarket=N",
        "naver_pc": f"https://map.naver.com/index.nhn?elng={lng}&elat={lat}&etext={name}&menu=route&pathType=1",
        "tmap": f"tmap://route?goalname={name}&goalx={lng}&goaly={lat}",
    }


for p in places + outing:
    if not isinstance(p.get("lat"), (int, float)) or not isinstance(p.get("lng"), (int, float)):
        errors.append(f"{p.get('name', '?')}: 길찾기용 좌표 없음")
        continue
    if not (33.0 <= p["lat"] <= 39.0 and 124.0 <= p["lng"] <= 132.0):
        errors.append(f"{p['name']}: 좌표가 한국 범위 밖 ({p['lat']}, {p['lng']})")
    urls = navi_urls(p)
    if not urls["kakao"].startswith("https://map.kakao.com/link/to/") or " " in urls["kakao"]:
        errors.append(f"{p['name']}: 카카오맵 링크 형식 오류")
    if "m.map.naver.com/appLink.naver?" not in urls["naver"] or " " in urls["naver"]:
        errors.append(f"{p['name']}: 네이버지도 모바일 링크 형식 오류")
    if "map.naver.com/index.nhn?" not in urls["naver_pc"] or " " in urls["naver_pc"]:
        errors.append(f"{p['name']}: 네이버지도 PC 링크 형식 오류")
    if ";" in urls["tmap"] or not urls["tmap"].startswith("tmap://route?goalname="):
        errors.append(f"{p['name']}: 티맵 링크 형식 오류")
    if "&" in urls["tmap"].split("goalname=")[1].split("&")[0]:
        errors.append(f"{p['name']}: 티맵 goalname 인코딩 오류")

appjs_path = os.path.join(BASE, "js", "app.js")
if os.path.exists(appjs_path):
    appjs = open(appjs_path, encoding="utf-8").read()
    for frag in ("map.kakao.com/link/to/", "m.map.naver.com/appLink.naver?", "map.naver.com/index.nhn?", "tmap://route?goalname=", "naviBlock("):
        if frag not in appjs:
            errors.append(f"js/app.js: 길찾기 코드 없음 ({frag})")
    if "sheet-navi" not in appjs:
        errors.append("js/app.js: 장소 상세 시트에 길찾기 블록이 없음")
    for frag in ("viewFestivals", "festCard(", "festMini(", "FEST_GROUP", "festMap(", "data-tab=\"festivals\""):
        if frag not in appjs:
            errors.append(f"js/app.js: 전국 축제 코드 없음 ({frag})")
    if "bus-call" not in appjs or "tel:" not in appjs:
        errors.append("js/app.js: 콜버스 전화 호출 버튼 없음")
    if bus.get("callPhone") and bus["callPhone"] not in appjs:
        warnings.append("js/app.js: 콜버스 번호를 데이터(bus.callPhone)에서 읽도록 되어 있는지 확인")
    for frag in ("cheongyak", "CY_KINDS", "cy-facts", "cy-jump", "news-region", "newsDaysFromToday("):
        if frag not in appjs:
            errors.append(f"js/app.js: 청약·분양 코드 없음 ({frag})")
    for frag in ("viewBenefits", "benefitCard(", "benefit-cat", "BENEFIT_CATS", 'href="#/benefits"'):
        if frag not in appjs:
            errors.append(f"js/app.js: 할인·이벤트 코드 없음 ({frag})")
    for frag in ("viewGasEv", "evCard(", "gasSegHtml", "DATA.ev", "prod=ev"):
        if frag not in appjs:
            errors.append(f"js/app.js: 전기차 충전소 코드 없음 ({frag})")
    for frag in ("viewGasH2", "h2Card(", "DATA.h2", "prod=h2", "수소 가격 낮은 순"):
        if frag not in appjs:
            errors.append(f"js/app.js: 수소충전소 코드 없음 ({frag})")

css_path = os.path.join(BASE, "css", "style.css")
if os.path.exists(css_path):
    css = open(css_path, encoding="utf-8").read()
    for frag in (".navi-grid", ".navi-btn", ".navi-kakao", ".navi-naver", ".navi-tmap"):
        if frag not in css:
            errors.append(f"css/style.css: 길찾기 스타일 없음 ({frag})")
    for frag in (".news-dev.cy.cheongyak", ".news-dev.cy.lease", ".news-dev.cy.upcoming",
                 ".cy-facts", ".cy-jump", ".cy-note", ".news-region"):
        if frag not in css:
            errors.append(f"css/style.css: 청약·분양 스타일 없음 ({frag})")
    for frag in (".fest-grid", ".fest-card", ".fest-state", ".fest-mini", ".ribbon-slot{", "position:sticky"):
        if frag not in css:
            errors.append(f"css/style.css: 축제·고정바 스타일 없음 ({frag})")
    for frag in (".benefit-grid", ".benefit-card", ".bcat-pill", ".bcard-meta", ".bcard-link"):
        if frag not in css:
            errors.append(f"css/style.css: 할인·이벤트 스타일 없음 ({frag})")
    for frag in (".ev-badge", ".ev-counts", ".ev-type", ".gas-home-tile.ev"):
        if frag not in css:
            errors.append(f"css/style.css: 전기차 충전소 스타일 없음 ({frag})")
    for frag in (".h2-badge", ".h2-facts", ".h2-fact", ".h2-note", ".gas-home-tile.h2",
                 "grid-template-columns:repeat(6,1fr)"):
        if frag not in css:
            errors.append(f"css/style.css: 수소충전소 스타일 없음 ({frag})")
    if "repeat(3,1fr)" not in css:
        errors.append("css/style.css: 모바일 연료 버튼 3열 배치 없음")

# ── 전국 축제 ─────────────────────────────
fest = load("festivals")
FEST_REGIONS = ("chungbuk", "seoul", "gyeonggi", "incheon", "gangwon", "chungnam", "daejeon", "sejong",
                "jeonbuk", "jeonnam", "gwangju", "gyeongbuk", "daegu", "gyeongnam", "busan", "ulsan", "jeju")
FEST_KINDS = ("빛", "크리스마스", "눈·얼음", "해맞이", "먹거리", "전통", "가족", "문화")
for key in ("updated", "range", "source", "items"):
    if not fest.get(key):
        errors.append(f"festivals.{key} 없음")
fids = set()
for f in fest["items"]:
    for k in ("id", "name", "region", "place", "start", "end", "fee", "desc", "link", "linkLabel"):
        if not f.get(k):
            errors.append(f"축제 {f.get('name', '?')}: {k} 없음")
    if f["id"] in fids:
        errors.append(f"축제 중복 id: {f['id']}")
    fids.add(f["id"])
    if f.get("region") not in FEST_REGIONS:
        errors.append(f"축제 {f['name']}: 알 수 없는 region {f.get('region')}")
    for k in ("start", "end"):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", f.get(k, "")):
            errors.append(f"축제 {f['name']}: {k} 날짜 형식 오류 {f.get(k)}")
    if f.get("start", "") > f.get("end", ""):
        errors.append(f"축제 {f['name']}: 시작일이 종료일보다 늦음")
    if f.get("kind") and f["kind"] not in FEST_KINDS:
        warnings.append(f"축제 {f['name']}: 알 수 없는 kind {f['kind']}")
    if not str(f.get("link", "")).startswith("http"):
        errors.append(f"축제 {f['name']}: 링크 형식 오류")
    if len(f.get("desc", "")) < 40:
        warnings.append(f"축제 {f['name']}: 설명이 짧음")
if len(fest["items"]) < 25:
    errors.append(f"전국 축제가 {len(fest['items'])}건 (최소 25건 필요)")
if fest.get("count") and fest["count"] != len(fest["items"]):
    warnings.append(f"festivals.count {fest['count']} 와 실제 {len(fest['items'])}건이 다름")

# ── 할인·이벤트 ─────────────────────────────
benefits = load("benefits")
BENEFIT_CATS = ("cheongju", "delivery", "franchise", "telecom", "oliveyoung", "cvs")
for key in ("updated", "updatedLabel", "sourceNote", "categories", "items"):
    if not benefits.get(key):
        errors.append(f"benefits.{key} 없음")
if {c["key"] for c in benefits.get("categories", [])} != set(BENEFIT_CATS):
    errors.append(f"benefits.categories 키 오류: {[c.get('key') for c in benefits.get('categories', [])]}")
if len(benefits.get("items", [])) < 12:
    errors.append(f"할인·이벤트가 {len(benefits.get('items', []))}건 (최소 12건 필요)")
for cat in ("delivery", "franchise"):
    n = len([b for b in benefits.get("items", []) if b.get("category") == cat])
    if n < 5:
        errors.append(f"할인·이벤트 {cat} 카테고리가 {n}건 (최소 5건 필요)")
bid = set()
for b in benefits["items"]:
    name = b.get("title", "?")
    for k in ("id", "category", "brand", "title", "summary", "period", "condition", "url", "updatedAt"):
        if not b.get(k):
            errors.append(f"할인·이벤트 {name}: {k} 없음")
    if b.get("id") in bid:
        errors.append(f"할인·이벤트 중복 id: {b.get('id')}")
    bid.add(b.get("id"))
    if b.get("category") not in BENEFIT_CATS:
        errors.append(f"할인·이벤트 {name}: 알 수 없는 category {b.get('category')}")
    if not str(b.get("url", "")).startswith("http"):
        errors.append(f"할인·이벤트 {name}: 공식 링크 형식 오류")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", b.get("updatedAt", "")):
        errors.append(f"할인·이벤트 {name}: updatedAt 형식 오류 {b.get('updatedAt')}")
    if len(b.get("summary", "")) < 25:
        errors.append(f"할인·이벤트 {name}: 요약이 너무 짧음")

# ── 필수 파일 ──────────────────────────────────
for f in ("index.html", "css/style.css", "js/app.js", "manifest.json", "assets/hero.jpg",
          "assets/og.jpg", "assets/icon-192.png", "assets/icon-512.png", "assets/icon-180.png",
          "data/places.json", "data/outing.json", "data/deals.json", "data/news.json",
          "data/meta.json", "data/bus.json", "data/festivals.json", "data/benefits.json", "data/ev.json", "data/h2.json"):
    if not os.path.exists(os.path.join(BASE, f)):
        errors.append(f"필수 파일 없음: {f}")

# index.html 이 참조하는 로컬 파일 확인
html = open(os.path.join(BASE, "index.html"), encoding="utf-8").read()
for ref in re.findall(r'(?:href|src)="([^"#:]+)"', html):
    if ref.startswith("http"):
        continue
    ref = ref.split("?")[0]
    if not os.path.exists(os.path.join(BASE, ref)):
        errors.append(f"index.html 참조 파일 없음: {ref}")

# 홈 화면에 추가 안내 (브라우저별 단계 + 인앱 브라우저 주의)
for frag in ("Android · 네이버 앱", "Android · 삼성 인터넷", "Android · Chrome", "iPhone · Safari",
             "오른쪽 아래 <b>=</b> 메뉴", "오른쪽 아래 <b>≡</b> 메뉴", "현재 페이지 추가",
             "카카오톡·앱 안에서 열렸다면", "브라우저(크롬·네이버·사파리)로 열어"):
    if frag not in html:
        errors.append(f"index.html: 홈 화면 추가 안내에 '{frag}' 없음")

# 이전 지역명이 남아 있는지 (브랜드 전환 확인)
for f in ("index.html", "js/app.js", "css/style.css", "manifest.json", "data/meta.json",
          "data/news.json", "data/places.json", "data/outing.json", "data/bus.json", "data/deals.json"):
    path = os.path.join(BASE, f)
    if not os.path.exists(path):
        continue
    txt = open(path, encoding="utf-8").read()
    if "서" + "산" in txt or "seo" + "san" in txt.lower():
        warnings.append(f"{f}: 이전 지역명이 남아 있음")

print(f"장소 {len(places)}곳 · 나들이 {len(outing)}곳 · 특가 {len(deals['items'])}건 · 소식 {len(news['items'])}건(청약 {len(cy_items)}) · 버스 {len(bus.get('items', []))}개 노선 · 할인·이벤트 {len(benefits['items'])}건")
for w in warnings:
    print("WARN", w)
for e in errors:
    print("ERROR", e)
print("OK" if not errors else f"{len(errors)}개 오류")
sys.exit(1 if errors else 0)
