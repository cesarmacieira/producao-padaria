"""Identidade visual do aplicativo: a parede de azulejo verde da padaria e a ficha de produção presa no balcão."""
import base64
from html import escape

import streamlit as st

VERDE, TRIGO, VINHO, TINTA, SUAVE = "#1f7f5f", "#c77f0a", "#b23a5e", "#1d2a24", "#4d6056"
ESCURO, CLARO, LINHA = "#12463a", "#e4ede7", "#c3d1c8"
_svg = lambda s: "data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode()
_PAO = ('<g transform="rotate(-28 16 16)"><rect x="2" y="10" width="28" height="12" rx="6" fill="{0}"/>'
        '<path d="M8 12l3 8M14 12l3 8M20 12l3 8" stroke="{1}" stroke-width="2" stroke-linecap="round"/></g>')
SIMBOLO = _svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="{ESCURO}"/>{_PAO.format("#f2b544", ESCURO)}</svg>')
MARCA = _svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 32">{_PAO.format("#f2b544", ESCURO)}'
             '<text x="40" y="23" font-family="Rockwell, Georgia, serif" font-size="20" font-weight="700" fill="#ffffff" textLength="190" lengthAdjust="spacingAndGlyphs">Fornada de amanhã</text></svg>')

CSS = f"""<style>
:root {{ --verde:{VERDE}; --esc:{ESCURO}; --trigo:{TRIGO}; --vinho:{VINHO}; --tinta:{TINTA}; --suave:{SUAVE}; --claro:{CLARO}; --linha:{LINHA}; --slab:"Rokkitt",Rockwell,Georgia,serif; }}
[data-testid="stHeader"] {{ background:var(--esc); }}
/* faixa de azulejos sob o cabeçalho */
[data-testid="stHeader"]::after {{ content:""; position:absolute; left:0; right:0; top:100%; height:16px;
  background:conic-gradient(var(--verde) 25%,#fff 0 50%,var(--verde) 0 75%,#fff 0) 0 0/16px 16px; border-bottom:2px solid var(--esc); }}
[data-testid="stHeader"] a, [data-testid="stHeader"] a span, [data-testid="stHeader"] button, [data-testid="stHeader"] button span {{ color:#fff !important; }}
[data-testid="stHeader"] a[aria-current="page"] {{ background:rgba(255,255,255,.18); }}
[data-testid="stMainBlockContainer"] {{ max-width:1280px; padding:6.6rem 2rem 2rem; }}
h1, h2, h3, h4 {{ letter-spacing:0; text-wrap:balance; }}
h2, h3 {{ padding-top:.5rem !important; }}
.topo h1 {{ font:700 2.6rem/1.05 var(--slab); margin:0; padding:0; color:var(--esc); }}
.topo p {{ margin:.45rem 0 0; max-width:72ch; font-size:1.06rem; line-height:1.5; color:var(--suave); }}
.stMarkdown p, .stMarkdown li {{ max-width:78ch; }}

/* blocos na mesma linha têm sempre a mesma altura */
[data-testid="stHorizontalBlock"] {{ align-items:stretch; }}
[data-testid="stWidgetLabel"] {{ min-height:24px; align-items:center; }}
[data-testid="stSelectbox"] > div:last-of-type, [data-testid="stSelectbox"] > div:last-of-type > div, [data-testid="stNumberInputContainer"], [data-testid="stDateInputField"] {{ height:42px; min-height:42px; box-sizing:border-box; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ opacity:1; color:var(--suave); }}
.stDownloadButton button, .stButton button {{ min-height:44px; }}
.grade {{ display:grid; gap:14px; grid-auto-rows:1fr; }}
.g4 {{ grid-template-columns:repeat(4,minmax(0,1fr)); }} .g3 {{ grid-template-columns:repeat(3,minmax(0,1fr)); }} .g2 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
.num {{ display:flex; flex-direction:column; background:#fff; border:1px solid var(--linha); border-top:6px solid var(--verde); border-radius:0 0 6px 6px; padding:.75rem 1rem .85rem; }}
.num.t {{ border-top-color:var(--trigo); }} .num.v {{ border-top-color:var(--vinho); }}
.num .r {{ font-size:.96rem; line-height:1.3; color:var(--suave); min-height:1.3em; }}
.num .n {{ font:700 2.35rem/1.1 var(--slab); color:var(--tinta); font-variant-numeric:tabular-nums; margin:.15rem 0; }}
.num .o {{ font-size:.93rem; line-height:1.4; color:var(--suave); }}

[class*="st-key-caixa"], .st-key-leitura, .st-key-indice, [data-testid="stTable"] table {{ background:#fff; }}
[data-testid="stTable"] th, [data-testid="stTable"] th p {{ color:var(--tinta) !important; }}
[data-testid="stTable"] thead th {{ background:var(--claro); }}

/* ficha de produção: papel picotado, um item por linha */
.ficha {{ background:#fff; border:1px solid var(--linha); border-top:0; padding:22px 26px 14px; position:relative; overflow-x:auto;
  filter:drop-shadow(0 2px 3px rgba(18,70,58,.12)); }}
.ficha::before {{ content:""; position:absolute; left:0; right:0; top:0; height:9px; background:radial-gradient(circle at 9px 0,#f6f8f5 6px,#fff 6.500px) 0 0/18px 9px; }}
.ficha .cab {{ display:flex; justify-content:space-between; align-items:baseline; gap:16px; border-bottom:2px solid var(--esc); padding-bottom:8px; }}
.ficha .cab b {{ font:700 1.5rem/1.1 var(--slab); color:var(--esc); }} .ficha .cab span {{ color:var(--suave); }}
.ficha table {{ width:100%; border-collapse:collapse; min-width:760px; }}
.ficha th {{ text-align:right; font-weight:600; font-size:.9rem; color:var(--suave); padding:9px 10px; border-bottom:1px solid var(--linha); vertical-align:bottom; }}
.ficha td {{ text-align:right; padding:0 10px; height:50px; border-bottom:1px dashed var(--linha); font-variant-numeric:tabular-nums; white-space:nowrap; }}
.ficha th:first-child, .ficha td:first-child {{ text-align:left; padding-left:0; white-space:normal; font-weight:500; }}
.ficha .q {{ font:700 1.75rem/1 var(--slab); color:var(--esc); }}
.ficha .q small {{ display:block; font:500 .78rem/1.2 "Figtree",sans-serif; color:var(--trigo); color:#8a5700; }}
.faixa {{ position:relative; width:210px; height:26px; margin-left:auto; }}
.faixa i {{ position:absolute; top:10px; height:6px; border-radius:3px; background:#a9d1c1; }}
.faixa u {{ position:absolute; top:5px; width:3px; height:16px; margin-left:-1px; background:var(--verde); }}
.faixa s {{ position:absolute; top:6px; width:14px; height:14px; margin-left:-7px; border-radius:50%; background:var(--trigo); border:2px solid #fff; box-sizing:border-box; }}
.leg {{ display:flex; flex-wrap:wrap; gap:4px 20px; color:var(--suave); font-size:.9rem; padding-top:10px; }}
.leg i {{ display:inline-block; vertical-align:middle; margin-right:6px; }}

ol.fornada {{ list-style:none; counter-reset:p; margin:0 !important; padding:0 !important; }}
.fornada li {{ counter-increment:p; position:relative; margin:0 !important; padding:.1rem 0 1.1rem 3.2rem; max-width:80ch; line-height:1.5; min-height:2.6rem; }}
.fornada li::before {{ content:counter(p); position:absolute; left:0; top:0; width:34px; height:34px; background:var(--esc); color:#fff; font:700 1.25rem/35px var(--slab); text-align:center; border-radius:4px; }}
.fornada b {{ display:block; font:700 1.22rem/1.3 var(--slab); }}
.nota {{ background:#fff; border:1px solid var(--linha); border-left:6px solid var(--trigo); padding:.8rem 1rem; line-height:1.5; }} .nota b {{ color:var(--esc); }}
.rodape {{ border-top:2px solid var(--esc); margin-top:2rem; padding-top:.8rem; font-size:.92rem; line-height:1.5; color:var(--suave); }}
.st-key-leitura [data-testid="stTable"] {{ overflow-x:auto; }}
@media (max-width:900px) {{ .g4 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .faixa {{ width:96px; }} .ficha th, .ficha td {{ padding-left:6px; padding-right:6px; }} .ficha table {{ min-width:680px; }} .g3 {{ grid-template-columns:1fr; grid-auto-rows:auto; }} }}
@media (max-width:640px) {{ [data-testid="stMainBlockContainer"] {{ padding:6rem 1rem 2rem; }} .topo h1 {{ font-size:2rem; }} .num {{ padding:.6rem .7rem; }} .num .n {{ font-size:1.75rem; }} .g2 {{ grid-template-columns:1fr; grid-auto-rows:auto; }} .ficha {{ padding:20px 14px 12px; }} }}
@media print {{ [data-testid="stHeader"], .rodape, .stButton, .stDownloadButton {{ display:none !important; }} }}
</style>"""


