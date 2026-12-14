# 통키의 청주 톡톡

충북 청주 생활정보(식당·카페·술집·병의원·약국·마트·시장·생활·행정 공공기관·아이랑 나들이)와 청주 버스 첫차·막차,
오늘의 쿠팡 파트너스 특가를 한 화면에 모은 정적 웹앱입니다. 빌드 도구 없이 HTML/CSS/JS와 JSON 데이터만으로 동작합니다.

- 주소: https://cheongju-pick.github.io/
- 권역: 상당구 · 서원구 · 흥덕구 · 청원구 (오송읍·오창읍 등 읍·면 포함)
- **식당·맛집 6,839곳 · 술집·야식 498곳**: 카카오맵 검색·장소 상세로 청주 전지역(구·동·읍면)을 훑어 실제 영업 중인 가게를 모았습니다.
  한식·고기·국밥·중식·일식·양식·분식·치킨·회·족발·피자·아시안부터 호프·이자카야·포차·와인바·칵테일바·야식까지,
  동·음식종류·24시간·심야·주말영업 태그와 요일별 영업시간(브레이크타임 포함)·전화·카카오 별점을 붙였습니다.
- **병의원·약국**: 카카오맵 장소 상세로 확인한 병의원 1198곳·약국 438곳. 진료과·동·주말진료·야간진료·응급실·공휴일약국 태그를 붙입니다.
- 핵심 화면: **지금 문 연 가게** — KST 기준으로 실제 영업시간을 판정합니다. 자정을 넘겨 여는 술집·야식집
  (`19:00~04:00`)은 어제 시작된 영업으로 이어서 계산하고, 24시간 매장은 `always: true`로 표시합니다.
- **생활·행정(공공기관) 123곳**: 청주시청·4개 구청, 읍·면·동 행정복지센터 43곳, 경찰서 3곳과 지구대·파출소 24곳, 소방서 2곳과 119안전센터 14곳,
  세무서·고용복지+센터·교육지원청·병무청, 시립도서관 16개관과 충북도교육도서관, 국민연금·건강보험 지사, 청주지방법원·등기과·청주지방공소청까지 담았습니다.
  기관마다 대표전화와 도로명 주소, 요일별 운영시간, 한 줄 업무 설명(예: `전입신고 · 등·초본 발급 · 복지 상담`)을 답니다.
  주소·전화는 2026-12-04 청주시 누리집 읍면동 현황표와 경찰서·소방서·시립도서관 공식 안내, 카카오맵 장소 상세로 확인했습니다.
- **아이랑·나들이**: `outing.json` 509곳(청주 23곳 + 전국 486곳)을 시·도 필터(전체·청주·서울·경기·인천·충북·충남·대전·세종·강원·전북·전남·광주·경북·대구·경남·부산·울산·제주)로 봅니다.
  어린이박물관·과학관·동물원·식물원·아쿠아리움·테마파크·키즈파크·수목원·자연휴양림·목장·체험농장·케이블카·전망대·해수욕장까지 17개 시·도에서 15~49곳씩 담았고, 운영시간·전화·카카오 별점·영업상태를 카카오맵 장소 상세로 확인했습니다.
- **버스정보**: `bus.json` — 급행(747·502·105)·도심순환(831·832·841·842)·오창외곽(711·717·50-1·50-2)·읍면 콜버스의
  첫차·막차·배차와 BIS/카카오맵 실시간 조회 링크. 정적 데이터라 조회에 티켓을 쓰지 않습니다.
  읍면 콜버스는 **☎ 1533-5785** 콜센터 번호를 카드와 안내 배너에 보여 주고, 누르면 바로 걸리는 전화 버튼(`tel:`)을 답니다.
- **전국 축제·행사**: `festivals.json` — 2026년 12월 ~ 2027년 2월에 열리는 전국 축제·행사 134건을 권역(충북·청주/수도권/강원/충청/전라/경상·제주)과
  `지금 진행 중` 필터로 봅니다. 각 카드에 기간·장소·요금·설명·공식 안내 링크와 카카오맵·네이버지도 길찾기를 답니다.
- **오늘의 특가**: 카테고리(생필품·식품·육아·키즈·생활가전) 필터와 정렬(추천·할인율·낮은가격)을 지원합니다.
- **청약·분양**: `news.json`의 `kind`(`cheongyak`·`lease`·`upcoming`) 항목을 `소식·혜택` 탭의 **🏢 청약·분양** 필터로 모아 봅니다.
  각 항목에 배지([청약 발표·계약]·[공공임대]·[분양 예정]), 위치(구·동), 공급 규모·일정, 청약홈·LH 청약플러스·청주시 공고 링크를 답니다.
  청약 필터에서는 발표·계약일이 가까운 순으로 정렬합니다.

## 폴더

