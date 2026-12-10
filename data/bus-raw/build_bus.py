# -*- coding: utf-8 -*-
"""Build data/bus.json from crawl.json (118 TAGO routes + 청주콜버스)."""
import json, os, re
from collections import Counter
from urllib.parse import quote

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
d = json.load(open(os.path.join(BASE, 'crawl.json'), encoding='utf-8'))
old_path = os.path.join(ROOT, 'data', 'bus.json')
old = json.load(open(old_path, encoding='utf-8'))
old_by_no = {str(b['no']): b for b in old['items']}

SHORT = {'급행버스': '급행', '광역버스': '광역', '광역급행버스': '광역급행',
         '간선버스': '간선', '지선버스': '지선', '순환버스': '순환'}


def norm_no(raw):
    n = raw.replace('번', '').strip()
    return n


def name_for(no, typ):
    short = SHORT.get(typ, typ)
    if re.fullmatch(r'\d+(-\d+)?', no):
        return '%s번 %s' % (no, short)
    return '%s %s' % (no, short)


def dedupe(seq):
    seen, out = set(), []
    for s in seq:
        s = s.strip()
        if not s or s in seen:
            continue
        seen.add(s)
        out.append(s)
    return out


def clean_place(s):
    s = re.sub(r'\s*(종료|출발)\s*$', '', s.strip())
    return s


routes = []
for r in d:
    no = norm_no(r['no'])
    tm = r['makka'] or {}
    kc = r['kc'] or {}
    routes.append({
        'rid': r['rid'], 'no': no, 'type': r['type'], 'from': r['from'], 'to': r['to'],
        'from': clean_place(r['from']), 'to': clean_place(r['to']),
        'first': tm.get('first') or (kc.get('first') if re.fullmatch(r'\d{2}:\d{2}', kc.get('first') or '') else None),
        'last': tm.get('last'),
        'interval': tm.get('interval'),
        'seq': dedupe(kc.get('stops') or []),
    })

# global stop frequency over deduped routes
freq = Counter()
for r in routes:
    for s in set(r['seq']):
        freq[s] += 1


def pick_via(r, n=6):
    seq = r['seq']
    if len(seq) <= 3:
        return seq[1:-1]
    inner = seq[1:]
    # stop name equal to terminal marks the turnaround: keep the outbound leg only
    if r['to'] in inner:
        inner = inner[:inner.index(r['to'])]
    if len(inner) < 3:
        inner = seq[1:]
    if r['to'] in inner[-1:]:
        inner = inner[:-1]
    if len(inner) <= n:
        return inner
    buckets = [inner[int(i * len(inner) / n):int((i + 1) * len(inner) / n)] or inner[-1:] for i in range(n)]
    picks = []
    for b in buckets:
        best = max(b, key=lambda s: (freq[s], -len(s)))
        if best not in picks:
            picks.append(best)
    return picks


def group_of(typ):
    return {'급행버스': 'express', '광역버스': 'metro', '광역급행버스': 'metro',
            '간선버스': 'trunk', '지선버스': 'branch', '순환버스': 'circle'}[typ]


items = []
seen_no = Counter()
for r in routes:
    no = r['no']
    seen_no[no] += 1
    if seen_no[no] > 1:
        no = no + '-세종'
    g = group_of(r['type'])
    it = {
        'no': no,
        'name': name_for(no, r['type']),
        'group': g,
        'type': r['type'],
        'from': r['from'],
        'to': r['to'],
        'via': pick_via(r),
        'first': r['first'],
        'last': r['last'],
        'interval': ('약 %s분' % r['interval']) if r['interval'] else None,
        'links': {
            'bis': 'http://dcbis.go.kr',
            'kakao': 'https://map.kakao.com/?q=' + quote('%s번 버스' % no) if re.fullmatch(r'[0-9-]+', no)
                     else 'https://map.kakao.com/?q=' + quote(no + ' 버스'),
        },
    }
    if '(단)' in no and not it['last']:
        it['note'] = ('%s번의 단축 운행 노선입니다. 전체 구간이 아니라 일부 구간만 다니며, '
                      '시각은 BIS나 지도 앱에서 확인하세요.' % no.split('(')[0])
    o = old_by_no.get(no)
    if o:
        if o.get('note'):
            it['note'] = o['note']
        if o.get('reverse'):
            it['reverse'] = o['reverse']
        if o.get('fare'):
            it['fare'] = o['fare']
    items.append(it)

