#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🏠 구홈페이지(032-582-6200.com) 사진·표기 일괄 점검 — 스냅샷 생성기
------------------------------------------------------------------
`oldhome-audit.json` (작업실 `oldhome-audit.html` 이 읽는 파일)을 새로 뽑습니다.

  실행 (저장소 루트에서):
      python3 scripts/oldhome_audit.py                # 임대·매매 전체 스캔 → oldhome-audit.json
      python3 scripts/oldhome_audit.py --only rent    # 임대만
      python3 scripts/oldhome_audit.py --max 30       # 앞 30건만 (빠른 확인)

점검 기준 (OLDHOME-PHOTO-AREA-RULE-20261217):
  · 목록 카드 썸네일은 워드프레스 '대표 이미지'가 아니라 ACF `이미지_1` 이며,
    비어 있으면 테마 기본 로고(logo.jpg)가 나간다 → `logo: true`.
  · 대지평 = 동 이름(+평수)   예: 송현동, 경서동 600평
  · 건평   = 층·평수          예: 3층 103평, 연 464평

주의:
  · 사이트는 쿠키 챌린지(cupid.js)를 써서 AES(CBC) 복호화로 CUPID 쿠키를 만듭니다.
    비밀번호·토큰 같은 비밀 값은 쓰지 않습니다.
  · Cafe24 일일 트래픽 초과로 503이 나면 스캔을 멈추고 안내합니다.
    (그때는 저장된 스냅샷으로 작업실 점검기를 그대로 볼 수 있습니다.)
  · 공개 목록에 나온 값만 담습니다(제목·대지평·건평·가격·상태·링크).
    건물주 이름·연락처·본문 메모(임대인 번호 등)는 담지 않습니다.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.parse

BASE = "http://032-582-6200.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
RENT_PATH = "/" + urllib.parse.quote("임대매물정보") + "/"
SALE_PATH = "/" + urllib.parse.quote("매매매물정보") + "/"
OUT_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "oldhome-audit.json")

DONG_RE = re.compile(r"([가-힣]{1,4}(?:동|구|읍|면|리))")


# --------------------------------------------------------------------------
# 쿠키 챌린지 (cupid.js) 풀이 + GET
# --------------------------------------------------------------------------

def _aes_cbc_decrypt_hex(key_hex: str, iv_hex: str, ct_hex: str) -> str:
    key = bytes.fromhex(key_hex)
    iv = bytes.fromhex(iv_hex)
    ct = bytes.fromhex(ct_hex)
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        pt = dec.update(ct) + dec.finalize()
    except Exception:
        from Crypto.Cipher import AES  # pycryptodome
        pt = AES.new(key, AES.MODE_CBC, iv).decrypt(ct)
    return pt.hex()


def _solve_cupid(html_text: str) -> str | None:
    m = re.search(
        r'a=toNumbers\("([0-9a-f]+)"\),b=toNumbers\("([0-9a-f]+)"\),c=toNumbers\("([0-9a-f]+)"\)',
        html_text,
    )
    if not m:
        return None
    return _aes_cbc_decrypt_hex(m.group(1), m.group(2), m.group(3))


class Fetcher:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.cookie: str | None = None

    def get(self, url: str) -> tuple[int, bytes]:
        if not url.startswith("http"):
            url = BASE + url
        last = (0, b"")
        for _ in range(6):
            headers = {"User-Agent": UA, "Referer": BASE + "/"}
            if self.cookie:
                headers["Cookie"] = "CUPID=" + self.cookie
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    status, body = r.status, r.read()
            except urllib.error.HTTPError as e:
                status, body = e.code, e.read()
            except Exception as e:  # 연결·타임아웃
                raise RuntimeError(f"요청 실패: {url} ({e})")
            last = (status, body)
            if status == 503:
                raise RuntimeError(
                    "구홈페이지가 503(서비스 일시 중단)을 돌려줬습니다 — Cafe24 일일 트래픽 초과일 수 있습니다. "
                    "잠시 뒤 다시 시도하거나 저장된 스냅샷을 쓰세요."
                )
            if b"/cupid.js" in body[:600] and b"slowAES" in body:
                ck = _solve_cupid(body.decode("utf-8", "ignore"))
                if not ck:
                    break
                self.cookie = ck
                m = re.search(r'location\.href="([^"]+)"', body.decode("utf-8", "ignore"))
                if m:
                    url = m.group(1).replace("&amp;", "&")
                continue
            return status, body
        return last


# --------------------------------------------------------------------------
# 파싱
# --------------------------------------------------------------------------

