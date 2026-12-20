/* Animaciones ligeras: barra de progreso, sección activa, aparición al hacer scroll, terminal que se escribe,
   contadores del hero, foco de la rejilla y paralaje de la foto.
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

  /* Con ratón: foco de la rejilla del hero y paralaje leve de la foto */
  var hero = document.querySelector(".hero");
  if (hero && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    var px = 0, py = 0, queued = false;
    var paint = function () {
      var r = hero.getBoundingClientRect();
      /* La capa mide 100vw, centrada en el hero, y empieza 60px por encima */
      hero.style.setProperty("--mx", (px - (r.left + r.width / 2 - window.innerWidth / 2)) + "px");
      hero.style.setProperty("--my", (py - r.top + 60) + "px");
      queued = false;
    };
    hero.addEventListener("pointermove", function (e) {
      px = e.clientX; py = e.clientY;
      hero.classList.add("is-hot");
      if (!queued) { queued = true; window.requestAnimationFrame(paint); }
    });
    hero.addEventListener("pointerleave", function () { hero.classList.remove("is-hot"); });

    var photo = hero.querySelector(".hero-photo");
    var wide = window.matchMedia("(min-width: 881px)");
    if (photo) {
      var drift = false;
      var move = function () {
        var y = window.scrollY;
        photo.style.translate = wide.matches && y < hero.offsetHeight + 200 ? "0 " + Math.min(y * 0.12, 60).toFixed(1) + "px" : "";
        drift = false;
      };
      window.addEventListener("scroll", function () {
        if (!drift) { drift = true; window.requestAnimationFrame(move); }
      }, { passive: true });
    }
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
