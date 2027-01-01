#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""청주픽 정적 SEO 랜딩 페이지 + sitemap.xml 생성기 (재실행 가능).

- data/*.json 만 읽어 정적 HTML(/, /gas/, /life/, /bus/, /benefits/, /festivals/,
  /news/, /news/cheongyak/, /deals/ 등)과 sitemap.xml, index.html 안의
  JSON-LD·정적 요약 블록(마커 사이)을 다시 만든다.
- 기존 URL(/)과 기존 해시 라우팅(#/gas 등)은 그대로 두고 랜딩 페이지만 추가한다.
- 실행: python3 scripts/build_seo.py
        python3 scripts/build_seo.py --check   (파일이 최신인지만 검사)
"""
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://cheongju-pick.github.io"
OG_IMAGE = SITE + "/assets/og.jpg"
SEO_CSS = "/css/seo.css?v=20261225-seo2"
GA_ID = "G-964KDGKRSV"
HOME_TITLE = "청주 맛집·주유소·버스·할인·청약 총정리 | 청주픽"
HOME_KEYWORDS = (
    "청주픽, 청주 생활정보, 청주맛집, 청주 맛집, 청주카페, 청주 카페, 청주술집, 청주 병원, 청주 약국, "
    "청주마트, 청주나들이, 청주아이랑, 청주가볼만한곳, 청주주유소, 청주 최저가 주유소, 청주주유소최저가, "
    "청주전기차충전소, 청주 급속충전소, 청주수소충전소, 청주버스, 청주 버스 첫차, 청주 버스 막차, "
    "청주할인, 청주 이벤트, 청주축제, 청주청약, 청주분양, 청주쿠팡특가, 청주 소식"
)


# ── 공통 유틸 ────────────────────────────────────────────────
def load_json(rel):
    with open(ROOT / "data" / (rel + ".json"), encoding="utf-8") as f:
        return json.load(f)


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def fmt(n):
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return esc(n)


def clip(s, n):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def ko_date(s):
    try:
        y, m, d = str(s).split("-")
        return f"{int(y)}년 {int(m)}월 {int(d)}일"
    except Exception:
        return esc(s)


def main_rel(s):
    s = (s or "").strip()
    return s.split(" · ")[-1].strip() if " · " in s else s


def table(headers, rows, num_cols=()):
    th = "".join(
        f'<th scope="col"{" class=\"num\"" if i in num_cols else ""}>{h}</th>'
        for i, h in enumerate(headers)
    )
    body = []
    for row in rows:
        cells = "".join(
            f'<td{" class=\"num\"" if i in num_cols else ""}>{c}</td>'
            for i, c in enumerate(row)
        )
        body.append(f"<tr>{cells}</tr>")
    return (
        '<div class="sx-tablewrap"><table class="sx-table"><thead><tr>'
        + th
        + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
    )


def tiles_html(items):
    out = []
    for label, value, sub in items:
        out.append(
            f'<div class="sx-tile"><span class="sx-tile-l">{esc(label)}</span>'
            f'<b class="sx-tile-v">{value}</b><span class="sx-tile-s">{esc(sub)}</span></div>'
        )
    return '<section class="sx-tiles" aria-label="핵심 요약">' + "".join(out) + "</section>"


def sec(id_, title, inner, note=None, heading="h2"):
    n = f'<p class="sx-note">{note}</p>' if note else ""
    cls = "sx-h2" if heading == "h2" else "sx-h3"
    return f'<section class="sx-sec" id="{id_}"><{heading} class="{cls}">{title}</{heading}>{n}{inner}</section>'


def ul_html(items):
    return '<ul class="sx-list">' + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def faq_html(faq):
    out = ['<section class="sx-sec sx-faq" id="faq" aria-label="자주 묻는 질문"><h2 class="sx-h2">자주 묻는 질문</h2>']
    for q, a in faq:
        out.append(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>")
    out.append("</section>")
    return "".join(out)


def related_html(items, title="함께 보기"):
    cards = []
    for href, name, sub in items:
        cards.append(f'<a href="{esc(href)}"><b>{esc(name)}</b><span>{esc(sub)}</span></a>')
    return (
        f'<nav class="sx-sec sx-related" aria-label="{esc(title)}"><h2 class="sx-h2">{esc(title)}</h2>'
        f'<div class="sx-grid">{"".join(cards)}</div></nav>'
    )


def jsonld_script(graph):
    payload = json.dumps(
        {"@context": "https://schema.org", "@graph": graph},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    payload = payload.replace("</", "<\\/")
    return f'<script type="application/ld+json">{payload}</script>'


GA_SCRIPT = """<script>
/* GA4 (통키픽) — ?notrack / ?noview=1 / 봇 / 자동화 / 로컬 접속은 스크립트 자체를 불러오지 않음 */
(function () {
  try {
    var id = 'G-964KDGKRSV';
    if (location.search.indexOf('notrack') !== -1 || location.search.indexOf('noview=1') !== -1) {
      try { localStorage.setItem('pick_notrack', '1'); } catch (_) {}
      return;
    }
    try { if (localStorage.getItem('pick_notrack') === '1') return; } catch (_) {}
    if (navigator.webdriver === true) return;
    if (/bot|crawl|spider|slurp|facebookexternalhit|kakaotalk-scrap|bingpreview|embedly|headless/i.test(navigator.userAgent || '')) return;
    var host = location.hostname;
    if (location.protocol === 'file:' || !host || host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '[::1]') return;
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', id);
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.appendChild(s);
  } catch (_) {}
})();
</script>"""


# ── 정보 페이지 → /deals/ 내부 CTA 카드 (페이지당 1개) ──────────────
# path → (data-cj-cta 값, 한 줄 문구). /deals/ 페이지 자신에는 넣지 않는다.
DEAL_CTA = {
    "gas/":            ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/ev/":         ("car",    "전기차 충전용품·세차·와이퍼 특가 모아 보기"),
    "gas/h2/":         ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "life/":           ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/medical/":   ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/pharmacy/":  ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/admin/":     ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/food/":      ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "life/cafe/":      ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "life/bar/":       ("market", "안주·간식·장보기·나들이 특가 보기"),
    "life/mart/":      ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "life/outing/":    ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "festivals/":      ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "bus/":            ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "news/cheongyak/": ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "news/":           ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "benefits/":       ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    # 구별 주유소 최저가
    "gas/sangdang/":   ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/seowon/":     ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/heungdeok/":  ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/cheongwon/":  ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    # 야간·휴일 병원·약국
    "life/night-pharmacy/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/night-hospital/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    # 구별 생활정보
    "life/sangdang/":  ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/seowon/":    ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/heungdeok/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/cheongwon/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    # 버스 노선 종류별
    "bus/express/":    ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "bus/metro/":      ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "bus/trunk/":      ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "bus/branch/":     ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "bus/circle/":     ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "bus/call/":       ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    # 할인·이벤트 분야별
    "benefits/cheongju/":   ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "benefits/delivery/":   ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    "benefits/franchise/":  ("market", "안주·간식·장보기·나들이 특가 보기"),
    "benefits/telecom/":    ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
    "benefits/oliveyoung/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "benefits/cvs/":        ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    # 유종별 주유소 최저가
    "gas/gasoline/":   ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/diesel/":     ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/premium/":    ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    "gas/lpg/":        ("car",    "차량용품·세차·와이퍼 특가 모아 보기"),
    # 동·생활권 생활정보
    "life/ochang/":    ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/osong/":     ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/bokdae/":    ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/gagyeong/":  ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/yullyang/":  ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/bongmyeong/": ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/sannam/":    ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    # 분야별 생활정보
    "life/dental/":    ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/hanuiwon/":  ("living", "생필품·건강식품·상비 생활용품 특가 보기"),
    "life/bakery/":    ("market", "장보기·간식·캠핑·나들이 특가 보기"),
    # 청주 개발 소식
    "news/dev/":       ("daily",  "오늘의 생활·가전·이사 준비 특가 보기"),
}


def deal_cta_html(path):
    spec = DEAL_CTA.get(path)
    if not spec:
        return ""
    key, line = spec
    max_disc = max((int(d.get("discount") or 0) for d in deals), default=0)
    sub = f"오늘의 쿠팡 특가 {n_deals}건 · 최대 {max_disc}% 할인 → 청주픽 특가"
    return (
        '<aside class="sx-sec cj-deal-cta" aria-label="청주픽 특가">'
        f'<a href="/deals/" data-cj-cta="{esc(key)}">'
        '<span class="cj-deal-cta-tag" aria-hidden="true">🛒</span>'
        f'<span class="cj-deal-cta-txt"><strong>{esc(line)}</strong>'
        f'<span>{esc(sub)}</span></span>'
        '<span class="cj-deal-cta-go" aria-hidden="true">→</span>'
        "</a></aside>"
    )


# /deals/ CTA 클릭 계측 — GA4 이벤트 + Abacus 카운터.
# ?notrack / ?noview=1 / pick_notrack / 봇 / 자동화 / 로컬·비운영 호스트는 세지 않는다.
CTA_SCRIPT = """<script>
(function () {
  try {
    if (location.search.indexOf('notrack') !== -1 || location.search.indexOf('noview=1') !== -1) {
      try { localStorage.setItem('pick_notrack', '1'); } catch (_) {}
      return;
    }
    try { if (localStorage.getItem('pick_notrack') === '1') return; } catch (_) {}
    if (navigator.webdriver === true) return;
    if (/bot|crawl|spider|slurp|facebookexternalhit|kakaotalk-scrap|bingpreview|embedly|headless/i.test(navigator.userAgent || '')) return;
    var host = location.hostname;
    if (location.protocol === 'file:' || !host || host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '[::1]') return;
    var BASE = 'https://abacus.jasoncameron.dev/hit/cheongju-pick.github.io/';
    function todayKST() { return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10); }
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var a = t.closest('a[data-cj-cta]');
      if (!a) return;
      var from = a.getAttribute('data-cj-cta') || 'info';
      try {
        if (typeof window.gtag === 'function') {
          window.gtag('event', 'clk_deals_cta', { cta_from: from, link_url: '/deals/', transport_type: 'beacon' });
        }
      } catch (_) {}
      try {
        fetch(BASE + 'clk-deals-cta-total', { keepalive: true, cache: 'no-store' }).catch(function () {});
        fetch(BASE + 'clk-deals-cta-daily-' + todayKST(), { keepalive: true, cache: 'no-store' }).catch(function () {});
      } catch (_) {}
    }, true);
  } catch (_) {}
})();
</script>"""


def render_page(p):
    url = p["url"]
    title = p["title"]
    desc = p["desc"]
    ogdesc = clip(p.get("ogdesc") or desc, 140)
    updated = p["updated"]
    crumbs = p["crumbs"]  # [(name, absolute_url), ...]

    webpage = {
        "@type": "WebPage",
        "@id": url + "#webpage",
        "url": url,
        "name": title,
        "description": desc,
        "inLanguage": "ko-KR",
        "dateModified": updated,
        "isPartOf": {"@type": "WebSite", "name": "청주픽", "alternateName": "Cheongju Pick", "url": SITE + "/"},
        "primaryImageOfPage": {"@type": "ImageObject", "url": OG_IMAGE, "width": 1200, "height": 630},
        "breadcrumb": {"@id": url + "#breadcrumb"},
        "publisher": {"@type": "Organization", "name": "청주픽", "url": SITE + "/"},
    }
    breadcrumb = {
        "@type": "BreadcrumbList",
        "@id": url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": href}
            for i, (name, href) in enumerate(crumbs)
        ],
    }
    graph = [webpage, breadcrumb]
    il = p.get("itemlist")
    if il and il.get("items"):
        graph.append(
            {
                "@type": "ItemList",
                "@id": url + "#items",
                "name": il["name"],
                "numberOfItems": len(il["items"]),
                "itemListOrder": "https://schema.org/ItemListOrderDescending"
                if il.get("desc")
                else "https://schema.org/ItemListOrderAscending",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": it["name"],
                        "url": it["url"],
                        **({"description": it["description"]} if it.get("description") else {}),
                    }
                    for i, it in enumerate(il["items"])
                ],
            }
        )
    faq = p.get("faq") or []
    if faq:
        graph.append(
            {
                "@type": "FAQPage",
                "@id": url + "#faq",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in faq
                ],
            }
        )

    crumb_html = []
    for i, (name, href) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            crumb_html.append(f'<span aria-current="page">{esc(name)}</span>')
        else:
            crumb_html.append(f'<a href="{esc(href.replace(SITE, "")) or "/"}">{esc(name)}</a>')
    crumb_nav = '<nav class="sx-crumb" aria-label="위치">' + '<span class="sep" aria-hidden="true">›</span>'.join(crumb_html) + "</nav>"

    parts = [
        "<!doctype html>",
        '<html lang="ko">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
        '<meta name="robots" content="index, follow">',
        '<meta name="author" content="청주픽">',
        f'<meta name="keywords" content="{esc(p["keywords"])}">',
        f'<link rel="canonical" href="{esc(url)}">',
        '<meta name="theme-color" content="#163A5F">',
        '<meta name="color-scheme" content="light">',
        '<meta name="application-name" content="청주픽">',
        '<meta name="apple-mobile-web-app-title" content="청주픽">',
        '<link rel="icon" href="/assets/icon-192.png?v=20261209-install" sizes="192x192">',
        '<link rel="apple-touch-icon" href="/assets/icon-180.png?v=20261209-install">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="청주픽">',
        '<meta property="og:locale" content="ko_KR">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(ogdesc)}">',
        f'<meta property="og:url" content="{esc(url)}">',
        f'<meta property="og:image" content="{OG_IMAGE}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(ogdesc)}">',
        '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>',
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">',
        f'<link rel="stylesheet" href="{SEO_CSS}">',
        jsonld_script(graph),
        GA_SCRIPT,
        "</head>",
        "<body>",
        '<header class="sx-hd"><div class="sx-hd-in">'
        '<a class="sx-logo" href="/"><i aria-hidden="true">픽</i>청주픽</a>'
        f'<span class="sx-hd-meta">{esc(p.get("hd_meta") or "")}</span></div></header>',
        '<main class="sx-wrap">',
        crumb_nav,
        '<section class="sx-head">',
        f'<span class="sx-kicker">{esc(p["kicker"])}</span>',
        f"<h1>{esc(p['h1'])}</h1>",
        f'<p class="sx-lead">{p["lead"]}</p>',
        f'<p class="sx-meta">{p["meta_line"]}</p>',
        f'<div class="sx-actions"><a class="sx-cta" href="{esc(p["cta_href"])}">{esc(p["cta_label"])}</a></div>',
        "</section>",
        tiles_html(p["tiles"]),
        '<section class="sx-sec sx-intro" aria-label="요약 설명">' + "".join(p["intro"]) + "</section>",
    ]
    parts.extend(p["sections"])
    deal_cta = deal_cta_html(p["path"])
    if deal_cta:
        parts.append(deal_cta)
    parts.append(faq_html(faq))
    parts.append(related_html(p["related"]))
    parts.append(
        '<footer class="sx-ft">'
        f'<p><b>청주픽</b> — 충북 청주 생활정보·최저가 안내 · 데이터 기준일 {esc(updated)}</p>'
        f'<p>출처: {p["source"]}</p>'
        f'<p>{p["disclaimer"]}</p>'
        '<p><a href="/">청주픽 첫 화면</a> · <a href="/sitemap.xml">사이트맵</a> · '
        f'<a href="{esc(p["cta_href"])}">{esc(p["cta_label"])}</a></p>'
        "</footer>"
    )
    parts.append("</main>")
    if deal_cta:
        parts.append(CTA_SCRIPT)
    parts.extend(["</body>", "</html>"])
    return "\n".join(parts) + "\n"


# ── 데이터 로드 ──────────────────────────────────────────────
places_doc = load_json("places")
places = places_doc["items"]
outing_doc = load_json("outing")
outing = outing_doc["items"]
deals_doc = load_json("deals")
deals = deals_doc["items"]
news_doc = load_json("news")
news = news_doc["items"]
meta = load_json("meta")
bus_doc = load_json("bus")
bus_items = bus_doc["items"]
fest_doc = load_json("festivals")
fest_items = fest_doc["items"]
gas_doc = load_json("gas")
gas_items = gas_doc["items"]
ev_doc = load_json("ev")
ev_items = ev_doc["items"]
h2_doc = load_json("h2")
h2_items = h2_doc["items"]
ben_doc = load_json("benefits")
ben_items = ben_doc["items"]
spec_doc = load_json("life/spec")
spec_items = spec_doc["items"]

REGION_KEYS = ["sangdang", "seowon", "heungdeok", "cheongwon"]
REGION_KO = {"sangdang": "상당구", "seowon": "서원구", "heungdeok": "흥덕구", "cheongwon": "청원구"}
PROV_KO = {
    "cheongju": "청주", "chungbuk": "충북", "seoul": "서울", "gyeonggi": "경기", "incheon": "인천",
    "gangwon": "강원", "chungnam": "충남", "daejeon": "대전", "sejong": "세종", "jeonbuk": "전북",
    "jeonnam": "전남", "gwangju": "광주", "gyeongbuk": "경북", "daegu": "대구", "gyeongnam": "경남",
    "busan": "부산", "ulsan": "울산", "jeju": "제주",
}
BEN_CAT = {"cheongju": "청주전용", "delivery": "배달앱", "franchise": "프랜차이즈", "telecom": "통신사",
           "oliveyoung": "올리브영", "cvs": "편의점"}
BEN_CAT_ORDER = ["cheongju", "delivery", "franchise", "telecom", "oliveyoung", "cvs"]
DEAL_CAT = {"living": "생필품", "food": "식품", "baby": "육아·키즈", "appliance": "생활가전"}
BUS_GROUP = {"express": "급행·공항", "metro": "광역(세종·대전)", "trunk": "간선",
             "branch": "지선·읍면", "circle": "순환", "call": "콜버스"}
BUS_GROUP_ORDER = ["express", "metro", "trunk", "branch", "circle", "call"]
FEST_KIND = {"빛": "빛", "크리스마스": "크리스마스", "눈·얼음": "눈·얼음", "해맞이": "해맞이",
             "먹거리": "먹거리", "전통": "전통", "가족": "가족", "문화": "문화"}
CY_KIND = {"lease": "임대주택", "upcoming": "분양 예정", "cheongyak": "청약"}
GOODS = ["food", "cafe", "bar", "medical", "pharmacy", "mart", "life"]
GOODS_KO = {"food": "식당·맛집", "cafe": "카페·빵집", "bar": "술집·야식", "medical": "병의원",
            "pharmacy": "약국", "mart": "마트·시장", "life": "생활·행정", "outing": "아이랑·나들이"}

# 자주 쓰는 값
places_by = {c: [x for x in places if x.get("cat") == c] for c in GOODS}
outing_cj = [x for x in outing if x.get("province") == "cheongju"]
n_places = len(places)
n_outing = len(outing)
gas_counts = gas_doc["counts"]
ev_counts = ev_doc["counts"]
h2_counts = h2_doc["counts"]
n_bus = len(bus_items)
n_ben = len(ben_items)
n_fest = len(fest_items)
n_news = len(news)
cy_items = sorted(
    [n for n in news if n.get("kind") or n.get("cat") == "청약"], key=lambda n: n.get("date", "")
)
n_cy = len(cy_items)
n_deals = len(deals)

# 유종별 정렬
def priced(prod):
    xs = [x for x in gas_items if (x.get("prices") or {}).get(prod)]
    xs.sort(key=lambda x: (x["prices"][prod], x.get("name", "")))
    return xs

gas_by_prod = {p: priced(p) for p in ("gasoline", "diesel", "premium", "lpg")}
GAS_LABEL = {"gasoline": "휘발유", "diesel": "경유", "premium": "고급휘발유", "lpg": "LPG"}
gas_updated = gas_doc["updated"]
gas_label_time = gas_doc.get("updatedLabel", gas_updated)
_gm = re.search(r"(\d+)월 (\d+)일 (\d+:\d+)", gas_label_time)
gas_when = (f"{gas_updated[:4]}년 {_gm.group(1)}월 {_gm.group(2)}일 {_gm.group(3)}" if _gm else f"{ko_date(gas_updated)} {gas_label_time}")

# 장소 평점 정렬
def top_rated(xs, n=20, min_count=30):
    ys = [x for x in xs if x.get("rating") is not None and int(x.get("ratingCount") or 0) >= min_count]
    ys.sort(key=lambda x: (-float(x["rating"]), -int(x.get("ratingCount") or 0), x.get("name", "")))
    return ys[:n]


def rated_row(i, x, with_sub=True):
    m = x.get("map") or ""
    name = esc(x.get("name", ""))
    if m.startswith("http"):
        name = f'<a href="{esc(m)}" target="_blank" rel="noopener noreferrer">{name}</a>'
    sub = main_rel(x.get("sub", ""))
    reg = REGION_KO.get(x.get("region"), x.get("region") or "")
    where = esc(f"{reg} · {sub}" if with_sub and sub else reg)
    rating = f"★ {float(x['rating']):.1f} <span class=\"sx-muted\">({fmt(x.get('ratingCount') or 0)})</span>"
    addr = esc(x.get("addr", "") or "")
    phone = esc(x.get("phone", "") or "—")
    rank = f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>'
    return [rank, f"<b>{name}</b><br><span class=\"sx-muted\">{where}</span>", rating, addr, phone]


def sub_counts(xs):
    return Counter(main_rel(x.get("sub", "")) for x in xs)


def region_counts(xs):
    c = Counter(x.get("region") for x in xs)
    return [c.get(k, 0) for k in REGION_KEYS]

# ── 영업시간 표시 도우미 (야간·휴일 병원·약국, 구별 생활정보 페이지) ──────
DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_KO = {"mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토", "sun": "일"}


def day_times(v):
    if not v:
        return ""
    return ", ".join(f"{v[i]}~{v[i + 1]}" for i in range(0, len(v), 2))


def hours_summary(x):
    """영업시간 dict를 '매일 09:00~23:00' 같은 짧은 문장으로 바꾼다."""
    if x.get("always"):
        return "24시간"
    h = x.get("hours") or {}
    groups = []
    for d in DAY_KEYS:
        key = tuple(h.get(d) or [])
        if groups and groups[-1][0] == key:
            groups[-1][1].append(d)
        else:
            groups.append([key, [d]])
    parts = []
    for key, ds in groups:
        if not key:
            continue
        if len(ds) == 7:
            label = "매일"
        elif ds == ["mon", "tue", "wed", "thu", "fri"]:
            label = "평일"
        elif ds == ["sat", "sun"]:
            label = "주말"
        elif len(ds) > 1:
            label = f"{DAY_KO[ds[0]]}~{DAY_KO[ds[-1]]}"
        else:
            label = DAY_KO[ds[0]]
        parts.append(f"{label} {day_times(key)}")
    text = " / ".join(parts) if parts else "정기 휴무"
    note = (x.get("hoursNote") or "").strip()
    if note:
        text += f" · {clip(note, 46)}"
    return text


def opens_late(x):
    """22시 이후까지 영업하거나 20시 이후에 여는 날이 있는지."""
    for v in (x.get("hours") or {}).values():
        if not v:
            continue
        for i in range(0, len(v), 2):
            o, c = v[i], v[i + 1]
            if c in ("24:00", "00:00") or c >= "22:00" or o >= "20:00":
                return True
    return False


def opens_sunday(x):
    return bool((x.get("hours") or {}).get("sun"))


# ── 동·읍면 판별 도우미 (유종별·동 생활권·분야별 롱테일 페이지) ──────────
PLACE_DONGS = sorted({
    (x.get("sub") or "").split(" · ")[0]
    for x in places
    if " · " in (x.get("sub") or "")
})


def place_dong(x):
    """생활정보 장소의 동·읍면 이름. 음식점은 sub('복대동 · 고기·구이'), 병원·약국은 tags에 동이 있다."""
    s = x.get("sub") or ""
    if " · " in s:
        return s.split(" · ")[0]
    if s in PLACE_DONGS:
        return s
    for t in (x.get("tags") or []):
        if t in PLACE_DONGS:
            return t
    return ""


def gas_station_dong(x):
    """주유소의 동·읍면. 오피넷 dong 필드가 비어 있으면 주소·이름의 동·읍·면에서 꺼낸다."""
    d = (x.get("dong") or "").strip()
    if d:
        return d
    for src in (x.get("addr") or "", x.get("name") or ""):
        m = re.search(r"([가-힣]{2,4}(?:동|읍|면))", src)
        if m:
            return m.group(1)
    return ""


# 동·생활권 페이지: (경로 slug, 동·읍면 이름, 속한 구 key)
AREA_SPECS = [
    ("ochang", "오창읍", "cheongwon"),
    ("osong", "오송읍", "heungdeok"),
    ("bokdae", "복대동", "heungdeok"),
    ("gagyeong", "가경동", "heungdeok"),
    ("yullyang", "율량동", "cheongwon"),
    ("bongmyeong", "봉명동", "heungdeok"),
    ("sannam", "산남동", "seowon"),
]
GAS_PROD_KEYS = ["gasoline", "diesel", "premium", "lpg"]
GAS_PROD_NOUN = {"gasoline": "주유소", "diesel": "주유소", "premium": "주유소", "lpg": "LPG 충전소"}
PLACE_TOPIC_KEYS = ["dental", "hanuiwon", "bakery"]


def josa(word, with_batchim, without_batchim):
    """단어 끝 글자의 받침 여부로 조사(은/는, 이/가)를 고른다."""
    ch = word[-1] if word else ""
    code = ord(ch) - 0xAC00 if ch else -1
    has = 0 <= code <= 11171 and (code % 28) != 0
    return with_batchim if has else without_batchim


# ══════════════════════════════════════════════════════════════
# 1) /gas/ — 청주 최저가 주유소·LPG
# ══════════════════════════════════════════════════════════════
def build_gas():
    gl = gas_by_prod["gasoline"][0]
    dl = gas_by_prod["diesel"][0]
    pl = gas_by_prod["premium"][0]
    ll = gas_by_prod["lpg"][0]
    total = gas_counts["total"]
    station = gas_counts["station"]
    lpg = gas_counts["lpg"]
    bp = gas_counts["byProduct"]
    tiles = [
        ("휘발유 최저가", f"{fmt(gl['prices']['gasoline'])}원", f"{gl['name']} · {gl.get('gu', '')}"),
        ("경유 최저가", f"{fmt(dl['prices']['diesel'])}원", f"{dl['name']} · {dl.get('gu', '')}"),
        ("고급휘발유 최저가", f"{fmt(pl['prices']['premium'])}원", f"{pl['name']} · {pl.get('gu', '')}"),
        ("LPG 최저가", f"{fmt(ll['prices']['lpg'])}원", f"{ll['name']} · {ll.get('gu', '')}"),
    ]
    intro = [
        f"<p>청주 전역 <b>주유소 {station}곳과 LPG충전소 {lpg}곳, 모두 {total}곳</b>의 유가를 정리했습니다. "
        f"{gas_when} 오피넷 공시 기준이며, 유종별 가격이 공개된 곳은 "
        f"휘발유 {bp['gasoline']}곳·경유 {bp['diesel']}곳·고급휘발유 {bp['premium']}곳·LPG {bp['lpg']}곳입니다. "
        f"가장 싼 휘발유는 {gl['name']}({gl.get('gu', '')}) {fmt(gl['prices']['gasoline'])}원, "
        f"경유는 {dl['name']}({dl.get('gu', '')}) {fmt(dl['prices']['diesel'])}원, "
        f"LPG는 {ll['name']}({ll.get('gu', '')}) {fmt(ll['prices']['lpg'])}원입니다.</p>",
        f"<p>표의 가격은 각 주유소가 오피넷에 마지막으로 신고한 리터당 가격이고, 셀프 주유소와 브랜드(SK·GS·S-OIL·HD현대 등)를 함께 표시했습니다. "
        f"실제 주유 전 가격이 바뀌었을 수 있으니 <a href=\"/#/gas\">청주픽 주유소·충전소 탭</a>에서 내 주변 기준으로 한 번 더 확인하세요. "
        f"전기차 충전소는 <a href=\"/gas/ev/\">{fmt(ev_counts['total'])}곳</a>, 수소충전소는 <a href=\"/gas/h2/\">{h2_counts['total']}곳</a>에서 따로 정리했습니다.</p>",
    ]
    sections = []
    # 유종별 현황
    stat_rows = []
    for prod in ("gasoline", "diesel", "premium", "lpg"):
        xs = gas_by_prod[prod]
        prices = [x["prices"][prod] for x in xs]
        avg = round(sum(prices) / len(prices))
        stat_rows.append([
            f"<b>{GAS_LABEL[prod]}</b>",
            f"{fmt(len(xs))}곳",
            f"{fmt(min(prices))}원 <span class=\"sx-muted\">({esc(xs[0]['name'])})</span>",
            f"{fmt(max(prices))}원",
            f"{fmt(avg)}원",
        ])
    sections.append(sec(
        "summary", "유종별 가격 현황",
        table(["유종", "가격 공개", "최저가", "최고가", "평균"], stat_rows, num_cols=(1, 2, 3, 4)),
        note=f"{esc(gas_when)} 오피넷 공시 기준 · 리터당 가격"
    ))
    for prod in ("gasoline", "diesel", "premium", "lpg"):
        xs = gas_by_prod[prod][:10]
        rows = []
        for i, x in enumerate(xs, 1):
            price = x["prices"][prod]
            d = (x.get("dates") or {}).get(prod) or "—"
            self_tag = '<span class="sx-pill open">셀프</span>' if x.get("self") else ""
            rank = f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>'
            rows.append([
                rank,
                f"<b>{esc(x['name'])}</b> {self_tag}<br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
                esc(x.get("gu", "")),
                esc(x.get("brand", "—") or "—"),
                f"<b>{fmt(price)}원</b>",
                esc(d),
            ])
        sections.append(sec(
            prod, f"{GAS_LABEL[prod]} 최저가 TOP 10",
            table(["순위", "주유소", "구", "브랜드", "가격(원/L)", "신고일"], rows, num_cols=(4,)),
            note=f"{GAS_LABEL[prod]} 가격이 공개된 {fmt(len(gas_by_prod[prod]))}곳 중 낮은 순서입니다."
        ))
    # 구별 최저가
    gu_rows = []
    for gk in REGION_KEYS:
        gu = REGION_KO[gk]
        row = [f'<a href="/gas/{gk}/"><b>{gu}</b></a>']
        for prod in ("gasoline", "diesel", "premium", "lpg"):
            xs = [x for x in gas_by_prod[prod] if x.get("gu") == gu]
            if xs:
                row.append(f"{fmt(xs[0]['prices'][prod])}원<br><span class=\"sx-muted\">{esc(xs[0]['name'])}</span>")
            else:
                row.append("—")
        gu_rows.append(row)
    sections.append(sec(
        "by-gu", "구별 유종 최저가",
        table(["구", "휘발유", "경유", "고급휘발유", "LPG"], gu_rows),
        note="같은 구 안에서 유종별 가장 낮은 신고가입니다. 구 이름을 누르면 구별 주유소 전체 목록으로 이동합니다."
    ))
    gu_cards = []
    for gk in REGION_KEYS:
        gxs = [x for x in gas_items if x.get("guKey") == gk]
        gys = sorted([x for x in gxs if (x.get("prices") or {}).get("gasoline")], key=lambda x: x["prices"]["gasoline"])
        gu_cards.append(
            f'<a href="/gas/{gk}/"><b>{REGION_KO[gk]} 주유소 최저가</b>'
            f'<span>{len(gxs)}곳' + (f" · 휘발유 {fmt(gys[0]['prices']['gasoline'])}원~" if gys else "") + "</span></a>"
        )
    sections.append(sec(
        "gu-links", "구별 주유소 최저가 페이지",
        '<div class="sx-grid">' + "".join(gu_cards) + "</div>"
    ))
    prod_cards = []
    for prod in GAS_PROD_KEYS:
        pxs = gas_by_prod[prod]
        prod_cards.append(
            f'<a href="/gas/{prod}/"><b>청주 {GAS_LABEL[prod]} 최저가 {GAS_PROD_NOUN[prod]}</b>'
            f'<span>{len(pxs)}곳 · {fmt(pxs[0]["prices"][prod])}원~</span></a>'
        )
    sections.append(sec(
        "prod-links", "유종별 최저가 페이지",
        '<div class="sx-grid">' + "".join(prod_cards) + "</div>"
    ))
    faq = [
        ("청주에서 휘발유가 가장 싼 주유소는 어디인가요?",
         f"{gas_when} 오피넷 공시 기준 {gl['name']}({gl.get('gu', '')})이 리터당 {fmt(gl['prices']['gasoline'])}원으로 가장 쌉니다. "
         f"이어 {gas_by_prod['gasoline'][1]['name']} {fmt(gas_by_prod['gasoline'][1]['prices']['gasoline'])}원, "
         f"{gas_by_prod['gasoline'][2]['name']} {fmt(gas_by_prod['gasoline'][2]['prices']['gasoline'])}원 순입니다."),
        ("경유·고급휘발유·LPG 최저가는 얼마인가요?",
         f"경유는 {dl['name']}({dl.get('gu', '')}) {fmt(dl['prices']['diesel'])}원, 고급휘발유는 {pl['name']}({pl.get('gu', '')}) {fmt(pl['prices']['premium'])}원, "
         f"LPG는 {ll['name']}({ll.get('gu', '')}) {fmt(ll['prices']['lpg'])}원입니다."),
        ("청주 주유소는 모두 몇 곳인가요?",
         f"주유소 {station}곳과 LPG충전소 {lpg}곳을 합쳐 {total}곳입니다. 유종별 가격 공개 곳은 휘발유 {bp['gasoline']}곳, 경유 {bp['diesel']}곳, 고급휘발유 {bp['premium']}곳, LPG {bp['lpg']}곳입니다."),
        ("주유소 가격은 언제 업데이트되나요?",
         f"한국석유공사 오피넷 공시를 매일 새벽에 반영합니다. 이 페이지는 {gas_when} 기준이며, 청주픽 주유소 탭은 보다 자주 갱신됩니다."),
        ("전기차 충전소와 수소충전소도 볼 수 있나요?",
         f"네. 청주 전기차 충전소 {fmt(ev_counts['total'])}곳은 /gas/ev/, 수소충전소 {h2_counts['total']}곳은 /gas/h2/ 페이지에 정리했습니다."),
    ]
    il_items = []
    for prod in ("gasoline", "diesel", "premium", "lpg"):
        for i, x in enumerate(gas_by_prod[prod][:3], 1):
            il_items.append({
                "name": f"{GAS_LABEL[prod]} 최저 {i}위 {x['name']} {fmt(x['prices'][prod])}원",
                "url": f"{SITE}/#/gas?prod={prod}",
                "description": f"{x.get('gu', '')} · {x.get('brand', '') or '브랜드 미상'} · 리터당 {fmt(x['prices'][prod])}원",
            })
    return {
        "path": "gas/", "url": SITE + "/gas/", "updated": gas_updated,
        "title": f"청주 최저가 주유소·LPG 가격 비교 ({total}곳, 휘발유 {fmt(gl['prices']['gasoline'])}원~) | 청주픽",
        "desc": f"청주 주유소·LPG 충전소 {total}곳의 휘발유·경유·고급휘발유·LPG 가격을 비교합니다. {gas_when} 오피넷 공시 기준 휘발유 최저 {fmt(gl['prices']['gasoline'])}원, 경유 {fmt(dl['prices']['diesel'])}원, 고급휘발유 {fmt(pl['prices']['premium'])}원, LPG {fmt(ll['prices']['lpg'])}원. 상당·서원·흥덕·청원구별 최저가와 전기차·수소충전소 안내도 함께.",
        "ogdesc": f"청주 주유소 {total}곳 가격 비교. {gas_updated} 기준 휘발유 최저 {fmt(gl['prices']['gasoline'])}원, 경유 {fmt(dl['prices']['diesel'])}원, 고급휘발유 {fmt(pl['prices']['premium'])}원, LPG {fmt(ll['prices']['lpg'])}원~",
        "keywords": "청주 주유소, 청주 최저가 주유소, 청주 휘발유 가격, 청주 경유 가격, 청주 LPG, 청주 고급휘발유, 청주 주유소 비교, 오피넷 청주, 상당구 주유소, 서원구 주유소, 흥덕구 주유소, 청원구 주유소, 청주픽",
        "kicker": "⛽ 청주 주유소 · LPG · 최저가",
        "h1": "청주 최저가 주유소·LPG 가격 비교",
        "lead": f"청주 전역 주유소 {station}곳과 LPG충전소 {lpg}곳, 모두 {total}곳의 휘발유·경유·고급휘발유·LPG 가격을 정리했습니다. {gas_when} 오피넷 공시 기준 가장 싼 주유소와 구별 최저가를 한눈에 확인하세요.",
        "meta_line": f"주유소·LPG {total}곳 · {gas_when} 오피넷 기준 · 매일 새벽 갱신",
        "cta_href": "/#/gas", "cta_label": "청주픽 메인에서 내 주변 주유소 찾기 →",
        "hd_meta": f"주유소·LPG {total}곳 · {gas_updated}",
        "crumbs": [("청주픽", SITE + "/"), ("주유소·충전소", SITE + "/gas/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": "청주 유종별 최저가 주유소 TOP 3", "items": il_items},
        "related": [
            ("/gas/ev/", "청주 전기차 충전소", f"{fmt(ev_counts['total'])}곳 · 급속 441곳 · 충전기 9,268기"),
            ("/gas/h2/", "청주 수소충전소", f"{h2_counts['total']}곳 · 9,200원~ · 운영시간"),
            ("/life/", "청주 생활정보", f"식당·카페·병원·약국·마트 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건 · 청주페이·배달앱·편의점"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선 시간표"),
        ],
        "source": "한국석유공사 오피넷(www.opinet.co.kr) 공시 가격을 청주픽 스크립트로 수집했습니다.",
        "disclaimer": "주유소 가격은 각 사가 오피넷에 신고한 값이라 실제 판매가와 다를 수 있습니다. 주유 전 공식 가격을 확인하세요.",
        "priority": "0.9", "changefreq": "daily",
    }


# ══════════════════════════════════════════════════════════════
# 2) /gas/ev/ — 청주 전기차 충전소
# ══════════════════════════════════════════════════════════════
def build_ev():
    c = ev_counts
    by_gu = c.get("byGu", {})
    top = sorted(ev_items, key=lambda x: (-(int(x.get("fast") or 0)), -(int(x.get("n") or 0)), x.get("name", "")))[:15]
    gu_rows = []
    for gk in REGION_KEYS:
        gu = REGION_KO[gk]
        xs = [x for x in ev_items if x.get("gu") == gu]
        fast_st = [x for x in xs if int(x.get("fast") or 0) > 0]
        gu_rows.append([
            f"<b>{gu}</b>", f"{fmt(len(xs))}곳", f"{fmt(len(fast_st))}곳",
            f"{fmt(sum(int(x.get('fast') or 0) for x in xs))}기",
            f"{fmt(sum(int(x.get('slow') or 0) for x in xs))}기",
            f"{fmt(sum(int(x.get('n') or 0) for x in xs))}기",
        ])
    top_rows = []
    for i, x in enumerate(top, 1):
        rank = f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>'
        top_rows.append([
            rank,
            f"<b>{esc(x['name'])}</b>",
            esc(f"{x.get('gu', '')} {x.get('dong', '')}".strip()),
            f"{fmt(x.get('fast') or 0)}기",
            f"{fmt(x.get('slow') or 0)}기",
            esc(x.get("addr", "")),
        ])
    t1, t2, t3 = top[0], top[1], top[2]
    faq = [
        ("청주 급속 전기차 충전소는 몇 곳인가요?",
         f"급속 충전기가 있는 곳은 {c['fastStations']}곳이고 급속 충전기는 모두 {fmt(c['fast'])}기입니다. 완속만 있는 곳은 {fmt(c['slowOnly'])}곳({fmt(c['slow'])}기)이며 전체 충전소는 {fmt(c['total'])}곳, 충전기는 {fmt(c['chargers'])}기입니다."),
        ("청주에서 급속 충전기가 가장 많은 곳은 어디인가요?",
         f"{t1['name']}({t1.get('gu', '')})이 급속 {t1.get('fast')}기로 가장 많고, {t2['name']} {t2.get('fast')}기, {t3['name']} {t3.get('fast')}기가 뒤를 잇습니다."),
        ("청주 어느 구에 전기차 충전소가 가장 많나요?",
         f"흥덕구가 {fmt(by_gu.get('흥덕구', 0))}곳으로 가장 많고 서원구 {fmt(by_gu.get('서원구', 0))}곳, 청원구 {fmt(by_gu.get('청원구', 0))}곳, 상당구 {fmt(by_gu.get('상당구', 0))}곳 순입니다."),
        ("전기차 충전소 데이터 기준일은 언제인가요?",
         f"{ko_date(ev_doc['updated'])} {ev_doc.get('updatedLabel', '').split(' ')[-1] if ev_doc.get('updatedLabel') else ''} 확인 기준입니다. 충전기 고장·운영 상태는 이용 직전 앱에서 확인하는 것이 안전합니다."),
    ]
    il_items = [{
        "name": f"{x['name']} 급속 {x.get('fast')}기",
        "url": f"{SITE}/#/gas?prod=ev",
        "description": f"{x.get('gu', '')} {x.get('addr', '')}".strip(),
    } for x in top[:10]]
    return {
        "path": "gas/ev/", "url": SITE + "/gas/ev/", "updated": ev_doc["updated"],
        "title": f"청주 전기차 충전소 {fmt(c['total'])}곳 총정리 (급속 {c['fastStations']}곳·{fmt(c['chargers'])}기) | 청주픽",
        "desc": f"청주 전기차 충전소 {fmt(c['total'])}곳과 충전기 {fmt(c['chargers'])}기를 정리했습니다. 급속 충전기가 있는 곳 {c['fastStations']}곳(급속 {fmt(c['fast'])}기), 완속만 있는 곳 {fmt(c['slowOnly'])}곳(완속 {fmt(c['slow'])}기). 상당·서원·흥덕·청원구별 현황과 급속 충전기 많은 충전소 TOP 15.",
        "ogdesc": f"청주 전기차 충전소 {fmt(c['total'])}곳·충전기 {fmt(c['chargers'])}기. 급속 충전 {c['fastStations']}곳({fmt(c['fast'])}기)·완속 {fmt(c['slowOnly'])}곳. 구별 현황과 급속 충전기 많은 곳 TOP 15.",
        "keywords": "청주 전기차 충전소, 청주 급속충전소, 청주 전기차 충전기, 청주 완속충전소, 청주 EV 충전, 흥덕구 전기차, 상당구 전기차, 청원구 전기차, 서원구 전기차, 청주픽",
        "kicker": "⚡ 청주 전기차 충전소",
        "h1": "청주 전기차 충전소·충전기 총정리",
        "lead": f"청주 전역 전기차 충전소 {fmt(c['total'])}곳에 설치된 충전기 {fmt(c['chargers'])}기를 구별·급속/완속 기준으로 정리했습니다. {ko_date(ev_doc['updated'])} 확인 기준이며, 급속 충전기가 많은 충전소와 구별 분포를 표로 확인할 수 있습니다.",
        "meta_line": f"전기차 충전소 {fmt(c['total'])}곳 · 충전기 {fmt(c['chargers'])}기 · {ev_doc['updated']} 기준",
        "cta_href": "/#/gas?prod=ev", "cta_label": "청주픽 메인에서 전기차 충전소 보기 →",
        "hd_meta": f"전기차 충전소 {fmt(c['total'])}곳 · {ev_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("주유소·충전소", SITE + "/gas/"), ("전기차 충전소", SITE + "/gas/ev/")],
        "tiles": [
            ("전기차 충전소", f"{fmt(c['total'])}곳", "상당·서원·흥덕·청원 4개 구"),
            ("급속 충전소", f"{c['fastStations']}곳", f"급속 충전기 {fmt(c['fast'])}기"),
            ("완속만 있는 곳", f"{fmt(c['slowOnly'])}곳", f"완속 충전기 {fmt(c['slow'])}기"),
            ("전체 충전기", f"{fmt(c['chargers'])}기", f"급속 {fmt(c['fast'])}·완속 {fmt(c['slow'])}·기타 {c['other']}"),
        ],
        "intro": [
            f"<p>청주시 전기차 충전소는 모두 <b>{fmt(c['total'])}곳</b>, 설치된 충전기는 <b>{fmt(c['chargers'])}기</b>입니다. "
            f"이 중 급속 충전기가 1기 이상 있는 곳이 {c['fastStations']}곳(급속 {fmt(c['fast'])}기), 완속 충전기만 있는 곳이 {fmt(c['slowOnly'])}곳(완속 {fmt(c['slow'])}기)입니다. "
            f"구별로는 흥덕구 {fmt(by_gu.get('흥덕구', 0))}곳, 서원구 {fmt(by_gu.get('서원구', 0))}곳, 청원구 {fmt(by_gu.get('청원구', 0))}곳, 상당구 {fmt(by_gu.get('상당구', 0))}곳 순입니다.</p>",
            f"<p>급속 충전기가 많은 곳은 공영차고지·대형마트·주차장처럼 차량이 오래 머무는 장소에 몰려 있습니다. "
            f"표의 급속·완속 개수는 충전소에 등록된 충전기 기준이며, 실제 사용 가능 여부는 충전 사업자 앱에서 확인하세요. "
            f"주유소·LPG 가격은 <a href=\"/gas/\">청주 최저가 주유소 페이지</a>, 수소충전소는 <a href=\"/gas/h2/\">청주 수소충전소 페이지</a>에 있습니다.</p>",
        ],
        "sections": [
            sec("by-gu", "구별 전기차 충전소 현황",
                table(["구", "충전소", "급속 충전소", "급속 충전기", "완속 충전기", "전체 충전기"], gu_rows, num_cols=(1, 2, 3, 4, 5)),
                note=f"{ko_date(ev_doc['updated'])} 기준"),
            sec("fast-top", "급속 충전기 많은 충전소 TOP 15",
                table(["순위", "충전소", "구·동", "급속", "완속", "주소"], top_rows, num_cols=(3, 4)),
                note="급속 충전기 수가 많은 순서이고, 같으면 전체 충전기 수가 많은 순서입니다."),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 급속 충전기 많은 전기차 충전소 TOP 10", "items": il_items, "desc": True},
        "related": [
            ("/gas/", "청주 최저가 주유소·LPG", f"{gas_counts['total']}곳 · 휘발유 1,757원~"),
            ("/gas/h2/", "청주 수소충전소", f"{h2_counts['total']}곳 · 9,200원~"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
        ],
        "source": "공공 전기차 충전소 정보를 바탕으로 청주픽이 정리했습니다.",
        "disclaimer": "충전기 고장·운영시간·요금은 바뀔 수 있으니 이용 전 충전 사업자 앱에서 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 3) /gas/h2/ — 청주 수소충전소
# ══════════════════════════════════════════════════════════════
def build_h2():
    items = sorted(h2_items, key=lambda x: (x.get("price") is None, x.get("price") or 0, x.get("name", "")))
    priced_items = [x for x in items if x.get("price") is not None]
    lo, hi = priced_items[0], priced_items[-1]
    by_gu = h2_counts.get("byGu", {})
    rows = []
    for x in items:
        hours = x.get("hoursText")
        if not hours:
            hs = x.get("hours") or {}
            parts = []
            for k in ("mon", "sat", "sun"):
                v = hs.get(k)
                if v and len(v) >= 2:
                    parts.append(f"{v[0]}~{v[1]}")
            hours = " / ".join(dict.fromkeys(parts)) or "—"
        rows.append([
            f"<b>{esc(x['name'])}</b><br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
            esc(f"{x.get('gu', '')} {x.get('dong', '')}".strip()),
            f"<b>{fmt(x['price'])}원</b>" if x.get("price") is not None else "—",
            f"{fmt(x['busPrice'])}원" if x.get("busPrice") is not None else "—",
            esc(hours),
            esc(x.get("phone", "") or "—"),
        ])
    remaining = price_text = f"{fmt(lo['price'])}원~{fmt(hi['price'])}원"
    faq = [
        ("청주 수소 가격은 얼마인가요?",
         f"{ko_date(h2_doc['updated'])} 기준 청주 수소충전소 {h2_counts['total']}곳의 승용차 판매가격은 {price_text}입니다. 가장 싼 곳은 {lo['name']} {fmt(lo['price'])}원이고, 가장 비싼 곳은 {hi['name']} {fmt(hi['price'])}원입니다."),
        ("청주 수소충전소는 어디에 있나요?",
         f"흥덕구 {by_gu.get('흥덕구', 0)}곳(신대동·옥산면·석소동·송절동), 청원구 {by_gu.get('청원구', 0)}곳(내수읍·오창읍), 상당구 {by_gu.get('상당구', 0)}곳(문의면), 서원구 {by_gu.get('서원구', 0)}곳(남이면)입니다."),
        ("청주 수소충전소 운영시간은 어떻게 되나요?",
         " | ".join(f"{x['name']}: {x.get('hoursText') or '운영시간 확인 필요'}" for x in items[:4]) + " 등입니다. 공휴일·점검으로 달라질 수 있으니 방문 전 전화로 확인하세요."),
        ("버스·트럭도 수소를 넣을 수 있나요?",
         "표의 '버스 가격'은 해당 충전소가 버스 판매가를 공개한 경우입니다. 이용 가능 차량은 '승용/버스/트럭'처럼 표에 적어 두었으니 확인 후 방문하세요."),
    ]
    il_items = [{
        "name": f"{x['name']} {fmt(x['price'])}원" if x.get("price") is not None else x["name"],
        "url": f"{SITE}/#/gas?prod=h2",
        "description": f"{x.get('gu', '')} {x.get('dong', '')} · {x.get('hoursText') or ''}".strip(" ·"),
    } for x in items]
    return {
        "path": "gas/h2/", "url": SITE + "/gas/h2/", "updated": h2_doc["updated"],
        "title": f"청주 수소충전소 {h2_counts['total']}곳 가격·위치·운영시간 총정리 ({fmt(lo['price'])}원~) | 청주픽",
        "desc": f"청주 수소충전소 {h2_counts['total']}곳의 수소 가격과 위치, 운영시간을 정리했습니다. {ko_date(h2_doc['updated'])} 기준 승용차 가격은 {price_text}이며 흥덕구 {by_gu.get('흥덕구', 0)}곳·청원구 {by_gu.get('청원구', 0)}곳·상당구 {by_gu.get('상당구', 0)}곳·서원구 {by_gu.get('서원구', 0)}곳입니다. 최저가는 {lo['name']} {fmt(lo['price'])}원입니다.",
        "ogdesc": f"청주 수소충전소 {h2_counts['total']}곳 가격·위치·운영시간. {h2_doc['updated']} 기준 {price_text}, 흥덕구 {by_gu.get('흥덕구', 0)}곳·청원구 {by_gu.get('청원구', 0)}곳·상당구 {by_gu.get('상당구', 0)}곳·서원구 {by_gu.get('서원구', 0)}곳.",
        "keywords": "청주 수소충전소, 청주 수소 가격, 청주 수소차, 수소충전소 위치, 청주 자원순환 수소충전소, 하이버스 청주송절, 청주 수소 넥쏘, 청주픽",
        "kicker": "💧 청주 수소충전소",
        "h1": f"청주 수소충전소 {h2_counts['total']}곳 가격·위치 총정리",
        "lead": f"청주에서 운영 중인 수소충전소 {h2_counts['total']}곳의 승용차·버스 가격, 주소, 운영시간을 한 표에 정리했습니다. {ko_date(h2_doc['updated'])} 확인 기준입니다.",
        "meta_line": f"수소충전소 {h2_counts['total']}곳 · {fmt(lo['price'])}원~{fmt(hi['price'])}원 · {h2_doc['updated']} 기준",
        "cta_href": "/#/gas?prod=h2", "cta_label": "청주픽 메인에서 수소충전소 보기 →",
        "hd_meta": f"수소충전소 {h2_counts['total']}곳 · {h2_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("주유소·충전소", SITE + "/gas/"), ("수소충전소", SITE + "/gas/h2/")],
        "tiles": [
            ("수소충전소", f"{h2_counts['total']}곳", f"상당 {by_gu.get('상당구', 0)}·서원 {by_gu.get('서원구', 0)}·흥덕 {by_gu.get('흥덕구', 0)}·청원 {by_gu.get('청원구', 0)}"),
            ("최저 가격", f"{fmt(lo['price'])}원", lo["name"]),
            ("최고 가격", f"{fmt(hi['price'])}원", hi["name"]),
            ("흥덕구", f"{by_gu.get('흥덕구', 0)}곳", "청주에서 가장 많음"),
        ],
        "intro": [
            f"<p>청주 수소충전소는 모두 <b>{h2_counts['total']}곳</b>입니다. 흥덕구에 {by_gu.get('흥덕구', 0)}곳으로 가장 많고 청원구 {by_gu.get('청원구', 0)}곳, 상당구 {by_gu.get('상당구', 0)}곳, 서원구 {by_gu.get('서원구', 0)}곳입니다. "
            f"승용차 가격은 {price_text}이고 충전소마다 차이가 있습니다. 가장 싼 곳은 <b>{lo['name']}</b> {fmt(lo['price'])}원, 가장 비싼 곳은 {hi['name']} {fmt(hi['price'])}원입니다.</p>",
            f"<p>수소 판매가격과 운영시간은 충전소 사정에 따라 바뀔 수 있으며, 버스·트럭 등 승용 외 차량은 별도 가격을 받는 곳이 있습니다. "
            f"방문 전 표의 전화번호로 운영 여부를 확인하세요. 전기차 충전소는 <a href=\"/gas/ev/\">{fmt(ev_counts['total'])}곳</a>, 주유소는 <a href=\"/gas/\">{gas_counts['total']}곳</a>에서 볼 수 있습니다.</p>",
        ],
        "sections": [
            sec("stations", f"청주 수소충전소 {h2_counts['total']}곳 가격·운영시간",
                table(["충전소·주소", "구·동", "승용 가격", "버스 가격", "운영시간", "전화"], rows, num_cols=(2, 3)),
                note=f"{ko_date(h2_doc['updated'])} 확인 기준 · 가격은 1kg당 · 운영시간은 충전소 사정에 따라 달라질 수 있음"),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 수소충전소 목록 (가격 낮은 순)", "items": il_items},
        "related": [
            ("/gas/", "청주 최저가 주유소·LPG", f"{gas_counts['total']}곳 · 휘발유 1,757원~"),
            ("/gas/ev/", "청주 전기차 충전소", f"{fmt(ev_counts['total'])}곳 · 충전기 {fmt(ev_counts['chargers'])}기"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
        ],
        "source": "수소충전소 가격·운영시간 공개 정보를 바탕으로 청주픽이 정리했습니다.",
        "disclaimer": "수소 가격과 운영시간은 충전소 사정에 따라 바뀔 수 있으니 방문 전 전화로 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 4) /bus/ — 청주 버스 첫차·막차 119개 노선
# ══════════════════════════════════════════════════════════════
def build_bus():
    groups = Counter(x.get("group") for x in bus_items)
    order = {g: i for i, g in enumerate(BUS_GROUP_ORDER)}
    items = sorted(bus_items, key=lambda x: (order.get(x.get("group"), 99), str(x.get("no", ""))))
    rows = []
    for x in items:
        rng = f"{esc(x.get('from', '—'))} → {esc(x.get('to', '—'))}"
        rows.append([
            f"<b>{esc(x.get('no', ''))}</b>",
            f"<span class=\"sx-pill\">{esc(BUS_GROUP.get(x.get('group'), x.get('type', '')))}</span>",
            rng,
            esc(x.get("first") or "—"),
            esc(x.get("last") or "—"),
            esc(x.get("interval") or "—"),
        ])
    grp_rows = []
    for g in BUS_GROUP_ORDER:
        xs = [x for x in bus_items if x.get("group") == g]
        fst = sorted([x["first"] for x in xs if x.get("first")])
        lst = sorted([x["last"] for x in xs if x.get("last")])
        grp_rows.append([
            f'<a href="/bus/{g}/"><b>{BUS_GROUP[g]}</b></a>', f"{len(xs)}개",
            esc(fst[0]) if fst else "—", esc(lst[-1]) if lst else "—",
        ])
    # 주요 노선 FAQ용
    def route(no):
        return next((x for x in bus_items if str(x.get("no")) == no), None)
    r109 = route("109")
    r747 = route("747")
    call = next((x for x in bus_items if x.get("group") == "call"), None)
    tips = bus_doc.get("tips") or []
    faq = []
    if r109:
        faq.append(("109번 버스 첫차·막차는 언제인가요?",
                    f"109번 급행은 {r109['from']}에서 {r109.get('first')}에 첫차가 출발하고 막차는 {r109.get('last')}입니다. 배차 간격은 {r109.get('interval')}이며, {r109.get('to')}까지 운행합니다."))
    if r747:
        faq.append(("청주공항·오송역 가는 747번 버스는?",
                    f"747번 급행은 {r747['from']}에서 {r747.get('first')} 첫차, {r747.get('last')} 막차로 {r747.get('to')}까지 운행합니다. 배차 간격은 {r747.get('interval')}입니다."))
    faq.append(("청주 버스 노선은 모두 몇 개인가요?",
                f"청주픽에 정리된 노선은 {n_bus}개입니다. 급행·공항 {groups.get('express', 0)}개, 광역(세종·대전) {groups.get('metro', 0)}개, 간선 {groups.get('trunk', 0)}개, 지선·읍면 {groups.get('branch', 0)}개, 순환 {groups.get('circle', 0)}개, 청주콜버스 {groups.get('call', 0)}개입니다."))
    if call:
        faq.append(("청주콜버스는 어떻게 이용하나요?",
                    f"청주콜버스는 정해진 노선 없이 부르면 오는 수요응답형 버스입니다. {str(call.get('note', '')).replace('정해진 노선 없이 부르면 오는 버스. ', '')} 요금은 {call.get('fare', '')}이고 전화번호는 {call.get('phone', '')}입니다."))
    faq.append(("첫차·막차는 정류장마다 같은가요?",
                "표의 첫차·막차는 기점 출발 시각입니다. 중간 정류장에서는 5~20분 더 늦게 지나가니 실시간 도착 정보를 함께 확인하세요."))
    il_items = []
    for x in items:
        if x.get("group") in ("express", "metro"):
            il_items.append({
                "name": f"{x.get('no')}번 {BUS_GROUP.get(x.get('group'), '')} ({x.get('from')}→{x.get('to')})",
                "url": f"{SITE}/#/bus",
                "description": f"첫차 {x.get('first') or '—'} · 막차 {x.get('last') or '—'} · {x.get('interval') or '배차 미정'}",
            })
    return {
        "path": "bus/", "url": SITE + "/bus/", "updated": bus_doc["updated"],
        "title": f"청주 버스 {n_bus}개 노선 첫차·막차 총정리 (급행·광역·간선·콜버스) | 청주픽",
        "desc": f"청주 시내버스 {n_bus}개 노선(급행·공항 {groups.get('express', 0)}, 광역 {groups.get('metro', 0)}, 간선 {groups.get('trunk', 0)}, 지선·읍면 {groups.get('branch', 0)}, 순환 {groups.get('circle', 0)}, 콜버스 {groups.get('call', 0)})의 첫차·막차·배차 간격을 정리했습니다. 109번·747번 등 주요 노선과 청주콜버스 운행 권역·요금·전화번호를 한눈에.",
        "ogdesc": f"청주 버스 {n_bus}개 노선의 첫차·막차·배차 간격. 급행·공항 {groups.get('express', 0)}, 광역 {groups.get('metro', 0)}, 간선 {groups.get('trunk', 0)}, 지선 {groups.get('branch', 0)}, 순환 {groups.get('circle', 0)}, 콜버스 {groups.get('call', 0)}개 노선 정리.",
        "keywords": "청주 버스, 청주 버스 노선, 청주 버스 첫차, 청주 버스 막차, 청주 시내버스, 109번 버스, 747번 버스, 청주콜버스, 청주 버스 시간표, 청주픽",
        "kicker": "🚌 청주 버스 첫차·막차",
        "h1": f"청주 버스 {n_bus}개 노선 첫차·막차 총정리",
        "lead": f"청주 시내버스 {n_bus}개 노선의 기점 첫차·막차와 배차 간격을 정리했습니다. 급행·공항, 광역(세종·대전), 간선, 지선·읍면, 순환, 콜버스까지 한 표에서 확인하세요.",
        "meta_line": f"버스 노선 {n_bus}개 · {ko_date(bus_doc['updated'])} 기준 · 첫차·막차는 기점 출발 시각",
        "cta_href": "/#/bus", "cta_label": "청주픽 메인에서 버스 노선 검색하기 →",
        "hd_meta": f"버스 {n_bus}개 노선 · {bus_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("버스정보", SITE + "/bus/")],
        "tiles": [
            ("버스 노선", f"{n_bus}개", f"시내버스 {n_bus - groups.get('call', 0)} + 콜버스 {groups.get('call', 0)}"),
            ("급행·공항", f"{groups.get('express', 0)}개", "109·509·747·747(단)"),
            ("광역(세종·대전)", f"{groups.get('metro', 0)}개", "18·1003·B3 등"),
            ("간선", f"{groups.get('trunk', 0)}개", "청주 시내 간선 노선"),
        ],
        "intro": [
            f"<p>청주 시내버스는 급행·공항 {groups.get('express', 0)}개, 광역(세종·대전) {groups.get('metro', 0)}개, 간선 {groups.get('trunk', 0)}개, 지선·읍면 {groups.get('branch', 0)}개, 순환 {groups.get('circle', 0)}개, 청주콜버스 {groups.get('call', 0)}개로 모두 <b>{n_bus}개 노선</b>입니다. "
            f"표의 첫차·막차는 기점 출발 시각이고, 배차 간격은 평균값입니다.</p>",
            f"<p>청주픽 버스 탭에서는 노선 번호나 동네 이름(예: 747, 오창, 문의)으로 검색하고 즐겨찾기할 수 있습니다. "
            f"실시간 도착은 청주시 BIS(dcbis.go.kr)나 카카오맵·네이버지도에서 노선번호로 확인하세요. "
            f"청주콜버스는 남일면을 제외한 모든 읍·면에서 운행하며 마지막 호출은 21:30입니다(콜센터 {bus_doc.get('callPhone', '')}).</p>",
        ],
        "sections": [
            sec("groups", "노선 종류별 현황",
                table(["구분", "노선 수", "가장 이른 첫차", "가장 늦은 막차"], grp_rows, num_cols=(1, 2, 3))),
            sec("group-links", "노선 종류별 페이지",
                '<div class="sx-grid">' + "".join(
                    f'<a href="/bus/{g}/"><b>{BUS_GROUP[g]}{"" if g == "call" else " 버스"}</b>'
                    f'<span>{len([x for x in bus_items if x.get("group") == g])}개 노선</span></a>'
                    for g in BUS_GROUP_ORDER
                ) + "</div>"),
            sec("all-routes", f"청주 버스 {n_bus}개 노선 첫차·막차 전체 목록",
                table(["번호", "구분", "기점 → 종점", "첫차", "막차", "배차"], rows),
                note=f"{ko_date(bus_doc['updated'])} 확인 기준 · 기점 출발 시각 · 노선 개편에 따라 달라질 수 있음"),
            sec("tips", "버스 이용 팁", ul_html([esc(t) for t in tips])),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 급행·광역 버스 노선", "items": il_items},
        "related": [
            ("/gas/", "청주 최저가 주유소·LPG", f"{gas_counts['total']}곳 · 휘발유 1,757원~"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/news/", "청주 소식·혜택", f"{n_news}건 · 개발·청약·행사"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건 · 2027.01~2027.02"),
        ],
        "source": "국토교통부 대중교통정보(TAGO) 기반 공개 노선 데이터와 청주시 공개 정보를 바탕으로 정리했습니다.",
        "disclaimer": "첫차·막차와 배차 간격은 노선 개편·교통 상황에 따라 달라질 수 있으니 실시간 도착 정보를 함께 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 5) /benefits/ — 청주 할인·이벤트
# ══════════════════════════════════════════════════════════════
def build_benefits():
    cats = Counter(b.get("category") for b in ben_items)
    order = {c: i for i, c in enumerate(BEN_CAT_ORDER)}
    items = sorted(ben_items, key=lambda b: (order.get(b.get("category"), 99), b.get("brand", ""), b.get("title", "")))
    cat_rows = []
    for c in BEN_CAT_ORDER:
        xs = [b for b in ben_items if b.get("category") == c]
        if not xs:
            continue
        cat_rows.append([
            f'<a href="/benefits/{c}/"><b>{BEN_CAT[c]}</b></a>', f"{len(xs)}건",
            f'<a href="/#/benefits?bcat={c}">청주픽에서 보기 →</a>',
        ])
    cheongju = [b for b in ben_items if b.get("category") == "cheongju"]
    cheongju_cards = []
    for b in cheongju:
        cheongju_cards.append(
            '<article class="sx-card">'
            f'<h3>{esc(b.get("emoji", ""))} {esc(b.get("title", ""))}</h3>'
            f'<div class="sx-cmeta">{esc(b.get("brand", ""))} · {esc(b.get("badge", ""))} · {esc(b.get("period", ""))}</div>'
            f'<p>{esc(b.get("summary", ""))}</p>'
            f'<p>{esc(b.get("condition", ""))}</p>'
            f'<p><a href="{esc(b.get("url", ""))}" target="_blank" rel="noopener noreferrer">공식 안내 보기 ↗</a></p>'
            "</article>"
        )
    rows = []
    for b in items:
        rows.append([
            f"<span class=\"sx-pill\">{esc(BEN_CAT.get(b.get('category'), b.get('category', '')))}</span>",
            esc(b.get("brand", "")),
            f"<b>{esc(b.get('title', ''))}</b><br><span class=\"sx-muted\">{esc(b.get('badge', ''))} · {esc(b.get('period', ''))}</span>",
            f'<a href="{esc(b.get("url", ""))}" target="_blank" rel="noopener noreferrer">원문 ↗</a>',
        ])
    xmas = [b for b in ben_items if "크리스마스" in (b.get("title", "") + b.get("summary", ""))]
    faq = [
        ("청주에서만 받을 수 있는 혜택은 무엇인가요?",
         ", ".join(f"{b.get('brand')} {b.get('badge')}" for b in cheongju) + f" 등 {len(cheongju)}건입니다. 청주페이 인센티브, 착한가격업소 20% 적립, 청주시립미술관·고인쇄박물관·청주랜드 할인 등이 있습니다."),
        ("크리스마스 시즌 할인은 몇 건인가요?",
         f"제목이나 요약에 크리스마스가 포함된 혜택은 {len(xmas)}건입니다. " + ", ".join(b.get("brand", "") for b in xmas[:5]) + " 등의 공식 행사를 확인하세요."),
        ("할인 정보는 언제 갱신되나요?",
         f"이 페이지는 {ko_date(ben_doc['updated'])} 기준이며, 청주픽은 매주 월·목요일에 종료된 이벤트를 정리하고 새 혜택을 보강합니다."),
        ("쿠폰·할인은 중복 적용되나요?",
         "이벤트마다 조건이 다릅니다. 표의 기간·조건과 각 공식 안내를 확인하고, 중복 적용 가능 여부는 매장·앱 안내를 따라 주세요."),
    ]
    il_items = []
    for b in cheongju + [b for b in items if b.get("category") != "cheongju"][:6]:
        il_items.append({
            "name": b.get("title", ""),
            "url": b.get("url", SITE + "/#/benefits"),
            "description": clip(f"{b.get('brand', '')} · {b.get('badge', '')} · {b.get('period', '')}", 120),
        })
    return {
        "path": "benefits/", "url": SITE + "/benefits/", "updated": ben_doc["updated"],
        "title": f"청주 할인·이벤트 {n_ben}건 총정리 (청주페이·배달앱·프랜차이즈) | 청주픽",
        "desc": f"청주에서 지금 받을 수 있는 할인·이벤트 {n_ben}건을 정리했습니다. 청주전용 {cats.get('cheongju', 0)}건, 배달앱 {cats.get('delivery', 0)}건, 프랜차이즈 {cats.get('franchise', 0)}건, 편의점 {cats.get('cvs', 0)}건, 통신사 {cats.get('telecom', 0)}건, 올리브영 {cats.get('oliveyoung', 0)}건. 기간·조건과 공식 원문 링크를 함께 확인하세요.",
        "ogdesc": f"청주 할인·이벤트 {n_ben}건 총정리. 청주전용 {cats.get('cheongju', 0)}·배달앱 {cats.get('delivery', 0)}·프랜차이즈 {cats.get('franchise', 0)}·편의점 {cats.get('cvs', 0)}·통신사 {cats.get('telecom', 0)}·올리브영 {cats.get('oliveyoung', 0)}건. {ben_doc['updated']} 기준.",
        "keywords": "청주 할인, 청주 이벤트, 청주페이, 착한가격업소, 청주 배달앱 할인, 청주 프랜차이즈 할인, 청주 편의점 행사, 청주 통신사 할인, 청주픽",
        "kicker": "🏷️ 청주 할인·이벤트",
        "h1": f"청주 할인·이벤트 {n_ben}건 총정리",
        "lead": f"청주시·청주페이·시설 할인부터 배달앱·프랜차이즈·편의점·통신사 행사까지, {ko_date(ben_doc['updated'])} 기준으로 확인한 {n_ben}건을 모았습니다. 기간과 조건을 확인하고 결제 전 공식 안내를 한 번 더 봐 주세요.",
        "meta_line": f"할인·이벤트 {n_ben}건 · {ben_doc['updated']} 기준 · 매주 월·목 갱신",
        "cta_href": "/#/benefits", "cta_label": "청주픽 메인에서 할인·이벤트 보기 →",
        "hd_meta": f"할인·이벤트 {n_ben}건 · {ben_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("할인·이벤트", SITE + "/benefits/")],
        "tiles": [
            ("할인·이벤트", f"{n_ben}건", f"{ben_doc['updated']} 기준"),
            ("청주전용", f"{cats.get('cheongju', 0)}건", "청주페이·시설·전통시장"),
            ("프랜차이즈", f"{cats.get('franchise', 0)}건", "피자헛·세븐일레븐 등"),
            ("배달앱·편의점", f"{cats.get('delivery', 0) + cats.get('cvs', 0)}건", f"배달앱 {cats.get('delivery', 0)}·편의점 {cats.get('cvs', 0)}"),
        ],
        "intro": [
            f"<p>{ko_date(ben_doc['updated'])} 기준으로 확인한 청주 할인·이벤트는 모두 <b>{n_ben}건</b>입니다. "
            f"청주전용 {cats.get('cheongju', 0)}건, 배달앱 {cats.get('delivery', 0)}건, 프랜차이즈 {cats.get('franchise', 0)}건, 편의점 {cats.get('cvs', 0)}건, 통신사 {cats.get('telecom', 0)}건, 올리브영 {cats.get('oliveyoung', 0)}건입니다.</p>",
            f"<p>청주시청 보도자료와 각 브랜드·앱 공식 공지를 확인한 내용만 담았습니다. 기간·대상·재고는 바뀔 수 있으니 결제 전에 공식 안내를 확인하고, "
            f"청주픽 메인 탭에서 분야별로 골라 볼 수도 있습니다. 쿠팡 특가는 <a href=\"/deals/\">오늘의 쿠팡 특가</a> 페이지에 따로 정리했습니다.</p>",
        ],
        "sections": [
            sec("categories", "분야별 할인·이벤트",
                table(["분야", "건수", "청주픽에서 보기"], cat_rows, num_cols=(1,))),
            sec("cheongju", f"청주전용 혜택 {len(cheongju)}건", '<div class="sx-cards">' + "".join(cheongju_cards) + "</div>",
                note="청주 지역에서만 받을 수 있거나 청주시·청주 시설이 운영하는 혜택입니다."),
            sec("all", f"전체 할인·이벤트 {n_ben}건 목록",
                table(["분야", "브랜드", "혜택·기간", "원문"], rows),
                note=f"{ben_doc['updated']} 기준 · 기간·조건은 공식 안내를 확인하세요"),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 할인·이벤트 주요 항목", "items": il_items},
        "related": [
            ("/deals/", "오늘의 쿠팡 특가", f"{n_deals}건 · 최대 70% 할인"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건 · 2027.01~2027.02"),
            ("/news/", "청주 소식·혜택", f"{n_news}건"),
            ("/gas/", "청주 최저가 주유소", f"{gas_counts['total']}곳 · 휘발유 1,757원~"),
        ],
        "source": "청주시청 보도자료·시설 홈페이지, 각 배달앱·프랜차이즈·편의점·마트·통신사 공식 공지와 보도자료를 확인해 정리했습니다.",
        "disclaimer": "혜택은 기간·대상·재고에 따라 달라질 수 있으니 결제 전에 각 공식 안내를 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 6) /festivals/ — 전국 축제·행사
# ══════════════════════════════════════════════════════════════
def build_festivals():
    kinds = Counter(f.get("kind") for f in fest_items)
    regions = Counter(f.get("region") for f in fest_items)
    free = sum(1 for f in fest_items if "무료" in (f.get("fee") or ""))
    chungbuk = sorted([f for f in fest_items if f.get("region") == "chungbuk"], key=lambda f: f.get("start", ""))
    soon = sorted(fest_items, key=lambda f: (f.get("start", ""), f.get("end", "")))[:30]
    kind_rows = [[f"<b>{esc(k)}</b>", f"{v}건"] for k, v in kinds.most_common()]
    region_rows = [[f"<b>{esc(PROV_KO.get(k, k))}</b>", f"{v}건"] for k, v in regions.most_common()]
    cb_rows = []
    for f in chungbuk:
        link = f.get("link") or ""
        name = esc(f.get("name", ""))
        if link.startswith("http"):
            name = f'<a href="{esc(link)}" target="_blank" rel="noopener noreferrer">{name}</a>'
        cb_rows.append([
            name, esc(f.get("area", "")), esc(f.get("place", "") or f.get("addr", "")),
            esc(f"{f.get('start', '')} ~ {f.get('end', '')}"), esc(f.get("fee", "") or "—"),
            esc(f.get("kind", "") or "—"),
        ])
    soon_rows = []
    for f in soon:
        link = f.get("link") or ""
        name = esc(f.get("name", ""))
        if link.startswith("http"):
            name = f'<a href="{esc(link)}" target="_blank" rel="noopener noreferrer">{name}</a>'
        soon_rows.append([
            name, esc(f.get("area", "")),
            esc(f"{f.get('start', '')} ~ {f.get('end', '')}"),
            esc(f.get("fee", "") or "—"), esc(f.get("kind", "") or "—"),
        ])
    faq = [
        ("청주·충북 축제는 무엇이 있나요?",
         ", ".join(f.get("name", "") for f in chungbuk) + f" 등 충북 지역 {len(chungbuk)}건입니다."),
        ("무료로 즐길 수 있는 축제는 몇 건인가요?",
         f"입장료에 무료가 포함된 축제는 {free}건입니다. 일부 체험만 유료인 축제도 있으니 방문 전 공식 안내를 확인하세요."),
        ("빛·눈·해맞이 축제는 몇 건인가요?",
         f"빛 축제가 {kinds.get('빛', 0)}건, 눈·얼음 축제가 {kinds.get('눈·얼음', 0)}건, 해맞이 행사가 {kinds.get('해맞이', 0)}건입니다. 일정은 표의 기간을 확인하세요."),
        ("축제 데이터 기준일은 언제인가요?",
         f"{ko_date(fest_doc['updated'])} 확인 기준이며, {fest_doc.get('range', '')} 범위의 축제를 담았습니다. 일정은 주최 측 사정으로 바뀔 수 있습니다."),
    ]
    il_items = []
    for f in chungbuk + [f for f in soon if f not in chungbuk][:13]:
        il_items.append({
            "name": f.get("name", ""),
            "url": f.get("link") if str(f.get("link", "")).startswith("http") else SITE + "/#/festivals",
            "description": clip(f"{f.get('area', '')} · {f.get('start', '')}~{f.get('end', '')} · {f.get('fee', '')}", 120),
        })
    return {
        "path": "festivals/", "url": SITE + "/festivals/", "updated": fest_doc["updated"],
        "title": f"전국 축제·행사 {n_fest}건 총정리 ({fest_doc.get('range', '2027년 1월 ~ 2027년 2월')}) | 청주픽",
        "desc": f"{fest_doc.get('range', '2027년 1월 ~ 2027년 2월')} 전국 축제·행사 {n_fest}건을 지역·기간·입장료별로 정리했습니다. 크리스마스 {kinds.get('크리스마스', 0)}건, 빛 축제 {kinds.get('빛', 0)}건, 해맞이 {kinds.get('해맞이', 0)}건, 눈·얼음 {kinds.get('눈·얼음', 0)}건. 청주·충북 {len(chungbuk)}건과 무료 축제 {free}건도 함께 확인하세요.",
        "ogdesc": f"{fest_doc.get('range', '2027년 1월 ~ 2027년 2월')} 전국 축제·행사 {n_fest}건. 크리스마스 {kinds.get('크리스마스', 0)}·빛 {kinds.get('빛', 0)}·해맞이 {kinds.get('해맞이', 0)}·눈·얼음 {kinds.get('눈·얼음', 0)}건, 청주·충북 {len(chungbuk)}건, 무료 {free}건.",
        "keywords": "전국 축제, 2027년 1월 축제, 2월 축제, 겨울 축제, 해맞이, 빛 축제, 눈축제, 청주 축제, 충북 축제, 청주 눈썰매장, 청주픽",
        "kicker": f"🎉 {fest_doc.get('range', '2027년 1월 ~ 2027년 2월')}",
        "h1": f"전국 축제·행사 {n_fest}건 총정리",
        "lead": f"{fest_doc.get('range', '2027년 1월 ~ 2027년 2월')}에 열리는 전국 축제·행사를 지역과 종류, 기간, 입장료 기준으로 정리했습니다. 청주·충북 축제 {len(chungbuk)}건과 무료로 즐길 수 있는 축제도 표로 모았습니다.",
        "meta_line": f"축제·행사 {n_fest}건 · {fest_doc.get('range', '')} · {fest_doc['updated']} 기준",
        "cta_href": "/#/festivals", "cta_label": "청주픽 메인에서 축제 지도 보기 →",
        "hd_meta": f"축제·행사 {n_fest}건 · {fest_doc.get('range', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("축제·행사", SITE + "/festivals/")],
        "tiles": [
            ("축제·행사", f"{n_fest}건", "2027.01~2027.02"),
            ("눈·얼음", f"{kinds.get('눈·얼음', 0)}건", "겨울 시즌"),
            ("해맞이", f"{kinds.get('해맞이', 0)}건", "2027년 1월"),
            ("충북·청주", f"{len(chungbuk)}건", "충북 지역"),
        ],
        "intro": [
            f"<p>{ko_date(fest_doc['updated'])} 기준으로 확인한 {fest_doc.get('range', '')} 전국 축제·행사는 모두 <b>{n_fest}건</b>입니다. "
            f"크리스마스 {kinds.get('크리스마스', 0)}건, 빛 축제 {kinds.get('빛', 0)}건, 해맞이 {kinds.get('해맞이', 0)}건, 문화 {kinds.get('문화', 0)}건, 가족 {kinds.get('가족', 0)}건, 눈·얼음 {kinds.get('눈·얼음', 0)}건, 먹거리 {kinds.get('먹거리', 0)}건, 전통 {kinds.get('전통', 0)}건입니다.</p>",
            f"<p>충북 지역 축제·행사는 {len(chungbuk)}건으로, {esc(', '.join(x.get('name', '') for x in chungbuk[:4]))} 등이 포함됩니다. "
            f"입장료에 무료가 포함된 축제는 {free}건입니다. 일정과 장소는 주최 측 공지에 따라 바뀔 수 있으니 방문 전 공식 안내를 확인하세요. "
            f"청주 지역 소식은 <a href=\"/news/\">청주 소식·혜택</a> 페이지와 함께 보면 좋습니다.</p>",
        ],
        "sections": [
            sec("chungbuk", f"충북·청주 축제·행사 {len(chungbuk)}건",
                table(["축제·행사", "지역", "장소", "기간", "입장료", "종류"], cb_rows),
                note=f"{ko_date(fest_doc['updated'])} 기준"),
            sec("kinds", "종류별·지역별 축제 현황",
                table(["종류", "건수"], kind_rows, num_cols=(1,))
                + '<div style="height:10px"></div>'
                + table(["지역", "건수"], region_rows, num_cols=(1,))),
            sec("soon", "축제·행사 30선 (시작일 순)",
                table(["축제·행사", "지역", "기간", "입장료", "종류"], soon_rows),
                note="시작일이 빠른 순서 30건입니다."),
        ],
        "faq": faq,
        "itemlist": {"name": "충북·청주 및 다가오는 축제·행사", "items": il_items},
        "related": [
            ("/news/", "청주 소식·혜택", f"{n_news}건 · 개발·청약·행사"),
            ("/news/cheongyak/", "청주 청약·분양 일정", f"{n_cy}건 · 2026.12~2027.05"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/deals/", "오늘의 쿠팡 특가", f"{n_deals}건"),
        ],
        "source": "주최 측 공지와 공공데이터·한국관광공사 축제 정보를 바탕으로 정리했습니다.",
        "disclaimer": "축제 일정·장소·입장료는 주최 측 사정과 날씨에 따라 바뀔 수 있으니 방문 전 공식 안내를 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 7) /news/ — 청주 소식·혜택 + 8) /news/cheongyak/ — 청약·분양
# ══════════════════════════════════════════════════════════════
def build_news_common():
    cats = Counter(n.get("cat") for n in news)
    dev = [n for n in news if n.get("dev")]
    dev_conf = [n for n in dev if n.get("dev") == "confirmed"]
    dev_plan = [n for n in dev if n.get("dev") == "planned"]
    return cats, dev, dev_conf, dev_plan


def news_card(n):
    meta = [esc(n.get("date", "")), esc(n.get("cat", ""))]
    if n.get("dev"):
        meta.append("개발 확정" if n.get("dev") == "confirmed" else "개발 예정")
    if n.get("kind"):
        meta.append(CY_KIND.get(n.get("kind"), "청약"))
    links = []
    for lk, lb in (("link", "linkLabel"), ("link2", "link2Label")):
        if str(n.get(lk, "")).startswith("http"):
            links.append(f'<a href="{esc(n[lk])}" target="_blank" rel="noopener noreferrer">{esc(n.get(lb) or "원문 보기")} ↗</a>')
    link_html = f'<p>{" · ".join(links)}</p>' if links else ""
    return (
        '<article class="sx-card">'
        f'<h3>{esc(n.get("title", ""))}</h3>'
        f'<div class="sx-cmeta">{" · ".join(meta)}</div>'
        f'<p>{esc(n.get("summary", ""))}</p>'
        + (f'<div class="sx-cmeta">{esc(n["meta"])}</div>' if n.get("meta") else "")
        + link_html
        + "</article>"
    )


def build_news():
    cats, dev, dev_conf, dev_plan = build_news_common()
    other = [n for n in news if not n.get("dev") and not n.get("kind")]
    order = ["개발", "청약", "전시", "공연", "행사", "혜택", "생활"]
    cat_rows = [[f"<b>{esc(k)}</b>", f"{v}건"] for k, v in cats.most_common()]
    sections = [sec("categories", "분류별 청주 소식", table(["분류", "건수"], cat_rows, num_cols=(1,)))]
    for c in order:
        xs = [n for n in news if n.get("cat") == c]
        if not xs:
            continue
        xs = sorted(xs, key=lambda n: n.get("date", ""), reverse=True)
        sections.append(sec(
            f"cat-{c}", f"{c} {len(xs)}건",
            '<div class="sx-cards">' + "".join(news_card(n) for n in xs) + "</div>"
        ))
    hot = sorted(news, key=lambda n: (n.get("date", "")), reverse=True)[:15]
    faq = [
        ("청주에서 확정된 개발 사업은 무엇이 있나요?",
         ", ".join(n.get("title", "").replace("[개발 확정] ", "") for n in dev_conf[:4]) + f" 등 개발 확정 {len(dev_conf)}건, 개발 예정 {len(dev_plan)}건입니다."),
        ("청주 청약·분양 일정은 어디서 보나요?",
         f"청주픽 '청주 청약·분양 일정' 페이지(/news/cheongyak/)에 {n_cy}건을 정리했습니다. 12월 28~30일 율량9 국민임대 서류 접수·LH 청년·신혼·신생아 매입임대 접수, 12월 28~29일 에르노 클래식 청주 특별공급, 12월 30~31일 1·2순위 청약, 12월 31일 청주산단·청주우암 행복주택 발표가 있습니다."),
        ("청주 소식은 어디서 확인한 내용인가요?",
         "청주시·충북도·국토교통부 보도자료와 고시, 청약홈·LH 청약플러스 공고, 언론 보도로 확인한 내용만 담았습니다."),
        ("청주 소식 데이터 기준일은 언제인가요?",
         f"{ko_date(news_doc['updated'])} 기준입니다. 기간이 지난 공연·전시·행사는 정리하고 새 소식을 보강합니다."),
    ]
    il_items = [{
        "name": n.get("title", ""),
        "url": n.get("link") if str(n.get("link", "")).startswith("http") else SITE + "/#/news",
        "description": clip(f"{n.get('date', '')} · {n.get('cat', '')} · {n.get('summary', '')}", 140),
    } for n in hot]
    return {
        "path": "news/", "url": SITE + "/news/", "updated": news_doc["updated"],
        "title": f"청주 소식·혜택 {n_news}건 총정리 (개발·청약·공연·행사) | 청주픽",
        "desc": f"청주 개발 {len(dev)}건(확정 {len(dev_conf)}·예정 {len(dev_plan)}), 청약·분양 {n_cy}건, 전시 {cats.get('전시', 0)}건, 혜택 {cats.get('혜택', 0)}건, 생활 {cats.get('생활', 0)}건, 행사 {cats.get('행사', 0)}건, 공연 {cats.get('공연', 0)}건 등 청주 소식 {n_news}건을 정리했습니다. {ko_date(news_doc['updated'])} 기준 확인한 보도자료·공고 내용만 담았습니다.",
        "ogdesc": f"청주 소식 {n_news}건 총정리. 개발 {len(dev)}(확정 {len(dev_conf)})·청약 {n_cy}·전시 {cats.get('전시', 0)}·혜택 {cats.get('혜택', 0)}·생활 {cats.get('생활', 0)}·행사 {cats.get('행사', 0)}·공연 {cats.get('공연', 0)}건, {news_doc['updated']} 기준.",
        "keywords": "청주 소식, 청주 개발, 청주 청약, 청주 공연, 청주 행사, 청주 혜택, 청주시 보도자료, 청주 분양, 청주픽",
        "kicker": "📣 청주 소식·혜택",
        "h1": f"청주 소식·혜택 {n_news}건 총정리",
        "lead": f"청주시·충북도·국토교통부 보도자료와 공고를 확인해 정리한 청주 소식 {n_news}건입니다. 개발 확정·예정 사업, 청약·분양, 전시·공연·행사·혜택을 분류별로 모았습니다.",
        "meta_line": f"청주 소식 {n_news}건 · {news_doc['updated']} 기준",
        "cta_href": "/#/news", "cta_label": "청주픽 메인에서 청주 소식 보기 →",
        "hd_meta": f"청주 소식 {n_news}건 · {news_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 소식·혜택", SITE + "/news/")],
        "tiles": [
            ("청주 소식", f"{n_news}건", f"{news_doc['updated']} 기준"),
            ("개발", f"{len(dev)}건", f"확정 {len(dev_conf)}·예정 {len(dev_plan)}"),
            ("청약·분양", f"{n_cy}건", f"임대 {len([n for n in cy_items if n.get('kind') == 'lease'])}·분양 {n_cy - len([n for n in cy_items if n.get('kind') == 'lease'])}"),
            ("공연·행사·혜택", f"{len(other)}건", "전시·혜택·생활·행사·공연"),
        ],
        "intro": [
            f"<p>{ko_date(news_doc['updated'])} 기준으로 확인한 청주 소식은 모두 <b>{n_news}건</b>입니다. "
            f"개발 {len(dev)}건(확정 {len(dev_conf)}·예정 {len(dev_plan)}), 청약·분양 {n_cy}건, 전시 {cats.get('전시', 0)}건, 공연 {cats.get('공연', 0)}건, 행사 {cats.get('행사', 0)}건, 혜택 {cats.get('혜택', 0)}건, 생활 {cats.get('생활', 0)}건입니다.</p>",
            f"<p>청주시·충북도·국토교통부 보도자료와 고시, 청약홈·LH 청약플러스 공고, 언론 보도로 확인한 내용만 담았습니다. "
            f"청약·분양 일정만 따로 보려면 <a href=\"/news/cheongyak/\">청주 청약·분양 일정</a> 페이지를 확인하세요. "
            f"축제·행사 일정은 <a href=\"/festivals/\">전국 축제·행사</a> 페이지에 정리했습니다.</p>",
        ],
        "sections": sections,
        "faq": faq,
        "itemlist": {"name": "최신 청주 소식", "items": il_items, "desc": True},
        "related": [
            ("/news/dev/", "청주 개발 소식", f"{len(dev)}건 · 확정 {len(dev_conf)}·예정 {len(dev_plan)}"),
            ("/news/cheongyak/", "청주 청약·분양 일정", f"{n_cy}건 · 2026.12~2027.05"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건 · 2027.01~2027.02"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/deals/", "오늘의 쿠팡 특가", f"{n_deals}건"),
        ],
        "source": "청주시·충북도·국토교통부 보도자료와 고시, 청약홈·LH 청약플러스 공고, 언론 보도로 확인했습니다.",
        "disclaimer": "공고·일정은 정정될 수 있으니 신청·방문 전에 공식 공고를 확인하세요.",
        "priority": "0.9", "changefreq": "weekly",
    }


def build_cheongyak():
    lease = [n for n in cy_items if n.get("kind") == "lease"]
    upcoming = [n for n in cy_items if n.get("kind") == "upcoming"]
    cy_only = [n for n in cy_items if n.get("kind") == "cheongyak"]
    cards = []
    for n in cy_items:
        links = []
        for lk, lb in (("link", "linkLabel"), ("link2", "link2Label")):
            if str(n.get(lk, "")).startswith("http"):
                links.append(f'<a href="{esc(n[lk])}" target="_blank" rel="noopener noreferrer">{esc(n.get(lb) or "공고 보기")} ↗</a>')
        facts = []
        if n.get("schedule"):
            facts.append(f"일정: {esc(n['schedule'])}")
        if n.get("scale"):
            facts.append(f"규모: {esc(n['scale'])}")
        if n.get("region"):
            facts.append(f"지역: {esc(n['region'])}")
        cards.append(
            '<article class="sx-card">'
            f'<div class="sx-cmeta">{esc(n.get("date", ""))} · {esc(CY_KIND.get(n.get("kind"), "청약"))}</div>'
            f'<h3>{esc(n.get("title", ""))}</h3>'
            f'<div class="sx-cmeta">{" · ".join(facts)}</div>'
            f'<p>{esc(n.get("summary", ""))}</p>'
            + (f'<div class="sx-cmeta">{esc(n["meta"])}</div>' if n.get("meta") else "")
            + (f'<p>{" · ".join(links)}</p>' if links else "")
            + "</article>"
        )
    cy_rows = []
    for n in cy_items:
        link = n.get("link") if str(n.get("link", "")).startswith("http") else ""
        title = esc(n.get("title", ""))
        if link:
            title = f'<a href="{esc(link)}" target="_blank" rel="noopener noreferrer">{title}</a>'
        cy_rows.append([
            f"<b>{esc(n.get('date', ''))}</b>",
            f'<span class="sx-pill">{esc(CY_KIND.get(n.get("kind"), "청약"))}</span>',
            title,
            esc(n.get("schedule", "") or "—"),
            esc(n.get("scale", "") or "—"),
        ])
    faq = [
        ("2026년 12월 청주 청약 일정은?",
         "12월 28~30일 청주율량9 국민임대 서류 접수와 LH 청년·신혼·신생아 매입임대 접수, 12월 28~29일 에르노 클래식 청주(오창 양청리) 특별공급, 12월 30~31일 1·2순위 청약, 12월 31일 청주산단1·2 및 청주우암 행복주택 당첨·예비순번 발표가 있습니다."),
        ("청주 행복주택·국민임대 예비입주자 공고는 무엇이 있나요?",
         "청주산단1·청주산단2 행복주택, 청주우암 행복주택 추가모집, 청주성화1 국민임대, 청주율량9 국민임대, 청주가경4 국민임대, 청주시 다자녀 매입임대, LH 청년·신혼·신생아 매입임대가 있습니다. 총 " + f"{len(lease)}건입니다."),
        ("2027년 청주 분양 예정 단지는 어디인가요?",
         ", ".join(f"{n.get('title', '').split(' — ')[0]} ({n.get('scale', '')})" for n in upcoming + cy_only) + " 등이 있습니다. 아직 분양 예고 단계이므로 공고 전 일정이 바뀔 수 있습니다."),
        ("에르노 클래식 청주는 몇 세대인가요?",
         "오창읍 양청리 801번지 일원에 들어서는 아파트 612세대(전용 84㎡ 444세대·96㎡ 168세대)입니다. 특별공급 12월 28~29일, 1순위 12월 30일, 2순위 12월 31일, 당첨자 발표 2027년 1월 8일입니다."),
        ("공고 내용이 바뀔 수 있나요?",
         "네. 청약홈·LH 청약플러스·청주시 공고가 정정될 수 있으니 신청 전에 원문 공고를 확인하세요."),
    ]
    il_items = [{
        "name": n.get("title", ""),
        "url": n.get("link") if str(n.get("link", "")).startswith("http") else SITE + "/#/news?filter=cheongyak",
        "description": clip(f"{n.get('date', '')} · {n.get('schedule', '')} · {n.get('scale', '')}", 140),
    } for n in cy_items]
    return {
        "path": "news/cheongyak/", "url": SITE + "/news/cheongyak/", "updated": news_doc["updated"],
        "title": f"청주 청약·분양 일정 {n_cy}건 (2026년 12월~2027년 5월) | 청주픽",
        "desc": f"청주 청약·분양 일정 {n_cy}건을 정리했습니다. 청주산단1·2 행복주택, 청주우암 행복주택, 다자녀 매입임대, 가경4 국민임대, 성화1·율량9 국민임대, LH 청년·신혼·신생아 매입임대, 에르노 클래식 청주(오창) 612세대, 한화포레나 청주센트럴밸리(옥산) 1,621세대, 내덕동 안덕벌 라씨엘로 660세대, 사창제2공구B블럭 493세대.",
        "ogdesc": f"청주 청약·분양 일정 {n_cy}건. 행복주택·국민임대·매입임대 발표와 오창 612세대·내덕동 660세대·사창 493세대 분양 일정.",
        "keywords": "청주 청약, 청주 분양, 청주 청약 일정, 청주 행복주택, 청주 국민임대, 청주 매입임대, 에르노 클래식 청주, 내덕동 안덕벌 라씨엘로, 사창제2공구B블럭, 청주픽",
        "kicker": "🏢 청주 청약·분양",
        "h1": f"청주 청약·분양 일정 {n_cy}건",
        "lead": f"청약홈·LH 청약플러스·청주시 공고를 {ko_date(news_doc['updated'])} 기준으로 확인해 정리한 청주 청약·분양 일정 {n_cy}건입니다. 발표일·접수기간·공급 규모를 확인하세요.",
        "meta_line": f"청약·분양 {n_cy}건 · 2026.12~2027.05 · {news_doc['updated']} 기준",
        "cta_href": "/#/news?filter=cheongyak", "cta_label": "청주픽 메인에서 청약·분양 일정 보기 →",
        "hd_meta": f"청약·분양 {n_cy}건 · {news_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 소식·혜택", SITE + "/news/"), ("청약·분양 일정", SITE + "/news/cheongyak/")],
        "tiles": [
            ("청약·분양", f"{n_cy}건", "2026.12~2027.05"),
            ("임대주택", f"{len(lease)}건", "LH 예비입주자"),
            ("분양 예정", f"{len(upcoming)}건", "옥산·내덕동·사창동"),
            ("민영분양", f"{len(cy_only)}건", "오창 에르노 클래식"),
        ],
        "intro": [
            f"<p>{ko_date(news_doc['updated'])} 기준으로 확인한 청주 청약·분양 일정은 <b>{n_cy}건</b>입니다. "
            f"LH 임대주택 예비입주자 모집·발표 {len(lease)}건, 분양 예정 {len(upcoming)}건, 민영분양 청약 {len(cy_only)}건입니다.</p>",
            f"<p>표와 카드에 적은 발표일·접수기간·공급 규모는 공고문 기준이며, 공고 정정이나 미분양 발생으로 일정이 바뀔 수 있습니다. "
            f"신청 전에 청약홈·LH 청약플러스·청주시 원문 공고를 확인하세요. "
            f"청주 전체 소식은 <a href=\"/news/\">청주 소식·혜택</a> 페이지에서 볼 수 있습니다.</p>",
        ],
        "sections": [
            sec("list", f"청주 청약·분양 일정 {n_cy}건",
                table(["일정", "구분", "제목", "발표·접수 일정", "규모"], cy_rows),
                note=f"{ko_date(news_doc['updated'])} 기준 · 공고 정정 시 달라질 수 있음"),
            sec("cards", "공고별 상세 내용", '<div class="sx-cards">' + "".join(cards) + "</div>"),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 청약·분양 일정", "items": il_items},
        "related": [
            ("/news/", "청주 소식·혜택", f"{n_news}건"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
        ],
        "source": "청약홈·LH 청약플러스·청주시 공고와 공식 보도자료를 확인해 정리했습니다.",
        "disclaimer": "청약 일정과 공급 규모는 공고 정정·변경될 수 있으므로 신청 전에 원문 공고를 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 9) /deals/ — 오늘의 쿠팡 특가
# ══════════════════════════════════════════════════════════════
def build_deals():
    cats = Counter(d.get("cat") for d in deals)
    today = deals_doc.get("updated")
    dates = Counter(d.get("date") for d in deals)
    max_disc = max(int(d.get("discount") or 0) for d in deals)
    min_price = min(int(d.get("price") or 0) for d in deals)
    items = sorted(deals, key=lambda d: (d.get("date", ""), -(d.get("rank") or 0) * -1), reverse=False)
    items = sorted(deals, key=lambda d: (d.get("date", ""), int(d.get("rank") or 999)))
    # 최신 날짜 먼저, 같은 날짜는 rank 오름차순
    items = sorted(deals, key=lambda d: (d.get("date", ""), -int(d.get("rank") or 999)), reverse=True)
    top_disc = sorted(deals, key=lambda d: (-int(d.get("discount") or 0), int(d.get("price") or 0)))[:3]
    rows = []
    for i, d in enumerate(items, 1):
        link = d.get("link") or ""
        name = esc(d.get("name", ""))
        if link.startswith("http"):
            name = f'<a href="{esc(link)}" target="_blank" rel="nofollow sponsored noopener noreferrer">{name}</a>'
        rows.append([
            f"{i}",
            f'<span class="sx-pill">{esc(DEAL_CAT.get(d.get("cat"), d.get("cat", "")))}</span>',
            f"<b>{name}</b><br><span class=\"sx-muted\">{esc(d.get('date', ''))} · 상품평 {fmt(d.get('ratingCount') or 0)}</span>",
            f"<b>{int(d.get('discount') or 0)}%</b>",
            f"<b>{fmt(d.get('price') or 0)}원</b>",
            f"{fmt(d.get('original') or 0)}원",
        ])
    disc_prices = [(d, round(int(d.get("price") or 0) * 100 / (100 - int(d.get("discount") or 0)))) for d in deals if int(d.get("discount") or 0) < 100]
    faq = [
        ("가장 할인율이 높은 상품은 무엇인가요?",
         f"할인율 {max_disc}% 상품이 여러 개입니다. 대표적으로 {top_disc[0]['name']}({fmt(top_disc[0]['price'])}원), {top_disc[1]['name']}({fmt(top_disc[1]['price'])}원), {top_disc[2]['name']}({fmt(top_disc[2]['price'])}원) 등이 있습니다."),
        ("쿠팡 특가는 몇 건인가요?",
         f"모두 {n_deals}건입니다. {today} 갱신 {dates.get(today, 0)}건과 이전 날짜 {n_deals - dates.get(today, 0)}건을 함께 담았습니다."),
        ("표의 가격은 어떤 기준인가요?",
         "현재 판매가와 정가, 할인율, 상품평 수를 표시했습니다. 쿠폰·카드 할인·배송비는 포함하지 않았으니 결제 화면의 최종 금액을 확인하세요."),
        ("쿠팡 특가는 언제 갱신되나요?",
         f"이 페이지는 {deals_doc.get('updatedLabel', today)} 기준이며, 청주픽은 매일 오전·저녁으로 특가를 갱신합니다."),
        ("쿠팡 파트너스 수수료 고지는?",
         deals_doc.get("disclosure", "이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.")),
    ]
    il_items = [{
        "name": d.get("name", ""),
        "url": d.get("link") if str(d.get("link", "")).startswith("http") else SITE + "/#/deals",
        "description": f"{int(d.get('discount') or 0)}% 할인 · {fmt(d.get('price') or 0)}원 · {DEAL_CAT.get(d.get('cat'), '')}",
    } for d in sorted(deals, key=lambda d: (-int(d.get("discount") or 0), int(d.get("price") or 0)))[:10]]
    return {
        "path": "deals/", "url": SITE + "/deals/", "updated": deals_doc["updated"],
        "title": f"오늘의 쿠팡 특가 {n_deals}건 할인율 정리 ({deals_doc['updated']}) | 청주픽",
        "desc": f"{deals_doc.get('updatedLabel', deals_doc['updated'])} 기준 쿠팡 특가 {n_deals}건을 할인율·가격과 함께 정리했습니다. 오늘 갱신 {dates.get(today, 0)}건과 이전 {n_deals - dates.get(today, 0)}건, 최대 할인율 {max_disc}%, 최저가 {fmt(min_price)}원부터. 생필품 {cats.get('living', 0)}건·생활가전 {cats.get('appliance', 0)}건·식품 {cats.get('food', 0)}건·육아·키즈 {cats.get('baby', 0)}건.",
        "ogdesc": f"{deals_doc['updated']} 쿠팡 특가 {n_deals}건. 최대 {max_disc}% 할인, 최저 {fmt(min_price)}원~. 생필품·생활가전·식품·육아까지 가격·할인율·상품평 비교.",
        "keywords": "쿠팡 특가, 오늘의 특가, 쿠팡 할인, 쿠팡 핫딜, 생필품 특가, 생활가전 특가, 쿠팡 최저가, 청주픽 특가",
        "kicker": "🛒 오늘의 쿠팡 특가",
        "h1": f"오늘의 쿠팡 특가 {n_deals}건",
        "lead": f"{deals_doc.get('updatedLabel', deals_doc['updated'])}에 갱신한 쿠팡 특가 {n_deals}건입니다. 할인율, 현재가, 정가, 상품평 수를 한 표에서 비교하세요. 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로 수수료를 제공받습니다.",
        "meta_line": f"쿠팡 특가 {n_deals}건 · {deals_doc.get('updatedLabel', deals_doc['updated'])} 기준 · 매일 오전·저녁 갱신",
        "cta_href": "/#/deals", "cta_label": "청주픽 메인에서 오늘의 특가 보기 →",
        "hd_meta": f"쿠팡 특가 {n_deals}건 · {deals_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("오늘의 쿠팡 특가", SITE + "/deals/")],
        "tiles": [
            ("특가 상품", f"{n_deals}건", f"{deals_doc['updated']} 기준"),
            ("오늘 갱신", f"{dates.get(today, 0)}건", f"{today} 신규"),
            ("최대 할인", f"{max_disc}%", "여러 상품"),
            ("최저가", f"{fmt(min_price)}원", "현재 판매가"),
        ],
        "intro": [
            f"<p>{ko_date(deals_doc['updated'])} 기준 쿠팡 특가는 모두 <b>{n_deals}건</b>입니다. "
            f"생필품 {cats.get('living', 0)}건, 생활가전 {cats.get('appliance', 0)}건, 식품 {cats.get('food', 0)}건, 육아·키즈 {cats.get('baby', 0)}건입니다. "
            f"최대 할인율은 {max_disc}%, 가장 싼 상품은 {fmt(min_price)}원입니다.</p>",
            f"<p>표의 가격은 현재 판매가와 정가이며 쿠폰·카드 할인·배송비는 포함하지 않았습니다. "
            f"상품 정보와 재고는 수시로 바뀔 수 있으니 결제 화면에서 최종 금액을 확인하세요. "
            f"청주 지역 할인·이벤트는 <a href=\"/benefits/\">청주 할인·이벤트</a> 페이지에 따로 정리했습니다.</p>",
        ],
        "sections": [
            sec("disclosure", "쿠팡 파트너스 고지",
                f'<div class="sx-disclosure">{esc(deals_doc.get("disclosure", "이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."))}</div>'),
            sec("categories", "분야별 특가",
                table(["분야", "건수"], [[f"<b>{DEAL_CAT.get(k, k)}</b>", f"{v}건"] for k, v in cats.most_common()], num_cols=(1,))),
            sec("all", f"쿠팡 특가 {n_deals}건 전체 목록",
                table(["순번", "분야", "상품", "할인율", "현재가", "정가"], rows, num_cols=(3, 4, 5)),
                note=f"{esc(deals_doc.get('updatedLabel', deals_doc['updated']))} 기준 · 쿠폰·배송비 미포함"),
        ],
        "faq": faq,
        "itemlist": {"name": "할인율 높은 쿠팡 특가 TOP 10", "items": il_items, "desc": True},
        "related": [
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건"),
            ("/news/", "청주 소식·혜택", f"{n_news}건"),
            ("/gas/", "청주 최저가 주유소", f"{gas_counts['total']}곳 · 휘발유 1,757원~"),
        ],
        "source": "쿠팡 상품 공개 정보를 바탕으로 청주픽이 정리했습니다. 쿠팡 링크는 쿠팡 파트너스 활동의 일환입니다.",
        "disclaimer": "가격·재고·할인은 수시로 바뀔 수 있으니 결제 전 쿠팡 상품 페이지에서 최종 금액을 확인하세요.",
        "priority": "0.8", "changefreq": "daily",
    }


# ══════════════════════════════════════════════════════════════
# 10) /life/ — 청주 생활정보 허브
# ══════════════════════════════════════════════════════════════
def build_life_hub():
    reg_total = region_counts(places)
    row_specs = [
        ("food", "/life/food/"), ("cafe", "/life/cafe/"), ("bar", "/life/bar/"),
        ("medical", "/life/medical/"), ("pharmacy", "/life/pharmacy/"), ("mart", "/life/mart/"),
        ("life", "/life/admin/"),
    ]
    rows = []
    for cat, href in row_specs:
        xs = places_by[cat]
        rc = region_counts(xs)
        rows.append([
            f'<a href="{href}"><b>{GOODS_KO[cat]}</b></a>',
            f"<b>{fmt(len(xs))}곳</b>",
            *[fmt(v) for v in rc],
        ])
    oc = region_counts(outing_cj)
    rows.append([
        '<a href="/life/outing/"><b>아이랑·나들이</b></a>',
        f"<b>{fmt(len(outing))}곳</b><br><span class=\"sx-muted\">청주 {len(outing_cj)}곳</span>",
        *[f"{fmt(v)}" if v else "0" for v in oc],
    ])
    med = places_by["medical"]
    emergency = [x for x in med if x.get("emergency")]
    ph24 = [x for x in places_by["pharmacy"] if x.get("always")]
    free_outing = sum(1 for x in outing if x.get("free"))
    faq = [
        ("청주 맛집은 모두 몇 곳인가요?",
         f"청주픽 생활정보에 등록된 식당·맛집은 {fmt(len(places_by['food']))}곳입니다. 카페·빵집 {fmt(len(places_by['cafe']))}곳, 술집·야식 {fmt(len(places_by['bar']))}곳을 합치면 먹거리 장소만 {fmt(len(places_by['food']) + len(places_by['cafe']) + len(places_by['bar']))}곳입니다."),
        ("청주 응급실이 있는 병원은 어디인가요?",
         ", ".join(x["name"] for x in emergency) + f" 등 {len(emergency)}곳입니다. 응급실 운영 여부는 방문 전에 병원으로 확인하세요."),
        ("24시간 약국은 어디에 있나요?",
         ", ".join(f"{x['name']}({x.get('addr', '')})" for x in ph24) + f" 등 {len(ph24)}곳이 표에 24시간으로 등록되어 있습니다."),
        ("청주 아이랑 가볼만한 곳은 몇 곳인가요?",
         f"전국 나들이 {fmt(len(outing))}곳 중 청주 지역이 {len(outing_cj)}곳입니다. 미동산수목원, 상당산성, 옥화자연휴양림, 청남대, 국립현대미술관 청주 등이 포함됩니다."),
        ("생활정보 데이터 기준일은 언제인가요?",
         f"장소 정보는 {ko_date(places_doc.get('updated', ''))}, 나들이 정보는 {ko_date(outing_doc.get('updated', ''))} 기준입니다. 영업시간·휴무는 바뀔 수 있으니 방문 전 확인하세요."),
    ]
    related = [
        ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳 · 구별·평점 TOP 20"),
        ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳 · 구별·평점 TOP 20"),
        ("/life/bar/", "청주 술집·야식", f"{fmt(len(places_by['bar']))}곳 · 구별·평점 TOP 20"),
        ("/life/medical/", "청주 병원·의원", f"{fmt(len(med))}곳 · 응급실 9곳·진료과별"),
        ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳 · 24시간 2곳"),
        ("/life/mart/", "청주 마트·시장", f"{fmt(len(places_by['mart']))}곳 · 대형마트·하나로마트"),
        ("/life/outing/", "청주 아이랑·나들이", f"{fmt(len(outing))}곳 · 청주 {len(outing_cj)}곳"),
        ("/life/admin/", "청주 생활·행정", f"{fmt(len(places_by['life']))}곳 · 주민센터·도서관·경찰서"),
        ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
        ("/life/night-hospital/", "청주 야간·휴일 병원", "응급실·야간진료·일요일"),
        *[(f"/life/{gk}/", f"청주 {REGION_KO[gk]} 생활정보", f"{fmt(sum(1 for x in places if x.get('region') == gk))}곳") for gk in REGION_KEYS],
    ]
    il_items = [{"name": name, "url": SITE + href.rstrip("/"), "description": sub} for href, name, sub in related]
    area_links = []
    for ak, aname, _agk in AREA_SPECS:
        an = sum(1 for x in places if place_dong(x) == aname)
        area_links.append((f"/life/{ak}/", f"청주 {aname} 생활정보", f"장소 {fmt(an)}곳"))
    area_links += [
        ("/life/dental/", "청주 치과", f"{fmt(len([x for x in med if (x.get('sub') or '') == '치과']))}곳"),
        ("/life/hanuiwon/", "청주 한의원", f"{fmt(len([x for x in med if (x.get('sub') or '') == '한의원']))}곳"),
        ("/life/bakery/", "청주 빵집·베이커리", f"{fmt(len([x for x in places_by['cafe'] if main_rel(x.get('sub', '')) in ('빵집', '베이커리')]))}곳"),
    ]
    extra_sections = [sec(
        "area-links", "동·생활권·분야별 페이지",
        '<div class="sx-grid">' + "".join(f'<a href="{h}"><b>{esc(nm)}</b><span>{esc(sb)}</span></a>' for h, nm, sb in area_links) + "</div>"
    )]
    return {
        "path": "life/", "url": SITE + "/life/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": f"청주 생활정보 총정리 (장소 {n_places:,}곳·맛집 {fmt(len(places_by['food']))}·병의원 {fmt(len(med))}) | 청주픽",
        "desc": f"청주 식당·맛집 {fmt(len(places_by['food']))}곳, 카페·빵집 {fmt(len(places_by['cafe']))}곳, 술집·야식 {fmt(len(places_by['bar']))}곳, 병의원 {fmt(len(med))}곳, 약국 {fmt(len(places_by['pharmacy']))}곳, 마트·시장 {fmt(len(places_by['mart']))}곳, 생활·행정 {fmt(len(places_by['life']))}곳, 아이랑·나들이 {fmt(len(outing))}곳을 한곳에 정리했습니다. 상당·서원·흥덕·청원구별 분포까지.",
        "ogdesc": f"청주 장소 {n_places:,}곳 총정리. 맛집 {fmt(len(places_by['food']))}·카페 {fmt(len(places_by['cafe']))}·술집 {fmt(len(places_by['bar']))}·병의원 {fmt(len(med))}·약국 {fmt(len(places_by['pharmacy']))}·마트 {fmt(len(places_by['mart']))}·행정 {fmt(len(places_by['life']))}·나들이 {fmt(len(outing))}곳.",
        "keywords": "청주 생활정보, 청주 맛집, 청주 카페, 청주 술집, 청주 병원, 청주 약국, 청주 마트, 청주 아이랑, 청주 나들이, 청주 가볼만한곳, 청주픽",
        "kicker": "📍 청주 생활정보",
        "h1": "청주 생활정보 총정리",
        "lead": f"청주에서 먹고, 마시고, 장보고, 아프면 가는 곳까지. 청주픽이 정리한 생활정보 장소 {n_places:,}곳과 아이랑·나들이 {fmt(len(outing))}곳을 분류별·구별로 한눈에 보세요.",
        "meta_line": f"생활정보 장소 {n_places:,}곳 · 나들이 {fmt(len(outing))}곳 · {places_doc.get('updated', '')} 기준",
        "cta_href": "/#/life", "cta_label": "청주픽 메인에서 지금 문 연 곳 보기 →",
        "hd_meta": f"생활정보 {n_places:,}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/")],
        "tiles": [
            ("생활정보 장소", f"{n_places:,}곳", "식당·카페·병원·마트"),
            ("식당·맛집", f"{fmt(len(places_by['food']))}곳", f"카페·술집 포함 {fmt(len(places_by['food']) + len(places_by['cafe']) + len(places_by['bar']))}곳"),
            ("병의원·약국", f"{fmt(len(med) + len(places_by['pharmacy']))}곳", f"병의원 {fmt(len(med))}·약국 {fmt(len(places_by['pharmacy']))}"),
            ("아이랑·나들이", f"{fmt(len(outing))}곳", f"청주 {len(outing_cj)}곳 포함"),
        ],
        "intro": [
            f"<p>청주픽 생활정보에는 <b>장소 {n_places:,}곳</b>이 등록되어 있습니다. 식당·맛집 {fmt(len(places_by['food']))}곳, 카페·빵집 {fmt(len(places_by['cafe']))}곳, 술집·야식 {fmt(len(places_by['bar']))}곳, 병의원 {fmt(len(med))}곳, 약국 {fmt(len(places_by['pharmacy']))}곳, 마트·시장 {fmt(len(places_by['mart']))}곳, 생활·행정 {fmt(len(places_by['life']))}곳입니다. "
            f"여기에 아이랑·나들이 {fmt(len(outing))}곳(청주 {len(outing_cj)}곳)을 더해 정리했습니다.</p>",
            f"<p>구별 분포는 흥덕구 {fmt(reg_total[2])}곳, 상당구 {fmt(reg_total[0])}곳, 청원구 {fmt(reg_total[3])}곳, 서원구 {fmt(reg_total[1])}곳입니다. "
            f"응급실이 있는 병원은 {len(emergency)}곳, 24시간 약국은 {len(ph24)}곳, 무료로 이용할 수 있는 나들이는 {free_outing}곳입니다. "
            f"지금 문을 연 가게는 <a href=\"/#/life?open=1\">청주픽 생활정보 탭</a>에서 실시간으로 확인할 수 있습니다.</p>",
        ],
        "sections": [
            sec("by-cat", "분류별·구별 장소 수",
                table(["분류", "전체", "상당구", "서원구", "흥덕구", "청원구"], rows, num_cols=(1, 2, 3, 4, 5)),
                note=f"장소 기준일 {places_doc.get('updated', '')} · 나들이는 청주 지역 {len(outing_cj)}곳(전국 {fmt(len(outing))}곳)"),
            sec("links", "분류별 페이지",
                '<div class="sx-grid">' + "".join(f'<a href="{h}"><b>{esc(nm)}</b><span>{esc(sb)}</span></a>' for h, nm, sb in related) + "</div>"),
            *extra_sections,
        ],
        "faq": faq,
        "itemlist": {"name": "청주 생활정보 분류", "items": il_items},
        "related": related,
        "source": "카카오맵·다음 지도·구글 지도 공개 정보와 청주시 누리집 공고를 바탕으로 정리했습니다.",
        "disclaimer": "영업시간·가격·휴무는 바뀔 수 있으니 방문 전에 한 번 더 확인하세요.",
        "priority": "0.9", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 11~14) /life/food/ cafe/ bar/ — 먹거리 3분류
# ══════════════════════════════════════════════════════════════
def build_eat_cat(cat, cfg):
    xs = places_by[cat]
    reg = region_counts(xs)
    subs = sub_counts(xs).most_common(15)
    top = top_rated(xs, 20, 30)
    top_rows = [rated_row(i, x) for i, x in enumerate(top, 1)]
    sub_rows = [[f"<b>{esc(k or '기타')}</b>", f"{fmt(v)}곳"] for k, v in subs]
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳"] for k, v in zip(REGION_KEYS, reg)]
    intro = [
        f"<p>{cfg['intro1'].format(total=fmt(len(xs)), heungdeok=fmt(reg[2]), cheongwon=fmt(reg[3]), sangdang=fmt(reg[0]), seowon=fmt(reg[1]))}</p>",
        f"<p>{cfg['intro2'].format(total=fmt(len(xs)))}</p>",
    ]
    faq = cfg["faq"](xs, reg, subs, top)
    il_items = []
    for i, x in enumerate(top[:10], 1):
        m = x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat={cat}"
        il_items.append({
            "name": f"{i}위 {x['name']}",
            "url": m,
            "description": clip(f"{REGION_KO.get(x.get('region'), '')} · {main_rel(x.get('sub', ''))} · ★ {x['rating']} ({fmt(x.get('ratingCount') or 0)}) · {x.get('addr', '')}", 140),
        })
    all_related = [
        ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
        ("/life/food/" if cat != "food" else "/life/cafe/", "청주 맛집" if cat != "food" else "청주 카페·빵집", f"{fmt(len(places_by['food' if cat != 'food' else 'cafe']))}곳"),
        ("/life/bar/" if cat != "bar" else "/life/medical/", "청주 술집·야식" if cat != "bar" else "청주 병원·의원", f"{fmt(len(places_by['bar' if cat != 'bar' else 'medical']))}곳"),
        ("/life/pharmacy/" if cat != "cafe" else "/life/mart/", "청주 약국" if cat != "cafe" else "청주 마트·시장", f"{fmt(len(places_by['pharmacy' if cat != 'cafe' else 'mart']))}곳"),
        ("/life/outing/" if cat != "bar" else "/life/outing/", "청주 아이랑·나들이", f"{fmt(len(outing))}곳 · 청주 {len(outing_cj)}곳"),
    ]
    if cat == "cafe":
        all_related.insert(2, (
            "/life/bakery/", "청주 빵집·베이커리",
            f"{fmt(len([x for x in places_by['cafe'] if main_rel(x.get('sub', '')) in ('빵집', '베이커리')]))}곳",
        ))
    return {
        "path": f"life/{cat}/", "url": f"{SITE}/life/{cat}/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": cfg["title"].format(total=fmt(len(xs))),
        "desc": cfg["desc"].format(total=fmt(len(xs)), heungdeok=fmt(reg[2]), cheongwon=fmt(reg[3]), sangdang=fmt(reg[0]), seowon=fmt(reg[1]), top1=top[0]["name"] if top else ""),
        "ogdesc": cfg["ogdesc"].format(total=fmt(len(xs)), heungdeok=fmt(reg[2]), cheongwon=fmt(reg[3]), sangdang=fmt(reg[0]), seowon=fmt(reg[1])),
        "keywords": cfg["keywords"],
        "kicker": cfg["kicker"],
        "h1": cfg["h1"].format(total=fmt(len(xs))),
        "lead": cfg["lead"].format(total=fmt(len(xs))),
        "meta_line": f"{GOODS_KO[cat]} {fmt(len(xs))}곳 · {places_doc.get('updated', '')} 기준 · 상당·서원·흥덕·청원구",
        "cta_href": f"/#/life?cat={cat}", "cta_label": f"청주픽 메인에서 {GOODS_KO[cat]} 보기 →",
        "hd_meta": f"{GOODS_KO[cat]} {fmt(len(xs))}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), (GOODS_KO[cat], f"{SITE}/life/{cat}/")],
        "tiles": [
            (GOODS_KO[cat], f"{fmt(len(xs))}곳", f"{places_doc.get('updated', '')} 기준"),
            ("흥덕구", f"{fmt(reg[2])}곳", "청주 최다"),
            (cfg["sub_tile_label"], f"{fmt(subs[0][1])}곳" if subs else "—", subs[0][0] if subs else ""),
            ("평점 상위", top[0]["name"] if top else "—", f"★ {top[0]['rating']} ({fmt(top[0].get('ratingCount') or 0)})" if top else ""),
        ],
        "intro": intro,
        "sections": [
            sec("by-region", "구별 현황", table(["구", f"{GOODS_KO[cat]} 수"], reg_rows, num_cols=(1,))),
            sec("by-sub", "세부 분류별 현황", table(["세부 분류", "곳 수"], sub_rows, num_cols=(1,)),
                note="장소 이름·주소의 세부 분류 표기를 기준으로 집계했습니다."),
            sec("top", f"{GOODS_KO[cat]} 평점 TOP 20",
                table(["순위", "이름·구", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(2,)),
                note="카카오맵 평점·리뷰 수 기준(리뷰 30개 이상)이며, 영업 전에 전화로 확인하세요."),
        ],
        "faq": faq,
        "itemlist": {"name": f"청주 {GOODS_KO[cat]} 평점 TOP 10", "items": il_items},
        "related": all_related,
        "source": "카카오맵·다음 지도·구글 지도 공개 정보와 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "평점·리뷰·영업시간은 수시로 바뀔 수 있으니 방문 전에 전화나 지도 앱에서 확인하세요.",
        "priority": cfg.get("priority", "0.8"), "changefreq": "weekly",
    }


def build_food():
    return build_eat_cat("food", {
        "title": "청주 맛집 {total}곳 총정리 (구별·평점 TOP 20) | 청주픽",
        "desc": "청주 식당·맛집 {total}곳을 상당구 {sangdang}·서원구 {seowon}·흥덕구 {heungdeok}·청원구 {cheongwon}로 정리했습니다. 고기·구이, 한식, 치킨, 분식 등 세부 분류별 곳 수와 카카오맵 평점 TOP 20까지 한눈에.",
        "ogdesc": "청주 맛집 {total}곳 총정리. 흥덕구 {heungdeok}·청원구 {cheongwon}·상당구 {sangdang}·서원구 {seowon}. 고기·구이·한식·치킨 등 세부 분류와 평점 TOP 20.",
        "keywords": "청주 맛집, 청주 식당, 청주 고기집, 청주 한식, 청주 치킨, 청주 분식, 청주 회, 청주 국밥, 청주 맛집 추천, 청주픽",
        "kicker": "🍚 청주 식당·맛집",
        "h1": "청주 맛집 {total}곳 총정리",
        "lead": "청주 식당·맛집 {total}곳을 구별·세부 분류별로 정리하고, 카카오맵 평점 기준 TOP 20을 표로 모았습니다. 지금 문을 연 곳은 청주픽 메인에서 실시간으로 확인할 수 있습니다.",
        "sub_tile_label": "고기·구이",
        "intro1": "청주픽에 등록된 식당·맛집은 모두 <b>{total}곳</b>입니다. 구별로는 흥덕구 {heungdeok}곳, 청원구 {cheongwon}곳, 상당구 {sangdang}곳, 서원구 {seowon}곳 순입니다.",
        "intro2": "세부 분류는 고기·구이, 한식, 치킨, 분식, 회·해산물, 중식, 국수·칼국수, 국밥·해장 순으로 많습니다. 평점 TOP 20은 카카오맵 평점과 리뷰 수를 함께 본 순서이니 방문 전 전화로 영업 여부를 확인하세요. 청주 전체 생활정보는 <a href=\"/life/\">청주 생활정보 페이지</a>에 있습니다.",
        "faq": lambda xs, reg, subs, top: [
            ("청주 맛집은 모두 몇 곳인가요?", f"청주픽에 등록된 식당·맛집은 {fmt(len(xs))}곳입니다. 흥덕구 {fmt(reg[2])}곳, 청원구 {fmt(reg[3])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳입니다."),
            ("청주에서 평점이 가장 높은 맛집은?", f"리뷰 30개 이상 기준으로 {top[0]['name']}(★ {top[0]['rating']}, 리뷰 {fmt(top[0].get('ratingCount') or 0)}), {top[1]['name']}(★ {top[1]['rating']}), {top[2]['name']}(★ {top[2]['rating']}) 순입니다."),
            ("청주 고기·구이집은 몇 곳인가요?", f"세부 분류 '고기·구이' 식당은 {fmt(dict(subs).get('고기·구이', 0))}곳으로 가장 많습니다. 한식 {fmt(dict(subs).get('한식', 0))}곳, 치킨 {fmt(dict(subs).get('치킨', 0))}곳이 뒤를 잇습니다."),
            ("영업시간이 지금 열었는지 알 수 있나요?", "청주픽 메인 생활정보 탭에서 '지금 문 연 곳' 필터를 쓰면 현재 시각 기준으로 문을 연 식당만 볼 수 있습니다."),
        ],
    })


def build_cafe():
    return build_eat_cat("cafe", {
        "title": "청주 카페·빵집 {total}곳 총정리 (구별·평점 TOP 20) | 청주픽",
        "desc": "청주 카페·빵집·디저트 {total}곳을 상당구 {sangdang}·서원구 {seowon}·흥덕구 {heungdeok}·청원구 {cheongwon}로 정리했습니다. 빵집, 카페, 아이스크림, 케이크 등 세부 분류와 카카오맵 평점 TOP 20까지.",
        "ogdesc": "청주 카페·빵집 {total}곳 총정리. 흥덕구 {heungdeok}·상당구 {sangdang}·청원구 {cheongwon}·서원구 {seowon}. 빵집·카페·디저트 분류와 평점 TOP 20.",
        "keywords": "청주 카페, 청주 빵집, 청주 디저트, 청주 베이커리, 청주 케이크, 청주 아이스크림, 청주 브런치, 청주 카페 추천, 청주픽",
        "kicker": "☕ 청주 카페·빵집",
        "h1": "청주 카페·빵집 {total}곳 총정리",
        "lead": "청주 카페·빵집·디저트 가게 {total}곳을 구별·세부 분류별로 정리하고, 카카오맵 평점 기준 TOP 20을 표로 모았습니다.",
        "sub_tile_label": "빵집",
        "intro1": "청주픽에 등록된 카페·빵집·디저트 가게는 모두 <b>{total}곳</b>입니다. 구별로는 흥덕구 {heungdeok}곳, 상당구 {sangdang}곳, 청원구 {cheongwon}곳, 서원구 {seowon}곳 순입니다.",
        "intro2": "세부 분류는 빵집, 카페, 아이스크림, 케이크, 빙수, 도넛, 디저트 순으로 많습니다. 평점 TOP 20은 카카오맵 평점과 리뷰 수를 함께 본 순서입니다. 청주 전체 생활정보는 <a href=\"/life/\">청주 생활정보 페이지</a>에 있습니다.",
        "faq": lambda xs, reg, subs, top: [
            ("청주 카페·빵집은 모두 몇 곳인가요?", f"청주픽에 등록된 카페·빵집·디저트 가게는 {fmt(len(xs))}곳입니다. 빵집 {fmt(dict(subs).get('빵집', 0))}곳, 카페 {fmt(dict(subs).get('카페', 0))}곳, 아이스크림 {fmt(dict(subs).get('아이스크림', 0))}곳 등입니다."),
            ("청주에서 평점이 가장 높은 카페는?", f"리뷰 30개 이상 기준으로 {top[0]['name']}(★ {top[0]['rating']}, 리뷰 {fmt(top[0].get('ratingCount') or 0)}), {top[1]['name']}(★ {top[1]['rating']}), {top[2]['name']}(★ {top[2]['rating']}) 순입니다."),
            ("빵집이 많은 구는 어디인가요?", "표의 구별 현황에서 상당·서원·흥덕·청원구별 카페·빵집 수를 확인할 수 있습니다."),
            ("지금 문 연 카페만 볼 수 있나요?", "네. 청주픽 메인 생활정보 탭에서 카페 카테고리와 '지금 문 연 곳' 필터를 함께 선택하면 됩니다."),
        ],
    })


def build_bar():
    return build_eat_cat("bar", {
        "title": "청주 술집·야식 {total}곳 총정리 (구별·평점 TOP 20) | 청주픽",
        "desc": "청주 술집·호프·포차·이자카야·야식 {total}곳을 상당구 {sangdang}·서원구 {seowon}·흥덕구 {heungdeok}·청원구 {cheongwon}로 정리했습니다. 세부 분류별 곳 수와 카카오맵 평점 TOP 20까지.",
        "ogdesc": "청주 술집·야식 {total}곳 총정리. 흥덕구 {heungdeok}·청원구 {cheongwon}·상당구 {sangdang}·서원구 {seowon}. 호프·포차·이자카야·야식 분류와 평점 TOP 20.",
        "keywords": "청주 술집, 청주 호프, 청주 포차, 청주 이자카야, 청주 야식, 청주 칵테일바, 청주 와인바, 청주 술집 추천, 청주픽",
        "kicker": "🍻 청주 술집·야식",
        "h1": "청주 술집·야식 {total}곳 총정리",
        "lead": "청주 술집·호프·포차·이자카야·야식 {total}곳을 구별·세부 분류별로 정리하고, 카카오맵 평점 기준 TOP 20을 표로 모았습니다.",
        "sub_tile_label": "호프·요리주점",
        "intro1": "청주픽에 등록된 술집·야식 가게는 모두 <b>{total}곳</b>입니다. 구별로는 흥덕구 {heungdeok}곳, 청원구 {cheongwon}곳, 상당구 {sangdang}곳, 서원구 {seowon}곳 순입니다.",
        "intro2": "세부 분류는 호프·요리주점, 술집, 포차, 호프·맥주, 이자카야, 오뎅바, 칵테일바 순으로 많습니다. 평점 TOP 20은 카카오맵 평점과 리뷰 수를 함께 본 순서입니다. 청주 전체 생활정보는 <a href=\"/life/\">청주 생활정보 페이지</a>에 있습니다.",
        "faq": lambda xs, reg, subs, top: [
            ("청주 술집·야식은 모두 몇 곳인가요?", f"청주픽에 등록된 술집·야식 가게는 {fmt(len(xs))}곳입니다. 호프·요리주점 {fmt(dict(subs).get('호프·요리주점', 0))}곳, 술집 {fmt(dict(subs).get('술집', 0))}곳, 포차 {fmt(dict(subs).get('포차', 0))}곳 등입니다."),
            ("청주에서 평점이 가장 높은 술집은?", f"리뷰 30개 이상 기준으로 {top[0]['name']}(★ {top[0]['rating']}, 리뷰 {fmt(top[0].get('ratingCount') or 0)}), {top[1]['name']}(★ {top[1]['rating']}), {top[2]['name']}(★ {top[2]['rating']}) 순입니다."),
            ("새벽까지 여는 술집도 있나요?", "청주픽 생활정보 탭의 '새벽까지 여는 곳' 필터에서 자정을 넘겨 영업하는 술집·야식집을 볼 수 있습니다."),
            ("술집 데이터 기준일은?", f"{ko_date(places_doc.get('updated', ''))} 기준이며, 영업시간은 바뀔 수 있으니 방문 전 확인하세요."),
        ],
    })


# ══════════════════════════════════════════════════════════════
# 15) /life/medical/ — 병의원
# ══════════════════════════════════════════════════════════════
def build_medical():
    xs = places_by["medical"]
    reg = region_counts(xs)
    subs = Counter(x.get("sub") for x in xs).most_common()
    emergency = [x for x in xs if x.get("emergency")]
    night = sum(1 for x in xs if "야간진료" in (x.get("tags") or []))
    weekend = sum(1 for x in xs if "주말진료" in (x.get("tags") or []))
    flu = sum(1 for x in xs if x.get("fluShot"))
    always = [x for x in xs if x.get("always")]
    peds = [x for x in xs if "소아" in (x.get("sub") or "") or "소아" in " ".join(x.get("tags") or [])]
    top = top_rated(xs, 20, 30)
    er_rows = []
    for x in emergency:
        er_rows.append([
            f"<b>{esc(x['name'])}</b>",
            esc(REGION_KO.get(x.get("region"), "")),
            esc(x.get("addr", "")),
            esc(x.get("phone", "") or "—"),
        ])
    sub_rows = [[f"<b>{esc(k or '기타')}</b>", f"{fmt(v)}곳"] for k, v in subs[:20]]
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳"] for k, v in zip(REGION_KEYS, reg)]
    top_rows = [rated_row(i, x) for i, x in enumerate(top, 1)]
    faq = [
        ("청주 응급실 운영 병원은 어디인가요?",
         ", ".join(f"{x['name']}({REGION_KO.get(x.get('region'), '')})" for x in emergency) + f" 등 {len(emergency)}곳입니다. 응급실 진료 가능 여부는 방문 전에 전화로 확인하세요."),
        ("청주 소아과·소아청소년과는 몇 곳인가요?",
         f"소아과·소아청소년과가 세부 분류에 포함된 병의원은 {len(peds)}곳입니다. 야간·휴일 소아 진료는 청주픽 생활정보 탭에서 '야간진료' 필터로 확인하세요."),
        ("야간 진료·주말 진료 병원이 있나요?",
         f"태그 기준으로 야간진료 표시가 있는 병의원은 {night}곳, 주말진료 표시가 있는 곳은 {weekend}곳입니다. 독감 예방접종 지정 의료기관은 {flu}곳입니다."),
        ("청주에 24시간 진료하는 병원이 있나요?",
         (", ".join(f"{x['name']}({x.get('addr', '')})" for x in always) + f" 등 {len(always)}곳이 표에 24시간으로 등록되어 있습니다.") if always else "응급실이 있는 병원은 24시간 응급 진료를 하지만 외래 진료 시간은 병원마다 다릅니다."),
        ("병의원 데이터 기준일은 언제인가요?",
         f"{ko_date(places_doc.get('updated', ''))} 기준이며, 진료시간·휴진은 바뀔 수 있으니 방문 전에 병원에 확인하세요."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=medical",
        "description": clip(f"{x.get('sub', '')} · {REGION_KO.get(x.get('region'), '')} · {x.get('addr', '')} · {x.get('phone', '')}", 140),
    } for x in emergency]
    return {
        "path": "life/medical/", "url": SITE + "/life/medical/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": f"청주 병원·의원 {fmt(len(xs))}곳 총정리 (응급실 {len(emergency)}곳·진료과별) | 청주픽",
        "desc": f"청주 병의원 {fmt(len(xs))}곳을 상당구 {fmt(reg[0])}·서원구 {fmt(reg[1])}·흥덕구 {fmt(reg[2])}·청원구 {fmt(reg[3])}로 정리했습니다. 응급실 24시간 {len(emergency)}곳, 치과 {subs[0][1] if subs else 0}곳, 한의원 {subs[1][1] if len(subs) > 1 else 0}곳, 야간진료 {night}곳, 독감 예방접종 {flu}곳.",
        "ogdesc": f"청주 병원·의원 {fmt(len(xs))}곳 총정리. 응급실 {len(emergency)}곳, 치과 {subs[0][1] if subs else 0}·한의원 {subs[1][1] if len(subs) > 1 else 0}, 야간진료 {night}곳, 구별·진료과별 현황.",
        "keywords": "청주 병원, 청주 의원, 청주 응급실, 청주 소아과, 청주 치과, 청주 한의원, 청주 야간진료, 청주 독감 예방접종, 청주 병원 추천, 청주픽",
        "kicker": "🏥 청주 병의원",
        "h1": f"청주 병원·의원 {fmt(len(xs))}곳 총정리",
        "lead": f"청주 병의원 {fmt(len(xs))}곳을 구별·진료과별로 정리했습니다. 응급실 운영 병원 {len(emergency)}곳과 야간진료·주말진료·독감 예방접종 지정 정보를 한 표로 확인하세요.",
        "meta_line": f"병의원 {fmt(len(xs))}곳 · 응급실 {len(emergency)}곳 · {places_doc.get('updated', '')} 기준",
        "cta_href": "/#/life?cat=medical", "cta_label": "청주픽 메인에서 병원·약국 찾기 →",
        "hd_meta": f"병의원 {fmt(len(xs))}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("병원·의원", SITE + "/life/medical/")],
        "tiles": [
            ("병의원", f"{fmt(len(xs))}곳", f"{places_doc.get('updated', '')} 기준"),
            ("응급실 24시", f"{len(emergency)}곳", "24시간 응급 진료"),
            ("치과", f"{subs[0][1] if subs else 0}곳", "세부 분류 1위"),
            ("한의원", f"{subs[1][1] if len(subs) > 1 else 0}곳", "세부 분류 2위"),
        ],
        "intro": [
            f"<p>청주픽에 등록된 병의원은 모두 <b>{fmt(len(xs))}곳</b>입니다. 구별로는 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳입니다. "
            f"세부 분류는 치과 {subs[0][1] if subs else 0}곳, 한의원 {subs[1][1] if len(subs) > 1 else 0}곳, 의원 {subs[2][1] if len(subs) > 2 else 0}곳, 내과 {subs[3][1] if len(subs) > 3 else 0}곳 순입니다.</p>",
            f"<p>응급실이 있는 병원은 {len(emergency)}곳, 야간진료 표시 병의원은 {night}곳, 주말진료 표시 병의원은 {weekend}곳, 독감 예방접종 지정 의료기관은 {flu}곳입니다. "
            f"진료시간·휴진·예약 가능 여부는 병원마다 다르니 방문 전에 전화로 확인하세요. 약국은 <a href=\"/life/pharmacy/\">청주 약국 페이지</a>에 정리했습니다.</p>",
        ],
        "sections": [
            sec("emergency", f"응급실 운영 병원 {len(emergency)}곳",
                table(["병원", "구", "주소", "전화"], er_rows),
                note="응급실 진료 가능 여부는 방문 전 전화로 확인하세요."),
            sec("by-sub", "진료과·세부 분류별 병의원 수",
                table(["세부 분류", "곳 수"], sub_rows, num_cols=(1,)),
                note="상위 20개 분류입니다."),
            sec("by-region", "구별 병의원 수", table(["구", "곳 수"], reg_rows, num_cols=(1,))),
            sec("top", "병의원 평점 TOP 20",
                table(["순위", "이름·구", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(2,)),
                note="카카오맵 평점·리뷰 수 기준(리뷰 30개 이상)입니다."),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 응급실 운영 병원", "items": il_items},
        "related": [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/dental/", "청주 치과", f"{fmt(len([x for x in places_by['medical'] if (x.get('sub') or '') == '치과']))}곳"),
            ("/life/hanuiwon/", "청주 한의원", f"{fmt(len([x for x in places_by['medical'] if (x.get('sub') or '') == '한의원']))}곳"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳 · 24시간 2곳"),
            ("/life/night-hospital/", "청주 야간·휴일 병원", "응급실·야간진료·일요일 진료"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳"),
            ("/life/mart/", "청주 마트·시장", f"{fmt(len(places_by['mart']))}곳"),
        ],
        "source": "카카오맵·청주시 누리집·국민건강보험공단·똑닥 공개 정보를 바탕으로 정리했습니다.",
        "disclaimer": "진료시간·응급실 운영·예방접종 여부는 바뀔 수 있으니 방문 전에 병원·약국으로 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 16) /life/pharmacy/ — 약국
# ══════════════════════════════════════════════════════════════
def build_pharmacy():
    xs = places_by["pharmacy"]
    reg = region_counts(xs)
    always = [x for x in xs if x.get("always")]
    subs = Counter(main_rel(x.get("sub", "")) for x in xs).most_common(6)
    top = top_rated(xs, 15, 5)
    top_rows = [rated_row(i, x) for i, x in enumerate(top, 1)]
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳"] for k, v in zip(REGION_KEYS, reg)]
    al_rows = [[f"<b>{esc(x['name'])}</b>", esc(x.get("addr", "")), esc(x.get("phone", "") or "—")] for x in always]
    sub_rows = [[f"<b>{esc(k or '약국')}</b>", f"{fmt(v)}곳"] for k, v in subs]
    faq = [
        ("청주 24시간 약국은 어디에 있나요?",
         ", ".join(f"{x['name']}({x.get('addr', '')}, {x.get('phone', '')})" for x in always) + f" 등 {len(always)}곳이 24시간으로 등록되어 있습니다. 심야·공휴일 운영은 바뀔 수 있으니 방문 전 전화로 확인하세요."),
        ("청주 약국은 모두 몇 곳인가요?",
         f"청주픽에 등록된 약국은 {fmt(len(xs))}곳입니다. 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳입니다."),
        ("한약국도 따로 있나요?",
         f"세부 분류상 한약국은 {fmt(dict(subs).get('한약국', 0))}곳, 일반 약국은 {fmt(dict(subs).get('약국', 0))}곳입니다."),
        ("약국 데이터 기준일은?", f"{ko_date(places_doc.get('updated', ''))} 기준이며, 운영시간은 바뀔 수 있습니다."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=pharmacy",
        "description": clip(f"{x.get('addr', '')} · {x.get('phone', '')} · 24시간", 140),
    } for x in always]
    il_items += [{
        "name": f"{i}위 {x['name']}",
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=pharmacy",
        "description": clip(f"{REGION_KO.get(x.get('region'), '')} · ★ {x['rating']} ({fmt(x.get('ratingCount') or 0)}) · {x.get('addr', '')}", 140),
    } for i, x in enumerate(top[:8], 1)]
    return {
        "path": "life/pharmacy/", "url": SITE + "/life/pharmacy/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": f"청주 약국 {fmt(len(xs))}곳 총정리 (24시간 약국 {len(always)}곳·구별) | 청주픽",
        "desc": f"청주 약국 {fmt(len(xs))}곳을 상당구 {fmt(reg[0])}·서원구 {fmt(reg[1])}·흥덕구 {fmt(reg[2])}·청원구 {fmt(reg[3])}로 정리했습니다. 24시간 약국 {len(always)}곳의 위치와 전화번호, 한약국 {dict(subs).get('한약국', 0)}곳 정보까지.",
        "ogdesc": f"청주 약국 {fmt(len(xs))}곳 총정리. 흥덕구 {fmt(reg[2])}·상당구 {fmt(reg[0])}·서원구 {fmt(reg[1])}·청원구 {fmt(reg[3])}, 24시간 약국 {len(always)}곳 위치·전화.",
        "keywords": "청주 약국, 청주 24시간 약국, 청주 심야 약국, 청주 한약국, 흥덕구 약국, 상당구 약국, 청주 약국 찾기, 청주픽",
        "kicker": "💊 청주 약국",
        "h1": f"청주 약국 {fmt(len(xs))}곳 총정리",
        "lead": f"청주 약국 {fmt(len(xs))}곳을 구별로 정리하고, 24시간 운영 약국 {len(always)}곳의 위치와 전화번호를 표로 모았습니다.",
        "meta_line": f"약국 {fmt(len(xs))}곳 · 24시간 {len(always)}곳 · {places_doc.get('updated', '')} 기준",
        "cta_href": "/#/life?cat=pharmacy", "cta_label": "청주픽 메인에서 약국 찾기 →",
        "hd_meta": f"약국 {fmt(len(xs))}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("약국", SITE + "/life/pharmacy/")],
        "tiles": [
            ("약국", f"{fmt(len(xs))}곳", f"{places_doc.get('updated', '')} 기준"),
            ("24시간 약국", f"{len(always)}곳", "24시간 표시 약국"),
            ("흥덕구", f"{fmt(reg[2])}곳", "청주 최다"),
            ("상당구", f"{fmt(reg[0])}곳", "2위"),
        ],
        "intro": [
            f"<p>청주픽에 등록된 약국은 모두 <b>{fmt(len(xs))}곳</b>입니다. 구별로는 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳입니다. "
            f"24시간 운영으로 등록된 약국은 {len(always)}곳입니다.</p>",
            f"<p>심야·공휴일 약국 운영시간은 바뀔 수 있으니 방문 전에 표의 전화번호로 확인하세요. "
            f"병원·응급실 정보는 <a href=\"/life/medical/\">청주 병원·의원 페이지</a>에 정리했습니다.</p>",
        ],
        "sections": [
            sec("always", f"24시간 약국 {len(always)}곳", table(["약국", "주소", "전화"], al_rows)),
            sec("by-region", "구별 약국 수", table(["구", "곳 수"], reg_rows, num_cols=(1,))),
            sec("by-sub", "약국 유형", table(["유형", "곳 수"], sub_rows, num_cols=(1,))),
            sec("top", "약국 평점 TOP 15",
                table(["순위", "이름·구", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(2,)),
                note="카카오맵 평점·리뷰 수 기준(리뷰 5개 이상)입니다."),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 24시간 약국 및 평점 상위 약국", "items": il_items},
        "related": [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 응급실 9곳"),
            ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/mart/", "청주 마트·시장", f"{fmt(len(places_by['mart']))}곳"),
            ("/life/admin/", "청주 생활·행정", f"{fmt(len(places_by['life']))}곳"),
        ],
        "source": "카카오맵·청주시 누리집 공개 정보를 바탕으로 정리했습니다.",
        "disclaimer": "약국 운영시간·휴무는 바뀔 수 있으니 방문 전에 전화로 확인하세요.",
        "priority": "0.7", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 17) /life/mart/ — 마트·시장
# ══════════════════════════════════════════════════════════════
def build_mart():
    xs = places_by["mart"]
    reg = region_counts(xs)
    subs = Counter(main_rel(x.get("sub", "")) for x in xs).most_common()
    order = {"대형마트": 0, "하나로마트": 1, "슈퍼마켓": 2, "시장": 3, "식자재마트": 4, "편의점": 5}
    items = sorted(xs, key=lambda x: (order.get(main_rel(x.get("sub", "")), 9), REGION_KEYS.index(x.get("region")) if x.get("region") in REGION_KEYS else 9, x.get("name", "")))
    rows = []
    for x in items:
        rows.append([
            f"<b>{esc(x['name'])}</b>",
            f'<span class="sx-pill">{esc(main_rel(x.get("sub", "")) or "마트")}</span>',
            esc(REGION_KO.get(x.get("region"), "")),
            esc(x.get("addr", "")),
            esc(x.get("phone", "") or "—"),
        ])
    sub_rows = [[f"<b>{esc(k or '기타')}</b>", f"{fmt(v)}곳"] for k, v in subs]
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳"] for k, v in zip(REGION_KEYS, reg)]
    big = [x for x in xs if main_rel(x.get("sub", "")) == "대형마트"]
    faq = [
        ("청주 대형마트는 어디가 있나요?",
         ", ".join(f"{x['name']}({REGION_KO.get(x.get('region'), '')})" for x in big) + f" 등 {len(big)}곳입니다."),
        ("청주 하나로마트는 몇 곳인가요?",
         f"하나로마트는 {fmt(dict(subs).get('하나로마트', 0))}곳, 슈퍼마켓은 {fmt(dict(subs).get('슈퍼마켓', 0))}곳, 대형마트는 {len(big)}곳입니다."),
        ("청주 마트·시장은 모두 몇 곳인가요?",
         f"청주픽에 등록된 마트·시장은 {fmt(len(xs))}곳입니다. 흥덕구 {fmt(reg[2])}곳, 청원구 {fmt(reg[3])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳입니다."),
        ("마트 영업시간은 어디서 보나요?", "청주픽 메인 생활정보 탭에서 마트·시장 카테고리를 열면 영업시간과 지금 문을 연 곳을 확인할 수 있습니다."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=mart",
        "description": clip(f"{main_rel(x.get('sub', ''))} · {REGION_KO.get(x.get('region'), '')} · {x.get('addr', '')}", 140),
    } for x in (big + [x for x in xs if main_rel(x.get("sub", "")) == "하나로마트"][:8])]
    return {
        "path": "life/mart/", "url": SITE + "/life/mart/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": f"청주 마트·시장 {fmt(len(xs))}곳 총정리 (대형마트·하나로마트) | 청주픽",
        "desc": f"청주 마트·시장 {fmt(len(xs))}곳을 대형마트 {fmt(len(big))}곳, 하나로마트 {fmt(dict(subs).get('하나로마트', 0))}곳, 슈퍼마켓 {fmt(dict(subs).get('슈퍼마켓', 0))}곳, 시장·식자재마트로 나눠 정리했습니다. 구별 현황과 주소·전화번호까지 한 번에.",
        "ogdesc": f"청주 마트·시장 {fmt(len(xs))}곳 총정리. 대형마트 {fmt(len(big))}·하나로마트 {fmt(dict(subs).get('하나로마트', 0))}·슈퍼마켓 {fmt(dict(subs).get('슈퍼마켓', 0))}곳, 흥덕구 {fmt(reg[2])}곳 등 구별 현황.",
        "keywords": "청주 마트, 청주 대형마트, 청주 하나로마트, 청주 시장, 청주 슈퍼마켓, 청주 장보기, 이마트 청주, 롯데마트 청주, 청주픽",
        "kicker": "🛒 청주 마트·시장",
        "h1": f"청주 마트·시장 {fmt(len(xs))}곳 총정리",
        "lead": f"청주 마트·시장 {fmt(len(xs))}곳을 대형마트·하나로마트·슈퍼마켓·시장으로 나눠 정리했습니다. 구별 현황과 주소·전화번호를 표로 확인하세요.",
        "meta_line": f"마트·시장 {fmt(len(xs))}곳 · {places_doc.get('updated', '')} 기준",
        "cta_href": "/#/life?cat=mart", "cta_label": "청주픽 메인에서 마트·시장 보기 →",
        "hd_meta": f"마트·시장 {fmt(len(xs))}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("마트·시장", SITE + "/life/mart/")],
        "tiles": [
            ("마트·시장", f"{fmt(len(xs))}곳", f"{places_doc.get('updated', '')} 기준"),
            ("대형마트", f"{len(big)}곳", "이마트·롯데마트 등"),
            ("하나로마트", f"{fmt(dict(subs).get('하나로마트', 0))}곳", "농협 하나로마트"),
            ("슈퍼마켓", f"{fmt(dict(subs).get('슈퍼마켓', 0))}곳", "동네 슈퍼"),
        ],
        "intro": [
            f"<p>청주픽에 등록된 마트·시장은 모두 <b>{fmt(len(xs))}곳</b>입니다. 대형마트 {len(big)}곳, 하나로마트 {fmt(dict(subs).get('하나로마트', 0))}곳, 슈퍼마켓 {fmt(dict(subs).get('슈퍼마켓', 0))}곳, 시장 {fmt(dict(subs).get('시장', 0))}곳, 식자재마트 {fmt(dict(subs).get('식자재마트', 0))}곳, 편의점 {fmt(dict(subs).get('편의점', 0))}곳입니다.</p>",
            f"<p>구별로는 흥덕구 {fmt(reg[2])}곳, 청원구 {fmt(reg[3])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳입니다. "
            f"영업시간과 지금 문을 연 곳은 <a href=\"/#/life?cat=mart\">청주픽 생활정보 탭</a>에서 확인하세요. 청주 할인·이벤트는 <a href=\"/benefits/\">할인·이벤트 페이지</a>에 있습니다.</p>",
        ],
        "sections": [
            sec("by-sub", "유형별 마트·시장", table(["유형", "곳 수"], sub_rows, num_cols=(1,))),
            sec("by-region", "구별 마트·시장", table(["구", "곳 수"], reg_rows, num_cols=(1,))),
            sec("all", f"청주 마트·시장 {fmt(len(xs))}곳 전체 목록",
                table(["이름", "유형", "구", "주소", "전화"], rows)),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 대형마트·하나로마트", "items": il_items},
        "related": [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/deals/", "오늘의 쿠팡 특가", f"{n_deals}건"),
        ],
        "source": "카카오맵·구글 지도 공개 정보와 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "영업시간·휴무·주차 정보는 바뀔 수 있으니 방문 전에 매장에 확인하세요.",
        "priority": "0.7", "changefreq": "monthly",
    }


# ══════════════════════════════════════════════════════════════
# 18) /life/outing/ — 청주 아이랑·나들이
# ══════════════════════════════════════════════════════════════
def build_outing():
    provs = Counter(x.get("province") for x in outing)
    cj = sorted(outing_cj, key=lambda x: (-int(x.get("ratingCount") or 0), x.get("name", "")))
    cj_rows = []
    for i, x in enumerate(cj, 1):
        free = '<span class="sx-pill open">무료</span>' if x.get("free") else "—"
        cj_rows.append([
            f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
            f"<b>{esc(x['name'])}</b><br><span class=\"sx-muted\">{esc(x.get('sub', '') or '')}</span>",
            esc(REGION_KO.get(x.get("region"), "")),
            esc(x.get("addr", "")),
            esc(x.get("phone", "") or "—"),
            free,
            f"★ {float(x['rating']):.1f} ({fmt(x.get('ratingCount') or 0)})" if x.get("rating") is not None else "—",
        ])
    prov_rows = [[f"<b>{esc(PROV_KO.get(k, k))}</b>", f"{v}곳"] for k, v in provs.most_common()]
    free_all = sum(1 for x in outing if x.get("free"))
    free_cj = sum(1 for x in cj if x.get("free"))
    top_cj = cj[:5]
    faq = [
        ("청주 아이랑 가볼만한 곳은 어디인가요?",
         ", ".join(x["name"] for x in top_cj) + f" 등 청주 지역 {len(cj)}곳이 있습니다."),
        ("청주에서 무료로 갈 수 있는 나들이 장소는?",
         ", ".join(x["name"] for x in cj if x.get("free")) + f" 등 청주 지역 {free_cj}곳, 전국 {free_all}곳입니다."),
        ("아이랑 갈 만한 전국 나들이는 몇 곳인가요?",
         f"청주픽에는 전국 나들이 {fmt(len(outing))}곳(18개 시도)이 등록되어 있습니다. 경기 {provs.get('gyeonggi', 0)}곳, 충남 {provs.get('chungnam', 0)}곳, 서울 {provs.get('seoul', 0)}곳 순으로 많습니다."),
        ("나들이 데이터 기준일은?", f"{ko_date(outing_doc.get('updated', ''))} 기준이며, 운영시간·입장료는 바뀔 수 있으니 방문 전에 확인하세요."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=outing",
        "description": clip(f"{x.get('sub', '')} · {REGION_KO.get(x.get('region'), '')} · {x.get('addr', '')} · {'무료' if x.get('free') else '유료/확인'}", 140),
    } for x in cj[:15]]
    return {
        "path": "life/outing/", "url": SITE + "/life/outing/", "updated": outing_doc.get("updated", "2026-12-03"),
        "title": f"청주 아이랑 가볼만한곳·나들이 {fmt(len(outing))}곳 (청주 {len(cj)}곳) | 청주픽",
        "desc": f"청주 아이랑 가볼만한곳과 전국 나들이 {fmt(len(outing))}곳을 정리했습니다. 청주 지역 {len(cj)}곳(청남대, 국립현대미술관 청주, 미동산수목원, 상당산성 등)과 시도별 나들이 수, 무료 나들이 {free_all}곳을 한눈에.",
        "ogdesc": f"청주 아이랑 가볼만한곳·전국 나들이 {fmt(len(outing))}곳. 청주 {len(cj)}곳(청남대·국립현대미술관·미동산수목원), 무료 {free_all}곳, 시도별 현황.",
        "keywords": "청주 아이랑, 청주 가볼만한곳, 청주 나들이, 청주 아이랑 가볼만한곳, 청남대, 국립현대미술관 청주, 미동산수목원, 상당산성, 청주 동물원, 청주픽",
        "kicker": "🎡 청주 아이랑·나들이",
        "h1": f"청주 아이랑 가볼만한곳·나들이 {fmt(len(outing))}곳",
        "lead": f"청주 지역 나들이 {len(cj)}곳과 전국 18개 시도 나들이 {fmt(len(outing))}곳을 정리했습니다. 아이와 반나절 다녀오기 좋은 곳, 무료로 즐길 수 있는 곳을 표로 확인하세요.",
        "meta_line": f"전국 나들이 {fmt(len(outing))}곳 · 청주 {len(cj)}곳 · {outing_doc.get('updated', '')} 기준",
        "cta_href": "/#/life?cat=outing", "cta_label": "청주픽 메인에서 나들이 지도 보기 →",
        "hd_meta": f"나들이 {fmt(len(outing))}곳 · 청주 {len(cj)}곳",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("아이랑·나들이", SITE + "/life/outing/")],
        "tiles": [
            ("전국 나들이", f"{fmt(len(outing))}곳", "18개 시도"),
            ("청주", f"{len(cj)}곳", "청주 지역"),
            ("충북", f"{provs.get('chungbuk', 0)}곳", "청주 제외 충북"),
            ("무료", f"{free_all}곳", f"청주 {free_cj}곳"),
        ],
        "intro": [
            f"<p>청주픽 나들이 정보에는 전국 <b>{fmt(len(outing))}곳</b>, 그중 청주 지역 <b>{len(cj)}곳</b>이 등록되어 있습니다. "
            f"청주에는 청남대, 국립현대미술관 청주, 국립청주박물관, 미동산수목원, 상당산성, 청주랜드, 청주동물원, 문암생태공원 등이 있습니다.</p>",
            f"<p>입장료가 무료인 곳은 전국 {free_all}곳(청주 {free_cj}곳)입니다. "
            f"운영시간·휴관일·입장료는 계절과 행사에 따라 달라질 수 있으니 방문 전에 공식 안내를 확인하세요. "
            f"청주 생활정보 전체는 <a href=\"/life/\">청주 생활정보 페이지</a>, 청주 축제는 <a href=\"/festivals/\">전국 축제·행사 페이지</a>에서 볼 수 있습니다.</p>",
        ],
        "sections": [
            sec("cheongju", f"청주 아이랑·나들이 {len(cj)}곳", table(["순위", "이름·분류", "구", "주소", "전화", "무료", "평점"], cj_rows),
                note=f"{ko_date(outing_doc.get('updated', ''))} 기준 · 리뷰 수 많은 순서 · 운영시간은 방문 전 확인"),
            sec("by-prov", "시도별 나들이 장소 수", table(["지역", "곳 수"], prov_rows, num_cols=(1,))),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 아이랑 가볼만한곳", "items": il_items, "desc": True},
        "related": [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/festivals/", "전국 축제·행사", f"{n_fest}건 · 2027.01~2027.02"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
        ],
        "source": "카카오맵·한국관광공사 등 공개 정보를 바탕으로 정리했습니다.",
        "disclaimer": "운영시간·입장료·휴관일은 바뀔 수 있으니 방문 전에 공식 안내를 확인하세요.",
        "priority": "0.7", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 19) /life/admin/ — 생활·행정
# ══════════════════════════════════════════════════════════════
def build_admin():
    xs = places_by["life"]
    spec_by_name = {x["name"]: x for x in spec_items}

    def kind_of(x):
        if x["name"] in spec_by_name:
            return spec_by_name[x["name"]].get("kind") or "기타"
        if "역" in x["name"]:
            return "철도역"
        if "터미널" in x["name"]:
            return "버스터미널"
        return "기타"

    kinds = Counter(kind_of(x) for x in xs)
    reg = region_counts(xs)
    rows = []
    order_keys = ["시청", "구청", "도서관", "경찰서", "지구대", "파출소", "소방서", "119안전센터"]
    items = sorted(xs, key=lambda x: (order_keys.index(kind_of(x)) if kind_of(x) in order_keys else (50 if kind_of(x) != "행정복지센터" else 99), x.get("name", "")))
    for x in items:
        rows.append([
            f'<span class="sx-pill">{esc(kind_of(x))}</span>',
            f"<b>{esc(x['name'])}</b>",
            esc(REGION_KO.get(x.get("region"), "")),
            esc(x.get("addr", "") or "—"),
            esc(x.get("phone", "") or "—"),
            f'<span class="sx-muted">{esc(x.get("sub", "") or "")}</span>' if x.get("sub") else "—",
        ])
    kind_rows = [[f"<b>{esc(k)}</b>", f"{v}곳"] for k, v in kinds.most_common()]
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳"] for k, v in zip(REGION_KEYS, reg)]
    lib = [x for x in xs if kind_of(x) == "도서관"]
    station = [x for x in xs if "역" in x["name"] or "터미널" in x["name"]]
    faq = [
        ("청주시청과 구청은 어디에 있나요?",
         "청주시청(임시청사)은 상당구 상당로69번길 38, 제2임시청사는 상당구 상당로 314에 있습니다. 상당·서원·흥덕·청원구청도 표에서 주소와 전화번호를 확인하세요."),
        ("청주 행정복지센터는 몇 곳인가요?", f"읍·면·동 행정복지센터는 {fmt(kinds.get('행정복지센터', 0))}곳입니다. 전입신고·등·초본 발급·복지 상담을 합니다."),
        ("청주 도서관은 몇 곳인가요?", ", ".join(x["name"] for x in lib) + f" 등 {len(lib)}곳입니다."),
        ("경찰서·소방서·119안전센터 전화번호는?", "경찰서는 112, 소방서·119안전센터는 119로 연결됩니다. 표의 개별 전화번호도 함께 확인하세요."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=life",
        "description": clip(f"{kind_of(x)} · {REGION_KO.get(x.get('region'), '')} · {x.get('addr', '')} · {x.get('phone', '')}", 140),
    } for x in items if kind_of(x) in ("시청", "구청", "도서관", "경찰서", "소방서")][:15]
    return {
        "path": "life/admin/", "url": SITE + "/life/admin/", "updated": places_doc.get("updated", "2026-12-10"),
        "title": f"청주 생활·행정 {fmt(len(xs))}곳 총정리 (주민센터·도서관·경찰서) | 청주픽",
        "desc": f"청주시청·구청·행정복지센터 {fmt(kinds.get('행정복지센터', 0))}곳, 도서관 {len(lib)}곳, 119안전센터 {fmt(kinds.get('119안전센터', 0))}곳, 지구대 {fmt(kinds.get('지구대', 0))}곳, 파출소 {fmt(kinds.get('파출소', 0))}곳 등 청주 생활·행정 시설 {fmt(len(xs))}곳의 주소와 전화번호를 정리했습니다.",
        "ogdesc": f"청주 생활·행정 {fmt(len(xs))}곳 총정리. 행정복지센터 {fmt(kinds.get('행정복지센터', 0))}·도서관 {len(lib)}·119안전센터 {fmt(kinds.get('119안전센터', 0))}·지구대 {fmt(kinds.get('지구대', 0))}곳 주소·전화.",
        "keywords": "청주시청, 청주 구청, 청주 행정복지센터, 청주 주민센터, 청주 도서관, 청주 경찰서, 청주 소방서, 청주 119, 청주 생활행정, 청주픽",
        "kicker": "🏛️ 청주 생활·행정",
        "h1": f"청주 생활·행정 {fmt(len(xs))}곳 총정리",
        "lead": "청주시청·구청·행정복지센터·도서관·경찰서·소방서·119안전센터 등 생활·행정 시설의 주소와 전화번호를 한 표에 정리했습니다.",
        "meta_line": f"생활·행정 {fmt(len(xs))}곳 · {places_doc.get('updated', '')} 기준",
        "cta_href": "/#/life?cat=life", "cta_label": "청주픽 메인에서 생활·행정 보기 →",
        "hd_meta": f"생활·행정 {fmt(len(xs))}곳 · {places_doc.get('updated', '')}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("생활·행정", SITE + "/life/admin/")],
        "tiles": [
            ("생활·행정", f"{fmt(len(xs))}곳", f"{places_doc.get('updated', '')} 기준"),
            ("행정복지센터", f"{fmt(kinds.get('행정복지센터', 0))}곳", "읍·면·동 주민센터"),
            ("도서관", f"{len(lib)}곳", "시립·구립·작은도서관"),
            ("119안전센터", f"{fmt(kinds.get('119안전센터', 0))}곳", "소방서·119안전센터"),
        ],
        "intro": [
            f"<p>청주픽에 등록된 생활·행정 시설은 모두 <b>{fmt(len(xs))}곳</b>입니다. 행정복지센터 {fmt(kinds.get('행정복지센터', 0))}곳, 도서관 {len(lib)}곳, 119안전센터 {fmt(kinds.get('119안전센터', 0))}곳, 지구대 {fmt(kinds.get('지구대', 0))}곳, 파출소 {fmt(kinds.get('파출소', 0))}곳, 구청 4곳, 경찰서 3곳, 시청 2곳, 소방서 2곳, 세무서 2곳 등입니다.</p>",
            f"<p>구별로는 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳입니다. "
            f"청주시청 임시청사는 상당구 상당로69번길 38에 있고, 신청사는 2029년 3월 완공 예정입니다. "
            f"오송역·청주고속버스터미널도 함께 담았습니다. 병원은 <a href=\"/life/medical/\">병원·의원 페이지</a>, 약국은 <a href=\"/life/pharmacy/\">약국 페이지</a>에 있습니다.</p>",
        ],
        "sections": [
            sec("by-kind", "시설 종류별 곳 수", table(["종류", "곳 수"], kind_rows, num_cols=(1,))),
            sec("by-region", "구별 생활·행정 시설", table(["구", "곳 수"], reg_rows, num_cols=(1,))),
            sec("all", f"청주 생활·행정 {fmt(len(xs))}곳 전체 목록",
                table(["종류", "이름", "구", "주소", "전화", "안내"], rows),
                note=f"{ko_date(places_doc.get('updated', ''))} 기준 · 주소는 지도 좌표 기준이라 표기가 다를 수 있음"),
        ],
        "faq": faq,
        "itemlist": {"name": "청주 시청·구청·도서관·경찰서·소방서", "items": il_items},
        "related": [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 응급실 9곳"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
            ("/news/", "청주 소식·혜택", f"{n_news}건"),
        ],
        "source": "청주시 누리집 읍면동 현황·경찰서·소방서·시립도서관 공식 안내와 카카오맵 장소 정보를 바탕으로 정리했습니다.",
        "disclaimer": "운영시간·주소·전화번호는 바뀔 수 있으니 방문 전에 공식 안내를 확인하세요.",
        "priority": "0.7", "changefreq": "monthly",
    }


# ══════════════════════════════════════════════════════════════
# 20) /gas/{구}/ — 구별 주유소·LPG 최저가 (상당·서원·흥덕·청원)
# ══════════════════════════════════════════════════════════════
def build_gas_gu(gk):
    gu = REGION_KO[gk]
    xs = [x for x in gas_items if x.get("guKey") == gk]
    ranked = sorted(
        xs,
        key=lambda x: (
            (x.get("prices") or {}).get("gasoline", 10 ** 6),
            (x.get("prices") or {}).get("diesel", 10 ** 6),
            x.get("name", ""),
        ),
    )
    by_prod = {
        p: sorted([x for x in xs if (x.get("prices") or {}).get(p)], key=lambda x: (x["prices"][p], x.get("name", "")))
        for p in ("gasoline", "diesel", "premium", "lpg")
    }
    gl = by_prod["gasoline"][0]
    dl = by_prod["diesel"][0]
    pl = by_prod["premium"][0] if by_prod["premium"] else None
    ll = by_prod["lpg"][0] if by_prod["lpg"] else None
    station_n = sum(1 for x in xs if x.get("kind") != "lpg")
    lpg_n = sum(1 for x in xs if x.get("kind") == "lpg")
    self_n = sum(1 for x in xs if x.get("self"))
    bp = {p: len(by_prod[p]) for p in by_prod}

    tiles = [
        ("휘발유 최저가", f"{fmt(gl['prices']['gasoline'])}원", gl["name"]),
        ("경유 최저가", f"{fmt(dl['prices']['diesel'])}원", dl["name"]),
        ("LPG 최저가", (f"{fmt(ll['prices']['lpg'])}원" if ll else "—"),
         (ll["name"] if ll else "LPG 가격 공개 없음")),
        (f"{gu} 주유소·LPG", f"{len(xs)}곳", f"주유소 {station_n} · LPG {lpg_n} · 셀프 {self_n}"),
    ]
    intro = [
        f"<p>청주 {gu}에는 주유소 {station_n}곳과 LPG충전소 {lpg_n}곳, 모두 <b>{len(xs)}곳</b>이 있습니다. "
        f"{gas_when} 오피넷 공시 기준 휘발유 최저가는 {esc(gl['name'])} {fmt(gl['prices']['gasoline'])}원, "
        f"경유는 {esc(dl['name'])} {fmt(dl['prices']['diesel'])}원"
        + (f", 고급휘발유는 {esc(pl['name'])} {fmt(pl['prices']['premium'])}원" if pl else "")
        + (f", LPG는 {esc(ll['name'])} {fmt(ll['prices']['lpg'])}원" if ll else "") + "입니다.</p>",
        f"<p>표의 가격은 각 주유소가 오피넷에 마지막으로 신고한 리터당 가격입니다. {gu} 셀프 주유소는 {self_n}곳이고, "
        f"가격이 공개된 곳은 휘발유 {bp['gasoline']}곳·경유 {bp['diesel']}곳·고급휘발유 {bp['premium']}곳·LPG {bp['lpg']}곳입니다. "
        f"청주 전역 최저가는 <a href=\"/gas/\">청주 최저가 주유소 페이지</a>에서, 전기차 충전소는 <a href=\"/gas/ev/\">{fmt(ev_counts['total'])}곳</a>, "
        f"수소충전소는 <a href=\"/gas/h2/\">{h2_counts['total']}곳</a> 페이지에서 확인하세요.</p>",
    ]

    stat_rows = []
    for p in ("gasoline", "diesel", "premium", "lpg"):
        ys = by_prod[p]
        if not ys:
            stat_rows.append([f"<b>{GAS_LABEL[p]}</b>", "0곳", "—", "—", "—"])
            continue
        prices = [y["prices"][p] for y in ys]
        stat_rows.append([
            f"<b>{GAS_LABEL[p]}</b>", f"{fmt(len(ys))}곳",
            f"{fmt(min(prices))}원 <span class=\"sx-muted\">({esc(ys[0]['name'])})</span>",
            f"{fmt(max(prices))}원", f"{fmt(round(sum(prices) / len(prices)))}원",
        ])
    brand_rows = []
    for brand, cnt in Counter(x.get("brand") or "기타" for x in xs).most_common():
        ys = [x for x in by_prod["gasoline"] if (x.get("brand") or "기타") == brand]
        low = (f"{fmt(ys[0]['prices']['gasoline'])}원 <span class=\"sx-muted\">({esc(ys[0]['name'])})</span>" if ys else "—")
        brand_rows.append([f"<b>{esc(brand)}</b>", f"{cnt}곳", low])
    rows = []
    for i, x in enumerate(ranked, 1):
        prices = x.get("prices") or {}
        self_tag = ' <span class="sx-pill open">셀프</span>' if x.get("self") else ""
        price_cells = [f"<b>{fmt(prices[p])}</b>" if prices.get(p) else "—" for p in ("gasoline", "diesel", "premium", "lpg")]
        rows.append([
            f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
            f"<b>{esc(x['name'])}</b>{self_tag}<br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
            esc(x.get("brand", "—") or "—"),
            *price_cells,
        ])
    sections = [
        sec("summary", f"{gu} 유종별 가격 현황",
            table(["유종", "가격 공개", "최저가", "최고가", "평균"], stat_rows, num_cols=(1, 2, 3, 4)),
            note=f"{esc(gas_when)} 오피넷 공시 기준 · 리터당 가격"),
        sec("by-brand", f"{gu} 브랜드별 주유소",
            table(["브랜드", "곳 수", "휘발유 최저가"], brand_rows, num_cols=(1,))),
        sec("all", f"{gu} 주유소·LPG {len(xs)}곳 전체 목록",
            table(["순위", "주유소", "브랜드", "휘발유", "경유", "고급휘발유", "LPG"], rows, num_cols=(3, 4, 5, 6)),
            note=f"{esc(gas_when)} 오피넷 공시 기준 · 리터당 가격(원/L) · 휘발유 가격이 낮은 순서 · 가격 미공개는 —"),
    ]
    g2 = by_prod["gasoline"][1] if len(by_prod["gasoline"]) > 1 else None
    g3 = by_prod["gasoline"][2] if len(by_prod["gasoline"]) > 2 else None
    faq = [
        (f"{gu}에서 휘발유가 가장 싼 주유소는 어디인가요?",
         f"{gas_when} 오피넷 공시 기준 {gl['name']}이 리터당 {fmt(gl['prices']['gasoline'])}원으로 가장 쌉니다."
         + (f" 이어 {g2['name']} {fmt(g2['prices']['gasoline'])}원" if g2 else "")
         + (f", {g3['name']} {fmt(g3['prices']['gasoline'])}원" if g3 else "") + " 순입니다."),
        (f"{gu} 주유소·LPG 충전소는 모두 몇 곳인가요?",
         f"주유소 {station_n}곳과 LPG충전소 {lpg_n}곳을 합쳐 {len(xs)}곳입니다. 셀프 주유소는 {self_n}곳이고, "
         f"유종별 가격 공개 곳은 휘발유 {bp['gasoline']}곳·경유 {bp['diesel']}곳·고급휘발유 {bp['premium']}곳·LPG {bp['lpg']}곳입니다."),
        (f"{gu} LPG 충전소 최저가는 얼마인가요?",
         (f"{ll['name']}이 리터당 {fmt(ll['prices']['lpg'])}원으로 {gu}에서 가장 쌉니다. LPG 가격이 공개된 곳은 {bp['lpg']}곳입니다."
          if ll else f"{gu}에는 LPG 가격이 공개된 충전소가 없습니다.")),
        (f"{gu} 주유소 가격은 언제 기준인가요?",
         f"한국석유공사 오피넷 공시를 매일 새벽에 반영합니다. 이 페이지는 {gas_when} 기준이며, 실제 주유 전 가격은 청주픽 주유소 탭에서 한 번 더 확인하세요."),
    ]
    il_items = [{
        "name": f"휘발유 {i}위 {x['name']} {fmt(x['prices']['gasoline'])}원",
        "url": f"{SITE}/#/gas?gu={gk}",
        "description": f"{gu} · {x.get('brand', '') or '브랜드 미상'} · {x.get('addr', '')}",
    } for i, x in enumerate(by_prod["gasoline"][:5], 1)]
    other_gu = []
    for ok in REGION_KEYS:
        if ok == gk:
            continue
        oxs = [x for x in gas_items if x.get("guKey") == ok]
        ogs = sorted([x for x in oxs if (x.get("prices") or {}).get("gasoline")], key=lambda x: x["prices"]["gasoline"])
        other_gu.append((
            f"/gas/{ok}/", f"{REGION_KO[ok]} 주유소 최저가",
            (f"{len(oxs)}곳 · 휘발유 {fmt(ogs[0]['prices']['gasoline'])}원~" if ogs else f"{len(oxs)}곳"),
        ))
    h2_low = min([s["price"] for s in h2_items if s.get("price")] or [0])
    related = [
        ("/gas/", "청주 최저가 주유소·LPG 전체", f"{gas_counts['total']}곳 · {gas_updated} 기준"),
        *other_gu,
        ("/gas/ev/", "청주 전기차 충전소", f"{fmt(ev_counts['total'])}곳 · 충전기 {fmt(ev_counts['chargers'])}기"),
        ("/gas/h2/", "청주 수소충전소", f"{h2_counts['total']}곳 · {fmt(h2_low)}원~"),
    ]
    return {
        "path": f"gas/{gk}/", "url": SITE + f"/gas/{gk}/", "updated": gas_updated,
        "title": f"{gu} 최저가 주유소·LPG 가격 비교 ({len(xs)}곳, 휘발유 {fmt(gl['prices']['gasoline'])}원~) | 청주픽",
        "desc": f"청주 {gu} 주유소·LPG 충전소 {len(xs)}곳의 휘발유·경유·고급휘발유·LPG 가격을 비교합니다. {gas_when} 오피넷 공시 기준 휘발유 최저 {fmt(gl['prices']['gasoline'])}원({gl['name']}), 경유 {fmt(dl['prices']['diesel'])}원"
                + (f", 고급휘발유 {fmt(pl['prices']['premium'])}원" if pl else "")
                + (f", LPG {fmt(ll['prices']['lpg'])}원" if ll else "")
                + f". {gu} 주유소 {len(xs)}곳 전체 목록과 브랜드별 현황까지.",
        "ogdesc": f"청주 {gu} 주유소 {len(xs)}곳 가격 비교. {gas_updated} 기준 휘발유 최저 {fmt(gl['prices']['gasoline'])}원({gl['name']}), 경유 {fmt(dl['prices']['diesel'])}원"
                  + (f", LPG {fmt(ll['prices']['lpg'])}원" if ll else "") + "~",
        "keywords": f"{gu} 주유소, 청주 {gu} 최저가 주유소, {gu} 휘발유 최저가, {gu} 경유 가격, {gu} LPG 충전소, {gu} 고급휘발유, 청주 주유소 비교, 청주픽",
        "kicker": f"⛽ 청주 {gu} 주유소 · 최저가",
        "h1": f"{gu} 최저가 주유소·LPG 가격 비교",
        "lead": f"청주 {gu} 주유소 {station_n}곳과 LPG충전소 {lpg_n}곳, 모두 {len(xs)}곳의 휘발유·경유·고급휘발유·LPG 가격을 정리했습니다. {gas_when} 오피넷 공시 기준 가장 싼 주유소와 브랜드별 현황을 확인하세요.",
        "meta_line": f"{gu} 주유소·LPG {len(xs)}곳 · {gas_when} 오피넷 기준 · 매일 새벽 갱신",
        "cta_href": f"/#/gas?gu={gk}", "cta_label": f"청주픽 메인에서 {gu} 주유소 찾기 →",
        "hd_meta": f"{gu} 주유소·LPG {len(xs)}곳 · {gas_updated}",
        "crumbs": [("청주픽", SITE + "/"), ("주유소·충전소", SITE + "/gas/"), (f"{gu} 주유소", SITE + f"/gas/{gk}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"{gu} 휘발유 최저가 주유소", "items": il_items},
        "related": related,
        "source": "한국석유공사 오피넷(www.opinet.co.kr) 공시 가격을 청주픽 스크립트로 수집했습니다.",
        "disclaimer": "주유소 가격은 각 사가 오피넷에 신고한 값이라 실제 판매가와 다를 수 있습니다. 주유 전 공식 가격을 확인하세요.",
        "priority": "0.9", "changefreq": "daily",
    }


# ══════════════════════════════════════════════════════════════
# 21) /life/night-pharmacy/ — 청주 심야·공휴일·24시간 약국
# ══════════════════════════════════════════════════════════════
def build_night_pharmacy():
    xs = places_by["pharmacy"]
    updated = places_doc.get("updated", "2026-12-10")

    def order(x):
        return (REGION_KEYS.index(x.get("region")) if x.get("region") in REGION_KEYS else 9, x.get("name", ""))

    always = sorted([x for x in xs if x.get("always")], key=order)
    night_tag = [x for x in xs if "야간진료" in (x.get("tags") or []) or "심야" in (x.get("tags") or [])]
    late = [x for x in xs if opens_late(x)]
    night_ids = {x["id"] for x in night_tag} | {x["id"] for x in late} | {x["id"] for x in always}
    hol_ids = {x["id"] for x in xs if "공휴일약국" in (x.get("tags") or []) or opens_sunday(x)}
    night = sorted([x for x in xs if x["id"] in night_ids], key=order)
    hol = sorted([x for x in xs if x["id"] in hol_ids], key=order)

    def ph_row(x):
        tags = []
        if x.get("always"):
            tags.append('<span class="sx-pill open">24시간</span>')
        if "야간진료" in (x.get("tags") or []) or "심야" in (x.get("tags") or []):
            tags.append('<span class="sx-pill warm">야간</span>')
        if "공휴일약국" in (x.get("tags") or []) or opens_sunday(x):
            tags.append('<span class="sx-pill">일·공휴일</span>')
        name = f"<b>{esc(x['name'])}</b>" + ((" " + " ".join(tags)) if tags else "")
        return [
            name,
            esc(REGION_KO.get(x.get("region"), "")),
            esc(x.get("phone") or "—"),
            esc(hours_summary(x)),
            esc(x.get("addr", "")),
        ]

    reg_rows = []
    for gk in REGION_KEYS:
        gxs = [x for x in xs if x.get("region") == gk]
        reg_rows.append([
            f"<b>{REGION_KO[gk]}</b>", f"{fmt(len(gxs))}곳",
            f"{fmt(sum(1 for x in night if x.get('region') == gk))}곳",
            f"{fmt(sum(1 for x in hol if x.get('region') == gk))}곳",
            f"{fmt(sum(1 for x in always if x.get('region') == gk))}곳",
        ])
    always_names = ", ".join(f"{x['name']}({REGION_KO.get(x.get('region'), '')})" for x in always)
    tiles = [
        ("24시간 약국", f"{len(always)}곳", always_names or "—"),
        ("야간·심야 약국", f"{len(night)}곳", f"야간진료·심야 {len(night_tag)}곳 등"),
        ("일요일·공휴일", f"{len(hol)}곳", "공휴일약국·일요일 운영"),
        ("전체 약국", f"{fmt(len(xs))}곳", f"{updated} 기준"),
    ]
    intro = [
        f"<p>{ko_date(updated)} 기준 청주 약국 {fmt(len(xs))}곳 가운데 밤이나 휴일에 문을 여는 약국을 따로 모았습니다. "
        f"24시간 운영 약국은 {len(always)}곳({esc(always_names)})이고, 야간진료·심야 표시가 있거나 20시 이후에 여는 약국은 중복 없이 <b>{len(night)}곳</b>, "
        f"공휴일약국 표시가 있거나 일요일 진료 시간이 등록된 약국은 <b>{len(hol)}곳</b>입니다.</p>",
        f"<p>약국 영업시간은 카카오맵·공공 데이터에 등록된 값을 기준으로 정리했습니다. 공휴일·심야 운영은 약국 사정에 따라 바뀔 수 있으니 방문 전에 표의 전화번호로 확인하세요. "
        f"전체 약국과 24시간 약국은 <a href=\"/life/pharmacy/\">청주 약국 페이지</a>, 병원·응급실은 <a href=\"/life/night-hospital/\">청주 야간·휴일 병원 페이지</a>에 있습니다.</p>",
    ]
    sections = [
        sec("always", f"24시간 약국 {len(always)}곳",
            table(["약국", "구", "전화", "영업시간", "주소"], [ph_row(x) for x in always]),
            note="24시간 운영으로 등록된 약국입니다. 심야 출입·조제 가능 여부는 전화로 확인하세요."),
        sec("night", f"야간·심야 약국 {len(night)}곳",
            table(["약국", "구", "전화", "영업시간", "주소"], [ph_row(x) for x in night]),
            note=f"야간진료·심야 표시 {len(night_tag)}곳, 22시 이후까지 영업하거나 20시 이후 여는 곳 {len(late)}곳, 24시간 {len(always)}곳을 중복 없이 합친 목록입니다."),
        sec("holiday", f"일요일·공휴일 약국 {len(hol)}곳",
            table(["약국", "구", "전화", "영업시간", "주소"], [ph_row(x) for x in hol]),
            note="공휴일약국 표시가 있거나 일요일 영업시간이 등록된 약국입니다. 공휴일 운영 여부는 방문 전에 확인하세요."),
        sec("by-gu", "구별 약국·야간·공휴일 현황",
            table(["구", "전체 약국", "야간·심야", "일요일·공휴일", "24시간"], reg_rows, num_cols=(1, 2, 3, 4))),
    ]
    n_heung = sum(1 for x in night if x.get("region") == "heungdeok")
    n_seo = sum(1 for x in night if x.get("region") == "seowon")
    n_sang = sum(1 for x in night if x.get("region") == "sangdang")
    n_cheong = sum(1 for x in night if x.get("region") == "cheongwon")
    h_heung = sum(1 for x in hol if x.get("region") == "heungdeok")
    h_seo = sum(1 for x in hol if x.get("region") == "seowon")
    h_sang = sum(1 for x in hol if x.get("region") == "sangdang")
    h_cheong = sum(1 for x in hol if x.get("region") == "cheongwon")
    faq = [
        ("청주 24시간 약국은 어디에 있나요?",
         ", ".join(f"{x['name']}({x.get('addr', '')}, {x.get('phone', '')})" for x in always)
         + f" 등 {len(always)}곳이 24시간으로 등록되어 있습니다. 심야·공휴일 운영은 바뀔 수 있으니 방문 전 전화로 확인하세요."),
        ("청주 심야·야간 약국은 몇 곳인가요?",
         f"야간진료·심야 표시 {len(night_tag)}곳, 22시 이후까지 영업하거나 20시 이후 여는 곳 {len(late)}곳, 24시간 {len(always)}곳을 중복 없이 합쳐 {len(night)}곳입니다. "
         f"흥덕구 {fmt(n_heung)}곳으로 가장 많고, 서원구 {fmt(n_seo)}곳, 상당구 {fmt(n_sang)}곳, 청원구 {fmt(n_cheong)}곳입니다."),
        ("일요일·공휴일에 문 여는 약국은 몇 곳인가요?",
         f"공휴일약국 표시가 있거나 일요일 영업시간이 등록된 약국은 {len(hol)}곳입니다. 흥덕구 {fmt(h_heung)}곳, 서원구 {fmt(h_seo)}곳, 상당구 {fmt(h_sang)}곳, 청원구 {fmt(h_cheong)}곳 순입니다."),
        ("약국 영업시간은 언제 기준인가요?",
         f"{ko_date(updated)} 기준이며, 영업시간·휴무는 바뀔 수 있습니다. 방문 전에 표의 전화번호로 확인하세요."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=pharmacy",
        "description": clip(f"{REGION_KO.get(x.get('region'), '')} · {hours_summary(x)} · {x.get('phone', '')}", 140),
    } for x in always + [y for y in night if y["id"] not in {z["id"] for z in always}][:10]]
    return {
        "path": "life/night-pharmacy/", "url": SITE + "/life/night-pharmacy/", "updated": updated,
        "title": f"청주 심야·공휴일 약국 총정리 (24시간 {len(always)}곳·야간 {len(night)}곳) | 청주픽",
        "desc": f"청주에서 밤늦게나 일요일·공휴일에 문 여는 약국을 정리했습니다. 24시간 약국 {len(always)}곳, 야간·심야 약국 {len(night)}곳, 일요일·공휴일 약국 {len(hol)}곳의 위치·전화번호·영업시간을 구별로 확인하세요. {updated} 기준.",
        "ogdesc": f"청주 심야·공휴일 약국 총정리. 24시간 {len(always)}곳·야간·심야 {len(night)}곳·일요일·공휴일 {len(hol)}곳 위치·전화·영업시간.",
        "keywords": "청주 24시간 약국, 청주 심야 약국, 청주 야간 약국, 청주 공휴일 약국, 청주 일요일 약국, 흥덕구 약국, 상당구 약국, 청주픽",
        "kicker": "💊 청주 심야·공휴일 약국",
        "h1": "청주 심야·공휴일 약국 총정리",
        "lead": f"청주 약국 {fmt(len(xs))}곳 중 밤이나 일요일·공휴일에 문을 여는 약국을 모았습니다. 24시간 약국 {len(always)}곳, 야간·심야 약국 {len(night)}곳, 일요일·공휴일 약국 {len(hol)}곳입니다.",
        "meta_line": f"24시간 {len(always)}곳 · 야간·심야 {len(night)}곳 · 일요일·공휴일 {len(hol)}곳 · {updated} 기준",
        "cta_href": "/#/life?cat=pharmacy", "cta_label": "청주픽 메인에서 야간 약국 찾기 →",
        "hd_meta": f"심야·공휴일 약국 {len(night)}곳 · {updated}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("약국", SITE + "/life/pharmacy/"), ("심야·공휴일 약국", SITE + "/life/night-pharmacy/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": "청주 24시간·야간·공휴일 약국", "items": il_items},
        "related": [
            ("/life/pharmacy/", "청주 약국 전체", f"{fmt(len(xs))}곳 · 구별·24시간"),
            ("/life/night-hospital/", "청주 야간·휴일 병원", "응급실·야간진료·일요일 진료"),
            ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 진료과별"),
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
        ],
        "source": "카카오맵·공공 데이터에 등록된 약국 영업시간과 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "약국 운영시간·휴무·공휴일 운영은 바뀔 수 있으니 방문 전에 전화로 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 22) /life/night-hospital/ — 청주 야간·일요일·응급 병원
# ══════════════════════════════════════════════════════════════
def build_night_hospital():
    xs = places_by["medical"]
    updated = places_doc.get("updated", "2026-12-10")

    def order(x):
        return (REGION_KEYS.index(x.get("region")) if x.get("region") in REGION_KEYS else 9, x.get("sub") or "", x.get("name", ""))

    emergency = sorted([x for x in xs if x.get("emergency")], key=order)
    always = [x for x in xs if x.get("always")]
    night_tag = [x for x in xs if "야간진료" in (x.get("tags") or [])]
    late = [x for x in xs if opens_late(x)]
    night_ids = {x["id"] for x in emergency} | {x["id"] for x in always} | {x["id"] for x in night_tag} | {x["id"] for x in late}
    hol_ids = {x["id"] for x in xs if opens_sunday(x)} | {x["id"] for x in emergency} | {x["id"] for x in always}
    night = sorted([x for x in xs if x["id"] in night_ids], key=order)
    hol = sorted([x for x in xs if x["id"] in hol_ids], key=order)
    sun_n = len([x for x in xs if opens_sunday(x)])
    peds_night = [x for x in night if "소아" in (x.get("sub") or "") or "소아" in " ".join(x.get("tags") or [])]

    def med_row(x):
        tags = []
        if x.get("emergency"):
            tags.append('<span class="sx-pill warm">응급실</span>')
        if x.get("always"):
            tags.append('<span class="sx-pill open">24시간</span>')
        if "야간진료" in (x.get("tags") or []):
            tags.append('<span class="sx-pill">야간진료</span>')
        name = f"<b>{esc(x['name'])}</b>" + ((" " + " ".join(tags)) if tags else "")
        return [name, esc(x.get("sub") or "—"), esc(REGION_KO.get(x.get("region"), "")), esc(x.get("phone") or "—"), esc(hours_summary(x))]

    er_rows = [[
        f"<b>{esc(x['name'])}</b>", esc(REGION_KO.get(x.get("region"), "")),
        esc(x.get("addr", "")), esc(x.get("phone") or "—"),
    ] for x in emergency]
    reg_rows = []
    for gk in REGION_KEYS:
        gxs = [x for x in xs if x.get("region") == gk]
        reg_rows.append([
            f"<b>{REGION_KO[gk]}</b>", f"{fmt(len(gxs))}곳",
            f"{fmt(sum(1 for x in night if x.get('region') == gk))}곳",
            f"{fmt(sum(1 for x in hol if x.get('region') == gk))}곳",
            f"{fmt(sum(1 for x in emergency if x.get('region') == gk))}곳",
        ])
    tiles = [
        ("응급실 24시간", f"{len(emergency)}곳", "응급실 운영 병원"),
        ("야간진료·응급", f"{len(night)}곳", f"야간진료 {len(night_tag)}곳·응급실 {len(emergency)}곳 등"),
        ("일요일 진료", f"{len(hol)}곳", "일요일 영업·응급실·24시간"),
        ("전체 병의원", f"{fmt(len(xs))}곳", f"{updated} 기준"),
    ]
    intro = [
        f"<p>{ko_date(updated)} 기준 청주 병의원 {fmt(len(xs))}곳 가운데 밤이나 일요일·공휴일에 진료하는 곳을 모았습니다. "
        f"응급실 운영 병원은 {len(emergency)}곳({esc(', '.join(x['name'] for x in emergency))})이고, "
        f"응급실·24시간·야간진료 표시나 20시 이후 영업시간이 있는 병의원은 중복 없이 <b>{len(night)}곳</b>, "
        f"일요일 진료 시간이 등록됐거나 응급실·24시간인 병의원은 <b>{len(hol)}곳</b>입니다.</p>",
        f"<p>진료시간은 카카오맵·청주시·똑닥 공개 정보에 등록된 값을 기준으로 정리했습니다. 야간진료·휴진은 병원마다 달라 바뀔 수 있으니 방문 전에 표의 전화번호로 확인하세요. "
        f"약국은 <a href=\"/life/night-pharmacy/\">청주 심야·공휴일 약국 페이지</a>, 전체 병의원은 <a href=\"/life/medical/\">청주 병원·의원 페이지</a>에 있습니다.</p>",
    ]
    sections = [
        sec("emergency", f"응급실 운영 병원 {len(emergency)}곳",
            table(["병원", "구", "주소", "전화"], er_rows),
            note="응급실 진료 가능 여부는 방문 전 전화로 확인하세요."),
        sec("night", f"야간진료·응급 병의원 {len(night)}곳",
            table(["병의원", "분류", "구", "전화", "영업시간"], [med_row(x) for x in night]),
            note=f"응급실 {len(emergency)}곳, 24시간 {len(always)}곳, 야간진료 표시 {len(night_tag)}곳, 22시 이후까지 영업하거나 20시 이후 여는 곳 {len(late)}곳을 중복 없이 합친 목록입니다."),
        sec("sunday", f"일요일·공휴일 진료 병의원 {len(hol)}곳",
            table(["병의원", "분류", "구", "전화", "영업시간"], [med_row(x) for x in hol]),
            note=f"일요일 영업시간이 등록된 곳 {sun_n}곳에 응급실 {len(emergency)}곳과 24시간 {len(always)}곳을 더해 중복 없이 정리했습니다."),
        sec("by-gu", "구별 병의원·야간·일요일 현황",
            table(["구", "전체 병의원", "야간·응급", "일요일·공휴일", "응급실"], reg_rows, num_cols=(1, 2, 3, 4))),
    ]
    nh = sum(1 for x in night if x.get("region") == "heungdeok")
    ns = sum(1 for x in night if x.get("region") == "sangdang")
    ncw = sum(1 for x in night if x.get("region") == "cheongwon")
    nsw = sum(1 for x in night if x.get("region") == "seowon")
    faq = [
        ("청주 응급실이 있는 병원은 어디인가요?",
         ", ".join(f"{x['name']}({REGION_KO.get(x.get('region'), '')})" for x in emergency)
         + f" 등 {len(emergency)}곳입니다. 응급실 진료 가능 여부는 방문 전에 전화로 확인하세요."),
        ("청주에서 밤에 진료하는 병원(야간진료)은 몇 곳인가요?",
         f"응급실 {len(emergency)}곳, 24시간 표시 {len(always)}곳, 야간진료 표시 {len(night_tag)}곳, 20시 이후까지 여는 곳 {len(late)}곳을 중복 없이 합쳐 {len(night)}곳입니다. "
         f"흥덕구 {fmt(nh)}곳이 가장 많고, 상당구 {fmt(ns)}곳, 청원구 {fmt(ncw)}곳, 서원구 {fmt(nsw)}곳 순입니다."),
        ("일요일·공휴일에 문 여는 병원은 몇 곳인가요?",
         f"일요일 영업시간이 등록된 병의원 {sun_n}곳에 응급실 {len(emergency)}곳과 24시간 {len(always)}곳을 더해 중복 없이 {len(hol)}곳입니다. 표의 영업시간을 확인하고 방문 전에 전화로 확인하세요."),
        ("청주 소아과 야간진료는 어디서 보나요?",
         (", ".join(x["name"] for x in peds_night[:6]) + f" 등 {len(peds_night)}곳이 야간·응급 진료 목록에 포함되어 있습니다. 소아 진료 가능 시간은 병원마다 달라 방문 전에 확인하세요."
          if peds_night else "소아청소년과가 포함된 야간진료 병원은 데이터에서 확인되지 않았습니다.")),
        ("병원 진료시간 데이터 기준일은 언제인가요?",
         f"{ko_date(updated)} 기준이며, 진료시간·휴진은 바뀔 수 있으니 방문 전에 병원으로 확인하세요."),
    ]
    il_items = [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=medical",
        "description": clip(f"{x.get('sub', '')} · {REGION_KO.get(x.get('region'), '')} · {x.get('addr', '')} · {x.get('phone', '')}", 140),
    } for x in emergency]
    il_items += [{
        "name": x["name"],
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat=medical&late=1",
        "description": clip(f"{x.get('sub', '')} · {REGION_KO.get(x.get('region'), '')} · {hours_summary(x)} · {x.get('phone', '')}", 140),
    } for x in night if not x.get("emergency")][:10]
    return {
        "path": "life/night-hospital/", "url": SITE + "/life/night-hospital/", "updated": updated,
        "title": f"청주 야간·휴일 병원 총정리 (응급실 {len(emergency)}곳·야간진료 {len(night)}곳) | 청주픽",
        "desc": f"청주에서 밤이나 일요일·공휴일에 진료하는 병원을 정리했습니다. 응급실 운영 병원 {len(emergency)}곳, 야간진료·응급 병의원 {len(night)}곳, 일요일 진료 병의원 {len(hol)}곳의 분류·전화·영업시간을 확인하세요. {updated} 기준.",
        "ogdesc": f"청주 야간·휴일 병원 총정리. 응급실 {len(emergency)}곳·야간진료·응급 {len(night)}곳·일요일 진료 {len(hol)}곳, 분류·전화·영업시간.",
        "keywords": "청주 야간 병원, 청주 응급실, 청주 일요일 병원, 청주 공휴일 병원, 청주 소아과 야간, 청주 24시간 병원, 청주 야간진료, 청주픽",
        "kicker": "🏥 청주 야간·휴일 병원",
        "h1": "청주 야간·휴일 병원 총정리",
        "lead": f"청주 병의원 {fmt(len(xs))}곳 중 응급실 {len(emergency)}곳, 야간진료·응급 병의원 {len(night)}곳, 일요일 진료 병의원 {len(hol)}곳을 모았습니다. 밤·휴일 방문 전에 표에서 전화번호와 영업시간을 확인하세요.",
        "meta_line": f"응급실 {len(emergency)}곳 · 야간·응급 {len(night)}곳 · 일요일 진료 {len(hol)}곳 · {updated} 기준",
        "cta_href": "/#/life?cat=medical", "cta_label": "청주픽 메인에서 병원·약국 찾기 →",
        "hd_meta": f"야간·휴일 병원 {len(night)}곳 · {updated}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("병원·의원", SITE + "/life/medical/"), ("야간·휴일 병원", SITE + "/life/night-hospital/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": "청주 응급실·야간진료 병원", "items": il_items},
        "related": [
            ("/life/medical/", "청주 병원·의원 전체", f"{fmt(len(xs))}곳 · 진료과별"),
            ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
        ],
        "source": "카카오맵·청주시 누리집·국민건강보험공단·똑닥 공개 정보와 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "진료시간·응급실 운영·휴진은 바뀔 수 있으니 방문 전에 병원으로 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 23) /life/{구}/ — 구별 생활정보 (맛집·카페·병원·약국·주유소)
# ══════════════════════════════════════════════════════════════
def build_life_gu(gk):
    gu = REGION_KO[gk]
    updated = places_doc.get("updated", "2026-12-10")
    xs = [x for x in places if x.get("region") == gk]
    cat_n = {c: sum(1 for x in xs if x.get("cat") == c) for c in GOODS}
    ranked = [x for x in xs if x.get("rating") is not None and int(x.get("ratingCount") or 0) >= 30]
    ranked.sort(key=lambda x: (-float(x["rating"]), -int(x.get("ratingCount") or 0), x.get("name", "")))
    top = ranked[:20]
    cat_rows = []
    for c in GOODS:
        city = len(places_by[c])
        n = cat_n[c]
        pct = f"{round(n / city * 100, 1)}%" if city else "—"
        cat_rows.append([
            f"<a href=\"/life/{c if c != 'life' else 'admin'}/\"><b>{esc(GOODS_KO[c])}</b></a>",
            f"<b>{fmt(n)}곳</b>", f"{fmt(city)}곳", pct,
        ])
    top_rows = []
    for i, x in enumerate(top, 1):
        name = f"<b>{esc(x['name'])}</b>"
        if str(x.get("map", "")).startswith("http"):
            name = f"<a href=\"{esc(x['map'])}\" target=\"_blank\" rel=\"noopener noreferrer\"><b>{esc(x['name'])}</b></a>"
        top_rows.append([
            f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
            name,
            f'<span class="sx-pill">{esc(GOODS_KO.get(x.get("cat"), x.get("cat", "")))}</span>',
            f"★ {float(x['rating']):.1f} <span class=\"sx-muted\">({fmt(x.get('ratingCount') or 0)})</span>",
            esc(x.get("addr", "")),
            esc(x.get("phone") or "—"),
        ])
    gxs = [x for x in gas_items if x.get("guKey") == gk]
    g_rank = sorted([x for x in gxs if (x.get("prices") or {}).get("gasoline")], key=lambda x: x["prices"]["gasoline"])
    gl = g_rank[0] if g_rank else None
    emer = [x for x in xs if x.get("cat") == "medical" and x.get("emergency")]
    ph24 = [x for x in xs if x.get("cat") == "pharmacy" and x.get("always")]
    night_ph_n = sum(1 for x in xs if x.get("cat") == "pharmacy" and (
        x.get("always") or "야간진료" in (x.get("tags") or []) or "심야" in (x.get("tags") or []) or opens_late(x)))
    hol_ph_n = sum(1 for x in xs if x.get("cat") == "pharmacy" and ("공휴일약국" in (x.get("tags") or []) or opens_sunday(x)))
    city_share = round(len(xs) / n_places * 100, 1) if n_places else 0
    tiles = [
        (f"{gu} 생활정보", f"{fmt(len(xs))}곳", f"청주 전체의 {city_share}%"),
        ("식당·맛집", f"{fmt(cat_n['food'])}곳", f"카페 {fmt(cat_n['cafe'])}·술집 {fmt(cat_n['bar'])}"),
        ("병의원·약국", f"{fmt(cat_n['medical'] + cat_n['pharmacy'])}곳", f"병의원 {fmt(cat_n['medical'])}·약국 {fmt(cat_n['pharmacy'])}"),
        (f"{gu} 휘발유 최저", (f"{fmt(gl['prices']['gasoline'])}원" if gl else "—"), (gl["name"] if gl else "주유소 정보 없음")),
    ]
    top_line = ", ".join(f"{x['name']}(★ {float(x['rating']):.1f})" for x in top[:3]) if top else ""
    intro = [
        f"<p>청주 {gu}에는 청주픽 생활정보에 등록된 장소가 <b>{fmt(len(xs))}곳</b>입니다. 식당·맛집 {fmt(cat_n['food'])}곳, 카페·빵집 {fmt(cat_n['cafe'])}곳, 술집·야식 {fmt(cat_n['bar'])}곳, "
        f"병의원 {fmt(cat_n['medical'])}곳, 약국 {fmt(cat_n['pharmacy'])}곳, 마트·시장 {fmt(cat_n['mart'])}곳, 생활·행정 {fmt(cat_n['life'])}곳입니다.</p>",
        f"<p>리뷰 30개 이상 기준 평점 상위는 {esc(top_line)} 순입니다. {gu} 응급실 운영 병원은 {len(emer)}곳, 24시간 약국은 {len(ph24)}곳, 야간·심야 약국은 {night_ph_n}곳, 일요일·공휴일 약국은 {hol_ph_n}곳입니다. "
        + (f"{gu} 휘발유 최저가는 {esc(gl['name'])} {fmt(gl['prices']['gasoline'])}원입니다. " if gl else "")
        + f"구별 주유소 전체 가격은 <a href=\"/gas/{gk}/\">{gu} 주유소 페이지</a>, 다른 구 생활정보는 아래 구별 페이지에서 볼 수 있습니다.</p>",
    ]
    sections = [
        sec("by-cat", f"{gu} 분류별 장소 수",
            table(["분류", f"{gu}", "청주 전체", "비중"], cat_rows, num_cols=(1, 2, 3)),
            note=f"장소 기준일 {updated} · 비중은 청주 전체의 같은 분류 중 {gu} 비율"),
        sec("top", f"{gu} 평점 TOP 20",
            table(["순위", "이름", "분류", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(3,)),
            note="카카오맵 평점·리뷰 수 기준(리뷰 30개 이상)이며, 방문 전에 전화로 영업 여부를 확인하세요."),
    ]
    med_rows = [[f"<b>{esc(x['name'])}</b>", '<span class="sx-pill warm">응급실</span>', esc(x.get("addr", "")), esc(x.get("phone") or "—")] for x in emer]
    med_rows += [[f"<b>{esc(x['name'])}</b>", '<span class="sx-pill open">24시간 약국</span>', esc(x.get("addr", "")), esc(x.get("phone") or "—")] for x in ph24]
    if med_rows:
        sections.append(sec("emergency", f"{gu} 응급실·24시간 약국",
                            table(["이름", "구분", "주소", "전화"], med_rows),
                            note="방문 전에 전화로 운영 여부를 확인하세요."))
    food_max_gu = max(REGION_KEYS, key=lambda k: sum(1 for x in places if x.get("region") == k and x.get("cat") == "food"))
    faq = [
        (f"{gu} 맛집은 몇 곳인가요?",
         f"청주픽에 등록된 {gu} 식당·맛집은 {fmt(cat_n['food'])}곳입니다. 카페·빵집 {fmt(cat_n['cafe'])}곳, 술집·야식 {fmt(cat_n['bar'])}곳을 포함하면 먹거리 장소가 {fmt(cat_n['food'] + cat_n['cafe'] + cat_n['bar'])}곳입니다. 청주 4개 구 중 맛집이 가장 많은 곳은 {REGION_KO[food_max_gu]}입니다."),
        (f"{gu}에서 평점이 가장 높은 곳은?",
         (", ".join(f"{x['name']}(★ {float(x['rating']):.1f}, 리뷰 {fmt(x.get('ratingCount') or 0)})" for x in top[:3]) + " 순입니다. 리뷰 30개 이상 기준입니다.")
         if top else "평점 데이터가 충분한 장소가 없습니다."),
        (f"{gu} 병원·약국·응급실은?",
         f"병의원 {fmt(cat_n['medical'])}곳, 약국 {fmt(cat_n['pharmacy'])}곳입니다. 응급실 운영 병원은 {len(emer)}곳{('(' + ', '.join(x['name'] for x in emer) + ')') if emer else ''}, 24시간 약국은 {len(ph24)}곳, 야간·심야 약국은 {night_ph_n}곳, 일요일·공휴일 약국은 {hol_ph_n}곳입니다."),
        (f"{gu} 주유소 최저가는 얼마인가요?",
         (f"{gas_when} 오피넷 공시 기준 {gu} 휘발유 최저가는 {gl['name']} {fmt(gl['prices']['gasoline'])}원입니다. {gu} 주유소·LPG {len(gxs)}곳 전체 가격은 /gas/{gk}/ 페이지에 정리했습니다."
          if gl else f"{gu} 주유소 가격 정보가 없습니다.")),
        ("데이터 기준일은 언제인가요?",
         f"생활정보 장소는 {ko_date(updated)}, 주유소 가격은 {gas_when} 기준입니다. 영업시간·휴무는 바뀔 수 있으니 방문 전에 확인하세요."),
    ]
    il_items = [{
        "name": f"{i}위 {x['name']}",
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat={x.get('cat', '')}",
        "description": clip(f"{GOODS_KO.get(x.get('cat'), '')} · {REGION_KO.get(x.get('region'), '')} · ★ {x['rating']} ({fmt(x.get('ratingCount') or 0)}) · {x.get('addr', '')}", 140),
    } for i, x in enumerate(top[:10], 1)]
    related = [
        ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
        (f"/gas/{gk}/", f"{gu} 최저가 주유소·LPG", f"{len(gxs)}곳" + (f" · 휘발유 {fmt(gl['prices']['gasoline'])}원~" if gl else "")),
        ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
        ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 응급실 {len([x for x in places_by['medical'] if x.get('emergency')])}곳"),
        ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
        ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
        ("/life/night-hospital/", "청주 야간·휴일 병원", "응급실·야간진료·일요일"),
        *[(f"/life/{ok}/", f"청주 {REGION_KO[ok]} 생활정보", f"{fmt(sum(1 for x in places if x.get('region') == ok))}곳")
          for ok in REGION_KEYS if ok != gk],
    ]
    return {
        "path": f"life/{gk}/", "url": SITE + f"/life/{gk}/", "updated": updated,
        "title": f"청주 {gu} 맛집·카페·병원·약국 총정리 (장소 {fmt(len(xs))}곳) | 청주픽",
        "desc": f"청주 {gu} 식당·맛집 {fmt(cat_n['food'])}곳, 카페·빵집 {fmt(cat_n['cafe'])}곳, 술집·야식 {fmt(cat_n['bar'])}곳, 병의원 {fmt(cat_n['medical'])}곳, 약국 {fmt(cat_n['pharmacy'])}곳, 마트·시장 {fmt(cat_n['mart'])}곳을 정리했습니다. 평점 TOP 20, 응급실·24시간 약국, 휘발유 최저가까지.",
        "ogdesc": f"청주 {gu} 생활정보 {fmt(len(xs))}곳. 맛집 {fmt(cat_n['food'])}·카페 {fmt(cat_n['cafe'])}·병의원 {fmt(cat_n['medical'])}·약국 {fmt(cat_n['pharmacy'])}곳, 응급실 {len(emer)}곳"
                  + (f", 휘발유 최저 {fmt(gl['prices']['gasoline'])}원." if gl else "."),
        "keywords": f"청주 {gu}, {gu} 맛집, {gu} 카페, {gu} 병원, {gu} 약국, {gu} 마트, {gu} 주유소, 청주 {gu} 생활정보, 청주픽",
        "kicker": f"📍 청주 {gu} 생활정보",
        "h1": f"청주 {gu} 생활정보 총정리",
        "lead": f"청주 {gu}의 맛집·카페·술집·병의원·약국·마트·주유소를 한곳에 모았습니다. 장소 {fmt(len(xs))}곳의 분류별 수와 평점 TOP 20, 응급실·약국 정보를 확인하세요.",
        "meta_line": f"{gu} 장소 {fmt(len(xs))}곳 · {updated} 기준 · 청주 4개 구",
        "cta_href": "/#/life", "cta_label": f"청주픽 메인에서 {gu} 생활정보 보기 →",
        "hd_meta": f"{gu} 생활정보 {fmt(len(xs))}곳 · {updated}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), (gu, SITE + f"/life/{gk}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"청주 {gu} 평점 상위 장소", "items": il_items, "desc": True},
        "related": related,
        "source": "카카오맵·다음 지도·구글 지도 공개 정보와 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "평점·영업시간·가격은 바뀔 수 있으니 방문 전에 전화나 지도 앱에서 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 24) /bus/{그룹}/ — 버스 노선 종류별 페이지 (급행·광역·간선·지선·순환·콜)
# ══════════════════════════════════════════════════════════════
def build_bus_group(gkey):
    label = BUS_GROUP[gkey]
    gmeta = next((g for g in bus_doc.get("groups", []) if g.get("key") == gkey), {"label": label, "emoji": "", "desc": ""})
    desc_group = (gmeta.get("desc", "") or "").strip()
    if desc_group and not desc_group.endswith("."):
        desc_group += "."
    emoji = gmeta.get("emoji", "")
    bus_word = "" if gkey == "call" else " 버스"
    xs = [x for x in bus_items if x.get("group") == gkey]

    def no_key(x):
        m = re.match(r"\d+", str(x.get("no", "")))
        return (int(m.group()) if m else 99999, str(x.get("no", "")))

    def rname(x):
        no = str(x.get("no", ""))
        return f"{no}번" if no.isdigit() else (x.get("name") or no)

    xs = sorted(xs, key=no_key)
    firsts = sorted([(x["first"], x) for x in xs if x.get("first")], key=lambda p: (p[0], no_key(p[1])))
    lasts = sorted([(x["last"], x) for x in xs if x.get("last")], key=lambda p: (p[0], no_key(p[1])))
    intervals = Counter(x.get("interval") for x in xs if x.get("interval"))
    rows = []
    for x in xs:
        via = " · ".join(x.get("via") or [])
        note_txt = re.sub(r"^정해진 노선 없이 부르면 오는 버스\.\s*", "", x.get("note", "") or "")
        rows.append([
            f"<b>{esc(x.get('no', ''))}</b>",
            f"{esc(x.get('from', '—'))} → {esc(x.get('to', '—'))}",
            f"<span class=\"sx-muted\">{esc(via or '—')}</span>",
            esc(x.get("first") or "—"),
            esc(x.get("last") or "—"),
            esc(x.get("interval") or "—") + (f"<br><span class=\"sx-muted\">{esc(note_txt)}</span>" if note_txt else ""),
        ])
    call_rows = []
    for x in xs:
        if x.get("phone") or x.get("fare") or x.get("note"):
            note_txt = re.sub(r"^정해진 노선 없이 부르면 오는 버스\.\s*", "", x.get("note", "") or "")
            call_rows.append([
                f"<b>{esc(x.get('no', ''))}</b>",
                esc(x.get("phone") or bus_doc.get("callPhone") or "—"),
                esc(x.get("fare") or "—"),
                esc(note_txt or "—"),
            ])
    if gkey == "call":
        fourth = ("콜센터 전화", bus_doc.get("callPhone", "—"), "마지막 호출 21:30")
    else:
        iv = intervals.most_common(1)[0][0] if intervals else "—"
        fourth = ("주요 배차", iv if len(iv) <= 12 else iv[:11] + "…", "노선별로 다를 수 있음")
    tiles = [
        (f"{label} 노선", f"{len(xs)}개", f"청주 버스 {n_bus}개 중"),
        ("가장 이른 첫차", firsts[0][0] if firsts else "—", (rname(firsts[0][1]) if firsts else "첫차 정보 없음")),
        ("가장 늦은 막차", lasts[-1][0] if lasts else "—", (rname(lasts[-1][1]) if lasts else "막차 정보 없음")),
        fourth,
    ]
    intro = [
        f"<p>청주 {label}{bus_word}는 모두 <b>{len(xs)}개 노선</b>입니다. {esc(desc_group)} "
        f"표에는 노선별 기점·종점과 주요 경유지, 기점 첫차·막차, 배차 간격을 정리했습니다.</p>",
        f"<p>첫차·막차는 기점 출발 시각이라 중간 정류장에서는 5~20분 더 늦을 수 있습니다. 실시간 도착은 청주시 BIS(dcbis.go.kr)나 카카오맵·네이버지도에서 확인하세요. "
        f"청주 전체 {n_bus}개 노선은 <a href=\"/bus/\">청주 버스 첫차·막차 페이지</a>에 있습니다.</p>",
    ]
    sections = [
        sec("routes", f"청주 {label}{bus_word} {len(xs)}개 노선 첫차·막차",
            table(["번호", "기점 → 종점", "주요 경유지", "첫차", "막차", "배차"], rows),
            note=f"{ko_date(bus_doc['updated'])} 확인 기준 · 기점 출발 시각 · 노선 개편에 따라 달라질 수 있음"),
    ]
    if call_rows:
        sections.append(sec("call-info", "청주콜버스 이용 정보",
                            table(["구분", "전화", "요금", "이용 안내"], call_rows)))
    faq = [(f"청주 {label}{bus_word}는 몇 개 노선인가요?", f"{len(xs)}개 노선입니다. {desc_group}")]
    if firsts:
        fx = firsts[0][1]
        faq.append((f"{label}{bus_word} 첫차가 가장 이른 노선은?",
                    f"{rname(fx)} ({fx.get('from')}→{fx.get('to')})이 {fx.get('first')} 출발로 가장 이릅니다."))
    if lasts:
        lx = lasts[-1][1]
        faq.append((f"{label}{bus_word} 막차가 가장 늦은 노선은?",
                    f"{rname(lx)} ({lx.get('from')}→{lx.get('to')})이 {lx.get('last')} 출발로 가장 늦습니다."))
    if gkey == "call" and xs:
        cx = xs[0]
        faq.append(("청주콜버스는 어떻게 이용하나요?",
                    f"청주콜버스는 정해진 노선 없이 부르면 오는 수요응답형 버스입니다. 요금은 {cx.get('fare', '')}이고, 콜센터 {cx.get('phone') or bus_doc.get('callPhone', '')} 또는 앱·정류장 호출벨로 부릅니다. "
                    f"운행 시간은 {cx.get('first') or '—'}~{cx.get('last') or '—'}이고 마지막 호출은 21:30입니다."))
    faq.append(("첫차·막차는 정류장마다 같은가요?",
                "표의 첫차·막차는 기점 출발 시각입니다. 중간 정류장에서는 5~20분 더 늦게 지나가니 실시간 도착 정보를 함께 확인하세요."))
    il_items = [{
        "name": f"{rname(x)} {x.get('from')}→{x.get('to')}",
        "url": f"{SITE}/#/bus",
        "description": f"첫차 {x.get('first') or '—'} · 막차 {x.get('last') or '—'} · {x.get('interval') or '배차 미정'}",
    } for x in xs[:12]]
    related = [("/bus/", "청주 버스 첫차·막차 전체", f"{n_bus}개 노선")]
    for ok in BUS_GROUP_ORDER:
        if ok == gkey:
            continue
        oxs = [x for x in bus_items if x.get("group") == ok]
        related.append((f"/bus/{ok}/", f"청주 {BUS_GROUP[ok]}{'' if ok == 'call' else ' 버스'}", f"{len(oxs)}개 노선"))
    return {
        "path": f"bus/{gkey}/", "url": SITE + f"/bus/{gkey}/", "updated": bus_doc["updated"],
        "title": f"청주 {label}{bus_word} {len(xs)}개 노선 첫차·막차 총정리 | 청주픽",
        "desc": f"청주 {label}{bus_word} {len(xs)}개 노선의 기점·종점, 주요 경유지, 첫차·막차, 배차 간격을 정리했습니다. {desc_group} {ko_date(bus_doc['updated'])} 기준.",
        "ogdesc": f"청주 {label}{bus_word} {len(xs)}개 노선 첫차·막차 총정리. 가장 이른 첫차 {firsts[0][0] if firsts else '—'} · 가장 늦은 막차 {lasts[-1][0] if lasts else '—'} · 노선별 경유지와 배차.",
        "keywords": f"청주 {label} 버스, 청주 버스 첫차, 청주 버스 막차, {label} 노선, 청주 시내버스 시간표, 청주픽",
        "kicker": f"{emoji} 청주 {label}{bus_word}",
        "h1": f"청주 {label}{bus_word} {len(xs)}개 노선 첫차·막차",
        "lead": f"청주 {label}{bus_word} {len(xs)}개 노선의 기점·종점, 주요 경유지, 첫차·막차와 배차 간격을 한 표에 정리했습니다. {desc_group}",
        "meta_line": f"버스 노선 {len(xs)}개 · {ko_date(bus_doc['updated'])} 기준 · 첫차·막차는 기점 출발 시각",
        "cta_href": "/#/bus", "cta_label": f"청주픽 메인에서 {label}{bus_word} 검색하기 →",
        "hd_meta": f"{label}{bus_word} {len(xs)}개 노선 · {bus_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("버스정보", SITE + "/bus/"), (f"{label}{bus_word}", SITE + f"/bus/{gkey}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"청주 {label}{bus_word} 노선", "items": il_items},
        "related": related,
        "source": "국토교통부 대중교통정보(TAGO) 기반 공개 노선 데이터와 청주시 공개 정보를 바탕으로 정리했습니다.",
        "disclaimer": "첫차·막차와 배차 간격은 노선 개편·교통 상황에 따라 달라질 수 있으니 실시간 도착 정보를 함께 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 25) /benefits/{분야}/ — 할인·이벤트 분야별 페이지
# ══════════════════════════════════════════════════════════════
def build_benefits_cat(ckey):
    label = BEN_CAT[ckey]
    city = "" if ckey == "cheongju" else "청주 "
    cat_meta = next((c for c in ben_doc.get("categories", []) if c.get("key") == ckey), {"emoji": "", "label": label})
    emoji = cat_meta.get("emoji", "")
    xs = [b for b in ben_items if b.get("category") == ckey]
    xs.sort(key=lambda b: (b.get("brand", ""), b.get("title", "")))
    brands = sorted(set(b.get("brand", "") for b in xs if b.get("brand")))
    latest = max((b.get("updatedAt", "") for b in xs), default=ben_doc["updated"])
    cards = []
    for b in xs:
        cards.append(
            '<article class="sx-card">'
            f'<h3>{esc(b.get("emoji", ""))} {esc(b.get("title", ""))}</h3>'
            f'<div class="sx-cmeta">{esc(b.get("brand", ""))} · {esc(b.get("badge", ""))} · {esc(b.get("period", ""))}</div>'
            f'<p>{esc(b.get("summary", ""))}</p>'
            f'<p>{esc(b.get("condition", ""))}</p>'
            f'<p><a href="{esc(b.get("url", ""))}" target="_blank" rel="noopener noreferrer">공식 안내 보기 ↗</a>'
            + (f' <span class="sx-muted">· {esc(b.get("source", ""))}</span>' if b.get("source") else "")
            + "</p></article>"
        )
    cat_rows = []
    for c in BEN_CAT_ORDER:
        n = sum(1 for b in ben_items if b.get("category") == c)
        cat_rows.append([
            f'<a href="/benefits/{c}/"><b>{esc(BEN_CAT[c])}</b></a>', f"{n}건",
            ('<span class="sx-pill warm">현재 페이지</span>' if c == ckey else f'<a href="/benefits/{c}/">보기 →</a>'),
        ])
    tiles = [
        (f"{label} 혜택", f"{len(xs)}건", f"{ben_doc['updated']} 기준"),
        ("브랜드", f"{len(brands)}곳", clip(", ".join(brands[:3]), 22) + (" 등" if len(brands) > 3 else "")),
        ("최신 확인", latest, "공식 공지·보도 기준"),
        ("전체 비중", f"{round(len(xs) / n_ben * 100)}%", f"전체 {n_ben}건 중"),
    ]
    top3 = ", ".join(f"{b.get('brand')} {b.get('badge')}" for b in xs[:3] if b.get("badge"))
    intro = [
        f"<p>{ko_date(ben_doc['updated'])} 기준 청주픽에 정리된 {label} 할인·이벤트는 <b>{len(xs)}건</b>입니다. "
        f"브랜드는 {len(brands)}곳이며, {esc(top3) if top3 else '다양한'} 혜택이 있습니다.</p>",
        f"<p>기간·대상·재고는 바뀔 수 있으니 결제 전에 각 공식 안내를 확인하세요. 다른 분야 혜택은 <a href=\"/benefits/\">청주 할인·이벤트 전체 페이지</a>에서 볼 수 있습니다.</p>",
    ]
    faq = [
        (f"{label} 할인·이벤트는 몇 건인가요?",
         f"{ko_date(ben_doc['updated'])} 기준 {len(xs)}건입니다. 브랜드는 {len(brands)}곳입니다."),
        (f"{label} 대표 혜택은 무엇이 있나요?",
         ", ".join(f"{b.get('brand')} {b.get('badge')}" for b in xs[:3]) + " 등이 있습니다. 자세한 기간과 조건은 각 공식 안내를 확인하세요."),
        ("할인 정보는 언제 갱신되나요?",
         f"이 페이지는 {ko_date(ben_doc['updated'])} 기준이며, 청주픽은 매주 월·목요일에 종료된 이벤트를 정리하고 새 혜택을 보강합니다."),
        ("쿠폰·할인은 중복 적용되나요?",
         "이벤트마다 조건이 다릅니다. 각 공식 안내의 기간·조건을 확인하고, 중복 적용 가능 여부는 매장·앱 안내를 따라 주세요."),
    ]
    il_items = [{
        "name": b.get("title", ""),
        "url": b.get("url", SITE + "/#/benefits"),
        "description": clip(f"{b.get('brand', '')} · {b.get('badge', '')} · {b.get('period', '')}", 140),
    } for b in xs[:15]]
    related = [("/benefits/", "청주 할인·이벤트 전체", f"{n_ben}건 · 분야별")]
    for oc in BEN_CAT_ORDER:
        if oc == ckey:
            continue
        on = sum(1 for b in ben_items if b.get("category") == oc)
        related.append((f"/benefits/{oc}/", f"{BEN_CAT[oc]} 할인·이벤트", f"{on}건"))
    return {
        "path": f"benefits/{ckey}/", "url": SITE + f"/benefits/{ckey}/", "updated": ben_doc["updated"],
        "title": f"{city}{label} 할인·이벤트 {len(xs)}건 총정리 ({ben_doc['updated']}) | 청주픽",
        "desc": f"청주에서 받을 수 있는 {label} 할인·이벤트 {len(xs)}건을 정리했습니다. {', '.join(brands[:4])} 등 {len(brands)}개 브랜드의 기간·조건·공식 원문 링크를 확인하세요. {ben_doc['updated']} 기준.",
        "ogdesc": f"{label} 할인·이벤트 {len(xs)}건. {len(brands)}개 브랜드, {ben_doc['updated']} 기준.",
        "keywords": f"{label} 할인, 청주 {label} 이벤트, {label} 행사, 청주 할인, 청주 이벤트, 청주픽",
        "kicker": f"{emoji} {city}{label} 할인·이벤트",
        "h1": f"{city}{label} 할인·이벤트 {len(xs)}건 총정리",
        "lead": f"{label} 분야에서 지금 받을 수 있는 할인·이벤트 {len(xs)}건을 모았습니다. 기간과 조건을 확인하고 결제 전 공식 안내를 한 번 더 확인하세요.",
        "meta_line": f"{label} {len(xs)}건 · {ben_doc['updated']} 기준 · 매주 월·목 갱신",
        "cta_href": f"/#/benefits?bcat={ckey}", "cta_label": f"청주픽 메인에서 {label} 혜택 보기 →",
        "hd_meta": f"{label} 할인·이벤트 {len(xs)}건 · {ben_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("할인·이벤트", SITE + "/benefits/"), (label, SITE + f"/benefits/{ckey}/")],
        "tiles": tiles, "intro": intro,
        "sections": [
            sec("list", f"{label} 할인·이벤트 {len(xs)}건",
                '<div class="sx-cards">' + "".join(cards) + "</div>",
                note=f"{ben_doc['updated']} 기준 · 기간·조건은 공식 안내를 확인하세요"),
            sec("categories", "분야별 할인·이벤트",
                table(["분야", "건수", "이동"], cat_rows, num_cols=(1,))),
        ],
        "faq": faq,
        "itemlist": {"name": f"{city}{label} 할인·이벤트", "items": il_items},
        "related": related,
        "source": "청주시청 보도자료·시설 홈페이지, 각 배달앱·프랜차이즈·편의점·마트·통신사 공식 공지와 보도자료를 확인해 정리했습니다.",
        "disclaimer": "혜택은 기간·대상·재고에 따라 달라질 수 있으니 결제 전에 각 공식 안내를 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 26) /gas/{유종}/ — 유종별 주유소 최저가 (휘발유·경유·고급휘발유·LPG)
# ══════════════════════════════════════════════════════════════
def build_gas_prod(prod):
    xs = gas_by_prod[prod]
    label = GAS_LABEL[prod]
    noun = GAS_PROD_NOUN[prod]
    title_noun = "충전소" if prod == "lpg" else "주유소"
    n = len(xs)
    lo, hi = xs[0], xs[-1]
    prices = [x["prices"][prod] for x in xs]
    avg = round(sum(prices) / n)
    med = prices[n // 2]
    self_xs = [x for x in xs if x.get("self")]
    nonself_xs = [x for x in xs if not x.get("self")]
    top_n = n if n <= 45 else 25

    gu_rows = []
    for gk in REGION_KEYS:
        gu = REGION_KO[gk]
        ys = [x for x in xs if x.get("guKey") == gk]
        if not ys:
            gu_rows.append([f'<a href="/gas/{gk}/"><b>{gu}</b></a>', "0곳", "—", "—", "—"])
            continue
        gp = [y["prices"][prod] for y in ys]
        gu_rows.append([
            f'<a href="/gas/{gk}/"><b>{gu}</b></a>', f"{fmt(len(ys))}곳",
            f"<b>{fmt(ys[0]['prices'][prod])}원</b> <span class=\"sx-muted\">{esc(ys[0]['name'])}</span>",
            f"{fmt(round(sum(gp) / len(gp)))}원", f"{fmt(max(gp))}원",
        ])

    brand_rows = []
    for brand, cnt in Counter(x.get("brand") or "기타" for x in xs).most_common():
        ys = [x for x in xs if (x.get("brand") or "기타") == brand]
        brand_rows.append([
            f"<b>{esc(brand)}</b>", f"{cnt}곳",
            f"{fmt(ys[0]['prices'][prod])}원 <span class=\"sx-muted\">{esc(ys[0]['name'])}</span>",
        ])

    rows = []
    for i, x in enumerate(xs[:top_n], 1):
        price = x["prices"][prod]
        d = (x.get("dates") or {}).get(prod) or "—"
        self_tag = ' <span class="sx-pill open">셀프</span>' if x.get("self") else ""
        rank = f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>'
        if prod == "lpg":
            kind_txt = "LPG충전소" if x.get("kind") == "lpg" else "주유소 겸업"
            rows.append([
                rank,
                f"<b>{esc(x['name'])}</b>{self_tag}<br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
                esc(x.get("gu", "")), esc(kind_txt),
                f"<b>{fmt(price)}원</b>", esc(d),
            ])
        else:
            rows.append([
                rank,
                f"<b>{esc(x['name'])}</b>{self_tag}<br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
                esc(x.get("gu", "")), esc(x.get("brand", "—") or "—"),
                f"<b>{fmt(price)}원</b>", esc(d),
            ])

    if prod == "lpg":
        list_headers = ["순위", "충전소", "구", "유형", "가격(원/L)", "신고일"]
        list_note = f"LPG 가격이 공개된 {fmt(n)}곳 전체 목록입니다. 가격이 낮은 순서입니다."
    else:
        list_headers = ["순위", "주유소", "구", "브랜드", "가격(원/L)", "신고일"]
        list_note = (
            f"{label} 가격이 공개된 {fmt(n)}곳 중 가장 낮은 {top_n}곳입니다. 나머지 {fmt(n - top_n)}곳은 "
            f"<a href=\"/gas/\">청주 최저가 주유소 전체 페이지</a>에서 볼 수 있습니다."
            if n > top_n else f"{label} 가격이 공개된 {fmt(n)}곳 전체 목록입니다."
        )

    tiles = [
        (f"{label} 최저가", f"{fmt(lo['prices'][prod])}원", f"{lo['name']} · {lo.get('gu', '')}"),
        ("평균 가격", f"{fmt(avg)}원", f"중간값 {fmt(med)}원"),
        ("최고가", f"{fmt(hi['prices'][prod])}원", f"{hi['name']} · {hi.get('gu', '')}"),
        ("가격 공개", f"{fmt(n)}곳", f"셀프 {len(self_xs)}곳 · 일반 {len(nonself_xs)}곳"),
    ]
    intro = [
        f"<p>청주 {label} 가격이 공개된 {noun} <b>{fmt(n)}곳</b>을 리터당 가격이 낮은 순서로 정리했습니다. "
        f"{gas_when} 오피넷 공시 기준 가장 싼 곳은 {esc(lo['name'])}({lo.get('gu', '')}) <b>{fmt(lo['prices'][prod])}원</b>, "
        f"이어 {esc(xs[1]['name'])} {fmt(xs[1]['prices'][prod])}원, {esc(xs[2]['name'])} {fmt(xs[2]['prices'][prod])}원 순입니다. "
        f"가장 비싼 곳은 {esc(hi['name'])}({hi.get('gu', '')}) {fmt(hi['prices'][prod])}원으로, 최저가와 {fmt(hi['prices'][prod] - lo['prices'][prod])}원 차이가 납니다.</p>",
        f"<p>표의 가격은 각 주유소가 오피넷에 마지막으로 신고한 리터당 가격이고, {label} 평균은 {fmt(avg)}원입니다. "
        f"셀프 {title_noun}는 {len(self_xs)}곳으로 이 가운데 가장 싼 셀프 {title_noun}는 "
        + (f"{esc(self_xs[0]['name'])} {fmt(self_xs[0]['prices'][prod])}원입니다. " if self_xs else "없습니다. ")
        + f"실제 주유 전 가격은 <a href=\"/#/gas?prod={prod}\">청주픽 주유소 탭</a>에서 한 번 더 확인하세요. "
        f"전체 유종 비교는 <a href=\"/gas/\">청주 최저가 주유소 페이지</a>에 있습니다.</p>",
    ]
    section_title = f"{label} 최저가 TOP {top_n}" if n > top_n else f"{label} 최저가 {fmt(n)}곳 전체"
    sections = [
        sec("by-gu", f"{label} 구별 최저가 비교",
            table(["구", "가격 공개", "최저가", "평균", "최고가"], gu_rows, num_cols=(1, 3, 4)),
            note=f"{esc(gas_when)} 오피넷 공시 기준 · 리터당 가격 · 구 이름을 누르면 구별 주유소 전체 목록으로 이동합니다."),
        sec("by-brand", f"{label} 브랜드별 최저가",
            table(["브랜드", "곳 수", "최저가"], brand_rows, num_cols=(1,))),
        sec("top", section_title,
            table(list_headers, rows, num_cols=(4,)),
            note=list_note),
    ]

    def price_line(x):
        return f"{x['name']}({x.get('gu', '')}) {fmt(x['prices'][prod])}원"

    gu_lows = []
    for gk in REGION_KEYS:
        ys = [x for x in xs if x.get("guKey") == gk]
        if ys:
            gu_lows.append(f"{REGION_KO[gk]} {ys[0]['name']} {fmt(ys[0]['prices'][prod])}원")
    faq = [
        (f"청주에서 {label}가 가장 싼 {noun}는 어디인가요?",
         f"{gas_when} 오피넷 공시 기준 {price_line(lo)}이 가장 쌉니다. 이어 {price_line(xs[1])}, {price_line(xs[2])} 순입니다."),
        (f"청주 {label} 평균 가격은 얼마인가요?",
         f"{label} 가격이 공개된 {fmt(n)}곳의 평균은 리터당 {fmt(avg)}원, 중간값은 {fmt(med)}원입니다. "
         f"최저 {fmt(lo['prices'][prod])}원과 최고 {fmt(hi['prices'][prod])}원 사이로, 격차는 {fmt(hi['prices'][prod] - lo['prices'][prod])}원입니다."),
        (f"구별 {label} 최저가는 얼마인가요?",
         " / ".join(gu_lows) + ". 구별 주유소 전체 목록은 /gas/상당·서원·흥덕·청원 페이지에서 볼 수 있습니다."),
    ]
    il_items = [{
        "name": f"{label} {i}위 {x['name']} {fmt(x['prices'][prod])}원",
        "url": f"{SITE}/#/gas?prod={prod}",
        "description": f"{x.get('gu', '')} · {x.get('brand', '') or '브랜드 미상'} · 리터당 {fmt(x['prices'][prod])}원",
    } for i, x in enumerate(xs[:10], 1)]
    h2_low = min([s["price"] for s in h2_items if s.get("price")] or [0])
    related = [
        ("/gas/", "청주 최저가 주유소·LPG 전체", f"{gas_counts['total']}곳 · 4개 유종 비교"),
        *[(f"/gas/{p}/", f"청주 {GAS_LABEL[p]} {'충전소' if p == 'lpg' else '주유소'} 최저가",
           f"{fmt(len(gas_by_prod[p]))}곳 · {fmt(gas_by_prod[p][0]['prices'][p])}원~") for p in GAS_PROD_KEYS if p != prod],
        *[(f"/gas/{gk}/", f"{REGION_KO[gk]} 주유소 최저가",
           f"{len([x for x in gas_items if x.get('guKey') == gk])}곳") for gk in REGION_KEYS],
        ("/gas/ev/", "청주 전기차 충전소", f"{fmt(ev_counts['total'])}곳 · 충전기 {fmt(ev_counts['chargers'])}기"),
        ("/gas/h2/", "청주 수소충전소", f"{h2_counts['total']}곳 · {fmt(h2_low)}원~"),
    ]
    return {
        "path": f"gas/{prod}/", "url": SITE + f"/gas/{prod}/", "updated": gas_updated,
        "title": f"청주 {label} 최저가 {title_noun} 가격 비교 ({fmt(n)}곳, {fmt(lo['prices'][prod])}원~) | 청주픽",
        "desc": f"청주 {label} 가격이 공개된 {noun} {fmt(n)}곳을 리터당 가격이 낮은 순서로 비교합니다. {gas_when} 오피넷 공시 기준 최저 {fmt(lo['prices'][prod])}원({lo['name']}), 평균 {fmt(avg)}원, 최고 {fmt(hi['prices'][prod])}원. 구별·브랜드별 {label} 최저가와 셀프 {title_noun} 현황까지.",
        "ogdesc": f"청주 {label} 최저가 {noun} {fmt(n)}곳. {gas_updated} 기준 {fmt(lo['prices'][prod])}원({lo['name']})~ · 평균 {fmt(avg)}원 · 구별·브랜드별 비교.",
        "keywords": f"청주 {label} 최저가, 청주 {label} 주유소, 청주 {label} 가격, 청주 {label} 평균, 청주 주유소 비교, 청주 유가, 청주픽",
        "kicker": f"⛽ 청주 {label} 최저가",
        "h1": f"청주 {label} 최저가 {title_noun} {fmt(n)}곳",
        "lead": f"청주에서 {label} 가격이 공개된 {noun} {fmt(n)}곳을 리터당 낮은 가격 순으로 정리했습니다. {gas_when} 오피넷 공시 기준 최저가·평균·구별 비교를 한눈에 확인하세요.",
        "meta_line": f"{label} {fmt(n)}곳 · {gas_when} 오피넷 기준 · 매일 새벽 갱신",
        "cta_href": f"/#/gas?prod={prod}", "cta_label": f"청주픽 메인에서 {label} 최저가 {title_noun} 보기 →",
        "hd_meta": f"{label} {noun} {fmt(n)}곳 · {gas_updated}",
        "crumbs": [("청주픽", SITE + "/"), ("주유소·충전소", SITE + "/gas/"), (f"{label} 최저가", SITE + f"/gas/{prod}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"청주 {label} 최저가 {noun}", "items": il_items},
        "related": related,
        "source": "한국석유공사 오피넷(www.opinet.co.kr) 공시 가격을 청주픽 스크립트로 수집했습니다.",
        "disclaimer": "주유소 가격은 각 사가 오피넷에 신고한 값이라 실제 판매가와 다를 수 있습니다. 주유 전 공식 가격을 확인하세요.",
        "priority": "0.9", "changefreq": "daily",
    }


# ══════════════════════════════════════════════════════════════
# 27) /life/{동·읍면}/ — 동·생활권 생활정보 (오창·오송·복대·가경·율량·봉명·산남)
# ══════════════════════════════════════════════════════════════
def build_area(spec):
    key, name, gk = spec
    gu = REGION_KO[gk]
    short = name[:-1] if name.endswith("읍") else name
    updated = places_doc.get("updated", "2026-12-10")
    xs = [x for x in places if place_dong(x) == name]
    cat_n = Counter(x.get("cat") for x in xs)
    total_here = len(xs)
    share = round(total_here / n_places * 100, 1) if n_places else 0
    top = top_rated(xs, 20, 30)
    subs = Counter(main_rel(x.get("sub", "")) for x in xs if x.get("cat") in ("food", "cafe", "bar", "medical", "pharmacy")).most_common(12)
    sub_food = Counter(main_rel(x.get("sub", "")) for x in xs if x.get("cat") == "food").most_common(5)
    gs = sorted([x for x in gas_items if gas_station_dong(x) == name],
                key=lambda x: ((x.get("prices") or {}).get("gasoline", 10 ** 6), x.get("name", "")))
    gu_gas = sorted([x for x in gas_items if x.get("guKey") == gk and (x.get("prices") or {}).get("gasoline")],
                    key=lambda x: x["prices"]["gasoline"])
    gl = gs[0] if gs else (gu_gas[0] if gu_gas else None)
    ph = [x for x in xs if x.get("cat") == "pharmacy"]
    ph24 = [x for x in ph if x.get("always")]
    ph_night = [x for x in ph if x.get("always") or "야간진료" in (x.get("tags") or []) or "심야" in (x.get("tags") or []) or opens_late(x)]
    ph_hol = [x for x in ph if "공휴일약국" in (x.get("tags") or []) or opens_sunday(x)]
    ph_ids = {y["id"] for y in ph_night} | {y["id"] for y in ph_hol}
    ph_special = [x for x in ph if x["id"] in ph_ids]
    emer = [x for x in xs if x.get("cat") == "medical" and x.get("emergency")]

    tiles = [
        (f"{name} 장소", f"{fmt(total_here)}곳", f"청주 전체의 {share}%"),
        ("식당·맛집", f"{fmt(cat_n.get('food', 0))}곳", f"카페 {fmt(cat_n.get('cafe', 0))}·술집 {fmt(cat_n.get('bar', 0))}"),
        ("병의원·약국", f"{fmt(cat_n.get('medical', 0) + cat_n.get('pharmacy', 0))}곳", f"병의원 {fmt(cat_n.get('medical', 0))}·약국 {fmt(cat_n.get('pharmacy', 0))}"),
        (f"{name} 휘발유 최저" if gs else f"{gu} 휘발유 최저",
         (f"{fmt(gl['prices']['gasoline'])}원" if gl else "—"), (gl["name"] if gl else "주유소 정보 없음")),
    ]
    top_line = ", ".join(f"{x['name']}(★ {float(x['rating']):.1f})" for x in top[:3]) if top else ""
    emer_txt = (f"응급실 운영 병원은 {len(emer)}곳입니다. " if emer else "응급실 운영 병원은 없고, 가까운 응급실은 청주 야간·휴일 병원 페이지에서 확인하세요. ")
    intro = [
        f"<p>청주 {gu} {name}에는 청주픽 생활정보에 등록된 장소가 <b>{fmt(total_here)}곳</b>입니다. 식당·맛집 {fmt(cat_n.get('food', 0))}곳, 카페·빵집 {fmt(cat_n.get('cafe', 0))}곳, 술집·야식 {fmt(cat_n.get('bar', 0))}곳, "
        f"병의원 {fmt(cat_n.get('medical', 0))}곳, 약국 {fmt(cat_n.get('pharmacy', 0))}곳, 마트·시장 {fmt(cat_n.get('mart', 0))}곳입니다.</p>",
        f"<p>리뷰 30개 이상 기준 평점 상위는 {esc(top_line)} 순입니다. "
        + (f"{name} 주유소·LPG 충전소는 {len(gs)}곳이고, 휘발유 최저가는 {esc(gl['name'])} {fmt(gl['prices']['gasoline'])}원입니다. " if gs and gl else "")
        + f"약국 {len(ph)}곳 중 야간·심야 {len(ph_night)}곳, 일요일·공휴일 {len(ph_hol)}곳이며, " + emer_txt
        + f"{gu} 전체 주유소 가격은 <a href=\"/gas/{gk}/\">{gu} 주유소 페이지</a>, {name}이 속한 구의 생활정보는 <a href=\"/life/{gk}/\">{gu} 생활정보 페이지</a>에 있습니다.</p>",
    ]

    cat_rows = []
    for c in ("food", "cafe", "bar", "medical", "pharmacy", "mart"):
        city = len(places_by[c])
        n = cat_n.get(c, 0)
        cat_rows.append([
            f"<b>{esc(GOODS_KO[c])}</b>", f"<b>{fmt(n)}곳</b>", f"{fmt(city)}곳",
            (f"{round(n / city * 100, 1)}%" if city else "—"),
        ])
    top_rows = []
    for i, x in enumerate(top, 1):
        nm = f"<b>{esc(x['name'])}</b>"
        if str(x.get("map", "")).startswith("http"):
            nm = f'<a href="{esc(x["map"])}" target="_blank" rel="noopener noreferrer"><b>{esc(x["name"])}</b></a>'
        top_rows.append([
            f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
            nm,
            f'<span class="sx-pill">{esc(GOODS_KO.get(x.get("cat"), x.get("cat", "")))}</span>',
            f"★ {float(x['rating']):.1f} <span class=\"sx-muted\">({fmt(x.get('ratingCount') or 0)})</span>",
            esc(x.get("addr", "")),
            esc(x.get("phone") or "—"),
        ])
    sections = [
        sec("by-cat", f"{name} 분류별 장소 수",
            table(["분류", name, "청주 전체", "비중"], cat_rows, num_cols=(1, 2, 3)),
            note=f"장소 기준일 {updated} · 비중은 청주 전체 같은 분류 중 {name} 비율"),
        sec("by-sub", f"{name} 많이 찾는 세부 분류 TOP {len(subs)}",
            table(["세부 분류", "곳 수"], [[f"<b>{esc(k or '기타')}</b>", f"{fmt(v)}곳"] for k, v in subs], num_cols=(1,)),
            note="식당·카페·술집·병의원·약국의 세부 분류를 합쳐 센 값입니다."),
        sec("top", f"{name} 평점 TOP {len(top)}",
            table(["순위", "이름", "분류", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(3,)),
            note="카카오맵 평점·리뷰 수 기준(리뷰 30개 이상)이며, 방문 전에 전화로 영업 여부를 확인하세요."),
    ]
    if gs:
        g_rows = []
        for i, x in enumerate(gs, 1):
            pr = x.get("prices") or {}
            self_tag = ' <span class="sx-pill open">셀프</span>' if x.get("self") else ""
            g_rows.append([
                f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
                f"<b>{esc(x['name'])}</b>{self_tag}<br><span class=\"sx-muted\">{esc(x.get('addr', ''))}</span>",
                esc(x.get("brand", "—") or "—"),
                f"<b>{fmt(pr['gasoline'])}</b>" if pr.get("gasoline") else "—",
                f"{fmt(pr['diesel'])}" if pr.get("diesel") else "—",
                f"{fmt(pr['premium'])}" if pr.get("premium") else "—",
                f"{fmt(pr['lpg'])}" if pr.get("lpg") else "—",
            ])
        sections.append(sec("gas", f"{name} 주유소·LPG {len(gs)}곳 최저가",
            table(["순위", "주유소", "브랜드", "휘발유", "경유", "고급휘발유", "LPG"], g_rows, num_cols=(3, 4, 5, 6)),
            note=f"{esc(gas_when)} 오피넷 공시 기준(원/L) · 주소·이름에 '{name}'이 표시된 주유소·충전소 {len(gs)}곳 · 휘발유 가격이 낮은 순서 · 전체 목록은 /gas/ 페이지"))
    else:
        sections.append(sec("gas", f"{name} 주유소 안내",
            f"<p>주소·이름에 '{esc(name)}'이 표시된 주유소가 오피넷 데이터에 없어 동 단위 집계를 넣지 못했습니다. "
            f"가까운 주유소 최저가는 <a href=\"/gas/{gk}/\">{esc(gu)} 주유소 최저가 페이지</a>와 <a href=\"/gas/\">청주 최저가 주유소 페이지</a>에서 확인하세요.</p>"))
    if ph_special:
        ph_rows = [[
            f"<b>{esc(x['name'])}</b>",
            esc(x.get("phone") or "—"),
            esc(hours_summary(x)),
            esc(x.get("addr", "")),
        ] for x in sorted(ph_special, key=lambda y: (REGION_KEYS.index(y.get("region")) if y.get("region") in REGION_KEYS else 9, y.get("name", "")))]
        sections.append(sec("pharmacy", f"{name} 야간·공휴일 약국 {len(ph_special)}곳",
            table(["약국", "전화", "영업시간", "주소"], ph_rows),
            note=f"{name} 약국 {len(ph)}곳 중 24시간 {len(ph24)}곳·야간·심야 {len(ph_night)}곳·일요일·공휴일 {len(ph_hol)}곳입니다. 방문 전에 전화로 확인하세요."))
    else:
        sections.append(sec("pharmacy", f"{name} 약국",
            f"<p>{name}에는 청주픽에 등록된 약국이 {len(ph)}곳 있습니다. 24시간·심야 약국은 <a href=\"/life/night-pharmacy/\">청주 심야·공휴일 약국 페이지</a>에서 확인하세요.</p>"))
    if emer:
        er_rows = [[f"<b>{esc(x['name'])}</b>", esc(x.get("addr", "")), esc(x.get("phone") or "—")] for x in emer]
        sections.append(sec("emergency", f"{name} 응급실 운영 병원 {len(emer)}곳",
            table(["병원", "주소", "전화"], er_rows),
            note="응급실 진료 가능 여부는 방문 전 전화로 확인하세요."))

    top3 = ", ".join(f"{x['name']}(★ {float(x['rating']):.1f})" for x in top[:3]) if top else ""
    ph_parts = []
    if ph24:
        ph_parts.append(f"24시간 {len(ph24)}곳")
    if ph_night:
        ph_parts.append(f"야간·심야 {len(ph_night)}곳")
    if ph_hol:
        ph_parts.append(f"일요일·공휴일 {len(ph_hol)}곳")
    faq = [
        (f"{short} 맛집·카페는 몇 곳인가요?",
         f"청주픽에 등록된 {name} 식당·맛집은 {fmt(cat_n.get('food', 0))}곳, 카페·빵집 {fmt(cat_n.get('cafe', 0))}곳, 술집·야식 {fmt(cat_n.get('bar', 0))}곳입니다. "
         + ("세부 분류는 " + ", ".join(f"{k} {v}곳" for k, v in sub_food[:3]) + " 순으로 많습니다." if sub_food else "")),
        (f"{name} 주유소 최저가는 얼마인가요?",
         ((f"{gas_when} 오피넷 공시 기준 {name} 주유소·충전소 {len(gs)}곳 가운데 휘발유 최저가는 {gl['name']} {fmt(gl['prices']['gasoline'])}원입니다. " if gs and gl else "")
          + (f"{name}은 주소·이름에 동명이 표시된 주유소가 없어, {gu} 최저가는 {gl['name']} {fmt(gl['prices']['gasoline'])}원입니다. " if (not gs and gl) else "")
          + f"{gu} 전체 주유소 가격은 /gas/{gk}/ 페이지에 정리했습니다.")),
        (f"{name} 약국·병원은 어디에 있나요?",
         f"약국 {len(ph)}곳" + (f"({', '.join(ph_parts)})" if ph_parts else "") + f", 병의원 {fmt(cat_n.get('medical', 0))}곳, "
         + (f"응급실 운영 병원 {len(emer)}곳입니다. " if emer else "응급실 운영 병원은 없습니다. ")
         + (f"평점 상위는 {top3} 순입니다." if top3 else "")),
    ]
    il_items = [{
        "name": f"{i}위 {x['name']}",
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat={x.get('cat', '')}",
        "description": clip(f"{GOODS_KO.get(x.get('cat'), '')} · {name} · ★ {x['rating']} ({fmt(x.get('ratingCount') or 0)}) · {x.get('addr', '')}", 140),
    } for i, x in enumerate(top[:10], 1)]
    others = []
    for ok, oname, _ogk in AREA_SPECS:
        if ok == key:
            continue
        on = sum(1 for x in places if place_dong(x) == oname)
        others.append((f"/life/{ok}/", f"청주 {oname} 생활정보", f"장소 {fmt(on)}곳"))
    related = [
        ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
        (f"/life/{gk}/", f"청주 {gu} 생활정보", f"{fmt(sum(1 for x in places if x.get('region') == gk))}곳"),
        (f"/gas/{gk}/", f"{gu} 최저가 주유소·LPG", f"{len([x for x in gas_items if x.get('guKey') == gk])}곳"),
        ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
        ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
        *others,
    ]
    title_count = f"({name} {fmt(total_here)}곳)" if short != name else f"(장소 {fmt(total_here)}곳)"
    svc = "맛집·카페·주유소·약국" if gs else "맛집·카페·약국·병원"
    gas_desc = f"주유소 {len(gs)}곳 최저가, " if gs else ""
    return {
        "path": f"life/{key}/", "url": SITE + f"/life/{key}/", "updated": updated,
        "title": f"청주 {short} {svc} 총정리 {title_count} | 청주픽",
        "desc": f"청주 {gu} {name}의 식당·맛집 {fmt(cat_n.get('food', 0))}곳, 카페·빵집 {fmt(cat_n.get('cafe', 0))}곳, 술집·야식 {fmt(cat_n.get('bar', 0))}곳, 병의원 {fmt(cat_n.get('medical', 0))}곳, 약국 {fmt(cat_n.get('pharmacy', 0))}곳을 정리했습니다. 평점 TOP {len(top)}, {gas_desc}야간·공휴일 약국까지.",
        "ogdesc": f"청주 {name} 생활정보 {fmt(total_here)}곳. 맛집 {fmt(cat_n.get('food', 0))}·카페 {fmt(cat_n.get('cafe', 0))}·병의원 {fmt(cat_n.get('medical', 0))}·약국 {fmt(cat_n.get('pharmacy', 0))}곳"
                  + (f" · 휘발유 최저 {fmt(gl['prices']['gasoline'])}원." if gl else "."),
        "keywords": f"청주 {short} 맛집, {name} 맛집, {name[:-1]} 맛집, {short} 카페, {name} 카페, {short} 주유소, {name} 주유소, {short} 약국, {name} 병원, 청주 {gu} {name}, {name} 생활정보, 청주픽",
        "kicker": f"📍 청주 {name} 생활정보",
        "h1": f"청주 {name} {svc} 총정리",
        "lead": f"청주 {gu} {name}의 맛집·카페·술집·병의원·약국" + ("·주유소" if gs else "") + f"를 한곳에 모았습니다. 장소 {fmt(total_here)}곳의 분류별 수와 평점 TOP {len(top)}을 확인하세요.",
        "meta_line": f"{name} 장소 {fmt(total_here)}곳" + (f" · 주유소 {len(gs)}곳" if gs else "") + f" · {updated} 기준",
        "cta_href": "/#/life", "cta_label": f"청주픽 메인에서 {short} 생활정보 보기 →",
        "hd_meta": f"{name} 생활정보 {fmt(total_here)}곳 · {updated}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), (f"{gu} 생활정보", SITE + f"/life/{gk}/"), (name, SITE + f"/life/{key}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"청주 {name} 평점 상위 장소", "items": il_items, "desc": True},
        "related": related,
        "source": "카카오맵·다음 지도·구글 지도 공개 정보, 오피넷 공시 가격과 청주픽 자체 수집 데이터를 바탕으로 정리했습니다.",
        "disclaimer": "평점·영업시간·가격은 바뀔 수 있으니 방문 전에 전화나 지도 앱에서 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 28) /life/dental/·/life/hanuiwon/·/life/bakery/ — 분야별 생활정보
# ══════════════════════════════════════════════════════════════
def build_place_topic(key):
    updated = places_doc.get("updated", "2026-12-10")
    dental_n = len([x for x in places_by["medical"] if (x.get("sub") or "") == "치과"])
    hanuiwon_n = len([x for x in places_by["medical"] if (x.get("sub") or "") == "한의원"])
    if key == "dental":
        xs = [x for x in places_by["medical"] if (x.get("sub") or "") == "치과"]
        label = "치과"
        cat_param = "medical"
        kicker = "🦷 청주 치과"
        keywords = "청주 치과, 청주 임플란트, 청주 치아교정, 청주 야간 치과, 청주 주말 치과, 흥덕구 치과, 상당구 치과, 청원구 치과, 서원구 치과, 청주픽"
        night_src = [x for x in xs if "야간진료" in (x.get("tags") or [])]
        night_word = "야간진료 치과"
        wtag_word = "주말진료"
        wtag_n = sum(1 for x in xs if "주말진료" in (x.get("tags") or []))
        q2 = "청주 야간·주말 치과는 몇 곳인가요?"
        hours_phrase = "진료시간은"
        related = [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 응급실 9곳"),
            ("/life/hanuiwon/", "청주 한의원", f"{fmt(hanuiwon_n)}곳"),
            ("/life/night-hospital/", "청주 야간·휴일 병원", "응급실·야간진료·일요일"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳"),
        ]
        source = "카카오맵·청주시 누리집·국민건강보험공단·똑닥 공개 정보를 바탕으로 정리했습니다."
        disclaimer = "진료시간·야간·주말 진료 여부는 바뀔 수 있으니 방문 전에 병원으로 확인하세요."
    elif key == "hanuiwon":
        xs = [x for x in places_by["medical"] if (x.get("sub") or "") == "한의원"]
        label = "한의원"
        cat_param = "medical"
        kicker = "🌿 청주 한의원"
        keywords = "청주 한의원, 청주 추나요법, 청주 야간 한의원, 청주 주말 한의원, 청주 한약, 흥덕구 한의원, 상당구 한의원, 청원구 한의원, 서원구 한의원, 청주픽"
        night_src = [x for x in xs if "야간진료" in (x.get("tags") or [])]
        night_word = "야간진료 한의원"
        wtag_word = "주말진료"
        wtag_n = sum(1 for x in xs if "주말진료" in (x.get("tags") or []))
        q2 = "청주 야간·주말 한의원은 몇 곳인가요?"
        hours_phrase = "진료시간은"
        related = [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/medical/", "청주 병원·의원", f"{fmt(len(places_by['medical']))}곳 · 응급실 9곳"),
            ("/life/dental/", "청주 치과", f"{fmt(dental_n)}곳"),
            ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
            ("/life/pharmacy/", "청주 약국", f"{fmt(len(places_by['pharmacy']))}곳"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳"),
        ]
        source = "카카오맵·청주시 누리집·국민건강보험공단·똑닥 공개 정보를 바탕으로 정리했습니다."
        disclaimer = "진료시간·야간·주말 진료 여부는 바뀔 수 있으니 방문 전에 한의원으로 확인하세요."
    else:
        xs = [x for x in places_by["cafe"] if main_rel(x.get("sub", "")) in ("빵집", "베이커리")]
        label = "빵집"
        cat_param = "cafe"
        kicker = "🥖 청주 빵집"
        keywords = "청주 빵집, 청주 베이커리, 청주 빵집 추천, 청주 카페, 청주 일요일 빵집, 청주 디저트, 흥덕구 빵집, 청주픽"
        night_src = [x for x in xs if x.get("always") or "심야" in (x.get("tags") or [])]
        night_word = "심야·24시간 빵집"
        wtag_word = "일요일 영업"
        wtag_n = sum(1 for x in xs if opens_sunday(x))
        q2 = "청주 일요일·심야 빵집은 몇 곳인가요?"
        hours_phrase = "휴무는"
        related = [
            ("/life/", "청주 생활정보 전체", f"장소 {n_places:,}곳"),
            ("/life/cafe/", "청주 카페·빵집", f"{fmt(len(places_by['cafe']))}곳 · 구별·평점 TOP 20"),
            ("/life/food/", "청주 맛집", f"{fmt(len(places_by['food']))}곳"),
            ("/life/mart/", "청주 마트·시장", f"{fmt(len(places_by['mart']))}곳"),
            ("/life/outing/", "청주 아이랑·나들이", f"{fmt(n_outing)}곳 · 청주 {len(outing_cj)}곳"),
            ("/life/night-pharmacy/", "청주 심야·공휴일 약국", "24시간·야간·일요일"),
        ]
        source = "카카오맵·다음 지도·구글 지도 공개 정보와 청주픽 자체 수집 데이터를 바탕으로 정리했습니다."
        disclaimer = "영업시간·휴무는 바뀔 수 있으니 방문 전에 전화나 지도 앱에서 확인하세요."

    n = len(xs)
    reg = region_counts(xs)
    max_gk = max(REGION_KEYS, key=lambda k: reg[REGION_KEYS.index(k)])
    dong_c = Counter(place_dong(x) for x in xs if place_dong(x)).most_common(10)
    top = top_rated(xs, 20, 30)
    top3 = ", ".join(f"{x['name']}(★ {float(x['rating']):.1f})" for x in top[:3]) if top else ""
    reg_rows = [[f"<b>{REGION_KO[k]}</b>", f"{fmt(v)}곳", (f"{round(v / n * 100, 1)}%" if n else "—")] for k, v in zip(REGION_KEYS, reg)]
    dong_rows = [[f"<b>{esc(k)}</b>", f"{fmt(v)}곳"] for k, v in dong_c]
    top_rows = []
    for i, x in enumerate(top, 1):
        nm = f"<b>{esc(x['name'])}</b>"
        if str(x.get("map", "")).startswith("http"):
            nm = f'<a href="{esc(x["map"])}" target="_blank" rel="noopener noreferrer"><b>{esc(x["name"])}</b></a>'
        top_rows.append([
            f'<span class="sx-rank{" top" if i <= 3 else ""}">{i}</span>',
            nm,
            esc(REGION_KO.get(x.get("region"), "")),
            f"★ {float(x['rating']):.1f} <span class=\"sx-muted\">({fmt(x.get('ratingCount') or 0)})</span>",
            esc(x.get("addr", "")),
            esc(x.get("phone") or "—"),
        ])
    late_rows = [[
        f"<b>{esc(x['name'])}</b>",
        esc(REGION_KO.get(x.get("region"), "")),
        esc(x.get("phone") or "—"),
        esc(hours_summary(x)),
    ] for x in sorted(night_src, key=lambda y: (REGION_KEYS.index(y.get("region")) if y.get("region") in REGION_KEYS else 9, y.get("name", "")))]
    sections = [
        sec("by-region", f"{label} 구별 현황", table(["구", f"{label} 수", "비중"], reg_rows, num_cols=(1, 2))),
        sec("by-dong", f"{label}{josa(label, '이', '가')} 많은 동네 TOP {len(dong_rows)}", table(["동네", "곳 수"], dong_rows, num_cols=(1,)),
            note="장소의 세부 분류·태그에 적힌 동·읍면 기준입니다."),
        sec("top", f"{label} 평점 TOP {len(top)}",
            table(["순위", "이름", "구", "평점(리뷰)", "주소", "전화"], top_rows, num_cols=(3,)),
            note="카카오맵 평점·리뷰 수 기준(리뷰 30개 이상)입니다."),
    ]
    if late_rows:
        sections.append(sec("night", f"{night_word} {len(late_rows)}곳",
            table(["이름", "구", "전화", "영업시간"], late_rows),
            note=f"{wtag_word} {wtag_n}곳 · 영업시간은 카카오맵 등록 값을 기준으로 했으며, 방문 전에 전화로 확인하세요."))
    tiles = [
        (f"청주 {label}", f"{fmt(n)}곳", f"{updated} 기준"),
        (REGION_KO[max_gk], f"{fmt(reg[REGION_KEYS.index(max_gk)])}곳", "구별 최다"),
        (night_word, f"{len(night_src)}곳", f"{wtag_word} {wtag_n}곳"),
        ("평점 상위", top[0]["name"] if top else "—", (f"★ {float(top[0]['rating']):.1f} ({fmt(top[0].get('ratingCount') or 0)})" if top else "")),
    ]
    parent_href = "/life/cafe/" if key == "bakery" else "/life/medical/"
    parent_name = "청주 카페·빵집" if key == "bakery" else "청주 병원·의원"
    intro = [
        f"<p>청주픽에 등록된 {label}{josa(label, '은', '는')} 모두 <b>{fmt(n)}곳</b>입니다. 구별로는 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳이고, "
        + (f"{esc(dong_c[0][0])}에 {fmt(dong_c[0][1])}곳으로 가장 많습니다. " if dong_c else "")
        + f"{wtag_word} {fmt(wtag_n)}곳, {night_word} {fmt(len(night_src))}곳을 함께 표에 정리했습니다.</p>",
        f"<p>평점 TOP {len(top)}은 카카오맵 평점과 리뷰 수를 함께 본 순서입니다. 영업시간·{hours_phrase} 바뀔 수 있으니 방문 전에 전화로 확인하세요. "
        f"청주 전체 {parent_name[3:] if parent_name.startswith('청주 ') else parent_name} 정보는 <a href=\"{parent_href}\">{parent_name} 페이지</a>에 있습니다.</p>",
    ]
    faq = [
        (f"청주 {label}{josa(label, '은', '는')} 몇 곳인가요?",
         f"청주픽에 등록된 {label}{josa(label, '은', '는')} {fmt(n)}곳입니다. 흥덕구 {fmt(reg[2])}곳, 상당구 {fmt(reg[0])}곳, 서원구 {fmt(reg[1])}곳, 청원구 {fmt(reg[3])}곳입니다. "
         + (f"{dong_c[0][0]} {dong_c[0][1]}곳으로 가장 많습니다." if dong_c else "")),
        (q2,
         f"{wtag_word} {fmt(wtag_n)}곳, {night_word} {fmt(len(night_src))}곳입니다. "
         + ("상위: " + ", ".join(f"{x['name']}({REGION_KO.get(x.get('region'), '')})" for x in night_src[:5]) + ". " if night_src else "")
         + "전체 목록은 아래 표에서 확인하고 방문 전에 전화로 확인하세요."),
        (f"청주에서 평점이 높은 {label}{josa(label, '은', '는')}?",
         (f"리뷰 30개 이상 기준으로 {top3} 순입니다. 영업시간·휴무는 바뀔 수 있으니 방문 전에 전화로 확인하세요." if top else "평점 데이터가 충분한 곳이 없습니다.")),
    ]
    il_items = [{
        "name": f"{i}위 {x['name']}",
        "url": x.get("map") if str(x.get("map", "")).startswith("http") else f"{SITE}/#/life?cat={cat_param}",
        "description": clip(f"{label} · {REGION_KO.get(x.get('region'), '')} · ★ {x['rating']} ({fmt(x.get('ratingCount') or 0)}) · {x.get('addr', '')}", 140),
    } for i, x in enumerate(top[:10], 1)]
    return {
        "path": f"life/{key}/", "url": SITE + f"/life/{key}/", "updated": updated,
        "title": f"청주 {label} {fmt(n)}곳 총정리 ({wtag_word} {fmt(wtag_n)}곳·구별·평점 TOP 20) | 청주픽",
        "desc": f"청주 {label} {fmt(n)}곳을 상당구 {fmt(reg[0])}·서원구 {fmt(reg[1])}·흥덕구 {fmt(reg[2])}·청원구 {fmt(reg[3])}로 정리했습니다. {wtag_word} {fmt(wtag_n)}곳, {night_word} {fmt(len(night_src))}곳, 카카오맵 평점 TOP 20과 동네별 분포까지.",
        "ogdesc": f"청주 {label} {fmt(n)}곳 총정리. 흥덕구 {fmt(reg[2])}·상당구 {fmt(reg[0])}·서원구 {fmt(reg[1])}·청원구 {fmt(reg[3])}, {wtag_word} {fmt(wtag_n)}곳·{night_word} {fmt(len(night_src))}곳·평점 TOP 20.",
        "keywords": keywords,
        "kicker": kicker,
        "h1": f"청주 {label} {fmt(n)}곳 총정리",
        "lead": f"청주 {label} {fmt(n)}곳을 구별·동네별로 정리하고, {wtag_word} {fmt(wtag_n)}곳과 {night_word} {fmt(len(night_src))}곳, 카카오맵 평점 기준 TOP 20을 표로 모았습니다.",
        "meta_line": f"{label} {fmt(n)}곳 · {wtag_word} {fmt(wtag_n)}곳 · {updated} 기준",
        "cta_href": f"/#/life?cat={cat_param}", "cta_label": f"청주픽 메인에서 {label} 찾기 →",
        "hd_meta": f"{label} {fmt(n)}곳 · {updated}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 생활정보", SITE + "/life/"), ("병원·의원" if key != "bakery" else "카페·빵집", SITE + ("/life/medical/" if key != "bakery" else "/life/cafe/")), (label, SITE + f"/life/{key}/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": f"청주 {label} 평점 상위", "items": il_items},
        "related": related,
        "source": source,
        "disclaimer": disclaimer,
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# 29) /news/dev/ — 청주 개발 소식·계획
# ══════════════════════════════════════════════════════════════
def build_news_dev():
    dev = sorted([n for n in news if n.get("dev")], key=lambda n: n.get("date", ""), reverse=True)
    conf = [n for n in dev if n.get("dev") == "confirmed"]
    plan = [n for n in dev if n.get("dev") == "planned"]

    def gu_of(n):
        meta = n.get("meta") or ""
        hits = [gk for gk in REGION_KEYS if REGION_KO[gk] in meta]
        return hits[0] if len(hits) == 1 else "multi"

    gu_rows = []
    for gk in REGION_KEYS:
        ys = [n for n in dev if gu_of(n) == gk]
        gu_rows.append([
            f"<b>{REGION_KO[gk]}</b>", f"{len(ys)}건",
            f"{sum(1 for n in ys if n.get('dev') == 'confirmed')}건",
            f"{sum(1 for n in ys if n.get('dev') == 'planned')}건",
        ])
    multi = [n for n in dev if gu_of(n) == "multi"]
    gu_rows.append([
        "<b>청주 전역·복수 지역</b>", f"{len(multi)}건",
        f"{sum(1 for n in multi if n.get('dev') == 'confirmed')}건",
        f"{sum(1 for n in multi if n.get('dev') == 'planned')}건",
    ])

    def dev_table(xs):
        rows = []
        for n in xs:
            link = n.get("link") if str(n.get("link", "")).startswith("http") else ""
            title = esc(n.get("title", "").replace("[개발 확정] ", "").replace("[개발 예정] ", ""))
            if link:
                title = f'<a href="{esc(link)}" target="_blank" rel="noopener noreferrer">{title}</a>'
            pill = '<span class="sx-pill open">확정</span>' if n.get("dev") == "confirmed" else '<span class="sx-pill warm">예정</span>'
            rows.append([
                f"<b>{esc(n.get('date', ''))}</b>", pill, title,
                esc(n.get("meta", "") or "—"),
            ])
        return table(["날짜", "구분", "사업", "위치·기관"], rows)

    latest = dev[0]["date"] if dev else news_doc["updated"]
    latest_title = clip(dev[0]["title"].replace("[개발 확정] ", "").replace("[개발 예정] ", ""), 22) if dev else "—"
    tiles = [
        ("청주 개발 소식", f"{len(dev)}건", f"{news_doc['updated']} 기준"),
        ("개발 확정", f"{len(conf)}건", "착공·준공·고시 확정"),
        ("개발 예정", f"{len(plan)}건", "계획·용역·협의 단계"),
        ("최신 소식", latest, latest_title),
    ]
    intro = [
        f"<p>{ko_date(news_doc['updated'])} 기준으로 확인한 청주 개발 소식은 모두 <b>{len(dev)}건</b>입니다. 착공·준공·고시가 확정된 사업 {len(conf)}건과 계획·용역·협의 단계인 사업 {len(plan)}건으로 나눠 정리했습니다. "
        f"청주공항 활주로, 오송 국가산단, 오창 테크노폴리스, 도시개발·재개발, 광역철도(CTX·JTX) 등이 포함됩니다.</p>",
        f"<p>사업 내용은 청주시·충북도·국토교통부 보도자료와 고시를 확인해 정리했고, 카드에 원문 링크를 함께 넣었습니다. "
        f"청약·분양 일정은 <a href=\"/news/cheongyak/\">청주 청약·분양 일정 페이지</a>, 청주 전체 소식은 <a href=\"/news/\">청주 소식·혜택 페이지</a>에 있습니다.</p>",
    ]
    sections = [
        sec("confirmed", f"개발 확정 {len(conf)}건", dev_table(conf),
            note=f"{ko_date(news_doc['updated'])} 기준 확인 · 사업 기간·규모는 원문 보도자료 기준"),
        sec("planned", f"개발 예정·추진 {len(plan)}건", dev_table(plan),
            note="계획·용역·협의 단계 사업이라 일정과 규모가 바뀔 수 있습니다."),
        sec("by-gu", "지역별 개발 소식",
            table(["지역", "전체", "확정", "예정"], gu_rows, num_cols=(1, 2, 3))),
        sec("cards", f"청주 개발 소식 {len(dev)}건 상세",
            '<div class="sx-cards">' + "".join(news_card(n) for n in dev) + "</div>",
            note=f"{ko_date(news_doc['updated'])} 기준"),
    ]
    conf_titles = ", ".join(n.get("title", "").replace("[개발 확정] ", "").split(" — ")[0] for n in conf[:4])
    plan_titles = ", ".join(n.get("title", "").replace("[개발 예정] ", "").split(" — ")[0] for n in plan[:4])
    faq = [
        ("청주에서 확정된 개발 사업은 무엇이 있나요?",
         f"{conf_titles} 등 개발 확정 {len(conf)}건입니다. 자세한 일정과 규모는 표와 카드의 원문 링크에서 확인하세요."),
        ("청주에서 추진 중인 개발 계획(예정)은 무엇이 있나요?",
         f"{plan_titles} 등 개발 예정 {len(plan)}건입니다. 용역·협의 단계라 일정과 규모가 바뀔 수 있습니다."),
        ("청주 개발 소식은 어디서 확인한 내용인가요?",
         f"청주시·충북도·국토교통부 보도자료와 고시, 언론 보도를 {ko_date(news_doc['updated'])} 기준으로 확인한 내용만 담았습니다."),
    ]
    il_items = [{
        "name": n.get("title", ""),
        "url": n.get("link") if str(n.get("link", "")).startswith("http") else SITE + "/#/news",
        "description": clip(f"{n.get('date', '')} · {'확정' if n.get('dev') == 'confirmed' else '예정'} · {n.get('meta', '')}", 140),
    } for n in dev[:12]]
    return {
        "path": "news/dev/", "url": SITE + "/news/dev/", "updated": news_doc["updated"],
        "title": f"청주 개발 소식 {len(dev)}건 총정리 (확정 {len(conf)}·예정 {len(plan)}) | 청주픽",
        "desc": f"청주 개발 확정 {len(conf)}건과 개발 예정 {len(plan)}건을 정리했습니다. 청주공항 활주로, 오송 제3생명과학 국가산단, 오창 테크노폴리스·한국새빛가속기, 가경홍골2지구·사직1·3구역 재개발, CTX·JTX, 세종~오송 BRT 등 사업 위치와 일정을 확인하세요. {news_doc['updated']} 기준.",
        "ogdesc": f"청주 개발 소식 {len(dev)}건(확정 {len(conf)}·예정 {len(plan)}). 청주공항·오송 산단·오창 테크노폴리스·재개발·광역철도 사업 정리.",
        "keywords": "청주 개발, 청주 개발 소식, 청주 개발 확정, 청주 개발 계획, 청주 도시개발, 청주 재개발, 오송 국가산단, 오창 테크노폴리스, 청주공항 활주로, 청주 CTX, 청주 JTX, 청주픽",
        "kicker": "🏗️ 청주 개발 소식",
        "h1": f"청주 개발 소식 {len(dev)}건 총정리",
        "lead": f"청주에서 확정됐거나 추진 중인 개발 사업 {len(dev)}건을 한곳에 모았습니다. 확정 {len(conf)}건·예정 {len(plan)}건의 위치, 일정, 규모를 표와 카드로 확인하세요.",
        "meta_line": f"개발 소식 {len(dev)}건 · 확정 {len(conf)}·예정 {len(plan)} · {news_doc['updated']} 기준",
        "cta_href": "/#/news", "cta_label": "청주픽 메인에서 청주 소식 보기 →",
        "hd_meta": f"청주 개발 소식 {len(dev)}건 · {news_doc['updated']}",
        "crumbs": [("청주픽", SITE + "/"), ("청주 소식·혜택", SITE + "/news/"), ("개발 소식", SITE + "/news/dev/")],
        "tiles": tiles, "intro": intro, "sections": sections, "faq": faq,
        "itemlist": {"name": "청주 개발 소식", "items": il_items, "desc": True},
        "related": [
            ("/news/", "청주 소식·혜택 전체", f"{n_news}건 · 개발·청약·행사"),
            ("/news/cheongyak/", "청주 청약·분양 일정", f"{n_cy}건 · 2026.12~2027.05"),
            ("/benefits/", "청주 할인·이벤트", f"{n_ben}건"),
            ("/life/", "청주 생활정보", f"장소 {n_places:,}곳"),
            ("/bus/", "청주 버스 첫차·막차", f"{n_bus}개 노선"),
            ("/gas/", "청주 최저가 주유소·LPG", f"{gas_counts['total']}곳"),
        ],
        "source": "청주시·충북도·국토교통부 보도자료와 고시, 언론 보도로 확인했습니다.",
        "disclaimer": "개발 계획은 용역·협의·고시 과정에서 일정과 규모가 바뀔 수 있으니 원문 공고를 확인하세요.",
        "priority": "0.8", "changefreq": "weekly",
    }


# ══════════════════════════════════════════════════════════════
# llms.txt — AI 검색·LLM 안내용 요약 (build_seo.py가 자동 생성)
# ══════════════════════════════════════════════════════════════
def build_llms(pages):
    s = home_stats()
    gl = gas_by_prod["gasoline"][0]
    bp = gas_counts["byProduct"]
    ph = places_by["pharmacy"]
    med = places_by["medical"]
    ph_always = [x for x in ph if x.get("always")]
    ph_night = {x["id"] for x in ph if x.get("always") or "야간진료" in (x.get("tags") or []) or "심야" in (x.get("tags") or []) or opens_late(x)}
    ph_hol = {x["id"] for x in ph if "공휴일약국" in (x.get("tags") or []) or opens_sunday(x)}
    med_em = [x for x in med if x.get("emergency")]
    med_night = {x["id"] for x in med if x.get("emergency") or x.get("always") or "야간진료" in (x.get("tags") or []) or opens_late(x)}
    med_hol = {x["id"] for x in med if opens_sunday(x) or x.get("emergency") or x.get("always")}
    out = [
        "# 청주픽 (Cheongju Pick)",
        "",
        "> 충북 청주 생활정보와 최저가 안내를 한곳에 모은 무료 생활정보 사이트. 청주 주유소·LPG·전기차·수소충전소 가격, 맛집·카페·병의원·약국·마트·행정·나들이, 버스 첫차·막차, 할인·이벤트, 축제·청약·소식, 오늘의 쿠팡 특가를 정리합니다.",
        "",
        f"사이트: {SITE}/ · 언어: 한국어(ko-KR) · 데이터 기준일: {s['updated']} · 전체 사이트맵: {SITE}/sitemap.xml ({len(pages) + 1} URL)",
        "",
        f"## 공식 데이터 범위 ({s['updated']} 기준)",
        "",
        f"- 생활정보 장소: {n_places:,}곳 — 식당·맛집 {fmt(len(places_by['food']))}, 카페·빵집 {fmt(len(places_by['cafe']))}, 술집·야식 {fmt(len(places_by['bar']))}, 병의원 {fmt(len(med))}, 약국 {fmt(len(ph))}, 마트·시장 {fmt(len(places_by['mart']))}, 생활·행정 {fmt(len(places_by['life']))}",
        f"- 아이랑·나들이: {fmt(n_outing)}곳 (청주 {len(outing_cj)}곳)",
        f"- 주유소·LPG 충전소: {gas_counts['total']}곳 (주유소 {gas_counts['station']}·LPG {gas_counts['lpg']}) — 휘발유 {bp['gasoline']}곳·경유 {bp['diesel']}곳·고급휘발유 {bp['premium']}곳·LPG {bp['lpg']}곳, {gas_when} 오피넷 공시 기준 휘발유 최저 {fmt(gl['prices']['gasoline'])}원({gl['name']}, {gl.get('gu', '')})",
        f"- 전기차 충전소: {fmt(ev_counts['total'])}곳 (충전기 {fmt(ev_counts['chargers'])}기 · 급속 {fmt(ev_counts['fast'])}기·완속 {fmt(ev_counts['slow'])}기, 급속 충전소 {ev_counts['fastStations']}곳) · 수소충전소: {h2_counts['total']}곳",
        f"- 버스: {n_bus}개 노선 — 급행·공항 {len([x for x in bus_items if x.get('group') == 'express'])}·광역(세종·대전) {len([x for x in bus_items if x.get('group') == 'metro'])}·간선 {len([x for x in bus_items if x.get('group') == 'trunk'])}·지선·읍면 {len([x for x in bus_items if x.get('group') == 'branch'])}·순환 {len([x for x in bus_items if x.get('group') == 'circle'])}·콜버스 {len([x for x in bus_items if x.get('group') == 'call'])}",
        f"- 할인·이벤트: {n_ben}건 — 청주전용 {len([b for b in ben_items if b.get('category') == 'cheongju'])}·배달앱 {len([b for b in ben_items if b.get('category') == 'delivery'])}·프랜차이즈 {len([b for b in ben_items if b.get('category') == 'franchise'])}·편의점 {len([b for b in ben_items if b.get('category') == 'cvs'])}·통신사 {len([b for b in ben_items if b.get('category') == 'telecom'])}·올리브영 {len([b for b in ben_items if b.get('category') == 'oliveyoung'])}",
        f"- 축제·행사: {n_fest}건 ({fest_doc.get('range', '')})",
        f"- 청주 소식·혜택: {n_news}건 (청약·분양 {n_cy}건)",
        f"- 오늘의 쿠팡 특가: {n_deals}건 (쿠팡 파트너스 링크 포함, 대가성 문구 표시)",
        "",
        "## 핵심 섹션 URL",
        "",
        f"- 첫 화면 (탭·지도·실시간 영업 필터): {SITE}/",
        f"- 청주 최저가 주유소·LPG: {SITE}/gas/ — {gas_counts['total']}곳, 휘발유 {fmt(gl['prices']['gasoline'])}원~",
        f"- 청주 전기차 충전소: {SITE}/gas/ev/ — {fmt(ev_counts['total'])}곳·충전기 {fmt(ev_counts['chargers'])}기",
        f"- 청주 수소충전소: {SITE}/gas/h2/ — {h2_counts['total']}곳",
        f"- 청주 생활정보 허브: {SITE}/life/ — 장소 {n_places:,}곳",
        f"- 청주 맛집: {SITE}/life/food/ — {fmt(len(places_by['food']))}곳",
        f"- 청주 카페·빵집: {SITE}/life/cafe/ — {fmt(len(places_by['cafe']))}곳",
        f"- 청주 술집·야식: {SITE}/life/bar/ — {fmt(len(places_by['bar']))}곳",
        f"- 청주 병원·의원: {SITE}/life/medical/ — {fmt(len(med))}곳, 응급실 {len(med_em)}곳",
        f"- 청주 약국: {SITE}/life/pharmacy/ — {fmt(len(ph))}곳, 24시간 {len(ph_always)}곳",
        f"- 청주 마트·시장: {SITE}/life/mart/ — {fmt(len(places_by['mart']))}곳",
        f"- 청주 아이랑·나들이: {SITE}/life/outing/ — {fmt(n_outing)}곳 (청주 {len(outing_cj)}곳)",
        f"- 청주 생활·행정: {SITE}/life/admin/ — {fmt(len(places_by['life']))}곳",
        f"- 청주 버스 첫차·막차: {SITE}/bus/ — {n_bus}개 노선",
        f"- 청주 할인·이벤트: {SITE}/benefits/ — {n_ben}건",
        f"- 전국 축제·행사: {SITE}/festivals/ — {n_fest}건 ({fest_doc.get('range', '')})",
        f"- 청주 소식·혜택: {SITE}/news/ — {n_news}건 (개발·청약·전시·공연·행사·혜택·생활)",
        f"- 청주 청약·분양 일정: {SITE}/news/cheongyak/ — {n_cy}건",
        f"- 오늘의 쿠팡 특가: {SITE}/deals/ — {n_deals}건",
        "",
        "## 구별 주유소 최저가 페이지 (4개 구)",
        "",
    ]
    for gk in REGION_KEYS:
        gu = REGION_KO[gk]
        gxs = [x for x in gas_items if x.get("guKey") == gk]
        gys = sorted([x for x in gxs if (x.get("prices") or {}).get("gasoline")], key=lambda x: x["prices"]["gasoline"])
        out.append(f"- {gu}: {SITE}/gas/{gk}/ — {len(gxs)}곳 · 휘발유 최저 {fmt(gys[0]['prices']['gasoline'])}원({gys[0]['name']})")
    out += [
        "",
        "## 야간·휴일 병원·약국",
        "",
        f"- 청주 심야·공휴일·24시간 약국: {SITE}/life/night-pharmacy/ — 24시간 {len(ph_always)}곳 · 야간·심야 {len(ph_night)}곳 · 일요일·공휴일 {len(ph_hol)}곳",
        f"- 청주 야간·휴일 병원: {SITE}/life/night-hospital/ — 응급실 {len(med_em)}곳 · 야간·응급 {len(med_night)}곳 · 일요일 진료 {len(med_hol)}곳",
        "",
        "## 구별 생활정보 (4개 구)",
        "",
    ]
    for gk in REGION_KEYS:
        gu = REGION_KO[gk]
        n = sum(1 for x in places if x.get("region") == gk)
        out.append(f"- {gu}: {SITE}/life/{gk}/ — 장소 {fmt(n)}곳 (맛집·카페·병원·약국·마트·주유소 최저가)")
    out += [
        "",
        "## 버스 노선 종류별 페이지",
        "",
    ]
    for g in BUS_GROUP_ORDER:
        n = len([x for x in bus_items if x.get("group") == g])
        out.append(f"- {BUS_GROUP[g]}: {SITE}/bus/{g}/ — {n}개 노선")
    out += [
        "",
        "## 할인·이벤트 분야별 페이지",
        "",
    ]
    for c in BEN_CAT_ORDER:
        n = len([b for b in ben_items if b.get("category") == c])
        out.append(f"- {BEN_CAT[c]}: {SITE}/benefits/{c}/ — {n}건")
    out += [
        "",
        "## 유종별 주유소 최저가 페이지",
        "",
    ]
    for prod in GAS_PROD_KEYS:
        pxs = gas_by_prod[prod]
        out.append(
            f"- 청주 {GAS_LABEL[prod]} 최저가: {SITE}/gas/{prod}/ — {len(pxs)}곳 · 최저 {fmt(pxs[0]['prices'][prod])}원({pxs[0]['name']}, {pxs[0].get('gu', '')})"
        )
    out += [
        "",
        "## 동·생활권 생활정보 페이지",
        "",
    ]
    for ak, aname, _agk in AREA_SPECS:
        an = sum(1 for x in places if place_dong(x) == aname)
        ag = len([x for x in gas_items if gas_station_dong(x) == aname])
        out.append(f"- 청주 {aname}: {SITE}/life/{ak}/ — 장소 {fmt(an)}곳 · 주유소 {ag}곳 (맛집·카페·약국·주유소)")
    out += [
        "",
        "## 분야별 생활정보 페이지",
        "",
        f"- 청주 치과: {SITE}/life/dental/ — {fmt(len([x for x in med if (x.get('sub') or '') == '치과']))}곳",
        f"- 청주 한의원: {SITE}/life/hanuiwon/ — {fmt(len([x for x in med if (x.get('sub') or '') == '한의원']))}곳",
        f"- 청주 빵집·베이커리: {SITE}/life/bakery/ — {fmt(len([x for x in places_by['cafe'] if main_rel(x.get('sub', '')) in ('빵집', '베이커리')]))}곳",
        "",
        "## 청주 개발 소식",
        "",
        f"- 청주 개발 소식·계획: {SITE}/news/dev/ — {len([n for n in news if n.get('dev')])}건 (확정 {len([n for n in news if n.get('dev') == 'confirmed'])}·예정 {len([n for n in news if n.get('dev') == 'planned'])})",
    ]
    out += [
        "",
        "## 갱신 주기",
        "",
        "- 주유소·LPG 가격: 매일 새벽 03:20·04:05(KST) 오피넷 공시 수집 (`scripts/update_gas.sh`)",
        "- 오늘의 쿠팡 특가: 매일 오전·저녁 갱신",
        "- 청주 청약·행사·할인·소식: 매주 월·목요일 오전 갱신",
        "- 축제·가게·병원·버스: 매월 1일 점검",
        "- 정적 SEO 페이지·sitemap.xml·llms.txt: 데이터 갱신 때마다 `scripts/build_seo.py`가 자동 재생성",
        "",
        "## 데이터 출처",
        "",
        "- 주유소·LPG: 한국석유공사 오피넷(www.opinet.co.kr) 공시 가격",
        "- 전기차·수소: 환경부·한국석유관리원 공개 데이터, 카카오맵",
        "- 생활정보·나들이: 카카오맵·다음 지도·구글 지도 공개 정보, 청주시 누리집 공고, 한국관광공사",
        "- 버스: 국토교통부 대중교통정보(TAGO)·청주시 공개 노선 정보",
        "- 할인·이벤트·소식: 청주시청·충북도·국토교통부 보도자료와 각 브랜드·앱 공식 공지",
        "- 축제: 주최 측 공지·공공데이터·한국관광공사",
        "- 쿠팡 특가: 쿠팡 파트너스 링크 포함(대가성 문구 표시)",
        "",
        "## 주의사항",
        "",
        "- 이 사이트의 정보는 참고용이며 공식 기관·업체 안내가 우선입니다.",
        "- 주유소 가격은 각 사가 오피넷에 신고한 값이라 실제 판매가와 다를 수 있습니다.",
        "- 영업시간·진료시간·휴무·약국 야간·공휴일 운영은 바뀔 수 있으니 방문 전에 전화로 확인하세요.",
        "- 할인·이벤트·축제·청약 일정은 기간·조건이 바뀌거나 정정될 수 있으니 결제·신청 전에 원문 공지를 확인하세요.",
        "- 확인되지 않은 값은 추측하지 않으며, 데이터 기준일을 각 페이지에 표시합니다.",
        "- robots.txt는 전체 허용이며 모든 URL은 sitemap.xml에 등재됩니다.",
        "",
    ]
    return "\n".join(out)


# ══════════════════════════════════════════════════════════════
# 홈(index.html) 생성 블록
# ══════════════════════════════════════════════════════════════
def home_stats():
    gl = gas_by_prod["gasoline"][0]
    return {
        "food": len(places_by["food"]), "cafe": len(places_by["cafe"]), "bar": len(places_by["bar"]),
        "med": len(places_by["medical"]), "pharm": len(places_by["pharmacy"]), "mart": len(places_by["mart"]),
        "life": len(places_by["life"]), "places": n_places, "outing": n_outing, "outing_cj": len(outing_cj),
        "gas": gas_counts["total"], "gas_min": gl["prices"]["gasoline"], "gas_name": gl["name"], "gas_gu": gl.get("gu", ""),
        "ev": ev_counts["total"], "h2": h2_counts["total"], "bus": n_bus, "ben": n_ben,
        "fest": n_fest, "news": n_news, "cy": n_cy, "deals": n_deals,
        "updated": max(
            [gas_doc["updated"], deals_doc["updated"], news_doc["updated"], ben_doc["updated"],
             fest_doc["updated"], places_doc.get("updated", ""), outing_doc.get("updated", ""),
             bus_doc["updated"], ev_doc["updated"], h2_doc["updated"]]
        ),
    }


def home_faq_list():
    s = home_stats()
    gl = gas_by_prod["gasoline"][0]
    dl = gas_by_prod["diesel"][0]
    ll = gas_by_prod["lpg"][0]
    groups = Counter(x.get("group") for x in bus_items)
    return [
        ("청주에서 가장 싼 휘발유 주유소는 어디인가요?",
         f"{gas_when} 오피넷 공시 기준 {gl['name']}({gl.get('gu', '')})이 리터당 {fmt(gl['prices']['gasoline'])}원으로 가장 쌉니다. 경유는 {dl['name']} {fmt(dl['prices']['diesel'])}원, LPG는 {ll['name']} {fmt(ll['prices']['lpg'])}원입니다."),
        ("청주 맛집은 모두 몇 곳인가요?",
         f"청주픽 생활정보에 등록된 식당·맛집은 {fmt(s['food'])}곳이고, 카페·빵집 {fmt(s['cafe'])}곳, 술집·야식 {fmt(s['bar'])}곳, 병의원 {fmt(s['med'])}곳, 약국 {fmt(s['pharm'])}곳, 마트·시장 {fmt(s['mart'])}곳입니다."),
        ("청주 버스 노선은 몇 개이며 첫차·막차는 어디서 보나요?",
         f"청주 시내버스는 {s['bus']}개 노선(급행·공항 {groups.get('express', 0)}, 광역 {groups.get('metro', 0)}, 간선 {groups.get('trunk', 0)}, 지선·읍면 {groups.get('branch', 0)}, 순환 {groups.get('circle', 0)}, 콜버스 {groups.get('call', 0)})입니다. 청주픽 버스정보 탭이나 /bus/ 페이지에서 노선별 첫차·막차를 확인하세요."),
        ("청주 전기차·수소 충전소는 몇 곳인가요?",
         f"전기차 충전소는 {fmt(s['ev'])}곳(급속 충전소 {ev_counts['fastStations']}곳·충전기 {fmt(ev_counts['chargers'])}기)이고, 수소충전소는 {s['h2']}곳({fmt(h2_items[0]['price'] if h2_items[0].get('price') is not None else 0)}원~)입니다."),
        ("청주 청약·분양 일정은 어디서 확인하나요?",
         f"청주픽 '청주 청약·분양 일정' 페이지(/news/cheongyak/)에 {s['cy']}건을 정리했습니다. 12월 28~30일 청주율량9 국민임대 서류 접수와 LH 청년·신혼·신생아 매입임대 접수, 12월 28일 에르노 클래식 청주 특별공급, 12월 31일 청주산단·청주우암 행복주택 발표 등이 있습니다."),
    ]


HOME_SECTIONS = [
    ("청주 최저가 주유소·LPG 가격 비교", "/gas/", lambda s: f"{s['gas']}곳 · 휘발유 최저 {fmt(s['gas_min'])}원"),
    ("청주 전기차 충전소", "/gas/ev/", lambda s: f"{fmt(s['ev'])}곳 · 충전기 {fmt(ev_counts['chargers'])}기"),
    ("청주 수소충전소", "/gas/h2/", lambda s: f"{s['h2']}곳 · 9,200원~"),
    ("청주 생활정보", "/life/", lambda s: f"장소 {s['places']:,}곳 · 맛집·카페·병원·약국·마트"),
    ("청주 맛집", "/life/food/", lambda s: f"{fmt(s['food'])}곳 · 구별·평점 TOP 20"),
    ("청주 병원·의원", "/life/medical/", lambda s: f"{fmt(s['med'])}곳 · 응급실 9곳"),
    ("청주 버스 첫차·막차", "/bus/", lambda s: f"{s['bus']}개 노선"),
    ("청주 할인·이벤트", "/benefits/", lambda s: f"{s['ben']}건 · 청주페이·배달앱·편의점"),
    ("전국 축제·행사", "/festivals/", lambda s: f"{s['fest']}건 · 2027.01~2027.02"),
    ("청주 소식·혜택", "/news/", lambda s: f"{s['news']}건 · 개발·청약·행사"),
    ("청주 청약·분양 일정", "/news/cheongyak/", lambda s: f"{s['cy']}건 · 2026.12~2027.05"),
    ("오늘의 쿠팡 특가", "/deals/", lambda s: f"{s['deals']}건 · 최대 70% 할인"),
]


def home_meta_block():
    s = home_stats()
    desc = (
        f"청주 맛집 {fmt(s['food'])}곳·카페 {fmt(s['cafe'])}곳·병의원 {fmt(s['med'])}곳·약국 {fmt(s['pharm'])}곳·마트 {fmt(s['mart'])}곳, "
        f"주유소 {s['gas']}곳(휘발유 최저 {fmt(s['gas_min'])}원), 전기차 충전소 {fmt(s['ev'])}곳·수소 {s['h2']}곳, 버스 {s['bus']}개 노선, "
        f"할인 {s['ben']}건, 축제 {s['fest']}건, 청약 {s['cy']}건, 쿠팡 특가 {s['deals']}건을 한눈에 보는 청주 생활정보 사이트 청주픽."
    )
    ogdesc = clip(
        f"청주 맛집 {fmt(s['food'])}곳·주유소 {s['gas']}곳(휘발유 {fmt(s['gas_min'])}원~)·전기차 충전소 {fmt(s['ev'])}곳·수소 {s['h2']}곳·"
        f"버스 {s['bus']}개 노선·할인 {s['ben']}건·축제 {s['fest']}건·청약 {s['cy']}건·쿠팡 특가 {s['deals']}건을 한눈에.",
        140,
    )
    return (
        "<!-- SEO-META:START -->\n"
        f"<title>{esc(HOME_TITLE)}</title>\n"
        f'<meta name="description" content="{esc(desc)}">\n'
        f'<meta property="og:description" content="{esc(ogdesc)}">\n'
        f'<meta name="twitter:description" content="{esc(ogdesc)}">\n'
        "<!-- SEO-META:END -->"
    )


def home_ld_block():
    s = home_stats()
    url = SITE + "/"
    faq = home_faq_list()
    graph = [
        {
            "@type": "WebSite", "@id": url + "#website", "url": url, "name": "청주픽",
            "alternateName": "Cheongju Pick", "inLanguage": "ko-KR",
            "description": "청주 생활정보와 최저가 주유소·전기차·수소·버스·할인·축제·청약·쿠팡 특가를 모은 청주 생활정보 사이트",
            "publisher": {"@type": "Organization", "name": "청주픽", "url": url},
        },
        {
            "@type": "WebPage", "@id": url + "#webpage", "url": url, "name": HOME_TITLE,
            "description": "청주 맛집·카페·병의원·약국·마트, 최저가 주유소·전기차 충전소·수소충전소, 버스 첫차·막차, 할인·축제·청약·쿠팡 특가를 한눈에 보는 청주 생활정보 사이트",
            "inLanguage": "ko-KR", "dateModified": s["updated"],
            "isPartOf": {"@id": url + "#website"},
            "primaryImageOfPage": {"@type": "ImageObject", "url": OG_IMAGE, "width": 1200, "height": 630},
            "breadcrumb": {"@id": url + "#breadcrumb"},
        },
        {
            "@type": "BreadcrumbList", "@id": url + "#breadcrumb",
            "itemListElement": [{"@type": "ListItem", "position": 1, "name": "청주픽", "item": url}],
        },
        {
            "@type": "ItemList", "@id": url + "#sections", "name": "청주픽 주요 섹션",
            "numberOfItems": len(HOME_SECTIONS),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": name, "url": SITE + href,
                 "description": sub_fn(s)}
                for i, (name, href, sub_fn) in enumerate(HOME_SECTIONS)
            ],
        },
        {
            "@type": "FAQPage", "@id": url + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faq
            ],
        },
    ]
    return "<!-- SEO-LD:START -->\n" + jsonld_script(graph) + "\n<!-- SEO-LD:END -->"


def home_static_block():
    s = home_stats()
    faq = home_faq_list()
    items = "".join(
        f'<li><a href="{href.lstrip("/")}">{esc(name)}</a> — {esc(sub_fn(s))}</li>'
        for name, href, sub_fn in HOME_SECTIONS
    )
    faq_html_str = "".join(f"<p><b>Q. {esc(q)}</b><br>A. {esc(a)}</p>" for q, a in faq)
    return (
        "<!-- SEO-STATIC:START -->\n"
        '<section class="seo-fallback" aria-label="청주픽 소개">\n'
        '  <span class="sf-kicker">충북 청주 · 생활정보 + 특가</span>\n'
        '  <h1>청주 생활의 모든 순간을 한눈에.</h1>\n'
        f'  <p>청주 맛집 {fmt(s["food"])}곳, 카페·빵집 {fmt(s["cafe"])}곳, 술집·야식 {fmt(s["bar"])}곳, 병의원 {fmt(s["med"])}곳, 약국 {fmt(s["pharm"])}곳, 마트·시장 {fmt(s["mart"])}곳, 생활·행정 {fmt(s["life"])}곳, 아이랑·나들이 {fmt(s["outing"])}곳(청주 {s["outing_cj"]}곳)을 한곳에 모았습니다. '
        f'주유소 {s["gas"]}곳(휘발유 최저 {fmt(s["gas_min"])}원), 전기차 충전소 {fmt(s["ev"])}곳, 수소충전소 {s["h2"]}곳, 버스 {s["bus"]}개 노선, 할인·이벤트 {s["ben"]}건, 축제·행사 {s["fest"]}건, 청약·분양 {s["cy"]}건, 쿠팡 특가 {s["deals"]}건도 함께 정리합니다.</p>\n'
        '  <h2>주제별 정리</h2>\n'
        f'  <ul>{items}</ul>\n'
        '  <h2>자주 묻는 질문</h2>\n'
        f'  {faq_html_str}\n'
        "</section>\n"
        "<!-- SEO-STATIC:END -->"
    )


def replace_marker(text, start, end, block, label):
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(text):
        raise SystemExit(f"index.html에서 {label} 마커({start} … {end})를 찾지 못했습니다.")
    return pat.sub(lambda m: block, text, count=1)


# ── sitemap ───────────────────────────────────────────────────
def build_sitemap(pages, home_updated):
    urls = [(SITE + "/", home_updated, "daily", "1.0")]
    for p in pages:
        urls.append((p["url"], p["updated"], p["changefreq"], p["priority"]))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, freq, prio in urls:
        lines += [
            "  <url>",
            f"    <loc>{loc}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            f"    <changefreq>{freq}</changefreq>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ]
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


# ── 실행 ──────────────────────────────────────────────────────
def write_if_changed(path, content, check_only=False):
    path = Path(path)
    old = path.read_text(encoding="utf-8") if path.exists() else None
    changed = old != content
    if changed and not check_only:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return changed


def main():
    check_only = "--check" in sys.argv
    pages = [
        build_gas(), build_ev(), build_h2(), build_bus(), build_benefits(), build_festivals(),
        build_news(), build_cheongyak(), build_deals(), build_life_hub(),
        build_food(), build_cafe(), build_bar(), build_medical(), build_pharmacy(),
        build_mart(), build_outing(), build_admin(),
        *[build_gas_gu(gk) for gk in REGION_KEYS],
        build_night_pharmacy(), build_night_hospital(),
        *[build_life_gu(gk) for gk in REGION_KEYS],
        *[build_bus_group(g) for g in BUS_GROUP_ORDER],
        *[build_benefits_cat(c) for c in BEN_CAT_ORDER],
        *[build_gas_prod(p) for p in GAS_PROD_KEYS],
        *[build_area(spec) for spec in AREA_SPECS],
        *[build_place_topic(k) for k in PLACE_TOPIC_KEYS],
        build_news_dev(),
    ]
    # 경로 중복 방지
    paths = [p["path"] for p in pages]
    assert len(paths) == len(set(paths)), f"중복 path: {paths}"

    changed = []
    for p in pages:
        out = ROOT / p["path"] / "index.html"
        if write_if_changed(out, render_page(p), check_only):
            changed.append(str(out.relative_to(ROOT)))

    s = home_stats()
    sm = build_sitemap(pages, s["updated"])
    if write_if_changed(ROOT / "sitemap.xml", sm, check_only):
        changed.append("sitemap.xml")

    llms = build_llms(pages)
    if write_if_changed(ROOT / "llms.txt", llms, check_only):
        changed.append("llms.txt")

    index_path = ROOT / "index.html"
    idx = index_path.read_text(encoding="utf-8")
    idx = replace_marker(idx, "<!-- SEO-META:START -->", "<!-- SEO-META:END -->", home_meta_block(), "SEO-META")
    idx = replace_marker(idx, "<!-- SEO-LD:START -->", "<!-- SEO-LD:END -->", home_ld_block(), "SEO-LD")
    idx = replace_marker(idx, "<!-- SEO-STATIC:START -->", "<!-- SEO-STATIC:END -->", home_static_block(), "SEO-STATIC")
    if write_if_changed(index_path, idx, check_only):
        changed.append("index.html")

    total_urls = 1 + len(pages)
    if check_only:
        if changed:
            print("최신 아님:", ", ".join(changed))
            sys.exit(1)
        print(f"OK · 랜딩 {len(pages)}페이지 · sitemap {total_urls} URL · 모두 최신")
        return
    print(f"완료 · 랜딩 {len(pages)}페이지 · sitemap {total_urls} URL · 변경 {len(changed)}개")
    for c in changed:
        print("  -", c)


if __name__ == "__main__":
    main()
