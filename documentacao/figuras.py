"""Figuras do relatório técnico, salvas em documentacao/figuras. A página do aplicativo usa os mesmos arquivos."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from documentacao.conteudo import BASES, FIGURAS, SECOES, av

VERDE, TRIGO, VINHO, TINTA = "#1f7f5f", "#c77f0a", "#b23a5e", "#1d2a24"
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e6e6",
                     "axes.axisbelow": True, "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA, "legend.frameon": False})


def salvar(fig, nome: str) -> None:
    fig.savefig(FIGURAS / nome, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fluxo() -> None:
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    ax.set(xlim=(0, 9), ylim=(0, 5.6)); ax.axis("off")
    C = {"a": (0, 4.3, "Vendas da loja", "por item e dia, com a\nhora em que acabou", TRIGO), "b": (3.15, 4.3, "Correção da falta", "estima a procura dos\ndias em que acabou", VERDE), "c": (6.3, 4.3, "Entradas", "semanas, ritmo, loja,\nfestas e ano anterior", VERDE),
         "d": (6.3, 2.2, "Modelo geral", "árvores e rede neural,\ntreinadas em 3 bases", VERDE), "e": (3.15, 2.2, "Ajuste à loja", "só se reduziu o erro\nem 8 semanas", VERDE), "f": (0, 2.2, "Distribuição", "procura provável e\nchance de cada valor", VERDE),
         "g": (0, 0.1, "Quantidade", "pela chance de bastar\nou pelo lucro", TRIGO), "h": (3.15, 0.1, "Ficha de produção", "sobra e falta esperadas\nde cada item", TRIGO)}
    for x, y, t, l, cor in C.values():
        ax.add_patch(FancyBboxPatch((x, y), 2.7, 1.2, boxstyle="square,pad=0", fc="white", ec=cor, lw=1.4))
        ax.text(x + 1.35, y + 1.04, t, ha="center", va="top", weight="bold", fontsize=8.5)
        ax.text(x + 1.35, y + 0.75, l, ha="center", va="top", fontsize=7.8, linespacing=1.3)
    for a, b in [((2.7, 4.9), (3.15, 4.9)), ((5.85, 4.9), (6.3, 4.9)), ((7.65, 4.3), (7.65, 3.4)), ((6.3, 2.8), (5.85, 2.8)), ((3.15, 2.8), (2.7, 2.8)), ((1.35, 2.2), (1.35, 1.3)), ((2.7, 0.7), (3.15, 0.7))]:
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, color="#555555", lw=1.1, shrinkA=1, shrinkB=1))
    salvar(fig, "fluxo.png")


def meses() -> None:
    fig, axs = plt.subplots(1, 3, figsize=(6.5, 2.7), sharey=True)
    for ax, (k, nome) in zip(axs, BASES.items()):
        m = av[k]["por_mes"]
        x = np.arange(len(m))
        ax.plot(x, [v["regra"] for v in m.values()], color=TRIGO, lw=1.8, marker="s", ms=4, label="Melhor regra simples")
        ax.plot(x, [v["modelo"] for v in m.values()], color=VERDE, lw=1.8, marker="o", ms=4, label="Modelo")
        ax.set_xticks(x[::2], [f"{t[5:7]}/{t[2:4]}" for t in list(m)[::2]], fontsize=7.5)
        ax.set_title(nome, fontsize=9)
        ax.tick_params(length=0)
    axs[0].set(ylim=(0, None), ylabel="erro (%)")
    fig.legend(*axs[0].get_legend_handles_labels(), ncols=2, loc="lower center", bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    salvar(fig, "meses.png")


def troca() -> None:
    fig, axs = plt.subplots(1, 3, figsize=(6.5, 2.7), sharey=True)
    for ax, (k, nome) in zip(axs, BASES.items()):
        for r, cor, est, rot in ((av[k]["decisao"]["5"]["melhor_regra"], TRIGO, "--", "Melhor regra simples"), ("modelo", VERDE, "-", "Modelo")):
            c = np.array(av[k]["curva"][r])
            ax.plot(c[:, 1], c[:, 0], color=cor, lw=1.9, ls=est, label=rot)
        ax.set(xlim=(0, 15), ylim=(0, 60), xlabel="falta (% da procura)")
        ax.set_title(nome, fontsize=9)
        ax.tick_params(length=0)
    axs[0].set_ylabel("sobra (% da procura)")
    fig.legend(*axs[0].get_legend_handles_labels(), ncols=2, loc="lower center", bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    salvar(fig, "troca.png")


def gerar() -> None:
    FIGURAS.mkdir(exist_ok=True)
    fluxo()
    meses()
    troca()
    usadas = {b[3] for _, blocos in SECOES for b in blocos if b[0] == "figura"}
    assert usadas == {f.name for f in FIGURAS.glob("*.png")}, "figuras do texto e da pasta não batem"
