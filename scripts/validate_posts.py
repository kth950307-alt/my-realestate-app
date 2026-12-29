#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🛡️ 원고·이미지함 자동 검수 게이트
----------------------------------
`posts/index.json`과 각 원고의 `body.txt`·이미지 파일을 검사해
원고별 PASS / WARN / FAIL 리포트를 출력합니다.

사용법 (저장소 루트에서):
    python3 scripts/validate_posts.py            # 리포트만 출력 (exit 0)
    python3 scripts/validate_posts.py --strict   # FAIL이 있으면 exit 1
    python3 scripts/validate_posts.py --json     # JSON 결과 출력
    python3 scripts/validate_posts.py --post 2026-12-16-lh-incheon-4t
    python3 scripts/validate_posts.py --block-dup  # 기발행 중복 의심이 있으면 exit 1 (차단 모드)
    python3 scripts/validate_posts.py --no-dup     # 기발행 중복 대조 생략

검수 기준 (woori-ai-office.html 의 클라이언트 검수 배지와 동일 규칙):
  [공통]
    - body.txt 존재·비어 있지 않음
    - 본문 내 이미지 자리 표시 금지: (이미지 1), (사진 1), (요약 사진), [사진 1] 등
      ※ 맛집 원고의 `[사진 1 - 설명] 파일명` 줄은 사진 배치 양식이므로 허용
    - `body.txt` 평문에 `**` 별표 기호 노출 금지 (FAIL — 소제목은 별표 없이 쓰면 원고함이 굵게 처리)
    - 긴 줄표·대시 금지 (2026-12-22 추가 · NO-DASH-RULE-20261222): `—`(U+2014),
      `–`(U+2013), `―`(U+2015), 문장 구분용 단독 `ㅡ`(U+3161) 가 본문·제목·대안 제목·
      priority_reason 에 있으면 FAIL
      ※ 숫자 범위 하이픈(2026-12-22, 1~8), 물결(~), URL·파일명·코드 식별자의 하이픈은 허용
    - 해시태그(#...) 최대 5개 (2026-12-23 HASHTAG-MAX5 — 초과 시 WARN · 기존 글은 발행 유지)
    - 총평/마무리 문단 존재
    - index.json 에 등록된 이미지 파일이 실제 경로에 존재
  [뉴스·청약]
    - 글자수 2,800~4,200자 (woori-ai-office.html countChars 기준 근사)
    - `핵심 요약` 포함
    - 이미지 10장
    - `[사진 N - ...]` 형태의 사진 자리 표시 줄 금지
  [맛집·일상]
    - 이미지 보통 10~40장 (체험단 기준 40장 · 벗어나면 WARN)
    - 본문 비어 있지 않음 · 자리 표시 금지 (공통)
  [카테고리 분리 가드] (2026-12-21 추가)
    - 일상·맛집·체험단 글에 분수형 소제목(`1/8` 등 숫자/숫자), 번호형 소제목(`1.`),
      뉴스식 `핵심 요약` 도입부, AI 말투(`더군요`·`만석`·`웨이팅이 많다` 등),
      올드한 홈쇼핑·전단지식 감탄사(`입맛을 확 돋워`·`끝내줍니다`·`정말 맛있습니다`·
      `환상적`·`예술입니다`·`말이 필요 없`·`군침이`·`엄지척`·`일품`·`황홀`·`무조건 가야` 등),
      느낌표 남발(4개 이상), 이모지 없는 소제목, 국기 이모지가 있으면 FAIL
    - 부동산 뉴스·청약·정책 글에 분수형 소제목(`1/8` 등)이 있으면 FAIL (`1.` 번호형만 허용)
  [썸네일] (2026-12-19 추가)
    - index.json 이 가리키는 썸네일 파일이 있는가 (FAIL)
    - 다른 글과 파일 해시·지각 해시가 같은 썸네일이 있는가 (FAIL)
    - 최근 10편과 같은 배경 사진을 다시 썼는가 (FAIL)
    - 앞 글과 같은 썸네일 템플릿인가 (FAIL)
    ※ 판정은 scripts/thumb_guard.py 가 한다.
  [기발행 중복] (2026-12-21 추가 — 🛡️ DUP-GUARD)
    - 네이버 블로그 기발행 제목 목록(posts/published_blog_titles.json)과
      제목·부제·대안 제목이 겹치면 WARN + `[DUP]` 표시 (FAIL 아님 → --strict 유지)
    - `--block-dup` 옵션을 주면 중복 의심이 하나라도 있을 때 exit 1 로 차단
    - 판정은 scripts/dup_guard.py 가 한다. (원고함 화면에서 발행 완료로 표시된
      글은 브라우저가 제외해 보여 준다 — CLI 는 index.json 전체를 대조한다.)
  [가독성 문단] (2026-12-28 추가 · READABILITY-PARAGRAPH-20261228)
    - 일반 본문 한 문단(빈 줄로 구분되는 블록)이 4문장 이상이면 FAIL
      → 2~3문장(권장 2문장)씩 나누고 문단 사이에 빈 줄 1개(\n\n)를 넣는다.
    - 제외: 📍 매장 정보 묶음 줄·리스트(- • ✔ ※ ① 등)·10. 매물 요약 4줄(위치:금액:스펙:참고:)·
      표·해시태그·[사진: ...]/[영상: ...] 태그·소제목·장면 캡션(▲)·연락처 줄
    - 문장 경계: `.` `?` `!` 뒤 공백. 숫자 소수점·날짜(2024. 12. 4. / 1. 26.)·
      번호 소제목(1. )·괄호 내부·큰따옴표 안쪽 마침표는 경계로 보지 않는다.
  [공장·매물]
    - `작업홀` 금칙어 금지 (FAIL)
    - `부가세 별도` 언급 (없으면 WARN)
    - 위반건축물 `해당없음` 언급 (없으면 WARN, `확인중` 은 FAIL)
    - 화장실/욕실 언급 (없으면 WARN)
    - 상세 지번·도로명 주소·금지 업체명 노출 금지 (FAIL · 2026-12-23 ADDR-GUARD-20261223)
      대상: 본문·제목·대안 제목·slug. `인천 서해구 경서동`·`인천서부일반산업단지`까지만 남기고
      상세 주소는 `상세 주소는 문의 시 안내`로 쓴다. `차로 8분`·`도보로 45분`·`1층 86평`·
      `2,494만`·`2026-12-23`·`4,788m` 같은 숫자는 오탐하지 않는다.

종료 코드:
  0  정상 (기본) / --strict 에서 FAIL 없음
  1  --strict 에서 FAIL 존재
  2  index.json 없음·깨짐 등 치명적 오류
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 규칙 상수 (woori-ai-office.html 의 GATE_* 상수와 맞춘다)
# ---------------------------------------------------------------------------

# 괄호형 이미지 자리 표시: (이미지 1), (사진 1), (요약 사진), [사진 1], [이미지 1]
# ※ `[사진 1 - 설명] 파일명` (맛집 사진 배치 양식) 은 숫자 뒤에 `]` 대신 `-` 가 오므로 해당 없음
PLACEHOLDER_RE = re.compile(
    r"[\(\（]\s*(?:이미지|사진|영상|요약\s*사진|요약\s*이미지)\s*\d*\s*[\)\）]"
    r"|\[\s*(?:이미지|사진|영상|요약\s*사진|요약\s*이미지)\s*\d*\s*\]"
    r"|<\s*(?:이미지|사진|영상)\s*\d*\s*>"
    r"|\[\s*이미지\s*\d+\s*/\s*\d+[^\]]*\]"
)

# 뉴스·청약 본문에서 금지하는 `[사진 N - ...]` 줄 (맛집 양식의 사진 라벨)
NEWS_BRACKET_PHOTO_RE = re.compile(r"^\s*\[(?:사진|이미지|영상)\s*\d+[^\]]*\].*$", re.M)

# ---- 카테고리 분리 가드 (2026-12-21: 일상·맛집 vs 부동산 뉴스 양식 혼입 차단) ----
# 분수형 소제목: `1/8`, `📌 2/8 제목`, `**3/8**` 처럼 줄머리(이모지·기호 허용)에 오는 \d+/\d+.
# 본문 속 날짜(`12/23`)·비율(`2/3`)은 줄머리가 아니면 걸리지 않는다.
FRACTION_HEADING_RE = re.compile(
    r"(?m)^[ \t]*(?:[^\w\s가-힣]+[ \t]*)?\d+[ \t]*/[ \t]*\d+[ \t]*(?:[.)])?[ \t]+\S"
    r"|^[ \t]*(?:[^\w\s가-힣]+[ \t]*)?\d+[ \t]*/[ \t]*\d+[ \t]*$"
)
# 번호형 소제목: `1. 제목`, `**1. 제목**` (뉴스·공장은 허용, 일상·맛집은 금지)
NUMBER_HEADING_RE = re.compile(
    r"(?m)^[ \t]*(?:[^\w\s가-힣]+[ \t]*)?\d+\.(?:\*\*)?[ \t]+\S"
)
# 일상·맛집에 들어가면 안 되는 부동산 뉴스 도입부
FOOD_NEWS_CORE_RE = re.compile(r"핵심\s*요약")
# 일상·맛집 금지 표현 (AI 말투·상투 과장·조사 보고 말투)
FOOD_AI_CLICHE_RE = re.compile(
    r"더군요|만석|웨이팅이\s*(?:많|꽤)|(?:식욕|입맛)을\s*돋|지나치기\s*어려운|대조해\s*정리|대조하여\s*정리"
)
# 일상·맛집 금지 표현 (AI 말투·상투 과장·조사 보고 말투)
FOOD_AI_CLICHE_RE = re.compile(
    r"더군요|만석|웨이팅이\s*(?:많|꽤)|지나치기\s*어려운|대조해\s*정리|대조하여\s*정리"
)
# 올드한 홈쇼핑·전단지식 감탄사 (2026-12-21 대표님 지시 — 맛집·일상 올드 말투 금지)
FOOD_OLD_CLICHE_RE = re.compile(
    r"입맛을\s*확\s*돋|입맛을\s*돋|식욕을\s*돋"
    r"|끝내줍|끝내줘|끝내준|끝내주"
    r"|정말\s*맛있|진짜\s*맛있"
    r"|환상적|예술입니다|예술이|말이\s*필요\s*없"
    r"|군침|엄지척|무조건\s*가야|꿀맛|최고의\s*맛|감탄|황홀|일품|입안에서|사르르"
)
FOOD_EXCLAIM_MAX = 3  # 맛집·일상 느낌표는 3개까지 허용, 4개 이상은 남발로 FAIL
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2190-\u21FF]")
# 국기 이모지(🇹🇭 등)는 네이버 에디터에서 `TH` 글자로 깨져 보여 금지
FLAG_EMOJI_RE = re.compile("[\U0001F1E6-\U0001F1FF]{2}")

