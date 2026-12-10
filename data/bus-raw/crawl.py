# -*- coding: utf-8 -*-
"""Crawl Cheongju (city code 33010) route list + per-route pages.

Sources: info.koreacharts.com (TAGO-derived stop order, first departures)
         makka.co.kr (TAGO-derived first/last/interval)
Raw HTML is cached under data/bus-raw/{kc,makka}/.
"""
import json, os, re, sys, time, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
os.makedirs(os.path.join(BASE, 'kc'), exist_ok=True)
os.makedirs(os.path.join(BASE, 'makka'), exist_ok=True)


def fetch(url, path, tries=3):
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return open(path, encoding='utf-8', errors='replace').read()
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA,
                                                       'Accept-Language': 'ko-KR,ko;q=0.9'})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read().decode('utf-8', 'replace')
            if len(data) < 1000:
                raise RuntimeError('short %d' % len(data))
            open(path, 'w', encoding='utf-8').write(data)
            time.sleep(0.3)
            return data
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    print('FAIL', url, last, file=sys.stderr)
    return None


def parse_list():
    h = fetch('https://info.koreacharts.com/citybus/33010/contents.html',
              os.path.join(BASE, 'list.html'))
    out = []
    pat = re.compile(r'href="(/citybus/route/(CJB\d+)/contents\.html)"[^>]*>(.*?)</a>', re.S)
    for m in pat.finditer(h):
        rid, inner = m.group(2), m.group(3)
        badge = re.search(r'badge[^>]*>\s*([^<]+?)\s*</span>', inner)
        no = re.search(r'letter-spacing: -0.3px;">\s*([^<]+?)\s*</span>', inner)
        ends = re.search(r'text-muted small">\s*([^<]+?)\s*</span>', inner)
        if not (badge and no and ends):
            print('UNPARSED', rid, re.sub(r'\s+', ' ', inner)[:200], file=sys.stderr)
            continue
        frm, to = [s.strip() for s in ends.group(1).split('~', 1)]
        out.append({'rid': rid, 'type': badge.group(1).strip(),
                    'no': no.group(1).strip(), 'from': frm, 'to': to})
    return out


def parse_kc(h):
    d = {}
    m = re.search(r'기점 첫차 시간</div>\s*<h4[^>]*>([^<]*)</h4>', h)
    d['first'] = m.group(1).strip() if m else None
    m = re.search(r'종점 첫차 시간</div>\s*<h4[^>]*>([^<]*)</h4>', h)
    d['rev_first'] = m.group(1).strip() if m else None
    names = re.findall(r'station-name">\s*([^<]+?)\s*</span>', h)
    d['stops'] = names
    m = re.search(r'<title>([^<]*)</title>', h)
    d['title'] = m.group(1) if m else ''
    return d


def text_of(h):
    body = h[h.find('<body'):]
    txt = re.sub(r'<script.*?</script>', ' ', body, flags=re.S)
    txt = re.sub(r'<style.*?</style>', ' ', txt, flags=re.S)
    txt = re.sub(r'<[^>]+>', '\n', txt)
    txt = re.sub(r'[ \t]+', ' ', txt)
    txt = re.sub(r'\n\s*\n+', '\n', txt)
    return txt


def parse_makka(h):
    t = text_of(h)
    flat = re.sub(r'\s+', ' ', t)
    d = {'raw': flat}
    m = re.search(r'첫차는\s*(\d{2}:\d{2}),\s*막차는\s*(\d{2}:\d{2})\(([^)]*)\)이고\s*배차간격은\s*약\s*(\d+)분', flat)
    if m:
        d.update(first=m.group(1), last=m.group(2), basis=m.group(3), interval=m.group(4))
    else:
        m = re.search(r'첫차는\s*(\d{2}:\d{2}),\s*막차는\s*(\d{2}:\d{2})\(([^)]*)\)', flat)
        if m:
            d.update(first=m.group(1), last=m.group(2), basis=m.group(3))
        m2 = re.search(r'배차간격은\s*약\s*(\d+)분', flat)
        if m2:
            d['interval'] = m2.group(1)
    m = re.search(r'최종 확인일\s*(\d{4}-\d{2}-\d{2})', flat)
    d['checked'] = m.group(1) if m else None
    m = re.search(r'(\d{2}:\d{2}) 막차', flat)
    # first/last table blocks: "<dir> 방면 05:40 오송역6 출발 기준"
    dirs = re.findall(r'([^\n]+) 방면\n(\d{2}:\d{2})\n([^\n]+) 출발 기준', t)
    d['board'] = [{'dir': a.strip(), 'time': b, 'basis': c.strip()} for a, b, c in dirs]
    return d


def main():
    routes = parse_list()
    print('routes', len(routes))
    out = []
    for i, r in enumerate(routes):
        kc = fetch('https://info.koreacharts.com' + '/citybus/route/%s/contents.html' % r['rid'],
                   os.path.join(BASE, 'kc', r['rid'] + '.html'))
        mk = fetch('https://makka.co.kr/bus/region/cheongju/' + r['rid'],
                   os.path.join(BASE, 'makka', r['rid'] + '.html'))
        rec = dict(r)
        rec['kc'] = parse_kc(kc) if kc else None
        rec['makka'] = parse_makka(mk) if mk else None
        out.append(rec)
        if i % 10 == 0:
            print(i, r['no'], flush=True)
    json.dump(out, open(os.path.join(BASE, 'crawl.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('done', len(out))


if __name__ == '__main__':
    main()
