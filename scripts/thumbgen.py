#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🖼️ 우리부동산 블로그 썸네일 생성기 — 4종 템플릿 (2026-12-19 개편)

썸네일이 전부 '상단 흰 글씨 + 가운데 검정 박스 노란 글씨'로 보이던 문제를 없애려고
서로 완전히 다른 4가지 레이아웃을 번갈아 쓴다.

  ① map       지도·구역·노선 그래픽형 — 밝은 지도 위 대상 지역만 색으로 강조, 흰 정보 칩
  ② magazine  밝은 매거진 화이트/그린 카드형 — 사진 없이 굵은 타이포 + 숫자 카드, 어두운 오버레이 없음
  ③ split     좌우·상하 분할형 — 사진 영역과 컬러 텍스트 패널을 깔끔하게 분리
  ④ chart     데이터·차트형 — 막대·꺾은선·타임라인으로 숫자 추세를 그대로 보여 줌

원칙
  · 기본 아파트 사진(fallback) 재사용 금지 — 배경은 글마다 다르게 지정한다(BLOCKED_BACKGROUNDS).
  · 같은 배경을 앞뒤 10편 안에서 다시 쓰지 않는다(생성 전 validate_specs 가 막는다).
  · 같은 템플릿이 연속 두 편에 나오지 않게 배치한다.
  · 900×900, 모바일 목록의 작은 썸네일에서도 읽히도록 큰 글씨·짧은 문장만 쓴다.

사용법 (저장소 루트에서)
    python3 scripts/thumbgen.py --list                 # 배정된 편·템플릿 보기
    python3 scripts/thumbgen.py --all                  # posts/<slug>/thumb.png 전부 생성
    python3 scripts/thumbgen.py --post <slug>          # 한 편만
    python3 scripts/thumbgen.py --post <slug> --out /tmp/x.png
    python3 scripts/thumbgen.py --samples <dir>        # 템플릿 대표 4장 생성
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
S = 900
FONT_DIR = Path("/workspace/assets/fonts")
F_BLACK = FONT_DIR / "Pretendard-Black.otf"
F_XBOLD = FONT_DIR / "Pretendard-ExtraBold.otf"
F_SEMI = FONT_DIR / "Pretendard-SemiBold.otf"
GEO_PATH = ROOT / "assets" / "geo" / "skorea_municipalities_geo_simple.json"
REGISTRY = ROOT / "posts" / "thumb_registry.json"

WM = "© 우리부동산 김소장"

# ---------------------------------------------------------------------------
# 색 — 템플릿마다, 같은 템플릿 안에서도 글마다 다른 팔레트를 쓴다
# ---------------------------------------------------------------------------
PALETTES = {
    "ocean": dict(ink=(10, 30, 56), accent=(20, 92, 190), soft=(214, 232, 252),
                  paper=(248, 251, 255), paper2=(224, 238, 252), muted=(92, 112, 136)),
    "navy": dict(ink=(9, 24, 46), accent=(28, 58, 110), soft=(220, 230, 246),
                 paper=(250, 251, 254), paper2=(230, 236, 247), muted=(96, 110, 132)),
    "forest": dict(ink=(12, 44, 34), accent=(13, 122, 86), soft=(208, 240, 224),
                   paper=(250, 253, 250), paper2=(224, 243, 232), muted=(86, 112, 100)),
    "mint": dict(ink=(10, 48, 44), accent=(10, 138, 124), soft=(204, 242, 236),
                 paper=(249, 253, 252), paper2=(220, 243, 238), muted=(84, 112, 108)),
    "lime": dict(ink=(28, 48, 18), accent=(84, 138, 30), soft=(230, 244, 206),
                 paper=(252, 253, 248), paper2=(238, 246, 220), muted=(104, 116, 88)),
    "coral": dict(ink=(62, 22, 18), accent=(206, 62, 48), soft=(255, 226, 218),
                  paper=(255, 251, 249), paper2=(253, 230, 222), muted=(132, 98, 90)),
    "red": dict(ink=(52, 14, 20), accent=(184, 32, 52), soft=(252, 222, 226),
                paper=(255, 250, 251), paper2=(250, 226, 230), muted=(126, 92, 98)),
    "slate": dict(ink=(18, 24, 34), accent=(44, 62, 88), soft=(224, 230, 240),
                  paper=(250, 251, 253), paper2=(228, 233, 242), muted=(100, 110, 128)),
    "violet": dict(ink=(32, 24, 62), accent=(84, 62, 176), soft=(230, 224, 250),
                   paper=(251, 250, 255), paper2=(234, 229, 250), muted=(108, 100, 132)),
    "amber": dict(ink=(54, 34, 8), accent=(184, 116, 10), soft=(252, 236, 202),
                  paper=(255, 252, 246), paper2=(250, 238, 212), muted=(126, 106, 74)),
    "teal": dict(ink=(8, 40, 48), accent=(12, 110, 130), soft=(206, 238, 244),
                 paper=(249, 253, 254), paper2=(222, 241, 246), muted=(84, 108, 116)),
}

TEMPLATE_LABEL = {
    "map": "① 지도·구역 그래픽형",
    "magazine": "② 매거진 화이트/그린 카드형",
    "split": "③ 좌우·상하 분할형",
    "chart": "④ 실사·데이터 차트형",
}

# 배경으로 쓰면 안 되는 기본(fallback) 아파트 사진 — 어느 글에서든 재사용 금지
BLOCKED_BACKGROUNDS = {
    "downloads/apt-bg-day.png",
    "downloads/thumb-bg.png",
    "downloads/thumb-tenanted-apt.png",
    "assets/magazine-bg/01-apt-day.jpg",
}

# ---------------------------------------------------------------------------
# 공통 도우미
# ---------------------------------------------------------------------------
_fc: dict = {}


def font(size: int, bold: str = "semi") -> ImageFont.FreeTypeFont:
    key = (int(size), bold)
    if key not in _fc:
        path = {"black": F_BLACK, "xbold": F_XBOLD, "semi": F_SEMI}[bold]
        _fc[key] = ImageFont.truetype(str(path), int(size))
    return _fc[key]


def tlen(d, text, size, bold="black", stroke=0):
    return d.textlength(text, font=font(size, bold)) + stroke * 2


def fit(d, text, size, max_w, bold="black", stroke=0, min_size=13):
    while size > min_size and tlen(d, text, size, bold, stroke) > max_w:
        size -= 1
    return size


def rich_parts(text):
    out = []
    for chunk in re.split(r"(\{[^}]*\})", text):
        if not chunk:
            continue
        if chunk.startswith("{") and chunk.endswith("}"):
            out.append((chunk[1:-1], True))
        else:
            out.append((chunk, False))
    return out


def plain(text):
    return text.replace("{", "").replace("}", "")


def rich_len(d, text, size, bold="black", stroke=0):
    return sum(tlen(d, t, size, bold, stroke) for t, _ in rich_parts(text))


def fit_rich(d, text, size, max_w, bold="black", stroke=0, min_size=13):
    while size > min_size and rich_len(d, text, size, bold, stroke) > max_w:
        size -= 1
    return size


def draw_rich(d, xy, text, size, base, accent, bold="black", stroke=0, stroke_fill=None):
    x, y = xy
    for chunk, hot in rich_parts(text):
        col = accent if hot else base
        d.text((x, y), chunk, font=font(size, bold), fill=col, anchor="la",
               stroke_width=stroke, stroke_fill=stroke_fill or col)
        x += tlen(d, chunk, size, bold, stroke)


def head_size(d, lines, max_size, max_w, min_size=30):
    return min(fit_rich(d, h, max_size, max_w, "black", min_size=min_size) for h in lines)


def draw_head(d, xy, lines, size, base, accent, line_h=None):
    x, y = xy
    lh = line_h or int(size * 1.16)
    for i, line in enumerate(lines):
        draw_rich(d, (x, y + i * lh), line, size, base, accent, "black")
    return y + len(lines) * lh


