"""Comprobaciones de la web personal antes de publicar.

Uso: python tests/check_site.py   (exit 0 = todo correcto, exit 1 = fallos)
"""
from __future__ import annotations

import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
STYLES = ROOT / "styles.css"

ARTICLES = [
    "https://tengoping.com/blog/mikroblocklist-blocklist-mikrotik-routeros/",
    "https://tengoping.com/blog/introduccion-contenedores-podman-linux/",
    "https://tengoping.com/blog/proxmox-ve-helper-scripts-guia-buenas-practicas/",
    "https://tengoping.com/blog/nmap-auditar-red-puertos-servicios/",
    "https://tengoping.com/blog/selinux-contextos-modos-depuracion/",
    "https://tengoping.com/blog/auditd-auditoria-eventos-sistema-linux/",
]
REQUIRED_IDS = ["proyectos", "blog", "experiencia", "habilidades", "certificaciones", "contacto"]
REQUIRED_TEXT = ["EY", "MikroBlockList", "oxidized-proxmox-lxc", "tengoping.com", "LPIC-1", "MTCRE",
                 "Matrícula de Honor", "© Todos los derechos reservados."]
FORBIDDEN_TEXT = ["KPMG CES", "Málaga Excellence", "−90", "-90%", "90 %", "15 %", "59+", "más de 59",
                  "Motril", "Alois"]
PRIVACY_PATTERNS = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "correo electrónico"),
    (r"\+34", "prefijo telefónico +34"),
    (r"(?<!\d)\d{9}(?!\d)", "número de 9 dígitos"),
]
# Patrones personales: viven fuera del repositorio, en un archivo ignorado por git.
PRIVATE_PATTERNS_FILE = ROOT / ".superpowers" / "private_patterns.txt"
NOREPLY_SUFFIX = "@users.noreply.github.com"


def private_patterns() -> list[str]:
    if not PRIVATE_PATTERNS_FILE.exists():
        return []
    return [p.strip() for p in PRIVATE_PATTERNS_FILE.read_text(encoding="utf-8").splitlines() if p.strip()]


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8").stdout


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.text: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, {k: (v or "") for k, v in attrs}))
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.text.append(data)

    def find(self, tag: str) -> list[dict[str, str]]:
        return [a for t, a in self.tags if t == tag]

    @property
    def plain(self) -> str:
        return " ".join(" ".join(self.text).split())


GEOMETRY_ATTRS = {"d", "viewbox", "points", "transform", "width", "height", "x", "y", "cx", "cy", "r"}


def check_privacy(html: str, css: str, page: Page) -> list[str]:
    fails = []
    attrs = " ".join(v for _, a in page.tags for k, v in a.items() if k.lower() not in GEOMETRY_ATTRS)
    for name, content in (("index.html (texto)", page.plain), ("index.html (atributos)", attrs),
                          ("styles.css", css)):
        for pattern, label in PRIVACY_PATTERNS:
            m = re.search(pattern, content)
            if m:
                fails.append(f"{name} contiene {label}: {m.group(0)!r}")
    return fails


def check_sections(html: str, css: str, page: Page) -> list[str]:
    ids = {a.get("id") for _, a in page.tags if a.get("id")}
    fails = [f"falta la sección id={i!r}" for i in REQUIRED_IDS if i not in ids]
    if len(page.find("h1")) != 1:
        fails.append(f"debe haber exactamente un <h1> (hay {len(page.find('h1'))})")
    return fails


def check_anchors(html: str, css: str, page: Page) -> list[str]:
    ids = {a.get("id") for _, a in page.tags if a.get("id")}
    return [f"ancla rota: {a['href']}" for a in page.find("a")
            if a.get("href", "").startswith("#") and len(a["href"]) > 1 and a["href"][1:] not in ids]


def check_links(html: str, css: str, page: Page) -> list[str]:
    fails = []
    for a in page.find("a"):
        href = a.get("href", "")
        if not href:
            fails.append("enlace sin href")
        elif href.startswith("http://"):
            fails.append(f"enlace sin https: {href}")
        if a.get("target") == "_blank" and "noopener" not in a.get("rel", ""):
            fails.append(f"target=_blank sin rel=noopener: {href}")
    return fails


def _meta(page: Page, key: str, value: str) -> str | None:
    for m in page.find("meta"):
        if m.get(key) == value:
            return m.get("content")
    return None


def check_meta(html: str, css: str, page: Page) -> list[str]:
    fails = []
    htmls = page.find("html")
    if not htmls or htmls[0].get("lang") != "es":
        fails.append('falta <html lang="es">')
    if not page.find("title"):
        fails.append("falta <title>")
    for key, value in (("name", "description"), ("name", "viewport"), ("property", "og:title"),
                       ("property", "og:description"), ("property", "og:image")):
        if not _meta(page, key, value):
            fails.append(f"falta meta {value}")
    if _meta(page, "property", "og:url") != "https://psycomy.github.io/":
        fails.append("og:url debe ser https://psycomy.github.io/")
    return fails


