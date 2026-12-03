# 통키의 청주 톡톡

충북 청주 생활정보(식당·카페·술집·병의원·약국·마트·시장·아이랑 나들이)와 청주 버스 첫차·막차,
오늘의 쿠팡 파트너스 특가를 한 화면에 모은 정적 웹앱입니다. 빌드 도구 없이 HTML/CSS/JS와 JSON 데이터만으로 동작합니다.

- 주소: https://cheongju-pick.github.io/
- 권역: 상당구 · 서원구 · 흥덕구 · 청원구 (오송읍·오창읍 등 읍·면 포함)
- **병의원·약국**: 카카오맵 장소 상세로 확인한 병의원 1198곳·약국 438곳. 진료과·동·주말진료·야간진료·응급실·공휴일약국 태그를 붙입니다.
- 핵심 화면: **지금 문 연 가게** — KST 기준으로 실제 영업시간을 판정합니다. 자정을 넘겨 여는 술집·야식집
  (`19:00~04:00`)은 어제 시작된 영업으로 이어서 계산하고, 24시간 매장은 `always: true`로 표시합니다.
- **아이랑·나들이**: `outing.json`(청주 11곳 + 전국 72곳)을 도/권역 필터(전체·청주·충북·대전·충남·경기·서울·강원·전라·경상·제주)로 봅니다.
- **버스정보**: `bus.json` — 급행(747·502·105)·도심순환(831·832·841·842)·오창외곽(711·717·50-1·50-2)·읍면 콜버스의
  첫차·막차·배차와 BIS/카카오맵 실시간 조회 링크. 정적 데이터라 조회에 티켓을 쓰지 않습니다.
- **오늘의 특가**: 카테고리(생필품·식품·육아·키즈·생활가전) 필터와 정렬(추천·할인율·낮은가격)을 지원합니다.
- **청약·분양**: `news.json`의 `kind`(`cheongyak`·`lease`·`upcoming`) 항목을 `소식·혜택` 탭의 **🏢 청약·분양** 필터로 모아 봅니다.
  각 항목에 배지([청약 발표·계약]·[공공임대]·[분양 예정]), 위치(구·동), 공급 규모·일정, 청약홈·LH 청약플러스·청주시 공고 링크를 답니다.
  청약 필터에서는 발표·계약일이 가까운 순으로 정렬합니다.

## 폴더

```
index.html            화면 전체 (앱 셸, 시트, 설치 안내 모달)
css/style.css         디자인 토큰과 전체 스타일
js/app.js             라우팅·필터·검색·영업상태·거리계산·버스·특가 필터
data/places.json      청주 생활정보 2794곳 (지역·좌표·전화·요일별 영업시간)
data/outing.json      아이랑·나들이 83곳 (청주 + 전국, province 필드로 필터)
data/bus.json         청주 버스 12개 노선 + 실시간 조회 링크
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

원본 수집 캐시(`data/raw*`, `data/*-cache/`, `data/medical/`)는 저장소에 올리지 않습니다.

## 배포

`main` 브랜치에 푸시하면 GitHub Pages(`cheongju-pick/cheongju-pick.github.io`)가 그대로 서빙합니다.