def cover(img, w, h, fy=0.42, fx=0.5):
    iw, ih = img.size
    scale = max(w / iw, h / ih)
    nw, nh = int(iw * scale + 0.5), int(ih * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = int((nw - w) * fx)
    top = int((nh - h) * fy)
    return img.crop((left, top, left + w, top + h))


def card(img, box, radius=24, fill=(255, 255, 255, 250), outline=None, width=2, shadow=8):
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + shadow, box[2], box[3] + shadow),
                                             radius=radius, fill=(16, 32, 52, 44))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def pill(img, xy, text, bg, fg, size=24, pad_x=20, pad_y=10, bold="xbold"):
    d = ImageDraw.Draw(img)
    w = tlen(d, text, size, bold)
    x, y = xy
    box = (x, y, x + w + pad_x * 2, y + size + pad_y * 2)
    d.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=bg)
    d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 1), text, font=font(size, bold),
           fill=fg, anchor="mm")
    return box


def watermark(img, color, xy=(852, 860), anchor="rm", size=23):
    ImageDraw.Draw(img).text(xy, WM, font=font(size, "xbold"), fill=color, anchor=anchor)


def paper_bg(pal, grid=True, glow=True):
    bg = Image.new("RGB", (S, S), pal["paper"])
    d = ImageDraw.Draw(bg)
    for y in range(S):
        t = y / (S - 1)
        d.line((0, y, S, y), fill=tuple(int(pal["paper"][i] + (pal["paper2"][i] - pal["paper"][i]) * t)
                                       for i in range(3)))
    img = bg.convert("RGBA")
    if glow:
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((S * 0.42, -S * 0.38, S * 1.48, S * 0.62),
                                  fill=pal["soft"] + (170,))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(72)))
    if grid:
        g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        for x in range(0, S, 60):
            gd.line((x, 0, x, S), fill=pal["accent"] + (14,), width=1)
        for y in range(0, S, 60):
            gd.line((0, y, S, y), fill=pal["accent"] + (14,), width=1)
        img.alpha_composite(g)
    return img


def header(img, spec, pal, y_badge=30):
    d = ImageDraw.Draw(img)
    d.text((48, 40), spec["kicker"], font=font(fit(d, spec["kicker"], 23, 560, "semi"), "semi"),
           fill=pal["muted"], anchor="la")
    if spec.get("badge"):
        txt = spec["badge"]
        size = fit(d, txt, 24, 300, "xbold")
        w = tlen(d, txt, size, "xbold")
        box = (848 - w - 38, y_badge, 852, y_badge + 50)
        d.rounded_rectangle(box, radius=25, fill=pal["accent"])
        d.text((box[0] + (box[2] - box[0]) / 2, box[1] + 26), txt, font=font(size, "xbold"),
               fill=(255, 255, 255), anchor="mm")


# ---------------------------------------------------------------------------
# ② 매거진 카드형
# ---------------------------------------------------------------------------
def render_magazine(spec):
    pal = PALETTES[spec["palette"]]
    variant = spec.get("variant", "cards")
    img = paper_bg(pal, grid=False, glow=False)
    d = ImageDraw.Draw(img)

    d.rectangle((0, 0, S, 12), fill=pal["accent"])
    d.rounded_rectangle((-40, 716, S + 40, S + 40), radius=46, fill=pal["soft"] + (255,))
    header(img, spec, pal)

    d = ImageDraw.Draw(img)
    head = spec["head"]
    size = head_size(d, head, 96, 806)
    y = draw_head(d, (48, 108), head, size, pal["ink"], pal["accent"])
    y += 12
    d.rounded_rectangle((48, y, 158, y + 9), radius=4, fill=pal["accent"])
    y += 24
    for sub in (spec.get("subs") or [])[:2]:
        d2 = ImageDraw.Draw(img)
        ss = fit(d2, sub, 27, 806, "semi")
        d2.text((48, y), sub, font=font(ss, "semi"), fill=pal["muted"])
        y += int(ss * 1.4)
    y += 8

    if variant == "cards":
        stats = spec.get("stats") or []
        top = max(y + 10, 392)
        gap, x0 = 16, 48
        cw = (S - x0 * 2 - gap * (len(stats) - 1)) / max(1, len(stats))
        for i, (label, value) in enumerate(stats):
            cx = x0 + i * (cw + gap)
            card(img, (cx, top, cx + cw, top + 150), radius=20, fill=(255, 255, 255, 252),
                 outline=pal["soft"], width=3, shadow=6)
            d = ImageDraw.Draw(img)
            vs = fit(d, value, 40, cw - 26, "black")
            d.text((cx + cw / 2, top + 60), value, font=font(vs, "black"),
                   fill=pal["accent"], anchor="mm")
            d.text((cx + cw / 2, top + 112), label, font=font(21, "semi"),
                   fill=pal["muted"], anchor="mm")

    elif variant == "big":
        d = ImageDraw.Draw(img)
        hero = spec["hero"]
        label = spec.get("hero_label", "")
        ly = max(y + 4, 300)
        d.text((48, ly), label, font=font(fit(d, label, 26, 806, "semi"), "semi"), fill=pal["muted"])
        hy = ly + 46
        hs = fit(d, hero, 96, 806, "black")
        d.text((48, hy), hero, font=font(hs, "black"), fill=pal["accent"])
        rule = hy + int(hs * 1.22)
        d.line((48, rule, S - 48, rule), fill=pal["soft"], width=5)
        ry = rule + 24
        pairs = (spec.get("stats") or [])[:2]
        colw = (S - 96) / max(1, len(pairs))
        for i, (label2, value) in enumerate(pairs):
            cx = 48 if i == 0 else 48 + colw + 8
            d.text((cx, ry), label2, font=font(23, "semi"), fill=pal["muted"])
            vs = fit(d, value, 36, colw - 12, "xbold")
            d.text((cx, ry + 32), value, font=font(vs, "xbold"), fill=pal["ink"])
        ry += 78 if pairs else 0

    else:  # list
        rows = spec.get("stats") or []
        ry = max(y + 14, 380)
        for label3, value in rows:
            d.line((48, ry, 852, ry), fill=pal["soft"], width=3)
            d.text((48, ry + 20), label3, font=font(26, "semi"), fill=pal["ink"])
            vs = fit(d, value, 38, 470, "black")
            d.text((852, ry + 17), value, font=font(vs, "black"), fill=pal["accent"], anchor="ra")
            ry += 80
        d.line((48, ry, 852, ry), fill=pal["soft"], width=3)

    d = ImageDraw.Draw(img)
    if spec.get("hook"):
        hk = spec["hook"]
        hs2 = fit(d, hk, 38, 760, "black")
        d.rounded_rectangle((44, 656, 52, 656 + hs2 + 8), radius=4, fill=pal["accent"])
        d.text((68, 658), hk, font=font(hs2, "black"), fill=pal["ink"])

    if spec.get("foot"):
        d.text((48, 838), spec["foot"], font=font(fit(d, spec["foot"], 21, 640, "semi"), "semi"),
               fill=pal["muted"], anchor="la")
    watermark(img, pal["muted"], xy=(852, 872))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# ③ 분할형 (사진 + 컬러 패널)