# ---- 긴 줄표·대시 금지 (2026-12-22 추가 · NO-DASH-RULE-20261222) ----
# 대표님 지시: "ㅡ 이런거 쓰지말라고 다 해줘. AI 티 나니까"
# — (U+2014) · – (U+2013) · ― (U+2015) 와 문장 구분용 단독 ㅡ (U+3161) 를 금지.
# 숫자 범위 하이픈(-), 물결(~), URL·파일명·코드 식별자의 하이픈은 해당 없음.
LONG_DASH_RE = re.compile(r"[\u2014\u2013\u2015]")
STANDALONE_EU_RE = re.compile(r"(?<![가-힣A-Za-z0-9])ㅡ+(?![가-힣A-Za-z0-9])")

HASHTAG_RE = re.compile(r"(?:^|\s)#([^\s#]+)")
TOTAL_REVIEW_RE = re.compile(r"총평|마무리|마치며|정리하며")
FACTORY_CLOSING_RE = re.compile(r"총평|문의|상담|매물\s*문의")

VAT_RE = re.compile(r"부가세\s*(?:는\s*)?별도|VAT\s*별도", re.I)
VIOLATION_OK_RE = re.compile(r"해당\s*없음")
VIOLATION_CHECKING_RE = re.compile(r"확인\s*중")
RESTROOM_RE = re.compile(r"화장실|욕실")

# ---- 공장·매물 상세 주소·업체명 노출 가드 (2026-12-23 추가 · ADDR-GUARD-20261223) ----
# 경서동 공장 3건 원고에 지번·도로명·업체명이 그대로 노출된 사고의 재발 방지.
# 공장·창고 매물 원고(본문·제목·대안 제목·slug)에 아래가 있으면 FAIL.
#   1) 지번: `○○동 123-45` 같은 동·리 뒤 \d+-\d+, 또는 주소/소재지/지번 문맥의 \d+-\d+
#   2) 도로명 주소: `○○로○○번길 6`, `○○로 43` 같은 도로명+번지
#      (`차로 8분`, `도보로 45분` 같은 거리·시간 표현과 방향 언급은 제외)
#   3) 금지 업체명·건물명 블랙리스트 (공개 소스에 단어를 그대로 적지 않고 코드포인트로 둔다)
#   4) slug 에 남은 지번 조각·업체명 로마자
# `1층 86평`, `2,494만`, `2026-12-23`, `북인천IC 8분`, `4,788m`, `010-2660-8276` 같은 숫자는 걸리지 않는다.
FACTORY_ADDR_CONTEXT_RE = re.compile(r"주소|소재지|지번|위치")
FACTORY_JIBUN_DONG_RE = re.compile(r"[가-힣]{1,6}(?:동|리)[ \t]*\d{1,4}-\d{1,4}(?![\d,])")
FACTORY_NUM_DASH_RE = re.compile(r"(?<![\d\-])\d{1,4}-\d{1,5}(?![\d\-])")
FACTORY_ROAD_ADDR_RE = re.compile(
    r"(?<![가-힣])([가-힣]{1,6}(?:로|길))[ \t]?(\d{1,5}(?:-\d{1,5})?)(?:번길)?(?:[ \t]?(\d{1,5}(?:-\d{1,5})?))?"
)
FACTORY_ROAD_NONADDR_RE = re.compile(
    r"^\s?(?:분|초|시간|km|m|평|원|만|억|층|호|대|개|톤|%|배|회|차|시|년|월|일)"
)
FACTORY_ROAD_NONROAD_WORDS = {"차로", "도보로", "으로", "대로", "진입로", "편도로", "왕복", "가로", "세로"}
# 도로명 뒤 숫자가 소수점·천단위 구분이면 주소가 아니다 (`가로 4.788m`, `세로 3.798m`)
FACTORY_NUMBER_DECIMAL_RE = re.compile(r"^[.,]\d")
# 번지가 없어도 항상 민감한 도로명 (이 매물이 있는 길)
# 문자열을 소스에 그대로 남기지 않고 유니코드 코드포인트로 둔다 (공개 저장소에 단어가 검색되지 않게).
FACTORY_ROAD_NAMES_ALWAYS = ["\uc6d0\uc804\ub85c"]
FACTORY_ADDR_BLACKLIST = ["\ub3c4\ub9bc\uc8fc\ucca0", "\ub3c4\ub9bc"]
FACTORY_SLUG_BLACKLIST = ["\x64\x6f\x72\x69\x6d", "\x77\x6f\x6e\x6a\x65\x6f\x6e\x72\x6f", "\x77\x6f\x6e\x6a\x65\x6f\x6e"]
FACTORY_ADDR_FIX_HINT = (
    "→ '인천 서해구 경서동'·'인천서부일반산업단지'까지만 두고 상세 주소는 '상세 주소는 문의 시 안내'로 교체"
)

