/* Animaciones ligeras: barra de progreso, sección activa, aparición al hacer scroll, terminal que se escribe,
   contadores del hero, mapa de red del hero y paralaje de la foto.
   Sin dependencias. Con prefers-reduced-motion solo se mantiene lo que no es movimiento. */
(function () {
  "use strict";

  /* La web se mudó: quien llegue por la dirección antigua va a la nueva, misma página. */
  if (location.hostname === "psycomy.github.io") {
    location.replace("https://antoniojperez.tengoping.com" + location.pathname + location.search + location.hash);
    return;
  }

  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Botón de tema (theme.js ya ha aplicado el tema antes de pintar) */
  var toggle = document.querySelector(".theme-toggle");
  if (toggle && typeof window.setTheme === "function") {
    var sync = function () { toggle.setAttribute("aria-pressed", String(root.getAttribute("data-theme") === "dark")); };
    toggle.hidden = false;
    sync();
    toggle.addEventListener("click", function () {
      /* Un fotograma sin transiciones: todo cambia de color a la vez */
      root.classList.add("theme-switching");
      window.setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
      sync();
      window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () { root.classList.remove("theme-switching"); });
      });
    });
    new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  }

  /* Barra de progreso de lectura */
  var bar = document.querySelector(".scroll-progress");
  if (bar) {
    var ticking = false;
    var update = function () {
      var max = root.scrollHeight - window.innerHeight;
      bar.style.transform = "scaleX(" + (max > 0 ? Math.min(window.scrollY / max, 1) : 0) + ")";
      ticking = false;
    };
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* Menú en una fila: si los nombres no caben (en móvil, sobre todo en español), se cambian por
     los iconos de cada sección, como el botón de LinkedIn. El nombre sigue en el enlace para
     lectores de pantalla y como title. theme.js ya ha puesto .nav-fit antes de pintar. */
  (function () {
    var nav = document.querySelector(".site-header nav");
    var list = nav && nav.querySelector(".nav");
    if (!list) { root.classList.remove("nav-fit"); return; }
    var icons = { "sobre-mi": "sec-user", "experiencia": "sec-briefcase", "proyectos": "sec-branch",
      "habilidades": "sec-wrench", "blog": "sec-file", "contacto": "sec-message" };
    Array.prototype.forEach.call(list.querySelectorAll("a"), function (a) {
      var icon = icons[a.getAttribute("href").slice(1)];
      var text = a.textContent;
      var label = document.createElement("span");
      label.className = "nav-label";
      label.textContent = text;
      a.textContent = "";
      if (icon) a.insertAdjacentHTML("beforeend", '<svg class="nav-icon" aria-hidden="true"><use href="#' + icon + '"/></svg>');
      a.appendChild(label);
      a.title = text;
    });
    var stacked = window.matchMedia("(max-width: 880px)");
    var fit = function () {
      root.classList.remove("nav-as-icons");
      if (stacked.matches && list.scrollWidth > nav.clientWidth + 1) root.classList.add("nav-as-icons");
    };
    if ("ResizeObserver" in window) new ResizeObserver(fit).observe(nav);
    else window.addEventListener("resize", fit);
    fit();
  })();

  /* Sección activa en el menú: la última cuyo principio ha pasado bajo la cabecera, y al llegar
     al final de la página, la última del menú. No depende de una franja a mitad de pantalla,
     que con las secciones plegadas en móvil (página corta) no alcanzaban las últimas.
     Las secciones sin enlace (Certificaciones) dejan marcada la anterior; arriba del todo, ninguna. */
  var links = Array.prototype.slice.call(document.querySelectorAll('.nav a[href^="#"]'));
  var spyTargets = links.map(function (a) {
    return { link: a, el: document.getElementById(a.getAttribute("href").slice(1)) };
  }).filter(function (t) { return t.el; });
  if (spyTargets.length) {
    var spyHeader = document.querySelector(".site-header");
    var spyPending = false;
    var spyForced = null, spySettled = false, spyTimer = 0;
    var spyMark = function (current) {
      spyTargets.forEach(function (t) { t.link.classList.toggle("is-active", t === current); });
    };
    var spyUpdate = function () {
      spyPending = false;
      if (spyForced) return;
      var vh = window.innerHeight, y = window.scrollY;
      var line = (spyHeader ? spyHeader.getBoundingClientRect().bottom : 0) + 32;
      /* En la última pantalla de recorrido la línea baja hasta el borde inferior: así también se
         marcan las secciones del final, que no pueden subir hasta la cabecera. */
      var rest = document.documentElement.scrollHeight - vh - y;
      var zone = vh * 0.6;
      if (y > 0 && rest < zone) line += (vh - line) * (1 - Math.max(rest, 0) / zone);
      var current = null;
      spyTargets.forEach(function (t) { if (t.el.getBoundingClientRect().top <= line) current = t; });
      spyMark(current);
    };
    var spySchedule = function () {
      if (!spyPending) { spyPending = true; window.requestAnimationFrame(spyUpdate); }
    };
    /* Al tocar un enlace del menú, su sección queda marcada durante el salto y hasta que se
       vuelva a desplazar la página. */
    var spyRelease = function () { spyForced = null; spySchedule(); };
    links.forEach(function (a) {
      a.addEventListener("click", function () {
        var t = spyTargets.filter(function (s) { return s.link === a; })[0];
        if (!t) return;
        spyForced = t; spySettled = false;
        spyMark(t);
        clearTimeout(spyTimer);
        spyTimer = setTimeout(function () { spySettled = true; }, 1200);
      });
    });
    var spyUserScroll = function () { if (spyForced) spyRelease(); };
    window.addEventListener("wheel", spyUserScroll, { passive: true });
    window.addEventListener("touchmove", spyUserScroll, { passive: true });
    window.addEventListener("keydown", function (e) {
      if (/^(Arrow|Page|Home|End| )/.test(e.key)) spyUserScroll();
    });
    window.addEventListener("scrollend", function () { if (spyForced) spySettled = true; });
    window.addEventListener("scroll", function () {
      if (spyForced && spySettled) { clearTimeout(spyTimer); spyTimer = setTimeout(spyRelease, 150); }
      spySchedule();
    }, { passive: true });
    window.addEventListener("resize", spySchedule);
    /* Al abrir o cerrar una sección cambia la altura de la página sin que haya scroll */
    if ("ResizeObserver" in window) new ResizeObserver(spySchedule).observe(document.body);
    spyUpdate();
  }

  /* Acordeón en móvil: cada sección muestra solo su título y se despliega al tocarlo, para que la
     página no se haga larga. Se abre sola al llegar desde el menú o un enlace (#id) y al buscar
     texto con el navegador (hidden="until-found"). En pantallas anchas todo queda como siempre. */
  (function () {
    var mobile = window.matchMedia("(max-width: 640px)");
    var chevron = '<svg class="section-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
    var items = Array.prototype.slice.call(document.querySelectorAll("main .section")).map(function (section) {
      var title = section.querySelector(".section-title");
      var body = section.querySelector(".section-body");
      if (!title || !body) return null;
      if (!body.id) body.id = section.id + "-body";
      return { section: section, title: title, body: body, button: null };
    }).filter(Boolean);
    if (!items.length) return;

    var setOpen = function (item, open) {
      if (!item.button) return;
      item.section.classList.toggle("is-open", open);
      item.button.setAttribute("aria-expanded", String(open));
      if (open) item.body.removeAttribute("hidden");
      else item.body.setAttribute("hidden", "until-found");
    };

    var enable = function () {
      items.forEach(function (item) {
        if (item.button) return;
        var button = document.createElement("button");
        button.type = "button";
        button.className = "section-toggle";
        button.setAttribute("aria-controls", item.body.id);
        while (item.title.firstChild) button.appendChild(item.title.firstChild);
        button.insertAdjacentHTML("beforeend", chevron);
        item.title.appendChild(button);
        item.button = button;
        item.section.classList.add("is-collapsible");
        button.addEventListener("click", function () {
          setOpen(item, !item.section.classList.contains("is-open"));
        });
        setOpen(item, false);
      });
    };
    var disable = function () {
      items.forEach(function (item) {
        if (!item.button) return;
        var chev = item.button.querySelector(".section-chevron");
        if (chev) chev.remove();
        while (item.button.firstChild) item.title.appendChild(item.button.firstChild);
        item.button.remove();
        item.button = null;
        item.body.removeAttribute("hidden");
        item.section.classList.remove("is-collapsible", "is-open");
      });
    };

    /* Abre la sección que contiene el destino de un enlace interno */
    var openFor = function (id) {
      var target = id && document.getElementById(id);
      if (!target) return false;
      var opened = false;
      items.forEach(function (item) {
        if (item.button && item.section.contains(target) && !item.section.classList.contains("is-open")) {
          setOpen(item, true);
          opened = true;
        }
      });
      return opened;
    };
    document.addEventListener("click", function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#"]');
      if (a) openFor(decodeURIComponent(a.getAttribute("href").slice(1)));
    }, true);
    window.addEventListener("hashchange", function () { openFor(decodeURIComponent(location.hash.slice(1))); });
    items.forEach(function (item) {
      item.body.addEventListener("beforematch", function () { setOpen(item, true); });
    });
    window.addEventListener("beforeprint", function () { items.forEach(function (item) { setOpen(item, true); }); });

    var apply = function () { if (mobile.matches) enable(); else disable(); };
    apply();
    if (mobile.addEventListener) mobile.addEventListener("change", apply);
    else if (mobile.addListener) mobile.addListener(apply);

    /* Si se llega con #id a algo plegado, se abre y se vuelve a llevar a la vista */
    var hash = decodeURIComponent(location.hash.slice(1));
    if (openFor(hash)) {
      var el = document.getElementById(hash);
      if (el) window.requestAnimationFrame(function () { el.scrollIntoView(); });
    }
  })();

  /* Cabecera fija: al saltar a una sección, el título queda justo debajo de ella. Su altura cambia
     con el ancho (en móvil el menú puede ocupar dos filas), así que se mide. */
  var siteHeader = document.querySelector(".site-header");
  if (siteHeader && "ResizeObserver" in window) {
    new ResizeObserver(function () {
      root.style.setProperty("--header-offset", siteHeader.offsetHeight + 16 + "px");
    }).observe(siteHeader);
  }

  /* Terminal: una línea por elemento y marcas en color (también sin animación) */
  var terms = Array.prototype.slice.call(document.querySelectorAll(".terminal"));
  terms.forEach(function (fig) {
    var code = fig.querySelector("code");
    if (!code) return;
    var lines = code.textContent.replace(/\n$/, "").split("\n");
    code.textContent = "";
    lines.forEach(function (text) {
      var line = document.createElement("span");
      line.className = "t-line";
      var m = /^(\s*)(✔|›)(.*)$/.exec(text);
      if (m) {
        var mark = document.createElement("span");
        mark.className = m[2] === "✔" ? "t-ok" : "t-arrow";
        mark.textContent = m[2];
        line.appendChild(document.createTextNode(m[1]));
        line.appendChild(mark);
        line.appendChild(document.createTextNode(m[3]));
      } else {
        line.textContent = text || " ";
      }
      code.appendChild(line);
    });
  });

  /* Mapa de red (hero y tarjeta de contacto): nodos y enlaces que se desvanecen lejos de un foco,
     paquetes que viajan despacio por los enlaces y nodos que se encienden cerca del cursor.
     Con reducir movimiento se dibuja una vez, quieto. Solo se anima mientras su bloque se ve.
     opts: className; focus(rect del canvas) -> { x, y, r }; step(ancho); colors() -> { accent, line } en "r,g,b". */
  var netMap = function (host, opts) {
    var canvas = document.createElement("canvas");
    if (!canvas.getContext) return;
    canvas.className = opts.className;
    canvas.setAttribute("aria-hidden", "true");
    host.insertBefore(canvas, host.firstChild);
    var ctx = canvas.getContext("2d");

    var W = 0, H = 0, cx = 0, cy = 0, R = 1, dpr = 1;
    var nodes = [], links = [], packets = [];
    var mx = -1e4, my = -1e4;
    var accent = "", line = "";
    var visible = true, running = false, last = 0;

    var colors = function () { var c = opts.colors(); accent = c.accent; line = c.line; };

    /* Generador con semilla: la red es siempre la misma para un mismo tamaño */
    var seed = 11;
    var rnd = function () { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };

    /* Intensidad: máxima en el foco y nula lejos de él, para no competir con el texto */
    var weight = function (x, y) {
      var d = Math.hypot(x - cx, (y - cy) * 1.15) / R;
      return d >= 1 ? 0 : Math.pow(1 - d, 1.3);
    };

    var build = function () {
      var c = canvas.getBoundingClientRect(), f = opts.focus(c);
      W = c.width; H = c.height;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cx = f.x; cy = f.y; R = f.r;

      seed = 11; nodes = []; links = []; packets = [];
      var step = opts.step(W);
      for (var y = step / 2; y < H; y += step) {
        for (var x = step / 2; x < W; x += step) {
          var nx = x + (rnd() - .5) * step * .8, ny = y + (rnd() - .5) * step * .8;
          var w = weight(nx, ny);
          if (w > .04) nodes.push({ x: nx, y: ny, w: w, r: rnd() < .18 ? 3 : 2, heat: 0 });
        }
      }
      nodes.forEach(function (a, i) {
        nodes.map(function (b, j) { return { j: j, d: Math.hypot(a.x - b.x, a.y - b.y) }; })
          .filter(function (o) { return o.j !== i && o.d < step * 1.9; })
          .sort(function (p1, p2) { return p1.d - p2.d; })
          .slice(0, 2)
          .forEach(function (o) {
            var dup = links.some(function (l) { return (l.a === i && l.b === o.j) || (l.a === o.j && l.b === i); });
            if (!dup) links.push({ a: i, b: o.j, len: o.d });
          });
      });
      var count = Math.min(6, Math.round(links.length / 8));
      for (var k = 0; k < count; k++) {
        packets.push({ l: links[Math.floor(rnd() * links.length)], from: null, t: rnd() });
      }
      packets.forEach(function (pk) { if (pk.l) pk.from = pk.l.a; });
    };

    /* Al llegar al final de un enlace, el paquete sigue por otro del mismo nodo */
    var next = function (pk) {
      var at = pk.from === pk.l.a ? pk.l.b : pk.l.a;
      var options = links.filter(function (l) { return l !== pk.l && (l.a === at || l.b === at); });
      pk.l = options.length ? options[Math.floor(Math.random() * options.length)] : links[Math.floor(Math.random() * links.length)];
      pk.from = options.length ? at : pk.l.a;
      pk.t = 0;
    };

    var draw = function (dt) {
      ctx.clearRect(0, 0, W, H);
      nodes.forEach(function (n) {
        var near = Math.max(0, 1 - Math.hypot(n.x - mx, n.y - my) / 170);
        n.heat += (near - n.heat) * Math.min(1, dt * 6);
      });
      ctx.lineWidth = 1;
      links.forEach(function (l) {
        var a = nodes[l.a], b = nodes[l.b], w = Math.min(a.w, b.w), h = Math.min(a.heat, b.heat);
        ctx.strokeStyle = h > .02 ? "rgba(" + accent + "," + (.2 + .5 * h) + ")" : "rgba(" + line + "," + (.32 * w) + ")";
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      });
      nodes.forEach(function (n) {
        var h = n.heat;
        ctx.fillStyle = h > .02 ? "rgba(" + accent + "," + (.35 + .65 * h) + ")" : "rgba(" + line + "," + (.7 * n.w) + ")";
        ctx.beginPath(); ctx.arc(n.x, n.y, n.r + 1.6 * h, 0, 6.2832); ctx.fill();
      });
      packets.forEach(function (pk) {
        if (!pk.l) return;
        pk.t += dt * 42 / pk.l.len;
        if (pk.t >= 1) next(pk);
        var a = nodes[pk.from], b = nodes[pk.from === pk.l.a ? pk.l.b : pk.l.a];
        var x = a.x + (b.x - a.x) * pk.t, y = a.y + (b.y - a.y) * pk.t, w = weight(x, y);
        ctx.fillStyle = "rgba(" + accent + "," + Math.min(1, .25 + w) + ")";
        ctx.beginPath(); ctx.arc(x, y, 2.2, 0, 6.2832); ctx.fill();
      });
    };

    var frame = function (now) {
      if (!running) return;
      var dt = last ? Math.min((now - last) / 1000, .05) : 0;
      last = now;
      draw(dt);
      window.requestAnimationFrame(frame);
    };
    var update = function () {
      var should = !reduce && visible && !document.hidden;
      if (should && !running) { running = true; last = 0; window.requestAnimationFrame(frame); }
      if (!should) running = false;
    };

    colors(); build(); draw(0);

    if (window.ResizeObserver) {
      var pending = false;
      new ResizeObserver(function () {
        if (pending) return;
        pending = true;
        window.requestAnimationFrame(function () { pending = false; build(); draw(0); });
      }).observe(host);
    }
    new MutationObserver(function () { colors(); draw(0); }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    if (reduce) return;

    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) { visible = entries[0].isIntersecting; update(); }).observe(host);
    }
    document.addEventListener("visibilitychange", update);
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      host.addEventListener("pointermove", function (e) {
        var c = canvas.getBoundingClientRect();
        mx = e.clientX - c.left; my = e.clientY - c.top;
      });
      host.addEventListener("pointerleave", function () { mx = my = -1e4; });
    }
    update();
  };

  var rgb = function (name) {
    var v = getComputedStyle(root).getPropertyValue(name).trim().replace("#", "");
    if (v.length === 3) v = v.replace(/./g, "$&$&");
    var n = parseInt(v, 16);
    return (n >> 16 & 255) + "," + (n >> 8 & 255) + "," + (n & 255);
  };

  /* Hero: el foco es la foto */
  var netPhoto = document.querySelector(".hero .hero-photo");
  if (netPhoto) netMap(document.querySelector(".hero"), {
    className: "hero-net",
    focus: function (c) {
      var p = netPhoto.getBoundingClientRect();
      return { x: p.left - c.left + p.width / 2, y: p.top - c.top + p.height / 2, r: Math.max(360, p.width * 2.4) };
    },
    step: function (w) { return w < 700 ? 78 : 96; },
    colors: function () { return { accent: rgb("--accent"), line: rgb("--subtle") }; }
  });

  /* Contacto: foco arriba a la derecha, lejos del texto */
  var netCard = document.querySelector(".contact-card");
  if (netCard) netMap(netCard, {
    className: "contact-net",
    focus: function (c) {
      /* En estrecho el texto ocupa todo el ancho: la red se recoge en la esquina */
      return c.width < 700
        ? { x: c.width, y: 0, r: Math.min(300, c.width * .72) }
        : { x: c.width * .84, y: c.height * .22, r: c.width * .58 };
    },
    step: function (w) { return w < 700 ? 56 : 68; },
    colors: function () { return { accent: rgb("--accent-ink"), line: rgb("--contact-line") }; }
  });

  if (reduce || !("IntersectionObserver" in window)) return;

  /* Terminal: al entrar en pantalla, la salida aparece línea a línea y queda el cursor */
  var typer = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      typer.unobserve(e.target);
      var code = e.target.querySelector("code");
      Array.prototype.forEach.call(code.children, function (line, i) {
        window.setTimeout(function () { line.classList.add("is-on"); }, 150 + i * 110);
      });
    });
  }, { threshold: 0.4 });
  terms.forEach(function (fig) {
    var code = fig.querySelector("code");
    if (!code) return;
    /* La línea del cursor se añade ya, oculta, para que el bloque no cambie de alto al empezar */
    var caret = document.createElement("span");
    caret.className = "t-line";
    caret.innerHTML = '  <span class="t-caret"></span>';
    code.appendChild(caret);
    fig.classList.add("is-typing");
    typer.observe(fig);
  });

  /* Contadores del hero: suben hasta su valor mientras entra la fila de cifras */
  Array.prototype.forEach.call(document.querySelectorAll(".hero .stat-value"), function (dd) {
    var el = dd.querySelector("[data-rss]") || dd;
    var node = el.firstChild;
    if (!node || node.nodeType !== 3) return;
    var m = /\d+/.exec(node.nodeValue);
    if (!m) return;
    var to = +m[0], before = node.nodeValue.slice(0, m.index), after = node.nodeValue.slice(m.index + m[0].length);
    /* El 0 se pone en el primer fotograma: si el navegador no pinta (pestaña en segundo plano,
       capturas automáticas), la cifra real sigue ahí. */
    var start = null;
    var step = function (t) {
      if (start === null) start = t;
      var p = Math.min((t - start) / 900, 1);
      node.nodeValue = before + Math.round(to * (1 - Math.pow(1 - p, 3))) + after;
      if (p < 1) window.requestAnimationFrame(step);
    };
    window.setTimeout(function () { window.requestAnimationFrame(step); }, 550);
  });

  /* Paralaje leve de la foto del hero (solo con ratón y pantalla ancha) */
  var heroBox = document.querySelector(".hero");
  var heroPhoto = heroBox && heroBox.querySelector(".hero-photo");
  if (heroPhoto && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    var wide = window.matchMedia("(min-width: 881px)");
    var drift = false;
    var move = function () {
      var y = window.scrollY;
      heroPhoto.style.translate = wide.matches && y < heroBox.offsetHeight + 200 ? "0 " + Math.min(y * 0.12, 60).toFixed(1) + "px" : "";
      drift = false;
    };
    window.addEventListener("scroll", function () {
      if (!drift) { drift = true; window.requestAnimationFrame(move); }
    }, { passive: true });
  }

  /* Aparición progresiva: solo lo que aún no está en pantalla, para que nada parpadee al cargar. */
  var targets = document.querySelectorAll([
    ".section-head", ".prose", ".timeline-item", ".timeline-more", ".project",
    ".chips-legend", ".skill-card", ".skills-extra", ".cert", ".education",
    ".blog-feature", ".articles-title", ".article-item", ".contact-card"
  ].join(","));

  var reveal = new IntersectionObserver(function (entries) {
    var batch = 0;
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.style.setProperty("--reveal-delay", Math.min(batch, 6) * 80 + "ms");
      e.target.classList.add("is-visible");
      reveal.unobserve(e.target);
      batch++;
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });

  Array.prototype.forEach.call(targets, function (el) {
    if (el.getBoundingClientRect().top > window.innerHeight * 0.92) {
      el.classList.add("reveal");
      reveal.observe(el);
    }
  });
})();