```
index.html            화면 전체 (앱 셸, 시트, 설치 안내 모달)
css/style.css         디자인 토큰과 전체 스타일
js/app.js             라우팅·필터·검색·영업상태·거리계산·버스·특가 필터
data/places.json      청주 생활정보 9834곳 (지역·좌표·전화·요일별 영업시간, 생활·행정 123곳 포함)
data/outing.json      아이랑·나들이 509곳 (17개 시·도 + 청주, province 필드로 필터)
data/bus.json         청주 버스 12개 노선 + 콜버스 전화(1533-5785) · 실시간 조회 링크
data/festivals.json   2026년 12월~2027년 2월 전국 축제·행사 134건 (권역·기간·요금·링크)
data/deals.json       쿠팡 파트너스 특가 31건 (카테고리 포함)
data/news.json        청주 소식·행사·혜택 + 청약·분양 일정(kind 필드)
data/meta.json        사이트 메타 정보
scripts/check_site.py 정적 검사 (데이터 형식·중복 id·필수 파일·링크)
```

## 데이터 갱신

```bash
python3 scripts/check_site.py   # 검사
```

병의원·약국은 카카오맵 검색·장소 상세(panel3)로 모아 `scripts/medical_build.py --write` 로 병합합니다.

```bash
python3 scripts/medical_collect.py   # 구·동·읍면 × 진료과 후보 수집 (data/medical/candidates.json)
python3 scripts/medical_panel.py     # 장소 상세(주소·좌표·전화·요일별 영업시간·상태) 수집
python3 scripts/medical_build.py --write   # 중복 제거 후 places.json 병합
```

아이랑·나들이는 시·도·지역 키워드로 후보를 모은 뒤 카카오맵 장소 상세로 검증해 `outing.json` 에 병합합니다.

```bash
python3 scripts/outing_expand.py collect   # 시·도·지역 × 키워드 검색 (data/outing/pool.json)
python3 scripts/outing_expand.py select    # 시·도별 유형 쿼터로 선별 (data/outing/selected.json)
python3 scripts/outing_expand.py enrich    # 장소 상세: 주소·좌표·전화·운영시간·별점·영업상태
python3 scripts/outing_expand.py apply     # 중복 제거 후 outing.json 병합
```

식당·맛집·술집은 시 전체 음식 키워드와 동·읍면 질의로 후보를 모은 뒤 같은 방식으로 병합합니다.

```bash
python3 scripts/food_collect.py      # 시 전체 업종 키워드 + 동·읍면 × 맛집·식당·술집·야식 (data/food/candidates.json)
python3 scripts/food_panel.py        # 장소 상세(주소·좌표·전화·요일별 영업시간·상태) 수집
python3 scripts/food_build.py --write  # food/bar 분류·중복 제거 후 places.json 병합
```

원본 수집 캐시(`data/raw*`, `data/*-cache/`, `data/medical/`, `data/food/`, `data/life/maps/`, `data/life/panel/`)는 저장소에 올리지 않습니다.

생활·행정(공공기관)은 `data/life/spec.json` 에 기관 목록(주소·전화·업무 설명)을 두고 카카오맵 장소 상세로 운영시간을 받아 병합합니다.

```bash
python3 scripts/life_spec.py     # 기관 목록 작성 (data/life/spec.json)
python3 scripts/life_maps.py     # maps places 로 주소·전화·좌표·운영시간 확인 (data/life/maps/)
python3 scripts/life_collect.py enrich   # 카카오 장소 상세(운영시간) 수집 (data/life/panel/)
python3 scripts/life_build.py --write    # places.json 병합
```

## 배포

`main` 브랜치에 푸시하면 GitHub Pages(`cheongju-pick/cheongju-pick.github.io`)가 그대로 서빙합니다.

## 방문자 카운터

지곡픽과 같이 무료 Abacus(`abacus.jasoncameron.dev`)로 셉니다. `index.html` 맨 끝 스크립트가
백그라운드로만 요청하고, 실패해도 무시하므로 화면·속도에는 영향이 없습니다.

| 키 | 뜻 |
| --- | --- |
| `total-views` | 누적 조회수 |
| `daily-YYYY-MM-DD` | 일일 조회수 (한국 시간) |
| `unique-visitors` | 누적 순방문자 (브라우저별 1회) |
| `unique-YYYY-MM-DD` | 일일 순방문자 |
| `tab-<탭>-total`, `tab-<탭>-daily-YYYY-MM-DD` | 탭별 조회 (home·deals·life·bus·gas·news·festivals·benefits) |
| `coupang-click-*`, `deal-buy-*`, `deal-card-click-*` | 쿠팡 특가 링크·카드 클릭 |

```bash
curl https://abacus.jasoncameron.dev/get/cheongju-pick.github.io/total-views
curl https://abacus.jasoncameron.dev/get/cheongju-pick.github.io/daily-$(date +%Y-%m-%d)
```

주소에 `?notrack` 을 붙이면 집계하지 않습니다.
