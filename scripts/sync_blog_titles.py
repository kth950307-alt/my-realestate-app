#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🔄 네이버 블로그 기발행 글 제목 목록 동기화 (2026-12-21 DUP-GUARD)

네이버 블로그 `woorirealestate__` 의 글 제목 목록을 `PostTitleListAsync.naver`
페이지네이션으로 수집해 `posts/published_blog_titles.json` 으로 저장합니다.
GitHub Pages(`woori-ai-office.html`)가 같은 출처에서 CORS 없이 읽어
원고·이미지함의 대기 원고와 대조하는 기준 데이터로 씁니다.

  · 기본: 최근 210건(30건 × 7페이지) — 2026-09-25 ~ 2026-12-21 커버
  · `--all` 이름으로 전체(현재 약 1,059건) 수집 가능
  · 최근 글은 `addDate` 가 "15시간 전" 같은 상대 표기라서 동기화 시각(KST) 기준으로
    `date`(YYYY-MM-DD)를 계산해 함께 저장합니다.

사용법 (저장소 루트에서):
    python3 scripts/sync_blog_titles.py                 # 최근 210건 갱신
    python3 scripts/sync_blog_titles.py --count 300     # 개수 지정
    python3 scripts/sync_blog_titles.py --all           # 전체 글 수집
    python3 scripts/sync_blog_titles.py --dry-run       # 저장 없이 결과만 확인

저장 항목 (posts 항목):
    logNo, title, addDate, date, categoryNo, parentCategoryNo, url
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "posts" / "published_blog_titles.json"
BLOG_ID = "woorirealestate__"
API = "https://blog.naver.com/PostTitleListAsync.naver"
PAGE_SIZE = 30
USER_AGENT = "Mozilla/5.0 (compatible; woori-dup-guard/1.0)"

KST = timezone(timedelta(hours=9))


def kst_now() -> datetime:
    return datetime.now(KST)


