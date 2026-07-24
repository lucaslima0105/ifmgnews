# EngNews 📰

**Jornal digital de engenharia** com boletim diário no WhatsApp, assinatura paga
(R$ 19,90/mês) e painel administrativo completo.

## O sistema

| Página | URL | Acesso |
|---|---|---|
| **O Jornal** (homepage) | `http://localhost:5000/` | Público |
| **Assinatura** (checkout) | `http://localhost:5000/assinar` | Público |
| **Login** | `http://localhost:5000/login` | Público |
| **Painel administrativo** | `http://localhost:5000/painel` | Requer login |

**Login padrão do administrador:** `admin@engnews.com` · senha `admin123`

## Funcionalidades

### O Jornal (site público)
- Manchete hero com imagem + grid editorial com thumbnails reais dos feeds
- Ticker de "Últimas" animado estilo breaking news
- Editorias: Últimas / Automação / Embarcados / Tecnologia
- Busca em tempo real
- "Mais lidas", tempo de leitura, compartilhar no WhatsApp
- CTA de assinatura em destaque

### Assinatura — R$ 19,90/mês
- Checkout com PIX (QR Code) ou cartão — *pagamento simulado (projeto acadêmico)*
- Assinante entra no banco e passa a receber o boletim diário no WhatsApp
- Mensagem de boas-vindas automática
- Bloqueio de assinatura duplicada por número

### Painel administrativo (protegido por login)
- **Notícias:** prévia do boletim como será enviado
- **Configurações:** fontes RSS, palavras-chave, credenciais uazapi/APIs
- **Envio:** enviar agora, testar WhatsApp, agendar envio automático diário
- **Assinantes:** lista com status, pausar/reativar/remover, receita estimada
- **Histórico:** registro de todos os boletins enviados (entregas/falhas)

## Arquitetura

```
Flask (app.py)
 ├─ /            jornal.html      (público)
 ├─ /assinar     assinar.html     (público)
 ├─ /login       login.html
 ├─ /painel      painel.html      (admin, sessão)
 ├─ API REST     /api/*           (rotas admin protegidas)
 ├─ db.py        SQLite: usuarios, assinantes, envios
 ├─ fontes.py    RSS + GNews + NewsData (com imagens)
 ├─ filtro.py    seleção de notícias de engenharia
 ├─ whatsapp.py  envio via uazapi (multi-destino)
 └─ agendador    thread de envio diário automático
```

O envio diário vai para o **número principal + todos os assinantes ativos**,
e fica registrado no histórico.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

Abra `http://localhost:5000`. Na primeira execução são criados o banco
(`engnews.db`), a configuração (`settings.json`) e o usuário admin.

## Configurar o WhatsApp (uazapi)

1. Crie uma instância no uazapi e conecte seu WhatsApp pelo QR Code.
2. No painel → **Configurações**, cole a URL e o token da instância
   e o número principal de destino.
3. Aba **Envio** → "Testar conexão WhatsApp".

## Envio 100% na nuvem (opcional)

`python main.py` roda o pipeline por linha de comando — o workflow
`.github/workflows/diario.yml` usa isso para enviar todo dia às 08:00 (Brasília)
sem PC ligado. Cadastre os secrets `UAZAPI_URL`, `UAZAPI_TOKEN`, `WHATS_DESTINO`
no repositório do GitHub.

> Nota: o banco de assinantes é local (SQLite). No GitHub Actions, o envio vai
> apenas para o número principal — para assinantes na nuvem, hospede o app
> (ex.: Render/Railway) ou mantenha o painel rodando.

## Segurança
- Senhas com hash (Werkzeug) · sessões assinadas
- Rotas de admin protegidas (401/redirect)
- `settings.json`, `engnews.db`, `.env` e `.secret_key` fora do Git
