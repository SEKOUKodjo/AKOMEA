// Navigation, langue (FR/EN) et theme (clair/sombre) - SAD Eau Togo
(function () {
  const store = {
    get: (k, d) => { try { return localStorage.getItem(k) || d; } catch (e) { return d; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} },
  };
  let lang = store.get("sad_lang", "fr");
  let theme = store.get("sad_theme", "light");
  let page = "accueil";

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", theme);
    document.documentElement.setAttribute("data-bs-theme", theme);
  }
  applyTheme();

  function translate() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      if (window.I18N && I18N[k]) el.textContent = I18N[k][lang];
    });
    document.querySelectorAll("[data-min]").forEach((el) => { el.textContent = MIN[lang]; });
    document.querySelectorAll("[data-dir]").forEach((el) => { el.textContent = DIR[lang]; });
    const t = document.getElementById("page-title");
    if (t) { t.setAttribute("data-i18n", "t_" + page); t.textContent = I18N["t_" + page][lang]; }
    document.querySelectorAll(".lang-switch button").forEach((b) => b.classList.toggle("on", b.dataset.lang === lang));
  }

  function send() {
    if (!window.Shiny || !Shiny.setInputValue) return;
    Shiny.setInputValue("lang", lang, { priority: "event" });
    Shiny.setInputValue("theme", theme);
    Shiny.setInputValue("page", page);
  }

  document.addEventListener("DOMContentLoaded", () => {
    translate();
    document.querySelectorAll(".side-link").forEach((a) => {
      a.addEventListener("click", (e) => {
        e.preventDefault();
        page = a.dataset.page;
        document.querySelectorAll(".side-link").forEach((x) => x.classList.toggle("active", x === a));
        translate();
        if (window.Shiny) Shiny.setInputValue("page", page);
        document.getElementById("sidebar").classList.remove("open");
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });
    document.querySelectorAll(".lang-switch button").forEach((b) => {
      b.addEventListener("click", () => {
        lang = b.dataset.lang; store.set("sad_lang", lang); translate();
        if (window.Shiny) Shiny.setInputValue("lang", lang, { priority: "event" });
      });
    });
    document.getElementById("theme-btn").addEventListener("click", () => {
      theme = theme === "dark" ? "light" : "dark"; store.set("sad_theme", theme); applyTheme();
      if (window.Shiny) Shiny.setInputValue("theme", theme);
    });
    document.getElementById("burger").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });
  });

  $(document).on("shiny:sessioninitialized", () => { send(); });
  // re-traduit les libelles re-rendus par le serveur (updates)
  $(document).on("shiny:value shiny:inputchanged", () => { setTimeout(translate, 0); });
  // redimensionne les graphiques quand un onglet devient visible
  $(document).on("shiny:visualchange shiny:value", () => {
    setTimeout(() => document.querySelectorAll(".js-plotly-plot").forEach((g) => {
      if (g.offsetParent !== null && window.Plotly) Plotly.Plots.resize(g);
    }), 60);
  });
})();
