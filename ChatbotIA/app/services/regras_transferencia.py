import re
import unicodedata


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
    )
    texto = re.sub(r"[^\w\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def _negacao_antes(texto: str, inicio: int) -> bool:
    trecho = texto[max(0, inicio - 45) : inicio]

    return bool(
        re.search(
            r"\bnao\s+"
            r"(?:(?:quero|vou|pretendo|desejo|gostaria|tenho|"
            r"estou|sinto|sofro|preciso)\s+)?"
            r"(?:(?:pedir|solicitar|fazer|me|de)\s+)?$",
            trecho,
        )
    )


def _identificar_padrao(texto: str, padroes: tuple[str, ...]) -> bool:
    for padrao in padroes:
        for correspondencia in re.finditer(padrao, texto):
            if not _negacao_antes(texto, correspondencia.start()):
                return True

    return False


def identificar_solicitacao_humana(texto: str) -> bool:
    padroes = (
        r"\b(?:quero|gostaria|preciso|prefiro)\s+"
        r"(?:falar|conversar|chamar)\b.{0,40}\b"
        r"(?:wilson|pessoa|alguem|atendente|humano|responsavel|equipe)\b",
        r"\b(?:falar|conversar|chamar|contato)\b.{0,40}\b"
        r"(?:com\s+)?(?:o\s+)?(?:wilson|uma pessoa|alguem|"
        r"atendente|humano|responsavel|equipe)\b",
        r"\b(?:quero|gostaria|preciso)\s+(?:de\s+)?"
        r"(?:um\s+)?(?:atendimento|atendente)\s+humano\b",
        r"\b(?:me\s+)?(?:transfira|encaminhe)\b",
    )

    return _identificar_padrao(texto, padroes)


def identificar_questao_saude(texto: str) -> bool:
    padroes_saude = (
        r"\b(?:lesao|lesoes|lesionado|lesionada|machuquei|"
        r"machucado|machucada|machucar)\b",
        r"\b(?:fratura|fraturado|fraturada|quebrei|rompi|" r"rompimento)\b",
        r"\b(?:tenho|estou com|sinto|sentindo|sentir)\b" r".{0,25}\b(?:dor|dores)\b",
        r"\b(?:dor|dores)\b.{0,25}\b"
        r"(?:no|na|nos|nas|em|durante|persistente|constante|forte)\b",
        r"\b(?:cirurgia|pos operatorio|pos operatoria|" r"recuperacao de cirurgia)\b",
        r"\b(?:diabetes|diabetico|diabetica|hipertensao|"
        r"pressao alta|pressao baixa|cardiopatia|"
        r"problema cardiaco|problemas cardiacos|"
        r"asma|hernia|artrite|artrose|fibromialgia|"
        r"osteoporose|epilepsia)\b",
        r"\b(?:problema|condicao|doenca)\b.{0,30}\b"
        r"(?:saude|joelho|coluna|lombar|ombro|quadril|"
        r"tornozelo|punho|cotovelo)\b",
        r"\b(?:gravidez|gestacao|gestante|gravida)\b",
        r"\b(?:ansiedade|compulsao alimentar|"
        r"transtorno alimentar|ataque de panico)\b",
    )

    return _identificar_padrao(texto, padroes_saude)


def identificar_cancelamento_reembolso(texto: str) -> bool:
    padroes = (
        r"\b(?:cancelar|cancelamento|reembolso|estorno)\b",
        r"\bdevolver meu dinheiro\b",
        r"\bmeu dinheiro de volta\b",
        r"\b(?:reclamar|reclamacao|insatisfeito|insatisfeita)\b",
    )

    return _identificar_padrao(texto, padroes)


def identificar_negociacao(texto: str) -> bool:
    padroes = (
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

    if identificar_problema_pagamento(texto):
        return True, "Problema ou divergência de pagamento"

    # Perguntas sobre modalidades, preços e condições comerciais
    # não provocam transferência obrigatória por si só.
    return False, ""
