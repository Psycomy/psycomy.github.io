/* Tema claro u oscuro, antes de pintar la página (se carga en <head> sin defer).
   Sin elección guardada sigue al sistema, también si cambia con la página abierta.
   main.js añade el botón que guarda la elección. */
(function () {
  "use strict";
  var root = document.documentElement;
  var KEY = "theme";
  var system = window.matchMedia("(prefers-color-scheme: dark)");

  var stored = function () {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  };
  var apply = function (theme) {
    root.setAttribute("data-theme", theme);
    var color = theme === "dark" ? "#0c0a09" : "#fafaf9";
    Array.prototype.forEach.call(document.querySelectorAll('meta[name="theme-color"]'), function (m) {
      m.setAttribute("content", color);
    });
  };

  apply(stored() || (system.matches ? "dark" : "light"));

  /* Menú en una sola fila (main.js lo pasa a iconos si no cabe): se marca ya para que en móvil
     no se vea un instante en dos filas. Sin JavaScript el menú se reparte en dos filas. */
  root.classList.add("nav-fit");

  var onSystem = function (e) { if (!stored()) apply(e.matches ? "dark" : "light"); };
  if (system.addEventListener) system.addEventListener("change", onSystem);
  else if (system.addListener) system.addListener(onSystem);

  /* Para main.js: guarda la elección; si coincide con el sistema, se olvida y se vuelve a seguir al sistema. */
  window.setTheme = function (theme) {
    try {
      if (theme === (system.matches ? "dark" : "light")) localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, theme);
    } catch (e) { /* sin almacenamiento: solo para esta visita */ }
    apply(theme);
  };
})();