# ---------------------------------------------------------------------------
def render_split(spec):
    pal = PALETTES[spec["palette"]]
    path = Path(spec["bg"]["path"])
    if not path.is_absolute():
        path = ROOT / path
    photo = Image.open(path).convert("RGB")
    variant = spec.get("variant", "right")
    img = Image.new("RGBA", (S, S), pal["paper"])
    fy = spec.get("fy", 0.42)

    if variant in ("right", "left"):
        pw = 430
        if variant == "right":
            img.paste(cover(photo, pw, S, fy), (0, 0))
            panel = (pw, 0, S, S)
            tx, maxw = panel[0] + 40, panel[2] - panel[0] - 78
            ty = 104
        else:
            img.paste(cover(photo, S - pw, S, fy), (pw, 0))
            panel = (0, 0, pw, S)
            tx, maxw = 40, panel[2] - 78
            ty = 104
        d = ImageDraw.Draw(img)
        d.rectangle(panel, fill=pal["ink"])
        edge = tuple(int(c + (255 - c) * 0.55) for c in pal["accent"])
        d.rectangle((panel[0], 0, panel[0] + 10, S) if variant == "right"
                    else (panel[2] - 10, 0, panel[2], S), fill=edge)
        # 패널 안 옅은 원형 장식
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((panel[0] - 160, S * 0.62, panel[2] + 60, S * 1.25),
                                     fill=pal["accent"] + (120,))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(50)))
        if spec.get("badge"):
            pill(img, (tx, ty), spec["badge"], pal["accent"], (255, 255, 255), size=22)
            ty += 70
        d = ImageDraw.Draw(img)
        head = spec["head"]
        size = head_size(d, head, 66, maxw, min_size=26)
        ty = draw_head(d, (tx, ty), head, size, (255, 255, 255), pal["soft"]) + 16
        d = ImageDraw.Draw(img)
        for sub in (spec.get("subs") or [])[:3]:
            s = fit(d, sub, 24, maxw, "semi")
            d.text((tx, ty), sub, font=font(s, "semi"), fill=(224, 232, 242))
            ty += int(s * 1.55)
        if spec.get("hero"):
            hy = max(ty + 40, 470)
            d.text((tx, hy), spec.get("hero_label", ""), font=font(23, "semi"), fill=(170, 188, 210))
            hsz = fit(d, spec["hero"], 96, maxw, "black")
            d.text((tx, hy + 34), spec["hero"], font=font(hsz, "black"), fill=pal["soft"])
        if spec.get("foot"):
            d.text((tx, 812), spec["foot"], font=font(fit(d, spec["foot"], 22, maxw, "xbold"), "xbold"),
                   fill=pal["soft"])
        watermark(img, (196, 208, 224), xy=(848, 872))

    else:
        ph = 520 if variant == "top" else 392
        if variant == "top":
            img.paste(cover(photo, S, ph, spec.get("fy2", 0.5)), (0, 0))
            panel = (0, ph, S, S)
            d = ImageDraw.Draw(img)
            d.rectangle(panel, fill=pal["ink"])
            d.rectangle((0, ph, S, ph + 10), fill=tuple(int(c + (255 - c) * 0.55) for c in pal["accent"]))
            ty = ph + 44
        else:
            img.paste(cover(photo, S, S - ph, spec.get("fy2", 0.5)), (0, ph))
            panel = (0, 0, S, ph)
            d = ImageDraw.Draw(img)
            d.rectangle(panel, fill=pal["ink"])
            d.rectangle((0, ph - 10, S, ph), fill=tuple(int(c + (255 - c) * 0.55) for c in pal["accent"]))
            ty = 48
        if spec.get("badge"):
            pill(img, (48, ty), spec["badge"], pal["accent"], (255, 255, 255), size=22)
            ty += 68
        d = ImageDraw.Draw(img)
        head = spec["head"]
        size = head_size(d, head, 62 if variant == "top" else 60, 804, min_size=26)
        ty = draw_head(d, (48, ty), head, size, (255, 255, 255), pal["soft"]) + 12
        d = ImageDraw.Draw(img)
        for sub in (spec.get("subs") or [])[:2]:
            s = fit(d, sub, 24, 804, "semi")
            d.text((48, ty), sub, font=font(s, "semi"), fill=(224, 232, 242))
            ty += int(s * 1.5)
        if spec.get("hero") and variant == "top":
            d.text((760, ty + 6), spec["hero"], font=font(fit(d, spec["hero"], 54, 220, "black"), "black"),
                   fill=pal["soft"], anchor="ra")
        if spec.get("foot"):
            d.text((48, 828), spec["foot"], font=font(fit(d, spec["foot"], 22, 620, "xbold"), "xbold"),
                   fill=pal["soft"])
        watermark(img, (196, 208, 224), xy=(848, 872))

    if spec.get("photo_tag") and variant in ("right", "left", "top"):
        tx0 = 454 if variant == "left" else 24
        pill(img, (tx0, 24), spec["photo_tag"], (255, 255, 255, 235), pal["ink"], size=21)
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# ① 지도·구역·노선 그래픽형
# ---------------------------------------------------------------------------
_GEO = None


def geo():
    global _GEO
    if _GEO is None:
        _GEO = json.loads(GEO_PATH.read_text(encoding="utf-8"))
    return _GEO


def rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    if geom["type"] == "MultiPolygon":
        return [poly[0] for poly in geom["coordinates"]]
    return []


def centroid(feat):
    kx = math.cos(math.radians(37.45))
    sx = sy = sa = 0.0
    for r in rings(feat["geometry"]):
        rr = [(lon * kx, lat) for lon, lat in r]
        a = cx = cy = 0.0
        for i in range(len(rr)):
            x1, y1 = rr[i]
            x2, y2 = rr[(i + 1) % len(rr)]
            cr = x1 * y2 - x2 * y1
            a += cr
            cx += (x1 + x2) * cr
            cy += (y1 + y2) * cr
        a /= 2
        if abs(a) < 1e-12:
            continue
        sx += (cx / (6 * a)) * abs(a)
        sy += (cy / (6 * a)) * abs(a)
        sa += abs(a)
    return sx / sa / kx, sy / sa


VIEW_PREFIX = {"seoul": ("11",), "incheon": ("23",), "capital": ("11", "23", "31"),
               "seoul_incheon": ("11", "23"), "gg_south": ("31",)}


