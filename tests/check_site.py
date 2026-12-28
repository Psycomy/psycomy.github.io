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
REQUIRED_IDS = ["sobre-mi", "proyectos", "blog", "experiencia", "habilidades", "certificaciones", "contacto"]
REQUIRED_TEXT = ["EY", "MikroBlockList", "oxidized-proxmox-lxc", "tengoping.com", "LPIC-1", "MTCRE",
                 "Matrícula de Honor", "© Todos los derechos reservados."]
FORBIDDEN_TEXT = ["KPMG CES", "Málaga Excellence", "−90", "-90%", "90 %", "15 %", "59+", "más de 59",
                  "Motril", "Alois", "Andrés Alejandro", "Frio Nature", "Castell",
                  "asistencia de Claude", "asistido con", "Hacking Ético"]
PRIVACY_PATTERNS = [
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "correo electrónico"),
    (r"\+34", "prefijo telefónico +34"),
    (r"(?<!\d)\d{9}(?!\d)", "número de 9 dígitos"),
]
# Verificación pública del LPIC-1: su identificador tiene 9 dígitos, pero no es un teléfono.
LPI_VERIFY = "https://lpi.org/verify/LPI000495174/qwl56sz5wr"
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
    attrs = " ".join(v for _, a in page.tags for k, v in a.items() if k.lower() not in GEOMETRY_ATTRS and v != LPI_VERIFY)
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
    if _meta(page, "property", "og:url") != "https://antoniojperez.tengoping.com/":
        fails.append("og:url debe ser https://antoniojperez.tengoping.com/")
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
    # La lista la genera tools/update_from_rss.py a partir del RSS del blog.
    fails = []
    if not 4 <= len(blog_posts) <= 8:
        fails.append(f"se esperaban entre 4 y 8 artículos del blog (hay {len(blog_posts)})")
    if "<!-- rss:articles:start -->" not in html or "<!-- rss:articles:end -->" not in html:
        fails.append("faltan los marcadores rss:articles para la actualización automática")
    exclude = ROOT / "tools" / "rss_exclude.txt"
    if exclude.exists():
        skip = {l.strip() for l in exclude.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
        fails += [f"artículo excluido en la web: {u}" for u in sorted(blog_posts & skip)]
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


def check_experience_detail(html: str, css: str, page: Page) -> list[str]:
    """Avatel y Wiber detallan responsabilidades; Wiber destaca Zabbix desde cero; LinkedIn sigue enlazado."""
    fails = []
    section = re.search(r'id="experiencia".*?</section>', html, re.S)
    body = section.group(0) if section else ""
    items = re.findall(r'<li class="timeline-item[^"]*">(.*?)\n          </li>', body, re.S)
    for org, minimum in (("Avatel Telecom", 3), ("Wiber", 3)):
        item = next((i for i in items if f'class="timeline-org">{org}<' in i), "")
        points = re.search(r'<ul class="timeline-points">(.*?)</ul>', item, re.S)
        if not points or points.group(1).count("<li>") < minimum:
            fails.append(f"{org} debe tener al menos {minimum} responsabilidades")
    wiber = next((i for i in items if 'class="timeline-org">Wiber<' in i), "")
    if not re.search(r'class="highlight".*?Zabbix.*?desde cero.*?SNMP', wiber, re.S):
        fails.append("Wiber debe destacar la implantación de Zabbix desde cero con SNMP")
    if not re.search(r'class="btn-secondary[^"]*"[^>]*href="https://www\.linkedin\.com/in/antoniojesusperezortega"', body):
        fails.append("la experiencia debe acabar con el botón a LinkedIn")
    if not re.search(r'timeline-item[^"]*muted.*?2010.*?2019.*?logística', body, re.S):
        fails.append("la etapa de logística 2010–2019 debe ser el último punto (atenuado) de la línea de tiempo")
    return fails


PROJECTS = {"MikroBlockList": "https://github.com/Psycomy/MikroBlockList",
            "oxidized-proxmox-lxc": "https://github.com/Psycomy/oxidized-proxmox-lxc"}


def check_projects(html: str, css: str, page: Page) -> list[str]:
    """Cada proyecto explica qué resuelve, cómo funciona, sus decisiones y mi papel, con enlace a GitHub."""
    fails = []
    projects = re.findall(r'<article class="project">(.*?)</article>', html, re.S)
    for name, repo in PROJECTS.items():
        art = next((p for p in projects if f'class="project-title">{name}<' in p), None)
        if art is None:
            fails.append(f"falta el proyecto {name}")
            continue
        for label in ("Cómo funciona", "Decisiones técnicas", "Mi papel"):
            if f"<dt>{label}</dt>" not in art:
                fails.append(f"{name}: falta «{label}»")
        if "<dt>Problema</dt>" not in art and "<dt>Qué es</dt>" not in art:
            fails.append(f"{name}: falta el problema que resuelve")
        if f'href="{repo}"' not in art:
            fails.append(f"{name}: falta el enlace a GitHub")
        if "<img" not in art and 'class="terminal"' not in art:
            fails.append(f"{name}: falta una captura o salida real")
        if 'class="flow"' not in art:
            fails.append(f"{name}: falta el esquema de cómo funciona")
    stat = re.search(r'Herramientas open source propias</dt><dd class="stat-value">(\d+)<', html)
    if not stat or int(stat.group(1)) != len(projects):
        fails.append("el contador de herramientas open source no cuadra con los proyectos")
    blog = re.search(r'<section[^>]*id="blog".*?</section>', html, re.S)
    if not blog or 'href="https://github.com/Psycomy/tengoping.com"' not in blog.group(0):
        fails.append("tengoping.com debe presentarse en la sección del blog, con su repositorio")
    return fails


def check_images(html: str, css: str, page: Page) -> list[str]:
    """Las imágenes existen, son WebP ligeros y llevan alt, dimensiones y carga diferida."""
    fails = []
    for img in page.find("img"):
        src = img.get("src", "")
        path = ROOT / src
        if not path.is_file():
            fails.append(f"no existe la imagen {src}")
        elif path.stat().st_size > 150_000:
            fails.append(f"{src} pesa más de 150 KB")
        if not (img.get("width") and img.get("height")):
            fails.append(f"{src} sin width/height (salto de diseño)")
        if "hero-photo" not in img.get("class", "") and img.get("loading") != "lazy":
            fails.append(f"{src} sin loading=lazy")
        if len(img.get("alt", "")) < 20:
            fails.append(f"{src} con alt demasiado corto")
    return fails


def check_seo_files(html: str, css: str, page: Page) -> list[str]:
    """Datos estructurados válidos, robots.txt, sitemap.xml y página 404."""
    import json
    fails = []
    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    try:
        data = json.loads(ld.group(1)) if ld else None
        if not data or data.get("@type") != "Person" or "https://github.com/Psycomy" not in data.get("sameAs", []):
            fails.append("JSON-LD Person incompleto")
    except ValueError as e:
        fails.append(f"JSON-LD no válido: {e}")
    if not _meta(page, "property", "og:image:alt"):
        fails.append("falta meta og:image:alt")
    for name in ("robots.txt", "sitemap.xml", "404.html"):
        if not (ROOT / name).is_file():
            fails.append(f"falta {name}")
    if (ROOT / "robots.txt").is_file() and "sitemap.xml" not in (ROOT / "robots.txt").read_text(encoding="utf-8"):
        fails.append("robots.txt no enlaza el sitemap")
    return fails


def check_skills_tiers(html: str, css: str, page: Page) -> list[str]:
    """Habilidades en tarjetas; lo de laboratorio va marcado (también para lectores de pantalla) y no como producción."""
    block = re.search(r'<ul class="skill-cards">(.*?)\n        </ul>', html, re.S)
    if not block:
        return ["las habilidades deben ir en tarjetas (.skill-cards)"]
    chips = re.findall(r'<li class="(chip(?: chip--lab)?)">(.*?)</li>', block.group(1))
    fails = []
    for cls, body in chips:
        name = re.sub(r"<[^>]+>.*", "", body)
        lab = cls.endswith("--lab")
        if lab != ("(laboratorio)" in body):
            fails.append(f"la etiqueta {name} no anuncia su nivel a los lectores de pantalla")
        if name in ("Azure", "AWS", "n8n"):
            fails.append(f"{name} va en la línea de laboratorio, no en una tarjeta")
        if name == "Podman" and not lab:
            fails.append(f"{name} debe ir marcado como laboratorio")
        if name in ("Docker", "Grafana", "Ubiquiti", "VMware vSphere", "Zabbix", "Proxmox VE") and lab:
            fails.append(f"{name} es de producción")
    for card in re.findall(r'<h3 class="skill-card-title">(.*?)</h3>', block.group(1), re.S):
        icon = re.match(r'<svg class="skill-icon" aria-hidden="true"><use href="#([\w-]+)"/></svg>', card)
        if not icon:
            fails.append(f"la tarjeta {re.sub(r'<[^>]+>', '', card)} no tiene icono decorativo")
        elif f'<symbol id="{icon.group(1)}"' not in html:
            fails.append(f"el icono #{icon.group(1)} no existe en el sprite")
    lab_line = re.search(r'<div class="skills-row skills-lab">(.*?)</div>', html, re.S)
    if not lab_line or not all(t in lab_line.group(1) for t in ("Azure", "AWS", "n8n")):
        fails.append("falta la línea «También en laboratorio» con Azure, AWS y n8n")
    if ".sr-only" not in css:
        fails.append("falta la clase .sr-only")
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


def check_section_icons(html: str, css: str, page: Page) -> list[str]:
    """Los títulos de sección (y el del pie) van sin icono; los del menú móvil (main.js) existen en el sprite."""
    fails = []
    titles = re.findall(r'<h2 class="(?:section|footer)-title"[^>]*>(.*?)</h2>', html, re.S)
    if len(titles) < 7:
        fails.append(f"se esperaban 7 títulos de sección (hay {len(titles)})")
    fails += [f"el título «{re.sub(r'<[^>]+>', '', b)}» lleva icono" for b in titles if "<svg" in b]
    script = (ROOT / "main.js").read_text(encoding="utf-8")
    icons = dict(re.findall(r'"([\w-]+)": "(sec-[\w-]+)"', script))
    for target in re.findall(r'href="#([\w-]+)"', "".join(re.findall(r'<ul class="nav">(.*?)</ul>', html, re.S))):
        if f'<symbol id="{icons.get(target)}"' not in html:
            fails.append(f"el enlace #{target} del menú móvil no tiene icono en el sprite")
    return fails


def check_english(html: str, css: str, page: Page) -> list[str]:
    """La versión en inglés existe, está al día con index.html y ambas se enlazan con hreflang."""
    sys.path.insert(0, str(ROOT / "tools"))
    import build_en  # noqa: E402
    fails = []
    en = ROOT / "en" / "index.html"
    try:
        expected = build_en.build(html)
    except SystemExit as exc:
        return [f"build_en: {exc}"]
    if not en.exists() or en.read_text(encoding="utf-8") != expected:
        fails.append("en/index.html no está al día: ejecuta python tools/build_en.py")
    for lang in ("es", "en", "x-default"):
        if f'hreflang="{lang}"' not in html:
            fails.append(f"falta <link rel=alternate hreflang={lang}>")
    if 'href="en/"' not in html:
        fails.append("falta el selector de idioma hacia en/")
    return fails


CHECKS = [check_section_icons, check_footer_icons, check_certs, check_experience_detail, check_projects, check_images,
          check_seo_files, check_skills_tiers, check_privacy, check_sections, check_anchors, check_links, check_meta, check_alt,
          check_content, check_articles, check_tracked_private, check_git_identity, check_flow_contrast,
          check_nav_order, check_mobile_nav, check_brand_label, check_apple_icon, check_english]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not INDEX.exists():
        print("FAIL: index.html no existe")
        return 1
    html = INDEX.read_text(encoding="utf-8")
    css = STYLES.read_text(encoding="utf-8") if STYLES.exists() else ""
    page = Page()
    page.feed(html)
    if not PRIVATE_PATTERNS_FILE.exists():
        print("AVISO: no hay archivo de patrones privados; se omite esa comprobación")
    fails = [f for check in CHECKS for f in check(html, css, page)]
    for f in fails:
        print(f"FAIL: {f}")
    if fails:
        return 1
    print("OK: todas las comprobaciones pasan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