def fetch_page(page: int, page_size: int = PAGE_SIZE, timeout: int = 20) -> tuple[list[dict], int]:
    """PostTitleListAsync 한 페이지 조회 → (postList, totalCount).

    네이버 응답의 pagingHtml 안에 JSON 에서 허용되지 않는 `\\'` 이스케이프가
    섞여 있어 그대로는 json.loads 가 실패한다. 백슬래시+작은따옴표만 정리한 뒤
    strict=False 로 읽는다.
    """
    params = urllib.parse.urlencode(
        {
            "blogId": BLOG_ID,
            "viewdate": "",
            "currentPage": str(page),
            "categoryNo": "0",
            "parentCategoryNo": "0",
            "countPerPage": str(page_size),
        }
    )
    req = urllib.request.Request(f"{API}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    fixed = raw.replace("\\'", "'")
    try:
        data = json.loads(fixed, strict=False)
    except json.JSONDecodeError:
        # 혹시 다른 잘못된 이스케이프가 있으면 백슬래시를 제거하고 한 번 더 시도
        fixed2 = re.sub(r"\\(?=[^\"\\/bfnrtu])", "", raw.replace("\\'", "'"))
        data = json.loads(fixed2, strict=False)
    post_list = data.get("postList") or []
    try:
        total_count = int(data.get("totalCount") or 0)
    except (TypeError, ValueError):
        total_count = 0
    return post_list, total_count


def decode_title(encoded: str) -> str:
    """URL 인코딩(+ = 공백) 제목 복원 + HTML 엔티티 해제."""
    return html.unescape(urllib.parse.unquote_plus(str(encoded or ""))).strip()


_REL_RE = re.compile(r"^(\d+)\s*(분|시간|일)\s*전$")


def parse_add_date(add_date: str, now: datetime) -> str:
    """addDate("15시간 전", "2026. 12. 19." 등) → YYYY-MM-DD (KST)."""
    s = str(add_date or "").strip()
    if not s:
        return ""
    m = _REL_RE.match(s)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit == "분":
            dt = now - timedelta(minutes=n)
        elif unit == "시간":
            dt = now - timedelta(hours=n)
        else:
            dt = now - timedelta(days=n)
        return dt.strftime("%Y-%m-%d")
    if s == "어제":
        return (now - timedelta(days=1)).strftime("%Y-%m-%d")
    if s in ("오늘", "방금"):
        return now.strftime("%Y-%m-%d")
    m = re.match(r"^(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?$", s)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return ""


def collect(count: int, page_size: int = PAGE_SIZE, delay: float = 0.2, timeout: int = 20) -> dict:
    now = kst_now()
    items: list[dict] = []
    seen: set[str] = set()
    total_count = 0
    page = 1
    pages_fetched = 0
    max_pages = 60
    while len(items) < count and page <= max_pages:
        plist, total = fetch_page(page, page_size, timeout)
        if total:
            total_count = total
        if not plist:
            break
        pages_fetched += 1
        for p in plist:
            log_no = str(p.get("logNo") or "").strip()
            if not log_no or log_no in seen:
                continue
            seen.add(log_no)
            add_date = str(p.get("addDate") or "").strip()
            items.append(
                {
                    "logNo": log_no,
                    "title": decode_title(p.get("title") or p.get("encodedTitle") or ""),
                    "addDate": add_date,
                    "date": parse_add_date(add_date, now),
                    "categoryNo": str(p.get("categoryNo") or ""),
                    "parentCategoryNo": str(p.get("parentCategoryNo") or ""),
                    "url": f"https://blog.naver.com/{BLOG_ID}/{log_no}",
                }
            )
            if len(items) >= count:
                break
        page += 1
        if page <= max_pages and len(items) < count:
            time.sleep(max(0.0, delay))

    dates = sorted(it["date"] for it in items if it.get("date"))
    synced = now.isoformat(timespec="seconds")
    return {
        "blogId": BLOG_ID,
        "source": "naver PostTitleListAsync",
        "note": "원고함 기발행 글 자동 중복 차단기 대조용 — blog.naver.com/woorirealestate__ 기발행 제목",
        "syncedAt": synced,
        "syncedDateKst": now.strftime("%Y-%m-%d %H:%M"),
        "count": len(items),
        "requested": count,
        "pagesFetched": pages_fetched,
        "totalBlogPosts": total_count,
        "oldestDate": dates[0] if dates else "",
        "newestDate": dates[-1] if dates else "",
        "posts": items,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="네이버 블로그 기발행 제목 목록 동기화")
    ap.add_argument("--count", type=int, default=210, help="수집할 최근 글 수 (기본 210)")
    ap.add_argument("--all", action="store_true", help="전체 글 수집 (count 무시)")
    ap.add_argument("--page-size", type=int, default=PAGE_SIZE, help="페이지당 글 수 (네이버 최대 30)")
    ap.add_argument("--delay", type=float, default=0.2, help="페이지 사이 대기(초)")
    ap.add_argument("--timeout", type=int, default=20, help="요청 타임아웃(초)")
    ap.add_argument("--out", default=str(OUT), help="출력 JSON 경로")
    ap.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 요약만 출력")
    args = ap.parse_args(argv)

    # --all 이면 먼저 전체 건수를 확인해 그만큼 요청
    count = args.count
    if args.all:
        count = 100000
    try:
        data = collect(count, page_size=min(30, max(1, args.page_size)), delay=args.delay, timeout=args.timeout)
    except Exception as exc:
        print(f"오류: 블로그 목록을 불러오지 못했습니다 — {exc}", file=sys.stderr)
        return 1

    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    print(
        f"수집 {data['count']}건 · 페이지 {data['pagesFetched']} · "
        f"기간 {data['oldestDate']} ~ {data['newestDate']} · 전체 {data['totalBlogPosts']}건 중"
    )
    if data["count"] < min(150, count):
        print("⚠️ 수집 건수가 150건 미만입니다 — 네이버 응답 형식이 바뀌었는지 확인하세요.", file=sys.stderr)
    if not args.dry_run:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"저장 완료: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
