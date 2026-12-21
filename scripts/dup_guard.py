#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🔁 원고함 기발행 글 자동 중복 차단기 (2026-12-21 DUP-GUARD)

네이버 블로그 `woorirealestate__` 의 기발행 글 제목 목록
(`posts/published_blog_titles.json`, `scripts/sync_blog_titles.py` 로 생성)과
원고함(`posts/index.json`)의  제목·부제·대안 제목을 대조해,
이미 발행된 글과 제목·핵심 토큰이 겹치는 원고를 찾아냅니다.

매칭 규칙 (오탐 최소화 · 실제 중복 확실히 포착)
  1) 정규화 제목이 사실상 같은가 — 글자 2-gram 자카드 ≥ 0.999 (완전 일치)
  2) 제목 문구가 크게 겹치는가 — 2-gram 자카드 ≥ 0.5
  3) 긴 핵심 문구가 그대로 겹치는가 — 최장 공통 부분문자열 14자 이상 + 비율 0.45 이상
       예) `179억 폭탄에 12월 30일 시한`
  4) 핵심 토큰 2개 이상 + 토큰 겹침 비율 0.45 이상
       예) `청라`·`7호선`·`5개월`·`단축`, `산곡역자이힐스테이트`·`550세대`
  5) 핵심 토큰 3개 이상 + 토큰 겹침 비율 0.35 이상

  · 일반어(후기·맛집·솔직·정리 등)·업무 일반어(공장·임대·청약·분양 등)·지역명은
    가중치를 낮춰 `석남동 3층 공장 임대` 같은 다른 매물·다른 기사가 걸리지 않게 함.
  · 숫자 토큰은 부분문자열 매칭에서 제외(`25평` ⊄ `125평`).

사용법 (저장소 루트에서):
    python3 scripts/dup_guard.py                # 현재 원고함 전수 대조 리포트
    python3 scripts/dup_guard.py --json         # JSON 결과
    python3 scripts/dup_guard.py --post <slug>  # 특정 원고 1편만
    python3 scripts/dup_guard.py --fail-if-dup  # 중복 의심 있으면 exit 1 (CI 차단용)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "posts" / "index.json"
PUBLISHED = ROOT / "posts" / "published_blog_titles.json"

BLOG_ID = "woorirealestate__"
BLOG_URL = f"https://blog.naver.com/{BLOG_ID}"

MAX_MATCHES_PER_POST = 3

# ---------------------------------------------------------------------------
# 단어 가중치 사전 (woori-ai-office.html 의 DUP_* 상수와 동일하게 유지)
# ---------------------------------------------------------------------------

STOP = set(
    """후기 솔직 내돈내산 맛집 추천 리뷰 정리 총정리 가이드 확인 체크 비교 방법 이유 안내 일정 정보 꿀팁
    방문 개봉기 사용기 먹고온 실착 완벽 핵심 요약 정석 기준 최고 최신 속보 단독 오늘 내일 어제 지금 진짜
    정말 너무 가장 매우 특히 또한 그리고 하지만 그래서 그러면 이제 이런 그런 어떤 무슨 어느 누가 언제 어디
    왜 어떻게 몇몇 여러 많은 적은 큰 작은 새로운 오래된 좋은 나쁜 높은 낮은 빠른 느린 합니다 입니다 습니다
    됩니다 아닙니다 없습니다 있습니다 놓치면 넘어갑니다 확인할 될까 될까요 사는 하는 하는데 이게 이것 하나
    한번 다시 보면 위해 위한 대한 통해 통한 관련 그냥 이번 올해 내년 지난 이달 것 같은 같이 모두 아직 이미
    경우 때 전 후 중 등 및 vs 찐 찐후기 솔직후기 방문기 체험기 나들이 데이트 모임 혼밥 가성비 가심비 인생
    신상 신메뉴 오픈 오픈런 웨이팅 예약 주차 주차장 무료 유료 위치 주소 영업시간 메뉴 가격 가격대 할인 세일
    득템 구입 구매 지름 분위기 음식 식당 매장 브랜드 명성 맛집추천 추천상품 내돈 후기글 블로그 포스팅 정리글""".split()
)

