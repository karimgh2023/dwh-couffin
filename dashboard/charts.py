"""Dashboards: four pages drawn with Matplotlib."""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, LIGHT = "#257de0", "#f47230", "#9dc8f7"
SLICES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
DIVERGING = LinearSegmentedColormap.from_list("div", ["#257de0", "#efefef", "#f47230"])
SOURCE = "Source : AgriData (CRDA Sidi Bouzid), Open-Meteo. Marché de Sidi Bouzid."

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.axisbelow": True, "axes.grid": False,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.major.size": 0,
    "ytick.major.size": 0, "figure.facecolor": "white", "savefig.facecolor": "white"})


def fr(value, digits=0, sign=False):
    """Number in French format: decimal comma, real minus sign."""
    value = round(value, digits) or 0.0        # avoids "+0" and "-0"
    if value == 0:
        sign = False
    text = f"{value:{'+' if sign else ''}.{digits}f}"
    return text.replace(".", ",").replace("-", "\u2212")


def title(ax, text, subtitle):
    ax.set_title(text, loc="left", fontsize=12.5, fontweight="bold",
                 pad=20 if "\n" not in subtitle else 34)
    ax.annotate(subtitle, (0, 1), xytext=(0, 5), xycoords="axes fraction",
                textcoords="offset points", fontsize=9, color=MUTED, va="bottom", linespacing=1.3)


def page(heading, takeaway, height, source=SOURCE):
    fig = plt.figure(figsize=(14, height))
    fig.text(0.04, 1 - 0.35 / height, heading, fontsize=19, fontweight="bold", va="top")
    fig.text(0.04, 1 - 0.78 / height, takeaway, fontsize=11.5, color=MUTED, va="top")
    fig.text(0.04, 0.2 / height, source, fontsize=8.5, color=MUTED)
    return fig


def hbars(ax, series, label, color=BLUE, pad=None):
    """Horizontal bars with their value written at the end."""
    ax.barh(series.index, series.values, color=color, height=0.62)
    span = max(series.max(), 0) - min(series.min(), 0)
    gap = pad or span * 0.015
    for i, value in enumerate(series.values):
        ax.text(value + (gap if value >= 0 else -gap), i, label(value), va="center",
                ha="left" if value >= 0 else "right", fontsize=9, color=INK)
    ax.axvline(0, color=AXIS, lw=1)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.set_xticks([])
    ax.tick_params(axis="y", labelcolor=INK)
    ax.set_xlim(min(series.min() - span * 0.13, 0) if series.min() < 0 else 0, max(series.max() * 1.18, 0))


