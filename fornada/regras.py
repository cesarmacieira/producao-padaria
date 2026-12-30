"""Regras simples que uma loja pode seguir sem modelo. Servem de comparação."""
from __future__ import annotations

import numpy as np
import pandas as pd


def previsao(x: pd.DataFrame) -> dict[str, np.ndarray]:
    e = x.escala.to_numpy()
    m4 = x.sem_m4.fillna(1).to_numpy()
    return {"semana_passada": x.sem_1.fillna(x.sem_m4).fillna(1).to_numpy() * e, "media4": m4 * e, "media4_ritmo": x.regra.to_numpy() * e}


def desvio(x: pd.DataFrame) -> np.ndarray:
    return (x.sem_dp.fillna(x.dp28).fillna(0.3) * x.escala).to_numpy()
