#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🛡️ 썸네일 중복 차단 검사기 (2026-12-19)

썸네일이 거의 다 똑같아 보이던 원인은 두 가지였다.
  ① 같은 아파트 배경 사진을 글마다 다시 씀 (기본 fallback 사진 포함)
  ② 레이아웃이 전부 '상단 흰 글씨 + 가운데 검정 박스 노란 글씨' 하나

이 스크립트는 저장소의 실제 썸네일 파일을 읽어 아래를 검사한다.

  · 파일 해시(SHA-256)가 완전히 같은 썸네일이 두 편 이상 있는가
  · 지각 해시(dHash)가 사실상 같은 그림인 썸네일이 있는가 (임계값 이하)
  · 배경 사진을 앞뒤 10편 안에서 다시 썼는가 (파일 해시·지각 해시)
  · 같은 템플릿이 연속 두 편에 나오는가 (posts/thumb_registry.json 기준)
  · index.json 이 가리키는 썸네일 파일이 실제로 있는가

사용법 (저장소 루트에서)
    python3 scripts/thumb_guard.py --build     # thumb_registry.json 다시 만들기
    python3 scripts/thumb_guard.py             # 검사만 (문제 있으면 exit 1)
    python3 scripts/thumb_guard.py --json      # JSON 결과
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "posts" / "index.json"
REGISTRY = ROOT / "posts" / "thumb_registry.json"

DUP_DHASH = 4       # 썸네일 지각 해시가 이 거리 이하면 같은 그림으로 본다
BG_DHASH = 8        # 배경 사진 지각 해시 임계값
BG_WINDOW = 10      # 배경 재사용 금지 범위(앞뒤 10편)
TEMPLATES = ("map", "magazine", "split", "chart")

BLOCKED_BACKGROUNDS = {
    "downloads/apt-bg-day.png",
    "downloads/thumb-bg.png",
    "downloads/thumb-tenanted-apt.png",
    "assets/magazine-bg/01-apt-day.jpg",
}


# ---------------------------------------------------------------------------
# 해시
# ---------------------------------------------------------------------------
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash(path: Path, n: int = 8) -> int:
    """지각 해시(difference hash) — 크기·압축이 달라도 같은 그림이면 가깝다."""
    with Image.open(path) as im:
        g = im.convert("L").resize((n + 1, n), Image.LANCZOS)
        px = list(g.tobytes())
    bits = 0
    k = 0
    for y in range(n):
        row = y * (n + 1)
        for x in range(n):
            if px[row + x] > px[row + x + 1]:
                bits |= 1 << k
            k += 1
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


# ---------------------------------------------------------------------------
# 색인
# ---------------------------------------------------------------------------
def load_index() -> list[dict]:
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("posts/index.json 형식이 배열이 아닙니다")
    return data


def thumb_of(post: dict) -> str | None:
    imgs = post.get("images") or []
    for img in imgs:
        name = str(img.get("filename") or img.get("url") or "")
        if "thumb" in name.lower():
            return str(img.get("url") or "")
    return str(imgs[0].get("url")) if imgs else None


def load_registry() -> dict:
    if REGISTRY.is_file():
        try:
            return json.loads(REGISTRY.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"version": 1, "posts": {}}


# ---------------------------------------------------------------------------
# 검사
# ---------------------------------------------------------------------------
def audit(root: Path = ROOT) -> dict:
    posts = load_index()
    reg = load_registry().get("posts", {})
    rows = []
    problems: dict[str, list[tuple[str, str]]] = {}

    for idx, post in enumerate(posts):
        slug = str(post.get("slug") or "")
        url = thumb_of(post)
        entry = reg.get(slug, {})
        row = dict(slug=slug, idx=idx, date=post.get("date") or "", url=url,
                   template=entry.get("template"),
                   bg_id=entry.get("bg_id"), bg_sha=entry.get("bg_sha256"),
                   bg_hash=entry.get("bg_dhash"),
                   thumb_sha=None, thumb_hash=None)
        if url:
            path = root / url
            if path.is_file() and path.stat().st_size > 0:
                row["thumb_sha"] = sha256(path)
                row["thumb_hash"] = dhash(path)
            else:
                problems.setdefault(slug, []).append(("fail", f"썸네일 파일 없음: {url}"))
        else:
            problems.setdefault(slug, []).append(("fail", "index.json 에 썸네일 이미지가 없음"))
        rows.append(row)

    # 1) 완전히 같은 파일
    by_sha: dict[str, list[str]] = {}
    for r in rows:
        if r["thumb_sha"]:
            by_sha.setdefault(r["thumb_sha"], []).append(r["slug"])
    for sha, slugs in by_sha.items():
        if len(slugs) > 1:
            for s in slugs:
                problems.setdefault(s, []).append(
                    ("fail", f"썸네일 파일이 완전히 같음: {', '.join(x for x in slugs if x != s)}"))

    # 2) 사실상 같은 그림
    for i, a in enumerate(rows):
        if a["thumb_hash"] is None:
            continue
        for b in rows[i + 1:]:
            if b["thumb_hash"] is None:
                continue
            dist = hamming(a["thumb_hash"], b["thumb_hash"])
            if dist <= DUP_DHASH:
                problems.setdefault(a["slug"], []).append(
                    ("fail", f"썸네일이 사실상 같음(거리 {dist}): {b['slug']}"))
                problems.setdefault(b["slug"], []).append(
                    ("fail", f"썸네일이 사실상 같음(거리 {dist}): {a['slug']}"))

    # 3) 배경 재사용 (앞뒤 10편) — registry 의 bg_id·bg_sha256·bg_dhash 로 본다
    for i, a in enumerate(rows):
        if not a["bg_id"] and not a["bg_sha"]:
            continue
        if a["bg_id"] in BLOCKED_BACKGROUNDS:
            problems.setdefault(a["slug"], []).append(
                ("fail", f"기본(fallback) 배경 사용: {a['bg_id']}"))
        for b in rows[max(0, i - BG_WINDOW):i] + rows[i + 1:i + 1 + BG_WINDOW]:
            same_id = a["bg_id"] and a["bg_id"] == b["bg_id"]
            same_sha = a["bg_sha"] and a["bg_sha"] == b["bg_sha"]
            near = (a["bg_hash"] is not None and b["bg_hash"] is not None
                    and hamming(a["bg_hash"], b["bg_hash"]) <= BG_DHASH)
            if same_id or same_sha or near:
                problems.setdefault(a["slug"], []).append(
                    ("fail", f"최근 10편과 같은 배경({a['bg_id'] or a['bg_sha'][:8]}): {b['slug']}"))

    # 4) 템플릿 연속 배치 (index 순서 = 목록에 보이는 순서)
    for i in range(1, len(rows)):
        if rows[i]["template"] and rows[i]["template"] == rows[i - 1]["template"]:
            problems.setdefault(rows[i]["slug"], []).append(
                ("fail", f"앞 글과 같은 썸네일 템플릿({rows[i]['template']}): {rows[i-1]['slug']}"))

    unregistered = [r["slug"] for r in rows if not r["template"]]
    return dict(rows=rows, problems=problems, unregistered=unregistered)


