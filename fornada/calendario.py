"""Feriados calculados por regra, sem depender de serviço externo."""
from __future__ import annotations

from datetime import date, timedelta


def pascoa(ano: int) -> date:
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(ano, mes, dia + 1)


def _montar(ano: int, fixos: list[tuple[int, int, str]], moveis: list[tuple[int, str]]) -> dict[date, str]:
    p = pascoa(ano)
    return {date(ano, m, d): n for m, d, n in fixos} | {p + timedelta(days=k): n for k, n in moveis}


def brasil(ano: int) -> dict[date, str]:
    f = [(1, 1, "Confraternização Universal"), (4, 21, "Tiradentes"), (5, 1, "Dia do Trabalho"), (9, 7, "Independência"), (10, 12, "Nossa Senhora Aparecida"),
         (11, 2, "Finados"), (11, 15, "Proclamação da República"), (12, 25, "Natal")]
    if ano >= 2024:
        f.append((11, 20, "Consciência Negra"))
    return _montar(ano, f, [(-48, "Carnaval"), (-47, "Carnaval"), (-2, "Sexta-feira Santa"), (0, "Páscoa"), (60, "Corpus Christi")])


def franca(ano: int) -> dict[date, str]:
    return _montar(ano, [(1, 1, "Ano Novo"), (5, 1, "Dia do Trabalho"), (5, 8, "Vitória de 1945"), (7, 14, "Festa Nacional"), (8, 15, "Assunção"), (11, 1, "Todos os Santos"), (11, 11, "Armistício"), (12, 25, "Natal")],
                   [(0, "Páscoa"), (1, "Segunda de Páscoa"), (39, "Ascensão"), (50, "Segunda de Pentecostes")])


def alemanha(ano: int) -> dict[date, str]:
    f = [(1, 1, "Ano Novo"), (1, 6, "Reis"), (5, 1, "Dia do Trabalho"), (10, 3, "Unidade Alemã"), (11, 1, "Todos os Santos"), (12, 25, "Natal"), (12, 26, "Segundo dia de Natal")]
    return _montar(ano, f, [(-2, "Sexta-feira Santa"), (0, "Páscoa"), (1, "Segunda de Páscoa"), (39, "Ascensão"), (49, "Pentecostes"), (50, "Segunda de Pentecostes"), (60, "Corpus Christi")])


PAISES = {"Brasil": brasil, "Alemanha": alemanha, "França": franca, "Nenhum": lambda ano: {}}


def feriados(pais: str, anos) -> dict[date, str]:
    return {d: n for a in anos for d, n in PAISES[pais](a).items()}
