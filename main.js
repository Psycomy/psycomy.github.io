/* Animaciones ligeras: barra de progreso, aparición al hacer scroll y sección activa en el menú.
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

  if (reduce || !("IntersectionObserver" in window)) return;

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