def overview(path, cost, change, basket_pct, margin_mean, weights, ramadan):
    total = cost.sum(axis=1)
    fig = page("Le couffin tunisien : vue d'ensemble",
               f"À mois comparables, le panier type coûte {fr(basket_pct)} % de plus en 2022 qu'en 2020.",
               11)
    tiles = [
        (f"{fr(total.iloc[-1], 1)} DT", "Coût du couffin par semaine", "octobre 2022"),
        (f"{fr(basket_pct, 0, True)} %", "Hausse du couffin", "mai-oct. 2022 / mai-oct. 2020"),
        (f"{fr(margin_mean)} %", "Marge moyenne du détaillant", "légumes et fruits, 2020-2022"),
        (f"{fr(change.iloc[-1], 0, True)} %", f"Plus forte hausse : {change.index[-1]}",
         "mai-oct. 2022 / mai-oct. 2020")]
    for i, (value, label, note) in enumerate(tiles):
        x = 0.04 + i * 0.235
        fig.text(x, 0.862, value, fontsize=25, fontweight="bold", va="center")
        fig.text(x, 0.830, label, fontsize=10.5, va="center")
        fig.text(x, 0.812, note, fontsize=9, color=MUTED, va="center")

    # Line: the months without data are left empty, never joined
    ax = fig.add_axes([0.065, 0.50, 0.895, 0.21])
    line = total.reindex(pd.period_range(total.index[0], total.index[-1], freq="M"))
    middle = line.index.to_timestamp() + pd.Timedelta(days=14)   # points at mid-month
    ax.plot(middle, line.values, color=BLUE, lw=2, marker="o", ms=4)
    for period in ramadan[ramadan["year"] >= line.index[0].year].itertuples():
        ax.axvspan(period.start, period.end, color="#f0f0f0", lw=0)
        ax.text(period.start + (period.end - period.start) / 2, 44.5, "Ramadan",
                fontsize=8, color=MUTED, ha="center", va="top")
    peak = total.idxmax()
    ax.annotate(f"{fr(total.max(), 1)} DT", (peak.to_timestamp() + pd.Timedelta(days=14), total.max()),
                xytext=(10, 0), textcoords="offset points", va="center", fontsize=9, fontweight="bold")
    ax.text(pd.Timestamp("2019-06-20"), 15, "Pas de données\n(juillet 2018 à avril 2020)",
            ha="center", va="center", fontsize=9, color=MUTED)
    ax.set_ylim(0, 45)
    ax.set_yticks(range(0, 41, 10))
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.spines["left"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f} DT"))
    title(ax, "Coût hebdomadaire du couffin", "Moyenne mensuelle des prix de détail, en dinars")

    ax = fig.add_axes([0.13, 0.055, 0.37, 0.345])
    hbars(ax, change, lambda v: f"{fr(v, 0, True)} %")
    title(ax, "Hausse des prix de détail par produit", "Mai-octobre 2022 par rapport à mai-octobre 2020")

    ax = fig.add_axes([0.60, 0.075, 0.33, 0.28])
    share = cost[cost.index.year == 2022].mean()
    share = 100 * share / share.sum()
    wedges, _ = ax.pie(share, colors=SLICES, startangle=90, counterclock=False, radius=1.15,
                       wedgeprops={"edgecolor": "white", "linewidth": 2})
    for wedge, name in zip(wedges, share.index):
        angle = math.radians((wedge.theta1 + wedge.theta2) / 2)
        x, y = math.cos(angle), math.sin(angle)
        ax.text(1.27 * x, 1.27 * y, f"{name} ({weights[name]} kg)\n{fr(share[name])} %",
                ha="left" if x > 0 else "right", va="center", fontsize=9)
    fig.text(0.56, 0.4205, "Poids de chaque produit dans le couffin", fontsize=12.5,
             fontweight="bold", va="bottom")
    fig.text(0.56, 0.404, "Part du coût total en 2022 ; quantités fixées par hypothèse", fontsize=9,
             color=MUTED, va="bottom")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def margin_page(path, margins, volatility):
    recent = margins[margins["year"] >= 2020]
    split = recent.groupby("product")[["wholesale", "retail"]].mean()
    split["margin"] = split["retail"] - split["wholesale"]
    split["pct"] = recent.groupby("product")["margin"].mean()
    split = split.sort_values("pct")
    top = split.index[-1]
    fig = page("Qui garde la marge ?",
               f"Le détaillant garde en moyenne {fr(split['pct'].max())} % du prix de "
               f"l'{top.lower()}, contre {fr(split['pct'].min())} à {fr(split['pct'].iloc[-2])} % "
               "pour les autres légumes et fruits.", 10.5)

    ax = fig.add_axes([0.13, 0.52, 0.36, 0.30])
    ax.barh(split.index, 100 - split["pct"], color=LIGHT, height=0.62, label="Prix de gros",
            edgecolor="white", linewidth=1.5)
    ax.barh(split.index, split["pct"], left=100 - split["pct"], color=BLUE, height=0.62,
            label="Marge du détaillant", edgecolor="white", linewidth=1.5)
    for i, row in enumerate(split.itertuples()):
        ax.text(100 - row.pct / 2, i, f"{fr(row.pct)} %", ha="center", va="center",
                color="white", fontsize=9, fontweight="bold")
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.legend(loc="upper left", bbox_to_anchor=(-0.01, 0.0), ncol=2, frameon=False, fontsize=9)
    title(ax, "Partage du prix payé par le client", "Moyenne 2020-2022, en % du prix de détail")

    ax = fig.add_axes([0.60, 0.52, 0.36, 0.30])
    ax.hist(recent["margin"], bins=range(-10, 85, 5), color=BLUE, edgecolor="white", linewidth=1.5)
    middle = recent["margin"].median()
    ax.axvline(middle, color=INK, lw=1.2, ls="--")
    ax.text(middle + 1.5, ax.get_ylim()[1] * 0.985, f"Médiane : {fr(middle)} %", fontsize=9, va="top")
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{fr(v)} %"))
    ax.set_xlabel("Marge du détaillant")
    title(ax, "Distribution des marges", "Nombre de relevés (un produit, un jour), 2020-2022")

    ax = fig.add_axes([0.13, 0.055, 0.83, 0.34])
    hbars(ax, volatility, lambda v: f"{fr(v)} %")
    title(ax, "Volatilité des prix de détail",
          "Coefficient de variation 2020-2022 : plus il est élevé, plus le prix est instable")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def drivers_page(path, supply, ramadan, heat):
    always_up = int((ramadan > 1).all(axis=1).sum())
    fig = page("Qu'est-ce qui fait bouger les prix ?",
               "À Sidi Bouzid, les prix de gros baissent un peu quand l'offre augmente. "
               "Pas de hausse générale au Ramadan ni après une canicule.", 11)

    ax = fig.add_axes([0.13, 0.55, 0.33, 0.27])
    hbars(ax, supply, lambda v: fr(v, 2))
    ax.set_xlim(supply.min() * 1.2, 0)
    ax.yaxis.tick_left()
    title(ax, "Plus d'offre, prix plus bas",
          "Corrélation de rang entre tonnage et prix de gros, dans un même mois\n"
          "(0 = aucun lien, \u22121 = lien inverse parfait), 2020-2022")

    ax = fig.add_axes([0.13, 0.105, 0.33, 0.33])
    names = list(heat.index)
    for i, row in enumerate(heat.itertuples()):
        ax.plot([row.usual, row.heat], [i, i], color=AXIS, lw=2, zorder=1)
    ax.scatter(heat["usual"], range(len(names)), s=70, color=LIGHT, edgecolor="white",
               linewidth=1.5, zorder=2, label="Jour d'été ordinaire")
    ax.scatter(heat["heat"], range(len(names)), s=70, color=ORANGE, edgecolor="white",
               linewidth=1.5, zorder=3, label="Après une canicule")
    ax.axvline(0, color=AXIS, lw=1, zorder=0)
    ax.set_yticks(range(len(names)), names)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{fr(v, 0, True) if v else '0'} %"))
    ax.legend(loc="upper left", bbox_to_anchor=(-0.02, -0.07), ncol=2, frameon=False, fontsize=9)
    title(ax, "Pas de hausse générale après une canicule",
          "Prix de détail 3 à 10 jours après, par rapport à la semaine précédente (médiane).\n"
          f"Canicule : 3 jours ou plus à 40 °C ; {int(heat['spells'].min())} à {int(heat['spells'].max())} "
          "épisodes par produit, à lire avec prudence")

    ax = fig.add_axes([0.64, 0.075, 0.32, 0.72])
    table = ramadan.loc[ramadan.mean(axis=1).sort_values().index]
    ax.imshow(table.values, cmap=DIVERGING, vmin=-60, vmax=60, aspect="auto", origin="lower")
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            value = round(table.iat[i, j])
            ax.text(j, i, f"{fr(value, 0, True)} %" if value else "0 %", ha="center",
                    va="center", fontsize=9.5, color=INK)
    ax.set_xticks(range(table.shape[1]), table.columns, color=INK)
    ax.xaxis.tick_top()
    ax.set_yticks(range(table.shape[0]), table.index, color=INK)
    ax.set_xticks([x - 0.5 for x in range(1, table.shape[1])], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, table.shape[0])], minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    ax.set_title("À Sidi Bouzid, l'effet Ramadan varie", loc="left", fontsize=12.5,
                 fontweight="bold", pad=52)
    ax.text(0, 1.032, "Prix médian pendant le Ramadan par rapport aux 30 jours précédents.\n"
            f"{always_up} produits sur {len(table)} augmentent les trois années.",
            transform=ax.transAxes, fontsize=9, color=MUTED, va="bottom", linespacing=1.3)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def national_page(path, index, ramadan, change, effect):
    labels = {"all_food": "Ensemble alimentation", "fruit": "Fruits", "vegetable": "Légumes",
              "fish": "Poissons", "meat": "Viandes"}
    food = effect.loc["all_food", "effect"]
    fig = page("Le Ramadan à l'échelle nationale, 2015-2020",
               f"Hors effet de saison, l'alimentation augmente d'environ {fr(food)} % pendant le "
               f"Ramadan, les fruits de {fr(effect.loc['fruit', 'effect'])} %. "
               "La hausse existe, mais elle reste limitée.", 11,
               "Source : INS, indice des prix à la consommation (base 100 en 2015). "
               "2020 : Ramadan pendant le confinement.")

    ax = fig.add_axes([0.065, 0.50, 0.80, 0.32])
    middle = index.index.to_timestamp() + pd.Timedelta(days=14)
    top = index.max().max() + 6
    for period in ramadan[ramadan["year"] <= index.index[-1].year].itertuples():
        ax.axvspan(period.start, period.end, color="#ececec", lw=0)
        ax.text(period.start + (period.end - period.start) / 2, top - 0.5, "Ramadan",
                fontsize=8, color=MUTED, ha="center", va="top")
    colors = dict(zip(["fruit", "fish", "vegetable", "meat"], SLICES))
    shift = {"fruit": 0, "fish": 2, "vegetable": 0, "meat": -2}
    for group, color in colors.items():
        ax.plot(middle, index[group], color=color, lw=2)
        ax.annotate(f"{labels[group]} {fr(index[group].iloc[-1])}",
                    (middle[-1], index[group].iloc[-1] + shift[group]), xytext=(8, 0),
                    textcoords="offset points", fontsize=9.5, va="center", annotation_clip=False)
        ax.plot(middle[-1], index[group].iloc[-1], "o", color=color, ms=6)
    ax.set_xlim(pd.Timestamp("2015-01-01"), pd.Timestamp("2020-07-01"))
    ax.set_ylim(90, top)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.spines["left"].set_visible(False)
    title(ax, "Indice des prix par groupe d'aliments", "Base 100 en 2015, moyenne nationale")

    order = effect["effect"].drop("all_food").sort_values().index.tolist() + ["all_food"]
    names = [labels[g] for g in order]
    ax = fig.add_axes([0.17, 0.095, 0.30, 0.27])
    for i, group in enumerate(order):
        row = effect.loc[group]
        ax.plot([row["low"], row["high"]], [i, i], color=LIGHT, lw=5, solid_capstyle="round")
        ax.plot(row["effect"], i, "o", color=BLUE, ms=9, mec="white", mew=1.5)
        ax.text(row["high"] + 0.35, i, f"{fr(row['effect'], 1, True)} %", va="center", fontsize=9.5)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(range(len(order)), names, color=INK)
    ax.set_xlim(effect["low"].min() - 0.4, effect["high"].max() + 1.6)
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{fr(v, 0, True)} %"))
    title(ax, "Effet du Ramadan, hors saison",
          "Effet d'un mois entier de Ramadan. Barre claire : intervalle à 95 %.\n"
          "Si elle touche 0, l'effet n'est pas établi")

    ax = fig.add_axes([0.63, 0.095, 0.33, 0.255])
    table = change.loc[order]
    ax.imshow(table.values, cmap=DIVERGING, vmin=-6, vmax=6, aspect="auto", origin="lower")
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            ax.text(j, i, fr(table.iat[i, j], 1, True), ha="center", va="center", fontsize=9.5)
    ax.set_xticks(range(table.shape[1]), table.columns, color=INK)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(order)), names, color=INK)
    ax.set_xticks([x - 0.5 for x in range(1, table.shape[1])], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, table.shape[0])], minor=True)
    ax.grid(which="minor", color="white", lw=2)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    ax.set_title("Année par année, sans correction", loc="left", fontsize=12.5,
                 fontweight="bold", pad=50)
    ax.annotate("Indice pendant le Ramadan par rapport au dernier mois entier avant, en %.\n"
                "Le signe change selon la saison : une seule année ne prouve rien",
                (0, 1), xytext=(0, 20), xycoords="axes fraction", textcoords="offset points",
                fontsize=9, color=MUTED, va="bottom", linespacing=1.3)
    fig.savefig(path, dpi=150)
    plt.close(fig)
