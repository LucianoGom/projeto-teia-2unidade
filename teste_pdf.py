"""Gera PDFs de exemplo em saidas/ com dados fictícios (não chama o LLM nem a API).

Rodar:  python teste_pdf.py
"""
from services.pdf_saida import gerar_pdf_checklist, gerar_pdf_resumo, nome_pdf, salvar_pdf

EDITAL = "edital_exemplo_2026.pdf"
NIVEL = "Mestrado"

RESUMO = {
    "instituicao": "Universidade Federal Exemplo",
    "programa": "Programa de Pós-Graduação em Computação & Sociedade",
    "modalidades_bolsas": "10 bolsas CAPES de R$ 2.100,00 mensais (p. 2)",
    "requisitos": [
        "Diploma de graduação reconhecido pelo MEC (p. 3)",
        "Nota mínima ≥ 7,0 na prova escrita (p. 4)",
        "Dedicação exclusiva <obrigatória> para bolsistas (p. 5)",
    ],
    "documentos": ["RG e CPF", "Histórico escolar", "Currículo Lattes", "Pré-projeto de pesquisa"],
    "prazos": [
        {"evento": "Inscrições", "data": "12/05/2026 a 27/05/2026"},
        {"evento": "Resultado final", "data": "30/06/2026"},
    ],
    "criterios_selecao": ["Prova escrita (eliminatória)", "Análise do pré-projeto", "Entrevista"],
    "outras_informacoes": [],
}

COMPAT = {
    "itens": [
        {"requisito": "Diploma de graduação", "status": "confirmar",
         "justificativa": "O perfil não informa se possui o diploma.", "paginas": [3]},
        {"requisito": "Inscrição dentro do prazo", "status": "nao_atende",
         "justificativa": "prazo encerrado em 27/05/2026", "paginas": [1, 2]},
        {"requisito": "Graduação em área afim", "status": "atende",
         "justificativa": "Ciência da Computação é área afim (p. 3)", "paginas": [3]},
        {"requisito": "Vaga de servidor público", "status": "nao_se_aplica",
         "justificativa": "Só vale para servidores.", "paginas": [6]},
    ]
}

if __name__ == "__main__":
    for tipo, pdf in (
        ("resumo", gerar_pdf_resumo(RESUMO, EDITAL, NIVEL)),
        ("checklist", gerar_pdf_checklist(COMPAT, EDITAL, NIVEL, resumo=RESUMO)),
    ):
        caminho = salvar_pdf(pdf, nome_pdf(tipo, EDITAL, NIVEL))
        print(f"OK {tipo}: {caminho} ({len(pdf) / 1024:.1f} KB)")