# 업무·부동산 일반어 — 겹쳐도 중복으로 보지 않도록 낮은 가중치
DOMAIN = set(
    """공장 창고 임대 매매 사무실 역세권 대로변 마당 화장실 호이스트 화물승강기 화물리프트 승강기 아파트
    청약 분양 분양가 전세 월세 대출 금리 주담대 보증금 입주 모집 접수 공고 공급 세대 가구 특별공급 특공
    무순위 행복주택 공공주택 공공임대 매입임대 장기전세 국평 재개발 재건축 토지거래허가구역 토허구역 토허제
    시행 발표 개통 착공 조합 단지 시세 거래 상승 하락 기록 전망 공시가격 공시가격안 주택 주거 신축 구축 매물
    물건 급매 분양권 청년 신혼 신혼부부 생애최초 소득 자격 조건 한도 금액 이자 대출금리 기준금리 코픽스
    변동금리 고정금리 주택연금 안심신탁 재초환 재건축초과이익환수제 도시정비법 양성화 위반건축물 근생빌라
    방쪼개기 공인중개사 설명회 교육 무료설명회 특화단지 산업단지 클러스터 공공분양 국민임대 영구임대 전월세
    월세전환 전세대출 갱신 계약 만기 입주자 모집공고 사업비 용역비 예산 공정률 착공 목표""".split()
)

# 음식·업종 일반어 — 브랜드가 아니라 업종명이므로 낮은 가중치
FOOD = set(
    """마라탕 떡볶이 김밥 피자 파스타 뇨끼 족발 감자탕 해장국 김치찌개 비빔밥 국밥 카츠 돈까스 초밥 횟집 고기
    삼겹살 곱창 닭갈비 쭈꾸미 양꼬치 훠궈 와플 타르트 식빵 과자 케이크 디저트 카페 미용실 헤어샵 바버샵 세차
    농구화 국수 칼국수 짜장 짜장면 짬뽕 중국집 분식 분식집 커트 펌 다운펌 가르마펌 염색 탈색 파카 패딩 맨투맨
    운동화 명함 펜션 숙소 바비큐 타이 음식점 태국음식점 고깃집 밥집 술집 회식 점심 저녁 아침 메뉴판 본점 지점 역점""".split()
)

# 지역명 — 겹쳐도 중복으로 보지 않도록 낮은 가중치
REGION = set(
    """서울 경기 인천 부천 청라 검단 송도 영종 계양 부평 서구 동구 미추홀구 석남동 가좌동 원창동 송현동 가정동
    루원시티 상동 중동 신중동 송내 역곡 구월동 용산 강남 서초 잠실 여의도 마포 용인 수원 과천 하남 시흥 고양
    파주 일산 김포 광명 안양 성남 분당 판교 동탄 남양주 왕숙 대장 대장동 반포 압구정 강동 송파 노원 도봉 중랑
    응암 은평 가평 청평 대성리 춘의 도당동 원미 심곡 약대 연희동 경서동 청천동 효성동 산곡동 계산 작전 갈산
    삼산 부개 일신동 도화동 주안동 제물포 송림동 만석동 연수 논현 월곶 배곧 장현 거모 대야 정왕 목감 주암 미사
    감일 위례 강일 고덕 대치 은마 공덕 이촌 한남 홍대 합정 연남 상암 다산 별내 퇴계원 호평 평내 창릉 대곡 원흥
    삼송 지축 운정 교하 한강 수지 기흥 동백 구성 광교 영통 매탄 권선 평촌 범계 산본 군포 의왕 정자 수도권 강남3구""".split()
)

