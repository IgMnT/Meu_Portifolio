"""Gera os currículos em PDF do portfólio (PT e EN) com ReportLab.

Uso (na raiz do repositório):
    pip install reportlab
    python curriculo/gerar_curriculo.py [pasta_de_saida]

Grava `curriculo-igor-monteiro.pdf` e `resume-igor-monteiro.pdf` na raiz
(ou na pasta indicada).
Cada currículo precisa caber em uma página A4. Se não couber, o script
aplica, nesta ordem e só o necessário, os cortes definidos em CORTES:
(a) remove o projeto "Painel Gerencial de Delivery";
(b) reduz a Formação Cientista de Dados a nome, carga horária e período.

Fonte: Carlito (metricamente compatível com Calibri, licença OFL, em
curriculo/fonts/).
"""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent

pdfmetrics.registerFont(TTFont("Carlito-Regular", str(AQUI / "fonts" / "Carlito-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Carlito-Bold", str(AQUI / "fonts" / "Carlito-Bold.ttf")))
pdfmetrics.registerFontFamily("Carlito", normal="Carlito-Regular", bold="Carlito-Bold",
                              italic="Carlito-Regular", boldItalic="Carlito-Bold")

AZUL = HexColor("#1f3a5f")
CINZA = HexColor("#444444")
# O frame do ReportLab soma 6 pt de padding interno: o texto começa em 51,35 pt
# da borda (esquerda/direita) e o topo da página fica igual ao das versões anteriores.
# A margem de baixo (25 + 6 pt, ~11 mm) é menor que a de cima para o currículo em
# português caber em uma página com os cortes (a) e (b).
MARGEM_X = 45.354
MARGEM_TOPO = 36.9
MARGEM_BASE = 25.0
LEADING = 11.875  # 9,5 pt x 1,25

ESTILOS = {
    "nome": ParagraphStyle("nome", fontName="Carlito-Bold", fontSize=20, leading=23, textColor=AZUL),
    "titulo": ParagraphStyle("titulo", fontName="Carlito-Bold", fontSize=11, leading=13.5, textColor=CINZA),
    "contato": ParagraphStyle("contato", fontName="Carlito-Regular", fontSize=9, leading=12, textColor=CINZA),
    "secao": ParagraphStyle("secao", fontName="Carlito-Bold", fontSize=11, leading=13.2, textColor=AZUL,
                            spaceBefore=7.0),
    "corpo": ParagraphStyle("corpo", fontName="Carlito-Regular", fontSize=9.5, leading=LEADING),
    "entrada": ParagraphStyle("entrada", fontName="Carlito-Regular", fontSize=9.5, leading=LEADING,
                              spaceBefore=3.0),
    "bullet": ParagraphStyle("bullet", fontName="Carlito-Regular", fontSize=9.5, leading=LEADING,
                             leftIndent=10, bulletIndent=0, bulletFontName="Helvetica",
                             bulletFontSize=8.5, bulletColor=CINZA),
}


class Regua(Flowable):
    """Linha fina azul sob o título de cada seção."""

    def __init__(self, espaco_antes=0.85, espaco_depois=3.05):
        super().__init__()
        self.espaco_antes = espaco_antes
        self.espaco_depois = espaco_depois

    def wrap(self, largura, altura):
        self.largura = largura
        return largura, self.espaco_antes + self.espaco_depois

    def draw(self):
        self.canv.setStrokeColor(AZUL)
        self.canv.setLineWidth(0.6)
        y = self.espaco_depois
        self.canv.line(0, y, self.largura, y)


def link(url, texto):
    return f'<a href="{url}" color="#1f3a5f">{texto}</a>'


def montar(c, cortes):
    """Monta a lista de flowables a partir do conteúdo `c` de um idioma."""
    e = ESTILOS
    story = [
        Paragraph(c["nome"], e["nome"]),
        Paragraph(c["titulo"], e["titulo"]),
        Paragraph(c["contato"], e["contato"]),
        Paragraph(" · ".join(link(u, t) for u, t in c["links"]), e["contato"]),
    ]

    def secao(titulo):
        story.append(Paragraph(titulo, e["secao"]))
        story.append(Regua())

    def bullets(itens, primeiro_espaco=1.0):
        for i, texto in enumerate(itens):
            estilo = e["bullet"]
            if i == 0 and primeiro_espaco:
                estilo = ParagraphStyle("b0", parent=estilo, spaceBefore=primeiro_espaco)
            story.append(Paragraph(texto, estilo, bulletText="•"))

    secao(c["sec_resumo"])
    story.append(Paragraph(c["resumo"], e["corpo"]))

    secao(c["sec_experiencia"])
    exp = c["experiencia"]
    story.append(Paragraph(f"<b>{exp['cargo']}</b> · {exp['local']}", e["corpo"]))
    bullets(exp["itens"])

    secao(c["sec_projetos"])
    primeiro = True
    for p in c["projetos"]:
        if p.get("corte") == "a" and "a" in cortes:
            continue
        estilo = e["corpo"] if primeiro else e["entrada"]
        story.append(Paragraph(f"<b>{p['titulo']}</b> · {link(p['url'], p['url_texto'])}", estilo))
        bullets(p["itens"])
        primeiro = False

    secao(c["sec_habilidades"])
    bullets(c["habilidades"], primeiro_espaco=0)

    secao(c["sec_formacao"])
    for i, f in enumerate(c["formacao"]):
        texto = f["texto_curto"] if ("b" in cortes and "texto_curto" in f) else f["texto"]
        story.append(Paragraph(texto, e["corpo"] if i == 0 else e["entrada"]))
    return story


def gerar(c, destino):
    cortes = []
    for proximo in [None] + CORTES:
        if proximo:
            cortes.append(proximo)
        paginas = []
        doc = SimpleDocTemplate(
            str(destino), pagesize=A4, leftMargin=MARGEM_X, rightMargin=MARGEM_X,
            topMargin=MARGEM_TOPO, bottomMargin=MARGEM_BASE, title=c["pdf_titulo"],
            author="Igor Monteiro Magro",
        )
        doc.build(montar(c, cortes), onFirstPage=lambda cv, d: paginas.append(1),
                  onLaterPages=lambda cv, d: paginas.append(1))
        if len(paginas) == 1:
            return cortes
    raise SystemExit(f"{destino.name}: não coube em uma página nem com todos os cortes ({cortes})")


CORTES = ["a", "b"]

PT = {
    "pdf_titulo": "Currículo — Igor Monteiro Magro",
    "nome": "Igor Monteiro Magro",
    "titulo": "Engenharia de Dados | Machine Learning | Infraestrutura em Kubernetes",
    "contato": "Campos dos Goytacazes/RJ · disponível para remoto e híbrido · (22) 99992-0308 · igormagro@live.com",
    "links": [
        ("https://www.linkedin.com/in/igor-monteiro-magro/", "linkedin.com/in/igor-monteiro-magro"),
        ("https://github.com/IgMnT", "github.com/IgMnT"),
        ("https://igmnt.github.io/Meu_Portifolio/", "igmnt.github.io/Meu_Portifolio"),
    ],
    "sec_resumo": "RESUMO",
    "resumo": (
        "Formando em Engenharia da Computação (IFF) com 2 anos de experiência em TI no setor público, construindo "
        "pipelines de dados e serviços em produção com <b>Python, SQL, PostgreSQL, Docker, Kubernetes e Argo CD</b>. "
        "Experiência em ingestão e observabilidade de logs (OpenTelemetry, Grafana Loki, Grafana) e em machine "
        "learning aplicado: no TCC, detectores de anomalias treinados sobre 70 milhões de registros de rede "
        "identificaram 96% dos ataques que o firewall não detectou. Inglês avançado. Busco vaga de Engenharia de "
        "Dados, Engenharia de ML ou Ciência de Dados."
    ),
    "sec_experiencia": "EXPERIÊNCIA",
    "experiencia": {
        "cargo": "Estagiário de TI — Infraestrutura e Dados",
        "local": "Prefeitura Municipal de Campos dos Goytacazes (CIDAC) · ago/2024 – out/2026",
        "itens": [
            "Construí um pipeline de dados em produção para relatórios DMARC (IMAP → parse de XML → PostgreSQL), "
            "executado como CronJob no Kubernetes com entrega via GitOps (GitLab CI, Kustomize, Argo CD, Sealed "
            "Secrets), substituindo um serviço pago.",
            "Criei dashboard no Metabase que monitora ~85 mil e-mails em 4 dias com 99,88% de conformidade DMARC e "
            "revelou alinhamento DKIM em 0%, orientando a correção da política de e-mail.",
            "Desenvolvi API assíncrona em FastAPI, SQLAlchemy e PostgreSQL que centraliza os MACs bloqueados pelos "
            "firewalls MikroTik, com histórico auditável e scripts RouterOS de sincronização, trocando o desbloqueio "
            "por chamado por autoatendimento via Rundeck.",
            "Implantei a coleta de logs de rede com OpenTelemetry, Promtail, Grafana Loki e Grafana para os "
            "roteadores MikroTik das unidades municipais.",
            "Desenvolvi pipeline de logs de eventos do Active Directory (.evtx → Loki + PostgreSQL) para auditoria "
            "de login e logoff, e coleta de logs do servidor de e-mail Zimbra.",
            "Versionei e automatizei o deploy de serviços da infraestrutura com Docker, Kubernetes e Argo CD em "
            "nuvem privada (CloudStack).",
        ],
    },
    "sec_projetos": "PROJETOS",
    "projetos": [
        {
            "titulo": "Detecção de Anomalias em Logs de Rede (TCC, nota máxima)",
            "url": "https://github.com/IgMnT/mikrotik-anomaly-detection",
            "url_texto": "github.com/IgMnT/mikrotik-anomaly-detection",
            "itens": [
                "Stack de observabilidade (OpenTelemetry, Loki, Grafana) coletou 70 milhões de registros de firewall "
                "em uma semana; laboratório em Docker gerou ataques rotulados como ground truth.",
                "Detectores não supervisionados (LOF, DBSCAN, One-Class SVM, Isolation Forest) com Polars, "
                "scikit-learn e cuML (GPU): o LOF detectou 96% de 25 ataques lentos e distribuídos que as regras do "
                "firewall não detectaram.",
                "Serviço de inferência em tempo quase real gera alertas com latência mediana de ~7 minutos.",
            ],
        },
        {
            "titulo": "Back-end Distribuído para Processamento de Vídeos (acadêmico)",
            "url": "https://github.com/IgMnT/P1-Dev",
            "url_texto": "github.com/IgMnT/P1-Dev",
            "itens": [
                "API em Node.js/Express com workers de conversão (ffmpeg) recebendo jobs por fila durável no RabbitMQ "
                "(AMQP, ack manual, workers concorrentes); padrão Transactional Outbox para consistência entre "
                "PostgreSQL e a fila.",
                "Progresso em tempo real via Redis Pub/Sub e SSE, cache-aside e rate limiting no Redis; ambiente "
                "completo em Docker Compose e nove decisões de arquitetura documentadas em ADR.",
            ],
        },
        {
            "titulo": "Previsão de Cross-Sell de Seguro",
            "url": "https://github.com/IgMnT/Projeto01-PropensaoDeCompra",
            "url_texto": "github.com/IgMnT/Projeto01-PropensaoDeCompra",
            "itens": [
                "Modelo de classificação que ordena clientes por propensão de compra de seguro de saúde, servido por "
                "API REST em Flask com deploy no Render.",
            ],
        },
        {
            "titulo": "Painel Gerencial de Delivery",
            "url": "https://github.com/IgMnT/ProjetoFinalFTC",
            "url_texto": "github.com/IgMnT/ProjetoFinalFTC",
            "corte": "a",
            "itens": [
                "Painel em Streamlit com as métricas de negócio de um marketplace de delivery, publicado na nuvem e "
                "acessível por link.",
            ],
        },
    ],
    "sec_habilidades": "HABILIDADES",
    "habilidades": [
        "<b>Linguagens e dados:</b> Python, SQL, pandas, Polars, PostgreSQL, MySQL, SQLite",
        "<b>Engenharia de dados:</b> ETL/ELT, ingestão via APIs e IMAP, SQLAlchemy, Alembic, Metabase, Streamlit",
        "<b>Mensageria e back-end:</b> RabbitMQ (AMQP), Redis (Pub/Sub, cache, rate limiting), Transactional "
        "Outbox, SSE, Node.js/Express",
        "<b>Em estudo:</b> PySpark, Databricks, Apache Airflow, modelagem dimensional",
        "<b>Machine learning:</b> scikit-learn, cuML (GPU), MLflow, classificação, regressão, clusterização, "
        "detecção de anomalias, validação cruzada, ajuste de hiperparâmetros",
        "<b>Infraestrutura e DevOps:</b> Docker, Docker Compose, Kubernetes, Kustomize, Argo CD, Sealed Secrets, "
        "GitLab CI, GitHub Actions, Linux",
        "<b>Observabilidade:</b> OpenTelemetry, Grafana Loki, Promtail, Grafana · <b>APIs:</b> FastAPI, Flask, REST",
        "<b>Ferramentas:</b> Git, GitHub, GitLab, assistentes de código com IA (Claude Code)",
    ],
    "sec_formacao": "FORMAÇÃO E IDIOMAS",
    "formacao": [
        {"texto": "<b>Bacharelado em Engenharia da Computação</b> · Instituto Federal Fluminense (IFF) · "
                  "conclusão em 2026"},
        {
            "texto": "<b>Formação Cientista de Dados</b> · Comunidade DS · ~300 h · 2024–2025 — Fundamentos de "
                     "Machine Learning, SQL do Básico ao Avançado, Ciência de Dados em Produção, Ciência de Dados "
                     "na AWS e no GCP, Métricas de Negócio e projetos de clusterização, classificação e regressão",
            "texto_curto": "<b>Formação Cientista de Dados</b> · Comunidade DS · ~300 h · 2024–2025",
        },
        {"texto": "<b>Idiomas:</b> Português nativo · Inglês avançado (leitura técnica fluente e conversação) · "
                  "Alemão intermediário"},
    ],
}

EN = {
    "pdf_titulo": "Resume — Igor Monteiro Magro",
    "nome": "Igor Monteiro Magro",
    "titulo": "Data Engineering | Machine Learning | Kubernetes Infrastructure",
    "contato": "Campos dos Goytacazes, Brazil · Open to remote · +55 22 99992-0308 · igormagro@live.com",
    "links": [
        ("https://www.linkedin.com/in/igor-monteiro-magro/", "linkedin.com/in/igor-monteiro-magro"),
        ("https://github.com/IgMnT", "github.com/IgMnT"),
        ("https://igmnt.github.io/Meu_Portifolio/en/", "igmnt.github.io/Meu_Portifolio/en"),
    ],
    "sec_resumo": "SUMMARY",
    "resumo": (
        "Computer Engineering senior (IFF, Brazil) with 2 years of IT experience in the public sector, building "
        "production data pipelines and services with <b>Python, SQL, PostgreSQL, Docker, Kubernetes and Argo CD</b>. "
        "Hands-on with log ingestion and observability (OpenTelemetry, Grafana Loki, Grafana) and applied machine "
        "learning: in my thesis, anomaly detectors trained on 70 million network records caught 96% of the attacks "
        "the firewall missed. Advanced English, intermediate German. Seeking a Data Engineer, ML Engineer or Data "
        "Scientist role."
    ),
    "sec_experiencia": "EXPERIENCE",
    "experiencia": {
        "cargo": "IT Intern — Infrastructure and Data",
        "local": "City Hall of Campos dos Goytacazes, Brazil · Aug 2024 – Oct 2026",
        "itens": [
            "Built a production data pipeline for DMARC reports (IMAP → XML parsing → PostgreSQL), running as a "
            "Kubernetes CronJob with GitOps delivery (GitLab CI, Kustomize, Argo CD, Sealed Secrets), replacing a "
            "paid service.",
            "Created a Metabase dashboard tracking ~85K emails over 4 days at 99.88% DMARC compliance; it revealed "
            "0% DKIM alignment and guided the fix to the email policy.",
            "Developed an async API (FastAPI, SQLAlchemy, PostgreSQL) that centralizes MAC addresses blocked by "
            "MikroTik firewalls, with an auditable history and RouterOS sync scripts, replacing ticket-based "
            "unblocking with self-service through Rundeck.",
            "Deployed network log collection with OpenTelemetry, Promtail, Grafana Loki and Grafana for the MikroTik "
            "routers across municipal sites.",
            "Built an Active Directory event log pipeline (.evtx → Loki + PostgreSQL) for login/logoff audits, plus "
            "log collection for the Zimbra email server.",
            "Versioned and automated infrastructure service deployments with Docker, Kubernetes and Argo CD on a "
            "private cloud (CloudStack).",
        ],
    },
    "sec_projetos": "PROJECTS",
    "projetos": [
        {
            "titulo": "Anomaly Detection in Network Logs (Undergraduate Thesis, highest grade)",
            "url": "https://github.com/IgMnT/mikrotik-anomaly-detection",
            "url_texto": "github.com/IgMnT/mikrotik-anomaly-detection",
            "itens": [
                "Observability stack (OpenTelemetry, Loki, Grafana) collected 70 million firewall records in one "
                "week; a Docker lab generated labeled attacks as ground truth.",
                "Unsupervised detectors (LOF, DBSCAN, One-Class SVM, Isolation Forest) with Polars, scikit-learn and "
                "cuML (GPU): LOF caught 96% of 25 low-and-slow distributed attacks that the firewall rules missed.",
                "Near-real-time inference service raises alerts with a median latency of ~7 minutes.",
            ],
        },
        {
            "titulo": "Distributed Back-end for Video Processing (academic)",
            "url": "https://github.com/IgMnT/P1-Dev",
            "url_texto": "github.com/IgMnT/P1-Dev",
            "itens": [
                "Node.js/Express API with ffmpeg conversion workers consuming jobs from a durable RabbitMQ queue "
                "(AMQP, manual ack, competing consumers); Transactional Outbox pattern for consistency between "
                "PostgreSQL and the queue.",
                "Real-time progress through Redis Pub/Sub and SSE, cache-aside and rate limiting in Redis; full "
                "environment in Docker Compose and nine architecture decisions documented as ADRs.",
            ],
        },
        {
            "titulo": "Health Insurance Cross-Sell Prediction",
            "url": "https://github.com/IgMnT/Projeto01-PropensaoDeCompra",
            "url_texto": "github.com/IgMnT/Projeto01-PropensaoDeCompra",
            "itens": [
                "Classification model that ranks customers by propensity to buy health insurance, served through a "
                "Flask REST API deployed on Render.",
            ],
        },
        {
            "titulo": "Food Delivery Business Dashboard",
            "url": "https://github.com/IgMnT/ProjetoFinalFTC",
            "url_texto": "github.com/IgMnT/ProjetoFinalFTC",
            "corte": "a",
            "itens": [
                "Streamlit dashboard with the business metrics of a food delivery marketplace, deployed to the cloud "
                "and shared by public link.",
            ],
        },
    ],
    "sec_habilidades": "SKILLS",
    "habilidades": [
        "<b>Languages and data:</b> Python, SQL, pandas, Polars, PostgreSQL, MySQL, SQLite",
        "<b>Data engineering:</b> ETL/ELT, ingestion from APIs and IMAP, SQLAlchemy, Alembic, Metabase, Streamlit",
        "<b>Messaging and back-end:</b> RabbitMQ (AMQP), Redis (Pub/Sub, caching, rate limiting), Transactional "
        "Outbox, SSE, Node.js/Express",
        "<b>Currently learning:</b> PySpark, Databricks, Apache Airflow, dimensional modeling",
        "<b>Machine learning:</b> scikit-learn, cuML (GPU), MLflow, classification, regression, clustering, "
        "anomaly detection, cross-validation, hyperparameter tuning",
        "<b>Infrastructure and DevOps:</b> Docker, Docker Compose, Kubernetes, Kustomize, Argo CD, Sealed Secrets, "
        "GitLab CI, GitHub Actions, Linux",
        "<b>Observability:</b> OpenTelemetry, Grafana Loki, Promtail, Grafana · <b>APIs:</b> FastAPI, Flask, REST",
        "<b>Tools:</b> Git, GitHub, GitLab, AI coding assistants (Claude Code)",
    ],
    "sec_formacao": "EDUCATION AND LANGUAGES",
    "formacao": [
        {"texto": "<b>B.Sc. in Computer Engineering</b> · Instituto Federal Fluminense (IFF), Brazil · "
                  "expected 2026"},
        {
            "texto": "<b>Data Scientist Program</b> · Comunidade DS · ~300 h · 2024–2025 — Machine Learning "
                     "Fundamentals, SQL, Data Science in Production, Data Science on AWS and GCP, Business Metrics, "
                     "and clustering, classification and regression projects",
            "texto_curto": "<b>Data Scientist Program</b> · Comunidade DS · ~300 h · 2024–2025",
        },
        {"texto": "<b>Languages:</b> Portuguese (native) · English (advanced, professional working proficiency) · "
                  "German (intermediate)"},
    ],
}


if __name__ == "__main__":
    import sys

    # Pasta de saída opcional (padrão: raiz do repositório), útil para conferir antes de substituir.
    saida = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ
    for conteudo, nome in [(PT, "curriculo-igor-monteiro.pdf"), (EN, "resume-igor-monteiro.pdf")]:
        destino = saida / nome
        cortes = gerar(conteudo, destino)
        print(f"{nome}: 1 página; cortes aplicados: {', '.join(cortes) if cortes else 'nenhum'}")
