"""Genera las imágenes para compartir (og.png y og-en.png, 1200×630) con Chrome sin interfaz.

Uso: python tools/make_og.py [ruta_a_chrome]
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "antoniojperez.tengoping.com"

TEXTS = {
    "og.png": {
        "lang": "es",
        "title": "Mi trabajo empieza antes de que algo falle.",
        "role": "Administrador de Sistemas y Redes",
        "sub": "Linux, virtualización y monitorización",
    },
    "og-en.png": {
        "lang": "en",
        "title": "My work starts before anything fails.",
        "role": "Systems and Network Administrator",
        "sub": "Linux, virtualisation and monitoring",
    },
}

TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><style>
  html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; }}
  body {{
    box-sizing: border-box;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 92px 96px 84px 110px;
    background: #fafaf9;
    border-left: 14px solid #0f766e;
    color: #1c1917;
    font-family: "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif;
  }}
  .name {{ margin: 0 0 22px; color: #57534e; font-size: 26px; font-weight: 600; }}
  h1 {{ margin: 0; max-width: 900px; font-size: 76px; font-weight: 800; line-height: 1.04; letter-spacing: -0.035em; }}
  .foot {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 40px; }}
  .role {{ margin: 0; font-size: 24px; font-weight: 700; }}
  .sub {{ margin: 6px 0 0; color: #57534e; font-size: 22px; }}
  .domain {{ margin: 0; color: #0f766e; font-size: 24px; font-weight: 700; white-space: nowrap; }}
</style></head><body>
  <div><p class="name">Antonio J. Pérez</p><h1>{title}</h1></div>
  <div class="foot">
    <div><p class="role">{role}</p><p class="sub">{sub}</p></div>
    <p class="domain">{domain}</p>
  </div>
</body></html>
"""


def find_chrome() -> str:
    if len(sys.argv) > 1:
        return sys.argv[1]
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        shutil.which("google-chrome") or "", shutil.which("chromium") or "",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise SystemExit("No encuentro Chrome: pásalo como argumento")


def main() -> int:
    chrome = find_chrome()
    with tempfile.TemporaryDirectory() as tmp:
        for name, t in TEXTS.items():
            page = Path(tmp) / f"{name}.html"
            page.write_text(TEMPLATE.format(domain=DOMAIN, **t), encoding="utf-8")
            out = ROOT / name
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1200,630",
                            f"--screenshot={out}", page.as_uri()],
                           check=True, capture_output=True)
            print(f"Generado {name} ({out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
