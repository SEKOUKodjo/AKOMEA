"""
=============================================================================
 SAD EAU POTABLE - TOGO
 Tableau de bord d'aide a la decision : acces a l'eau potable (FR / EN)
-----------------------------------------------------------------------------
 Lancement :  shiny run app.py   (http://127.0.0.1:8000)
=============================================================================
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from faicons import icon_svg
from shiny import App, reactive, render, ui

import charts as C
import config as K
import data as D
import details
from i18n import tr, cat, mod, js_dict

WWW = Path(__file__).resolve().parent / "www"
PLOT_CFG = {"displaylogo": False, "responsive": True, "scrollZoom": True,
            "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


# ---------------------------------------------------------------------------
# Helpers UI
# ---------------------------------------------------------------------------
def L(key, tag="span"):
    """Texte statique traduisible cote navigateur."""
    return getattr(ui.tags, tag)(tr(key, "fr"), {"data-i18n": key})


def plot(fig):
    return ui.HTML(fig.to_html(include_plotlyjs=False, full_html=False, config=PLOT_CFG,
                               default_width="100%", default_height=f"{fig.layout.height or 330}px"))


def card(title_key, *body, cls="", tools=None):
    head = ui.div({"class": "card-head"}, ui.h3(L(title_key)), tools) if title_key else None
    return ui.div({"class": f"panel {cls}"}, head, *body)


def kpi(value, label, icon, tone="blue", sub=None):
    return ui.div({"class": f"kpi kpi-{tone}"},
                  ui.div({"class": "kpi-txt"}, ui.div({"class": "kpi-val"}, value),
                         ui.div({"class": "kpi-lab"}, label),
                         ui.div({"class": "kpi-sub"}, sub) if sub else None),
                  ui.div({"class": "kpi-ico"}, icon_svg(icon)))


import re as _re


def dec_fr(html: str) -> str:
    """Virgule decimale en francais dans les cellules numeriques."""
    return _re.sub(r"(<td class='num'>[\d\s]*)\.(\d)", r"\1,\2", html)


def pct(v, lg, dec=1):
    s = f"{v:.{dec}f} %"
    return s.replace(".", ",") if lg == "fr" else s.replace(" %", "%")


def html_table(df: pd.DataFrame, cols: list[tuple[str, str, str]], lang: str, max_rows=400, badge_col=None):
    """cols: (colonne, cle i18n, format)  format in {'', 'int', 'pct', 'dec1', 'dec4', 'M'}"""
    if df.empty:
        return ui.div({"class": "empty"}, tr("no_data", lang))
    th = "".join(f"<th class='{'num' if f else ''}'>{tr(k, lang)}</th>" for _, k, f in cols)
    rows = []
    for r in df.head(max_rows).itertuples(index=False):
        tds = []
        for c, _, f in cols:
            v = getattr(r, c)
            if c == badge_col:
                tds.append(f"<td><span class='badge-p p-{v}'>{mod(v, lang)}</span></td>")
            elif f == "int":
                tds.append(f"<td class='num'>{C.fmt(v)}</td>")
            elif f == "pct":
                tds.append(f"<td class='num'>{C.fmt(v, 1)}</td>")
            elif f == "dec1":
                tds.append(f"<td class='num'>{C.fmt(v, 1)}</td>")
            elif f == "dec4":
                tds.append(f"<td class='num'>{'–' if pd.isna(v) else f'{v:.4f}'}</td>")
            elif f == "M":
                tds.append(f"<td class='num'>{C.fmt(v / 1e6, 1)}</td>")
            else:
                tds.append(f"<td>{mod(str(v), lang) if pd.notna(v) else '–'}</td>")
        row = "".join(tds)
        rows.append("<tr>" + (dec_fr(row) if lang == "fr" else row) + "</tr>")
    return ui.HTML(f"<div class='tbl-wrap'><table class='tbl'><thead><tr>{th}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


BASEMAPS = ("clair", "sombre", "sat", "osm", "aucun")


def basemap_radio(id_):
    return ui.input_radio_buttons(id_, None, {b: tr(f"bm_{b}", "fr") for b in BASEMAPS},
                                  selected=K.FOND_DEFAUT, inline=True)


BASEMAP_IDS = ["bm_acc", "bm_parc", "bm_pres", "bm_inon", "bm_prio"]
PAGES = [("accueil", "house", "nav_accueil"), ("parc", "faucet-drip", "nav_parc"),
         ("pression", "people-group", "nav_pression"), ("inondation", "house-flood-water", "nav_inondation"),
         ("priorites", "bullseye", "nav_priorites"), ("reco", "lightbulb", "nav_reco")]

# ---------------------------------------------------------------------------
# Structure des pages
# ---------------------------------------------------------------------------
page_accueil = ui.nav_panel("accueil", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("acc_kpis"), card("g_constats", ui.output_ui("acc_constats"), cls="constats")),
    ui.div({"class": "col-mid"}, card("g_desserte_region", ui.output_ui("acc_bar"), ui.output_ui("acc_bar_legend")), card("g_compo", ui.output_ui("acc_donut"))),
    ui.div({"class": "col-map"}, card("g_carte_desserte", ui.output_ui("acc_map"), tools=basemap_radio("bm_acc"), cls="map-card")),
), value="accueil")

page_parc = ui.nav_panel("parc", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("parc_kpis")),
    ui.div({"class": "col-mid"}, card("g_types_region", ui.output_ui("parc_types")), card("g_pea_etat", ui.output_ui("parc_pea"))),
    ui.div({"class": "col-map"}, card("g_carte_points", ui.div({"class": "map-opts"},
           ui.input_checkbox_group("parc_layers", None, {str(i): g[0] for i, g in enumerate(C.GROUPE_LABEL)}, selected=["0", "1", "2"], inline=True)),
           ui.output_ui("parc_map"), tools=basemap_radio("bm_parc"), cls="map-card")),
), ui.div({"class": "grid-3eq"},
          card("g_organisme", ui.output_ui("parc_org")), card("g_coso", ui.output_ui("parc_coso")),
          card("g_coso_cout", ui.output_ui("parc_coso_cost"))),
    card("g_fonct_table", ui.output_ui("parc_table")), value="parc")

page_pression = ui.nav_panel("pression", ui.div(
    {"class": "local-filters"},
    ui.input_select("pres_level", L("f_niveau"), {"region": "Région", "prefecture": "Préfecture", "commune": "Commune", "canton": "Canton"},
                    selected="prefecture"),
    ui.input_select("pres_indic", L("f_indic"), {"taux_desserte": tr("i_desserte", "fr"), "hab_par_epe": tr("i_hab_epe", "fr"),
                                                  "deficit_epe": tr("i_deficit", "fr"), "pop_non_desservie": tr("i_nondesservie", "fr")})),
    ui.div({"class": "grid-3"},
           ui.div({"class": "col-kpi"}, ui.output_ui("pres_kpis")),
           ui.div({"class": "col-mid"}, card("g_classement", ui.output_ui("pres_rank"))),
           ui.div({"class": "col-map"}, card("g_carte_pression", ui.output_ui("pres_map"), tools=basemap_radio("bm_pres"), cls="map-card"))),
    ui.div({"class": "grid-2"}, card("g_scatter", ui.output_ui("pres_scatter")), card("g_table_pression", ui.output_ui("pres_table"))),
    value="pression")

page_inondation = ui.nav_panel("inondation", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("inon_kpis")),
    ui.div({"class": "col-mid"}, card("g_risque_region", ui.output_ui("inon_region")), card("g_risque_type", ui.output_ui("inon_type"))),
    ui.div({"class": "col-map"}, card("g_carte_risque", ui.div({"class": "map-opts"},
           ui.input_checkbox_group("inon_layers", None, {"cells": tr("cellules_risque", "fr"), "pts": tr("points_exposes", "fr")},
                                   selected=["cells", "pts"], inline=True)),
           ui.output_ui("inon_map"), tools=basemap_radio("bm_inon"), cls="map-card")),
), card("g_table_risque", ui.output_ui("inon_table")), value="inondation")

page_priorites = ui.nav_panel("priorites", ui.div(
    {"class": "grid-3"},
    ui.div({"class": "col-kpi"}, ui.output_ui("prio_kpis"),
           card("g_poids",
                ui.input_slider("w_deficit", L("p_w_deficit"), 0, 100, D.DEFAULT_WEIGHTS["deficit"], step=5),
                ui.input_slider("w_pop", L("p_w_pop"), 0, 100, D.DEFAULT_WEIGHTS["pop"], step=5),
                ui.input_slider("w_risque", L("p_w_risque"), 0, 100, D.DEFAULT_WEIGHTS["risque"], step=5),
                ui.input_slider("w_fonct", L("p_w_fonct"), 0, 100, D.DEFAULT_WEIGHTS["fonct"], step=5),
                ui.input_slider("w_durable", L("p_w_durable"), 0, 100, D.DEFAULT_WEIGHTS["durable"], step=5),
                ui.input_checkbox("excl_lome", L("p_excl_lome"), True), cls="params")),
    ui.div({"class": "col-mid"}, card("g_prio_region", ui.output_ui("prio_region")), card("g_table_prio", ui.output_ui("prio_table"))),
    ui.div({"class": "col-map"}, card("g_carte_prio", ui.output_ui("prio_map"), tools=basemap_radio("bm_prio"), cls="map-card tall")),
), value="priorites")

cost_inputs = [ui.input_numeric(f"cost_{k}", ui.span(k), v[0], min=0, step=100_000) for k, v in K.COUTS.items()]
page_reco = ui.nav_panel("reco", ui.div(
    {"class": "grid-reco"},
    ui.div({"class": "col-params"}, card("g_params",
        ui.input_slider("sim_horizon", L("p_horizon"), 2026, 2035, 2030, step=1, sep=""),
        ui.input_slider("sim_objectif", L("p_objectif"), 50, 100, 100, step=5),
        ui.input_slider("sim_cap_pmh", L("p_cap_pmh"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["PMH"], step=25),
        ui.input_slider("sim_cap_bf", L("p_cap_bf"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["BF"], step=25),
        ui.input_slider("sim_cap_pea", L("p_cap_pea"), K.CAP_MIN, K.CAP_MAX, K.CAPACITE_DEFAUT["PEA"], step=25),
        ui.input_slider("sim_panne", L("p_panne"), 10, 65, K.TAUX_PANNE_DEFAUT, step=5),
        ui.input_radio_buttons("sim_techno", L("p_techno"), {"mix": tr("tech_mix", "fr"), "pmh": tr("tech_pmh", "fr"),
                                                               "pv": tr("tech_pv", "fr"), "pea": tr("tech_pea", "fr")}),
        ui.input_slider("sim_budget", L("p_budget"), 0, 120, 0, step=5),
        ui.input_checkbox("sim_protect", L("p_protect"), True),
        ui.input_checkbox("sim_excl_lome", L("p_excl_lome"), True),
        ui.tags.details({"class": "cost-edit"}, ui.tags.summary(L("p_couts_edit")), *cost_inputs),
        cls="params sticky")),
    ui.div({"class": "col-main"},
           ui.output_ui("reco_kpis"),
           ui.div({"class": "grid-2"}, card("g_cout_region", ui.output_ui("reco_region")), card("g_courbe", ui.output_ui("reco_curve"))),
           card("g_plan", ui.output_ui("reco_plan"), tools=ui.download_button("dl_plan", L("dl_plan"), icon=icon_svg("download"), class_="btn-dl")),
           card("g_reco", ui.output_ui("reco_text")), card("g_couts", ui.output_ui("reco_costs"))),
), value="reco")

sidebar = ui.tags.aside(
    {"class": "sidebar", "id": "sidebar"},
    ui.div({"class": "brand"}, ui.img(src="logo_gauche.png", alt="logo"),
           ui.div(ui.div({"class": "brand-name"}, K.APP_NAME), ui.div({"class": "brand-sub"}, L("app_sub")))),
    ui.tags.nav({"class": "nav-side"}, *[
        ui.tags.a({"class": "side-link" + (" active" if p == "accueil" else ""), "data-page": p, "href": "#"},
                  icon_svg(ic), L(k)) for p, ic, k in PAGES]),
    ui.div({"class": "side-foot"}, L("src_note", "small")),
)

topbar = ui.tags.header(
    {"class": "topbar"},
    ui.tags.button({"class": "burger", "id": "burger", "aria-label": "menu"}, icon_svg("bars")),
    ui.img(src="logo_droit.png", class_="armoiries", alt="Armoiries"),
    ui.div({"class": "ministere"},
           ui.div({"class": "min-name"}, ui.span(K.MINISTERE["fr"], {"data-min": "1"}), f" ({K.MINISTERE_SIGLE})"),
           ui.div({"class": "min-sub"}, ui.span(K.DIRECTION["fr"], {"data-dir": "1"}))),
    ui.div({"class": "top-actions"},
           ui.div({"class": "lang-switch"}, ui.tags.button("FR", {"data-lang": "fr", "class": "on"}),
                  ui.tags.button("EN", {"data-lang": "en"})),
           ui.tags.button({"class": "theme-btn", "id": "theme-btn", "title": "Thème"},
                          ui.span({"class": "ic-sun"}, icon_svg("sun")), ui.span({"class": "ic-moon"}, icon_svg("moon")))),
)

head = ui.head_content(
    ui.tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
    ui.tags.link(rel="stylesheet", href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"),
    ui.include_css(WWW / "styles.css"),
    ui.tags.script(src="plotly.min.js"),
    ui.tags.script(f"window.I18N = {json.dumps(js_dict(), ensure_ascii=False)};"
                   f"window.MIN = {json.dumps(K.MINISTERE, ensure_ascii=False)};"
                   f"window.DIR = {json.dumps(K.DIRECTION, ensure_ascii=False)};"),
    ui.include_js(WWW / "app.js"),
    ui.tags.title("SAD Eau Togo"),
)

app_ui = ui.page_fluid(
    head,
    ui.div({"class": "app"}, sidebar,
           ui.div({"class": "main"}, topbar,
                  ui.div({"class": "content"},
                         ui.div({"class": "titlecard"},
                                ui.div(ui.h1(L("t_accueil"), id="page-title"),
                                       ui.div({"class": "subtitle"}, ui.span(K.MINISTERE["fr"], {"data-min": "1"}), f" ({K.MINISTERE_SIGLE})")),
                                ui.input_action_button("btn_details", L("details"), icon=icon_svg("circle-info"), class_="btn-details")),
                         ui.div({"class": "filters"},
                                ui.input_select("f_region", L("f_region"), {"": "Toutes", **{r: r for r in D.REGIONS}}),
                                ui.input_select("f_pref", L("f_prefecture"), {"": "Toutes"})),
                         ui.navset_hidden(page_accueil, page_parc, page_pression, page_inondation, page_priorites, page_reco,
                                          id="pages"),
                         ui.div({"class": "foot"}, L("src_note", "small"))))),
    class_="p-0",
)


# ---------------------------------------------------------------------------
# Serveur
# ---------------------------------------------------------------------------
def server(input, output, session):
    lang = reactive.value("fr")
    theme = reactive.value("light")

    @reactive.effect
    @reactive.event(input.lang)
    def _lang():
        lg = input.lang() if input.lang() in ("fr", "en") else "fr"
        lang.set(lg)
        # traductions des choix (les libelles statiques sont traduits cote navigateur)
        for id_ in BASEMAP_IDS:
            ui.update_radio_buttons(id_, choices={b: tr(f"bm_{b}", lg) for b in BASEMAPS},
                                    selected=input[id_](), inline=True)
        ui.update_select("pres_level", choices={k: tr(f"lvl_{k}", lg) for k in ("region", "prefecture", "commune", "canton")},
                         selected=input.pres_level())
        ui.update_select("pres_indic", choices={"taux_desserte": tr("i_desserte", lg), "hab_par_epe": tr("i_hab_epe", lg),
                                                "deficit_epe": tr("i_deficit", lg), "pop_non_desservie": tr("i_nondesservie", lg)},
                         selected=input.pres_indic())
        ui.update_radio_buttons("sim_techno", choices={k: tr(f"tech_{k}", lg) for k in ("mix", "pmh", "pv", "pea")},
                                selected=input.sim_techno())
        ui.update_select("f_region", choices={"": tr("f_toutes", lg), **{r: r for r in D.REGIONS}}, selected=input.f_region())
        ui.update_select("f_pref", choices={"": tr("f_toutes", lg), **dict(D.prefectures(input.f_region() or None))},
                         selected=input.f_pref())
        ui.update_checkbox_group("inon_layers", choices={"cells": tr("cellules_risque", lg), "pts": tr("points_exposes", lg)},
                                 selected=input.inon_layers(), inline=True)
        ui.update_checkbox_group("parc_layers", choices={str(i): (g[0] if lg == "fr" else g[1]) for i, g in enumerate(C.GROUPE_LABEL)},
                                 selected=input.parc_layers(), inline=True)

    @reactive.effect
    @reactive.event(input.theme)
    def _theme():
        theme.set("dark" if input.theme() == "dark" else "light")

    @reactive.effect
    @reactive.event(input.page)
    def _page():
        ui.update_navset("pages", selected=input.page())

    @reactive.effect
    @reactive.event(input.f_region)
    def _pref_choices():
        ui.update_select("f_pref", choices={"": tr("f_toutes", lang.get()), **dict(D.prefectures(input.f_region() or None))},
                         selected="")

    def flt():
        return (input.f_region() or None), (input.f_pref() or None)

    @reactive.effect
    @reactive.event(input.btn_details)
    def _details():
        pg = input.page() or "accueil"
        lg = lang.get()
        ui.modal_show(ui.modal(ui.HTML(details.build(pg, lg)),
                               title=(("Détails : " if lg == "fr" else "Details: ") + tr(f"t_{pg}", lg)),
                               size="l", easy_close=True, footer=ui.modal_button(tr("close", lg))))

    # ------------------------------------------------------------- ACCUEIL
    @render.ui
    def acc_kpis():
        lg = lang.get(); r, p = flt()
        n = D.national(r, p)
        pr = prio_default()
        if r: pr = pr[pr["region"] == r]
        if p: pr = pr[pr["pref_key"] == p]
        crit = (pr["classe"] == "Critique").sum()
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(n["pop_ref"]), tr("k_pop", lg, y=K.ANNEE_REFERENCE), "users", "blue"),
                      kpi(C.fmt(n["n_eau"]), tr("k_points", lg), "faucet-drip", "teal"),
                      kpi(pct(n['taux'], lg), tr("k_desserte", lg), "droplet", "sky",
                          sub=f"{C.fmt(n['hab_epe'])} {tr('c_hab_epe', lg)}"),
                      kpi(C.fmt(n["deficit"]), tr("k_deficit", lg), "triangle-exclamation", "orange"),
                      kpi(C.fmt(crit), tr("k_cantons_crit", lg), "bullseye", "red"))

    @reactive.calc
    def prio_default():
        return D.priority(D.DEFAULT_WEIGHTS, True)

    @render.ui
    def acc_constats():
        lg = lang.get(); r, p = flt()
        lvl = "prefecture" if r and not p else ("canton" if p else "region")
        a = D.aggregate(lvl, r, p)
        a = a[a["pop_ref"] > 0]
        if a.empty:
            return ui.div(tr("no_data", lg))
        worst = a.sort_values("taux_desserte").iloc[0]
        best = a.sort_values("taux_desserte").iloc[-1]
        pts = D.filt_points(r, p)
        eau = pts[pts["eau_potable"]]
        pea = pts[pts["code"] == "PEA"]
        ko = (pea["fonctionnel"] == "Non").sum()
        n = D.national(r, p)
        fr = lg == "fr"
        items = [
            (f"<b>{C.fmt(n['non_desservie'])}</b> habitants sans accès théorique à un point d'eau." if fr
             else f"<b>{C.fmt(n['non_desservie'])}</b> people without theoretical access to a water point."),
            (f"Desserte la plus faible : <b>{worst['nom']}</b> ({worst['taux_desserte']:.0f} %) ; la plus forte : <b>{best['nom']}</b> ({best['taux_desserte']:.0f} %)." if fr
             else f"Lowest coverage: <b>{worst['nom']}</b> ({worst['taux_desserte']:.0f}%); highest: <b>{best['nom']}</b> ({best['taux_desserte']:.0f}%)."),
            (f"<b>{C.fmt(ko)}</b> PEA sur {C.fmt(len(pea))} sont incomplets ou non équipés." if fr
             else f"<b>{C.fmt(ko)}</b> of {C.fmt(len(pea))} stand-alone posts are incomplete or not equipped."),
            (f"<b>{eau['expose'].mean()*100:.0f} %</b> des points d'eau sont en zone de risque d'inondation élevé." if fr
             else f"<b>{eau['expose'].mean()*100:.0f}%</b> of water points lie in high flood-risk zones."),
            ("Les pompes manuelles représentent " if fr else "Handpumps account for ")
            + f"<b>{(eau['code'] == 'PMH').mean()*100:.0f} %</b>" + (" du parc : leur maintenance est décisive." if fr
                                                                    else " of the asset base: their maintenance is decisive."),
        ]
        return ui.HTML("<ul class='constats-list'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")

    @render.ui
    def acc_bar():
        r, p = flt()
        lvl = "prefecture" if r else "region"
        a = D.aggregate(lvl, r, p)
        return plot(C.bar_desserte(a, theme.get(), lang.get(), height=max(260, 34 * len(a) + 40)))

    @render.ui
    def acc_bar_legend():
        lg = lang.get()
        items = [(K.STATUS["critical"], "< 50 %"), (K.STATUS["serious"], "50 – 75 %"), (K.STATUS["warning"], "75 – 90 %"),
                 (K.CAT[theme.get()][0], "≥ 90 %")]
        return ui.HTML("<div class='chips'>" + "".join(f"<span><i style='background:{c}'></i>{t}</span>" for c, t in items)
                       + f"<span class='chip-note'>{'Ligne pointillée : 100 %' if lg == 'fr' else 'Dotted line: 100%'}</span></div>")

    @render.ui
    def acc_donut():
        r, p = flt()
        return plot(C.donut_compo(D.filt_points(r, p), theme.get(), lang.get()))

    @render.ui
    def acc_map():
        r, p = flt(); lg = lang.get()
        lvl = "canton" if (r or p) else "prefecture"
        a = D.aggregate(lvl, r, p)
        return plot(C.choropleth(a, lvl, "taux_desserte", tr("i_desserte", lg), theme.get(), lg, input.bm_acc(),
                                 height=640, scale="div", region=r, pref=p, cmin=0, cmax=100, hover_fmt=":.1f"))

    # ------------------------------------------------------------- PARC
    @render.ui
    def parc_kpis():
        lg = lang.get(); r, p = flt()
        pts = D.filt_points(r, p)
        pea = pts[pts["code"] == "PEA"]
        ok = (pea["fonctionnel"] == "Oui").sum()
        ko = (pea["fonctionnel"] == "Non").sum()
        cs = D.COSO
        if r:
            cs = cs[cs["region"] == r]
        recv = cs["avancement"].isin(["Réception définitive", "Réception provisoire", "Achevé", "Réception technique"]).sum()
        noplan = (~cs["plan_maintenance"]).mean() * 100 if len(cs) else 0
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(pts)), tr("k_ouvrages", lg), "map-location-dot", "blue"),
                      kpi(pct(ok / max(len(pea), 1) * 100, lg, 0), tr("k_pea_ok", lg), "screwdriver-wrench", "teal",
                          sub=f"{C.fmt(ok)} / {C.fmt(len(pea))}"),
                      kpi(C.fmt(ko), tr("k_pea_ko", lg), "triangle-exclamation", "orange"),
                      kpi(f"{recv} / {len(cs)}", tr("k_coso", lg), "solar-panel", "sky",
                          sub=f"{pct(noplan, lg, 0)} {tr('k_coso_plan', lg)}"))

    @render.ui
    def parc_types():
        r, p = flt()
        return plot(C.bar_types_region(D.filt_points(r, p), theme.get(), lang.get()))

    @render.ui
    def parc_pea():
        r, p = flt()
        return plot(C.bar_pea_etat(D.filt_points(r, p), theme.get(), lang.get()))

    @render.ui
    def parc_map():
        r, p = flt()
        groups = tuple(int(g) for g in input.parc_layers())
        return plot(C.map_points(D.filt_points(r, p), theme.get(), lang.get(), input.bm_parc(), groups, r, p, height=640))

    @render.ui
    def parc_org():
        r, p = flt()
        return plot(C.bar_organisme(D.filt_points(r, p), theme.get(), lang.get()))

    def coso_f():
        r, _ = flt()
        return D.COSO if not r else D.COSO[D.COSO["region"] == r]

    @render.ui
    def parc_coso():
        return plot(C.bar_coso(coso_f(), theme.get(), lang.get()))

    @render.ui
    def parc_coso_cost():
        return plot(C.box_coso_cost(coso_f(), theme.get(), lang.get()))

    @render.ui
    def parc_table():
        lg = lang.get(); r, p = flt()
        pts = D.filt_points(r, p)
        g = pts.groupby(["region", "prefecture"], observed=True)
        t = pd.DataFrame({
            "n_eau": g["eau_potable"].sum(),
            "n_pmh": g.apply(lambda d: (d["code"] == "PMH").sum()),
            "n_pea": g.apply(lambda d: (d["code"] == "PEA").sum()),
            "n_ko": g.apply(lambda d: ((d["code"] == "PEA") & (d["fonctionnel"] == "Non")).sum()),
            "n_ag": g.apply(lambda d: ((d["code"] == "AGENCE") & (d["fonctionnel"] == "Non")).sum()),
        }).reset_index()
        t["pct_ko"] = np.where(t["n_pea"] > 0, t["n_ko"] / t["n_pea"] * 100, np.nan)
        t = t.sort_values("pct_ko", ascending=False)
        return html_table(t, [("region", "c_region", ""), ("prefecture", "c_pref", ""), ("n_eau", "c_points", "int"),
                              ("n_pea", "c_pea", "int"), ("n_ko", "c_pea_ko", "int"), ("pct_ko", "c_part", "pct"),
                              ("n_ag", "c_agences_ko", "int")], lg)

    # ------------------------------------------------------------- PRESSION
    @reactive.calc
    def pres_agg():
        r, p = flt()
        return D.aggregate(input.pres_level(), r, p)

    @render.ui
    def pres_kpis():
        lg = lang.get(); r, p = flt()
        n = D.national(r, p)
        a = pres_agg()
        a = a[a["pop_ref"] > 0]
        sous = (a["hab_par_epe"].fillna(np.inf) > K.EPE_HAB).sum()
        worst = a.sort_values("hab_par_epe", ascending=False).iloc[0] if len(a) else None
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(n["hab_epe"]), tr("k_hab_epe", lg), "scale-unbalanced", "blue"),
                      kpi(C.fmt(n["non_desservie"]), tr("k_nondesservie", lg), "users", "orange"),
                      kpi(f"{sous} / {len(a)}", tr("k_sous_norme", lg), "triangle-exclamation", "red",
                          sub=tr(f"lvl_{input.pres_level()}", lg)),
                      kpi(C.fmt(n["deficit"]), tr("k_deficit", lg), "faucet-drip", "teal",
                          sub=(f"max : {worst['nom']} ({C.fmt(worst['hab_par_epe'])})" if worst is not None and pd.notna(worst['hab_par_epe']) else None)))

    @render.ui
    def pres_rank():
        return plot(C.bar_ranking(pres_agg(), input.pres_indic(), theme.get(), lang.get(), n=15, height=560))

    @render.ui
    def pres_map():
        lg = lang.get(); r, p = flt()
        lvl = input.pres_level()
        v = input.pres_indic()
        a = D.aggregate("canton" if lvl == "commune" else lvl, r, p)
        key, scale, hf = C.INDIC[v]
        fig = C.choropleth(a, lvl, v, tr(key, lg), theme.get(), lg, input.bm_pres(), height=600,
                           scale=scale, region=r, pref=p, cmin=0 if v == "taux_desserte" else None,
                           cmax=100 if v == "taux_desserte" else None, hover_fmt=hf)
        note = ui.div({"class": "map-note"}, tr("commune_map", lg)) if lvl == "commune" else None
        return ui.TagList(note, plot(fig))

    @render.ui
    def pres_scatter():
        return plot(C.scatter_pression(pres_agg(), theme.get(), lang.get(), height=440))

    @render.ui
    def pres_table():
        lg = lang.get()
        a = pres_agg().sort_values("hab_par_epe", ascending=False)
        cols = [("nom", "c_nom", "")]
        if input.pres_level() != "region":
            cols.append(("region", "c_region", ""))
        cols += [("pop_ref", "c_pop", "int"), ("n_eau", "c_points", "int"), ("taux_desserte", "c_desserte", "pct"),
                 ("hab_par_epe", "c_hab_epe", "int"), ("deficit_epe", "c_deficit", "int")]
        return html_table(a, cols, lg)

    # ------------------------------------------------------------- INONDATION
    @render.ui
    def inon_kpis():
        lg = lang.get(); r, p = flt()
        pts = D.filt_points(r, p)
        eau = pts[pts["eau_potable"]]
        ex = eau[eau["expose"]]
        c = D.filt_cantons(r, p)
        n_c = (c["fri_max"] >= D.META["fri_seuils"]["p99"]).sum()
        cs = ex[ex["code"] == "COSO"]
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(ex)), tr("k_exposes", lg), "house-flood-water", "blue",
                          sub=f"{pct(len(ex) / max(len(eau), 1) * 100, lg)} {tr('sur', lg)} {C.fmt(len(eau))}"),
                      kpi(C.fmt(ex["capacite"].sum()), tr("k_pop_exposee", lg), "users", "orange"),
                      kpi(C.fmt(n_c), tr("k_cantons_risque", lg), "triangle-exclamation", "red"),
                      kpi(C.fmt(len(cs)), tr("k_coso_exposes", lg), "solar-panel", "teal"))

    @render.ui
    def inon_region():
        r, p = flt()
        return plot(C.bar_risque_region(D.filt_points(r, p), theme.get(), lang.get()))

    @render.ui
    def inon_type():
        r, p = flt()
        return plot(C.bar_risque_type(D.filt_points(r, p), theme.get(), lang.get()))

    @render.ui
    def inon_map():
        r, p = flt()
        lay = input.inon_layers()
        return plot(C.map_risque(D.aggregate("canton", r, p), D.filt_points(r, p), theme.get(), lang.get(), input.bm_inon(),
                                 r, p, show_cells="cells" in lay, show_pts="pts" in lay, height=640))

    @render.ui
    def inon_table():
        lg = lang.get(); r, p = flt()
        a = D.aggregate("canton", r, p)
        a = a[a["n_exposes"] > 0].sort_values("n_exposes", ascending=False)
        return html_table(a, [("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                              ("n_eau", "c_points", "int"), ("n_exposes", "c_exposes", "int"), ("part_exposes", "c_part", "pct"),
                              ("fri_moy", "c_fri", "dec4"), ("pop_ref", "c_pop", "int")], lg, max_rows=100)

    # ------------------------------------------------------------- PRIORITES
    @reactive.calc
    def prio():
        w = {"deficit": input.w_deficit(), "pop": input.w_pop(), "risque": input.w_risque(),
             "fonct": input.w_fonct(), "durable": input.w_durable()}
        r, p = flt()
        return D.priority(w, input.excl_lome(), r, p)

    @render.ui
    def prio_kpis():
        lg = lang.get()
        d = prio()
        crit = d[d["classe"] == "Critique"]
        high = d[d["classe"] == "Élevée"]
        return ui.div({"class": "kpis"},
                      kpi(C.fmt(len(crit)), tr("k_cantons_crit", lg), "bullseye", "red",
                          sub=f"+ {C.fmt(len(high))} " + ("en priorité élevée" if lg == "fr" else "in high priority")),
                      kpi(C.fmt(crit["pop_ref"].sum()), tr("k_pop_prio", lg), "users", "orange"))

    @render.ui
    def prio_region():
        return plot(C.bar_prio_region(prio(), theme.get(), lang.get()))

    @render.ui
    def prio_table():
        lg = lang.get()
        return _prio_tbl(prio().head(60), lang.get())

    def _prio_tbl(d, lg):
        d = d.assign(rang_txt=d["rang"].astype(str))
        return html_table(d, [("rang_txt", "#", ""), ("canton", "c_canton", ""), ("prefecture", "c_pref", ""),
                              ("taux_desserte", "c_desserte", "pct"), ("score", "c_score", "dec1"), ("classe", "c_classe", "")],
                          lg, badge_col="classe")

    @render.ui
    def prio_map():
        lg = lang.get(); r, p = flt()
        d = prio().copy()
        d["nom"] = d["canton"]
        return plot(C.choropleth(d, "canton", "score", tr("i_score", lg), theme.get(), lg, input.bm_prio(), height=820,
                                 scale="prio", region=r, pref=p, cmin=0, cmax=100, hover_fmt=":.0f"))

    # ------------------------------------------------------------- RECOMMANDATIONS
    @reactive.calc
    def sim():
        r, p = flt()
        couts = {k: (input[f"cost_{k}"]() or v[0]) for k, v in K.COUTS.items()}
        pr = D.priority(D.DEFAULT_WEIGHTS, input.sim_excl_lome(), r, p)
        params = dict(horizon=input.sim_horizon(), objectif=input.sim_objectif(), cap_pmh=input.sim_cap_pmh(),
                      cap_bf=input.sim_cap_bf(), cap_pea=input.sim_cap_pea(), panne=input.sim_panne(),
                      techno=input.sim_techno(), budget=input.sim_budget() * 1e9, protect=input.sim_protect(), couts=couts)
        return D.simulate(params, pr)

    @render.ui
    def reco_kpis():
        lg = lang.get()
        s = D.sim_summary(sim())
        eur = s["cout"] / K.PARITE_EUR / 1e6
        val = (f"{s['cout'] / 1e9:.1f}".replace(".", ",") + " Mds FCFA") if lg == "fr" else f"FCFA {s['cout'] / 1e9:.1f} bn"
        return ui.div({"class": "kpis kpis-row"},
                      kpi(val, tr("k_invest", lg), "coins", "blue", sub=f"≈ {C.fmt(eur)} M€"),
                      kpi(C.fmt(s["neufs"]), tr("k_nouveaux", lg), "faucet-drip", "teal"),
                      kpi(C.fmt(s["rehab"]), tr("k_rehab", lg), "screwdriver-wrench", "sky"),
                      kpi(C.fmt(s["gain"]), tr("k_gain", lg), "users", "orange", sub=f"{s['n_cantons']} cantons"),
                      kpi(pct(s['taux_apres'], lg, 0), tr("k_apres", lg), "droplet", "green",
                          sub=f"{tr('k_avant', lg)} : {pct(s['taux_avant'], lg, 0)}"))

    @render.ui
    def reco_region():
        return plot(C.bar_cout_region(sim(), theme.get(), lang.get()))

    @render.ui
    def reco_curve():
        return plot(C.curve_budget(sim(), input.sim_budget() * 1e9, theme.get(), lang.get()))

    @render.ui
    def reco_plan():
        lg = lang.get()
        d = sim()
        d = d[d["cout_total"] > 0].copy()
        d["fin"] = np.where(d["finance"], tr("oui", lg), tr("non", lg))
        return html_table(d, [("canton", "c_canton", ""), ("prefecture", "c_pref", ""), ("region", "c_region", ""),
                              ("classe", "c_classe", ""), ("pop_h", "c_pop", "int"), ("n_rehab", "c_rehab", "int"),
                              ("n_neufs", "c_neufs", "int"), ("cout_total", "c_cout", "M"), ("gain", "c_gain", "int"),
                              ("fin", "c_finance", "")], lg, max_rows=80, badge_col="classe")

    @render.download(filename=lambda: f"plan_intervention_eau_togo_{input.sim_horizon()}.csv")
    def dl_plan():
        d = sim()
        cols = ["rang", "region", "prefecture", "commune", "canton", "classe", "score", "pop_h", "cap_avant", "n_rehab",
                "cout_rehab", "n_neufs", "cout_neufs", "n_protect", "cout_protect", "cout_total", "cumul", "gain", "finance"]
        buf = io.StringIO()
        d[cols].round(1).to_csv(buf, index=False, sep=";", encoding="utf-8")
        yield "﻿" + buf.getvalue()

    @render.ui
    def reco_costs():
        lg = lang.get()
        labels = {"PV": ("tech_pv",), "PV_REHAB": None, "PMH": ("tech_pmh",), "PMH_REHAB": None, "PEA": ("tech_pea",),
                  "PEA_REHAB": None, "BF": None, "PROTECT": None, "ENTRETIEN": None}
        names = {
            "PV": ("Forage photovoltaïque (construction)", "Solar borehole (construction)"),
            "PV_REHAB": ("Réhabilitation forage solaire + château", "Solar borehole + tower rehabilitation"),
            "PMH": ("Forage neuf équipé PMH", "New handpump borehole"),
            "PMH_REHAB": ("Réhabilitation d'une PMH", "Handpump rehabilitation"),
            "PEA": ("Poste d'eau autonome (mini-AEP solaire)", "Stand-alone water post (solar mini-system)"),
            "PEA_REHAB": ("Remise en service d'un PEA incomplet", "Restoring an incomplete stand-alone post"),
            "BF": ("Borne-fontaine (extension réseau TdE)", "Standpipe (TdE network extension)"),
            "PROTECT": ("Protection anti-inondation d'un ouvrage", "Flood protection of a facility"),
            "ENTRETIEN": ("Fonds d'entretien annuel / ouvrage", "Annual maintenance fund / facility"),
        }
        rows = []
        for k, (v, rng, st, sfr, sen) in K.COUTS.items():
            cur = input[f"cost_{k}"]() or v
            rows.append(f"<tr><td>{names[k][0 if lg == 'fr' else 1]}</td><td class='num'>{C.fmt(cur)}</td><td class='num'>{rng}</td>"
                        f"<td><span class='badge-s s-{st}'>{tr(st, lg)}</span></td><td class='src'>{sfr if lg == 'fr' else sen}</td></tr>")
        th = "".join(f"<th>{tr(k, lg)}</th>" for k in ("c_ouvrage", "c_cout_u", "c_fourchette", "c_statut", "c_source"))
        note = ("Parité fixe : 1 € = 655,957 FCFA. Les coûts « hypothèse » sont modifiables dans les paramètres."
                if lg == "fr" else "Fixed parity: €1 = FCFA 655.957. Assumed costs can be edited in the parameters.")
        return ui.HTML(f"<div class='tbl-wrap'><table class='tbl'><thead><tr>{th}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
                       f"<p class='note'>{note}</p>")

    @render.ui
    def reco_text():
        lg = lang.get()
        d = sim()
        s = D.sim_summary(d)
        fr = lg == "fr"
        top_reg = d[d["finance"]].groupby("region")["cout_total"].sum().sort_values(ascending=False)
        crit = d[d["classe"] == "Critique"]
        cs = D.COSO
        noplan = (~cs["plan_maintenance"]).mean() * 100
        ex = d["n_exposes"].sum()
        top5 = ", ".join(crit["canton"].head(5))
        rr = ", ".join(top_reg.index[:2]) if len(top_reg) else "–"
        items_fr = [
            f"<b>1. Maintenance d'abord.</b> Remettre en service {C.fmt(s['rehab'])} ouvrages (PMH en panne et PEA incomplets) : c'est le levier le moins coûteux par habitant. Créer un fonds d'entretien par ouvrage et un réseau d'artisans réparateurs.",
            f"<b>2. Cibler les cantons critiques.</b> {len(crit)} cantons concentrent le besoin le plus aigu ; commencer par {top5}.",
            f"<b>3. Nouveaux forages.</b> {C.fmt(s['neufs'])} ouvrages sont nécessaires pour l'objectif fixé ; privilégier le forage photovoltaïque dans les localités de 250 à 1 000 habitants et la PMH en dessous de 250 (stratégie nationale).",
            f"<b>4. Régions prioritaires pour le budget :</b> {rr}.",
            f"<b>5. Adaptation aux inondations.</b> {C.fmt(ex)} points d'eau exposés : surélever les têtes de forage, aménager le drainage, et ne pas implanter de nouveaux forages en zone de risque très élevé.",
            f"<b>6. Pérenniser COSO.</b> {noplan:.0f} % des forages COSO n'ont pas de plan de maintenance : le généraliser, avec un compte villageois alimenté.",
            "<b>7. Combler les lacunes de données.</b> Collecter le statut de fonctionnement des PMH et bornes-fontaines, le nombre de robinets et les branchements TdE afin de mesurer la desserte réelle.",
        ]
        items_en = [
            f"<b>1. Maintenance first.</b> Restore {C.fmt(s['rehab'])} facilities (broken handpumps, incomplete posts): the cheapest lever per person. Set up a maintenance fund per facility and a network of repair artisans.",
            f"<b>2. Target critical cantons.</b> {len(crit)} cantons concentrate the most acute need; start with {top5}.",
            f"<b>3. New boreholes.</b> {C.fmt(s['neufs'])} facilities are needed for the target; favour solar boreholes in localities of 250 to 1,000 people and handpumps below 250 (national strategy).",
            f"<b>4. Priority regions for the budget:</b> {rr}.",
            f"<b>5. Flood adaptation.</b> {C.fmt(ex)} exposed water points: raise wellheads, improve drainage, and avoid new boreholes in very high risk zones.",
            f"<b>6. Sustain COSO.</b> {noplan:.0f}% of COSO boreholes have no maintenance plan: make one mandatory, with a funded village account.",
            "<b>7. Close data gaps.</b> Collect functionality status for handpumps and standpipes, tap counts and TdE connections to measure actual coverage.",
        ]
        return ui.HTML("<ul class='reco-list'>" + "".join(f"<li>{i}</li>" for i in (items_fr if fr else items_en)) + "</ul>")


app = App(app_ui, server, static_assets=WWW)
