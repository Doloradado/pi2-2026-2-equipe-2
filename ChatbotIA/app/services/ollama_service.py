import json
import time

import requests

from app.config import OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS, OLLAMA_URL
from app.prompts.metodo_hook import PROMPT_SISTEMA

FORMATO_RESPOSTA = {
    "type": "object",
    "properties": {
        "resposta": {"type": "string"},
        "transferencia_humana": {"type": "boolean"},
        "motivo_transferencia": {"type": "string"},
        "resumo_para_humano": {"type": "string"},
    },
    "required": [
        "resposta",
        "transferencia_humana",
        "motivo_transferencia",
        "resumo_para_humano",
    ],
    "additionalProperties": False,
}

INSTRUCAO_ESTILO = """
ESTILO DE RESPOSTA:

- Utilize linguagem natural, simples e adequada ao WhatsApp.
- Responda diretamente ao que o cliente perguntou.
- Prefira respostas curtas, com até três frases.
- Evite introduções longas, repetições e explicações desnecessárias.
- Faça no máximo uma pergunta por mensagem.
- Não repita informações que já estejam claras no histórico.
- Use mais frases somente quando necessário para esclarecer uma dúvida,
  apresentar opções ou transmitir informações comerciais importantes.
- Em transferências humanas, mantenha o resumo e o motivo objetivos,
  sem omitir informações necessárias para o atendente.
- Nunca sacrifique a precisão das informações para encurtar uma resposta.
""".strip()


class OllamaIndisponivelError(Exception):
    pass


class RespostaModeloError(Exception):
    pass


class OllamaService:

    def modelo_disponivel(self) -> bool:
        try:
            resposta = requests.get(
                f"{OLLAMA_URL}/api/tags",
                timeout=4,
            )
            resposta.raise_for_status()

            modelos = resposta.json().get("models", [])

            return any(item.get("name") == OLLAMA_MODEL for item in modelos)

        except (requests.RequestException, ValueError):
            return False

    def responder(self, historico: list[dict]) -> dict:
        contextos = [
            item["content"]
            for item in historico
            if item.get("role") == "system" and isinstance(item.get("content"), str)
        ]

        mensagens_conversa = [
            item for item in historico if item.get("role") in ("user", "assistant")
        ]

        instrucao_sistema = PROMPT_SISTEMA + "\n\n" + INSTRUCAO_ESTILO

        if contextos:
            instrucao_sistema += (
                "\n\nCONHECIMENTO OFICIAL RECUPERADO:\n"
                + "\n\n".join(contextos)
                + "\n\nUse essas informações como referência factual. "
                "Não invente informações que não estejam disponíveis."
            )

        mensagens = [
            {"role": "system", "content": instrucao_sistema},
            *mensagens_conversa,
        ]

        corpo = {
            "model": OLLAMA_MODEL,
            "messages": mensagens,
            "stream": False,
            "format": FORMATO_RESPOSTA,
            "options": {
                "temperature": 0.3,
            },
            "keep_alive": -1,
        }

        inicio = time.perf_counter()

        try:
            resposta = requests.post(
                f"{OLLAMA_URL}/api/chat",
                json=corpo,
                timeout=OLLAMA_TIMEOUT_SECONDS,
            )
            resposta.raise_for_status()

        except requests.HTTPError as erro:
            status = erro.response.status_code
            detalhe = erro.response.text

            raise OllamaIndisponivelError(
                f"Ollama respondeu com HTTP {status}: {detalhe}"
            ) from erro

        except requests.RequestException as erro:
            raise OllamaIndisponivelError(
                f"Falha de conexão com Ollama: {erro}"
            ) from erro

        tempo_total = time.perf_counter() - inicio

        try:
            dados_resposta = resposta.json()

            conteudo = dados_resposta["message"]["content"]
            dados = json.loads(conteudo)

            texto = dados["resposta"]
            transferencia = dados["transferencia_humana"]
            motivo = dados["motivo_transferencia"]
            resumo = dados["resumo_para_humano"]

            if not isinstance(texto, str) or not texto.strip():
                raise ValueError("A resposta veio vazia ou inválida.")

            if not isinstance(transferencia, bool):
                raise ValueError("O campo transferencia_humana não é booleano.")

            if not isinstance(motivo, str):
                raise ValueError("O campo motivo_transferencia não é uma string.")

            if not isinstance(resumo, str):
                raise ValueError("O campo resumo_para_humano não é uma string.")

            texto = texto.strip()
            motivo = motivo.strip()
            resumo = resumo.strip()

            if not transferencia:
                motivo = ""
                resumo = ""

            if transferencia and (not motivo or not resumo):
                raise ValueError("A transferência humana exige motivo e resumo.")

            self._registrar_metricas(
                dados_resposta,
                tempo_total,
            )

            return {
                "resposta": texto,
                "transferencia_humana": transferencia,
                "motivo_transferencia": motivo,
                "resumo_para_humano": resumo,
            }

        except (KeyError, TypeError, ValueError, AttributeError) as erro:
            raise RespostaModeloError(
                "O modelo retornou uma resposta fora do formato esperado. "
                "Tente novamente."
            ) from erro

    @staticmethod
    def _registrar_metricas(
        dados: dict,
        tempo_total: float,
    ) -> None:
        entrada = dados.get("prompt_eval_count", 0) or 0
        saida = dados.get("eval_count", 0) or 0

        cache_informado = dados.get("prompt_eval_cached_count") is not None
        tokens_cache = dados.get("prompt_eval_cached_count", 0) or 0

        tokens_cache = max(0, min(tokens_cache, entrada))
        tokens_sem_cache = max(entrada - tokens_cache, 0)

        tempo_carregamento = dados.get("load_duration", 0) / 1_000_000_000
        tempo_entrada = dados.get("prompt_eval_duration", 0) / 1_000_000_000
        tempo_saida = dados.get("eval_duration", 0) / 1_000_000_000
        tempo_ollama = dados.get("total_duration", 0) / 1_000_000_000

        velocidade_entrada = tokens_sem_cache / tempo_entrada if tempo_entrada else 0
        velocidade_saida = saida / tempo_saida if tempo_saida else 0

        if cache_informado:
            percentual_cache = tokens_cache / entrada * 100 if entrada else 0
            informacao_cache = (
                f"Tokens reutilizados do cache: {tokens_cache}"
                f"\nTokens processados sem cache: {tokens_sem_cache}"
                f"\nReaproveitamento do cache: {percentual_cache:.2f}%"
            )
        else:
            informacao_cache = (
                "Tokens reutilizados do cache: métrica não informada pelo Ollama"
            )

        print(
            "\n[DESEMPENHO DO OLLAMA]"
            f"\nTempo total da requisição: {tempo_total:.2f}s"
            f"\nTempo interno do Ollama: {tempo_ollama:.2f}s"
            f"\nCarregamento do modelo: {tempo_carregamento:.2f}s"
            f"\nProcessamento da entrada: {tempo_entrada:.2f}s"
            f"\nGeração da resposta: {tempo_saida:.2f}s"
            f"\nTokens de entrada: {entrada}"
            f"\n{informacao_cache}"
            f"\nTokens gerados: {saida}"
            f"\nVelocidade de processamento da entrada (sem cache): "
            f"{velocidade_entrada:.2f} tokens/s"
            f"\nVelocidade de geração: {velocidade_saida:.2f} tokens/s\n",
            flush=True,
        )