def build_map_view(img, box, view, targets, labels, pins, pal, radius=24, fill_box=True,
                   anchors=None):
    feats = geo()["features"]
    by_code = {f["properties"]["code"]: f for f in feats}
    prefixes = VIEW_PREFIX[view] if isinstance(view, str) else ()
    in_view = [f for f in feats if f["properties"]["code"].startswith(prefixes)]
    if isinstance(view, (list, tuple)):
        in_view = [f for f in feats if f["properties"]["code"] in set(view)]
    elif view == "gg_south":
        in_view = [f for f in in_view if centroid(f)[1] < 37.62]
    elif view in ("capital", "seoul_incheon"):
        # 옹진·강화 등 먼 섬은 빼고 수도권 본토만
        in_view = [f for f in in_view
                   if centroid(f)[1] > 36.95 and centroid(f)[0] > 126.45]
    elif view == "incheon":
        in_view = [f for f in in_view if f["properties"]["code"] not in ("23310", "23320")]

    # 화면 범위는 '보는 지역 전체'로 잡는다 — 대상만 크게 자르면 동네 모양을 알아보기 어렵다
    focus = [by_code[c] for c in targets if c in by_code] or in_view
    kx = math.cos(math.radians(37.45))
    xs, ys = [], []
    for f in in_view:
        for r in rings(f["geometry"]):
            for lon, lat in r:
                xs.append(lon * kx)
                ys.append(lat)
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    padx = (maxx - minx) * 0.03
    pady = (maxy - miny) * 0.04
    minx, maxx, miny, maxy = minx - padx, maxx + padx, miny - pady, maxy + pady

    # 카드 비율에 맞춰 창을 조절 — 지도가 카드 한가운데 작게 떠 보이지 않게
    bw0, bh0 = box[2] - box[0], box[3] - box[1]
    if fill_box and bw0 > 0 and bh0 > 0:
        aspect = bw0 / bh0
        fx, fy_ = [], []
        for f in focus:
            for r in rings(f["geometry"]):
                for lon, lat in r:
                    fx.append(lon * kx)
                    fy_.append(lat)
        fcx, fcy = (min(fx) + max(fx)) / 2, (min(fy_) + max(fy_)) / 2
        fw, fh = (max(fx) - min(fx)), (max(fy_) - min(fy_))
        w, h = maxx - minx, maxy - miny
        if w / h < aspect:
            need_h = w / aspect
            if need_h > fh * 1.9:
                lo, hi = fcy - need_h / 2, fcy + need_h / 2
                lo, hi = max(lo, miny), min(hi, maxy)
                if hi - lo < need_h:
                    lo = max(miny, hi - need_h)
                    hi = min(maxy, lo + need_h)
                miny, maxy = lo, hi
        else:
            need_w = h * aspect
            lo, hi = fcx - need_w / 2, fcx + need_w / 2
            lo, hi = max(lo, minx), min(hi, maxx)
            if hi - lo < need_w:
                lo = max(minx, hi - need_w)
                hi = min(maxx, lo + need_w)
            minx, maxx = lo, hi

    bw, bh = box[2] - box[0], box[3] - box[1]
    sc = min(bw / (maxx - minx), bh / (maxy - miny))
    ox = box[0] + (bw - (maxx - minx) * sc) / 2
    oy = box[1] + (bh - (maxy - miny) * sc) / 2

    def pr(lon, lat):
        return (ox + (lon * kx - minx) * sc, oy + (maxy - lat) * sc)

    layer = Image.new("RGBA", (S, S), (208, 226, 243, 255))  # 바다·배경 톤
    ld = ImageDraw.Draw(layer)
    step = max(0.02, round((maxx - minx) / 9, 3))
    lon = math.floor(minx / step) * step
    while lon < maxx:
        x, _ = pr(lon / kx, 37.5)
        ld.line((x, box[1], x, box[3]), fill=pal["accent"] + (20,), width=1)
        lon += step
    lat = math.floor(miny / step) * step
    while lat < maxy:
        _, y = pr(127.0, lat)
        ld.line((box[0], y, box[2], y), fill=pal["accent"] + (20,), width=1)
        lat += step

    target_codes = {f["properties"]["code"] for f in focus}
    for f in in_view:
        code = f["properties"]["code"]
        rs = rings(f["geometry"])
        if len(rs) > 1:  # 작은 섬 조각은 빼고 본토만 그린다
            def _box(r):
                xs_ = [p[0] for p in r]
                ys_ = [p[1] for p in r]
                return (max(xs_) - min(xs_)) * (max(ys_) - min(ys_))
            big = max(_box(r) for r in rs)
            rs = [r for r in rs if _box(r) > big * 0.04]
        for r in rs:
            pts = [pr(lon, lat) for lon, lat in r]
            if len(pts) < 3:
                continue
            if code in target_codes:
                ld.polygon(pts, fill=pal["accent"] + (205,))
                ld.line(pts + [pts[0]], fill=(255, 255, 255, 245), width=10, joint="curve")
                ld.line(pts + [pts[0]], fill=pal["accent"] + (255,), width=4, joint="curve")
            else:
                ld.polygon(pts, fill=(238, 243, 250, 245))
                ld.line(pts + [pts[0]], fill=(163, 186, 212, 255), width=2, joint="curve")

    for code, text in labels.items():
        f = by_code.get(code)
        if not f:
            continue
        x, y = pr(*centroid(f))
        if not (box[0] + 16 < x < box[2] - 16 and box[1] + 26 < y < box[3] - 26):
            continue
        size = 30
        while tlen(ld, text, size, "black") > 210 and size > 18:
            size -= 1
        tw_ = tlen(ld, text, size, "black")
        cy = y - 34
        ld.rounded_rectangle((x - tw_ / 2 - 16, cy - size / 2 - 10, x + tw_ / 2 + 16, cy + size / 2 + 10),
                             radius=(size + 20) / 2, fill=pal["accent"] + (255,))
        ld.text((x, cy), text, font=font(size, "black"), fill=(255, 255, 255), anchor="mm")

    for code, text in (anchors or {}).items():
        f = by_code.get(code)
        if not f:
            continue
        x, y = pr(*centroid(f))
        if not (box[0] + 10 < x < box[2] - 10 and box[1] + 10 < y < box[3] - 10):
            continue
        ld.text((x, y), text, font=font(22, "xbold"), fill=(120, 134, 152), anchor="mm",
                stroke_width=3, stroke_fill=(255, 255, 255))

    for code in pins:
        f = by_code.get(code)
        if not f:
            continue
        x, y = pr(*centroid(f))
        if not (box[0] + 24 < x < box[2] - 24 and box[1] + 34 < y < box[3] - 24):
            continue
        py_ = y + (34 if labels else 0)
        ld.ellipse((x - 25, py_ - 25, x + 25, py_ + 25), fill=(255, 255, 255, 235))
        ld.ellipse((x - 16, py_ - 16, x + 16, py_ + 16), fill=pal["accent"] + (255,))
        ld.ellipse((x - 6, py_ - 6, x + 6, py_ + 6), fill=(255, 255, 255, 255))

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=radius, fill=255)
    layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", (S, S), 0), mask))
    img.alpha_composite(layer)


def draw_route(img, box, spec, pal):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=24, fill=(255, 255, 255, 253), outline=pal["soft"], width=2)
    stations = spec["route"]["stations"]
    n = len(stations)
    yline = y0 + (y1 - y0) * 0.5
    step = (x1 - x0 - 100) / (n - 1)
    d.line((x0 + 50, yline, x1 - 50, yline), fill=pal["accent"], width=15)
    d.line((x0 + 50, yline + 12, x1 - 50, yline + 12), fill=pal["accent"], width=5)
    for i, st in enumerate(stations):
        cx = x0 + 50 + i * step
        strong = st.get("on", True)
        r = 14 if strong else 10
        d.ellipse((cx - r - 5, yline - r - 5, cx + r + 5, yline + r + 5), fill=(255, 255, 255))
        d.ellipse((cx - r, yline - r, cx + r, yline + r),
                  fill=pal["accent"] if strong else (198, 208, 222))
        d.text((cx, yline - 52), st["name"], font=font(fit(d, st["name"], 25, 132, "black"), "black"),
               fill=pal["ink"], anchor="mm")
        if st.get("sub"):
            d.text((cx, yline + 44), st["sub"], font=font(fit(d, st["sub"], 19, 132, "semi"), "semi"),
                   fill=pal["muted"], anchor="mm")
    if spec["route"].get("phase"):
        d.text((x0 + 50, y0 + 32), spec["route"]["phase"], font=font(22, "xbold"),
               fill=pal["muted"], anchor="la")