NEWS_CHAR_MIN = 2800
NEWS_CHAR_MAX = 4200
NEWS_IMAGE_COUNT = 10
FOOD_IMAGE_MIN = 10
# 체험단 기준 40장 (2026-12-22 · 대표님 지시 "체험단 사진 40장 정도" · FOOD-PHOTOS-MAX-20261222: 드라이브 사진 최대한 반영)
FOOD_IMAGE_MAX = 40
HASHTAG_MAX = 5
# 해시태그 최대 5개 통일 (2026-12-23 · HASHTAG-MAX5) — 대표님 지시 "해시태그 최대 5개로 통일"
# 기존 발행 글은 15개 내외라 초과는 FAIL 이 아닌 WARN 으로 두어 기존 글을 깨지 않는다.
HASHTAG_NEW_RULE_DATE = "2026-12-23"

# ---- 작업실 안내 줄·studio.html 주소 금지 (2026-12-23 · STUDIO-LINK) ----
# 대표님 지시: "작업실에서 조회 블로그도구 밑에 주소는 다 지워줘 앞으로"
# `사장님 작업실에서 매물 조회와 블로그 도구를 바로 쓰실 수 있습니다.` + studio.html 링크 줄.
STUDIO_PROMO_RE = re.compile(r"사장님\s*작업실에서|매물\s*조회[와·]?\s*블로그\s*도구|studio\.html", re.I)

# ---- 공장·창고 `10. 문의` 확정 순서 (2026-12-23 · INQUIRY-ORDER) ----
# 10. 문의 → 매물 핵심 요약 → (명함 자리) → 인천공장전문 우리부동산 김소장 … → 해시태그(최대 5개)
FACTORY_INQUIRY_HEAD_RE = re.compile(r"(?m)^\s*(?:\*\*)?\s*10\s*[.)]\s*(?:매물\s*요약\s*(?:및\s*)?)?문의\s*(?:\*\*)?\s*$")
FACTORY_TAG_LINE_RE = re.compile(r"^#[^\s#]+(?:\s+#[^\s#]+)*$")

# ---- 문단 가독성 가드 (2026-12-28 추가 · READABILITY-PARAGRAPH-20261228) ----
# 일반 본문 한 문단이 4문장 이상이면 FAIL. 매장 정보·리스트·요약·표·해시태그·사진 태그·소제목 제외.
READABILITY_MAX_SENTENCES = 3
READABILITY_DATE_FULL_RE = re.compile(r"(?<![\d.])\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.")
READABILITY_DATE_MD_RE = re.compile(r"(?<![\d.])\d{1,2}\.\s*\d{1,2}\.")
READABILITY_NUM_HEAD_RE = re.compile(r"(?m)^[ \t]*\d+\.(?=\s)")
READABILITY_ABBREV_RE = re.compile(
    r"(?<![가-힣A-Za-z])(?:No|vs|etc|cf|pp|p|Fig|Mr|Mrs|Dr)\.$", re.I
)
READABILITY_BOUNDARY_RE = re.compile(r"[.!?][\"'\”\’\)\]\}」』】]*")
READABILITY_STORE_KEY_RE = re.compile(r"^[가-힣A-Za-z·/ ]{1,12}\s*:\s")
READABILITY_SUMMARY_KEY_RE = re.compile(r"^(?:위치|금액|스펙|참고)\s*:")
READABILITY_TAG_START_RE = re.compile(
    r"^\[(?:사진|영상|스폰서|네이버 지도|이미지|지도|표|도면|출처|자료|첨부)"
)
READABILITY_BULLET_RE = re.compile(r"^(?:[-•✔※·]\s?|[①-⑳]|\d{1,2}\.\s)")
READABILITY_TRAILING_EMOJI_RE = re.compile(
    r"[\s\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+$"
)

TYPE_LABEL = {
    "news": "뉴스·청약",
    "food": "맛집·일상",
    "factory": "공장·매물",
}

CHECK_ICON = {"pass": "✅", "warn": "⚠️", "fail": "❌"}


# ---------------------------------------------------------------------------
# 도우미
# ---------------------------------------------------------------------------

def count_chars(raw: str) -> int:
    """woori-ai-office.html `countChars()` 근사.

    JS 쪽은 WooriBlogFmt.format(raw,'pc').text 에서 줄바꿈을 지운 길이를 센다.
    여기서는 빈 줄 제거·줄 앞뒤 공백 제거·`**` 제거 후 줄바꿈을 지운 길이를 센다.
    (현재 원고 기준 실제 화면 숫자와 ±2자 이내)
    """
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    text = "\n".join(lines).replace("**", "")
    return len(text.replace("\n", ""))


def find_long_dashes(text: str) -> list[str]:
    """긴 줄표·대시(—, –, ―)와 문장 구분용 단독 ㅡ 를 찾아 목록으로 돌려준다."""
    return [m.group(0) for m in LONG_DASH_RE.finditer(text)] + [
        m.group(0) for m in STANDALONE_EU_RE.finditer(text)
    ]


