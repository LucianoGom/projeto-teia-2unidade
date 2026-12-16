import re
import unicodedata
from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import config

NAO_INFORMADO = "Não informado no edital"
LARGURA_UTIL = A4[0] - 4 * cm

_base = getSampleStyleSheet()["Normal"]
TITULO = ParagraphStyle("titulo", parent=_base, fontName="Helvetica-Bold",
                        fontSize=18, leading=22, spaceAfter=4)
SECAO = ParagraphStyle("secao", parent=_base, fontName="Helvetica-Bold", fontSize=12,
                       leading=15, spaceBefore=12, spaceAfter=4,
                       textColor=colors.HexColor("#1f3a5f"))
CORPO = ParagraphStyle("corpo", parent=_base, fontSize=10, leading=14)
PEQUENO = ParagraphStyle("pequeno", parent=_base, fontSize=8.5, leading=11,
                         textColor=colors.HexColor("#555555"))
ITEM = ParagraphStyle("item", parent=CORPO, leftIndent=14, bulletIndent=2, spaceAfter=2)

# status -> (rótulo da seção, cor, tipo de marca desenhada na caixinha)
STATUS = {
    "confirmar": ("A confirmar", "#9a6700", "vazia"),
    "nao_atende": ("Não atende", "#b3261e", "x"),
    "atende": ("Atende", "#1b7f3b", "check"),
    "nao_se_aplica": ("Não se aplica ao perfil", "#666666", "traco"),
}

_SUBSTITUICOES = {
    "≥": ">=", "≤": "<=", "→": "->", "‑": "-", "\u202f": " ", "\u200b": "",
}


# Utilitários

def _t(valor) -> str:
    texto = "" if valor is None else str(valor)
    for origem, destino in _SUBSTITUICOES.items():
        texto = texto.replace(origem, destino)
    texto = texto.encode("cp1252", errors="replace").decode("cp1252")
    return escape(texto).replace("\n", "<br/>")


def _como_lista(valor) -> list:
    if not valor:
        return []
    return valor if isinstance(valor, list) else [valor]


def nome_pdf(tipo: str, edital: str, nivel: str = "") -> str:
    base = "_".join(p for p in (tipo, Path(edital).stem, nivel) if p)
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", base).strip("._")[:80]
    return f"{base or 'documento'}.pdf"


def salvar_pdf(conteudo: bytes, nome: str) -> Path:
    config.SAIDAS_DIR.mkdir(parents=True, exist_ok=True)
    destino = config.SAIDAS_DIR / Path(nome).name
    destino.write_bytes(conteudo)
    return destino


# Blocos de layout

def _rodape(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm,
                      "BolsaCheck - resultado preliminar gerado por IA. Confirme no edital oficial.")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def _construir(story: list, titulo_doc: str) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm, title=titulo_doc, author="BolsaCheck",
    )
    doc.build(story, onFirstPage=_rodape, onLaterPages=_rodape)
    return buf.getvalue()


def _cabecalho(titulo: str, edital: str, nivel: str) -> list:
    return [
        Paragraph(_t(titulo), TITULO),
        Paragraph(
            f"Edital: <b>{_t(Path(edital).stem)}</b> &nbsp;|&nbsp; Nível: <b>{_t(nivel)}</b> "
            f"&nbsp;|&nbsp; Gerado em {date.today():%d/%m/%Y}",
            PEQUENO,
        ),
        Spacer(1, 8),
    ]


def _aviso() -> Table:
    texto = Paragraph(
        "<b>Resultado preliminar gerado por IA.</b> O BolsaCheck interpreta o edital e confere "
        "requisitos formais; não estima chances de aprovação nem de bolsa. "
        "Confirme sempre as informações no edital oficial.",
        PEQUENO,
    )
    tabela = Table([[texto]], colWidths=[LARGURA_UTIL])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff6d6")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e0c36a")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tabela


def _secao_texto(titulo: str, valor) -> list:
    texto = "\n".join(str(v) for v in _como_lista(valor)).strip()
    return [
        Paragraph(_t(titulo), SECAO),
        Paragraph(_t(texto) if texto else f"<i>{NAO_INFORMADO}</i>", CORPO),
    ]


def _secao_lista(titulo: str, itens) -> list:
    itens = _como_lista(itens)
    bloco = [Paragraph(_t(titulo), SECAO)]
    if not itens:
        bloco.append(Paragraph(f"<i>{NAO_INFORMADO}</i>", CORPO))
    for item in itens:
        bloco.append(Paragraph(_t(item), ITEM, bulletText="•"))
    return bloco


def _estilo_tabela() -> TableStyle:
    return TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.lightgrey),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ])