def _field(h: str, label: str) -> str:
    pat = r'<td[^>]*>\s*(?:<div[^>]*>)?\s*' + label + r'\s*(?:</div>)?\s*</td>\s*<td[^>]*>(.*?)</td>'
    m = re.search(pat, h, re.S)
    if not m:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))).strip()


def parse_cards(h: str) -> list[dict]:
    cards = re.findall(r'<div class="trading_sub_post">(.*?)</div></div>', h, re.S)
    out = []
    for c in cards:
        m = re.search(r'href="([^"]+)"', c)
        if not m:
            continue
        url = m.group(1)
        slug = urllib.parse.unquote(url).split("/trading/")[-1].strip("/")
        txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
        out.append({"url": url, "slug": slug, "list_text": txt})
    return out


def parse_detail(kind: str, card: dict, h: str) -> dict:
    title_m = re.findall(r"<title>(.*?)</title>", h, re.S)
    title = title_m[0].split("|")[-1].strip() if title_m else ""
    bigger = re.search(r'id="img_bigger" src="\s*([^\s"]+)', h)
    img_main = bigger.group(1) if bigger else ""
    postid = re.search(r"postid-(\d+)", h)
    d = {
        "kind": kind,
        "slug": card["slug"],
        "title": title,
        "gubun": _field(h, "매물구분"),
        "status": _field(h, "계약상태"),
        "daeji": _field(h, "대지평"),
        "gunpyeong": _field(h, "건평"),
        "logo": "logo.jpg" in img_main,
        "url": card["url"],
    }
    if kind == "rent":
        dep = _field(h, "보증금")
        wol = _field(h, "월세가")
        d["price"] = " / ".join([x for x in [dep, ("월 " + wol) if wol else ""] if x])
    else:
        d["price"] = _field(h, "매매가")
    if postid:
        d["post_id"] = int(postid.group(1))
    return d


def scan(fetcher: Fetcher, kinds: list[str], max_n: int = 0, sleep: float = 0.25, progress=None) -> list[dict]:
    items: list[dict] = []
    for kind, path in (("rent", RENT_PATH), ("sale", SALE_PATH)):
        if kind not in kinds:
            continue
        st, body = fetcher.get(path)
        if st != 200:
            raise RuntimeError(f"목록 페이지 응답 {st}: {path}")
        cards = parse_cards(body.decode("utf-8", "ignore"))
        if max_n:
            cards = cards[:max_n]
        for i, c in enumerate(cards):
            st2, b2 = fetcher.get(c["url"])
            if st2 != 200 or len(b2) < 3000:
                continue
            items.append(parse_detail(kind, c, b2.decode("utf-8", "ignore")))
            if progress:
                progress(kind, i + 1, len(cards))
            time.sleep(sleep)
    return items


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="구홈페이지 사진·표기 점검 스냅샷 생성")
    ap.add_argument("--only", choices=["rent", "sale"], help="임대만 또는 매매만")
    ap.add_argument("--max", type=int, default=0, help="목록 앞 N건만 스캔")
    ap.add_argument("--sleep", type=float, default=0.25, help="요청 간격(초)")
    ap.add_argument("--out", default=OUT_DEFAULT, help="출력 JSON 경로")
    args = ap.parse_args(argv)

    kinds = [args.only] if args.only else ["rent", "sale"]
    fetcher = Fetcher()

    def progress(kind, i, n):
        if i % 20 == 0 or i == n:
            print(f"  · {kind} {i}/{n}", flush=True)

    try:
        items = scan(fetcher, kinds, max_n=args.max, sleep=args.sleep, progress=progress)
    except RuntimeError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 2

    items.sort(key=lambda x: (0 if x["kind"] == "rent" else 1, x["slug"]))
    rent = [i for i in items if i["kind"] == "rent"]
    sale = [i for i in items if i["kind"] == "sale"]
    data = {
        "generated_at": datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).isoformat(timespec="seconds"),
        "source": BASE,
        "rule": "OLDHOME-PHOTO-AREA-RULE-20261217",
        "note": f"구홈페이지 목록 스냅샷 — 임대 {len(rent)}건 · 매매 {len(sale)}건. 공개 필드만 담았습니다.",
        "counts": {
            "rent_total": len(rent),
            "rent_logo": sum(1 for i in rent if i["logo"]),
            "sale_total": len(sale),
            "sale_logo": sum(1 for i in sale if i["logo"]),
        },
        "items": items,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"✅ {args.out} 저장 — 전체 {len(items)}건 · 로고 임대 {data['counts']['rent_logo']} / 매매 {data['counts']['sale_logo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