def readability_sentence_bounds(text: str) -> list[int]:
    """가독성 가드용 문장 종료 위치 목록 (READABILITY-PARAGRAPH-20261228).

    `.` `?` `!` 뒤 공백을 경계로 보되 날짜(2024. 12. 4. / 1. 26.)·번호 소제목(1. )·
    괄호 내부·큰따옴표 안쪽 마침표·약어(No. vs. 등)는 경계로 보지 않는다.
    따옴표·괄호 닫힘(." ?" .)) 뒤 공백은 경계로 처리한다.
    """
    n = len(text)
    depth = [0] * (n + 1)
    qdepth = [0] * (n + 1)
    d = 0
    q = 0
    for i, ch in enumerate(text):
        depth[i] = d
        qdepth[i] = q
        if ch in "([{（【「『":
            d += 1
        elif ch in ")]}）】」』":
            d = max(0, d - 1)
        if ch == '"':
            q = 0 if q > 0 else 1
        elif ch == "“":
            q += 1
        elif ch == "”":
            q = max(0, q - 1)
    depth[n] = d
    qdepth[n] = q

    masked = [False] * n
    for rx in (READABILITY_DATE_FULL_RE, READABILITY_DATE_MD_RE):
        for m in rx.finditer(text):
            for k in range(m.start(), m.end()):
                if text[k] == ".":
                    masked[k] = True
    for m in READABILITY_NUM_HEAD_RE.finditer(text):
        masked[m.end() - 1] = True

    bounds: list[int] = []
    for m in READABILITY_BOUNDARY_RE.finditer(text):
        s, e = m.start(), m.end()
        if e >= n or not text[e].isspace():
            continue
        in_open_quote = qdepth[s] > 0 and text[e - 1] not in '"”’'
        if text[s] == ".":
            if masked[s] or depth[s] > 0 or in_open_quote or READABILITY_ABBREV_RE.search(text[: s + 1]):
                continue
        else:
            if depth[s] > 0 or in_open_quote:
                continue
        bounds.append(e)
    return bounds


def readability_sentence_spans(text: str) -> list[tuple[int, int]]:
    """문장별 (start, end) — 앞뒤 공백 제외."""
    bounds = readability_sentence_bounds(text)
    spans: list[tuple[int, int]] = []
    prev = 0
    for e in bounds:
        seg = text[prev:e]
        if seg.strip():
            st = prev + (len(seg) - len(seg.lstrip()))
            spans.append((st, e))
        prev = e
    tail = text[prev:]
    if tail.strip():
        st = prev + (len(tail) - len(tail.lstrip()))
        spans.append((st, prev + len(tail.rstrip())))
    return spans


def readability_count_sentences(text: str) -> int:
    return len(readability_sentence_spans(text))


def _readability_ends_sentence(text: str) -> bool:
    t = READABILITY_TRAILING_EMOJI_RE.sub("", text.rstrip())
    return t.endswith((".", "?", "!", '."', '?"', '!"', ".”", "?”", "!”", ".)", "?)", "!)"))


def readability_classify_block(block: str, in_store: bool) -> tuple[str, bool]:
    """블록 분류: body(일반 본문) / store / store_head / tag / hashtag / summary /
    list / caption / contact / heading / empty."""
    lines = [l.strip() for l in block.split("\n") if l.strip()]
    if not lines:
        return "empty", in_store
    if lines[0].startswith("📍 매장 정보"):
        return "store_head", True
    if in_store:
        if all(
            READABILITY_STORE_KEY_RE.match(l)
            or READABILITY_TAG_START_RE.match(l)
            or l.startswith("[네이버 지도")
            or l.startswith("http")
            for l in lines
        ):
            closed = any(l.startswith("[네이버 지도") for l in lines)
            return "store", (False if closed else True)
        in_store = False
    if all(l.startswith("[") for l in lines):
        return "tag", in_store
    if all(l.startswith("#") for l in lines):
        return "hashtag", in_store
    if all(READABILITY_SUMMARY_KEY_RE.match(l) for l in lines):
        return "summary", in_store
    if all(READABILITY_BULLET_RE.match(l) for l in lines):
        return "list", in_store
    if len(lines) == 1 and lines[0].startswith("▲"):
        return "caption", in_store
    if len(lines) == 1 and lines[0].startswith("인천공장전문"):
        return "contact", in_store
    text = block.strip("\n")
    if len(lines) == 1 and not readability_sentence_bounds(text) and not _readability_ends_sentence(text):
        return "heading", in_store
    return "body", in_store


def find_readability_issues(body: str) -> tuple[list[tuple[int, str, int]], int]:
    """일반 본문 문단 중 4문장 이상인 블록을 찾아 (목록, 일반 본문 최대 문장 수)를 돌려준다."""
    issues: list[tuple[int, str, int]] = []
    max_sent = 0
    in_store = False
    blocks = re.split(r"(\n\s*\n)", body)[::2]
    for bi, block in enumerate(blocks):
        kind, in_store = readability_classify_block(block, in_store)
        if kind != "body":
            continue
        text = block.strip("\n")
        k = readability_count_sentences(text)
        if k > max_sent:
            max_sent = k
        if k > READABILITY_MAX_SENTENCES:
            preview = re.sub(r"\s+", " ", text)[:32]
            issues.append((bi, preview, k))
    return issues, max_sent


def mask_dates_phones_urls(text: str) -> str:
    """주소 가드 오탐 방지: URL·전화번호·날짜(2026-12-23)를 빈칸으로 가린다."""
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"(?<!\d)(?:0\d{1,2}|1\d{3})-\d{3,4}-\d{4}(?!\d)", " ", text)
    text = re.sub(r"(?<!\d)\d{4}-\d{1,2}-\d{1,2}(?!\d)", " ", text)
    return text


def find_factory_address_hits(text: str) -> list[str]:
    """공장·창고 원고에서 지번·도로명 주소·금지 업체명 노출을 찾아 목록으로 돌려준다."""
    hits: list[str] = []

    def add(h: str) -> None:
        h = h.strip()
        if h and h not in hits:
            hits.append(h)

    for term in FACTORY_ADDR_BLACKLIST:
        if term in text:
            add(f"업체명 '{term}'")

    cleaned = mask_dates_phones_urls(text)

    # 1) 동·리 이름 뒤 지번 (예: ○○동 123-45)
    for m in FACTORY_JIBUN_DONG_RE.finditer(cleaned):
        add(m.group(0))

    # 1b) 주소·소재지·지번 문맥의 \d+-\d+
    for line in cleaned.splitlines():
        if not FACTORY_ADDR_CONTEXT_RE.search(line):
            continue
        for m in FACTORY_NUM_DASH_RE.finditer(line):
            frag = m.group(0)
            if frag not in hits:
                add(frag)

    # 2) 도로명 + 번지 (예: ○○로 45-8)
    for m in FACTORY_ROAD_ADDR_RE.finditer(cleaned):
        road = m.group(1)
        if road in FACTORY_ROAD_NONROAD_WORDS:
            continue
        tail = cleaned[m.end():]
        if FACTORY_ROAD_NONADDR_RE.match(tail) or FACTORY_NUMBER_DECIMAL_RE.match(tail):
            continue
        add(m.group(0))
    for road in FACTORY_ROAD_NAMES_ALWAYS:
        if road in cleaned:
            add(f"도로명 '{road}'")

    return hits


