"""
Coleta de notícias de todas as fontes:
  - RSS  (portais de engenharia/tecnologia)   -> sempre ativo, sem chave
  - GNews API                                  -> ativa se houver chave
  - NewsData.io                                -> ativa se houver chave

Cada fonte devolve uma lista de dicionários no formato padrão:
    {
        "titulo":    str,
        "link":      str,
        "resumo":    str,
        "fonte":     str,
        "publicado": datetime UTC ou None,
        "focado":    bool,   # True = veio de portal 100% de engenharia
    }
"""

import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
import requests

import config

# Alguns portais bloqueiam leitores de RSS "crus"; um User-Agent de navegador
# resolve. Buscamos com requests e entregamos o conteúdo ao feedparser.
_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120 Safari/537.36"
}


def _agora_utc():
    return datetime.now(timezone.utc)


def _limpar_html(texto):
    """Remove tags HTML, imagens e espaços extras dos resumos."""
    if not texto:
        return ""
    texto = re.sub(r"<[^>]+>", " ", texto)   # remove tags
    texto = html.unescape(texto)             # &amp; -> &, etc.
    texto = re.sub(r"\s+", " ", texto)       # colapsa espaços/quebras
    # remove boilerplate de feeds WordPress ("The post ... appeared first on ..."
    # e a variante em português "O post ... apareceu primeiro em ..."), que
    # injeta o nome do site (ex: "Engenharia é") em todo resumo e furava o filtro
    texto = re.split(r"\bThe post\b", texto)[0]
    texto = re.split(r"\bO post\b", texto)[0]
    return texto.strip()


def _extrair_imagem(item):
    """Tenta achar a imagem da notícia (media:content, enclosure ou <img>)."""
    for chave in ("media_content", "media_thumbnail"):
        v = item.get(chave)
        if v and isinstance(v, list) and v[0].get("url"):
            return v[0]["url"]
    for lk in item.get("links", []):
        if lk.get("rel") == "enclosure" and str(lk.get("type", "")).startswith("image"):
            return lk.get("href", "")
    m = re.search(r'<img[^>]+src="([^"]+)"', item.get("summary", "") or "")
    return m.group(1) if m else ""


def _parse_data(valor):
    """Tenta converter uma string de data (RSS/ISO) para datetime UTC."""
    if not valor:
        return None
    try:  # formato RSS (RFC 822): "Mon, 06 Jul 2026 10:00:00 -0300"
        dt = parsedate_to_datetime(valor)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        pass
    try:  # formato ISO (APIs): "2026-07-06T10:00:00Z"
        dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# FONTE 1 — RSS
# ---------------------------------------------------------------------------
def coletar_rss(cfg):
    noticias = []
    for entrada in cfg["feeds_rss"]:
        url = entrada["url"]
        focado = entrada.get("focado", False)
        try:
            resp = requests.get(url, headers=_UA, timeout=20)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
        except Exception as e:  # feed fora do ar não pode derrubar o script
            print(f"  [RSS] falha ao ler {url}: {e}")
            continue

        origem = entrada.get("nome") or feed.feed.get("title", url)
        for item in feed.entries:
            publicado = _parse_data(item.get("published") or item.get("updated"))
            noticias.append({
                "titulo": item.get("title", "").strip(),
                "link": item.get("link", "").strip(),
                "resumo": _limpar_html(item.get("summary", "")),
                "fonte": origem,
                "publicado": publicado,
                "focado": focado,
                "imagem": _extrair_imagem(item),
            })
    print(f"  [RSS] {len(noticias)} itens coletados.")
    return noticias


# ---------------------------------------------------------------------------
# FONTE 2 — GNews  (https://gnews.io)
# ---------------------------------------------------------------------------
def coletar_gnews(cfg):
    apikey = config.credencial(cfg, "gnews_apikey")
    if not apikey:
        return []
    try:
        resp = requests.get(
            "https://gnews.io/api/v4/search",
            params={
                "q": cfg["termos_busca_api"],
                "lang": "pt",
                "country": "br",
                "max": 10,
                "apikey": apikey,
            },
            timeout=20,
        )
        resp.raise_for_status()
        artigos = resp.json().get("articles", [])
    except Exception as e:
        print(f"  [GNews] falha: {e}")
        return []

    noticias = [{
        "titulo": a.get("title", "").strip(),
        "link": a.get("url", "").strip(),
        "resumo": _limpar_html(a.get("description", "")),
        "fonte": a.get("source", {}).get("name", "GNews"),
        "publicado": _parse_data(a.get("publishedAt")),
        "focado": False,
        "imagem": a.get("image", ""),
    } for a in artigos]
    print(f"  [GNews] {len(noticias)} itens coletados.")
    return noticias


# ---------------------------------------------------------------------------
# FONTE 3 — NewsData.io  (https://newsdata.io)
# ---------------------------------------------------------------------------
def coletar_newsdata(cfg):
    apikey = config.credencial(cfg, "newsdata_apikey")
    if not apikey:
        return []
    try:
        resp = requests.get(
            "https://newsdata.io/api/1/latest",
            params={
                "apikey": apikey,
                "q": cfg["termos_busca_api"],
                "language": "pt",
                "country": "br",
            },
            timeout=20,
        )
        resp.raise_for_status()
        artigos = resp.json().get("results", [])
    except Exception as e:
        print(f"  [NewsData] falha: {e}")
        return []

    noticias = [{
        "titulo": a.get("title", "").strip(),
        "link": a.get("link", "").strip(),
        "resumo": _limpar_html(a.get("description") or ""),
        "fonte": a.get("source_id", "NewsData"),
        "publicado": _parse_data(a.get("pubDate")),
        "focado": False,
        "imagem": a.get("image_url", ""),
    } for a in artigos]
    print(f"  [NewsData] {len(noticias)} itens coletados.")
    return noticias


def coletar_tudo(cfg=None):
    """Junta todas as fontes numa única lista."""
    if cfg is None:
        cfg = config.carregar()
    print("Coletando notícias...")
    todas = []
    todas += coletar_rss(cfg)
    todas += coletar_gnews(cfg)
    todas += coletar_newsdata(cfg)
    print(f"Total bruto: {len(todas)} notícias.")
    return todas