UNIT_RX = re.compile(r"(억|만원|세대|평|호|호선|%|㎡|m2|km|가구|개|명|원|대|건|곳|톤|t|종|년|월|일|시|분|초|g|kg|cm)$")
YEAR_RX = re.compile(r"^(?:19|20)\d{2}년$")
MONTH_DAY_RX = re.compile(r"^\d{1,2}(?:월|일)$")
FLOOR_RX = re.compile(r"^\d{1,2}층$")
ETC_NUM_RX = re.compile(r"^\d+가지$|^\d+분$")
DIGITS_RX = re.compile(r"^\d+$")
VERB_END_RX = re.compile(
    r"(습니다|입니다|합니다|됩니다|어요|아요|해요|까요|는데|지만|면서|니까|도록|해서|하고|하며|하여|하면|되면|어서|아서|이다|한다|랍니다|네요|지요|군요|있습니다|없습니다)$"
)

WEIGHT_STOP = 0.0
WEIGHT_FOOD = 0.35
WEIGHT_DOMAIN = 0.15
WEIGHT_REGION = 0.35
WEIGHT_FLOOR = 0.4
WEIGHT_STRONG = 0.8      # 이 이상이면 '핵심 토큰'


# ---------------------------------------------------------------------------
# 정규화 · 특징 추출
# ---------------------------------------------------------------------------

def clean(s: str) -> str:
    """소문자 · NFKC · 이모지/기호→공백 · 천 단위 쉼표 제거."""
    s = unicodedata.normalize("NFKC", str(s or "")).lower()
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u2190-\u21FF]", " ", s)
    s = re.sub(r"[^0-9a-z가-힣]+", " ", s)
    return s.strip()


def compact(s: str) -> str:
    return clean(s).replace(" ", "")


def tokens(s: str) -> list[str]:
    return [t for t in clean(s).split() if len(t) >= 2]


def weight(t: str) -> float:
    if t in STOP:
        return WEIGHT_STOP
    if t in FOOD:
        return WEIGHT_FOOD
    if t in DOMAIN:
        return WEIGHT_DOMAIN
    if t in REGION:
        return WEIGHT_REGION
    if YEAR_RX.match(t) or MONTH_DAY_RX.match(t):
        return 0.1
    if FLOOR_RX.match(t):
        return WEIGHT_FLOOR
    if ETC_NUM_RX.match(t):
        return 0.05
    if t[0].isdigit() and UNIT_RX.search(t):
        return 1.0
    if DIGITS_RX.match(t):
        return 0.05
    if VERB_END_RX.search(t):
        return 0.15
    if len(t) == 1:
        return 0.05
    if len(t) == 2:
        return 0.7
    return 1.0


def bigrams(s: str) -> set[str]:
    c = compact(s)
    return {c[i:i + 2] for i in range(len(c) - 1)}


class TitleFeatures:
    """제목 하나의 비교용 특징(정규화 문자열·2-gram·가중치 토큰)."""

    __slots__ = ("raw", "compact", "bigrams", "tok_weights", "total_w")

    def __init__(self, raw: str):
        self.raw = raw or ""
        self.compact = compact(self.raw)
        self.bigrams = bigrams(self.raw)
        self.tok_weights: dict[str, float] = {}
        for t in tokens(self.raw):
            w = weight(t)
            if w > 0 and (t not in self.tok_weights or w > self.tok_weights[t]):
                self.tok_weights[t] = w
        self.total_w = sum(self.tok_weights.values())


def longest_common_substring(a: str, b: str) -> tuple[int, str]:
    if not a or not b:
        return 0, ""
    prev = [0] * (len(b) + 1)
    best = 0
    pos = 0
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            if ai == b[j - 1]:
                v = prev[j - 1] + 1
                cur[j] = v
                if v > best:
                    best = v
                    pos = i - v
        prev = cur
    return best, a[pos:pos + best]


