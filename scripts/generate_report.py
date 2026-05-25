"""
generate_report.py — Génération du rapport PDF Rugby AI
Usage : python3 scripts/generate_report.py
Output: rapport_toulouse_racing_2024.pdf
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Arc, Circle, Rectangle
from matplotlib.colors import LinearSegmentedColormap
import warnings
warnings.filterwarnings("ignore")

# ── Palette ───────────────────────────────────────────────────────────────────
NAVY      = "#0A1628"
GOLD      = "#F5A623"
WHITE     = "#FFFFFF"
LIGHT     = "#F7F9FC"
GREY      = "#8892A4"
RED_TEAM  = "#C0392B"
BLUE_TEAM = "#2980B9"
GREEN_OK  = "#27AE60"

np.random.seed(42)

# ── Données fictives ───────────────────────────────────────────────────────────
MATCH = {
    "equipe_a": "Toulouse",
    "equipe_b": "Racing 92",
    "score_a": 28,
    "score_b": 17,
    "date": "15 décembre 2024",
    "competition": "TOP 14 — Journée 12",
    "stade": "Stade Ernest-Wallon",
    "duree": "80 min 14 sec",
}

JOUEURS_A = [
    {"nom": "Dupont",    "num": 9,  "poste": "Demi de mêlée",  "dist": 8.4, "vmax": 34.2, "sprints": 22, "hi_min": 18},
    {"nom": "Ntamack",   "num": 10, "poste": "Ouvreur",         "dist": 7.9, "vmax": 31.8, "sprints": 17, "hi_min": 15},
    {"nom": "Ramos",     "num": 15, "poste": "Arrière",          "dist": 9.1, "vmax": 33.5, "sprints": 19, "hi_min": 20},
    {"nom": "Lebel",     "num": 11, "poste": "Ailier",           "dist": 8.7, "vmax": 35.1, "sprints": 21, "hi_min": 17},
    {"nom": "Capuozzo",  "num": 14, "poste": "Ailier",           "dist": 8.2, "vmax": 34.8, "sprints": 18, "hi_min": 16},
    {"nom": "Meafou",    "num": 4,  "poste": "2ème ligne",       "dist": 6.8, "vmax": 27.3, "sprints": 8,  "hi_min": 10},
    {"nom": "Flament",   "num": 5,  "poste": "2ème ligne",       "dist": 6.5, "vmax": 26.8, "sprints": 7,  "hi_min": 9},
    {"nom": "Cros",      "num": 7,  "poste": "Flanker",          "dist": 7.8, "vmax": 29.1, "sprints": 13, "hi_min": 14},
]

JOUEURS_B = [
    {"nom": "Machenaud", "num": 9,  "poste": "Demi de mêlée",  "dist": 7.2, "vmax": 31.4, "sprints": 16, "hi_min": 13},
    {"nom": "Gibert",    "num": 10, "poste": "Ouvreur",         "dist": 7.5, "vmax": 30.2, "sprints": 14, "hi_min": 12},
    {"nom": "Le Garrec", "num": 15, "poste": "Arrière",          "dist": 8.3, "vmax": 32.1, "sprints": 17, "hi_min": 15},
    {"nom": "Imhoff",    "num": 11, "poste": "Ailier",           "dist": 7.9, "vmax": 33.8, "sprints": 16, "hi_min": 14},
    {"nom": "Berdeu",    "num": 14, "poste": "Ailier",           "dist": 7.6, "vmax": 32.9, "sprints": 15, "hi_min": 13},
]

PHASES = {
    "Jeu ouvert":  38,
    "Ruck":        19,
    "Mêlée":        9,
    "Touche":       6,
    "Temps mort":   8,
}

EVENTS_COUNT = {"Passes": 247, "Plaquages": 134, "Rucks": 89, "Coups de pied": 23, "Essais": 4}


# ══════════════════════════════════════════════════════════════════════════════
def draw_rugby_field(ax, alpha=0.15):
    """Dessine le terrain de rugby en arrière-plan."""
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 70)
    ax.set_facecolor("#2d5a1b")

    # Pelouse rayée
    for i in range(10):
        color = "#2d5a1b" if i % 2 == 0 else "#336b20"
        ax.add_patch(Rectangle((i * 10, 0), 10, 70, color=color, zorder=0))

    # Lignes blanches
    lw = 1.5
    c  = "white"
    for x in [0, 10, 22, 50, 78, 90, 100]:
        ax.axvline(x, color=c, lw=lw, alpha=0.8, zorder=1)
    ax.axhline(35, color=c, lw=lw * 0.8, ls="--", alpha=0.4, zorder=1)
    ax.add_patch(Rectangle((0, 0), 100, 70, fill=False, edgecolor=c, lw=2, zorder=2))

    # En-buts
    ax.add_patch(Rectangle((0, 0), 10, 70, fill=False, edgecolor=c, lw=lw, zorder=2))
    ax.add_patch(Rectangle((90, 0), 10, 70, fill=False, edgecolor=c, lw=lw, zorder=2))

    # Poteaux
    for x in [0, 100]:
        ax.plot(x, 35, marker="H", ms=8, color=GOLD, zorder=5)

    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def heatmap_data(poste, equipe):
    """Génère une heatmap réaliste selon le poste."""
    heat = np.zeros((70, 100))
    zones = {
        "Demi de mêlée":  [(50, 35, 12, 8)],
        "Ouvreur":         [(45, 35, 15, 10)],
        "Arrière":         [(20, 35, 15, 12), (50, 35, 8, 6)],
        "Ailier":          [(30, 10, 15, 8),  (30, 60, 15, 8), (70, 10, 10, 6)],
        "2ème ligne":      [(50, 35, 10, 6),  (55, 35, 10, 6)],
        "Flanker":         [(50, 30, 12, 8),  (50, 40, 12, 8)],
    }
    centers = zones.get(poste, [(50, 35, 12, 8)])
    if equipe == "B":
        centers = [(100 - cx, cy, sx, sy) for cx, cy, sx, sy in centers]
    for cx, cy, sx, sy in centers:
        xs = np.random.normal(cx, sx, 3000).clip(0, 99).astype(int)
        ys = np.random.normal(cy, sy, 3000).clip(0, 69).astype(int)
        for x, y in zip(xs, ys):
            heat[y, x] += 1
    # lissage
    from scipy.ndimage import gaussian_filter
    try:
        heat = gaussian_filter(heat, sigma=3)
    except Exception:
        pass
    return heat


def stat_box(ax, label, value, unit, color):
    """Dessine une boîte de statistique."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.05, 0.1), 0.9, 0.8,
                                boxstyle="round,pad=0.05",
                                facecolor=color, edgecolor="none", alpha=0.15))
    ax.text(0.5, 0.72, value, ha="center", va="center",
            fontsize=28, fontweight="bold", color=color)
    ax.text(0.5, 0.42, unit, ha="center", va="center",
            fontsize=9, color=GREY)
    ax.text(0.5, 0.2, label, ha="center", va="center",
            fontsize=8, fontweight="bold", color=NAVY)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — COUVERTURE