def check_alt(html: str, css: str, page: Page) -> list[str]:
    return [f"<img> sin alt: {i.get('src')}" for i in page.find("img") if "alt" not in i]


def check_content(html: str, css: str, page: Page) -> list[str]:
    text = page.plain
    fails = [f"falta el texto {t!r}" for t in REQUIRED_TEXT if t not in text]
    fails += [f"texto prohibido {t!r}" for t in FORBIDDEN_TEXT if t in text]
    return fails


def check_articles(html: str, css: str, page: Page) -> list[str]:
    hrefs = {a.get("href") for a in page.find("a")}
    blog_posts = {h for h in hrefs if h and h.startswith("https://tengoping.com/blog/")}
    fails = [f"falta el artículo {u}" for u in ARTICLES if u not in blog_posts]
    fails += [f"artículo no previsto {u}" for u in sorted(blog_posts - set(ARTICLES))]
    return fails


def check_tracked_private(html: str, css: str, page: Page) -> list[str]:
    """Ningún archivo versionado contiene datos personales (patrones del archivo privado)."""
    fails = []
    patterns = private_patterns()
    for path in _git("ls-files").split():
        if path.endswith((".png", ".jpg", ".ico")):
            continue
        content = (ROOT / path).read_text(encoding="utf-8", errors="ignore").lower()
        fails += [f"{path} contiene un dato personal (patrón privado n.º {i + 1})"
                  for i, p in enumerate(patterns) if p.lower() in content]
    history = _git("log", "-p", "--all", "--format=%B").lower()
    fails += [f"el historial de git contiene un dato personal (patrón privado n.º {i + 1})"
              for i, p in enumerate(patterns) if p.lower() in history]
    return fails


def check_git_identity(html: str, css: str, page: Page) -> list[str]:
    """Los commits no exponen el correo real: autor y committer usan la dirección noreply de GitHub."""
    emails = set(_git("log", "--format=%ae%n%ce").split())
    return [f"commit con correo no noreply: {e}" for e in sorted(emails) if not e.endswith(NOREPLY_SUFFIX)]


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def check_flow_contrast(html: str, css: str, page: Page) -> list[str]:
    """El texto pequeño del nodo final del diagrama cumple AA (4.5:1) sobre el color de acento."""
    accent = re.search(r"--accent:\s*(#[0-9a-fA-F]{6})", css)
    rule = re.search(r"\.flow-node--end small\s*\{\s*color:\s*([^;]+);", css)
    if not (accent and rule):
        return []
    color = rule.group(1).strip()
    color = "#ffffff" if color.lower() in ("#fff", "white") else color
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return [f".flow-node--end small usa un color no opaco ({color}); no se puede garantizar AA"]
    ratio = contrast(color, accent.group(1))
    return [] if ratio >= 4.5 else [f".flow-node--end small contraste {ratio:.2f}:1 < 4.5:1"]


def check_nav_order(html: str, css: str, page: Page) -> list[str]:
    """El menú sigue el mismo orden que las secciones de la página."""
    nav_ids = [h[1:] for h in re.findall(r'<ul class="nav">(.*?)</ul>', html, re.S)[0:1]
               for h in re.findall(r'href="(#[^"]+)"', h)] if '<ul class="nav">' in html else []
    page_ids = [a["id"] for _, a in page.tags if a.get("id") in nav_ids]
    return [] if nav_ids == page_ids else [f"orden del menú {nav_ids} distinto del de la página {page_ids}"]


def check_mobile_nav(html: str, css: str, page: Page) -> list[str]:
    """Ningún enlace del menú se oculta en pantallas pequeñas."""
    hidden = re.search(r"\.nav li[^{]*\{[^}]*display:\s*none", css)
    return ["un enlace del menú se oculta con display:none"] if hidden else []


def check_brand_label(html: str, css: str, page: Page) -> list[str]:
    """El nombre accesible del enlace de marca coincide con su texto visible (WCAG 2.5.3)."""
    return ["el enlace .brand tiene un aria-label distinto de su texto"] if any(
        "brand" in a.get("class", "").split() and "aria-label" in a for a in page.find("a")) else []