def find_factory_slug_hits(slug: str) -> list[str]:
    """공장 원고 slug 의 지번 조각(예: …-123-45-평수)·업체명 로마자 를 찾는다."""
    hits: list[str] = []
    rest = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", slug)
    for m in re.finditer(r"\d{1,4}-\d{1,5}", rest):
        hits.append(f"slug '{m.group(0)}'")
    low = slug.lower()
    for term in FACTORY_SLUG_BLACKLIST:
        if term in low:
            hits.append(f"slug '{term}'")
    return hits


def find_studio_promo_lines(body: str) -> list[str]:
    """작업실 안내 줄·studio.html 주소 줄을 찾는다."""
    return [ln.strip() for ln in body.splitlines() if ln.strip() and STUDIO_PROMO_RE.search(ln)]


def find_factory_inquiry_issues(body: str) -> list[str]:
    """공장·창고 `10. 문의` 블록이 확정 순서인지 점검한다.

    순서: 10. 문의 → 매물 핵심 요약 → (명함 자리) → 인천공장전문 … → 해시태그.
    """
    issues: list[str] = []
    m = None
    for mm in FACTORY_INQUIRY_HEAD_RE.finditer(body):
        m = mm
    if not m:
        return issues
    lines = body[m.end():].splitlines()
    sec: list[str] = []
    for ln in lines:
        if FACTORY_TAG_LINE_RE.match(ln.strip()):
            break
        sec.append(ln)
    sec_text = "\n".join(sec).strip()
    ci = sec_text.find("인천공장전문")
    if ci < 0:
        return issues
    before = sec_text[:ci]
    paras = [p.strip() for p in re.split(r"\n\s*\n", before) if p.strip()]
    if not paras:
        issues.append("`10. 문의` 바로 밑에 인천공장전문이 먼저 옴 → 매물 핵심 요약(…갖춘 매물…)을 먼저")
    contact_line = sec_text[ci:].splitlines()[0].strip() if sec_text[ci:] else ""
    if "032-576-2600" not in contact_line or "/" not in contact_line:
        issues.append("인천공장전문 연락처는 '인천공장전문 우리부동산 김소장 매매·임대·신축공장 분양 상담 032-576-2600 / 010-2660-8276' 한 줄로")
    return issues


def extract_hashtags(body: str) -> list[str]:
    """해시태그 목록 (URL 조각 `#clean` 등 제외, 중복 제거)."""
    tags: list[str] = []
    seen = set()
    for m in HASHTAG_RE.finditer(body):
        tag = m.group(1).rstrip(".,!?;:)）]")
        if not tag or tag.lower() == "clean":
            continue
        if tag not in seen:
            seen.add(tag)
            tags.append(tag)
    return tags


def find_food_subheadings(body: str) -> list[str]:
    """`[사진`·`[영상` 줄 바로 앞에 오는 짧은 제목 줄을 소제목으로 본다."""
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    subs: list[str] = []
    for i, ln in enumerate(lines[:-1]):
        if not lines[i + 1].startswith(("[사진", "[영상")):
            continue
        if ln.startswith(("[사진", "[영상", "[", "#", "http", "- ", "※", "·", "✔")):
            continue
        if len(ln) > 60 or ln.endswith((".", "?", "!")):
            continue
        if ":" in ln[:10]:
            continue
        subs.append(ln)
    return subs


def detect_type(post: dict, body: str) -> str:
    """글 유형 판별: category 우선, 없으면 본문·제목·slug 로 추정."""
    cat = str(post.get("category") or "").strip()
    if cat:
        # 2026-12-29 원고함 3분할 탭: 판례·중개실무 / 청약·공공임대 / 부동산 뉴스·정책
        # 판례·중개실무는 뉴스와 같은 검수 규칙(핵심 요약·2,800~4,200자·판례 이미지 기준)을 쓴다.
        # ※ '청약·공공임대'에 '임대'가 들어 있어 공장 판정보다 먼저 걸러야 한다.
        if any(k in cat for k in ("판례", "중개실무", "청약", "공공임대", "뉴스", "부동산", "정책")):
            return "news"
        if any(k in cat for k in ("공장", "매물", "창고", "임대", "매매")):
            return "factory"
        if any(k in cat for k in ("맛집", "체험단", "일상")):
            return "food"

    title_text = f"{post.get('slug', '')} {post.get('title', '')}"
    # 뉴스·청약의 가장 확실한 표식: '핵심 요약' 블록
    if "핵심 요약" in body:
        return "news"
    if any(k in title_text for k in ("공장", "창고")) and any(
        k in title_text for k in ("평", "층", "호", "임대", "매매", "보증금", "월세")
    ):
        return "factory"
    if "맛집" in title_text or "체험단" in title_text or "김소장 총평" in body:
        return "food"
    return "news"


class Report:
    """원고 1편에 대한 검수 결과."""

    def __init__(self, slug: str, title: str, ptype: str):
        self.slug = slug
        self.title = title
        self.ptype = ptype
        self.checks: list[tuple[str, str]] = []  # (level, message)

    def add(self, level: str, message: str) -> None:
        self.checks.append((level, message))

    @property
    def status(self) -> str:
        levels = {lvl for lvl, _ in self.checks}
        if "fail" in levels:
            return "fail"
        if "warn" in levels:
            return "warn"
        return "pass"

    def issues(self) -> list[str]:
        return [msg for lvl, msg in self.checks if lvl in ("warn", "fail")]


# ---------------------------------------------------------------------------
# 검수 로직
# ---------------------------------------------------------------------------

