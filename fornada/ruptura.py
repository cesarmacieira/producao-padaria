"""Estima a procura dos dias em que o item acabou antes de a loja fechar.

A venda registrada nesses dias é menor que a procura. Sem correção, o modelo aprende a produzir pouco e a falta se repete.
"""
from __future__ import annotations

import numpy as np

PESO = 4.0     # quanto o ritmo usual segura o ritmo do próprio dia (escolhido na validação)


def completar(vendido: np.ndarray, usual_ate: np.ndarray, usual_resto: np.ndarray, peso: float = PESO) -> np.ndarray:
    """Procura = vendido + o que costuma sair depois daquela hora, corrigido pelo ritmo do dia.

    vendido      unidades vendidas até acabar
    usual_ate    média vendida até aquela hora, nos dias sem falta
    usual_resto  média vendida depois daquela hora, nos dias sem falta
    """
    # o ritmo do dia é puxado para 1 quando há pouca venda para medi-lo
    ritmo = (vendido + peso * np.maximum(usual_ate, 0.5)) / (usual_ate + peso * np.maximum(usual_ate, 0.5))
    return vendido + usual_resto * np.clip(ritmo, 0.5, 2.0)


def corrigir(H: np.ndarray, aberto: np.ndarray, dow: np.ndarray, acabou: np.ndarray | None = None, chance: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Corrige a venda dos dias em que o item acabou cedo.

    H         vendas por item, dia e hora (24 colunas)
    aberto    dias com a loja aberta
    acabou    hora em que acabou, por item e dia (NaN = não acabou). Se None, a falta é deduzida: o item parou de
              vender tão cedo que a chance de isso ocorrer por acaso é menor que `chance`
    Devolve a procura estimada e a hora em que acabou (NaN = não acabou).
    """
    I, D, _ = H.shape
    C = H.cumsum(2)
    tot = C[:, :, -1].astype(float)
    proc, hora = tot.copy(), np.full((I, D), np.nan)
    ult = np.where(tot > 0, 23 - np.argmax(H[:, :, ::-1] > 0, 2), -1)
    cheio = np.broadcast_to(aberto, (I, D)).copy()
    for d in range(D):
        if not aberto[d]:
            continue
        a = max(0, d - 56)
        w = cheio[:, a:d]
        mesmo = w & (dow[a:d] == dow[d])
        # mesmo dia da semana, quando há pelo menos três exemplos; senão, todos os dias dos dois meses anteriores
        w = np.where((mesmo.sum(1) >= 3)[:, None], mesmo, w)
        n = w.sum(1)
        u = (C[:, a:d] * w[:, :, None]).sum(1) / np.maximum(n, 1)[:, None]
        h = ult[:, d] if acabou is None else np.nan_to_num(acabou[:, d], nan=-1).astype(int)
        k = np.clip(h, 0, 23)
        ate, resto = np.take_along_axis(u, k[:, None], 1)[:, 0], None
        resto = u[:, -1] - ate
        e = completar(tot[:, d], ate, resto)
        falta = (h >= 0) & (n >= 3)
        if acabou is None:
            # em contagens ao acaso, a chance de nenhuma venda no resto do dia é exp(-esperado)
            falta &= (e - tot[:, d]) > -np.log(chance)
        else:
            cheio[:, d] &= h < 0
        cheio[falta, d] = False
        proc[falta, d], hora[falta, d] = e[falta], h[falta]
    return proc, hora
