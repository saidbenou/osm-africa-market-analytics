"""Figures of the public summary, in English and French (aggregated data only)."""
import os
import matplotlib
import matplotlib.pyplot as plt

matplotlib.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                            "axes.spines.top": False, "axes.spines.right": False})
HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, GREY, TEXT, TEXT2 = "#2b6cb0", "#c4c4bb", "#1a1a1a", "#666666"

T = {
    "en": {
        "sep": ",", "dec": ".",
        "steps": ["Raw map objects", "Businesses extracted (bronze)", "After cleaning (silver)",
                  "Reachable businesses", "Priority organisations (gold)"],
        "ticks": ["1,000", "10,000", "100,000", "1 M", "10 M", "100 M", "1 B"],
        "log": "Log scale: each gridline multiplies by 10",
        "countries": ["Morocco (1st)", "Benin (4th)"],
        "prio": "Priority organisations",
        "rate": "Share of reachable businesses",
        "avg": "average\n8 countries",
        "families": ["Not usable\nno contact details", "To be qualified\nreachable, activity unclear",
                     "Priority target\nreachable and online"],
    },
    "fr": {
        "sep": " ", "dec": ",",
        "steps": ["Objets cartographiques bruts", "Entreprises extraites (bronze)",
                  "Après nettoyage (silver)", "Entreprises joignables",
                  "Organisations prioritaires (gold)"],
        "ticks": ["1 000", "10 000", "100 000", "1 M", "10 M", "100 M", "1 Md"],
        "log": "Échelle logarithmique : chaque graduation multiplie par 10",
        "countries": ["Maroc (1er)", "Bénin (4e)"],
        "prio": "Organisations prioritaires",
        "rate": "Part des entreprises joignables",
        "avg": "moyenne\n8 pays",
        "families": ["Non exploitable\naucun moyen de contact", "À qualifier\njoignable, activité mal connue",
                     "Cible prioritaire\njoignable et présente en ligne"],
    },
}


def fmt(n, t):
    return f"{n:,}".replace(",", t["sep"])


def pct(v, t):
    return f"{v:.1f}".replace(".", t["dec"]) + " %"


def save(fig, folder, name):
    fig.tight_layout()
    fig.savefig(os.path.join(folder, name + ".pdf"))
    fig.savefig(os.path.join(folder, name + ".png"), dpi=160)
    plt.close(fig)


def volumes(t, folder):
    values = [151858748, 143214, 120184, 14315, 1356]
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    for i, n in enumerate(values):
        ax.scatter(n, i, s=70, color=BLUE if i == len(values) - 1 else GREY, zorder=3)
        ax.text(n * 1.6, i, fmt(n, t), va="center", color=TEXT)
    ax.set_xscale("log")
    ax.set_xlim(500, 2e9)
    ax.set_yticks(range(len(values)), t["steps"], color=TEXT)
    ax.invert_yaxis()
    ax.set_xticks([10 ** k for k in range(3, 10)], t["ticks"], color=TEXT2)
    ax.minorticks_off()
    ax.grid(axis="x", color="#e6e6e6", zorder=0)
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.set_xlabel(t["log"], color=TEXT2)
    save(fig, folder, "volumes")


def morocco_benin(t, folder):
    prio, rate = [560, 61], [12.4, 20.0]
    avg = 14315 / 120184 * 100
    cols = [BLUE, GREY]
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.3, 2.8))
    a.bar(t["countries"], prio, color=cols, width=0.55)
    for x, v in enumerate(prio):
        a.text(x, v + 12, fmt(v, t), ha="center", color=TEXT)
    a.set_title(t["prio"], fontsize=9, color=TEXT2, loc="left")
    b.bar(t["countries"], rate, color=cols, width=0.55)
    for x, v in enumerate(rate):
        b.text(x, v + 0.5, pct(v, t), ha="center", color=TEXT)
    b.axhline(avg, color="#888888", ls="--", lw=1)
    b.text(1.45, avg, f"{t['avg']}\n{pct(avg, t)}", va="center", fontsize=7.5, color=TEXT2)
    b.set_title(t["rate"], fontsize=9, color=TEXT2, loc="left")
    b.set_ylim(0, 25)
    for ax in (a, b):
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(length=0)
    save(fig, folder, "morocco_benin")


def families(t, folder):
    values = [106596, 12492, 1096]
    total = sum(values)
    fig, ax = plt.subplots(figsize=(6.3, 2.3))
    for i, n in enumerate(values):
        ax.barh(i, n, color=BLUE if i == 2 else GREY, height=0.5)
        ax.text(n + 1500, i, f"{fmt(n, t)} ({pct(n / total * 100, t)})", va="center", color=TEXT)
    ax.set_yticks(range(3), t["families"], color=TEXT)
    ax.invert_yaxis()
    ax.set_xlim(0, 150000)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    save(fig, folder, "families")


for lang, t in T.items():
    folder = os.path.join(HERE, "figures", lang)
    os.makedirs(folder, exist_ok=True)
    volumes(t, folder)
    morocco_benin(t, folder)
    families(t, folder)
print("figures ok")
