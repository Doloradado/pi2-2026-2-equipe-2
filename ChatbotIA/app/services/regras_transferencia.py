import re
import unicodedata
from difflib import SequenceMatcher


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
    )
    texto = re.sub(r"[^\w\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def identificar_solicitacao_humana(texto: str) -> bool:
    padroes = (
        r"\b(?:falar|conversar|chamar|contato)\b.{0,40}\b"
        r"(?:com\s+)?(?:uma\s+)?"
        r"(?:pessoa|alguem|atendente|humano|responsavel|equipe)\b",
        r"\b(?:quero|gostaria|preciso|prefiro)\b.{0,40}\b"
        r"(?:um\s+)?(?:atendente|pessoa|alguem|responsavel)\b",
        r"\b(?:atendimento humano|atendente humano)\b",
    )

    if any(re.search(padrao, texto) for padrao in padroes):
        return True

    palavras = texto.split()

    menciona_wilson = any(
        SequenceMatcher(None, palavra, "wilson").ratio() >= 0.80
        for palavra in palavras
        if 5 <= len(palavra) <= 8
    )

    menciona_contato = bool(re.search(r"\b(?:falar|conversar|chamar|contato)\b", texto))

    return menciona_wilson and menciona_contato


def identificar_questao_saude(texto: str) -> bool:
    padroes_saude = (
        # Lesões e machucados
        r"\b(?:lesao|lesoes|lesionado|lesionada|machuquei|"
        r"machucado|machucada|machucar)\b",
        # Fraturas e outros problemas físicos
        r"\b(?:fratura|fraturado|fraturada|quebrei|rompi|" r"rompimento)\b",
        # Dores relatadas pelo cliente
        r"\b(?:tenho|estou com|sinto|sentindo|sentir)\b" r".{0,25}\b(?:dor|dores)\b",
        r"\b(?:dor|dores)\b.{0,25}\b" r"(?:no|na|nos|nas|em|durante)\b",
        # Cirurgias e recuperação
        r"\b(?:cirurgia|pos operatorio|pos operatoria|" r"recuperacao de cirurgia)\b",
        # Condições de saúde
        r"\b(?:diabetes|diabetico|diabetica|hipertensao|"
        r"pressao alta|pressao baixa|cardiopatia|"
        r"problema cardiaco|problemas cardiacos|"
        r"asma|hernia|artrite|artrose|fibromialgia|"
        r"osteoporose|epilepsia)\b",
        # Problemas de saúde ou condições físicas específicas
        r"\b(?:problema|condicao|doenca)\b.{0,30}\b"
        r"(?:saude|joelho|coluna|lombar|ombro|quadril|"
        r"tornozelo|punho|cotovelo)\b",
    )

    return any(re.search(padrao, texto) for padrao in padroes_saude)


def identificar_transferencia_obrigatoria(
    mensagem: str,
) -> tuple[bool, str]:
    texto = normalizar(mensagem)

    # 1. Solicitação de atendimento humano
    if identificar_solicitacao_humana(texto):
        return True, "Solicitação de atendimento humano"

    # 2. Questões de saúde que exigem avaliação profissional
    if identificar_questao_saude(texto):
        return True, "Questão de saúde que exige avaliação profissional"

    # 3. Cancelamentos, reembolsos e reclamações
    cancelamento_reembolso = (
        "cancelar",
        "cancelamento",
        "reembolso",
        "estorno",
        "devolver meu dinheiro",
        "reclamar",
        "reclamacao",
    )

    return _identificar_padrao(texto, padroes)

    # 4. Descontos e negociações especiais
    negociacao_especial = (
        r"\bdesconto\b",
        r"\bcondicao especial\b",
        r"\bnegociar\b",
        r"\bnegociacao\b",
        r"\bfazer um acordo\b",
        r"\bpreco menor\b",
        r"\bpreco mais baixo\b",
        r"\bmais barato\b",
        r"\bbaixar (?:o )?(?:preco|valor)\b",
        r"\bdiminuir (?:o )?(?:preco|valor)\b",
        r"\breduzir (?:o )?(?:preco|valor)\b",
        r"\bmelhorar (?:o |esse |esta |essa )?" r"(?:preco|valor|condicao)\b",
        r"\b(?:faz|fazer|consegue|pode|fecha|fechar)\b"
        r".{0,20}\b(?:por|em)\s+(?:r\s+)?"
        r"\d+(?:\s+\d{1,2})?\b",
        r"\b(?:por|em)\s+r\s+\d+\b",
        r"\bse eu pagar (?:a vista|hoje|agora)\b"
        r".{0,50}\b(?:desconto|mais barato|baixar|"
        r"diminuir|reduzir)\b",
    )

    return _identificar_padrao(texto, padroes)


def identificar_problema_pagamento(texto: str) -> bool:
    padroes = (
        r"\b(?:pagamento|pix|cartao)\b.{0,35}\b"
        r"(?:falhou|deu erro|foi recusado|nao foi aprovado|"
        r"nao caiu|nao foi confirmado)\b",
        r"\b(?:falhou|deu erro|foi recusado|nao foi aprovado)\b"
        r".{0,35}\b(?:pagamento|pix|cartao)\b",
        r"\b(?:fui|estou sendo)\s+cobrad[oa]\s+" r"(?:duas|2)\s+vezes\b",
        r"\bcobraram\s+(?:duas|2)\s+vezes\b",
        r"\bcobranca indevida\b",
        r"\bproblema (?:no|com o|com meu)\s+" r"(?:pagamento|pix|cartao)\b",
        r"\b(?:pix|transferencia)\s+nao caiu\b",
        r"\bcartao\s+(?:foi\s+)?(?:cobrado|debitado)\b",
    )

    return _identificar_padrao(texto, padroes)


def identificar_transferencia_obrigatoria(
    mensagem: str,
) -> tuple[bool, str]:
    texto = normalizar(mensagem)

    if not texto:
        return False, ""

    if identificar_solicitacao_humana(texto):
        return True, "Solicitação de atendimento humano"

    if identificar_questao_saude(texto):
        return True, "Questão de saúde que exige avaliação profissional"

    if identificar_cancelamento_reembolso(texto):
        return True, "Cancelamento, reembolso ou reclamação"

    if identificar_negociacao(texto):
        return True, "Negociação comercial não autorizada"

    # 5. Recusa do plano trimestral e solicitação de alternativa
    recusa_trimestral_outra_opcao = (
        r"\bnao quero\b.{0,40}\btrimestral\b.{0,40}\b(?:tem|existe|outro|outra|alternativa)\b",
        r"\bnao aceito\b.{0,40}\btrimestral\b.{0,40}\b(?:tem|existe|outro|outra|alternativa)\b",
        r"\btrimestral\b.{0,40}\b(?:tem outro|existe outro|outra opcao|outro plano|alternativa)\b",
        r"\b(?:tem outro|existe outro|outra opcao|outro plano|alternativa)\b.{0,40}\btrimestral\b",
    )

    if any(re.search(padrao, texto) for padrao in recusa_trimestral_outra_opcao):
        return True, "Cliente recusou o plano trimestral e solicitou outra opção"

    # 6. Solicitações sobre outras modalidades
    outros_planos = (
        r"\bsmart\s+mensal\b",
        r"\bplano\s+smart\b",
        r"\bsmart\b",
        r"\bmensalidade(?:s)?\b",
        r"\bmens(?:al|ais)\b",
        r"\ban(?:ual|uais)\b",
        r"\bsemestra(?:l|is)\b",
        r"\b(?:plano\s+)?(?:de\s+)?(?:6|seis|12|doze)\s+meses\b",
        r"\boutro\s+plano\b",
        r"\boutros\s+planos\b",
        r"\boutra\s+opcao\b",
        r"\boutra\s+opcoes\b",
        r"\boutro\s+tipo\s+de\s+plano\b",
        r"\bplano\s+diferente\b",
        r"\boutro\s+pacote\b",
        r"\boutra\s+modalidade\b",
        r"\bquais\s+(?:sao\s+)?os\s+planos\b",
        r"\bquais\s+planos\b",
        r"\bque\s+planos\s+voces\s+(?:tem|oferecem|possuem)\b",
        r"\btem\s+(?:mais\s+)?outros\s+planos\b",
        r"\btem\s+outras\s+opcoes\b",
        r"\bquais\s+sao\s+as\s+opcoes\b",
        r"\boutros\s+planos\s+disponiveis\b",
        r"\bquais\s+modalidades\b",
    )

    if any(re.search(padrao, texto) for padrao in outros_planos):
        return True, "Solicitação de informações sobre outra modalidade de plano"

    # 7. Problemas de pagamento
    problema_pagamento = (
        "pagamento falhou",
        "pagamento deu erro",
        "pagamento foi recusado",
        "fui cobrado duas vezes",
        "cobraram duas vezes",
        "cobranca indevida",
        "problema no pagamento",
        "problema com pagamento",
        "pix nao caiu",
        "cartao foi cobrado",
    )

    if any(termo in texto for termo in problema_pagamento):
        return True, "Problema ou divergência de pagamento"

    # Perguntas sobre modalidades, preços e condições comerciais
    # não provocam transferência obrigatória por si só.
    return False, ""
