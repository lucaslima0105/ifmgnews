"""
EngNews Web — jornal digital de engenharia + painel administrativo.

Rode com:            python app.py
Site público:        http://localhost:5000          (o jornal)
Assinatura:          http://localhost:5000/assinar  (R$ 19,90/mês)
Painel admin:        http://localhost:5000/painel   (requer login)

Login padrão do admin:  admin@engnews.com  /  admin123
"""

import functools
import os
import secrets
import sys
import threading
import time
from datetime import datetime

from dotenv import load_dotenv
from flask import (Flask, jsonify, redirect, render_template, request,
                   session, url_for)

import config
import db
import filtro
import fontes
import main as pipeline
import whatsapp

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

load_dotenv()
db.iniciar()

app = Flask(__name__)

# chave de sessão persistente (gera uma vez e guarda em .secret_key)
_SK = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".secret_key")
if os.path.exists(_SK):
    app.secret_key = open(_SK).read().strip()
else:
    app.secret_key = secrets.token_hex(32)
    with open(_SK, "w") as f:
        f.write(app.secret_key)

# Cache simples da última coleta
_cache = {"quando": 0.0, "noticias": [], "selecionadas": []}
_CACHE_SEGUNDOS = 600


def _serializar(noticia, categorias_cfg=None):
    n = dict(noticia)
    pub = n.get("publicado")
    n["publicado"] = pub.isoformat() if pub else None
    if categorias_cfg is not None:
        n["categorias"] = filtro.categorizar(noticia, categorias_cfg)
    return n


def _coletar(forcar=False):
    agora = time.time()
    if forcar or agora - _cache["quando"] > _CACHE_SEGUNDOS:
        cfg = config.carregar()
        brutas = fontes.coletar_tudo(cfg)
        _cache["noticias"] = brutas
        _cache["selecionadas"] = filtro.filtrar(brutas, cfg)
        _cache["quando"] = agora
    return _cache


def exige_admin(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("usuario"):
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "erro": "Não autenticado."}), 401
            return redirect(url_for("login", proximo=request.path))
        return f(*args, **kwargs)
    return wrapper


# ===========================================================================
# SITE PÚBLICO — o jornal
# ===========================================================================
@app.route("/")
def jornal():
    return render_template("jornal.html", logado=bool(session.get("usuario")))


@app.route("/assinar")
def assinar():
    return render_template("assinar.html")


@app.route("/api/assinar", methods=["POST"])
def api_assinar():
    d = request.get_json(force=True)
    nome = (d.get("nome") or "").strip()
    zap = "".join(c for c in (d.get("whatsapp") or "") if c.isdigit())
    email = (d.get("email") or "").strip()
    forma = d.get("forma_pagamento") or "pix"

    if len(nome) < 2:
        return jsonify({"ok": False, "erro": "Informe seu nome."}), 400
    if len(zap) < 12:
        return jsonify({"ok": False, "erro": "WhatsApp inválido. Use DDI+DDD, ex: 5511999999999."}), 400

    ok, msg = db.criar_assinante(nome, zap, email, forma)
    if not ok:
        return jsonify({"ok": False, "erro": msg}), 400

    # boas-vindas (não bloqueia a assinatura se o WhatsApp falhar)
    boas_vindas_ok = True
    try:
        whatsapp.enviar(
            f"🎉 *Bem-vindo(a) ao IFMG News, {nome.split()[0]}!*\n\n"
            "Sua assinatura foi ativada com sucesso. Você receberá o boletim "
            "diário de engenharia todos os dias neste número.\n\n"
            "_IFMG News · R$ 19,90/mês_",
            numero=zap,
        )
    except Exception as e:
        boas_vindas_ok = False
        print(f"[assinar] boas-vindas falhou: {e}")

    return jsonify({"ok": True, "boas_vindas": boas_vindas_ok})


# ===========================================================================
# LOGIN / LOGOUT
# ===========================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    d = request.get_json(force=True)
    u = db.autenticar(d.get("email", ""), d.get("senha", ""))
    if not u:
        return jsonify({"ok": False, "erro": "E-mail ou senha incorretos."}), 401
    session["usuario"] = {"id": u["id"], "nome": u["nome"], "email": u["email"]}
    return jsonify({"ok": True})


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("jornal"))


# ===========================================================================
# PAINEL ADMIN
# ===========================================================================
@app.route("/painel")
@exige_admin
def painel():
    return render_template("painel.html", usuario=session["usuario"])


# ---------------------------------------------------------------------------
# API — notícias (pública: o jornal usa)
# ---------------------------------------------------------------------------
@app.route("/api/noticias")
def api_noticias():
    forcar = request.args.get("forcar") == "1"
    dados = _coletar(forcar)
    selecionadas = dados["selecionadas"]
    return jsonify({
        "atualizado_em": datetime.fromtimestamp(dados["quando"]).strftime("%d/%m/%Y %H:%M"),
        "total_bruto": len(dados["noticias"]),
        "selecionadas": [_serializar(n) for n in selecionadas],
        "previa_mensagem": pipeline.formatar_mensagem(selecionadas) if selecionadas else "",
    })