def vector_id(spec: dict) -> str:
    """사진을 쓰지 않는 템플릿의 '배경' 식별자 — 레이아웃+팔레트(+대상) 조합."""
    tpl = spec["template"]
    pal = spec["palette"]
    if tpl == "chart":
        return f"chart:{spec['chart']['kind']}:{pal}"
    if tpl == "map":
        target = spec.get("map", {}).get("targets") or spec.get("route")
        return f"map:{pal}:{target}"
    return f"{tpl}:{spec.get('variant', 'cards')}:{pal}"


def build() -> dict:
    """thumbgen.SPECS 와 실제 파일에서 registry 를 만든다."""
    import importlib.util

    spec_path = Path(__file__).resolve().parent / "thumbgen.py"
    spec = importlib.util.spec_from_file_location("thumbgen", spec_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    old = load_registry().get("posts", {})
    posts = {p.get("slug"): p for p in load_index()}
    out = {}
    for s in mod.SPECS:
        url = thumb_of(posts.get(s["slug"], {}))
        bg = s.get("bg")
        bg_path = None
        if bg:
            bg_path = Path(bg["path"])
            if not bg_path.is_absolute():
                bg_path = ROOT / bg_path
        rec = dict(template=s["template"], palette=s["palette"],
                   variant=s.get("variant"),
                   bg_id=bg["id"] if bg else vector_id(s),
                   thumb_url=url)
        if bg_path and bg_path.is_file():
            rec["bg_sha256"] = sha256(bg_path)
            rec["bg_dhash"] = dhash(bg_path)
        if url and (ROOT / url).is_file():
            rec["thumb_sha256"] = sha256(ROOT / url)
            rec["thumb_dhash"] = dhash(ROOT / url)
        out[s["slug"]] = rec
    # 기존 글(이번 개편 대상 아님)은 이전 기록을 그대로 둔다
    for slug, rec in old.items():
        out.setdefault(slug, rec)
    data = dict(version=1, generator="scripts/thumbgen.py", posts=out)
    REGISTRY.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="썸네일 중복 차단 검사기")
    ap.add_argument("--build", action="store_true", help="posts/thumb_registry.json 다시 만들기")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.build:
        data = build()
        print(f"registry 갱신: {len(data['posts'])}편 → {REGISTRY.relative_to(ROOT)}")

    result = audit()
    problems = result["problems"]
    fails = {s: [m for lvl, m in v if lvl == "fail"] for s, v in problems.items()}
    fails = {s: v for s, v in fails.items() if v}

    if args.json:
        print(json.dumps(dict(total=len(result["rows"]),
                              fails=fails,
                              unregistered=result["unregistered"]),
                         ensure_ascii=False, indent=2))
    else:
        print("🛡️ 썸네일 중복 차단 검사")
        print(f"   대상 {len(result['rows'])}편 · 템플릿 {', '.join(TEMPLATES)}")
        print("=" * 72)
        if not fails:
            print("✅ 중복·연속 배치 문제 없음")
        for slug, msgs in fails.items():
            print(f"❌ {slug}")
            for m in msgs:
                print(f"     · {m}")
        if result["unregistered"]:
            print(f"ℹ️ 템플릿 미등록(이전 글) {len(result['unregistered'])}편: "
                  f"{', '.join(result['unregistered'][:6])}{' …' if len(result['unregistered']) > 6 else ''}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
