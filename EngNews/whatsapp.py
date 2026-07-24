"""
Envio da mensagem via uazapi (API não-oficial de WhatsApp, conexão por QR Code).

Credenciais: painel web (settings.json) ou variáveis de ambiente
(UAZAPI_URL, UAZAPI_TOKEN, WHATS_DESTINO — o ambiente tem prioridade).

Endpoint usado:
    POST {UAZAPI_URL}/send/text
    Header:  token: <UAZAPI_TOKEN>
    Body:    { "number": "...", "text": "..." }
"""

import requests

import config


def enviar(texto, cfg=None, numero=None):
    """Envia `texto` para `numero` (ou para o destino padrão configurado)."""
    if cfg is None:
        cfg = config.carregar()

    url_base = config.credencial(cfg, "uazapi_url").rstrip("/")
    token = config.credencial(cfg, "uazapi_token")
    destino = numero or config.credencial(cfg, "whats_destino")

    if not (url_base and token and destino):
        raise RuntimeError(
            "Configure a URL, o token do uazapi e o número de destino "
            "(aba Configurações do painel, ou .env)."
        )

    endpoint = f"{url_base}/send/text"
    resp = requests.post(
        endpoint,
        headers={"token": token, "Content-Type": "application/json"},
        json={"number": destino, "text": texto},
        timeout=30,
    )

    if resp.status_code >= 300:
        raise RuntimeError(f"uazapi retornou {resp.status_code}: {resp.text}")
    print(f"Mensagem enviada para {destino}. (status {resp.status_code})")
    return resp
