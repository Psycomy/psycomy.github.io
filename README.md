# antoniojperez.tengoping.com

[![Comprobaciones](https://github.com/Psycomy/psycomy.github.io/actions/workflows/ci.yml/badge.svg)](https://github.com/Psycomy/psycomy.github.io/actions/workflows/ci.yml)
[![Actualizar desde el blog](https://github.com/Psycomy/psycomy.github.io/actions/workflows/rss.yml/badge.svg)](https://github.com/Psycomy/psycomy.github.io/actions/workflows/rss.yml)

Web personal de Antonio J. Pérez, Administrador de Sistemas y Redes: <https://antoniojperez.tengoping.com/>

- HTML, CSS y JavaScript escritos a mano, sin frameworks ni dependencias.
- Desplegada en Cloudflare (Worker con archivos estáticos, `wrangler.jsonc`) con cabeceras de seguridad (`_headers`): CSP estricta, sin scripts en línea.
- Versión en inglés en `/en/`, generada a partir de la española con `tools/build_en.py`.
- Una GitHub Action diaria lee el RSS de [tengoping.com](https://tengoping.com) y actualiza los últimos artículos (`tools/update_from_rss.py`).
- En cada push: `tests/check_site.py` (contenido, enlaces, accesibilidad, SEO, privacidad) y Lighthouse en escritorio y móvil, que debe superar 90 en rendimiento y 95 en el resto.

```sh
python tools/build_en.py      # regenerar la versión en inglés
python tests/check_site.py    # comprobaciones del sitio
npx @lhci/cli autorun         # auditoría Lighthouse (móvil: --config=lighthouserc.mobile.json)
```