# 청주콜버스 (기존 항목 유지)
call = old_by_no['콜버스']
call = dict(call)
call['group'] = 'call'
items.append(call)

order = {'express': 0, 'metro': 1, 'trunk': 2, 'branch': 3, 'circle': 4, 'call': 5}


def sort_key(it):
    no = it['no']
    m = re.match(r'([A-Z]?)(\d+)', no)
    alpha = m.group(1) if m else 'Z'
    num = int(m.group(2)) if m else 9999
    sub = re.search(r'-(\d+)', no)
    suff = int(sub.group(1)) if sub else 0
    variant = 1 if '(' in no else 0
    return (order[it['group']], alpha, num, suff, variant, no)


items.sort(key=sort_key)

counts = Counter(it['group'] for it in items)

out = {
    'updated': '2026-12-05',
    'totalRoutes': len(items),
    'source': ('국토교통부 대중교통정보(TAGO) 기반 공개 노선 데이터로 2026-12-05에 확인했습니다. '
               '청주시 시내버스 118개 노선(급행·광역·간선·지선·순환)과 청주콜버스(수요응답형)를 실었고, '
               '첫차·막차는 기점 출발 기준이라 중간 정류장은 더 늦으며 배차 간격은 평균값입니다. '
               '노선 개편·계절 시간표에 따라 달라질 수 있으니 실시간 도착은 BIS나 지도 앱에서 확인하세요.'),
    'callPhone': old['callPhone'],
    'callPhoneNote': old['callPhoneNote'],
    'quickLinks': old['quickLinks'],
    'groups': [
        {'key': 'express', 'label': '급행·공항', 'emoji': '✈️',
         'desc': '청주공항·KTX오송역과 도심을 잇는 급행 노선'},
        {'key': 'metro', 'label': '광역(세종·대전)', 'emoji': '🚄',
         'desc': '오송역·청주공항과 세종·대전을 잇는 광역·광역급행 노선'},
        {'key': 'trunk', 'label': '간선', 'emoji': '🚌',
         'desc': '도심 주요 축을 따라 읍·면까지 이어지는 간선 노선'},
        {'key': 'branch', 'label': '지선·읍면', 'emoji': '🌾',
         'desc': '읍·면 소재지와 외곽 마을로 들어가는 지선 노선'},
        {'key': 'circle', 'label': '순환', 'emoji': '🔄',
         'desc': '도심과 외곽을 크게 도는 순환 노선'},
        {'key': 'call', 'label': '콜버스', 'emoji': '📞',
         'desc': '부르면 오는 수요응답형(DRT) 버스'},
    ],
    'items': items,
    'tips': [
        '첫차·막차는 기점 출발 시각입니다. 중간 정류장에서는 5~20분 더 늦게 지나갑니다.',
        '배차 간격은 평균값이라 시간대에 따라 크게 벌어집니다. 막차 직전에는 한 대 놓치면 택시를 불러야 합니다.',
        '노선이 100개가 넘으니 위 검색창에 번호(예: 747)나 동네 이름(예: 오창, 문의)을 넣으면 바로 찾을 수 있습니다.',
        '청주콜버스는 남일면을 빼고 모든 읍·면에서 운행합니다. 마지막 호출은 21:30입니다.',
        '실시간 도착은 청주시 BIS(dcbis.go.kr)나 카카오맵·네이버지도에서 노선번호로 확인하세요.',
    ],
}

json.dump(out, open(os.path.join(ROOT, 'data', 'bus.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('items', len(items), dict(counts))
print('missing times', [it['no'] for it in items if not it['first'] or not it['last']])
for probe in ('105', '747', '831', '311', '407', 'A3', 'B3(세종)'):
    it = next((x for x in items if x['no'] == probe), None)
    if it:
        print(probe, it['from'], '→', it['to'], it['first'], it['last'], it['interval'])
        print('   via:', ' / '.join(it['via']))