def validate_post(root: Path, post: dict) -> Report:
    slug = str(post.get("slug") or "(slug 없음)")
    title = str(post.get("title") or post.get("short_title") or "")

    # 본문 경로: index.json 의 body_url 우선, 없으면 posts/<slug>/body.txt
    body_rel = str(post.get("body_url") or f"posts/{slug}/body.txt")
    body_path = root / body_rel
    body = ""
    body_ok = body_path.is_file()
    if body_ok:
        try:
            body = body_path.read_text(encoding="utf-8")
        except Exception as exc:  # pragma: no cover
            body_ok = False
            body = ""
            body_err = str(exc)
        else:
            body_err = ""

    ptype = detect_type(post, body)
    rep = Report(slug, title, ptype)

    # ---- 공통: 본문 존재 -------------------------------------------------
    if not body_rel or not body_path.is_file():
        rep.add("fail", f"본문 파일 없음: {body_rel}")
    elif not body.strip():
        rep.add("fail", f"본문이 비어 있음: {body_rel}")
    else:
        rep.add("pass", f"본문 존재 ({len(body.strip()):,}자)")

    chars = count_chars(body) if body else 0

    # ---- 공통: 이미지 자리 표시 금지 --------------------------------------
    placeholders = PLACEHOLDER_RE.findall(body)
    if placeholders:
        uniq = []
        for p in placeholders:
            p_norm = re.sub(r"\s+", " ", p)
            if p_norm not in uniq:
                uniq.append(p_norm)
        sample = ", ".join(uniq[:5]) + (" …" if len(uniq) > 5 else "")
        rep.add("fail", f"이미지 자리 표시 {len(placeholders)}건: {sample}")
    else:
        rep.add("pass", "이미지 자리 표시 없음")

    if ptype == "news":
        bracket_lines = NEWS_BRACKET_PHOTO_RE.findall(body)
        if bracket_lines:
            sample = ", ".join(l.strip()[:30] for l in bracket_lines[:3])
            rep.add("fail", f"[사진 N] 자리 표시 줄 {len(bracket_lines)}건: {sample}")
        else:
            rep.add("pass", "[사진 N] 자리 표시 없음")

    # ---- 공통: `**` 별표 기호 평문 노출 금지 (2026-12-21) --------------------
    if "**" in body:
        rep.add("fail", "`**` 별표 기호가 body.txt 평문에 노출됨 → 별표 없이 소제목만 쓰면 원고함이 굵게 처리")
    else:
        rep.add("pass", "`**` 별표 기호 없음")

    # ---- 공통: 긴 줄표·대시 금지 (2026-12-22 · NO-DASH-RULE-20261222) -------
    meta_texts = [post.get("title"), post.get("short_title"), post.get("priority_reason")]
    if isinstance(post.get("alt_titles"), list):
        meta_texts.extend(post["alt_titles"])
    meta_text = "\n".join(str(t) for t in meta_texts if t)
    body_dashes = find_long_dashes(body)
    meta_dashes = find_long_dashes(meta_text)
    if body_dashes or meta_dashes:
        sample: list[str] = []
        for line in body.splitlines():
            if find_long_dashes(line):
                sample.append(line.strip()[:40])
            if len(sample) >= 3:
                break
        if not sample and meta_dashes:
            first = next((str(t) for t in meta_texts if t and find_long_dashes(str(t))), "")
            sample.append(first[:40])
        total_dash = len(body_dashes) + len(meta_dashes)
        sample_txt = ", ".join(sample) + (" …" if total_dash > len(sample) else "")
        rep.add(
            "fail",
            f"긴 줄표·대시 {len(body_dashes)}건(본문)·{len(meta_dashes)}건(제목) → "
            f"쉼표·콜론·마침표·괄호로 교체: {sample_txt}",
        )
    else:
        rep.add("pass", "긴 줄표·대시(—, –, ―, ㅡ) 없음")

    # ---- 카테고리 분리 가드 (2026-12-21) ----------------------------------
    frac_lines = FRACTION_HEADING_RE.findall(body)
    num_lines = NUMBER_HEADING_RE.findall(body)
    if ptype in ("food", "news"):
        if frac_lines:
            sample = ", ".join(l.strip()[:30] for l in frac_lines[:3])
            fix = "이모지 후킹 소제목" if ptype == "food" else "`1.` 번호형 소제목"
            rep.add("fail", f"분수형 소제목 {len(frac_lines)}건: {sample} → {fix}으로 교체")
        else:
            rep.add("pass", "분수형 소제목(1/8 등) 없음")

    if ptype == "food":
        if num_lines:
            sample = ", ".join(l.strip()[:30] for l in num_lines[:3])
            rep.add("fail", f"번호형 소제목 {len(num_lines)}건: {sample} → 이모지 후킹 소제목으로 교체")
        else:
            rep.add("pass", "번호형 소제목(1. 등) 없음")
        if FOOD_NEWS_CORE_RE.search(body):
            rep.add("fail", "부동산 뉴스식 `핵심 요약` 도입부가 들어 있음 → 일상·맛집 양식에서는 삭제")
        else:
            rep.add("pass", "뉴스식 `핵심 요약` 없음")
        cliche = FOOD_AI_CLICHE_RE.findall(body)
        if cliche:
            sample = ", ".join(dict.fromkeys(cliche))
            rep.add("fail", f"일상·맛집 금지 표현 {len(cliche)}건: {sample}")
        else:
            rep.add("pass", "AI 말투·상투 과장 표현 없음")
        old_cliche = FOOD_OLD_CLICHE_RE.findall(body)
        if old_cliche:
            sample = ", ".join(dict.fromkeys(old_cliche))
            rep.add(
                "fail",
                f"올드 감탄사·홈쇼핑식 과장 표현 {len(old_cliche)}건: {sample} → 담백한 구어체로 교체",
            )
        else:
            rep.add("pass", "올드 감탄사·홈쇼핑식 과장 표현 없음")
        bangs = body.count("!") + body.count("！")
        if bangs > FOOD_EXCLAIM_MAX:
            rep.add("fail", f"느낌표 남발 {bangs}개 (최대 {FOOD_EXCLAIM_MAX}개) → 담담하게 정리")
        else:
            rep.add("pass", f"느낌표 적정 ({bangs}개)")
        flags = FLAG_EMOJI_RE.findall(body)
        if flags:
            rep.add("fail", f"국기 이모지 {len(flags)}건({', '.join(flags[:3])}) → 에디터에서 글자로 깨져 보임, 일반 이모지로 교체")
        else:
            rep.add("pass", "국기 이모지 없음")
        subs = find_food_subheadings(body)
        no_emoji = [s for s in subs if not EMOJI_RE.search(s)]
        if no_emoji:
            sample = ", ".join(s[:25] for s in no_emoji[:3])
            rep.add("fail", f"이모지 없는 소제목 {len(no_emoji)}건: {sample}")
        else:
            rep.add("pass", f"소제목 {len(subs)}개 모두 이모지 포함")

    # ---- 공통: 해시태그 최대 5개 (2026-12-23 · HASHTAG-MAX5) ---------------
    # 2026-12-23 이후 신규 글부터 최대 5개. 그전 발행·등록 글은 기존 기준 유지(기존 글을 깨지 않는다).
    post_date = str(post.get("date") or "")
    hashtags = extract_hashtags(body)
    if post_date >= HASHTAG_NEW_RULE_DATE:
        if len(hashtags) == 0:
            rep.add("fail", "해시태그 없음 (최대 5개 · 최소 1개 필요)")
        elif len(hashtags) > HASHTAG_MAX:
            rep.add("warn", f"해시태그 {len(hashtags)}개 (최대 {HASHTAG_MAX}개 초과 · 2026-12-23 신규 기준 → 앞 5개만 남기기)")
        else:
            rep.add("pass", f"해시태그 {len(hashtags)}개 (최대 {HASHTAG_MAX}개)")
    else:
        if len(hashtags) < 5:
            rep.add("warn", f"해시태그 {len(hashtags)}개 (기존 기준 최소 5개)")
        else:
            rep.add("pass", f"해시태그 {len(hashtags)}개 (기존 기준)")

    # ---- 작업실 안내 줄·studio.html 주소 금지 (2026-12-23 이후 글 · STUDIO-LINK) ----
    if post_date >= HASHTAG_NEW_RULE_DATE:
        promo_lines = find_studio_promo_lines(body)
        if promo_lines:
            rep.add("warn", f"작업실 안내 줄·studio.html 주소 {len(promo_lines)}줄 → 삭제 (2026-12-23 신규 기준)")
        else:
            rep.add("pass", "작업실 안내 줄·studio.html 주소 없음")

    # ---- 공통: 총평/마무리 -------------------------------------------------
    has_review = bool(TOTAL_REVIEW_RE.search(body))
    if ptype == "factory":
        if has_review or FACTORY_CLOSING_RE.search(body):
            rep.add("pass", "마무리/문의 안내 있음")
        else:
            rep.add("warn", "총평·매물 문의 마무리 문단 없음")
    else:
        if has_review:
            rep.add("pass", "총평/마무리 문단 있음")
        else:
            rep.add("fail", "총평/마무리 문단 없음")

    # ---- 공통 + 카테고리: 이미지 ------------------------------------------
    images = post.get("images") or []
    if not isinstance(images, list):
        images = []
    if not images:
        rep.add("fail", "index.json 에 등록된 이미지 없음")
    else:
        missing = []
        for i, img in enumerate(images, 1):
            url = (img or {}).get("url") if isinstance(img, dict) else None
            if not url:
                missing.append(f"#{i} (url 없음)")
                continue
            p = root / str(url)
            if not p.is_file() or p.stat().st_size == 0:
                missing.append(str(url))
        if missing:
            rep.add("fail", f"이미지 파일 누락 {len(missing)}장: {', '.join(missing[:3])}")
        else:
            rep.add("pass", f"이미지 파일 {len(images)}장 모두 존재")

    if ptype == "news":
        if NEWS_CHAR_MIN <= chars <= NEWS_CHAR_MAX:
            rep.add("pass", f"분량 적정 {chars:,}자 ({NEWS_CHAR_MIN:,}~{NEWS_CHAR_MAX:,}자)")
        else:
            rep.add(
                "fail",
                f"분량 범위 벗어남 {chars:,}자 (기준 {NEWS_CHAR_MIN:,}~{NEWS_CHAR_MAX:,}자)",
            )
        if "핵심 요약" in body:
            rep.add("pass", "핵심 요약 포함")
        else:
            rep.add("fail", "`핵심 요약` 문단 없음")
        # 장면 이미지(scene_images)를 따로 등록한 판례·기획 글은 PRECEDENT-STANDARD-20261228 적용
        # (썸네일 1 + 차콜 슬라이드 5~9장 + 장면 이미지 2~3장). 기존 뉴스 글은 10장 고정 유지.
        scene_imgs = post.get("scene_images")
        scene_n = len(scene_imgs) if isinstance(scene_imgs, list) else 0
        if scene_n:
            files = [str((im or {}).get("filename") or "") for im in images]
            slide_n = sum(1 for f in files if re.fullmatch(r"slide-\d+\.png", f))
            thumb_n = sum(1 for f in files if f == "thumb.png")
            if (5 <= slide_n <= 9 and 2 <= scene_n <= 3 and thumb_n == 1
                    and len(images) == thumb_n + slide_n + scene_n):
                rep.add("pass", f"이미지 {len(images)}장 (썸네일 1 + 슬라이드 {slide_n}장 + 장면 이미지 {scene_n}장 · 판례 5~9장 기준)")
            else:
                rep.add("fail", f"이미지 {len(images)}장 (판례 기준: 썸네일 1 + 슬라이드 5~9장 + 장면 2~3장 / 현재 슬라이드 {slide_n}·장면 {scene_n}·썸네일 {thumb_n})")
        elif len(images) != NEWS_IMAGE_COUNT:
            rep.add("fail", f"이미지 {len(images)}장 (뉴스·청약 기준 {NEWS_IMAGE_COUNT}장)")
        else:
            rep.add("pass", f"이미지 {len(images)}장")

    elif ptype == "food":
        if images and not (FOOD_IMAGE_MIN <= len(images) <= FOOD_IMAGE_MAX):
            rep.add(
                "warn",
                f"이미지 {len(images)}장 (맛집·일상 보통 {FOOD_IMAGE_MIN}~{FOOD_IMAGE_MAX}장)",
            )
        elif images:
            rep.add("pass", f"이미지 {len(images)}장 ({FOOD_IMAGE_MIN}~{FOOD_IMAGE_MAX}장 범위)")

    elif ptype == "factory":
        if "작업홀" in body:
            rep.add("fail", "금칙어 `작업홀` 사용됨 → `작업장`/`공장 내부`로 교체")
        else:
            rep.add("pass", "금칙어 `작업홀` 없음")
        if VAT_RE.search(body):
            rep.add("pass", "`부가세 별도` 언급 있음")
        else:
            rep.add("warn", "`부가세 별도` 언급 없음 (스펙 표 이미지에도 없는지 확인)")
        if VIOLATION_OK_RE.search(body):
            rep.add("pass", "위반건축물 `해당없음` 언급 있음")
        elif VIOLATION_CHECKING_RE.search(body) and "위반" in body:
            rep.add("fail", "위반건축물 `확인중` 표기 → `해당없음` 으로 명시")
        else:
            rep.add("warn", "위반건축물 `해당없음` 언급 없음 (스펙 표 이미지에도 없는지 확인)")
        if RESTROOM_RE.search(body):
            rep.add("pass", "화장실/욕실 언급 있음")
        else:
            rep.add("warn", "화장실(욕실) 수 언급 없음 (공장·상가 필수 항목)")
        # ---- 상세 주소·업체명 노출 가드 (2026-12-23 · ADDR-GUARD-20261223) ----
        addr_hits = find_factory_address_hits(body)
        for h in find_factory_address_hits(meta_text):
            if h not in addr_hits:
                addr_hits.append(h)
        for h in find_factory_slug_hits(slug):
            if h not in addr_hits:
                addr_hits.append(h)
        if addr_hits:
            sample = ", ".join(addr_hits[:6]) + (" …" if len(addr_hits) > 6 else "")
            rep.add("fail", f"상세 주소·업체명 노출 {len(addr_hits)}건: {sample} {FACTORY_ADDR_FIX_HINT}")
        else:
            rep.add("pass", "상세 지번·도로명·업체명 노출 없음")
        # ---- `10. 문의` 확정 순서 (2026-12-23 이후 글 · INQUIRY-ORDER) ----
        if post_date >= HASHTAG_NEW_RULE_DATE:
            inq_issues = find_factory_inquiry_issues(body)
            if inq_issues:
                for it in inq_issues:
                    rep.add("warn", f"`10. 문의` 순서: {it}")
            elif FACTORY_INQUIRY_HEAD_RE.search(body):
                rep.add("pass", "`10. 문의` 순서 정상 (요약 → 인천공장전문 → 해시태그)")

    # ---- 문단 가독성 가드 (2026-12-28 · READABILITY-PARAGRAPH-20261228) ----
    if body:
        r_issues, r_max = find_readability_issues(body)
        if r_issues:
            worst = max(k for _, _, k in r_issues)
            sample = ", ".join(f"{preview}…({k}문장)" for _, preview, k in r_issues[:2])
            rep.add(
                "fail",
                f"가독성 문단: 일반 본문 문단 {len(r_issues)}곳에 4문장 이상 (최대 {worst}문장) → "
                f"2~3문장씩 빈 줄로 분리: {sample}",
            )
        else:
            rep.add(
                "pass",
                f"가독성 문단: 일반 본문 최대 {r_max}문장 (기준 {READABILITY_MAX_SENTENCES}문장 이하)",
            )

    return rep


