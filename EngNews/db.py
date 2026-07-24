"""
Banco de dados do EngNews (SQLite).

Tabelas:
  usuarios    -> contas de acesso ao painel (admin)
  assinantes  -> leitores que assinaram o boletim (R$ 19,90/mês)
  envios      -> histórico de boletins enviados
"""

import os
import sqlite3
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

_CAMINHO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engnews.db")


def conectar():
    con = sqlite3.connect(_CAMINHO)
    con.row_factory = sqlite3.Row
    return con


def iniciar():
    """Cria as tabelas e o usuário admin padrão (admin@engnews.com / admin123)."""
    con = conectar()
    con.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            papel TEXT NOT NULL DEFAULT 'admin',
            criado_em TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assinantes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            whatsapp TEXT NOT NULL UNIQUE,
            email TEXT,
            plano TEXT NOT NULL DEFAULT 'mensal',
            valor REAL NOT NULL DEFAULT 19.90,
            forma_pagamento TEXT,
            status TEXT NOT NULL DEFAULT 'ativo',
            criado_em TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS envios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            destinos INTEGER NOT NULL,
            sucesso INTEGER NOT NULL,
            mensagem TEXT
        );
    """)
    # admin padrão na primeira execução
    existe = con.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
    if not existe:
        con.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, papel, criado_em) VALUES (?,?,?,?,?)",
            ("Administrador", "admin@engnews.com",
             generate_password_hash("admin123"), "admin",
             datetime.now().isoformat(timespec="seconds")),
        )
    con.commit()
    con.close()


# ---------------------------------------------------------------------------
# Usuários
# ---------------------------------------------------------------------------
def autenticar(email, senha):
    con = conectar()
    u = con.execute("SELECT * FROM usuarios WHERE email = ?", (email.lower().strip(),)).fetchone()
    con.close()
    if u and check_password_hash(u["senha_hash"], senha):
        return dict(u)
    return None


def trocar_senha(email, nova_senha):
    con = conectar()
    con.execute("UPDATE usuarios SET senha_hash = ? WHERE email = ?",
                (generate_password_hash(nova_senha), email.lower().strip()))
    con.commit()
    con.close()


# ---------------------------------------------------------------------------
# Assinantes
# ---------------------------------------------------------------------------
def criar_assinante(nome, whatsapp, email, forma_pagamento):
    whatsapp = "".join(c for c in whatsapp if c.isdigit())
    con = conectar()
    try:
        con.execute(
            "INSERT INTO assinantes (nome, whatsapp, email, forma_pagamento, criado_em) "
            "VALUES (?,?,?,?,?)",
            (nome.strip(), whatsapp, (email or "").lower().strip(), forma_pagamento,
             datetime.now().isoformat(timespec="seconds")),
        )
        con.commit()
        return True, "Assinatura ativada."
    except sqlite3.IntegrityError:
        return False, "Este número de WhatsApp já possui uma assinatura."
    finally:
        con.close()


def listar_assinantes():
    con = conectar()
    rows = con.execute("SELECT * FROM assinantes ORDER BY criado_em DESC").fetchall()
    con.close()
    return [dict(r) for r in rows]


def assinantes_ativos():
    con = conectar()
    rows = con.execute("SELECT * FROM assinantes WHERE status = 'ativo'").fetchall()
    con.close()
    return [dict(r) for r in rows]


def mudar_status_assinante(id_, status):
    con = conectar()
    con.execute("UPDATE assinantes SET status = ? WHERE id = ?", (status, id_))
    con.commit()
    con.close()


def remover_assinante(id_):
    con = conectar()
    con.execute("DELETE FROM assinantes WHERE id = ?", (id_,))
    con.commit()
    con.close()


# ---------------------------------------------------------------------------
# Histórico de envios
# ---------------------------------------------------------------------------
def registrar_envio(quantidade, destinos, sucesso, mensagem):
    con = conectar()
    con.execute(
        "INSERT INTO envios (data, quantidade, destinos, sucesso, mensagem) VALUES (?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), quantidade, destinos, sucesso, mensagem),
    )
    con.commit()
    con.close()


def listar_envios(limite=30):
    con = conectar()
    rows = con.execute("SELECT * FROM envios ORDER BY id DESC LIMIT ?", (limite,)).fetchall()
    con.close()
    return [dict(r) for r in rows]