def check_apple_icon(html: str, css: str, page: Page) -> list[str]:
    """Hay un icono PNG de 180x180 para iPhone/Safari."""
    links = [l for l in page.find("link") if l.get("rel") == "apple-touch-icon"]
    if not links:
        return ['falta <link rel="apple-touch-icon">']
    path = ROOT / links[0].get("href", "")
    if not path.is_file():
        return [f"no existe el icono {links[0].get('href')}"]
    head = path.read_bytes()[:24]
    size = (int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big"))
    return [] if head[:8] == b"\x89PNG\r\n\x1a\n" and size == (180, 180) else [f"apple-touch-icon debe ser PNG 180x180 (es {size})"]


def check_experience_compact(html: str, css: str, page: Page) -> list[str]:
    """La experiencia solo muestra puesto, empresa y fechas; el detalle está en LinkedIn."""
    block = re.search(r'<ol class="timeline">(.*?)</ol>', html, re.S)
    fails = []
    if block and "<ul" in block.group(1):
        fails.append("la experiencia incluye listas de tareas; el detalle va en LinkedIn")
    section = re.search(r'id="experiencia".*?</section>', html, re.S)
    if not section or "linkedin.com/in/antoniojesusperezortega" not in section.group(0):
        fails.append("la sección de experiencia no enlaza a LinkedIn")
    if section and not re.search(r'class="btn-secondary[^"]*"[^>]*href="https://www\.linkedin\.com/in/antoniojesusperezortega"'
                                 r'|href="https://www\.linkedin\.com/in/antoniojesusperezortega"[^>]*class="btn-secondary',
                                 section.group(0)):
        fails.append("el enlace a LinkedIn de Experiencia debe ser un botón secundario (opción C)")
    if block and not re.search(r'timeline-item[^"]*muted.*?2010.*?2019.*?logística', block.group(1), re.S):
        fails.append("la etapa de logística 2010–2019 debe ser el último punto (atenuado) de la línea de tiempo")
    if "timeline-note" in html:
        fails.append("sobra la nota suelta bajo la línea de tiempo")
    return fails


CERT_LOGOS = {"MTCRE": "MikroTik", "MTCTCE": "MikroTik", "MTCNA": "MikroTik", "AZ-900": "Microsoft Azure",
              "AWS Cloud Practitioner": "Amazon Web Services", "CCNAv7 Enterprise": "Cisco",
              "CCNAv7 Switching": "Cisco", "LPIC-1": "Linux Professional Institute"}


def check_certs(html: str, css: str, page: Page) -> list[str]:
    """8 certificaciones (sin Comunix), cada una con el logotipo de su fabricante, y el dato del hero cuadra."""
    items = re.findall(r'<li class="cert">(.*?)</li>', html, re.S)
    fails = []
    if "Comunix" in html or "Hacking Ético" in html:
        fails.append("la certificación de Comunix debe quitarse")
    if len(items) != len(CERT_LOGOS):
        fails.append(f"debe haber {len(CERT_LOGOS)} certificaciones (hay {len(items)})")
    for name, brand in CERT_LOGOS.items():
        item = next((i for i in items if f'class="cert-name">{name}<' in i), None)
        if item is None:
            fails.append(f"falta la certificación {name}")
        elif not re.search(rf'<svg[^>]*class="cert-logo"[^>]*>.*?<title>{re.escape(brand)}</title>', item, re.S):
            fails.append(f"{name} no lleva el logotipo de {brand}")
    stat = re.search(r'<dt class="stat-label">Certificaciones</dt><dd class="stat-value">(\d+)</dd>', html)
    if not stat or int(stat.group(1)) != len(items):
        fails.append("la cifra de certificaciones del inicio no coincide con la lista")
    return fails


def check_footer_icons(html: str, css: str, page: Page) -> list[str]:
    """Cada botón del pie lleva un icono decorativo delante del texto."""
    block = re.search(r'<ul class="footer-links">(.*?)</ul>', html, re.S)
    links = re.findall(r'<a [^>]*>(.*?)</a>', block.group(1), re.S) if block else []
    fails = []
    if len(links) != 3:
        fails.append(f"el pie debe tener 3 botones (hay {len(links)})")
    for body in links:
        label = re.sub(r'<[^>]+>', '', body).strip()
        if not re.search(r'^\s*<svg class="icon"[^>]*aria-hidden="true"', body):
            fails.append(f"el botón '{label}' del pie no tiene icono")
    return fails


CHECKS = [check_footer_icons, check_certs, check_experience_compact, check_privacy, check_sections, check_anchors, check_links, check_meta, check_alt,
          check_content, check_articles, check_tracked_private, check_git_identity, check_flow_contrast,
          check_nav_order, check_mobile_nav, check_brand_label, check_apple_icon]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not INDEX.exists():
        print("FAIL: index.html no existe")
        return 1
    html = INDEX.read_text(encoding="utf-8")
    css = STYLES.read_text(encoding="utf-8") if STYLES.exists() else ""
    page = Page()
    page.feed(html)
    fails = [f for check in CHECKS for f in check(html, css, page)]
    for f in fails:
        print(f"FAIL: {f}")
    if fails:
        return 1
    print("OK: todas las comprobaciones pasan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