def render_map(spec):
    pal = PALETTES[spec["palette"]]
    img = paper_bg(pal, grid=True, glow=False)
    header(img, spec, pal)

    d = ImageDraw.Draw(img)
    head = spec["head"]
    size = head_size(d, head, 78, 806)
    bottom = draw_head(d, (48, 96), head, size, pal["ink"], pal["accent"])

    top = bottom + 22
    panel = spec.get("map", {}).get("layout") == "panel"
    stats = spec.get("stats") or []

    if panel:
        box = (40, top, 502, 744)
    else:
        height = 300 if spec.get("route") else max(300, 700 - top)
        box = (40, top, 860, top + height)

    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(box, radius=24, fill=(16, 32, 52, 50))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(img).rounded_rectangle(box, radius=24, fill=(255, 255, 255, 255))

    if spec.get("route"):
        draw_route(img, (box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4), spec, pal)
    else:
        build_map_view(img, (box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4),
                       spec["map"]["view"], spec["map"]["targets"], spec.get("labels", {}),
                       spec["map"].get("pins", []), pal,
                       anchors=spec["map"].get("anchors"))

    d = ImageDraw.Draw(img)
    if panel:
        ry = top + 6
        for label, value in stats:
            d.rounded_rectangle((524, ry, 860, ry + 112), radius=20,
                                fill=(255, 255, 255, 250), outline=pal["soft"], width=2)
            d.text((548, ry + 30), value, font=font(fit(d, value, 40, 288, "black"), "black"),
                   fill=pal["accent"], anchor="la")
            d.text((548, ry + 76), label, font=font(21, "semi"), fill=pal["muted"], anchor="la")
            ry += 124
        cy = box[3]
    elif stats:
        cy = box[3] + 18
        gap = 14
        cw = (S - 80 - gap * (len(stats) - 1)) / len(stats)
        for i, (label, value) in enumerate(stats):
            cx = 40 + i * (cw + gap)
            d.rounded_rectangle((cx, cy, cx + cw, cy + 86), radius=18,
                                fill=(255, 255, 255, 250), outline=pal["soft"], width=2)
            d.text((cx + cw / 2, cy + 32), value, font=font(fit(d, value, 33, cw - 26, "black"), "black"),
                   fill=pal["accent"], anchor="mm")
            d.text((cx + cw / 2, cy + 64), label, font=font(20, "semi"), fill=pal["muted"], anchor="mm")
        cy += 86
    else:
        cy = box[3]

    if spec.get("hook"):
        if panel:
            d.text((524, 754), spec["hook"],
                   font=font(fit(d, spec["hook"], 27, 336, "xbold"), "xbold"), fill=pal["ink"], anchor="la")
        else:
            d.text((48, min(cy + 16, 822)), spec["hook"],
                   font=font(fit(d, spec["hook"], 28, 760, "xbold"), "xbold"), fill=pal["ink"], anchor="la")
    watermark(img, pal["muted"], xy=(852, 872))
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# ④ 데이터·차트형
# ---------------------------------------------------------------------------
def render_chart(spec):
    pal = PALETTES[spec["palette"]]
    img = paper_bg(pal, grid=True, glow=True)
    header(img, spec, pal)

    d = ImageDraw.Draw(img)
    head = spec["head"]
    size = head_size(d, head, 76, 806)
    bottom = draw_head(d, (48, 92), head, size, pal["ink"], pal["accent"])

    top = bottom + 20
    box = (40, top, 860, 744)
    card(img, box, radius=26, fill=(255, 255, 255, 252), outline=pal["soft"], width=2, shadow=8)
    d = ImageDraw.Draw(img)
    ch = spec["chart"]
    kind = ch["kind"]
    inner = (box[0] + 46, box[1] + 34, box[2] - 46, box[3] - 62)

    if kind == "bars":
        items = ch["items"]
        base_y = inner[3] - 44
        maxv = max(it[1] for it in items)
        gap = (inner[2] - inner[0]) / len(items)
        bw = min(148, gap * 0.52)
        for i, item in enumerate(items):
            label, value, unit = item[0], item[1], item[2]
            cx = inner[0] + gap * (i + 0.5)
            h = (base_y - inner[1] - 34) * (value / maxv)
            hot = i in ch.get("hot", [])
            d.rounded_rectangle((cx - bw / 2, base_y - h, cx + bw / 2, base_y), radius=10,
                                fill=pal["accent"] if hot else pal["soft"])
            txt = item[3] if len(item) > 3 else f"{value:g}{unit}"
            d.text((cx, base_y - h - 28), txt, font=font(fit(d, txt, 40, bw + 46, "black"), "black"),
                   fill=pal["accent"] if hot else pal["muted"], anchor="mm")
            d.text((cx, base_y + 28), label, font=font(fit(d, label, 24, gap - 8, "xbold"), "xbold"),
                   fill=pal["ink"], anchor="mm")
        d.line((inner[0], base_y, inner[2], base_y), fill=(202, 212, 226), width=2)

    elif kind == "line_down":
        pts = ch["points"]
        base_y = inner[3] - 40
        top_y = inner[1] + 46
        maxv = max(v for _, v, _ in pts) * 1.16
        minv = min(v for _, v, _ in pts) * 0.80
        gap = (inner[2] - inner[0] - 90) / max(1, len(pts) - 1)
        xy = []
        for i, (label, value, unit) in enumerate(pts):
            x = inner[0] + 45 + i * gap
            y = base_y - (base_y - top_y) * (value - minv) / (maxv - minv)
            xy.append((x, y, value, unit, label))
        d.line([(x, y) for x, y, *_ in xy], fill=pal["accent"], width=10, joint="curve")
        for x, y, value, unit, label in xy:
            d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=(255, 255, 255),
                      outline=pal["accent"], width=7)
            txt = f"{value:g}{unit}"
            d.text((x, y - 50), txt, font=font(fit(d, txt, 42, 250, "black"), "black"),
                   fill=pal["ink"], anchor="mm")
            d.text((x, base_y + 28), label, font=font(23, "xbold"), fill=pal["muted"], anchor="mm")
        if ch.get("delta"):
            mx = (xy[0][0] + xy[-1][0]) / 2
            my = (xy[0][1] + xy[-1][1]) / 2
            pill(img, (mx - 86, my - 34), ch["delta"], pal["accent"], (255, 255, 255), size=30)
        d.line((inner[0], base_y, inner[2], base_y), fill=(202, 212, 226), width=2)

    elif kind == "cross":
        base_y = inner[3] - 46
        maxv, minv = ch["max"], ch["min"]
        gap = (inner[2] - inner[0] - 130) / (len(ch["series"][0]["values"]) - 1)
        for series in ch["series"]:
            xy = []
            for i, value in enumerate(series["values"]):
                x = inner[0] + 65 + i * gap
                y = base_y - (base_y - inner[1] - 60) * (value - minv) / (maxv - minv)
                xy.append((x, y))
            if series.get("dash"):
                for i in range(len(xy) - 1):
                    (x1, y1), (x2, y2) = xy[i], xy[i + 1]
                    n = 18
                    for k in range(0, n, 2):
                        d.line((x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n,
                                x1 + (x2 - x1) * (k + 1) / n, y1 + (y2 - y1) * (k + 1) / n),
                               fill=pal["muted"], width=5)
            else:
                d.line(xy, fill=pal["accent"], width=9, joint="curve")
            for k, (x, y) in enumerate(xy):
                d.ellipse((x - 11, y - 11, x + 11, y + 11),
                          fill=pal["accent"] if not series.get("dash") else pal["muted"])
                if series.get("texts"):
                    if k == 0:
                        d.text((x - 18, y), series["texts"][k], font=font(24, "black"),
                               fill=pal["ink"], anchor="rm", stroke_width=3, stroke_fill=(255, 255, 255))
                    else:
                        d.text((x + 18, y), series["texts"][k], font=font(24, "black"),
                               fill=pal["ink"], anchor="lm", stroke_width=3, stroke_fill=(255, 255, 255))
        for i, lab in enumerate(ch["xlabels"]):
            x = inner[0] + 65 + i * gap
            d.text((x, base_y + 28), lab, font=font(24, "xbold"), fill=pal["muted"], anchor="mm")
        d.line((inner[0], base_y, inner[2], base_y), fill=(202, 212, 226), width=2)
        for i, (lab, col) in enumerate(ch["legend"]):
            lx = inner[0] + 10 + i * 300
            d.rounded_rectangle((lx, inner[1] + 6, lx + 34, inner[1] + 14), radius=4, fill=col)
            d.text((lx + 46, inner[1] - 4), lab, font=font(24, "xbold"), fill=pal["ink"])

    elif kind == "timeline":
        base_y = inner[1] + (inner[3] - inner[1]) * 0.52
        items = ch["items"]
        n = len(items)
        gap = (inner[2] - inner[0] - 40) / max(1, n - 1)
        d.line((inner[0] + 20, base_y, inner[2] - 20, base_y), fill=pal["soft"], width=12)
        for i, (date, label, hot) in enumerate(items):
            x = inner[0] + 20 + i * gap
            d.ellipse((x - 17, base_y - 17, x + 17, base_y + 17), fill=(255, 255, 255),
                      outline=pal["accent"], width=7)
            if hot:
                d.ellipse((x - 8, base_y - 8, x + 8, base_y + 8), fill=pal["accent"])
            d.text((x, base_y - 52), date, font=font(fit(d, date, 29, gap, "black"), "black"),
                   fill=pal["accent"] if hot else pal["ink"], anchor="mm")
            for k, ln in enumerate(label.split("\n")):
                d.text((x, base_y + 34 + k * 30),
                       ln, font=font(fit(d, ln, 22, gap, "semi"), "semi"), fill=pal["muted"], anchor="mm")

    elif kind == "steps":
        items = ch["items"]
        bh = min(88, (inner[3] - inner[1]) / len(items) - 14)
        for i, (label, value, hot) in enumerate(items):
            y = inner[1] + i * (bh + 14)
            d.rounded_rectangle((inner[0] + i * 26, y, inner[2], y + bh), radius=14,
                                fill=pal["accent"] if hot else pal["soft"])
            d.text((inner[0] + i * 26 + 26, y + bh / 2), label, font=font(26, "xbold"),
                   fill=(255, 255, 255) if hot else pal["ink"], anchor="lm")
            d.text((inner[2] - 26, y + bh / 2), value,
                   font=font(fit(d, value, 32, 300, "black"), "black"),
                   fill=(255, 255, 255) if hot else pal["accent"], anchor="rm")

    if ch.get("caption"):
        d.text((box[0] + 46, box[3] - 42), ch["caption"],
               font=font(fit(d, ch["caption"], 22, box[2] - box[0] - 92, "semi"), "semi"),
               fill=pal["muted"], anchor="la")

    if spec.get("hook"):
        d.text((48, box[3] + 24), spec["hook"],
               font=font(fit(d, spec["hook"], 30, 780, "xbold"), "xbold"), fill=pal["ink"], anchor="la")
    watermark(img, pal["muted"], xy=(852, 872))
    return img.convert("RGB")


