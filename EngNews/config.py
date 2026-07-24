"""
Configuração central do EngNews.

A configuração agora vive em `settings.json` (editável pelo painel web).
Este módulo carrega/salva esse arquivo e fornece valores-padrão para a
primeira execução. Credenciais também podem vir de variáveis de ambiente
(.env / secrets do GitHub Actions), que têm prioridade quando presentes.
"""

import json
import os
import threading

_CAMINHO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
_LOCK = threading.Lock()

PADRAO = {
    # --- Fontes RSS -------------------------------------------------------
    # focado=True  -> portal 100% de engenharia (aceita todas as notícias)
    # focado=False -> portal geral (passa pelo filtro de palavras-chave)
    "feeds_rss": [
        {"url": "https://www.automacaoindustrial.info/feed/",   "focado": True,  "nome": "Automação Industrial"},
        {"url": "https://www.embarcados.com.br/feed/",          "focado": True,  "nome": "Embarcados"},
        {"url": "https://www.manufaturaemfoco.com.br/feed/",    "focado": True,  "nome": "Manufatura em Foco"},
        {"url": "https://www.industria40.ind.br/rss",           "focado": True,  "nome": "Indústria 4.0"},
        {"url": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml", "focado": False, "nome": "Agência Brasil"},
        {"url": "https://engenhariae.com.br/feed",              "focado": False, "nome": "Engenharia É"},
    ],

    # --- Filtro -----------------------------------------------------------
    # Para feeds GERAIS: a notícia precisa conter uma destas palavras...
    "palavras_chave": [
        "engenharia", "engenheiro", "engineering",
        "automação", "automation", "automação industrial",
        "indústria 4.0", "industria 4.0", "manufatura", "manufacturing",
        "robótica", "robótica industrial",
        "infraestrutura", "construção civil", "obra pública", "saneamento",
        "clp", "plc", "scada", "iot industrial", "internet das coisas",
        "sistemas embarcados", "sensor industrial", "chão de fábrica",
        "usina", "hidrelétrica", "energia solar", "energia eólica",
        "petróleo", "refinaria", "mineração", "siderurgia", "metalurgia",
        "máquina industrial", "cnc", "torno mecânico", "torneamento", "usinagem",
        "engenharia civil", "engenharia mecânica", "engenharia elétrica",
        "engenharia de produção", "ferrovia", "rodovia", "ponte", "barragem",
    ],

    # ...e NÃO pode conter nenhuma destas (corta jogos, promoções, gadgets):
    "palavras_bloqueadas": [
        "cupom", "promoção", "desconto", "oferta", "preço", "mercado livre",
        "amazon", "black friday", "barato",
        "jogo", "jogos", "game", "gamer", "playstation", "xbox", "nintendo",
        "smartphone", "celular", "iphone", "android", "notebook", "tablet",
        "tv ", "smart tv", "streaming", "netflix", "série", "filme", "cinema",
        "robô aspirador", "aspirador", "fone de ouvido", "caixa de som",
        "monitor gamer", "whatsapp", "instagram", "tiktok", "rede social",
        "futebol", "copa", "campeonato",
    ],
    "max_noticias": 6,
    "janela_horas": 72,
    "termos_busca_api": "engenharia OR automação OR indústria OR robótica",

    # --- Categorias editoriais ----------------------------------------
    # Usadas para classificar cada notícia (por palavra-chave no título/resumo,
    # ou pela fonte) e montar as seções da capa do jornal.
    "categorias": {
        "Automação": {
            "cor": "#2fa241",
            "palavras": ["automação", "automation", "scada", "clp", "plc",
                         "chão de fábrica", "supervisório", "controlador lógico"],
            "fontes": ["Automação Industrial"],
        },
        "Indústria 4.0": {
            "cor": "#1f7a2f",
            "palavras": ["indústria 4.0", "industria 4.0", "iot", "internet das coisas",
                         "manufatura inteligente", "digitalização", "transformação digital"],
            "fontes": ["Indústria 4.0"],
        },
        "Elétrica & Energia": {
            "cor": "#c8191e",
            "palavras": ["energia", "elétrica", "eletrica", "hidrelétrica", "eólica",
                         "energia solar", "subestação", "usina", "transmissão de energia"],
            "fontes": [],
        },
        "Mecânica": {
            "cor": "#2fa241",
            "palavras": ["mecânica", "usinagem", "cnc", "torno mecânico", "torneamento",
                         "máquina industrial", "manutenção industrial", "engenharia mecânica"],
            "fontes": [],
        },
        "Civil & Infraestrutura": {
            "cor": "#1f7a2f",
            "palavras": ["construção civil", "obra pública", "ponte", "barragem",
                         "rodovia", "ferrovia", "saneamento", "infraestrutura",
                         "engenharia civil"],
            "fontes": [],
        },
        "Embarcados": {
            "cor": "#c8191e",
            "palavras": ["sistemas embarcados", "sensor", "microcontrolador",
                         "esp32", "arduino", "firmware", "sensor industrial"],
            "fontes": ["Embarcados"],
        },
        "Robótica": {
            "cor": "#2fa241",
            "palavras": ["robótica", "robô", "robotics", "robótica industrial"],
            "fontes": [],
        },
    },

    # --- Envio / agendamento ---------------------------------------------
    "envio": {
        "ativo": False,          # liga/desliga o envio automático diário
        "horario": "08:00",      # horário local do envio diário (HH:MM)
        "ultimo_envio": "",      # data (YYYY-MM-DD) do último envio automático
    },

    # --- Credenciais (podem ser sobrepostas por variáveis de ambiente) ----
    "credenciais": {
        "uazapi_url": "https://free.uazapi.com",
        "uazapi_token": "",
        "whats_destino": "",
        "gnews_apikey": "",
        "newsdata_apikey": "",
    },
}


def _mesclar(padrao, salvo):
    """Garante que chaves novas do PADRAO existam mesmo em settings.json antigos."""
    resultado = dict(padrao)
    for chave, valor in (salvo or {}).items():
        if isinstance(valor, dict) and isinstance(padrao.get(chave), dict):
            resultado[chave] = _mesclar(padrao[chave], valor)
        else:
            resultado[chave] = valor
    return resultado


def carregar():
    """Lê settings.json (criando com os padrões se não existir)."""
    with _LOCK:
        if not os.path.exists(_CAMINHO):
            with open(_CAMINHO, "w", encoding="utf-8") as f:
                json.dump(PADRAO, f, ensure_ascii=False, indent=2)
            return json.loads(json.dumps(PADRAO))
        with open(_CAMINHO, encoding="utf-8") as f:
            return _mesclar(PADRAO, json.load(f))


def salvar(cfg):
    with _LOCK:
        with open(_CAMINHO, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)


def credencial(cfg, chave):
    """Credencial com prioridade para variável de ambiente (.env / CI)."""
    env = os.getenv(chave.upper())
    if env:
        return env
    return cfg.get("credenciais", {}).get(chave, "")
