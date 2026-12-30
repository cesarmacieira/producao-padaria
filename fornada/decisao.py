"""Da distribuição da venda para a quantidade a produzir, com a sobra e a falta esperadas."""
from __future__ import annotations

import numpy as np

_P = np.linspace(0.005, 0.995, 100)


def amostras(q: np.ndarray, quantis: np.ndarray) -> np.ndarray:
    """100 valores igualmente prováveis da venda de cada linha, por interpolação entre os quantis previstos."""
    p = np.concatenate([[0.0], quantis, [1.0]])
    ini = np.maximum(q[:, :1] - (q[:, 1:2] - q[:, :1]), 0)
    fim = q[:, -1:] + (q[:, -1:] - q[:, -2:-1])
    v = np.concatenate([ini, q, fim], 1)
    j = np.clip(np.searchsorted(p, _P, side="right") - 1, 0, len(p) - 2)
    a = (_P - p[j]) / (p[j + 1] - p[j])
    return v[:, j] * (1 - a) + v[:, j + 1] * a


def nivel_economico(preco: np.ndarray, custo: np.ndarray, salva: np.ndarray | float = 0.0) -> np.ndarray:
    """Parte dos dias em que a produção deve bastar: o que se ganha por venda dividido pelo que se ganha mais o que se perde na sobra."""
    ganho, perda = np.maximum(preco - custo, 0), np.maximum(custo - salva, 1e-9)
    return np.clip(ganho / (ganho + perda), 0.05, 0.975)


def produzir(q: np.ndarray, quantis: np.ndarray, nivel: np.ndarray | float, lote: np.ndarray | float = 1) -> np.ndarray:
    """Menor quantidade, em lotes inteiros, que atende a demanda do dia com a chance pedida."""
    s = amostras(q, quantis)
    n = np.broadcast_to(np.asarray(nivel, float), len(q))
    alvo = np.array([np.interp(a, _P, l) for a, l in zip(n, s)]) if len(q) else np.zeros(0)
    lote = np.broadcast_to(np.asarray(lote, float), len(q))
    # meia unidade não se assa: arredonda para o lote mais próximo, para não somar sobra em todo item
    return np.maximum(np.round(alvo / lote), 1) * lote


def esperado(q: np.ndarray, quantis: np.ndarray, prod: np.ndarray) -> dict[str, np.ndarray]:
    """Venda, sobra e falta esperadas e chance de acabar, para uma quantidade produzida."""
    s = amostras(q, quantis)
    p = np.asarray(prod, float)[:, None]
    return dict(procura=s.mean(1), sobra=np.maximum(p - s, 0).mean(1), falta=np.maximum(s - p, 0).mean(1), acaba=(s > p).mean(1))