def load_index(root: Path) -> list[dict]:
    index_path = root / "posts" / "index.json"
    if not index_path.is_file():
        raise FileNotFoundError(f"index.json 없음: {index_path}")
    data = json.loads(index_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("posts/index.json 형식이 배열이 아닙니다")
    return data


# ---------------------------------------------------------------------------
# 출력
# ---------------------------------------------------------------------------

def print_report(reports: list[Report]) -> None:
    counts = {"pass": 0, "warn": 0, "fail": 0}
    for r in reports:
        counts[r.status] += 1

    print("🛡️ 원고·이미지함 자동 검수 리포트")
    print(f"   대상: {len(reports)}편 · 기준: 공통 + 카테고리별")
    print("=" * 72)
    for r in reports:
        mark = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}[r.status]
        print(f"[{mark}] {r.slug}  ({TYPE_LABEL[r.ptype]})")
        if r.title:
            print(f"       {r.title}")
        for lvl, msg in r.checks:
            print(f"   {CHECK_ICON[lvl]} {msg}")
        print("-" * 72)

    print(
        f"요약: PASS {counts['pass']}편 · WARN {counts['warn']}편 · FAIL {counts['fail']}편 "
        f"(총 {len(reports)}편)"
    )
    if counts["fail"]:
        print("❌ FAIL 이 있는 원고는 기준을 보완한 뒤 올려야 합니다.")
    elif counts["warn"]:
        print("⚠️ WARN 항목은 한 번 확인해 주세요.")
    else:
        print("✅ 전체 검수 통과 — 그대로 올려도 됩니다.")