RENDERERS = {"map": render_map, "magazine": render_magazine,
             "split": render_split, "chart": render_chart}

# ---------------------------------------------------------------------------
# 배정 — 발행 순서(날짜 → index 순서)대로 4종을 번갈아 쓴다
# ---------------------------------------------------------------------------
def sp(slug, template, palette, kicker, badge, head, **kw):
    d = dict(slug=slug, template=template, palette=palette, kicker=kicker, badge=badge, head=head)
    d.update(kw)
    return d


# 2026-12-21 LH 경기북부 청년 매입임대 — 지도 범위(서울 25개 구 + 경기북부 7개 시·인접 2개 시)
GG_NORTH_VIEW = [
        "11250", "11240", "11230", "11220", "11210", "11200", "11190", "11180", "11170", "11160", "11150", "11140", "11130", "11120", "11110", "11100", "11090", "11080", "11070", "11060", "11050", "11040", "11030", "11020", "11010",
        "31230", "31200", "31101", "31103", "31104", "31080", "31130", "31120", "31180", "31030", "31260",
    ]

SPECS = [
    # ── 12/21 (저녁·긴급) ────────────────────────────────────────────────────
    sp("2026-12-21-sh-mirinae9-823", "magazine", "ocean",
       "2026.12.21 · SH 제9차 장기전세주택2 미리내집", "역대 최대",
       ["서울 미리내집 823세대,", "{시세 56%}로 들어가는 법"], variant="big",
       subs=["신규 6개 단지 387세대 · 재공급 81개 단지 436세대"],
       hero="70%만", hero_label="분할납부 시 입주 때 내는 보증금 (시세 56% 이하)",
       stats=[("청약 2027.1.4~1.6", "SH 인터넷청약"), ("신규 6개 단지", "387세대")],
       hook="30%는 퇴거 때까지 유예 · 이자는 별도",
       foot="서울 거주 무주택 신혼부부 · 2026.12.21 공고"),

    # ── 12/21 (저녁) ─────────────────────────────────────────────────────────
    sp("2026-12-21-sadang21-redevelopment-cancel", "chart", "coral",
       "2026.12.21 · 동작구 사당21구역 신속통합기획 후보지 취소", "반대율 27%",
       ["반년 만에 {후보지 취소},", "빌라값은 먼저 뛰었습니다"],
       chart=dict(kind="bars", items=[("경계 공개 전 1년", 34, "건", "34건"), ("공개 후~취소 전", 80, "건", "80건")], hot=[1],
                  caption="아주경제 12/15 실거래 분석 · 구역 빌라 거래 건수"),
       hook="빌라 평균 4억2,488만 → 6억2,689만 (+47.5%)"),

    # ── 12/21 (오후 2편) ──────────────────────────────────────────────────────
    sp("2026-12-21-today-public-rental-4", "magazine", "forest",
       "2026.12.21 · 공공임대주택 4곳 접수 시작", "오늘 12/21",
       ["서울 매입임대 215호,", "{인터넷}으론 못 넣습니다"], variant="cards",
       subs=["주민센터 방문·등기우편만 받는 4곳"],
       stats=[("서울 매입임대", "215호"), ("동작 신혼부부", "4세대"), ("부천 행복주택", "420명")],
       hook="1순위 접수는 21~22일 이틀뿐", foot="서울 9개 구 · 시세 30% · 최장 30년"),

    # ── 12/21 ────────────────────────────────────────────────────────────────
    sp("2026-12-21-lh-gyeonggi-north-youth-rental", "map", "forest",
       "2026.12.21 · LH 경기북부 청년 매입임대 3차", "12/21 10시 접수",
       ["경기북부 청년임대 77호,", "{1순위만 100만 원 · 일반 200만 원}"],
       map=dict(view=GG_NORTH_VIEW,
                targets=["31230", "31200", "31101", "31103", "31104", "31080", "31130", "31120", "31180"],
                pins=["31230", "31200"],
                anchors={"31130": "남양주", "31120": "구리", "31180": "하남"}),
       labels={"31230": "김포 31", "31200": "파주 21", "31101": "고양 7", "31080": "동두천 6"},
       stats=[("모집", "77호"), ("예비입주자", "231명(3배수)"), ("접수 마감", "12/23 16:00")],
       hook="물량은 김포 31호 · 파주 21호에 67.5% 집중"),

    # ── 12/16 ────────────────────────────────────────────────────────────────
    sp("2026-12-16-urban-redev", "magazine", "forest",
       "2026.12.16 · 도시정비법 시행령 입법예고", "의견제출 1/25",
       ["녹지 3㎡→{2㎡}", "조건 못 채우면 그대로"], variant="list",
       subs=["소형주택 2/3 이상 지을 때만 완화"],
       stats=[("대상", "1,000세대 이상"), ("소형주택 비중", "2/3 이상"), ("완화 기간", "5년 한시")],
       hook="우리 조합은 해당될까?", foot="방재시설·조합설립 통지 기한도 바뀝니다"),

    sp("2026-12-16-gongsi-2027", "chart", "ocean",
       "2026.12.16 · 2027 공시가격(안)", "1/4 의견 마감",
       ["인천 공시지가", "{1.30%}만 올랐습니다"],
       chart=dict(kind="bars", items=[("전국", 3.64, "%", "3.64%"), ("서울", 5.37, "%", "5.37%"), ("인천", 1.30, "%", "1.30%")],
                  hot=[2], caption="표준지 공시지가 상승률 · 2027.1.1 기준(안)"),
       hook="공장·토지 보유세 얼마나 오를까?"),

    sp("2026-12-16-yongin-raon", "map", "navy",
       "2026.12.16 · 용인 반도체클러스터", "오늘 1순위",
       ["564세대 중", "일반공급 {20세대}"],
       map=dict(view="gg_south", targets=["31191"], pins=["31191"]), labels={"31191": "용인 처인"},
       stats=[("분양가", "5억2,130만~"), ("특별공급", "544세대"), ("당첨 발표", "12/23")],
       hook="전국 유주택자도 1순위, 넣어도 될까?"),

    sp("2026-12-16-ai-broker-edu", "split", "slate",
       "2026.12.28 · 공인중개사 무료 설명회", "12/28 19:00",
       ["AI가 쓴 매물 광고,", "그대로 올려도 될까?"], variant="right", fy=0.5,
       bg=dict(id="photo:office-interior", path="assets/thumb-bg/office-interior.jpg"),
       subs=["에듀윌 E스퀘어 · 유튜브 라이브", "광고 검수 책임은 중개사에게"],
       hero="무료", hero_label="참가비 0원 · 2시간 무료",
       foot="대장 조회부터 AI 직원 만들기까지"),

    sp("2026-12-16-seoul-84-decline", "magazine", "mint",
       "2026.12.16 · 서울 청약 쏠림", "국평 33억",
       ["국평 33억인데", "청약은 {59㎡}로 몰립니다"], variant="cards",
       stats=[("문래 84㎡", "18억 10.7:1"), ("경희궁 84㎡", "25억 6.5:1"), ("59㎡ 경쟁률", "67.23:1")],
       hook="비싼 국평, 왜 안 갈까?", foot="1~9월 서울 청약 79.8%가 60㎡ 이하"),

    sp("2026-12-16-forecast-2027", "chart", "forest",
       "2026.12.16 · 2027 집값 전망", "두 기관 전망",
       ["내년 수도권 매매 {3%}", "전세는 {4.5%}"],
       chart=dict(kind="bars", items=[("전국 매매", 2.0, "%", "2.0%"), ("수도권 매매", 3.0, "%", "3.0%"), ("전국 전세", 4.5, "%", "4.5%")],
                  hot=[2], caption="건산연 11/12 · 건정연 12/1 전망"),
       hook="전세가 더 오른다고 본 이유"),

    sp("2026-12-16-seoul-jeonse", "map", "violet",
       "2026.12.16 · 서울 아파트 전세", "96주 연속 ↑",
       ["국평 전세 5억 이하,", "이제 {도봉구} 하나"],
       map=dict(view="seoul", targets=["11100"], pins=["11100"], layout="panel"), labels={"11100": "도봉"},
       stats=[("전세지수", "104.03"), ("연속 상승", "96주"), ("월세 비중", "51.0%")],
       hook="2022년 전세대란 고점도 넘었습니다"),

    # ── 12/17 ────────────────────────────────────────────────────────────────
    sp("2026-12-17-molit-jeonse-plan", "split", "forest",
       "2026.12.17 · 국토부 2027 주택정책", "30조 원",
       ["30조 풀어도", "전셋값은 안 잡힙니다"], variant="top", fy2=0.55,
       bg=dict(id="photo:street-shops", path="assets/thumb-bg/street-shops.jpg"),
       subs=["8만 가구, 지역도 아직 없습니다"]),

    sp("2026-12-17-jaechohwan-banpo", "chart", "red",
       "2026.12.17 · 반포현대 재초환", "179억",
       ["반포현대 179억,", "{12/30} 시한"],
       chart=dict(kind="timeline", items=[("11/9", "사전통지", False), ("12/29", "심사청구", False),
                                          ("12/30", "부과 시한", True)],
                  caption="조합원 1인당 평균 약 2억 2,000만 원 · 사전통지액"),
       hook="조합장 3명이 삭발한 이유"),

    sp("2026-12-17-seocho-artpalace-1st", "map", "coral",
       "2026.12.17 · 서초 롯데캐슬 아트팰리스", "24.53대 1",
       ["46㎡ {64대 1},", "당첨돼도 3년 묶입니다"],
       map=dict(view="seoul", targets=["11220"], pins=["11220"], layout="panel"), labels={"11220": "서초"},
       stats=[("모집", "92가구"), ("접수", "2,257건"), ("3.3㎡당", "4,971만")],
       hook="중도금 없는 조건도 확인하세요"),

    sp("2026-12-17-hanam-longterm-jeonse", "magazine", "forest",
       "2026.12.17 · 하남 장기전세 예비입주자", "12/21 접수",
       ["하남 장기전세", "월세는 {0원}"], variant="big",
       hero="50명", hero_label="감일2 20명 + 미사26 30명",
       stats=[("보증금", "2억~3억7,244만"), ("접수", "12/21 우선 1순위")],
       hook="줄 서기 전 3가지", foot="예비입주자는 공가가 생겨야 계약합니다"),

    sp("2026-12-17-seoul-longterm-review", "split", "navy",
       "2026.12.17 · 서울 장기전세 개편", "확정 아님",
       ["장기전세 개편,", "확정된 건 없습니다"], variant="left", fy=0.42,
       bg=dict(id="photo:river-skyline", path="assets/thumb-bg/river-skyline.jpg"),
       subs=["서울시 \"검토 중\"", "적용 대상·시기 미정"], photo_tag="서울시 답변",
       hero="9,361", hero_label="2027~2031 만기 도래 가구"),

    sp("2026-12-17-legalize-illegal-building", "magazine", "amber",
       "2026.12.17 시행 · 특정건축물 특별법", "18개월",
       ["12/17 문 열린", "{18개월} 양성화"], variant="list",
       subs=["사실상 완공된 주거용 위반건축물"],
       stats=[("신고 기간", "~2028.6.16"), ("대상", "2023.12.31 완공"), ("인천 상담", "12/14부터 무료")],
       hook="이번에 못 하면 다음은 없습니다",
       foot="근생빌라·방쪼개기도 주차·피난 기준 넘으면 대상"),

    # ── 12/18 ────────────────────────────────────────────────────────────────
    sp("2026-12-18-apgujeong-36b-drop", "chart", "red",
       "2026.12.18 · 압구정 신현대 183㎡", "-28.1%",
       ["압구정 128억,", "{92억}으로"],
       chart=dict(kind="line_down", points=[("2025.12", 128, "억"), ("2026.10", 92, "억")], delta="-36억",
                  caption="같은 면적·같은 층 실거래 · 강남4구 상승분 0.46%→0.01%"),
       hook="급매 쏟아지는 진짜 이유"),

    sp("2026-12-18-amkor-songdo-test-fab", "split", "forest",
       "2026.12.18 · 앰코 송도 테스트동", "준공",
       ["앰코 송도", "{2,661억} 준공"], variant="right", fy=0.5,
       bg=dict(id="photo:cleanroom", path="assets/thumb-bg/cleanroom.jpg"),
       subs=["연면적 4만6,200㎡ · 클린룸", "2027년 양산 목표"], photo_tag="송도",
       hero="4개", hero_label="생산라인 · 클린룸 가동"),

    sp("2026-12-18-geomdan-seohae-grandble", "map", "ocean",
       "2026.12.18 · 검단 서해그랑블 라비에", "620세대",
       ["검단 620세대,", "{5억8,160만}부터"],
       map=dict(view=["23080", "23070", "23060", "23050", "23040", "23020", "23030"],
                targets=["23080"], pins=["23080"], layout="panel"),
       labels={"23080": "검단"},
       stats=[("접수", "12/28~30"), ("전매", "6개월"), ("거주의무", "없음")],
       hook="전 세대 84㎡, 일반공급 289세대"),

    sp("2026-12-18-rate-reversal-498", "chart", "navy",
       "2026.12.17 기준 · 5대 은행 주담대", "두 달 만에 역전",
       ["변동 {6.75%}", "고정 {6.18%}보다 비쌉니다"],
       chart=dict(kind="cross",
                  series=[{"label": "변동형", "values": [5.60, 6.75], "texts": ["5.60%", "6.75%"]},
                          {"label": "고정형", "values": [6.40, 6.18], "dash": True,
                           "texts": ["6.40%", "6.18%"]}],
                  xlabels=["10/22", "12/17"], min=4.6, max=7.2,
                  legend=[("변동형 6.75%", (28, 58, 110)), ("고정형 6.18%", (150, 162, 180))],
                  caption="변동형(6개월) 4.45~6.75% · 고정형(5년) 4.20~6.18%"),
       hook="갈아타기 전 확인할 3가지"),

    sp("2026-12-18-seoul-sale-drop-jeonse-97w", "magazine", "teal",
       "2026.12.17 · 한국부동산원 주간", "3년 8개월",
       ["매매는 빠지고", "전세는 {97주} 올랐습니다"], variant="big",
       hero="-0.10%", hero_label="서울 매매 주간 하락률",
       stats=[("서울 매매", "-0.10%"), ("서울 전세", "+0.06%")],
       hook="같은 서울인데 방향이 반대입니다", foot="매매 낙폭은 2023년 4월 이후 최대"),

    sp("2026-12-18-gyeongin-line-underground", "map", "navy",
       "2026.12.18 · 경인선 지하화 종합계획(안)", "이달 말 고시",
       ["경인선 22.7km,", "{9조5,360억} 지하로"],
       route=dict(phase="인천역~온수역 17개 역 · 인천 몫 13.9km 11개 역",
                  stations=[dict(name="인천", sub="출발"), dict(name="부평", sub="인천"),
                            dict(name="부개", sub="인천"), dict(name="부천", sub="경기", on=False),
                            dict(name="역곡", sub="경기", on=False), dict(name="온수", sub="서울", on=False)]),
       hook="완공 2040년, 지금 사도 될까?",
       stats=[("사업비", "9조5,360억"), ("인천 구간", "6조5,552억"), ("완공 목표", "2040년")]),

    sp("2026-12-18-yeongjong-bio-cluster", "split", "forest",
       "2026.12.18 · 영종 바이오특화단지", "148만㎡",
       ["영종 148만㎡,", "분양은 {2029년}"], variant="top", fy2=0.5,
       bg=dict(id="photo:vacant-land", path="assets/thumb-bg/vacant-land.jpg"),
       subs=["이달 심의 · 산업물류 95만㎡"]),

    sp("2026-12-18-dsr-income-avg-2027", "chart", "violet",
       "2027.1.1 시행 · DSR 소득산정", "한도 ↓",
       ["성과급 받은 해,", "한도 {7,500만} 줄어듭니다"],
       chart=dict(kind="steps", items=[("상승률 20% 초과", "2년 평균", False),
                                       ("상승률 30% 초과", "3년 평균", True),
                                       ("소득이 줄면", "최근 1년", False)],
                  caption="인천은 지방 유예 없이 3단계 그대로"),
       hook="예시 7,516만 원 감소"),

    sp("2026-12-18-incheon-bucheon-unranked", "magazine", "coral",
       "2026.12.18 · 인천·부천 무순위", "접수 종료",
       ["550세대에 {130명},", "세 자리가 비었습니다"], variant="cards",
       stats=[("무순위", "550세대"), ("신청", "130명"), ("남은 자리", "420세대")],
       hook="미달의 공통점은 분양가", foot="산곡역자이 11/24 접수 · 12/1 계약 종료"),

    sp("2026-12-18-seoul-jeonse-800m-gyeyang", "split", "slate",
       "2026.12.18 · 서울 국평 신규 전세", "8억 시대",
       ["서울 국평 전세", "{8억 4,348만}"], variant="right", fy=0.45,
       bg=dict(id="photo:apt-dusk", path="assets/thumb-bg/apt-dusk.jpg"),
       subs=["신규와 갱신 차이 1억 5,899만"], photo_tag="10월 계약",
       hero="3만4,491", hero_label="내년 만기 갱신 계약"),

    sp("2026-12-18-relocation-loan-after-value", "chart", "slate",
       "2026.12.18 · 이주비대출 시행세칙 개정안", "1/25 적용",
       ["이주비 한도", "{4억→5억 2,000만}"],
       chart=dict(kind="bars", items=[("지금", 4.0, "억", "4억"), ("개정 후", 5.2, "억", "5억 2,000만")], hot=[1],
                  caption="LTV 40%·6억 한도는 그대로 · 사전예고안"),
       hook="재개발·재건축 조합원만 해당"),

    sp("2026-12-18-housing-pension-trust-2027", "magazine", "lime",
       "2027.1.1 시행 · 주택연금+안심신탁", "월 463만",
       ["연금 {274만} +", "월세 {189만}"], variant="big",
       hero="월 463만", hero_label="8억 2,000만 아파트 · 전세금 5억 2,000만 기준",
       stats=[("시행일", "2027.1.1"), ("조건", "2년 실거주 후 지방 이주")],
       hook="집 비우고 지방 가도 연금 나옵니다", foot="주택연금 먼저, 임대차계약은 그다음"),

    sp("2026-12-18-metropolitan-housing-supply-2026", "chart", "amber",
       "2026.12.18 · 수도권 주택 착공", "4만 가구 미달",
       ["착공 4만 가구 미달,", "내년엔 {28만 7,000}"],
       chart=dict(kind="bars", items=[("올해 목표", 26.8, "만", "26.8만"), ("올해 전망", 22.5, "만", "22.5만"), ("내년 필요", 28.7, "만", "28.7만")],
                  hot=[2], caption="11월 넷째 주까지 13만 5,000가구 · 목표의 50.4%"),
       hook="재초환 폐지는 아직 국회 계류"),
]