def topo(titulo: str, texto: str) -> None:
    st.html(f'<div class="topo"><h1>{escape(titulo)}</h1><p>{escape(texto)}</p></div>')


def numeros(itens: list[tuple]) -> None:
    """Quadros de números lado a lado: (rótulo, valor, observação, classe de cor)."""
    st.html(f'<div class="grade g{len(itens)}">' + "".join(
        f'<div class="num {x[3] if x[3:] else ""}"><div class="r">{escape(x[0])}</div><div class="n">{escape(x[1])}</div><div class="o">{escape(x[2])}</div></div>' for x in itens) + "</div>")


def passos(itens: list[tuple[str, str]]) -> None:
    st.html('<ol class="fornada">' + "".join(f"<li><b>{escape(a)}</b>{escape(b)}</li>" for a, b in itens) + "</ol>")


def nota(titulo: str, texto: str) -> None:
    st.html(f'<div class="nota"><b>{escape(titulo)}</b> {escape(texto)}</div>')


def rodape() -> None:
    st.html('<div class="rodape">César Macieira. Piloto de apoio à decisão, treinado com bases públicas de padaria e restaurante. '
            "O arquivo enviado é usado só durante a visita e não é gravado.</div>")


def grafico(fig, altura: int, chave: str) -> None:
    fig.update_layout(height=altura, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="#fff", plot_bgcolor="#fff", font=dict(family="Figtree, Arial, sans-serif", size=14, color=TINTA),
                      hoverlabel=dict(bgcolor="#fff", bordercolor=LINHA, font=dict(size=14, color=TINTA)), legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title=None), separators=",.")
    fig.update_xaxes(gridcolor="#e8eeea", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#e8eeea", zeroline=False, automargin=True)
    st.plotly_chart(fig, width="stretch", key=chave, config={"displayModeBar": False, "locale": "pt-BR"})
