"""Actualiza index.html con los datos del RSS de tengoping.com.

Uso: python tools/update_from_rss.py [archivo_rss_local]

- El contador de artículos («50+», «Más de 50 guías») se redondea hacia abajo a la decena.
- La lista «Últimos artículos» muestra los ARTICLES_SHOWN más recientes, salvo los que
  aparezcan en tools/rss_exclude.txt (una URL por línea; # para comentarios).

Después hay que regenerar la versión inglesa con tools/build_en.py.
"""
from __future__ import annotations

import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
EXCLUDE = ROOT / "tools" / "rss_exclude.txt"
FEED = "https://tengoping.com/rss.xml"
ARTICLES_SHOWN = 6
MONTHS_ES = ["ene.", "feb.", "mar.", "abr.", "may.", "jun.", "jul.", "ago.", "sept.", "oct.", "nov.", "dic."]

START, END = "<!-- rss:articles:start -->", "<!-- rss:articles:end -->"


def read_feed(source: str | None) -> bytes:
    if source:
        return Path(source).read_bytes()
    req = urllib.request.Request(FEED, headers={"User-Agent": "site-updater/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def excluded() -> set[str]:
    if not EXCLUDE.exists():
        return set()
    lines = EXCLUDE.read_text(encoding="utf-8").splitlines()
    return {l.strip() for l in lines if l.strip() and not l.lstrip().startswith("#")}


def article_items(feed: bytes) -> tuple[int, list[str]]:
    root = ET.fromstring(feed)
    items = root.findall("./channel/item")
    if len(items) < 10:
        raise SystemExit(f"El RSS solo trae {len(items)} artículos: algo va mal, no se cambia nada.")
    skip = excluded()
    rows = []
    for it in items:
        link = (it.findtext("link") or "").strip()
        title = (it.findtext("title") or "").strip()
        if not link.startswith("https://tengoping.com/blog/") or not title or link in skip:
            continue
        when = parsedate_to_datetime(it.findtext("pubDate"))
        rows.append((when, link, title))
    rows.sort(reverse=True)
    out = []
    for when, link, title in rows[:ARTICLES_SHOWN]:
        label = f"{MONTHS_ES[when.month - 1]} {when.year}"
        out.append(
            '          <li class="article-item">\n'
            f'            <a href="{html.escape(link)}" target="_blank" rel="noopener">{html.escape(title, quote=False)}</a>\n'
            f'            <span class="article-meta"><time datetime="{when:%Y-%m}">{label}</time></span>\n'
            "          </li>"
        )
    return len(items), out


def update(page: str, total: int, rows: list[str]) -> str:
    tens = total // 10 * 10
    page, n = re.subn(r'(<span data-rss="count">)\d+(</span>)', rf"\g<1>{tens}\g<2>", page)
    if n < 2:
        raise SystemExit('No encuentro los contadores <span data-rss="count"> en index.html')
    block = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not block.search(page):
        raise SystemExit("No encuentro los marcadores rss:articles en index.html")
    return block.sub(lambda _: START + "\n" + "\n".join(rows) + "\n          " + END, page)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    total, rows = article_items(read_feed(sys.argv[1] if len(sys.argv) > 1 else None))
    before = INDEX.read_text(encoding="utf-8")
    after = update(before, total, rows)
    if after != before:
        INDEX.write_text(after, encoding="utf-8", newline="\n")
        print(f"index.html actualizado ({total} artículos en el RSS)")
    else:
        print("Sin cambios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