@app.route("/api/todas-noticias")
def api_todas_noticias():
    """Todas as notícias de engenharia (para o jornal: grid completo + busca)."""
    dados = _coletar(request.args.get("forcar") == "1")
    cfg = config.carregar()
    keywords = [filtro._normalizar(k) for k in cfg["palavras_chave"]]
    bloqueadas = [filtro._normalizar(b) for b in cfg.get("palavras_bloqueadas", [])]
    todas = [n for n in dados["noticias"]
             if filtro._e_de_engenharia(n, keywords, bloqueadas)]
    todas = filtro._dedup_e_ordenar(todas)
    return jsonify({
        "atualizado_em": datetime.fromtimestamp(dados["quando"]).strftime("%d/%m/%Y %H:%M"),
        "noticias": [_serializar(n, cfg.get("categorias", {})) for n in todas[:40]],
        "categorias": {nome: dados.get("cor", "#2fa241") for nome, dados in cfg.get("categorias", {}).items()},
    })


# ---------------------------------------------------------------------------
# API — configurações (admin)
# ---------------------------------------------------------------------------
@app.route("/api/config", methods=["GET", "POST"])
@exige_admin
def api_config():
    if request.method == "GET":
        return jsonify(config.carregar())

    novo = request.get_json(force=True)
    cfg = config.carregar()

    for chave in ["feeds_rss", "palavras_chave", "palavras_bloqueadas",
                  "max_noticias", "janela_horas", "termos_busca_api"]:
        if chave in novo:
            cfg[chave] = novo[chave]
    if "envio" in novo:
        cfg["envio"].update({k: v for k, v in novo["envio"].items()
                             if k in ("ativo", "horario")})
    if "credenciais" in novo:
        cfg["credenciais"].update({k: v for k, v in novo["credenciais"].items()
                                   if k in cfg["credenciais"]})

    config.salvar(cfg)
    _cache["quando"] = 0.0
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# API — envio (admin)
# ---------------------------------------------------------------------------
@app.route("/api/enviar", methods=["POST"])
@exige_admin
def api_enviar():
    try:
        qtd, mensagem, enviados, falhas = pipeline.executar_envio()
        if qtd == 0:
            return jsonify({"ok": False, "erro": "Nenhuma notícia encontrada para enviar."})
        return jsonify({"ok": True, "quantidade": qtd, "enviados": enviados,
                        "falhas": falhas, "mensagem": mensagem})
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 500


@app.route("/api/enviar-personalizado", methods=["POST"])
@exige_admin
def api_enviar_personalizado():
    d = request.get_json(force=True)
    mensagem = (d.get("mensagem") or "").strip()
    if not mensagem:
        return jsonify({"ok": False, "erro": "Mensagem vazia."}), 400
    try:
        destinos, enviados, falhas = pipeline.enviar_texto_personalizado(mensagem)
        return jsonify({"ok": True, "destinos": destinos, "enviados": enviados, "falhas": falhas})
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 500


@app.route("/api/testar-whatsapp", methods=["POST"])
@exige_admin
def api_testar_whatsapp():
    try:
        whatsapp.enviar("✅ IFMG News conectado! Mensagem de teste do painel.")
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "erro": str(e)}), 500


# ---------------------------------------------------------------------------
# API — assinantes e histórico (admin)
# ---------------------------------------------------------------------------
@app.route("/api/assinantes")
@exige_admin
def api_assinantes():
    return jsonify(db.listar_assinantes())


@app.route("/api/assinantes/<int:id_>", methods=["DELETE", "PATCH"])
@exige_admin
def api_assinante(id_):
    if request.method == "DELETE":
        db.remover_assinante(id_)
    else:
        status = request.get_json(force=True).get("status", "ativo")
        db.mudar_status_assinante(id_, status)
    return jsonify({"ok": True})


@app.route("/api/historico")
@exige_admin
def api_historico():
    return jsonify(db.listar_envios())


# ---------------------------------------------------------------------------
# Agendador embutido — envio automático diário
# ---------------------------------------------------------------------------
def _agendador():
    while True:
        try:
            cfg = config.carregar()
            envio = cfg["envio"]
            if envio.get("ativo"):
                agora = datetime.now()
                hoje = agora.strftime("%Y-%m-%d")
                if (agora.strftime("%H:%M") >= envio.get("horario", "08:00")
                        and envio.get("ultimo_envio") != hoje):
                    print(f"[agendador] disparando envio diário de {hoje}...")
                    try:
                        pipeline.executar_envio(cfg)
                    finally:
                        cfg = config.carregar()
                        cfg["envio"]["ultimo_envio"] = hoje
                        config.salvar(cfg)
        except Exception as e:
            print(f"[agendador] erro: {e}")
        time.sleep(30)


if __name__ == "__main__":
    threading.Thread(target=_agendador, daemon=True).start()
    print("IFMG News rodando em http://localhost:5000")
    print("Painel admin: http://localhost:5000/painel  (admin@engnews.com / admin123)")
    app.run(host="0.0.0.0", port=5000, debug=False)
