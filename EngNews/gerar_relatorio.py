# -*- coding: utf-8 -*-
"""
Gera o relatório acadêmico do projeto IFMG News em PDF.
Rode com: python gerar_relatorio.py
Saída: Relatorio_IFMGNews.pdf
"""

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, FrameBreak, Image, NextPageTemplate,
                                 PageBreak, PageTemplate, Paragraph, Frame,
                                 Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

VERDE = colors.HexColor("#2fa241")
VERDE_ESCURO = colors.HexColor("#1f7a2f")
VERMELHO = colors.HexColor("#c8191e")
CINZA = colors.HexColor("#4a4a4a")
CINZA_CLARO = colors.HexColor("#eeeeee")

LOGO = "logoifmg.png"
SAIDA = "Relatorio_IFMGNews.pdf"

# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------
base = getSampleStyleSheet()

estilos = {
    "capa_instituicao": ParagraphStyle(
        "capa_instituicao", parent=base["Normal"], fontName="Helvetica-Bold",
        fontSize=13, alignment=TA_CENTER, textColor=colors.black, leading=17,
    ),
    "capa_curso": ParagraphStyle(
        "capa_curso", parent=base["Normal"], fontName="Helvetica",
        fontSize=11.5, alignment=TA_CENTER, textColor=CINZA, leading=15,
    ),
    "capa_titulo": ParagraphStyle(
        "capa_titulo", parent=base["Normal"], fontName="Helvetica-Bold",
        fontSize=22, alignment=TA_CENTER, textColor=VERDE_ESCURO, leading=27,
        spaceBefore=10,
    ),
    "capa_subtitulo": ParagraphStyle(
        "capa_subtitulo", parent=base["Normal"], fontName="Helvetica-Oblique",
        fontSize=12.5, alignment=TA_CENTER, textColor=CINZA, leading=16,
    ),
    "capa_autor": ParagraphStyle(
        "capa_autor", parent=base["Normal"], fontName="Helvetica",
        fontSize=11.5, alignment=TA_CENTER, leading=16,
    ),
    "capa_rodape": ParagraphStyle(
        "capa_rodape", parent=base["Normal"], fontName="Helvetica",
        fontSize=11, alignment=TA_CENTER, textColor=CINZA, leading=15,
    ),
    "h1": ParagraphStyle(
        "h1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=15,
        textColor=colors.white, backColor=VERDE, spaceBefore=18, spaceAfter=12,
        leftIndent=8, borderPadding=(6, 6, 6, 6), leading=19,
    ),
    "h1_sem_toc": ParagraphStyle(
        "h1_sem_toc", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=15,
        textColor=colors.white, backColor=VERDE, spaceBefore=18, spaceAfter=12,
        leftIndent=8, borderPadding=(6, 6, 6, 6), leading=19,
    ),
    "h2": ParagraphStyle(
        "h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12.5,
        textColor=VERDE_ESCURO, spaceBefore=14, spaceAfter=6, leading=16,
        borderWidth=0, borderColor=VERDE, borderPadding=0,
    ),
    "corpo": ParagraphStyle(
        "corpo", parent=base["Normal"], fontName="Helvetica", fontSize=10.3,
        alignment=TA_JUSTIFY, leading=15, spaceAfter=8,
    ),
    "item": ParagraphStyle(
        "item", parent=base["Normal"], fontName="Helvetica", fontSize=10.3,
        alignment=TA_JUSTIFY, leading=14.5, leftIndent=14, spaceAfter=5,
        bulletIndent=2,
    ),
    "legenda": ParagraphStyle(
        "legenda", parent=base["Normal"], fontName="Helvetica-Oblique", fontSize=9,
        alignment=TA_CENTER, textColor=CINZA, spaceBefore=4, spaceAfter=10,
    ),
    "toc1": ParagraphStyle(
        "toc1", fontName="Helvetica-Bold", fontSize=11.5, leftIndent=0,
        spaceBefore=8, textColor=colors.black,
    ),
    "toc2": ParagraphStyle(
        "toc2", fontName="Helvetica", fontSize=10.3, leftIndent=16,
        spaceBefore=3, textColor=CINZA,
    ),
}