def attach_dup_checks(reports: list[Report], root: Path, posts: list[dict]) -> dict:
    """기발행 블로그 글과의 중복 대조 결과를 원고별 검수 항목에 붙인다."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import dup_guard  # type: ignore
    except Exception as exc:  # pragma: no cover
        return {"available": False, "error": str(exc), "matches": {}, "total_suspects": 0}
    res = dup_guard.audit(root, posts)
    if not res.get("available"):
        for r in reports:
            r.add("warn", "기발행 목록 없음 — scripts/sync_blog_titles.py 를 먼저 실행하세요")
        return res
    for r in reports:
        hits = res["matches"].get(r.slug) or []
        if not hits:
            r.add("pass", f"기발행 중복 없음 (블로그 최근 {res['count']}건 기준)")
            continue
        top = hits[0]
        when = top.get("date") or top.get("addDate") or ""
        msg = f"기발행 유사: {top['title']} ({when})"
        if len(hits) > 1:
            msg += f" 외 {len(hits) - 1}건"
        if top.get("strong"):
            msg += f" · 겹친 토큰: {', '.join(top['strong'][:5])}"
        r.add("warn", f"[DUP] {msg} → {top['url']}")
    return res


def attach_thumb_checks(reports: list[Report], root: Path) -> list[str]:
    """썸네일 중복 차단 결과를 원고별 검수 항목으로 붙인다."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import thumb_guard  # type: ignore
    except Exception as exc:  # pragma: no cover
        for r in reports:
            r.add("warn", f"썸네일 검사기를 불러오지 못했습니다: {exc}")
        return []
    result = thumb_guard.audit(root)
    problems = result["problems"]
    for r in reports:
        msgs = [m for lvl, m in problems.get(r.slug, []) if lvl == "fail"]
        if msgs:
            for m in msgs[:3]:
                r.add("fail", f"썸네일: {m}")
        else:
            r.add("pass", "썸네일 중복·연속 배치 없음")
    return result.get("unregistered", [])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="우리부동산 원고·이미지함 자동 검수 게이트 (posts/index.json 검사)"
    )
    ap.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="저장소 루트 (기본: 이 스크립트의 상위 폴더)",
    )
    ap.add_argument(
        "--strict",
        action="store_true",
        help="FAIL 이 있으면 exit code 1 반환",
    )
    ap.add_argument(
        "--json",
        action="store_true",
        help="사람용 리포트 대신 JSON 으로 출력",
    )
    ap.add_argument(
        "--post",
        action="append",
        default=[],
        help="특정 slug 만 검수 (여러 번 지정 가능)",
    )
    ap.add_argument(
        "--no-dup",
        action="store_true",
        help="기발행 글 중복 대조 생략",
    )
    ap.add_argument(
        "--block-dup",
        action="store_true",
        help="기발행 중복 의심이 하나라도 있으면 exit code 1 반환 (차단 모드)",
    )
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    try:
        posts = load_index(root)
    except Exception as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2

    if args.post:
        wanted = set(args.post)
        posts = [p for p in posts if str(p.get("slug")) in wanted]
        if not posts:
            print("오류: 지정한 slug 와 일치하는 원고가 없습니다.", file=sys.stderr)
            return 2

    reports = [validate_post(root, p) for p in posts]
    unregistered = attach_thumb_checks(reports, root)
    dup_res = {"available": False, "count": 0, "total_suspects": 0, "matches": {}}
    if not args.no_dup:
        dup_res = attach_dup_checks(reports, root, posts)

    if args.json:
        out = {
            "total": len(reports),
            "summary": {
                "pass": sum(1 for r in reports if r.status == "pass"),
                "warn": sum(1 for r in reports if r.status == "warn"),
                "fail": sum(1 for r in reports if r.status == "fail"),
            },
            "thumb_unregistered": unregistered,
            "dup": {
                "available": bool(dup_res.get("available")),
                "blog_count": dup_res.get("count", 0),
                "synced_at": dup_res.get("synced_at", ""),
                "total_suspects": dup_res.get("total_suspects", 0),
                "suspects": [
                    {
                        "slug": r.slug,
                        "title": r.title,
                        "matches": dup_res.get("matches", {}).get(r.slug, []),
                    }
                    for r in reports
                    if dup_res.get("matches", {}).get(r.slug)
                ],
            },
            "posts": [
                {
                    "slug": r.slug,
                    "title": r.title,
                    "type": r.ptype,
                    "type_label": TYPE_LABEL[r.ptype],
                    "status": r.status,
                    "issues": r.issues(),
                    "checks": [{"level": lvl, "message": msg} for lvl, msg in r.checks],
                }
                for r in reports
            ],
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print_report(reports)
        if args.no_dup:
            pass
        elif not dup_res.get("available"):
            print("🔁 기발행 중복 대조: 보류 — posts/published_blog_titles.json 없음")
        else:
            n = int(dup_res.get("total_suspects", 0))
            print(
                f"🔁 기발행 중복 대조: 블로그 최근 {dup_res.get('count', 0)}건 "
                f"({dup_res.get('oldest', '')} ~ {dup_res.get('newest', '')}) 기준 · "
                f"중복 의심 {n}편"
            )
            for slug in dup_res.get("suspects", []):
                top = dup_res["matches"][slug][0]
                print(f"   [DUP] {slug}  ↔  {top['title']} ({top.get('date') or top.get('addDate')})")

    has_fail = any(r.status == "fail" for r in reports)
    if args.strict and has_fail:
        return 1
    if args.block_dup and int(dup_res.get("total_suspects", 0)) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
