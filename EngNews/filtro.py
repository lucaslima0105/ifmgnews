"""
Filtragem e seleção das notícias:
  - Feeds FOCADOS em engenharia entram por prioridade (já são 100% do tema).
  - Feeds GERAIS só entram se casarem com as palavras-chave E forem recentes.
  - Remove duplicatas, ordena por data e corta na quantidade máxima.
"""

import re
import unicodedata
from datetime import datetime, timedelta, timezone

import config
from fontes import _agora_utc


def _normalizar(texto):
    """minúsculo e sem acento, para comparar com robustez."""
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def _contem_termo(conteudo, termo):
    """
    Casa `termo` como palavra/expressão inteira, não como substring solta.
    Evita falsos positivos como "torno" batendo dentro de "tornou" ou
    "contorno" (bug real encontrado: um artigo sobre violência urbana
    entrou no filtro só por causa de "...se TORNOu atrativo...").
    """
    return re.search(r"(?<![a-z0-9])" + re.escape(termo) + r"(?![a-z0-9])", conteudo) is not None


def _contagem_termos(conteudo, termos):
    return sum(1 for t in termos if _contem_termo(conteudo, t))


def _e_de_engenharia(noticia, keywords_norm, bloqueadas_norm=()):
    conteudo = _normalizar(noticia["titulo"] + " " + noticia["resumo"])
    # lista de bloqueio vale para todo mundo (corta jogos, cupons, gadgets)
    if any(_contem_termo(conteudo, b) for b in bloqueadas_norm):
        return False
    if noticia.get("focado"):
        return True
    # fontes gerais exigem 2+ termos batendo (reduz falso positivo de
    # palavra única incidental, tipo "rodovia" citada de passagem)
    return _contagem_termos(conteudo, keywords_norm) >= 2


def _e_recente(noticia, janela_horas):
    pub = noticia["publicado"]
    if pub is None:
        return True  # sem data: não descarta
    return pub >= _agora_utc() - timedelta(hours=janela_horas)


def _dedup_e_ordenar(lista):
    vistos = set()
    unicas = []
    for n in lista:
        chave = _normalizar(n["titulo"])[:80]
        if chave and chave not in vistos:
            vistos.add(chave)
            unicas.append(n)
    unicas.sort(
        key=lambda n: n["publicado"] or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    return unicas


def categorizar(noticia, categorias_cfg):
    """
    Retorna a lista de categorias editoriais que casam com a notícia
    (por fonte ou por palavra-chave no título/resumo). Pode ser vazia.
    """
    conteudo = _normalizar(noticia["titulo"] + " " + noticia["resumo"])
    encontradas = []
    for nome, dados in categorias_cfg.items():
        if noticia.get("fonte") in dados.get("fontes", []):
            encontradas.append(nome)
            continue
        palavras_norm = [_normalizar(p) for p in dados.get("palavras", [])]
        if any(_contem_termo(conteudo, p) for p in palavras_norm):
            encontradas.append(nome)
    return encontradas


def filtrar(noticias, cfg=None):
    if cfg is None:
        cfg = config.carregar()
    print("Filtrando notícias de engenharia...")

    keywords_norm = [_normalizar(k) for k in cfg["palavras_chave"]]
    bloqueadas_norm = [_normalizar(b) for b in cfg.get("palavras_bloqueadas", [])]
    janela = cfg["janela_horas"]

    # Grupo A — feeds FOCADOS: base do boletim, por prioridade
    # (ainda passam pela lista de bloqueio).
    focados = _dedup_e_ordenar(
        [n for n in noticias
         if n.get("focado") and _e_de_engenharia(n, keywords_norm, bloqueadas_norm)]
    )

    # Grupo B — GERAIS: palavra-chave + bloqueio + recentes, como reforço.
    gerais = _dedup_e_ordenar(
        [n for n in noticias
         if not n.get("focado")
         and _e_de_engenharia(n, keywords_norm, bloqueadas_norm)
         and _e_recente(n, janela)]
    )

    selecionadas = []
    vistos = set()
    for n in focados + gerais:
        chave = _normalizar(n["titulo"])[:80]
        if chave in vistos:
            continue
        vistos.add(chave)
        selecionadas.append(n)
        if len(selecionadas) >= cfg["max_noticias"]:
            break

    print(f"{len(selecionadas)} notícias selecionadas para envio.")
    return selecionadas
