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

  /* Sección activa en el menú */
  var links = Array.prototype.slice.call(document.querySelectorAll('.nav a[href^="#"]'));
  if (links.length && "IntersectionObserver" in window) {
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a) { a.classList.remove("is-active"); });
        var link = byId[e.target.id];
        if (link) link.classList.add("is-active");
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    /* #inicio no tiene enlace: al volver arriba se limpia el marcado. */
    Object.keys(byId).concat("inicio").forEach(function (id) {
      var el = document.getElementById(id);
      if (el) spy.observe(el);
    });
  }

  /* Menú móvil: en móvil la cabecera no es fija, así que al perderla de vista aparece abajo una
     píldora con la sección actual. Al tocarla sube una hoja con todas las secciones.
     Fuera de móvil el CSS no la muestra. */
  (function () {
    var header = document.querySelector(".site-header");
    var nav = header && header.querySelector("nav");
    var list = nav && nav.querySelector(".nav");
    if (!list || !("IntersectionObserver" in window)) return;
    var label = nav.getAttribute("aria-label") || "";
    var svg = function (d) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + d + '"/></svg>';
    };

    var pill = document.createElement("button");
    pill.type = "button";
    pill.className = "nav-pill";
    pill.setAttribute("aria-expanded", "false");
    pill.setAttribute("aria-controls", "nav-sheet");
    pill.innerHTML = svg("M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01") + "<span></span>" + svg("m18 15-6-6-6 6");
    var pillText = pill.querySelector("span");

    var backdrop = document.createElement("div");
    backdrop.className = "nav-sheet-backdrop";
    var sheet = document.createElement("nav");
    sheet.className = "nav-sheet";
    sheet.id = "nav-sheet";
    sheet.setAttribute("aria-label", label);
    var copy = list.cloneNode(true);
    copy.className = "";
    sheet.appendChild(copy);
    document.body.appendChild(pill);
    document.body.appendChild(backdrop);
    document.body.appendChild(sheet);

    var navLinks = Array.prototype.slice.call(list.querySelectorAll("a"));
    var sheetLinks = Array.prototype.slice.call(copy.querySelectorAll("a"));
    var sync = function () {
      var active = list.querySelector("a.is-active");
      pillText.textContent = active ? active.textContent : label;
      sheetLinks.forEach(function (a, i) {
        a.classList.toggle("is-active", navLinks[i] === active);
        if (navLinks[i] === active) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      });
    };
    new MutationObserver(sync).observe(list, { subtree: true, attributes: true, attributeFilter: ["class"] });
    sync();

    var setOpen = function (open) {
      root.classList.toggle("nav-sheet-open", open);
      pill.setAttribute("aria-expanded", String(open));
      if (open) (copy.querySelector("a.is-active") || sheetLinks[0]).focus({ preventScroll: true });
    };
    pill.addEventListener("click", function () { setOpen(true); });
    backdrop.addEventListener("click", function () { setOpen(false); });
    sheetLinks.forEach(function (a) { a.addEventListener("click", function () { setOpen(false); }); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && root.classList.contains("nav-sheet-open")) { setOpen(false); pill.focus(); }
    });

    new IntersectionObserver(function (entries) {
      var away = !entries[0].isIntersecting;
      root.classList.toggle("nav-pill-on", away);
      if (!away) setOpen(false);
    }, { rootMargin: "40px 0px 0px 0px" }).observe(header);
  })();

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

  /* Mapa de red del hero: nodos y enlaces que se desvanecen lejos de la foto, paquetes que
     viajan despacio por los enlaces y nodos que se encienden cerca del cursor.
     Con reducir movimiento se dibuja una vez, quieto. Solo se anima mientras el hero se ve. */
  (function () {
    var hero = document.querySelector(".hero");
    var photo = hero && hero.querySelector(".hero-photo");
    var canvas = document.createElement("canvas");
    if (!photo || !canvas.getContext) return;
    canvas.className = "hero-net";
    canvas.setAttribute("aria-hidden", "true");
    hero.insertBefore(canvas, hero.firstChild);
    var ctx = canvas.getContext("2d");

    var W = 0, H = 0, cx = 0, cy = 0, R = 1, dpr = 1;
    var nodes = [], links = [], packets = [];
    var mx = -1e4, my = -1e4;
    var accent = "", line = "";
    var visible = true, running = false, last = 0;

    var rgb = function (name) {
      var v = getComputedStyle(root).getPropertyValue(name).trim().replace("#", "");
      if (v.length === 3) v = v.replace(/./g, "$&$&");
      var n = parseInt(v, 16);
      return (n >> 16 & 255) + "," + (n >> 8 & 255) + "," + (n & 255);
    };
    var colors = function () { accent = rgb("--accent"); line = rgb("--subtle"); };

    /* Generador con semilla: la red es siempre la misma para un mismo tamaño */
    var seed = 11;
    var rnd = function () { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };

    /* Intensidad: máxima detrás de la foto y nula lejos de ella, para no competir con el texto */
    var weight = function (x, y) {
      var d = Math.hypot(x - cx, (y - cy) * 1.15) / R;
      return d >= 1 ? 0 : Math.pow(1 - d, 1.3);
    };

    var build = function () {
      var c = canvas.getBoundingClientRect(), p = photo.getBoundingClientRect();
      W = c.width; H = c.height;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cx = p.left - c.left + p.width / 2; cy = p.top - c.top + p.height / 2;
      R = Math.max(360, p.width * 2.4);

      seed = 11; nodes = []; links = []; packets = [];
      var step = W < 700 ? 78 : 96;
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
      }).observe(hero);
    }
    new MutationObserver(function () { colors(); draw(0); }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    if (reduce) return;

    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) { visible = entries[0].isIntersecting; update(); }).observe(hero);
    }
    document.addEventListener("visibilitychange", update);
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      hero.addEventListener("pointermove", function (e) {
        var c = canvas.getBoundingClientRect();
        mx = e.clientX - c.left; my = e.clientY - c.top;
      });
      hero.addEventListener("pointerleave", function () { mx = my = -1e4; });
    }
    update();
  })();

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