def compare_features(fa: TitleFeatures, fb: TitleFeatures) -> dict | None:
    """두 제목 특징 비교 → 점수·근거. 겹침이 거의 없으면 None."""
    if not fa.compact or not fb.compact:
        return None
    inter = len(fa.bigrams & fb.bigrams)
    union = len(fa.bigrams | fb.bigrams)
    bg = inter / union if union else 0.0

    shared: list[tuple[str, float]] = []
    shared_w = 0.0
    for t, w in fa.tok_weights.items():
        if t in fb.tok_weights:
            mw = min(w, fb.tok_weights[t])
            shared.append((t, mw))
            shared_w += mw
        elif len(t) >= 3 and w >= WEIGHT_STRONG and not t[0].isdigit():
            # 합성어 부분 일치 (예: 산곡역자이힐스테이트 ⊂ 산곡역자이힐스테이트앤하늘채)
            for u, uw in fb.tok_weights.items():
                if len(u) >= 3 and uw >= WEIGHT_STRONG and not u[0].isdigit() and (t in u or u in t):
                    mw = min(w, uw) * 0.9
                    shared.append((t, mw))
                    shared_w += mw
                    break

    total_min = min(fa.total_w, fb.total_w)
    ratio = shared_w / max(0.5, total_min)
    strong = [t for t, w in shared if w >= WEIGHT_STRONG]

    lcs_len = 0
    lcs_sub = ""
    lcs_ratio = 0.0
    if bg >= 0.25:
        lcs_len, lcs_sub = longest_common_substring(fa.compact, fb.compact)
        lcs_ratio = lcs_len / max(1, min(len(fa.compact), len(fb.compact)))

    reasons: list[str] = []
    if bg >= 0.999:
        reasons.append("exact")
    elif bg >= 0.5:
        reasons.append("bg")
    elif lcs_len >= 14 and lcs_ratio >= 0.45:
        reasons.append("phrase")
    elif ratio >= 0.45 and len(strong) >= 2:
        reasons.append("tokens")
    elif ratio >= 0.35 and len(strong) >= 3:
        reasons.append("tokens3")
    if not reasons:
        return None

    score = round(bg * 4 + ratio * 3 + min(len(strong), 4) * 0.5 + (lcs_ratio * 2 if lcs_len >= 14 else 0), 2)
    return {
        "score": score,
        "reasons": reasons,
        "bg": round(bg, 3),
        "lcs": lcs_len,
        "lcs_ratio": round(lcs_ratio, 2),
        "lcs_sub": lcs_sub,
        "ratio": round(ratio, 2),
        "strong": strong[:8],
        "shared": [t for t, _ in sorted(shared, key=lambda x: -x[1])[:8]],
    }


VARIANTS = ("title", "short_title", "alt_titles")


