// Before first paint: the saved theme (localStorage "theme", shared with the <blt-nav> bar), else the system preference.
(function () {
  var saved = null;
  try { saved = localStorage.getItem("theme"); } catch (e) { saved = null; }
  var dark = saved === "dark" || (saved !== "light" && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
})();
