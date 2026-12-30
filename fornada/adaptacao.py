"""Ajuste do modelo geral à loja: árvores pequenas aprendem, na hora, o que o modelo geral erra naquela loja.

O ajuste só é usado na medida em que ajudou nas últimas oito semanas da própria loja.
"""
from __future__ import annotations

from dataclasses import dataclass

import lightgbm as lgb
import numpy as np
import pandas as pd

LINHAS_MIN, PROVA_DIAS, PESOS = 200, 56, (0.0, 0.25, 0.5, 0.75, 1.0)
PARAMETROS = dict(objective="l1", n_estimators=300, learning_rate=0.03, num_leaves=4, min_child_samples=30, subsample=0.8, subsample_freq=1, colsample_bytree=0.4, reg_lambda=10, n_jobs=2, verbose=-1, random_state=1, boost_from_average=False)


@dataclass
class Ajuste:
    peso: float = 0.0
    arvores: lgb.LGBMRegressor | None = None

    def aplicar(self, x: pd.DataFrame, q: np.ndarray, cols: list[str], meio: int) -> np.ndarray:
        """Desloca a previsão central e leva a faixa junto, na mesma proporção."""
        if not self.peso or not len(x):
            return q
        e = x.escala.to_numpy()
        m = np.maximum(q[:, meio] / e, 0.02)
        novo = np.maximum(m + self.peso * self.arvores.predict(x[cols]), 0.02)
        return q * (novo / m)[:, None]


def _treinar(x, p, cols):
    e = x.escala.to_numpy()
    return lgb.LGBMRegressor(**PARAMETROS).fit(x[cols], x.y.to_numpy() / e, init_score=p / e)


def ajustar(x: pd.DataFrame, p: np.ndarray, cols: list[str]) -> Ajuste:
    """x: dias passados da loja, com a venda em y e o dia em t; p: previsão central do modelo geral para eles."""
    prova = (x.t > x.t.max() - PROVA_DIAS).to_numpy()
    if (~prova).sum() < LINHAS_MIN or not prova.any():
        return Ajuste()
    a = _treinar(x[~prova], p[~prova], cols)
    y, e = x.y.to_numpy()[prova], x.escala.to_numpy()[prova]
    d = a.predict(x.loc[prova, cols]) * e
    # o ajuste completo precisa ganhar pelo menos 3%; com menos que isso, fica o modelo geral ou um ajuste parcial
    erro = [np.abs(y - np.maximum(p[prova] + w * d, 0)).sum() * (1 + 0.03 * w) for w in PESOS]
    peso = PESOS[int(np.argmin(erro))]
    return Ajuste(peso, _treinar(x, p, cols)) if peso else Ajuste()