def post_variants(post: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if post.get("title"):
        out.append(("추천", str(post["title"])))
    if post.get("short_title"):
        out.append(("짧은 제목", str(post["short_title"])))
    for n, t in enumerate(post.get("alt_titles") or [], 1):
        if t:
            out.append((f"대안 {n}", str(t)))
    return out


def match_post(post: dict, blog_feats: list[tuple[dict, TitleFeatures]]) -> list[dict]:
    """원고 1편 vs 기발행 글 전체 → 상위 매칭 목록."""
    variants = [(label, txt, TitleFeatures(txt)) for label, txt in post_variants(post)]
    best_by_log: dict[str, dict] = {}
    for item, bf in blog_feats:
        best = None
        for label, txt, vf in variants:
            m = compare_features(vf, bf)
            if not m:
                continue
            if best is None or m["score"] > best[1]["score"]:
                best = (label, m)
        if not best:
            continue
        label, m = best
        log_no = str(item.get("logNo", ""))
        hit = {
            "logNo": log_no,
            "title": item.get("title", ""),
            "date": item.get("date") or "",
            "addDate": item.get("addDate") or "",
            "url": item.get("url") or f"{BLOG_URL}/{log_no}",
            "via": label,
            "score": m["score"],
            "reasons": m["reasons"],
            "shared": m["shared"],
            "strong": m["strong"],
            "bg": m["bg"],
            "lcs": m["lcs"],
        }
        prev = best_by_log.get(log_no)
        if prev is None or hit["score"] > prev["score"]:
            best_by_log[log_no] = hit
    hits = sorted(best_by_log.values(), key=lambda h: -h["score"])
    # 2순위 이하는 1순위와 비슷할 때만 남긴다 (약하게 스친 다른 단지·기사는 빼서 목록을 깔끔하게)
    if len(hits) > 1:
        top = hits[0]["score"]
        hits = [h for i, h in enumerate(hits) if i == 0 or h["score"] >= top * 0.6]
    return hits[:MAX_MATCHES_PER_POST]


# ---------------------------------------------------------------------------
# 입출력 · 감사
# ---------------------------------------------------------------------------

def load_published(root: Path = ROOT) -> dict | None:
    p = root / "posts" / "published_blog_titles.json"
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    if isinstance(data, list):
        data = {"posts": data}
    if not isinstance(data, dict) or not isinstance(data.get("posts"), list):
        return None
    return data


def load_index(root: Path = ROOT) -> list[dict]:
    return json.loads((root / "posts" / "index.json").read_text(encoding="utf-8"))


def audit(root: Path = ROOT, posts: list[dict] | None = None, published: dict | None = None) -> dict:
    if posts is None:
        posts = load_index(root)
    if published is None:
        published = load_published(root)
    if not published:
        return {
            "available": False,
            "count": 0,
            "synced_at": "",
            "oldest": "",
            "newest": "",
            "total_blog_posts": 0,
            "matches": {},
            "suspects": [],
            "total_suspects": 0,
        }
    items = published.get("posts") or []
    blog_feats = [(it, TitleFeatures(str(it.get("title", "")))) for it in items]
    matches: dict[str, list[dict]] = {}
    suspects: list[str] = []
    for post in posts:
        slug = str(post.get("slug", ""))
        if not slug:
            continue
        hits = match_post(post, blog_feats)
        if hits:
            matches[slug] = hits
            suspects.append(slug)
    return {
        "available": True,
        "count": len(items),
        "synced_at": published.get("syncedAt", ""),
        "synced_date": published.get("syncedDateKst", ""),
        "oldest": published.get("oldestDate", ""),
        "newest": published.get("newestDate", ""),
        "total_blog_posts": published.get("totalBlogPosts", 0),
        "matches": matches,
        "suspects": suspects,
        "total_suspects": len(suspects),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="원고함 기발행 글 자동 중복 차단기")
    ap.add_argument("--root", default=str(ROOT), help="저장소 루트")
    ap.add_argument("--json", action="store_true", help="JSON 결과 출력")
    ap.add_argument("--post", action="append", default=[], help="특정 slug 만 대조")
    ap.add_argument("--fail-if-dup", action="store_true", help="중복 의심이 있으면 exit 1")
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

    res = audit(root, posts)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        if not res["available"]:
            print("⚠️ posts/published_blog_titles.json 이 없습니다 — 먼저 scripts/sync_blog_titles.py 를 실행하세요.")
        else:
            print("🔁 원고함 기발행 글 자동 중복 대조")
            print(
                f"   기준: 블로그 최근 {res['count']}건 "
                f"({res['oldest']} ~ {res['newest']}, 전체 {res['total_blog_posts']}건 중) · 동기화 {res['synced_at']}"
            )
            print("=" * 72)
            for slug in res["suspects"]:
                post = next((p for p in posts if str(p.get("slug")) == slug), {})
                print(f"[DUP] {slug}")
                print(f"      원고: {post.get('title', '')}")
                for h in res["matches"][slug]:
                    print(f"      ↔ 기발행: {h['title']}  ({h['date'] or h['addDate']})")
                    print(f"        {h['url']}  · 점수 {h['score']} · 근거 {','.join(h['reasons'])} · 토큰 {', '.join(h['strong'])} · [{h['via']}]")
                print("-" * 72)
            print(f"요약: 대조 {len(posts)}편 · 중복 의심 {res['total_suspects']}편 · 나머지 {len(posts) - res['total_suspects']}편")
    if args.fail_if_dup and res["total_suspects"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
