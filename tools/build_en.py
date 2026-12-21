"""Genera en/index.html (versión en inglés) a partir de index.html.

Uso: python tools/build_en.py [--check]

Cada texto en español se sustituye por su traducción. Si un texto de la lista ya no
aparece en index.html (porque se ha cambiado), el script falla: hay que actualizar la
traducción. Con --check solo comprueba que en/index.html está al día.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
DST = ROOT / "en" / "index.html"

# (español, inglés). Se aplican en orden; cada texto debe aparecer al menos una vez.
PAIRS: list[tuple[str, str]] = [
    # <head>
    ('<html lang="es">', '<html lang="en">'),
    ("Antonio J. Pérez · Administrador de Sistemas y Redes", "Antonio J. Pérez · Systems and Network Administrator"),
    ("Administrador de Sistemas y Redes: Linux, Proxmox y VMware, redes de operador y monitorización con Zabbix y SNMP en producción. Experiencia, proyectos open source y artículos técnicos.",
     "Systems and Network Administrator: Linux, Proxmox and VMware, carrier networks and monitoring with Zabbix and SNMP in production. Experience, open source projects and technical articles."),
    ('content="es_ES"', 'content="en_GB"'),
    ('tengoping.com/og.png"', 'tengoping.com/og-en.png"'),
    ("Linux, virtualización, redes de operador y monitorización con Zabbix en producción. Experiencia, proyectos open source y artículos técnicos.",
     "Linux, virtualisation, carrier networks and Zabbix monitoring in production. Experience, open source projects and technical articles."),
    ("Antonio J. Pérez, Administrador de Sistemas y Redes", "Antonio J. Pérez, Systems and Network Administrator"),
    ('"jobTitle": "Administrador de Sistemas y Redes"', '"jobTitle": "Systems and Network Administrator"'),
    ('"Redes de operador"', '"Carrier networks"'),

    # Cabecera
    ("Saltar al contenido", "Skip to content"),
    ('aria-label="Secciones"', 'aria-label="Sections"'),
    (">Sobre mí</a>", ">About</a>"),
    (">Experiencia</a>", ">Experience</a>"),
    (">Proyectos</a>", ">Projects</a>"),
    (">Habilidades</a>", ">Skills</a>"),
    (">Contacto</a>", ">Contact</a>"),
    ('<p class="lang-switch" aria-label="Idioma"><span aria-current="true">ES</span><a href="en/" hreflang="en" lang="en" title="English version">EN</a></p>',
     '<p class="lang-switch" aria-label="Language"><a href="../" hreflang="es" lang="es" title="Versión en español">ES</a><span aria-current="true">EN</span></p>'),

    # Hero
    ("Actualmente en Avatel Telecom", "Currently at Avatel Telecom"),
    ('Mi trabajo empieza <span class="hero-key">antes de que algo falle</span>.',
     'My work starts <span class="hero-key">before anything fails</span>.'),
    ("Administrador de Sistemas y Redes en entornos de producción de operadores de telecomunicaciones: Linux, virtualización con Proxmox y VMware, redes multifabricante y monitorización con Zabbix y SNMP, con experiencia previa en ciberseguridad (SOC y consultoría).",
     "Systems and Network Administrator in production environments at telecom operators: Linux, virtualisation with Proxmox and VMware, multi-vendor networks and monitoring with Zabbix and SNMP, with a background in cybersecurity (SOC and consulting)."),
    ("Contactar por LinkedIn", "Contact me on LinkedIn"),
    ("Ver GitHub", "View GitHub"),
    ("Retrato de Antonio J. Pérez, en blanco y negro, con gafas y americana",
     "Black and white portrait of Antonio J. Pérez, wearing glasses and a blazer"),
    ("Fabricantes de red en producción", "Network vendors in production"),
    ('<dt class="stat-label">Certificaciones</dt>', '<dt class="stat-label">Certifications</dt>'),
    ("Artículos técnicos publicados", "Technical articles published"),
    ("Herramientas open source propias", "Open source tools of my own"),

    # Sobre mí
    ('use href="#sec-user"/></svg>Sobre mí', 'use href="#sec-user"/></svg>About me'),
    ("Empecé en la logística. Me formé como Técnico Superior en Gestión del Transporte y pasé casi diez años gestionando transporte, tráfico y clientes.",
     "I started out in logistics: I trained in Transport Management (Higher Vocational Diploma) and spent almost ten years managing transport, traffic and customers."),
    ("En 2020 di el salto a IT con el ciclo superior de Administración de Sistemas Informáticos en Red. Empecé en ciberseguridad, como analista en el SOC de EY y como consultor en KPMG, elaborando planes directores según el NIST Cybersecurity Framework.",
     "In 2020 I moved into IT with a Higher Vocational Diploma in Network Systems Administration. I began in cybersecurity, as an analyst in EY's SOC and as a consultant at KPMG, building cybersecurity roadmaps based on the NIST Cybersecurity Framework."),
    ("Desde 2023 trabajo en sistemas y redes de operador: primero en el NOC de Wiber, donde implanté la monitorización desde cero, y, tras la adquisición por Avatel Telecom, en Plataforma Base. Quiero seguir creciendo como administrador de sistemas en Linux, virtualización, redes, automatización y alta disponibilidad.",
     "Since 2023 I have worked on carrier systems and networks: first in Wiber's NOC, where I built monitoring from scratch, and, after the acquisition by Avatel Telecom, as a systems administrator on the corporate platform. I want to keep growing in this role, with a focus on Linux, virtualisation, networking, automation and high availability."),

    # Experiencia
    ('use href="#sec-briefcase"/></svg>Experiencia', 'use href="#sec-briefcase"/></svg>Experience'),
    ("Lo que hago y he hecho en cada puesto, sin adornos.", "What I do and have done in each role, without embellishment."),
    ("ene. 2026</time> – actualidad", "Jan 2026</time> – present"),
    (">ene. 2023<", ">Jan 2023<"),
    (">ene. 2026<", ">Jan 2026<"),
    (">ene. 2023<", ">Jan 2023<"),
    (">sept. 2022<", ">Sep 2022<"),
    (">mar. 2022<", ">Mar 2022<"),
    (">may. 2022<", ">May 2022<"),
    (">may. 2010<", ">May 2010<"),
    (">jun. 2019<", ">Jun 2019<"),
    ("Administrador de sistemas (Plataforma Base)", "Systems Administrator"),
    ("Me incorporé tras la adquisición de Wiber por Avatel Telecom. Administro la plataforma de sistemas corporativa en producción.",
     "I joined after Avatel Telecom acquired Wiber. I run the corporate systems platform in production."),
    ("Administro y mantengo servidores Linux (Oracle Linux y Red Hat) en el entorno de producción corporativo.",
     "I administer and maintain Linux servers (Oracle Linux and Red Hat) in the corporate production environment."),
    ("Gestiono infraestructura virtualizada con VMware vSphere: creo y configuro máquinas virtuales según las necesidades de cada departamento.",
     "I manage virtualised infrastructure with VMware vSphere, creating and configuring virtual machines for each department's needs."),
    ("Amplío y administro volúmenes LVM para mantener el espacio y la disponibilidad de los sistemas.",
     "I extend and manage LVM volumes so systems stay available and never run out of space."),
    ("Aplico actualizaciones, parches y cambios de configuración en sistemas críticos, y resuelvo incidencias y tickets internos de plataforma.",
     "I apply updates, patches and configuration changes on critical systems, and resolve platform incidents and internal tickets."),
    ('aria-label="Tecnologías del blog"', 'aria-label="Blog technologies"'),
    ('aria-label="Tecnologías"', 'aria-label="Technologies"'),
    ("Técnico NOC", "NOC Technician"),
    ("Sistemas y red de un operador de telecomunicaciones: virtualización, equipos de red multifabricante y monitorización.",
     "Systems and network for a telecom operator: virtualisation, multi-vendor network equipment and monitoring."),
    ("Monitorización con Zabbix, desde cero", "Zabbix monitoring, from scratch"),
    ("Cuando llegué no había monitorización activa: las caídas se conocían cuando llamaban los clientes. Diseñé e implanté Zabbix, con paneles en Grafana, para detectar los problemas antes de que llegaran al cliente. Cubría servidores y hosts Proxmox, OLT, switches, routers, los BRAS del core y antenas WiMAX, por SNMP y con plantillas propias cuando hacían falta.",
     "When I arrived there was no active monitoring: outages were discovered when customers called. I designed and deployed Zabbix, with Grafana dashboards, to catch problems before they reached customers. It covered servers and Proxmox hosts, OLTs, switches, routers, the core BRAS and WiMAX antennas, over SNMP and with my own templates where needed."),
    ("Administré servidores y máquinas virtuales en Proxmox (LXC y KVM).",
     "I administered servers and virtual machines on Proxmox (LXC and KVM)."),
    ("Configuré y mantuve OLT, routers y switches MikroTik, Huawei y Cisco en la red de operador: routing, VLANs y resolución de incidencias.",
     "I configured and maintained MikroTik, Huawei and Cisco OLTs, routers and switches on the carrier network: routing, VLANs and troubleshooting."),
    ("Desplegué servicios con Docker y automaticé tareas repetitivas con Python y Bash.",
     "I deployed services with Docker and automated repetitive tasks with Python and Bash."),
    ("Apliqué hardening y gestión de accesos, y gestioné la plataforma de IPTV del servicio de televisión de la compañía.",
     "I applied hardening and access management, and managed the IPTV platform for the company's TV service."),
    ("Coordiné con otros departamentos la respuesta a incidentes.",
     "I coordinated incident response with other departments."),
    ("Consultor de ciberseguridad", "Cybersecurity Consultant"),
    ("Elaboré planes directores de ciberseguridad siguiendo el NIST Cybersecurity Framework (CSF).",
     "I built cybersecurity roadmaps based on the NIST Cybersecurity Framework (CSF)."),
    ("Participé en auditorías de ciberseguridad según ISO 27001 y en evaluaciones de riesgos tecnológicos, con planes de acción para cada control.",
     "I took part in ISO 27001 cybersecurity audits and technology risk assessments, with action plans for each control."),
    ("Redacté planes de continuidad de negocio y de recuperación ante desastres.",
     "I wrote business continuity and disaster recovery plans."),
    ("Diseñé e impartí talleres técnicos de Microsoft Sentinel a equipos de cliente.",
     "I designed and delivered Microsoft Sentinel technical workshops for client teams."),
    ("Analista SOC", "SOC Analyst"),
    ("Monitoricé eventos de seguridad en tiempo real con IBM QRadar y analicé alertas en Microsoft Sentinel.",
     "I monitored security events in real time with IBM QRadar and analysed alerts in Microsoft Sentinel."),
    ("Gestioné incidentes en TheHive, desde la asignación de tareas hasta su resolución.",
     "I handled incidents in TheHive, from task assignment to resolution."),
    ("Analicé correos sospechosos y casos de phishing.", "I analysed suspicious emails and phishing cases."),
    ("Gestioné vulnerabilidades y elaboré informes con recomendaciones para el cliente final.",
     "I managed vulnerabilities and wrote reports with recommendations for the end client."),
    ("Gestión de transporte y logística", "Transport and logistics management"),
    ("Administración del transporte, tráfico y atención al cliente.", "Transport administration, traffic management and customer service."),
    ("Ver trayectoria en LinkedIn", "See my full career on LinkedIn"),

    # Proyectos
    ('use href="#sec-branch"/></svg>Proyectos', 'use href="#sec-branch"/></svg>Projects'),
    ("Herramientas open source que he diseñado y mantengo.", "Open source tools I have designed and maintain."),
    ("Lista diaria de direcciones IP maliciosas, atacantes y servidores de control de botnets, que se carga sola en el firewall de routers MikroTik con RouterOS v7.",
     "A daily list of malicious IP addresses, attackers and botnet command-and-control servers that loads itself into the firewall of MikroTik routers running RouterOS v7."),
    ("<dt>Problema</dt>", "<dt>Problem</dt>"),
    ("<dt>Cómo funciona</dt>", "<dt>How it works</dt>"),
    ("<dt>Decisiones técnicas</dt>", "<dt>Technical decisions</dt>"),
    ("<dt>Mi papel</dt>", "<dt>My role</dt>"),
    ("Llevar a mano las listas públicas de amenazas a un router MikroTik es tedioso, y una lista mal generada puede bloquear tráfico legítimo, por ejemplo rangos enteros de una CDN.",
     "Getting public threat lists onto a MikroTik router by hand is tedious, and a badly generated list can block legitimate traffic, such as entire CDN ranges."),
    ("Un flujo diario de GitHub Actions descarga los feeds, descarta rangos privados y reservados, resta los rangos de CDN, agrega redes y publica la lista en una rama propia. El router la descarga por HTTPS una vez al día.",
     "A daily GitHub Actions workflow downloads the feeds, drops private and reserved ranges, subtracts CDN ranges, aggregates networks and publishes the list on its own branch. The router downloads it over HTTPS once a day."),
    ("Controles antes de publicar: tamaño mínimo y máximo, variación respecto al día anterior y fuentes obligatorias. Si algo falla, no se publica nada.",
     "Checks before publishing: minimum and maximum size, change compared with the previous day and required sources. If anything fails, nothing is published."),
    ("Los rangos de Cloudflare, Fastly y CloudFront se restan en cada build, con un tope de seguridad.",
     "Cloudflare, Fastly and CloudFront ranges are subtracted on every build, with a safety cap."),
    ("El router solo lee datos: verifica el certificado, valida cada línea y nunca ejecuta nada del archivo.",
     "The router only reads data: it verifies the certificate, validates every line and never executes anything from the file."),
    ("El bloqueo va en <code>/ip firewall raw</code>, antes del connection tracking, para que apenas cueste CPU.",
     "Blocking happens in <code>/ip firewall raw</code>, before connection tracking, so it costs almost no CPU."),
    ("Pruebas de extremo a extremo contra RouterOS real.", "End-to-end tests against real RouterOS devices."),
    ("Proyecto personal: lo diseñé, lo desarrollo y lo mantengo yo, incluidos el CI y la documentación.",
     "Personal project: I designed it, and I develop and maintain it, including CI and documentation."),
    ("Proyecto personal: lo diseñé, lo desarrollo y lo mantengo yo.",
     "Personal project: I designed it, and I develop and maintain it."),
    ('aria-label="Cómo funciona MikroBlockList"', 'aria-label="How MikroBlockList works"'),
    ("Feeds públicos de amenazas", "Public threat feeds"),
    ("GitHub Action diaria<small>filtra, agrega y valida</small>", "Daily GitHub Action<small>filters, aggregates and validates</small>"),
    ("Rama <code>lists</code><small>full y lite, IPv4 e IPv6</small>", "<code>lists</code> branch<small>full and lite, IPv4 and IPv6</small>"),
    ("Firewall raw de RouterOS<small>descarga por HTTPS una vez al día</small>", "RouterOS raw firewall<small>downloads over HTTPS once a day</small>"),
    ("Captura del comprobador de MikroBlockList: una IP de ejemplo aparece como bloqueada, con la variante de lista que la incluye y la fuente que la reporta",
     "Screenshot of the MikroBlockList checker: a sample IP shown as blocked, with the list variant that includes it and the source that reports it"),
    ("Comprobador público: dice si una IP está en la lista y por qué fuente.", "Public checker: tells you whether an IP is on the list and which source reported it."),
    ("Código en GitHub", "Code on GitHub"),
    ("Documentación", "Documentation"),
    ("¿Está mi IP listada?", "Is my IP listed?"),
    ("Instalador de Oxidized para un contenedor LXC de Proxmox que guarda automáticamente la configuración de routers, switches y firewalls.",
     "An Oxidized installer for a Proxmox LXC container that automatically backs up router, switch and firewall configurations."),
    ("Sin copias de la configuración de los equipos de red, un cambio erróneo o una avería obliga a reconstruirla a mano. Oxidized lo resuelve, pero dejarlo bien instalado y protegido lleva su tiempo.",
     "Without backups of network device configurations, a bad change or a failure means rebuilding them by hand. Oxidized solves that, but installing and securing it properly takes time."),
    ("Un único script se ejecuta dentro de un LXC, pregunta por menús (o por variables de entorno, para instalaciones desatendidas) y deja Oxidized como servicio de systemd, con nginx delante. Cada cambio de configuración queda como un commit en Git.",
     "A single script runs inside an LXC, asks questions through menus (or environment variables for unattended installs) and sets Oxidized up as a systemd service behind nginx. Every configuration change becomes a Git commit."),
    ("Seguro por defecto: solo SSH con huellas verificadas, web por HTTPS con usuario y contraseña, y secretos fuera de la web.",
     "Secure by default: SSH only with verified host keys, HTTPS web interface with a username and password, and secrets kept out of the web UI."),
    ("Los avisos por Telegram no incluyen el diff, porque las configuraciones llevan secretos (hashes, comunidades SNMP, claves VPN).",
     "Telegram alerts do not include the diff, because configurations contain secrets (hashes, SNMP communities, VPN keys)."),
    ("Push opcional a Gitea o GitHub con una deploy key generada en la instalación.",
     "Optional push to Gitea or GitHub with a deploy key generated during installation."),
    ("La instalación apunta a una versión etiquetada, no a <code>main</code>, para saber qué código se ejecuta como root.",
     "Installation targets a tagged release, not <code>main</code>, so you know exactly what code runs as root."),
    ("Un solo archivo, sin dependencias externas, con menús en español e inglés.",
     "A single file, no external dependencies, with menus in Spanish and English."),
    ('aria-label="Cómo funciona oxidized-proxmox-lxc"', 'aria-label="How oxidized-proxmox-lxc works"'),
    ("Routers, switches y firewalls", "Routers, switches and firewalls"),
    ("Oxidized en un LXC de Proxmox<small>lee la configuración por SSH, con huellas verificadas</small>",
     "Oxidized in a Proxmox LXC<small>reads configurations over SSH with verified host keys</small>"),
    ("Repositorio Git<small>un commit por cada cambio; push opcional a Gitea o GitHub</small>",
     "Git repository<small>one commit per change; optional push to Gitea or GitHub</small>"),
    ("Web HTTPS con nginx<small>historial y diffs; aviso por Telegram sin secretos</small>",
     "HTTPS web UI with nginx<small>history and diffs; Telegram alerts without secrets</small>"),
    ('aria-label="Salida del instalador al terminar"', 'aria-label="Installer output on completion"'),
    ("Salida del instalador al terminar, según el README del proyecto.", "Installer output on completion, as shown in the project README."),

    # Habilidades
    ('use href="#sec-wrench"/></svg>Habilidades', 'use href="#sec-wrench"/></svg>Skills'),
    ("Ordenadas por relevancia. Distingo lo que uso en producción de lo que he trabajado en formación y en mi laboratorio.",
     "Ordered by relevance. I separate what I use in production from what I have worked with in training and in my lab."),
    ('<span class="chip">En producción</span>', '<span class="chip">In production</span>'),
    ('<span class="chip chip--lab">Formación y laboratorio</span>', '<span class="chip chip--lab">Training and lab</span>'),
    ("Virtualización y contenedores", "Virtualisation and containers"),
    ('use href="#si-network"/></svg>Redes', 'use href="#si-network"/></svg>Networking'),
    ('use href="#si-activity"/></svg>Monitorización', 'use href="#si-activity"/></svg>Monitoring'),
    ("Plantillas propias", "Custom templates"),
    ('use href="#si-code"/></svg>Automatización', 'use href="#si-code"/></svg>Automation'),
    ('use href="#si-shield"/></svg>Seguridad', 'use href="#si-shield"/></svg>Security'),
    ("Gestión de accesos", "Access management"),
    ("Análisis de alertas", "Alert analysis"),
    ("Gestión de vulnerabilidades", "Vulnerability management"),
    ("> (laboratorio)<", "> (lab)<"),
    ("También en laboratorio", "Also in my lab"),
    ('<span class="chip-note">certificado</span>', '<span class="chip-note">certified</span>'),
    ("IA aplicada: Claude Code", "Applied AI: Claude Code"),
    ("Modelos locales", "Local models"),
    ("svg>Idiomas</dt>", "svg>Languages</dt>"),
    ('Español<span class="chip-note">nativo</span>', 'Spanish<span class="chip-note">native</span>'),
    ('Inglés<span class="chip-note">B1</span>', 'English<span class="chip-note">B1</span>'),

    # Certificaciones
    ("(credencial en Credly)", "(credential on Credly)"),
    ("(verificación en LPI)", "(verification at LPI)"),
    ("Ver credenciales en Credly", "View credentials on Credly"),
    ('use href="#sec-award"/></svg>Certificaciones', 'use href="#sec-award"/></svg>Certifications'),
    ("<h3>Formación</h3>", "<h3>Education</h3>"),
    ('<p class="edu-title">CFGS Administración de Sistemas Informáticos en Red</p>',
     '<p class="edu-title">Higher Vocational Diploma in Network Systems Administration (CFGS ASIR)</p>'),
    ('aria-hidden="true"><use href="#i-award"/></svg>Matrícula de Honor</p>', 'aria-hidden="true"><use href="#i-award"/></svg>Graduated with Honours (Matrícula de Honor)</p>'),

    # Blog
    ('use href="#sec-file"/></svg>Blog técnico', 'use href="#sec-file"/></svg>Technical blog'),
    ('Escribo en <a href="https://tengoping.com" target="_blank" rel="noopener">tengoping.com</a> sobre Linux, redes, seguridad y self-hosting.',
     'I write about Linux, networking, security and self-hosting on <a href="https://tengoping.com" target="_blank" rel="noopener">tengoping.com</a> (in Spanish).'),
    ("Captura de la portada de tengoping.com: «Blog técnico de sysadmin y redes, en español», con el número de artículos y categorías",
     "Screenshot of the tengoping.com home page: a Spanish-language sysadmin and networking blog, with its article and category counts"),
    ("Más de <span data-rss=\"count\">§</span> guías prácticas, probadas en producción y en mi homelab, que se pueden seguir paso a paso. El sitio también lo diseño y mantengo yo: estático con Astro y MDX, búsqueda con Pagefind, cabeceras de seguridad y despliegue automático en Cloudflare Pages.",
     "More than <span data-rss=\"count\">§</span> hands-on guides, tested in production and in my homelab, that you can follow step by step. I also design and run the site myself: static with Astro and MDX, Pagefind search, security headers and automatic deployment on Cloudflare Pages."),
    ("Leer el blog", "Read the blog"),
    ("Últimos artículos", "Latest articles (in Spanish)"),
    ('<span class="article-meta">Seguridad</span>', '<span class="article-meta">Security</span>'),
    ('<span class="article-meta">Contenedores</span>', '<span class="article-meta">Containers</span>'),
    ('<span class="article-meta">Virtualización</span>', '<span class="article-meta">Virtualisation</span>'),
    ('<span class="article-meta">Redes</span>', '<span class="article-meta">Networking</span>'),
    ('<span class="article-meta">Monitorización</span>', '<span class="article-meta">Monitoring</span>'),
    ('<span class="article-meta">Automatización</span>', '<span class="article-meta">Automation</span>'),
    ('<span class="article-meta">Sistemas</span>', '<span class="article-meta">Systems</span>'),

    # Pie
    ('<span class="status-dot" aria-hidden="true"></span>Contacto</p>', '<span class="status-dot" aria-hidden="true"></span>Contact</p>'),
    ("¿Hablamos?", "Let's talk"),
    ("La forma más rápida de contactarme es por LinkedIn.", "The quickest way to reach me is on LinkedIn."),
    ("Antonio J. Pérez · Systems and Network Administrator</p>", "Antonio J. Pérez · Systems and Network Administrator</p>"),
    ("© Todos los derechos reservados.", "© All rights reserved."),
    (">Volver arriba<", ">Back to top<"),
]

# Textos que pueden no estar siempre (dependen de los artículos que traiga el RSS).
OPTIONAL = {p[0] for p in PAIRS if 'class="article-meta"' in p[0]}

# Rutas relativas: en/ está un nivel por debajo.
PATH_FIXES = [
    ('href="styles.css"', 'href="../styles.css"'),
    ('src="main.js"', 'src="../main.js"'),
    ('src="theme.js"', 'src="../theme.js"'),
    ('aria-label="Modo oscuro" title="Modo oscuro"', 'aria-label="Dark mode" title="Dark mode"'),
    ('href="favicon.svg"', 'href="../favicon.svg"'),
    ('href="apple-touch-icon.png"', 'href="../apple-touch-icon.png"'),
    ('src="img/', 'src="../img/'),
]

# Textos en español que no deben quedar en la versión inglesa.
LEFTOVER = re.compile(r"\b(Sobre mí|Experiencia|Proyectos|Habilidades|Contacto|Certificaciones|"
                      r"Saltar al contenido|Código en GitHub|Documentación|Leer el blog)\b")


MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
COUNT = re.compile(r'(<span data-rss="count">)(\d+)(</span>)')


def build(src: str) -> str:
    # El contador lo actualiza tools/update_from_rss.py: se aparta para que las traducciones no dependan del número.
    counts = {m.group(2) for m in COUNT.finditer(src)}
    if len(counts) != 1:
        raise SystemExit(f"Contadores data-rss incoherentes en index.html: {sorted(counts)}")
    count = counts.pop()
    out = COUNT.sub(r"\g<1>§\g<3>", src)
    missing = []
    for es, en in PAIRS:
        if es in out:
            out = out.replace(es, en)
        elif en not in out and es not in OPTIONAL:
            missing.append(es)
    if missing:
        raise SystemExit("Faltan textos en index.html (actualiza tools/build_en.py):\n- "
                         + "\n- ".join(m[:90] for m in missing))
    out = out.replace('<span data-rss="count">§</span>', f'<span data-rss="count">{count}</span>')
    # Fechas de los artículos, a partir del atributo datetime
    out = re.sub(r'<time datetime="(\d{4})-(\d{2})">[^<]*</time></span>',
                 lambda m: f'<time datetime="{m.group(1)}-{m.group(2)}">{MONTHS_EN[int(m.group(2)) - 1]} {m.group(1)}</time></span>',
                 out)
    for a, b in PATH_FIXES:
        out = out.replace(a, b)
    # URL canónica y og:url de la versión inglesa
    out = re.sub(r'(<link rel="canonical" href=")([^"]+)(")', lambda m: m.group(1) + m.group(2) + "en/" + m.group(3), out)
    out = re.sub(r'(<meta property="og:url" content=")([^"]+)(")', lambda m: m.group(1) + m.group(2) + "en/" + m.group(3), out)
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", out, flags=re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    left = sorted(set(LEFTOVER.findall(body)))
    if left:
        raise SystemExit(f"Quedan textos sin traducir en en/index.html: {left}")
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    html = build(SRC.read_text(encoding="utf-8"))
    if "--check" in sys.argv:
        current = DST.read_text(encoding="utf-8") if DST.exists() else ""
        if current != html:
            print("en/index.html no está al día: ejecuta python tools/build_en.py")
            return 1
        print("en/index.html al día")
        return 0
    DST.parent.mkdir(exist_ok=True)
    DST.write_text(html, encoding="utf-8", newline="\n")
    print(f"Generado {DST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