def validate_specs():
    """생성 전 차단 — 기본 배경·최근 배경 재사용·연속 같은 템플릿을 막는다."""
    problems = []
    templates = []
    for i, s in enumerate(SPECS):
        if s["template"] not in RENDERERS:
            problems.append(f"{s['slug']}: 알 수 없는 템플릿 {s['template']}")
        templates.append(s["template"])
        bg = s.get("bg")
        if bg:
            if bg["path"] in BLOCKED_BACKGROUNDS:
                problems.append(f"{s['slug']}: 기본(fallback) 배경 사용 금지 — {bg['path']}")
            for prev in SPECS[max(0, i - 10):i]:
                pbg = prev.get("bg")
                if pbg and (pbg["path"] == bg["path"] or pbg["id"] == bg["id"]):
                    problems.append(f"{s['slug']}: 직전 10편({prev['slug']})과 같은 배경 {bg['id']}")
    for i in range(1, len(templates)):
        if templates[i] == templates[i - 1]:
            problems.append(f"{SPECS[i]['slug']}: 앞 글({SPECS[i-1]['slug']})과 같은 템플릿 {templates[i]}")
    return problems


def render_one(spec, out_path: Path):
    img = RENDERERS[spec["template"]](spec)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="우리부동산 블로그 썸네일 생성기 (4종 템플릿)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--post", action="append", default=[])
    ap.add_argument("--out")
    ap.add_argument("--samples")
    args = ap.parse_args(argv)

    problems = validate_specs()
    if problems and (args.all or args.post or args.samples):
        for p in problems:
            print("❌", p, file=sys.stderr)
        print("배경 재사용·템플릿 연속 배치를 먼저 고치세요.", file=sys.stderr)
        return 1

    if args.list:
        for i, s in enumerate(SPECS, 1):
            print(f"{i:2d}. {s['slug']:46s} {TEMPLATE_LABEL[s['template']]} · {s['palette']}")
        return 0

    if args.samples:
        outdir = Path(args.samples)
        outdir.mkdir(parents=True, exist_ok=True)
        picked = {}
        for s in SPECS:
            picked.setdefault(s["template"], s)
        for tpl, s in picked.items():
            name = {"map": "sample_map.png", "magazine": "sample_magazine.png",
                    "split": "sample_split.png", "chart": "sample_photo_chart.png"}[tpl]
            p = render_one(s, outdir / name)
            print("saved", p, f"({s['slug']})")
        return 0

    if args.all:
        for s in SPECS:
            p = render_one(s, ROOT / "posts" / s["slug"] / "thumb.png")
            print("saved", p.relative_to(ROOT))
        return 0

    if args.post:
        by_slug = {s["slug"]: s for s in SPECS}
        for slug in args.post:
            s = by_slug.get(slug)
            if not s:
                print(f"배정에 없는 글: {slug}", file=sys.stderr)
                return 2
            out = Path(args.out) if args.out else ROOT / "posts" / slug / "thumb.png"
            print("saved", render_one(s, out))
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