def _secao_prazos(prazos) -> list:
    prazos = _como_lista(prazos)
    bloco = [Paragraph("Prazos", SECAO)]
    if not prazos:
        bloco.append(Paragraph(f"<i>{NAO_INFORMADO}</i>", CORPO))
        return bloco
    linhas = []
    for p in prazos:
        if isinstance(p, dict):
            linhas.append([Paragraph(f"<b>{_t(p.get('evento', ''))}</b>", CORPO),
                           Paragraph(_t(p.get("data", "")), CORPO)])
        else:
            linhas.append([Paragraph(_t(p), CORPO), ""])
    tabela = Table(linhas, colWidths=[LARGURA_UTIL * 0.55, LARGURA_UTIL * 0.45])
    tabela.setStyle(_estilo_tabela())
    bloco.append(tabela)
    return bloco


def _tabela_checklist(linhas: list) -> Table:
    tabela = Table(linhas, colWidths=[0.9 * cm, LARGURA_UTIL - 0.9 * cm])
    tabela.setStyle(_estilo_tabela())
    return tabela


class _Marca(Flowable):

    def __init__(self, tipo: str, cor: str, tam: float = 10):
        super().__init__()
        self.tipo, self.cor, self.tam = tipo, colors.HexColor(cor), tam

    def wrap(self, largura, altura):
        return self.tam, self.tam

    def draw(self):
        c, t = self.canv, self.tam
        c.setStrokeColor(self.cor)
        c.setLineWidth(1)
        c.rect(0, 0, t, t)
        c.setLineWidth(1.6)
        if self.tipo == "check":
            c.line(2, t * 0.5, t * 0.4, 2)
            c.line(t * 0.4, 2, t - 2, t - 2)
        elif self.tipo == "x":
            c.line(2, 2, t - 2, t - 2)
            c.line(2, t - 2, t - 2, 2)
        elif self.tipo == "traco":
            c.line(2, t / 2, t - 2, t / 2)


def _linha_item(item: dict, cor: str, tipo: str) -> list:
    paginas = ", ".join(str(p) for p in _como_lista(item.get("paginas")))
    justificativa = re.sub(r"\s*\(p\.[^)]*\)", "", item.get("justificativa") or "").strip()
    texto = f"<b>{_t(item.get('requisito', ''))}</b>"
    if justificativa:
        texto += f"<br/>{_t(justificativa)}"
    if paginas:
        texto += f" <font color='#777777'>(p. {_t(paginas)})</font>"
    return [_Marca(tipo, cor), Paragraph(texto, CORPO)]


# PDFs

def gerar_pdf_resumo(resumo: dict, edital: str, nivel: str = "Mestrado") -> bytes:
    story = _cabecalho("Resumo do edital", edital, nivel) + [_aviso()]
    story += _secao_texto("Instituição", resumo.get("instituicao"))
    story += _secao_texto("Programa", resumo.get("programa"))
    story += _secao_texto("Modalidades e bolsas", resumo.get("modalidades_bolsas"))
    story += _secao_lista("Requisitos", resumo.get("requisitos"))
    story += _secao_lista("Documentação necessária", resumo.get("documentos"))
    story += _secao_prazos(resumo.get("prazos"))
    story += _secao_lista("Critérios de seleção", resumo.get("criterios_selecao"))
    story += _secao_lista("Outras informações", resumo.get("outras_informacoes"))
    return _construir(story, f"Resumo - {Path(edital).stem}")


def gerar_pdf_checklist(compat: dict, edital: str, nivel: str = "Mestrado",
                        resumo: dict | None = None) -> bytes:
    itens = [i for i in compat.get("itens", []) if isinstance(i, dict)]
    if not itens:
        raise ValueError("A análise não tem itens para montar o checklist.")

    story = _cabecalho("Checklist de compatibilidade", edital, nivel) + [_aviso()]

    contagem = {k: sum(1 for i in itens if i.get("status") == k) for k in STATUS}
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        " · ".join(f"{STATUS[k][0]}: <b>{contagem[k]}</b>" for k in STATUS), CORPO))

    for chave, (rotulo, cor, tipo) in STATUS.items():
        grupo = [i for i in itens if i.get("status") == chave]
        if not grupo:
            continue
        story.append(Paragraph(f"{_t(rotulo)} ({len(grupo)})", SECAO))
        story.append(_tabela_checklist(
            [_linha_item(i, cor, tipo) for i in grupo]))

    if resumo:
        docs = _como_lista(resumo.get("documentos"))
        if docs:
            story.append(Paragraph("Documentos para reunir", SECAO))
            story.append(_tabela_checklist(
                [[_Marca("vazia", "#444444"), Paragraph(_t(d), CORPO)]
                 for d in docs]))
        if _como_lista(resumo.get("prazos")):
            story += _secao_prazos(resumo.get("prazos"))

    return _construir(story, f"Checklist - {Path(edital).stem}")