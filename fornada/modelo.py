"""Previsão com a média de dois modelos: árvores de decisão (LightGBM) e rede neural. Roda só com numpy, sem placa de vídeo."""
from __future__ import annotations

from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

LOG = 4.0      # entradas que passam deste valor no treino entram em escala logarítmica


def preparar(x: np.ndarray, dow: np.ndarray, n: dict) -> np.ndarray:
    """Deixa as entradas no formato da rede: escala padrão, aviso de dado ausente e dia da semana em sete colunas."""
    a = x.astype("float32").copy()
    lg = n["log"].astype(bool)
    a[:, lg] = np.sign(a[:, lg]) * np.log1p(np.abs(a[:, lg]))
    b = np.clip((a - n["mu"]) / n["dp"], -5, 5)
    nan = np.isnan(b)
    return np.concatenate([np.nan_to_num(b), nan[:, n["falta"].astype(bool)], np.eye(7)[dow.astype(int)]], 1).astype("float32")


def _norma(z: np.ndarray, g: np.ndarray, b: np.ndarray) -> np.ndarray:
    m = z.mean(1, keepdims=True)
    return (z - m) / np.sqrt(((z - m) ** 2).mean(1, keepdims=True) + 1e-5) * g + b


def _gelu(z: np.ndarray) -> np.ndarray:
    from math import sqrt
    # aproximação da função erro (Abramowitz e Stegun, 7.1.26), com erro menor que 2e-7
    u = np.abs(z) / sqrt(2)
    k = 1 / (1 + 0.3275911 * u)
    e = 1 - (((((1.061405429 * k - 1.453152027) * k) + 1.421413741) * k - 0.284496736) * k + 0.254829592) * k * np.exp(-u * u)
    return z * 0.5 * (1 + np.sign(z) * e)


def rede(b: np.ndarray, w: dict, blocos: int) -> np.ndarray:
    """Passagem pela rede: devolve os quantis da venda dividida pela escala."""
    z = b @ w["e.weight"].T + w["e.bias"]
    for i in range(blocos):
        p = f"b.{i}.n."
        h = _norma(z, w[p + "0.weight"], w[p + "0.bias"])
        z = z + _gelu(h @ w[p + "1.weight"].T + w[p + "1.bias"]) @ w[p + "4.weight"].T + w[p + "4.bias"]
    o = z @ w["o.weight"].T + w["o.bias"]
    return o[:, :1] - 1 + np.concatenate([np.zeros_like(o[:, :1]), np.cumsum(np.logaddexp(0, o[:, 1:]), 1)], 1)


class Modelo:
    def __init__(self, pasta: Path):
        self.arvores = lgb.Booster(model_str=(pasta / "arvores.txt").read_text(encoding="utf-8"))
        z = np.load(pasta / "rede.npz", allow_pickle=False)
        self.n = {k[2:]: z[k] for k in z.files if k.startswith("n.")}
        self.redes = [{k.split(".", 1)[1]: z[k] for k in z.files if k.startswith(f"r{s}.")} for s in range(int(z["sementes"]))]
        self.blocos, self.quantis, self.cols = int(z["blocos"]), z["quantis"], [str(c) for c in z["colunas"]]
        self.ajuste = z["ajuste"] if "ajuste" in z.files else np.ones(len(self.quantis))

    def prever(self, x: pd.DataFrame) -> np.ndarray:
        """Quantis da venda, em unidades: uma linha por linha de x."""
        a = x[self.cols].to_numpy("float32")
        b = preparar(a, x["dow"].to_numpy(), self.n)
        q = np.mean([rede(b, w, self.blocos) for w in self.redes], 0).clip(0)
        return juntar(self.arvores.predict(x[self.cols], num_threads=1), q, self.quantis, self.ajuste) * x["escala"].to_numpy()[:, None]


def juntar(arv: np.ndarray, q: np.ndarray, quantis: np.ndarray, ajuste: np.ndarray) -> np.ndarray:
    """A mediana é a média dos dois modelos; a rede dá a forma da distribuição, ajustada com dados de validação."""
    m = q[:, [int(np.argmin(np.abs(np.asarray(quantis) - 0.5)))]].clip(0.02)
    med = (arv.clip(0)[:, None] + m) / 2
    return np.maximum.accumulate((med * (1 + (q / m - 1) * ajuste)).clip(0), 1)
