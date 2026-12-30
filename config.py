"""Caminhos, períodos e regras de seleção usados em todas as etapas."""
from pathlib import Path

RAIZ = Path(__file__).parent
BRUTOS = RAIZ / "data" / "brutos"
PROC = RAIZ / "data" / "processados"
APP = RAIZ / "dados_app"
MODELOS = RAIZ / "modelos"
RELATORIOS = RAIZ / "relatorios"

# (início da validação, início do teste, fim do teste). Tudo o que vem antes da validação é treino.
PERIODOS = {
    "rede": ("2018-01-01", "2018-07-01", "2019-04-30"),
    "francesa": ("2022-01-01", "2022-04-01", "2022-09-30"),
    "restaurante": ("2014-10-01", "2015-01-01", "2015-11-07"),
}
NOMES = {"rede": "Rede alemã de padarias", "francesa": "Padaria francesa", "restaurante": "Restaurante de pratos prontos"}

# Um item entra na previsão de um dia quando vende com regularidade nos 28 dias anteriores
MEDIA_MIN = 5.0        # unidades por dia aberto
PRESENCA_MIN = 0.7     # parte dos dias abertos com venda
OBS_MIN = 14           # dias abertos observados

QUANTIS = [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.975]

# Loja da rede alemã oferecida como exemplo real no aplicativo: fica fora do treino do modelo publicado
LOJA_EXEMPLO = 19
