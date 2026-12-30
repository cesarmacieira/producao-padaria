"""ETAPA 3b - Treina o modelo: árvores de decisão na CPU e rede neural na placa de vídeo (se houver).

Uso: python 03_treinar.py [validacao|teste|app] [grupo]
  validacao  aprende antes do período de validação
  teste      aprende até o fim da validação
  app        aprende com toda a base, menos a loja real usada como exemplo no aplicativo
grupo (opcional): deixa lojas de fora do treino, para medir o erro em lojas nunca vistas (0 a 6)
"""
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from config import LOJA_EXEMPLO, MODELOS, PERIODOS, PROC, QUANTIS
from fornada.atributos import colunas
from fornada.modelo import LOG, preparar

BLOCOS, LARGURA, SEMENTES, EPOCAS, LOTE = 3, 128, 5, 20, 1024


def grupos(x: pd.DataFrame) -> pd.Series:
    """0 a 4: lojas da rede alemã, sorteadas; 5: padaria francesa; 6: restaurante."""
    L = np.array(sorted(x[x.base == "rede"].loja_id.unique()))
    L = L[np.random.default_rng(0).permutation(len(L))]
    g = {int(l): i % 5 for i, l in enumerate(L)}
    return pd.Series(np.where(x.base == "rede", x.loja_id.map(g), np.where(x.base == "francesa", 5, 6)), x.index).astype(int)


def corte(x: pd.DataFrame, i: int) -> pd.Series:
    return x.base.map(lambda b: PERIODOS[b][i]).astype("datetime64[ns]")


class Bloco(nn.Module):
    def __init__(self, h, p):
        super().__init__()
        self.n = nn.Sequential(nn.LayerNorm(h), nn.Linear(h, 2 * h), nn.GELU(), nn.Dropout(p), nn.Linear(2 * h, h), nn.Dropout(p))

    def forward(self, z):
        return z + self.n(z)


class Rede(nn.Module):
    def __init__(self, k):
        super().__init__()
        self.e, self.b, self.o = nn.Linear(k, LARGURA), nn.Sequential(*[Bloco(LARGURA, 0.2) for _ in range(BLOCOS)]), nn.Linear(LARGURA, len(QUANTIS))

    def forward(self, b):
        o = self.o(self.b(self.e(b)))
        return o[:, :1] - 1 + torch.cat([torch.zeros_like(o[:, :1]), nn.functional.softplus(o[:, 1:]).cumsum(1)], 1)


def treinar_rede(B, y, w, semente: int, dev: str) -> dict:
    torch.manual_seed(semente)
    B, y, w, Q = (torch.tensor(np.asarray(a, "float32"), device=dev) for a in (B, y, w, QUANTIS))
    m = Rede(B.shape[1]).to(dev)
    o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=0.02)
    n = len(B) // LOTE
    s = torch.optim.lr_scheduler.OneCycleLR(o, 2e-3, EPOCAS * n)
    for _ in range(EPOCAS):
        ordem = torch.randperm(len(B), device=dev)
        for i in range(n):
            j = ordem[i * LOTE:(i + 1) * LOTE]
            r = y[j][:, None] - m(B[j])
            perda = (torch.maximum(Q * r, (Q - 1) * r).mean(1) * w[j]).sum() / w[j].sum()
            o.zero_grad()
            perda.backward()
            nn.utils.clip_grad_norm_(m.parameters(), 1)
            o.step()
            s.step()
    return {k: v.detach().cpu().numpy().astype("float32") for k, v in m.state_dict().items()}


def main(modo: str, grupo: int | None = None) -> None:
    x = pd.read_parquet(PROC / "tabela.parquet")
    F = colunas(x)
    ok = ~((x.base == "rede") & (x.loja_id == LOJA_EXEMPLO)) if modo == "app" else x.data < corte(x, 0 if modo == "validacao" else 1)
    if grupo is not None:
        ok &= grupos(x) != grupo
    x = x[ok]
    y = (x.y / x.escala).to_numpy()
    arv = lgb.LGBMRegressor(objective="l1", n_estimators=1500, learning_rate=0.03, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, n_jobs=8, verbose=-1, random_state=1)
    arv.fit(x[F], y)
    a = x[F].to_numpy("float32")
    lg = np.array([c not in ("dow", "dia_mes") and np.nanmax(a[:, i]) > LOG for i, c in enumerate(F)])
    a2 = a.copy()
    a2[:, lg] = np.sign(a2[:, lg]) * np.log1p(np.abs(a2[:, lg]))
    n = dict(mu=np.nanmean(a2, 0), dp=np.nanstd(a2, 0) + 1e-6, log=lg, falta=np.isnan(a2).any(0))
    B = preparar(a, x.dow.to_numpy(), n)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    pesos = [treinar_rede(B, y, x.escala ** 0.25, s, dev) for s in range(SEMENTES)]
    pasta = MODELOS / (modo + ("" if grupo is None else f"_sem{grupo}"))
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "arvores.txt").write_text(arv.booster_.model_to_string(), encoding="utf-8")
    np.savez_compressed(pasta / "rede.npz", sementes=SEMENTES, blocos=BLOCOS, quantis=np.array(QUANTIS), colunas=np.array(F), **{f"n.{k}": v for k, v in n.items()}, **{f"r{s}.{k}": v for s, w in enumerate(pesos) for k, v in w.items()})
    print(pasta.name, len(x), "linhas,", dev, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
