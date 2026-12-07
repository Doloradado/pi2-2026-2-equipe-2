import re
import unicodedata


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
    )
    return re.sub(r"\s+", " ", texto).strip()


def identificar_transferencia_obrigatoria(mensagem: str) -> tuple[bool, str]:
    texto = normalizar(mensagem)

    solicitacao_humana = (
        "falar com wilson",
        "falar com o wilson",
        "quero falar com wilson",
        "quero falar com o wilson",
        "falar com uma pessoa",
        "falar com alguem",
        "quero um atendente",
        "atendimento humano",
        "atendente humano",
        "quero falar com uma pessoa",
    )

    if any(termo in texto for termo in solicitacao_humana):
        return True, "Solicitação de atendimento humano"

    cancelamento_reembolso = (
        "cancelar",
        "cancelamento",
        "reembolso",
        "estorno",
        "devolver meu dinheiro",
        "reclamar",
        "reclamacao",
    )

    if any(termo in texto for termo in cancelamento_reembolso):
        return True, "Cancelamento, reembolso ou reclamação"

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
        r"\bmelhorar (?:o |esse |esta |essa )?(?:preco|valor|condicao)\b",
        r"\b(?:faz|fazer|consegue|pode|fecha|fechar)\s+(?:por|em)\s+(?:r\$)?\s*\d+",
        r"\b(?:por|em)\s+r\$\s*\d+",
        r"\bse eu pagar (?:a vista|hoje|agora).{0,50}\b(?:desconto|mais barato|baixar|diminuir|reduzir)\b",
    )

    if any(re.search(padrao, texto) for padrao in negociacao_especial):
        return True, "Negociação comercial não autorizada"

    recusa_trimestral_outra_opcao = (
        r"\bnao quero\b.{0,40}\btrimestral\b.{0,40}\b(?:tem|existe|outro|outra|alternativa)\b",
        r"\bnao aceito\b.{0,40}\btrimestral\b.{0,40}\b(?:tem|existe|outro|outra|alternativa)\b",
        r"\btrimestral\b.{0,40}\b(?:tem outro|existe outro|outra opcao|outro plano|alternativa)\b",
        r"\b(?:tem outro|existe outro|outra opcao|outro plano|alternativa)\b.{0,40}\btrimestral\b",
    )

    if any(re.search(padrao, texto) for padrao in recusa_trimestral_outra_opcao):
        return True, "Cliente recusou o plano trimestral e solicitou outra opção"

    outros_planos = (
        r"\bsmart\s+mensal\b",
        r"\bplano\s+smart\b",
        r"\bsmart\b",
        r"\bmensalidade\b",
        r"\bplano\s+mensal\b",
        r"\bmensal\b",
        r"\bsemestral\b",
        r"\banual\b",
        r"\b(?:plano\s+)?(?:de\s+)?(?:6|seis|12|doze)\s+meses\b",
        r"\boutro\s+plano\b",
        r"\boutra\s+opcao\b",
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

    return False, ""