# ══════════════════════════════════════════════════════════════════════════════
def page_couverture(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=NAVY)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_facecolor(NAVY)

    # Bande dorée
    ax.add_patch(Rectangle((0, 0.72), 1, 0.006, color=GOLD, zorder=3))
    ax.add_patch(Rectangle((0, 0.15), 1, 0.006, color=GOLD, zorder=3))

    # Logo / titre
    ax.text(0.5, 0.88, "🏉  RUGBY AI", ha="center", va="center",
            fontsize=36, fontweight="bold", color=GOLD, zorder=4)
    ax.text(0.5, 0.79, "RAPPORT D'ANALYSE DE MATCH", ha="center", va="center",
            fontsize=14, color=WHITE, alpha=0.85, zorder=4)

    # Score
    ax.text(0.28, 0.53, MATCH["equipe_a"], ha="center", va="center",
            fontsize=30, fontweight="bold", color=WHITE, zorder=4)
    ax.text(0.5, 0.53, f"{MATCH['score_a']}  –  {MATCH['score_b']}", ha="center",
            va="center", fontsize=42, fontweight="bold", color=GOLD, zorder=4)
    ax.text(0.72, 0.53, MATCH["equipe_b"], ha="center", va="center",
            fontsize=30, fontweight="bold", color=WHITE, zorder=4)

    # Infos match
    infos = [
        MATCH["competition"],
        MATCH["date"],
        MATCH["stade"],
        f"Durée effective : {MATCH['duree']}",
    ]
    for i, info in enumerate(infos):
        ax.text(0.5, 0.40 - i * 0.055, info, ha="center", va="center",
                fontsize=12, color=WHITE, alpha=0.75, zorder=4)

    # Stats résumé rapide
    stats_q = [
        ("247", "Passes", BLUE_TEAM),
        ("134", "Plaquages", RED_TEAM),
        ("89",  "Rucks", GOLD),
        ("30",  "Joueurs trackés", GREEN_OK),
    ]
    for i, (val, lbl, col) in enumerate(stats_q):
        x = 0.15 + i * 0.23
        ax.add_patch(FancyBboxPatch((x - 0.085, 0.06), 0.17, 0.08,
                                    boxstyle="round,pad=0.01",
                                    facecolor=col, edgecolor="none", alpha=0.2, zorder=4))
        ax.text(x, 0.115, val, ha="center", va="center",
                fontsize=20, fontweight="bold", color=col, zorder=5)
        ax.text(x, 0.075, lbl, ha="center", va="center",
                fontsize=8, color=WHITE, alpha=0.7, zorder=5)

    ax.text(0.5, 0.02, "Généré automatiquement par Rugby AI  •  Confidentiel",
            ha="center", fontsize=8, color=WHITE, alpha=0.35)

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — STATS PHYSIQUES
# ══════════════════════════════════════════════════════════════════════════════
def page_stats_physiques(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=WHITE)
    fig.suptitle("Performances physiques — Joueurs sélectionnés",
                 fontsize=16, fontweight="bold", color=NAVY, y=0.97)

    gs = gridspec.GridSpec(2, 3, figure=fig, hspace=0.45, wspace=0.35,
                           left=0.08, right=0.97, top=0.90, bottom=0.08)

    all_j = JOUEURS_A[:6]
    noms  = [f"#{j['num']} {j['nom']}" for j in all_j]
    cols  = [BLUE_TEAM] * len(all_j)

    # Distance
    ax1 = fig.add_subplot(gs[0, 0])
    vals = [j["dist"] for j in all_j]
    bars = ax1.barh(noms, vals, color=cols, edgecolor="none", height=0.6)
    ax1.set_xlabel("km", fontsize=9, color=GREY)
    ax1.set_title("Distance parcourue", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax1.set_xlim(0, 11)
    for bar, v in zip(bars, vals):
        ax1.text(v + 0.1, bar.get_y() + bar.get_height() / 2,
                 f"{v:.1f}", va="center", fontsize=8, color=NAVY)
    ax1.axvline(7, color=GREY, ls="--", lw=0.8, alpha=0.5)
    ax1.text(7.05, -0.6, "moy. ligue", fontsize=7, color=GREY)
    ax1.tick_params(labelsize=8)
    ax1.spines[["top", "right"]].set_visible(False)

    # Vitesse max
    ax2 = fig.add_subplot(gs[0, 1])
    vals = [j["vmax"] for j in all_j]
    bars = ax2.barh(noms, vals, color=[GOLD] * len(all_j), edgecolor="none", height=0.6)
    ax2.set_xlabel("km/h", fontsize=9, color=GREY)
    ax2.set_title("Vitesse maximale", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax2.set_xlim(0, 40)
    for bar, v in zip(bars, vals):
        ax2.text(v + 0.3, bar.get_y() + bar.get_height() / 2,
                 f"{v:.1f}", va="center", fontsize=8, color=NAVY)
    ax2.tick_params(labelsize=8)
    ax2.spines[["top", "right"]].set_visible(False)

    # Sprints
    ax3 = fig.add_subplot(gs[0, 2])
    vals = [j["sprints"] for j in all_j]
    bars = ax3.barh(noms, vals, color=[GREEN_OK] * len(all_j), edgecolor="none", height=0.6)
    ax3.set_xlabel("nb sprints", fontsize=9, color=GREY)
    ax3.set_title("Sprints (> 25 km/h)", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax3.set_xlim(0, 28)
    for bar, v in zip(bars, vals):
        ax3.text(v + 0.2, bar.get_y() + bar.get_height() / 2,
                 str(v), va="center", fontsize=8, color=NAVY)
    ax3.tick_params(labelsize=8)
    ax3.spines[["top", "right"]].set_visible(False)

    # Comparaison équipes — distance totale
    ax4 = fig.add_subplot(gs[1, 0])
    teams   = [MATCH["equipe_a"], MATCH["equipe_b"]]
    totals  = [sum(j["dist"] for j in JOUEURS_A), sum(j["dist"] for j in JOUEURS_B)]
    barsc   = ax4.bar(teams, totals, color=[BLUE_TEAM, RED_TEAM], width=0.5, edgecolor="none")
    ax4.set_title("Distance totale équipe (km)", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax4.set_ylim(0, max(totals) * 1.2)
    for bar, v in zip(barsc, totals):
        ax4.text(bar.get_x() + bar.get_width() / 2, v + 0.5,
                 f"{v:.1f} km", ha="center", fontsize=10, fontweight="bold", color=NAVY)
    ax4.tick_params(labelsize=9)
    ax4.spines[["top", "right"]].set_visible(False)

    # Comparaison — sprints
    ax5 = fig.add_subplot(gs[1, 1])
    sp_a = sum(j["sprints"] for j in JOUEURS_A)
    sp_b = sum(j["sprints"] for j in JOUEURS_B)
    barsc = ax5.bar(teams, [sp_a, sp_b], color=[BLUE_TEAM, RED_TEAM], width=0.5, edgecolor="none")
    ax5.set_title("Sprints totaux équipe", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax5.set_ylim(0, max(sp_a, sp_b) * 1.2)
    for bar, v in zip(barsc, [sp_a, sp_b]):
        ax5.text(bar.get_x() + bar.get_width() / 2, v + 0.5,
                 str(v), ha="center", fontsize=10, fontweight="bold", color=NAVY)
    ax5.tick_params(labelsize=9)
    ax5.spines[["top", "right"]].set_visible(False)

    # Highlight joueur du match
    ax6 = fig.add_subplot(gs[1, 2])
    ax6.axis("off")
    ax6.set_xlim(0, 1)
    ax6.set_ylim(0, 1)
    best = max(JOUEURS_A, key=lambda j: j["dist"])
    ax6.add_patch(FancyBboxPatch((0.05, 0.05), 0.9, 0.9,
                                  boxstyle="round,pad=0.04",
                                  facecolor=GOLD, edgecolor="none", alpha=0.15))
    ax6.text(0.5, 0.88, "⭐  Joueur du match", ha="center", fontsize=11,
             fontweight="bold", color=NAVY)
    ax6.text(0.5, 0.70, f"#{best['num']} {best['nom']}", ha="center",
             fontsize=20, fontweight="bold", color=NAVY)
    ax6.text(0.5, 0.56, best["poste"], ha="center", fontsize=10, color=GREY)
    ax6.text(0.5, 0.40, f"{best['dist']} km parcourus", ha="center",
             fontsize=13, color=BLUE_TEAM, fontweight="bold")
    ax6.text(0.5, 0.27, f"{best['vmax']} km/h max", ha="center",
             fontsize=12, color=GREEN_OK, fontweight="bold")
    ax6.text(0.5, 0.14, f"{best['sprints']} sprints", ha="center",
             fontsize=12, color=RED_TEAM, fontweight="bold")

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — HEATMAPS
# ══════════════════════════════════════════════════════════════════════════════
def page_heatmaps(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=WHITE)
    fig.suptitle(f"Heatmaps de présence — {MATCH['equipe_a']}",
                 fontsize=16, fontweight="bold", color=NAVY, y=0.98)

    cmap = LinearSegmentedColormap.from_list(
        "rugby", ["#00000000", "#FFD70088", "#FF4500CC", "#8B0000FF"])

    joueurs_show = JOUEURS_A[:6]
    for idx, j in enumerate(joueurs_show):
        row, col = divmod(idx, 3)
        ax = fig.add_axes([0.03 + col * 0.325, 0.52 - row * 0.46, 0.30, 0.40])
        draw_rugby_field(ax)
        heat = heatmap_data(j["poste"], "A")
        ax.imshow(heat, extent=[0, 100, 0, 70], origin="lower",
                  cmap=cmap, alpha=0.85, aspect="auto", zorder=3)
        ax.set_title(f"#{j['num']} {j['nom']}\n{j['poste']}",
                     fontsize=9, fontweight="bold", color=NAVY, pad=4)
        # Stats dans le coin
        ax.text(2, 66, f"{j['dist']} km  |  {j['vmax']} km/h  |  {j['sprints']} sprints",
                fontsize=6.5, color=WHITE, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.2", facecolor=NAVY, alpha=0.7), zorder=6)

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — PHASES DE JEU + TIMELINE
# ══════════════════════════════════════════════════════════════════════════════
def page_phases(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=WHITE)
    fig.suptitle("Analyse des phases de jeu", fontsize=16, fontweight="bold",
                 color=NAVY, y=0.97)

    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.45, wspace=0.3,
                           left=0.07, right=0.97, top=0.90, bottom=0.08)

    # Camembert phases
    ax1 = fig.add_subplot(gs[0, 0])
    colors_p = [BLUE_TEAM, GREEN_OK, GOLD, "#9B59B6", GREY]
    labels    = list(PHASES.keys())
    vals      = list(PHASES.values())
    wedges, texts, autotexts = ax1.pie(
        vals, labels=labels, autopct="%1.0f%%",
        colors=colors_p, startangle=90,
        pctdistance=0.78, textprops={"fontsize": 9})
    for at in autotexts:
        at.set_fontweight("bold")
        at.set_color(WHITE)
    ax1.set_title("Répartition du temps de jeu", fontsize=11, fontweight="bold",
                  color=NAVY, pad=10)

    # Timeline horizontale
    ax2 = fig.add_subplot(gs[0, 1])
    phases_seq = []
    t = 0
    phase_names = list(PHASES.keys())
    phase_cols  = dict(zip(phase_names, colors_p))
    while t < 80:
        phase = np.random.choice(phase_names, p=[0.38, 0.23, 0.12, 0.09, 0.18])
        dur   = np.random.exponential(2.5)
        dur   = max(0.3, min(dur, 8))
        phases_seq.append((phase, t, dur))
        t += dur
    for phase, start, dur in phases_seq:
        ax2.barh(0, dur, left=start, height=0.6, color=phase_cols[phase], edgecolor="none")
    ax2.set_xlim(0, 80)
    ax2.set_ylim(-0.5, 0.5)
    ax2.set_xlabel("Minutes", fontsize=9, color=GREY)
    ax2.set_title("Timeline des phases (80 minutes)", fontsize=11, fontweight="bold",
                  color=NAVY, pad=8)
    ax2.set_yticks([])
    ax2.spines[["top", "right", "left"]].set_visible(False)
    # Légende
    handles = [mpatches.Patch(color=phase_cols[p], label=p) for p in phase_names]
    ax2.legend(handles=handles, loc="upper right", fontsize=7, framealpha=0.8,
               ncol=2, borderpad=0.4)
    # Mi-temps
    ax2.axvline(40, color=NAVY, ls="--", lw=1.5, alpha=0.6)
    ax2.text(40.5, 0.38, "Mi-temps", fontsize=7, color=NAVY, alpha=0.7)

    # Événements par type
    ax3 = fig.add_subplot(gs[1, 0])
    ev_names = list(EVENTS_COUNT.keys())
    ev_vals  = list(EVENTS_COUNT.values())
    ev_cols  = [BLUE_TEAM, RED_TEAM, GREEN_OK, GOLD, "#9B59B6"]
    bars = ax3.bar(ev_names, ev_vals, color=ev_cols, edgecolor="none", width=0.6)
    ax3.set_title("Événements détectés", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    ax3.set_ylim(0, max(ev_vals) * 1.25)
    for bar, v in zip(bars, ev_vals):
        ax3.text(bar.get_x() + bar.get_width() / 2, v + 2,
                 str(v), ha="center", fontsize=10, fontweight="bold", color=NAVY)
    ax3.tick_params(labelsize=9)
    ax3.spines[["top", "right"]].set_visible(False)

    # Possession ballon
    ax4 = fig.add_subplot(gs[1, 1])
    pos_a, pos_b = 58, 42
    ax4.barh([MATCH["equipe_b"], MATCH["equipe_a"]], [pos_b, pos_a],
             color=[RED_TEAM, BLUE_TEAM], edgecolor="none", height=0.5)
    ax4.set_xlim(0, 100)
    ax4.set_xlabel("Possession (%)", fontsize=9, color=GREY)
    ax4.set_title("Possession du ballon", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    for val, y in [(pos_a, MATCH["equipe_a"]), (pos_b, MATCH["equipe_b"])]:
        ax4.text(val / 2, y, f"{val}%", ha="center", va="center",
                 fontsize=14, fontweight="bold", color=WHITE)
    ax4.axvline(50, color=GREY, ls="--", lw=1, alpha=0.5)
    ax4.tick_params(labelsize=9)
    ax4.spines[["top", "right"]].set_visible(False)

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — FATIGUE
# ══════════════════════════════════════════════════════════════════════════════
def page_fatigue(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=WHITE)
    fig.suptitle("Analyse de la fatigue — Évolution de la vitesse sur 80 minutes",
                 fontsize=15, fontweight="bold", color=NAVY, y=0.97)

    gs = gridspec.GridSpec(2, 3, figure=fig, hspace=0.5, wspace=0.35,
                           left=0.07, right=0.97, top=0.89, bottom=0.08)

    joueurs_show = JOUEURS_A[:5]
    palette = [BLUE_TEAM, GOLD, GREEN_OK, RED_TEAM, "#9B59B6"]

    # Individuel
    for idx, j in enumerate(joueurs_show[:5]):
        row, col = divmod(idx, 3)
        ax = fig.add_subplot(gs[row, col])
        t  = np.linspace(0, 80, 160)
        # Vitesse qui baisse en 2ème mi-temps avec bruit
        base  = j["dist"] / 80 * 60
        trend = base * (1 - 0.0035 * t + np.random.normal(0, 0.001, len(t)))
        noise = np.random.normal(0, base * 0.12, len(t))
        speed = np.clip(trend + noise, 0, None)
        # lissage
        from numpy import convolve, ones
        win = 12
        speed_smooth = convolve(speed, ones(win) / win, mode="same")

        ax.fill_between(t, speed_smooth, alpha=0.15, color=palette[idx])
        ax.plot(t, speed_smooth, color=palette[idx], lw=2)
        ax.axvline(40, color=GREY, ls="--", lw=1, alpha=0.6)

        # Annotation baisse
        m1 = speed_smooth[:80].mean()
        m2 = speed_smooth[80:].mean()
        drop = (m1 - m2) / m1 * 100
        ax.text(42, speed_smooth.max() * 0.92, f"-{drop:.0f}% en 2ème mi-temps",
                fontsize=7, color=RED_TEAM, fontweight="bold")

        ax.set_title(f"#{j['num']} {j['nom']}", fontsize=10, fontweight="bold",
                     color=NAVY, pad=5)
        ax.set_xlabel("Minutes", fontsize=8, color=GREY)
        ax.set_ylabel("km/h moy.", fontsize=8, color=GREY)
        ax.tick_params(labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlim(0, 80)

    # Synthèse comparative
    ax_comp = fig.add_subplot(gs[1, 2])
    for idx, j in enumerate(joueurs_show):
        t  = np.linspace(0, 80, 160)
        base  = j["dist"] / 80 * 60
        trend = base * (1 - 0.0035 * t)
        noise = np.random.normal(0, base * 0.08, len(t))
        speed = np.clip(trend + noise, 0, None)
        from numpy import convolve, ones
        win = 15
        speed_smooth = convolve(speed, ones(win) / win, mode="same")
        ax_comp.plot(t, speed_smooth, color=palette[idx], lw=1.5, alpha=0.85,
                     label=f"#{j['num']} {j['nom']}")

    ax_comp.axvline(40, color=GREY, ls="--", lw=1, alpha=0.6)
    ax_comp.set_title("Comparaison équipe", fontsize=10, fontweight="bold",
                      color=NAVY, pad=5)
    ax_comp.set_xlabel("Minutes", fontsize=8, color=GREY)
    ax_comp.set_ylabel("km/h moy.", fontsize=8, color=GREY)
    ax_comp.legend(fontsize=6.5, loc="upper right", framealpha=0.8)
    ax_comp.tick_params(labelsize=7)
    ax_comp.spines[["top", "right"]].set_visible(False)
    ax_comp.set_xlim(0, 80)

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — PATTERNS TACTIQUES
# ══════════════════════════════════════════════════════════════════════════════
def page_tactique(pdf):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor=WHITE)
    fig.suptitle(f"Patterns tactiques — Top 3 schémas d'attaque de {MATCH['equipe_a']}",
                 fontsize=15, fontweight="bold", color=NAVY, y=0.97)

    patterns = [
        {"nom": "Débordement côté droit", "freq": 34, "succes": 68,
         "desc": "Après un ruck à 40m, déplacement rapide vers la droite\npour créer un décalage sur l'ailier",
         "pos_ball": (55, 35), "arrows": [((55,35),(60,20)), ((60,20),(70,15)), ((70,15),(82,10))]},
        {"nom": "Pénétration axe central",  "freq": 28, "succes": 54,
         "desc": "Rentrée du demi de mêlée sur l'axe central\navec soutien des flankers",
         "pos_ball": (52, 35), "arrows": [((52,35),(57,35)), ((57,35),(63,38)), ((63,38),(70,35))]},
        {"nom": "Jeu au large gauche",       "freq": 22, "succes": 72,
         "desc": "Fixation des défenseurs au ruck puis longue passe\nvers l'ailier gauche en espace",
         "pos_ball": (54, 35), "arrows": [((54,35),(57,55)), ((57,55),(65,62)), ((65,62),(75,65))]},
    ]

    for idx, p in enumerate(patterns):
        ax = fig.add_axes([0.03 + idx * 0.325, 0.38, 0.30, 0.52])
        draw_rugby_field(ax)

        # Trajectoire du ballon
        for (x1, y1), (x2, y2) in p["arrows"]:
            ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                        arrowprops=dict(arrowstyle="-|>", color=GOLD,
                                       lw=2.5, mutation_scale=15), zorder=6)

        # Joueurs
        positions_atk = [(p["pos_ball"][0] - 2, p["pos_ball"][1]),
                         (p["pos_ball"][0] + 3, p["pos_ball"][1] + 8),
                         (p["pos_ball"][0] + 3, p["pos_ball"][1] - 8),
                         (p["pos_ball"][0] + 8, p["pos_ball"][1] + 15),
                         (p["pos_ball"][0] + 8, p["pos_ball"][1] - 15)]
        positions_def = [(p["pos_ball"][0] + 10, p["pos_ball"][1] + i * 8 - 16) for i in range(5)]

        for x, y in positions_atk:
            ax.plot(x, y, "o", ms=10, color=BLUE_TEAM, zorder=7,
                    markeredgecolor=WHITE, markeredgewidth=1)
        for x, y in positions_def:
            ax.plot(x, y, "s", ms=9, color=RED_TEAM, zorder=7,
                    markeredgecolor=WHITE, markeredgewidth=1)

        # Ballon
        ax.plot(*p["pos_ball"], "*", ms=14, color=GOLD, zorder=8)

        ax.set_title(f"{idx + 1}. {p['nom']}", fontsize=9.5, fontweight="bold",
                     color=NAVY, pad=6)

        # Stats sous le terrain
        ax_stats = fig.add_axes([0.03 + idx * 0.325, 0.22, 0.30, 0.14])
        ax_stats.axis("off")
        ax_stats.set_xlim(0, 1)
        ax_stats.set_ylim(0, 1)
        ax_stats.add_patch(FancyBboxPatch((0, 0), 1, 1,
                                          boxstyle="round,pad=0.02",
                                          facecolor=LIGHT, edgecolor=GREY, lw=0.5))
        ax_stats.text(0.5, 0.82, p["desc"], ha="center", va="center",
                      fontsize=7.5, color=NAVY, style="italic", multialignment="center")
        ax_stats.text(0.25, 0.28, f"Fréquence : {p['freq']}×", ha="center",
                      fontsize=8, fontweight="bold", color=BLUE_TEAM)
        ax_stats.text(0.75, 0.28, f"Taux de succès : {p['succes']}%", ha="center",
                      fontsize=8, fontweight="bold",
                      color=GREEN_OK if p["succes"] >= 60 else RED_TEAM)

    # Légende en bas
    ax_leg = fig.add_axes([0.03, 0.04, 0.94, 0.12])
    ax_leg.axis("off")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.add_patch(FancyBboxPatch((0, 0), 1, 1,
                                    boxstyle="round,pad=0.02",
                                    facecolor=LIGHT, edgecolor=GREY, lw=0.5))
    ax_leg.plot(0.05, 0.5, "o", ms=10, color=BLUE_TEAM, markeredgecolor=WHITE,
                markeredgewidth=1, transform=ax_leg.transData)
    ax_leg.text(0.08, 0.5, f"Attaquants ({MATCH['equipe_a']})", va="center", fontsize=9)
    ax_leg.plot(0.32, 0.5, "s", ms=9, color=RED_TEAM, markeredgecolor=WHITE,
                markeredgewidth=1, transform=ax_leg.transData)
    ax_leg.text(0.35, 0.5, f"Défenseurs ({MATCH['equipe_b']})", va="center", fontsize=9)
    ax_leg.plot(0.6, 0.5, "*", ms=13, color=GOLD, transform=ax_leg.transData)
    ax_leg.text(0.63, 0.5, "Ballon", va="center", fontsize=9)
    ax_leg.annotate("", xy=(0.88, 0.5), xytext=(0.82, 0.5),
                    arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=2, mutation_scale=12))
    ax_leg.text(0.89, 0.5, "Trajectoire", va="center", fontsize=9)

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


# ══════════════════════════════════════════════════════════════════════════════
# GÉNÉRATION
# ══════════════════════════════════════════════════════════════════════════════
output = r"C:\Users\Antoine\Downloads\rapport_toulouse_racing_2024.pdf"

print("Génération du rapport Rugby AI...")
with PdfPages(output) as pdf:
    print("  [1/6] Couverture...")
    page_couverture(pdf)
    print("  [2/6] Stats physiques...")
    page_stats_physiques(pdf)
    print("  [3/6] Heatmaps...")
    page_heatmaps(pdf)
    print("  [4/6] Phases de jeu...")
    page_phases(pdf)
    print("  [5/6] Analyse fatigue...")
    page_fatigue(pdf)
    print("  [6/6] Patterns tactiques...")
    page_tactique(pdf)
    d = pdf.infodict()
    d["Title"]   = f"Rugby AI — {MATCH['equipe_a']} vs {MATCH['equipe_b']}"
    d["Author"]  = "Rugby AI"
    d["Subject"] = "Rapport d'analyse de match"

print(f"\nRapport genere : {output}")