def p(texto, estilo="corpo"):
    return Paragraph(texto, estilos[estilo])


def item(texto):
    return Paragraph(f"•&nbsp;&nbsp;{texto}", estilos["item"])


def tabela(dados, larguras=None, cabecalho=True):
    t = Table(dados, colWidths=larguras, hAlign="LEFT")
    estilo = [
        ("FONTSIZE", (0, 0), (-1, -1), 9.3),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#cccccc")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1 if cabecalho else 0), (-1, -1), [colors.white, CINZA_CLARO]),
    ]
    if cabecalho:
        estilo += [
            ("BACKGROUND", (0, 0), (-1, 0), VERDE_ESCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    t.setStyle(TableStyle(estilo))
    return t


# ---------------------------------------------------------------------------
# Documento com numeração de página e sumário (TOC) de duas passagens
# ---------------------------------------------------------------------------
class Documento(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            texto = flowable.getPlainText()
            if flowable.style.name == "h1":
                self.notify("TOCEntry", (0, texto, self.page))
            elif flowable.style.name == "h2":
                self.notify("TOCEntry", (1, texto, self.page))


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(CINZA)
    canvas.drawString(2 * cm, 1.3 * cm, "IFMG News — Relatório do Projeto de Extensão")
    canvas.drawRightString(A4[0] - 2 * cm, 1.3 * cm, f"Página {doc.page}")
    canvas.setStrokeColor(VERDE)
    canvas.setLineWidth(1.2)
    canvas.line(2 * cm, 1.6 * cm, A4[0] - 2 * cm, 1.6 * cm)
    canvas.restoreState()


def capa(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(VERDE)
    canvas.rect(0, A4[1] - 0.5 * cm, A4[0], 0.5 * cm, stroke=0, fill=1)
    canvas.setFillColor(VERMELHO)
    canvas.rect(0, 0, A4[0], 0.3 * cm, stroke=0, fill=1)
    canvas.restoreState()


doc = Documento(SAIDA, pagesize=A4,
                 topMargin=2.2 * cm, bottomMargin=2.2 * cm,
                 leftMargin=2.3 * cm, rightMargin=2.3 * cm)

frame_normal = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
doc.addPageTemplates([
    PageTemplate(id="Capa", frames=[frame_normal], onPage=capa),
    PageTemplate(id="Normal", frames=[frame_normal], onPage=rodape),
])

story = []

# ============================================================================
# CAPA
# ============================================================================
story.append(NextPageTemplate("Normal"))
story.append(Spacer(1, 1.6 * cm))
story.append(Image(LOGO, width=7.5 * cm, height=7.5 * cm * (132 / 320)))
story.append(Spacer(1, 0.9 * cm))
story.append(p("INSTITUTO FEDERAL DE MINAS GERAIS", "capa_instituicao"))
story.append(p("CAMPUS BETIM", "capa_instituicao"))
story.append(Spacer(1, 0.4 * cm))
story.append(p("Curso Superior de Engenharia de Controle e Automação", "capa_curso"))
story.append(p("Unidade Curricular de Extensão", "capa_curso"))
story.append(Spacer(1, 2.6 * cm))
story.append(p("IFMG NEWS", "capa_titulo"))
story.append(p(
    "Sistema Automatizado de Curadoria e Distribuição Diária de "
    "Notícias de Engenharia via WhatsApp", "capa_subtitulo"))
story.append(Spacer(1, 2.8 * cm))
story.append(p("<b>Autores:</b>", "capa_autor"))
story.append(p("Lucas Lima Campos Almeida — RA: 0120613", "capa_autor"))
story.append(p("Renato Moura Constant — RA: 0076856", "capa_autor"))
story.append(Spacer(1, 0.6 * cm))
story.append(p("<b>Professor orientador:</b> Virgil", "capa_autor"))
story.append(Spacer(1, 3.2 * cm))
story.append(p("Betim — MG", "capa_rodape"))
story.append(p("23 de julho de 2026", "capa_rodape"))
story.append(PageBreak())

# ============================================================================
# SUMÁRIO
# ============================================================================
story.append(p("SUMÁRIO", "h1_sem_toc"))
toc = TableOfContents()
toc.levelStyles = [estilos["toc1"], estilos["toc2"]]
story.append(toc)
story.append(PageBreak())

# ============================================================================
# 1. INTRODUÇÃO
# ============================================================================
story.append(p("1. INTRODUÇÃO", "h1"))
story.append(p(
    "Este relatório descreve o desenvolvimento do <b>IFMG News</b>, um sistema "
    "automatizado de curadoria e distribuição diária de notícias voltadas à área "
    "de engenharia, produzido como Unidade Curricular de Extensão do curso de "
    "Engenharia de Controle e Automação do Instituto Federal de Minas Gerais "
    "(IFMG) — Campus Betim.", "corpo"))
story.append(p(
    "A proposta original de trabalho, apresentada pelo professor orientador, "
    "consistia em desenvolver um sistema capaz de <b>enviar diariamente, via "
    "WhatsApp, notícias filtradas especificamente para o tema de engenharia</b>, "
    "utilizando para isso uma API de notícias ou fontes alternativas — como "
    "portais especializados em automação industrial que, mesmo sem "
    "disponibilizar uma API pública, publicam conteúdo diário através de feeds "
    "RSS. O desafio central estava em (i) identificar fontes de dados "
    "confiáveis e atualizadas sobre engenharia, (ii) filtrar esse conteúdo para "
    "manter apenas o que fosse de fato relevante ao tema, e (iii) viabilizar o "
    "envio automático dessas notícias para o WhatsApp do usuário.", "corpo"))
story.append(p(
    "A partir desse escopo inicial, o projeto foi expandido para um sistema "
    "completo: um jornal digital web com identidade visual própria (IFMG "
    "News), painel administrativo, simulação de um modelo de assinatura paga "
    "e envio automatizado, incorporando conceitos de integração de sistemas, "
    "automação de processos e desenvolvimento full-stack — todos aderentes ao "
    "eixo de formação do curso de Engenharia de Controle e Automação.", "corpo"))

# ============================================================================
# 2. OBJETIVOS
# ============================================================================
story.append(p("2. OBJETIVOS", "h1"))
story.append(p("2.1. Objetivo Geral", "h2"))
story.append(p(
    "Desenvolver um sistema automatizado capaz de coletar, filtrar, "
    "classificar e distribuir diariamente notícias de engenharia, utilizando "
    "fontes públicas de dados (RSS e APIs de notícias) e entregando o conteúdo "
    "por meio do WhatsApp, além de disponibilizar uma interface web no formato "
    "de jornal digital.", "corpo"))
story.append(p("2.2. Objetivos Específicos", "h2"))
for txt in [
    "Levantar e integrar fontes de notícias de engenharia (feeds RSS de portais "
    "especializados e APIs de notícias genéricas);",
    "Implementar um algoritmo de filtragem temática, capaz de reter apenas "
    "conteúdo relevante à engenharia e descartar notícias de outras editorias "
    "(tecnologia geral, entretenimento, política etc.);",
    "Classificar automaticamente as notícias em categorias de engenharia "
    "(Automação, Indústria 4.0, Elétrica &amp; Energia, Mecânica, Civil &amp; "
    "Infraestrutura, Embarcados e Robótica);",
    "Integrar uma API de mensageria para o envio automático do boletim via "
    "WhatsApp, tanto sob demanda quanto em agendamento diário;",
    "Construir uma interface web pública (jornal digital) e uma área "
    "administrativa protegida por autenticação;",
    "Simular um modelo de negócio de assinatura paga, com cadastro de "
    "assinantes e checkout fictício, como forma de explorar a viabilidade de "
    "um produto de informação real;",
    "Aplicar identidade visual institucional do IFMG ao sistema desenvolvido.",
]:
    story.append(item(txt))

# ============================================================================
# 3. JUSTIFICATIVA E UTILIDADE PARA A FORMAÇÃO
# ============================================================================
story.append(p("3. JUSTIFICATIVA E UTILIDADE PARA A FORMAÇÃO", "h1"))
story.append(p(
    "Profissionais e estudantes da área de engenharia frequentemente têm "
    "dificuldade em acompanhar, de forma centralizada e diária, as principais "
    "novidades do setor — automação industrial, indústria 4.0, elétrica, "
    "mecânica, civil e sistemas embarcados —, pois essas informações estão "
    "dispersas em dezenas de portais distintos. O IFMG News resolve esse "
    "problema automatizando a curadoria e entregando o conteúdo já filtrado "
    "diretamente no canal de comunicação mais usado no Brasil, o WhatsApp.", "corpo"))
story.append(p(
    "Do ponto de vista acadêmico, o projeto é especialmente aderente ao curso "
    "de Engenharia de Controle e Automação, pois aplica, na prática, "
    "conceitos centrais da disciplina: <b>automação de processos</b> "
    "(substituição de uma tarefa manual e repetitiva — buscar notícias "
    "diariamente — por um pipeline automatizado), <b>integração de sistemas</b> "
    "(comunicação entre serviços distintos via API REST), <b>lógica de "
    "controle e filtragem de sinais</b> (o algoritmo de classificação "
    "funciona, de forma análoga, como um filtro que separa sinal de ruído "
    "dentro de um grande volume de dados) e <b>arquitetura de sistemas</b> "
    "(divisão em camadas de coleta, processamento, armazenamento e "
    "apresentação).", "corpo"))
story.append(p(
    "Além do valor pedagógico, o sistema tem utilidade prática real: pode ser "
    "usado por estudantes, professores e profissionais do IFMG como um canal "
    "de atualização contínua sobre o setor de engenharia, com baixo esforço "
    "de manutenção e custo operacional próximo de zero (uso de camadas "
    "gratuitas de API e hospedagem).", "corpo"))

# ============================================================================
# 4. METODOLOGIA E DESENVOLVIMENTO
# ============================================================================
story.append(p("4. METODOLOGIA E DESENVOLVIMENTO", "h1"))
story.append(p(
    "O desenvolvimento seguiu um processo iterativo, evoluindo em etapas "
    "sucessivas de incremento de funcionalidades:", "corpo"))
etapas = [
    ["Etapa", "Descrição"],
    ["1. Levantamento de fontes",
     "Pesquisa e validação de feeds RSS de portais de engenharia e automação "
     "industrial (com e sem API pública) e de APIs de notícias genéricas "
     "compatíveis com uso gratuito."],
    ["2. Protótipo de coleta e envio",
     "Implementação do pipeline inicial em Python (coleta → filtro → "
     "formatação → envio via WhatsApp) como script de linha de comando."],
    ["3. Filtro temático",
     "Definição de listas de palavras-chave e de bloqueio para reter apenas "
     "conteúdo de engenharia, com validação manual dos resultados."],
    ["4. Interface web",
     "Construção do painel administrativo (Flask) e, em seguida, do jornal "
     "público com layout de portal de notícias."],
    ["5. Categorização automática",
     "Implementação de um classificador por palavras-chave e fonte, que "
     "organiza as notícias em editorias temáticas."],
    ["6. Modelo de assinatura",
     "Simulação de um fluxo de assinatura paga (R$ 19,90/mês), com checkout, "
     "cadastro de assinantes e envio automático a todos os assinantes ativos."],
    ["7. Identidade visual",
     "Extração da paleta oficial do IFMG a partir do logotipo institucional e "
     "aplicação em todas as páginas do sistema (rebranding para IFMG News)."],
    ["8. Testes e depuração",
     "Validação end-to-end do envio real via WhatsApp e correção de falhas de "
     "classificação identificadas durante os testes (detalhado na Seção 8)."],
]
story.append(tabela(
    [[Paragraph(c, estilos["corpo"]) for c in linha] for linha in etapas],
    larguras=[3.6 * cm, 12.2 * cm]))
story.append(Spacer(1, 6))

# ============================================================================
# 5. ARQUITETURA DO SISTEMA
# ============================================================================
story.append(p("5. ARQUITETURA DO SISTEMA", "h1"))
story.append(p(
    "O sistema foi estruturado em camadas, seguindo um fluxo de "
    "processamento do tipo <i>pipeline</i>, típico de sistemas de automação "
    "de dados:", "corpo"))
story.append(p(
    "<b>Fontes de dados</b> (RSS + APIs) &rarr; <b>Coleta</b> "
    "(<font face='Courier'>fontes.py</font>) &rarr; <b>Filtro e "
    "classificação</b> (<font face='Courier'>filtro.py</font>) &rarr; "
    "<b>Persistência</b> (SQLite + <font face='Courier'>settings.json</font>) "
    "&rarr; <b>Apresentação</b> (jornal web e painel) / <b>Distribuição</b> "
    "(envio via WhatsApp).", "corpo"))
story.append(p("5.1. Módulos do Sistema", "h2"))
modulos = [
    ["Módulo", "Responsabilidade"],
    ["fontes.py", "Coleta de notícias via RSS (feedparser) e APIs externas "
                  "(GNews, NewsData.io); extração de imagem e limpeza de HTML."],
    ["filtro.py", "Filtragem temática (palavras-chave e bloqueio) e "
                  "classificação por categoria de engenharia."],
    ["config.py", "Carregamento e persistência das configurações do sistema "
                  "(settings.json), com suporte a variáveis de ambiente."],
    ["db.py", "Camada de acesso a dados (SQLite): usuários administradores, "
              "assinantes e histórico de envios."],
    ["whatsapp.py", "Integração com a API do uazapi para envio de mensagens."],
    ["main.py", "Orquestração do pipeline completo (uso via linha de comando "
                "e pelo agendador)."],
    ["app.py", "Servidor web (Flask): rotas públicas, autenticação, API REST "
               "e agendador de envio automático diário."],
    ["templates/*.html", "Interfaces: jornal público, página de assinatura, "
                         "login e painel administrativo."],
]
story.append(tabela(
    [[Paragraph(c, estilos["corpo"]) for c in linha] for linha in modulos],
    larguras=[3.6 * cm, 12.2 * cm]))

# ============================================================================
# 6. STACK TECNOLÓGICA
# ============================================================================
story.append(p("6. STACK TECNOLÓGICA", "h1"))
stack = [
    ["Camada", "Tecnologia", "Finalidade"],
    ["Linguagem", "Python 3", "Linguagem principal do backend e dos scripts de automação."],
    ["Framework web", "Flask", "Servidor web, rotas HTTP e API REST."],
    ["Banco de dados", "SQLite", "Persistência de usuários, assinantes e histórico de envios."],
    ["Configuração", "JSON (settings.json)", "Configuração dinâmica editável pelo painel, sem exigir redeploy."],
    ["Frontend", "HTML5, CSS3, JavaScript", "Interfaces do jornal, assinatura, login e painel administrativo."],
    ["Parsing de RSS", "feedparser", "Leitura e interpretação dos feeds RSS das fontes de notícias."],
    ["Requisições HTTP", "requests", "Consumo das APIs externas de notícias e da API de WhatsApp."],
    ["Segurança", "Werkzeug (hash de senha)", "Armazenamento seguro de senha do administrador e controle de sessão."],
    ["Variáveis de ambiente", "python-dotenv", "Gestão de credenciais sensíveis fora do código-fonte."],
    ["Automação/Agendamento", "Thread própria (Python) + GitHub Actions (opcional)", "Disparo diário automático do boletim."],
]
story.append(tabela(
    [[Paragraph(c, estilos["corpo"]) for c in linha] for linha in stack],
    larguras=[3.1 * cm, 4.4 * cm, 8.3 * cm]))

# ============================================================================
# 7. APIS E FONTES DE DADOS
# ============================================================================
story.append(p("7. APIS E FONTES DE DADOS UTILIZADAS", "h1"))
story.append(p("7.1. Fontes RSS de Engenharia", "h2"))
story.append(p(
    "Conforme orientado, priorizaram-se portais especializados que, mesmo "
    "sem API pública documentada, disponibilizam feeds RSS com atualização "
    "diária — solução tecnicamente equivalente a uma API para fins de "
    "consumo automatizado de conteúdo:", "corpo"))
fontes = [
    ["Fonte", "Foco editorial", "Tipo"],
    ["Automação Industrial", "Automação industrial, indústria 4.0", "Focada (100% engenharia)"],
    ["Embarcados", "Sistemas embarcados, eletrônica", "Focada (100% engenharia)"],
    ["Manufatura em Foco", "Manufatura, usinagem, CNC", "Focada (100% engenharia)"],
    ["Indústria 4.0", "Transformação digital industrial", "Focada (100% engenharia)"],
    ["Agência Brasil", "Notícias gerais (governo federal)", "Geral — filtrada por palavra-chave"],
    ["Engenharia É", "Engenharia em geral", "Geral — filtrada por palavra-chave"],
]
story.append(tabela(
    [[Paragraph(c, estilos["corpo"]) for c in linha] for linha in fontes],
    larguras=[4.3 * cm, 7.2 * cm, 4.3 * cm]))
story.append(Spacer(1, 6))
story.append(p("7.2. APIs de Notícias (Complementares e Opcionais)", "h2"))
for txt in [
    "<b>GNews API</b> — API de busca de notícias com suporte a filtragem por "
    "idioma, país e palavra-chave; usada para ampliar a cobertura internacional;",
    "<b>NewsData.io</b> — API alternativa de notícias em tempo real, com "
    "suporte a múltiplos idiomas, usada como segunda fonte complementar.",
]:
    story.append(item(txt))
story.append(p(
    "Ambas são opcionais e desativadas por padrão (o sistema funciona apenas "
    "com RSS); quando uma chave de API é configurada no painel, a fonte é "
    "automaticamente incorporada à coleta.", "corpo"))
story.append(p("7.3. API de Mensageria (WhatsApp)", "h2"))
story.append(p(
    "Para o envio das mensagens, foi utilizada a <b>uazapi</b>, uma API não "
    "oficial de WhatsApp que permite conectar um número real por meio de "
    "leitura de QR Code (de forma equivalente ao WhatsApp Web), sem exigir "
    "aprovação corporativa da Meta — alternativa viável para um projeto "
    "acadêmico, em comparação à API oficial (Meta Cloud API), que exige conta "
    "Business verificada.", "corpo"))

# ============================================================================
# 8. FUNCIONALIDADES IMPLEMENTADAS
# ============================================================================
story.append(p("8. FUNCIONALIDADES IMPLEMENTADAS", "h1"))
story.append(p("8.1. Jornal Digital Público (IFMG News)", "h2"))
for txt in [
    "Capa dinâmica com notícia de destaque (hero), grade de últimas notícias "
    "e seções organizadas por categoria de engenharia;",
    "Classificação automática em sete editorias: Automação, Indústria 4.0, "
    "Elétrica &amp; Energia, Mecânica, Civil &amp; Infraestrutura, Embarcados "
    "e Robótica;",
    "Busca textual e navegação por editoria;",
    "Seção de \"mais lidas\" e compartilhamento direto para o WhatsApp.",
]:
    story.append(item(txt))
story.append(p("8.2. Envio Automatizado via WhatsApp", "h2"))
for txt in [
    "Formatação automática do boletim diário a partir das notícias "
    "selecionadas pelo filtro;",
    "Envio ao número principal configurado e a todos os assinantes ativos;",
    "Agendamento diário configurável (horário definido pelo administrador);",
    "Prévia da mensagem editável manualmente antes do envio, permitindo "
    "personalização pontual do conteúdo.",
]:
    story.append(item(txt))
story.append(p("8.3. Modelo de Assinatura (Simulado)", "h2"))
for txt in [
    "Página de assinatura com plano único de R$ 19,90/mês;",
    "Checkout simulado via PIX (QR Code) ou cartão, para fins de "
    "demonstração acadêmica, sem processamento financeiro real;",
    "Cadastro automático do assinante e envio de mensagem de boas-vindas via "
    "WhatsApp.",
]:
    story.append(item(txt))
story.append(p("8.4. Painel Administrativo", "h2"))
for txt in [
    "Autenticação de administrador (login/senha com hash);",
    "Gestão de fontes RSS, palavras-chave de inclusão e de bloqueio, e "
    "parâmetros de filtragem, todos editáveis sem necessidade de alterar "
    "código;",
    "Gestão de assinantes: cadastro manual, pausa, reativação e remoção;",
    "Histórico de todos os boletins enviados, com taxa de entrega.",
]:
    story.append(item(txt))

# ============================================================================
# 9. RESULTADOS E VALIDAÇÃO
# ============================================================================
story.append(p("9. RESULTADOS E VALIDAÇÃO", "h1"))
story.append(p(
    "O sistema foi validado de ponta a ponta em ambiente local. Em uma "
    "execução típica, o pipeline coleta em torno de <b>100 notícias brutas</b> "
    "a partir das seis fontes RSS configuradas, das quais, após o filtro "
    "temático, entre <b>6 e 9 notícias</b> são selecionadas para o boletim "
    "diário — critério configurável pelo administrador.", "corpo"))
story.append(p(
    "O envio real de mensagens via WhatsApp foi testado e confirmado (retorno "
    "HTTP 200 da API uazapi), tanto para o boletim automático quanto para "
    "mensagens personalizadas editadas manualmente no painel.", "corpo"))
story.append(p("9.1. Refinamento do Algoritmo de Filtragem", "h2"))
story.append(p(
    "Durante os testes, identificou-se uma falha relevante no algoritmo de "
    "filtragem: a palavra-chave <i>\"torno\"</i> (termo de engenharia mecânica, "
    "referente à máquina-ferramenta) era localizada, por comparação de "
    "substring, dentro de palavras não relacionadas — como <i>\"se tornou "
    "atrativo\"</i> — fazendo com que uma notícia sobre índices de violência "
    "urbana fosse indevidamente classificada como conteúdo de engenharia e "
    "chegasse a ocupar a posição de destaque do jornal.", "corpo"))
story.append(p(
    "A correção envolveu duas medidas: (i) a adoção de correspondência por "
    "<b>palavra inteira</b> (expressão regular com delimitação de fronteira "
    "de palavra), eliminando falsos positivos por substring; e (ii) a "
    "exigência de <b>duas ou mais palavras-chave</b> simultâneas para que "
    "notícias de fontes genéricas (não especializadas em engenharia) sejam "
    "aceitas, reduzindo a chance de um termo isolado e incidental aprovar uma "
    "notícia fora do escopo. Após a correção, a manchete e as seções do "
    "jornal passaram a refletir exclusivamente conteúdo de engenharia.", "corpo"))
story.append(p(
    "Esse episódio ilustra, na prática, um princípio central da automação e "
    "do controle de processos: um sistema de filtragem automatizado precisa "
    "ser validado e ajustado iterativamente, pois falhas sutis na lógica de "
    "decisão podem produzir resultados incorretos mesmo quando a arquitetura "
    "geral está correta.", "corpo"))

# ============================================================================
# 10. CONCLUSÃO
# ============================================================================
story.append(p("10. CONCLUSÃO", "h1"))
story.append(p(
    "O projeto IFMG News atendeu integralmente à proposta original — um "
    "sistema de envio diário de notícias de engenharia via WhatsApp, "
    "alimentado por fontes RSS e APIs de notícias — e a superou, evoluindo "
    "para uma plataforma completa que inclui jornal digital, painel "
    "administrativo, classificação automática por categorias e um modelo de "
    "assinatura simulado.", "corpo"))
story.append(p(
    "O desenvolvimento permitiu aplicar, de forma integrada, conhecimentos de "
    "automação de processos, integração de sistemas via API, tratamento e "
    "filtragem de dados, desenvolvimento web full-stack e boas práticas de "
    "depuração e validação de sistemas — competências diretamente alinhadas "
    "à formação em Engenharia de Controle e Automação.", "corpo"))
story.append(p("10.1. Trabalhos Futuros", "h2"))
for txt in [
    "Migração da persistência local (SQLite) para um banco de dados na nuvem "
    "(ex.: Supabase/PostgreSQL) e hospedagem do sistema em plataforma "
    "gratuita (ex.: Railway), permitindo operação contínua sem depender de um "
    "computador ligado;",
    "Substituição da API não oficial de WhatsApp pela API oficial da Meta "
    "(Cloud API), para uso em produção;",
    "Implementação de métricas reais de leitura e engajamento, em substituição "
    "aos indicadores demonstrativos atualmente utilizados na seção de "
    "\"mais lidas\";",
    "Processamento de pagamento real para o modelo de assinatura, caso o "
    "produto venha a ser oferecido externamente ao ambiente acadêmico.",
]:
    story.append(item(txt))

# ============================================================================
# 11. REFERÊNCIAS
# ============================================================================
story.append(p("11. REFERÊNCIAS", "h1"))
refs = [
    "AUTOMAÇÃO INDUSTRIAL. Disponível em: https://www.automacaoindustrial.info. "
    "Acesso em: jul. 2026.",
    "EMBARCADOS. Disponível em: https://www.embarcados.com.br. Acesso em: jul. 2026.",
    "FLASK. The Pallets Projects. Disponível em: https://flask.palletsprojects.com. "
    "Acesso em: jul. 2026.",
    "GNEWS API. Disponível em: https://gnews.io. Acesso em: jul. 2026.",
    "INDÚSTRIA 4.0. Disponível em: https://www.industria40.ind.br. Acesso em: jul. 2026.",
    "INSTITUTO FEDERAL DE MINAS GERAIS (IFMG). Disponível em: "
    "https://www.ifmg.edu.br. Acesso em: jul. 2026.",
    "NEWSDATA.IO. Disponível em: https://newsdata.io. Acesso em: jul. 2026.",
    "PYTHON SOFTWARE FOUNDATION. Python 3 Documentation. Disponível em: "
    "https://docs.python.org/3/. Acesso em: jul. 2026.",
    "UAZAPI. Disponível em: https://docs.uazapi.com. Acesso em: jul. 2026.",
]
for r in sorted(refs):
    story.append(Paragraph(r, ParagraphStyle(
        "ref", parent=estilos["corpo"], leftIndent=0, firstLineIndent=0,
        spaceAfter=8)))

doc.multiBuild(story)
print(f"Relatório gerado: {SAIDA}")
