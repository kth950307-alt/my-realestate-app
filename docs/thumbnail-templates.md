# 썸네일 4종 템플릿 기준 (2026-12-19 개편)

뉴스·청약 글 썸네일이 **전부 같은 아파트 사진 + 상단 흰 글씨 + 가운데 검정 박스 노란 글씨**로
보이던 문제를 없애기 위한 기준이다. 생성기는 `scripts/thumbgen.py`, 검사기는
`scripts/thumb_guard.py`, 배정·이력은 `posts/thumb_registry.json` 에 있다.

## 1. 네 가지 템플릿

| 번호 | 이름 | 생김새 | 쓰는 글 |
|---|---|---|---|
| ① `map` | 지도·구역·노선 그래픽형 | 밝은 물색 배경 + 행정구역 실루엣, 대상 지역만 진한 색, 핀·라벨, 흰 정보 카드 | 지역·철도·단지 위치·구역 규제 |
| ② `magazine` | 매거진 화이트/그린 카드형 | 흰 바탕 + 굵은 검정/초록 타이포, 숫자 카드 3개(또는 큰 숫자 하나), 어두운 오버레이 없음 | 제도·법안·교육·청약 요약 |
| ③ `split` | 좌우·상하 분할형 | 사진 영역과 단색 컬러 패널을 분리, 패널에 흰 제목 + 포인트 색 큰 숫자 | 사진이 있는 단지·시설·정책 |
| ④ `chart` | 데이터·차트형 | 흰 카드 안에 막대·꺾은선·타임라인·단계 그래프, 수치 라벨 | 금리·시세·공급·재초환·공시가격 |

색은 글마다 다르게 간다(ocean·navy·forest·mint·lime·coral·red·slate·violet·amber·teal).
같은 템플릿이라도 **레이아웃 변형**(magazine: `cards`/`big`/`list`, split: `right`/`left`/`top`/`bottom`,
chart: `bars`/`line_down`/`cross`/`timeline`/`steps`)을 바꿔 서로 닮지 않게 한다.

## 2. 규칙

1. **기본(fallback) 아파트 사진 금지** — `downloads/apt-bg-day.png`, `thumb-bg.png`,
   `thumb-tenanted-apt.png`, `assets/magazine-bg/01-apt-day.jpg` 는 어떤 글에도 쓰지 않는다.
2. **배경 재사용 금지** — 같은 배경 파일·같은 그림을 앞뒤 10편 안에서 다시 쓰지 않는다.
3. **템플릿 연속 금지** — 목록에 이웃한 두 글이 같은 템플릿이면 안 된다.
4. **작은 썸네일 가독성** — 900×900, 제목은 2줄 이내, 숫자는 한눈에. 본문 설명은 넣지 않는다.
5. 우하단 `© 우리부동산 김소장` 워터마크는 유지한다.

## 3. 쓰는 법

```bash
# 배정 확인
python3 scripts/thumbgen.py --list

# 전부 다시 만들기 / 한 편만
python3 scripts/thumbgen.py --all
python3 scripts/thumbgen.py --post 2026-12-18-geomdan-seohae-grandble

# 템플릿 대표 4장만 (sample_map / sample_magazine / sample_split / sample_photo_chart)
python3 scripts/thumbgen.py --samples /tmp/samples

# 새 글을 배정에 추가한 뒤: 기록 갱신 → 중복 검사
python3 scripts/thumb_guard.py --build
python3 scripts/thumb_guard.py          # 문제 있으면 exit 1
```

`validate_posts.py` 가 같은 검사를 함께 돌린다(썸네일 중복·연속 배치 FAIL).

## 4. 새 글 썸네일 추가 절차

1. `scripts/thumbgen.py` 의 `SPECS` 에 `sp(...)` 한 줄을 **발행 순서 자리에** 넣는다.
   - `template`, `palette`, `kicker`, `badge`, `head`(2줄, `{강조}` 표시), `stats`/`chart`/`map`.
   - 사진을 쓰는 `split` 은 `bg=dict(id="photo:...", path="assets/thumb-bg/....jpg")`.
2. `python3 scripts/thumbgen.py --post <slug>` 로 생성.
3. `python3 scripts/thumbgen.py --list` 로 앞뒤 템플릿이 겹치지 않는지 확인하고,
   필요하면 `palette`·`variant` 를 바꾼다(생성 전 `validate_specs()` 가 막는다).
4. `python3 scripts/thumb_guard.py --build && python3 scripts/thumb_guard.py`.
5. `posts/index.json` 의 이미지 첫 항목을 `posts/<slug>/thumb.png` 로 두고
   `thumb_template`, `thumb_bg` 를 채운다.

## 5. 배경 사진 보관

사진 배경은 저장소 `assets/thumb-bg/` 에 둔다(현재 office-interior·street-shops·river-skyline·
cleanroom·vacant-land·apt-dusk). 새 사진을 쓰면 여기에 넣고 `id` 를 새로 붙인다.
