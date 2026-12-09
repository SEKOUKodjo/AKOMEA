"""
Graphiques et cartes Plotly, adaptes au theme (clair / sombre) et a la langue.
Regles : une couleur fixe par type d'ouvrage, palette de statut reservee aux
classes, rampe sequentielle bleue pour les grandeurs, axes et grilles discrets.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import config as K
import data as D
from i18n import tr, cat, mod, GROUPE_LABEL

FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
CENTER = {"lat": 8.62, "lon": 0.95}


def fmt(v, dec=0):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:,.{dec}f}".replace(",", " ")


def base(fig: go.Figure, theme: str, height=330, legend=True, margin=None) -> go.Figure:
    ink = K.INK[theme]
    fig.update_layout(
        height=height, template="none", font=dict(family=FONT, size=12, color=ink["text"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=10, r=16, t=10, b=10), showlegend=legend,
        legend=dict(orientation="h", y=-0.12, x=0, font=dict(size=11, color=ink["muted"]), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(font=dict(family=FONT, size=12), bgcolor="#ffffff" if theme == "light" else "#222b36",
                        bordercolor=ink["axis"], font_color=ink["text"]),
        bargap=0.28,
    )
    fig.update_layout(legend_traceorder="normal")
    ax = dict(gridcolor=ink["grid"], zerolinecolor=ink["axis"], linecolor=ink["axis"],
              tickfont=dict(color=ink["muted"], size=11), title_font=dict(color=ink["muted"], size=11),
              automargin=True)
    fig.update_xaxes(**ax)
    fig.update_yaxes(**ax)
    return fig


def empty(theme, lang, height=300):
    fig = go.Figure()
    fig.add_annotation(text=tr("no_data", lang), showarrow=False, font=dict(size=13, color=K.INK[theme]["muted"]))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return base(fig, theme, height, legend=False)


def type_color(code, theme):
    return K.CAT[theme][K.TYPE_ORDRE.index(code)]


# ---------------------------------------------------------------------------
# ACCUEIL
# ---------------------------------------------------------------------------
def bar_desserte(agg: pd.DataFrame, theme, lang, height=300):
    if agg.empty:
        return empty(theme, lang)
    d = agg.sort_values("taux_desserte")
    colors = [K.STATUS["critical"] if v < 50 else K.STATUS["serious"] if v < 75 else
              K.STATUS["warning"] if v < 90 else K.CAT[theme][0] for v in d["taux_desserte"]]
    fig = go.Figure(go.Bar(
        x=d["taux_desserte"], y=d["nom"], orientation="h", marker=dict(color=colors, cornerradius=4),
        text=[f"{v:.0f} %" for v in d["taux_desserte"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=K.INK[theme]["text"]),
        customdata=np.c_[d["pop_ref"], d["n_eau"], d["hab_par_epe"]],
        hovertemplate="<b>%{y}</b><br>" + tr("i_desserte", lang) + " : %{x:.1f}<br>" + tr("c_pop", lang)
        + " : %{customdata[0]:,.0f}<br>" + tr("c_points", lang) + " : %{customdata[1]:,.0f}<br>"
        + tr("c_hab_epe", lang) + " : %{customdata[2]:,.0f}<extra></extra>"))
    fig.add_vline(x=100, line=dict(color=K.INK[theme]["axis"], dash="dot", width=1))
    fig.update_xaxes(range=[0, 115], ticksuffix=" %", showgrid=True)
    fig.update_yaxes(showgrid=False)
    return base(fig, theme, height, legend=False)


def donut_compo(points: pd.DataFrame, theme, lang, height=300):
    d = points[points["eau_potable"]]["code"].astype(str).value_counts()
    if d.empty:
        return empty(theme, lang)
    codes = [c for c in K.TYPE_ORDRE if c in d.index]
    fig = go.Figure(go.Pie(
        labels=[cat(c, lang) for c in codes], values=[d[c] for c in codes], hole=0.6, sort=False,
        marker=dict(colors=[type_color(c, theme) for c in codes],
                    line=dict(color="#ffffff" if theme == "light" else "#17212b", width=2)),
        texttemplate=[("%{percent:.0%}" if d[c] / d.sum() >= 0.05 else "") for c in codes], textposition="inside",
        insidetextfont=dict(color="#ffffff", size=12),
        hovertemplate="<b>%{label}</b><br>%{value:,} (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<b>{fmt(d.sum())}</b><br><span style='font-size:11px'>{tr('c_points', lang)}</span>",
                       showarrow=False, font=dict(size=17, color=K.INK[theme]["text"]))
    fig = base(fig, theme, height, legend=True)
    fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left"), margin=dict(l=10, r=10, t=20, b=20))
    return fig


# ---------------------------------------------------------------------------
# CARTES
# ---------------------------------------------------------------------------
def map_style(fig, basemap, theme, height, zoom=5.75, center=None):
    styles = {"clair": "carto-positron", "sombre": "carto-darkmatter", "osm": "open-street-map", "aucun": "white-bg"}
    layout = dict(center=center or CENTER, zoom=zoom)
    if basemap == "sat":
        layout.update(style="white-bg", layers=[dict(
            below="traces", sourcetype="raster", sourceattribution="Esri World Imagery",
            source=["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"])])
    elif basemap == "aucun":
        bg = "#ffffff" if theme == "light" else "#16212B"
        layout["style"] = {"version": 8, "sources": {}, "layers": [
            {"id": "bg", "type": "background", "paint": {"background-color": bg}}]}
    else:
        layout["style"] = styles.get(basemap, "carto-positron")
    fig.update_layout(map=layout, height=height, margin=dict(l=0, r=0, t=0, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=K.INK[theme]["text"]),
                      legend=dict(orientation="v", x=0.01, y=0.01, yanchor="bottom",
                                  bgcolor="rgba(255,255,255,0.85)" if theme == "light" else "rgba(23,33,43,0.85)",
                                  font=dict(size=11)))
    return fig


def zoom_for(region, pref):
    if pref:
        sub = D.POINTS[D.POINTS["pref_key"] == pref]
        z = 8.3
    elif region:
        sub = D.POINTS[D.POINTS["region"] == region]
        z = 7.2
    else:
        return 5.75, CENTER
    sub = sub.dropna(subset=["lon"])
    if sub.empty:
        return 5.75, CENTER
    return z, {"lat": float(sub["lat"].median()), "lon": float(sub["lon"].median())}


def choropleth(agg: pd.DataFrame, level: str, value: str, label: str, theme, lang, basemap,
               height=480, scale="seq", region=None, pref=None, extra_traces=None, cmin=None, cmax=None,
               hover_fmt=":,.0f"):
    geo_level = "canton" if level in ("canton", "commune") else level
    d = agg.dropna(subset=[value])
    if d.empty:
        return empty(theme, lang, height)
    if scale == "div":
        cs = list(zip([0, .25, .5, .75, 1], K.DIVERGE[theme]))
    elif scale == "prio":
        cs = [[0, K.STATUS["good"]], [0.3, K.STATUS["good"]], [0.3, K.STATUS["warning"]], [0.45, K.STATUS["warning"]],
              [0.45, K.STATUS["serious"]], [0.6, K.STATUS["serious"]], [0.6, K.STATUS["critical"]], [1, K.STATUS["critical"]]]
    else:
        cs = list(zip(np.linspace(0, 1, len(K.SEQ_BLUE)), K.SEQ_BLUE))
    zmin = cmin if cmin is not None else float(np.nanpercentile(d[value], 2))
    zmax = cmax if cmax is not None else float(np.nanpercentile(d[value], 98))
    line_col = "rgba(255,255,255,0.7)" if theme == "light" else "rgba(10,10,10,0.6)"
    fig = go.Figure(go.Choroplethmap(
        geojson=D.GEO[geo_level], locations=d["geo_id"], z=d[value], featureidkey="id",
        colorscale=cs, zmin=zmin, zmax=zmax, marker=dict(opacity=0.82, line=dict(width=0.6, color=line_col)),
        customdata=np.c_[d["nom"], d["pop_ref"]],
        hovertemplate="<b>%{customdata[0]}</b><br>" + label + " : %{z" + hover_fmt + "}<br>"
        + tr("c_pop", lang) + " : %{customdata[1]:,.0f}<extra></extra>",
        colorbar=dict(title=dict(text=label, side="right", font=dict(size=11)), thickness=10, len=0.55, x=0.99,
                      tickfont=dict(size=10, color=K.INK[theme]["muted"]), outlinewidth=0),
        name=label, showlegend=False))
    for t in extra_traces or []:
        fig.add_trace(t)
    zoom, center = zoom_for(region, pref)
    return map_style(fig, basemap, theme, height, zoom, center)


def points_layers(pts: pd.DataFrame, theme, lang, groups=(0, 1, 2), size=5, only_exposed=False):
    traces = []
    p = pts[pts["eau_potable"] & pts["lon"].notna()]
    if only_exposed:
        p = p[p["expose"]]
    p = p.assign(g=p["code"].astype(str).map(K.TYPE_GROUPE))
    for g in groups:
        s = p[p["g"] == g]
        if s.empty:
            continue
        lab = GROUPE_LABEL[g][0 if lang == "fr" else 1]
        traces.append(go.Scattermap(
            lon=s["lon"], lat=s["lat"], mode="markers", name=f"{lab} ({fmt(len(s))})",
            marker=dict(size=size, color=K.CAT[theme][g], opacity=0.85),
            customdata=np.c_[s["code"].astype(str).map(lambda c: cat(c, lang)), s["canton_label"], s["prefecture"].astype(str),
                             s["risque"].astype(str).map(lambda v: mod(v, lang))],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}<br>"
            + tr("nav_inondation", lang) + " : %{customdata[3]}<extra></extra>"))
    return traces


def map_points(pts, theme, lang, basemap, groups, region, pref, height=520):
    traces = points_layers(pts, theme, lang, groups, size=4 if len(pts) > 8000 else 6)
    if not traces:
        return empty(theme, lang, height)
    fig = go.Figure(traces)
    zoom, center = zoom_for(region, pref)
    return map_style(fig, basemap, theme, height, zoom, center)


# ---------------------------------------------------------------------------
# ETAT DU PARC
# ---------------------------------------------------------------------------
def bar_types_region(pts, theme, lang, height=330):
    p = pts[pts["code"].isin(["PMH", "BF", "PEA", "CHATEAU", "COSO"]) & pts["eau_potable"]]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(["region", "code"], observed=True).size().unstack(fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values().index]
    fig = go.Figure()
    for code in K.TYPE_ORDRE:
        if code in t.columns:
            fig.add_bar(y=t.index, x=t[code], orientation="h", name=cat(code, lang),
                        marker=dict(color=type_color(code, theme), line=dict(width=1, color="rgba(0,0,0,0)")),
                        hovertemplate="<b>%{y}</b><br>" + cat(code, lang) + " : %{x:,}<extra></extra>")
    fig.update_layout(barmode="stack")
    fig = base(fig, theme, height)
    fig.update_layout(legend=dict(y=-0.18))
    return fig


def bar_pea_etat(pts, theme, lang, height=330):
    p = pts[pts["code"] == "PEA"]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(["region", "etat"], observed=True).size().unstack(fill_value=0)
    pct = t.div(t.sum(axis=1), axis=0) * 100
    order = [("Complet (pompe + réservoir)", K.STATUS["good"]), ("Incomplet : réservoir sans pompe", K.STATUS["warning"]),
             ("Incomplet : pompe sans réservoir", K.STATUS["serious"]),
             ("Non équipé (ni pompe ni réservoir)", K.STATUS["critical"]), ("Non renseigné", K.NEUTRAL[theme])]
    pct = pct.loc[pct.get("Complet (pompe + réservoir)", pd.Series(0, index=pct.index)).sort_values().index]
    fig = go.Figure()
    for m, col in order:
        if m in pct.columns:
            fig.add_bar(y=pct.index, x=pct[m], orientation="h", name=mod(m, lang), marker_color=col,
                        customdata=t.loc[pct.index, m],
                        hovertemplate="<b>%{y}</b><br>" + mod(m, lang) + " : %{x:.0f} % (%{customdata:,})<extra></extra>")
    fig.update_layout(barmode="stack")
    fig.update_xaxes(ticksuffix=" %", range=[0, 100])
    fig = base(fig, theme, height)
    fig.update_layout(legend=dict(y=-0.18))
    return fig


def bar_organisme(pts, theme, lang, height=300):
    p = pts[pts["eau_potable"]]
    d = p["organisme"].astype(str).value_counts().sort_values()
    if d.empty:
        return empty(theme, lang)
    fig = go.Figure(go.Bar(x=d.values, y=[mod(i, lang) for i in d.index], orientation="h",
                           marker=dict(color=K.CAT[theme][0], cornerradius=4),
                           text=[fmt(v) for v in d.values], textposition="outside", cliponaxis=False,
                           textfont=dict(color=K.INK[theme]["text"]),
                           hovertemplate="%{y} : %{x:,}<extra></extra>"))
    fig.update_xaxes(range=[0, d.max() * 1.32])
    fig.update_traces(cliponaxis=False)
    return base(fig, theme, height, legend=False)


def bar_coso(coso, theme, lang, height=300):
    if coso.empty:
        return empty(theme, lang)
    d = coso.groupby("type_court").agg(n=("id", "size"), pop=("population", "sum")).sort_values("n")
    fig = go.Figure(go.Bar(x=d["n"], y=[mod(i, lang) for i in d.index], orientation="h",
                           marker=dict(color=K.CAT[theme][4], cornerradius=4), text=d["n"], textposition="outside", cliponaxis=False,
                           textfont=dict(color=K.INK[theme]["text"]), customdata=d["pop"],
                           hovertemplate="<b>%{y}</b><br>%{x} " + ("forages" if lang == "fr" else "boreholes")
                           + "<br>" + tr("c_pop", lang) + " : %{customdata:,.0f}<extra></extra>"))
    fig.update_xaxes(range=[0, d["n"].max() * 1.2])
    return base(fig, theme, height, legend=False)


def box_coso_cost(coso, theme, lang, height=300):
    d = coso.dropna(subset=["contract_amount_work_companies"])
    if d.empty:
        return empty(theme, lang)
    fig = go.Figure()
    for i, (t, s) in enumerate(d.groupby("type_court")):
        if len(s) < 3:
            continue
        fig.add_box(x=s["contract_amount_work_companies"] / 1e6, name=mod(t, lang), orientation="h",
                    marker=dict(color=K.CAT[theme][4], size=5), line=dict(color=K.CAT[theme][4], width=1.5),
                    fillcolor="rgba(238,127,172,0.15)", boxpoints="all", jitter=0.4, pointpos=0,
                    hovertemplate="%{x:.1f} M FCFA<extra></extra>")
    fig.update_xaxes(title_text="M FCFA")
    return base(fig, theme, height, legend=False)


# ---------------------------------------------------------------------------
# PRESSION
# ---------------------------------------------------------------------------
INDIC = {
    "taux_desserte": ("i_desserte", "div", ":.1f"),
    "hab_par_epe": ("i_hab_epe", "seq", ":,.0f"),
    "deficit_epe": ("i_deficit", "seq", ":,.0f"),
    "pop_non_desservie": ("i_nondesservie", "seq", ":,.0f"),
}


def bar_ranking(agg, value, theme, lang, n=15, height=420):
    d = agg.dropna(subset=[value])
    if d.empty:
        return empty(theme, lang)
    asc = value == "taux_desserte"
    d = d.sort_values(value, ascending=asc).head(n).iloc[::-1]
    label = tr(INDIC[value][0], lang)
    fig = go.Figure(go.Bar(x=d[value], y=d["nom"], orientation="h",
                           marker=dict(color=K.STATUS["serious"] if value != "taux_desserte" else K.STATUS["critical"], cornerradius=4),
                           text=[fmt(v, 1 if value == "taux_desserte" else 0) for v in d[value]], textposition="outside", cliponaxis=False,
                           textfont=dict(color=K.INK[theme]["text"]),
                           customdata=np.c_[d["pop_ref"], d["n_eau"]],
                           hovertemplate="<b>%{y}</b><br>" + label + " : %{x:,.1f}<br>" + tr("c_pop", lang)
                           + " : %{customdata[0]:,.0f}<br>" + tr("c_points", lang) + " : %{customdata[1]:,.0f}<extra></extra>"))
    if value == "hab_par_epe":
        fig.add_vline(x=K.EPE_HAB, line=dict(color=K.INK[theme]["muted"], dash="dot", width=1),
                      annotation_text=f"{tr('norme', lang)} {K.EPE_HAB}", annotation_font_size=10)
    fig.update_xaxes(range=[0, d[value].max() * 1.22])
    return base(fig, theme, height, legend=False)


def scatter_pression(agg, theme, lang, height=420):
    d = agg[(agg["pop_ref"] > 0)].copy()
    if d.empty:
        return empty(theme, lang)
    d["besoin_epe"] = d["pop_ref"] / K.EPE_HAB
    d["epe"] = d["capacite_fonct"] / K.EPE_HAB
    fig = go.Figure()
    for flag, col, key in [(True, K.STATUS["serious"], "sous_norme"), (False, K.CAT[theme][0], "sur_norme")]:
        s = d[(d["epe"] < d["besoin_epe"]) == flag]
        fig.add_scatter(x=s["besoin_epe"], y=s["epe"], mode="markers", name=tr(key, lang),
                        marker=dict(size=9, color=col, opacity=0.8, line=dict(width=1.5, color="rgba(255,255,255,0.8)" if theme == "light" else "#17212b")),
                        customdata=np.c_[s["nom"], s["pop_ref"], s["taux_desserte"]],
                        hovertemplate="<b>%{customdata[0]}</b><br>" + tr("c_pop", lang) + " : %{customdata[1]:,.0f}<br>"
                        + ("EPE nécessaires" if lang == "fr" else "WPE needed") + " : %{x:,.0f}<br>"
                        + ("EPE disponibles" if lang == "fr" else "WPE available") + " : %{y:,.0f}<br>"
                        + tr("i_desserte", lang) + " : %{customdata[2]:.0f}<extra></extra>")
    m = max(d["besoin_epe"].max(), d["epe"].max()) * 1.05
    fig.add_scatter(x=[0.5, m], y=[0.5, m], mode="lines", line=dict(color=K.INK[theme]["muted"], dash="dot", width=1),
                    name=tr("norme", lang) + " (1 EPE = 250 hab.)", hoverinfo="skip")
    fig.update_xaxes(type="log", dtick=1, title_text="EPE nécessaires (population / 250)" if lang == "fr" else "WPE needed (population / 250)")
    fig.update_yaxes(type="log", dtick=1, title_text="EPE disponibles" if lang == "fr" else "WPE available")
    return base(fig, theme, height)


# ---------------------------------------------------------------------------
# INONDATION
# ---------------------------------------------------------------------------
def bar_risque_region(pts, theme, lang, height=320):
    p = pts[pts["eau_potable"] & pts["expose"]]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(["region", "risque"], observed=True).size().unstack(fill_value=0)
    t = t.loc[t.sum(axis=1).sort_values().index]
    fig = go.Figure()
    for r in ["Élevé", "Très élevé"]:
        if r in t.columns:
            fig.add_bar(y=t.index, x=t[r], orientation="h", name=mod(r, lang), marker_color=K.RISQUE_COULEUR[r],
                        hovertemplate="<b>%{y}</b><br>" + mod(r, lang) + " : %{x:,}<extra></extra>")
    fig.update_layout(barmode="stack")
    return base(fig, theme, height)


def bar_risque_type(pts, theme, lang, height=320):
    p = pts[pts["eau_potable"] & pts["fri"].notna()]
    if p.empty:
        return empty(theme, lang)
    t = p.groupby(p["code"].astype(str)).agg(n=("uid", "size"), e=("expose", "sum"))
    t["pct"] = t["e"] / t["n"] * 100
    t = t.sort_values("pct")
    fig = go.Figure(go.Bar(x=t["pct"], y=[cat(c, lang) for c in t.index], orientation="h",
                           marker=dict(color=[type_color(c, theme) for c in t.index], cornerradius=4),
                           text=[f"{v:.0f} %" for v in t["pct"]], textposition="outside", cliponaxis=False,
                           textfont=dict(color=K.INK[theme]["text"]), customdata=np.c_[t["e"], t["n"]],
                           hovertemplate="<b>%{y}</b><br>%{customdata[0]:,} / %{customdata[1]:,}<extra></extra>"))
    fig.update_xaxes(ticksuffix=" %", range=[0, max(t["pct"].max() * 1.25, 5)])
    return base(fig, theme, height, legend=False)


def map_risque(agg_c, pts, theme, lang, basemap, region, pref, show_cells=True, show_pts=True, height=540):
    extra = []
    if show_cells:
        c = D.FRI_HI
        extra.append(go.Scattermap(lon=c["lon"], lat=c["lat"], mode="markers", name=tr("cellules_risque", lang),
                                   marker=dict(size=6, color=[K.RISQUE_COULEUR[x] for x in c["classe"]], opacity=0.75),
                                   hoverinfo="skip"))
    if show_pts:
        p = pts[pts["eau_potable"] & pts["expose"] & pts["lon"].notna()]
        extra.append(go.Scattermap(lon=p["lon"], lat=p["lat"], mode="markers",
                                   name=f"{tr('points_exposes', lang)} ({fmt(len(p))})",
                                   marker=dict(size=6, color=K.CAT[theme][0], opacity=0.9),
                                   customdata=np.c_[p["code"].astype(str).map(lambda x: cat(x, lang)), p["canton_label"],
                                                    p["risque"].astype(str).map(lambda v: mod(v, lang)), p["fri"]],
                                   hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>%{customdata[2]} (FRI %{customdata[3]:.3f})<extra></extra>"))
    d = agg_c.copy()
    d["fri_aff"] = d["fri_moy"]
    fig = choropleth(d, "canton", "fri_aff", tr("i_fri", lang), theme, lang, basemap, height, scale="seq",
                     region=region, pref=pref, extra_traces=extra, hover_fmt=":.4f")
    return fig


# ---------------------------------------------------------------------------
# PRIORITES
# ---------------------------------------------------------------------------
def bar_prio_region(prio, theme, lang, height=320):
    if prio.empty:
        return empty(theme, lang)
    t = prio.groupby(["region", "classe"]).size().unstack(fill_value=0)
    order = ["Critique", "Élevée", "Modérée", "Faible"]
    sortkey = t.get("Critique", 0) * 1000 + t.get("Élevée", 0)
    t = t.loc[sortkey.sort_values().index] if isinstance(sortkey, pd.Series) else t
    fig = go.Figure()
    for c in order:
        if c in t.columns:
            fig.add_bar(y=t.index, x=t[c], orientation="h", name=mod(c, lang), marker_color=K.PRIORITE_COULEUR[c],
                        hovertemplate="<b>%{y}</b><br>" + mod(c, lang) + " : %{x} cantons<extra></extra>")
    fig.update_layout(barmode="stack")
    return base(fig, theme, height)


# ---------------------------------------------------------------------------
# RECOMMANDATIONS
# ---------------------------------------------------------------------------
def bar_cout_region(sim, theme, lang, height=320):
    f = sim[sim["finance"]]
    if f.empty or f["cout_total"].sum() == 0:
        return empty(theme, lang)
    t = f.groupby("region")[["cout_rehab", "cout_neufs", "cout_protect"]].sum() / 1e9
    t = t.loc[t.sum(axis=1).sort_values().index]
    fig = go.Figure()
    for col, key, i in [("cout_rehab", "rehab", 2), ("cout_neufs", "neufs", 0), ("cout_protect", "protect", 1)]:
        if t[col].sum() > 0:
            fig.add_bar(y=t.index, x=t[col], orientation="h", name=tr(key, lang), marker_color=K.CAT[theme][i],
                        hovertemplate="<b>%{y}</b><br>" + tr(key, lang) + " : %{x:.2f} Mds FCFA<extra></extra>")
    tot = t.sum(axis=1)
    fig.add_scatter(y=t.index, x=tot, mode="text", text=[f"{v:.1f}" for v in tot], textposition="middle right",
                    textfont=dict(color=K.INK[theme]["text"], size=11), showlegend=False, hoverinfo="skip")
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Mds FCFA" if lang == "fr" else "FCFA bn", range=[0, tot.max() * 1.18])
    fig = base(fig, theme, height)
    fig.update_layout(barmode="stack", legend=dict(y=-0.3))
    return fig


def curve_budget(sim, budget, theme, lang, height=320):
    d = sim[sim["cout_total"] > 0]
    if d.empty:
        return empty(theme, lang)
    x = np.r_[0, d["cumul"].values / 1e9]
    y = np.r_[0, d["gain"].cumsum().values]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(color=K.CAT[theme][0], width=2),
                               fill="tozeroy", fillcolor="rgba(37,125,224,0.10)",
                               customdata=np.r_[[""], d["canton"].values],
                               hovertemplate="%{x:.1f} Mds FCFA → %{y:,.0f} " + tr("unite_hab", lang)
                               + "<br>%{customdata}<extra></extra>", name=""))
    if budget:
        fig.add_vline(x=budget / 1e9, line=dict(color=K.STATUS["critical"], dash="dash", width=1.5),
                      annotation_text=tr("budget_line", lang), annotation_font_size=10)
    fig.update_xaxes(title_text="Mds FCFA cumulés" if lang == "fr" else "Cumulative FCFA bn")
    fig.update_yaxes(title_text=tr("k_gain", lang))
    fig.update_layout(hovermode="x unified")
    return base(fig, theme, height, legend=False)
