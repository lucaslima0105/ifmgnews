"""
EngNews — modo linha de comando (usado pelo GitHub Actions).

Para o painel web, rode:  python app.py

Fluxo:
    coletar (RSS + APIs)  ->  filtrar (engenharia)  ->  formatar  ->  enviar (uazapi)
"""

import sys
from datetime import datetime

from dotenv import load_dotenv

import config
import filtro
import fontes
import whatsapp

# No console do Windows (cp1252) o print de emojis quebra; força UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

load_dotenv()  # carrega variáveis do arquivo .env (uso local)


def formatar_mensagem(noticias):
    hoje = datetime.now().strftime("%d/%m/%Y")
    linhas = [f"*📰 IFMG News — Engenharia — {hoje}*", ""]

    for i, n in enumerate(noticias, start=1):
        resumo = n["resumo"]
        if len(resumo) > 180:
            resumo = resumo[:177] + "..."
        linhas.append(f"*{i}. {n['titulo']}*")
        if resumo:
            linhas.append(resumo)
        linhas.append(f"🔗 {n['link']}")
        linhas.append(f"_Fonte: {n['fonte']}_")
        linhas.append("")

    linhas.append("_Enviado automaticamente pelo IFMG News 🤖_")
    return "\n".join(linhas)


def _montar_destinos(cfg):
    """Destino principal (se houver) + todos os assinantes ativos, sem repetir."""
    import db
    destinos = []
    principal = config.credencial(cfg, "whats_destino")
    if principal:
        destinos.append(principal)
    for a in db.assinantes_ativos():
        if a["whatsapp"] not in destinos:
            destinos.append(a["whatsapp"])
    return destinos


def _disparar_para_destinos(mensagem, destinos, cfg):
    enviados, falhas = 0, 0
    for numero in destinos:
        try:
            whatsapp.enviar(mensagem, cfg, numero=numero)
            enviados += 1
        except Exception as e:
            falhas += 1
            print(f"  [envio] falha para {numero}: {e}")
    return enviados, falhas


def executar_envio(cfg=None):
    """
    Pipeline completo: coleta, filtra, formata e envia o boletim automático
    para o destino principal (se houver) e todos os assinantes ativos.
    Registra no histórico. Retorna (quantidade_de_noticias, mensagem, enviados, falhas).
    """
    import db
    db.iniciar()

    if cfg is None:
        cfg = config.carregar()

    brutas = fontes.coletar_tudo(cfg)
    selecionadas = filtro.filtrar(brutas, cfg)

    if not selecionadas:
        print("Nenhuma notícia de engenharia encontrada hoje. Nada a enviar.")
        return 0, "", 0, 0

    mensagem = formatar_mensagem(selecionadas)
    destinos = _montar_destinos(cfg)
    if not destinos:
        raise RuntimeError("Nenhum destino: configure o número principal ou cadastre assinantes.")

    enviados, falhas = _disparar_para_destinos(mensagem, destinos, cfg)
    db.registrar_envio(len(selecionadas), len(destinos), enviados, mensagem)
    print(f"Boletim enviado: {enviados}/{len(destinos)} destinos.")
    return len(selecionadas), mensagem, enviados, falhas


def enviar_texto_personalizado(mensagem, cfg=None):
    """
    Envia um texto livre (editado no painel) para o destino principal +
    assinantes ativos. Registra no histórico. Retorna (destinos, enviados, falhas).
    """
    import db
    db.iniciar()

    if cfg is None:
        cfg = config.carregar()

    destinos = _montar_destinos(cfg)
    if not destinos:
        raise RuntimeError("Nenhum destino: configure o número principal ou cadastre assinantes.")

    enviados, falhas = _disparar_para_destinos(mensagem, destinos, cfg)
    qtd_aprox = mensagem.count("🔗")  # aproxima a "quantidade de notícias" pelos links no texto
    db.registrar_envio(qtd_aprox, len(destinos), enviados, mensagem)
    print(f"Mensagem personalizada enviada: {enviados}/{len(destinos)} destinos.")
    return len(destinos), enviados, falhas


def main():
    qtd, mensagem, _, _ = executar_envio()
    if qtd:
        print("\n----- MENSAGEM ENVIADA -----")
        print(mensagem)
        print("----------------------------")


if __name__ == "__main__":
    main()
