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

FORMATO_RESUMO = {
    "type": "object",
    "properties": {
        "resumo": {"type": "string"},
    },
    "required": ["resumo"],
    "additionalProperties": False,
}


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

        instrucao_sistema = PROMPT_SISTEMA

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
            "keep_alive": "10m",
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

            # Registrar desempenho mesmo se o JSON gerado for inválido.
            OllamaService._registrar_metricas(
                dados_resposta,
                tempo_total,
            )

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

            # Métricas de processamento do Ollama
            metricas = dados_resposta.get("eval_count", 0)
            metricas_entrada = dados_resposta.get("prompt_eval_count", 0)

            tempo_carregamento = dados_resposta.get("load_duration", 0)
            tempo_entrada = dados_resposta.get("prompt_eval_duration", 0)
            tempo_geracao = dados_resposta.get("eval_duration", 0)
            tempo_ollama_total = dados_resposta.get("total_duration", 0)

            # Tokens de entrada reaproveitados do cache, quando informado
            tokens_cache = dados_resposta.get("prompt_eval_cached_count")

            # Conversão de nanossegundos para segundos
            carregamento_segundos = tempo_carregamento / 1_000_000_000
            entrada_segundos = tempo_entrada / 1_000_000_000
            geracao_segundos = tempo_geracao / 1_000_000_000
            ollama_total_segundos = tempo_ollama_total / 1_000_000_000

            # Velocidade de processamento
            velocidade_entrada = (
                metricas_entrada / entrada_segundos if entrada_segundos > 0 else 0
            )

            velocidade_geracao = (
                metricas / geracao_segundos if geracao_segundos > 0 else 0
            )

            cache_formatado = (
                str(tokens_cache) if tokens_cache is not None else "Não informado"
            )

            print(
                f"\n[DESEMPENHO DO OLLAMA]"
                f"\nTempo total da requisição: {tempo_total:.2f}s"
                f"\nTempo total interno do Ollama: {ollama_total_segundos:.2f}s"
                f"\nTempo de carregamento do modelo: {carregamento_segundos:.2f}s"
                f"\nTempo de processamento da entrada: {entrada_segundos:.2f}s"
                f"\nTempo de geração: {geracao_segundos:.2f}s"
                f"\nTokens de entrada: {metricas_entrada}"
                f"\nTokens reaproveitados do cache: {cache_formatado}"
                f"\nTokens gerados: {metricas}"
                f"\nVelocidade de processamento da entrada: {velocidade_entrada:.2f} tokens/s"
                f"\nVelocidade de geração: {velocidade_geracao:.2f} tokens/s"
                f"\n",
                flush=True,
            )

            return {
                "resposta": texto,
                "transferencia_humana": transferencia,
                "motivo_transferencia": motivo,
                "resumo_para_humano": resumo,
            }

        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as erro:
            raise RespostaModeloError(
                "O modelo retornou uma resposta fora do formato esperado. "
                "Tente novamente."
            ) from erro

    @staticmethod
    def _registrar_metricas(
        dados: dict,
        tempo_total: float,
    ) -> None:

        entrada = dados.get("prompt_eval_count", 0)
        saida = dados.get("eval_count", 0)

        tempo_entrada = dados.get("prompt_eval_duration", 0) / 1_000_000_000

        tempo_saida = dados.get("eval_duration", 0) / 1_000_000_000

        velocidade_entrada = entrada / tempo_entrada if tempo_entrada else 0

        velocidade_saida = saida / tempo_saida if tempo_saida else 0

        print(
            f"[OLLAMA] {tempo_total:.2f}s | "
            f"entrada: {entrada} tokens "
            f"({velocidade_entrada:.2f} tokens/s) | "
            f"geração: {saida} tokens "
            f"({velocidade_saida:.2f} tokens/s)",
            flush=True,
        )

    @staticmethod
    def _registrar_erro(
        etapa: str,
        erro: Exception,
    ) -> None:

        print(
            f"[ERRO OLLAMA] {etapa}: " f"{type(erro).__name__}: {erro}",
            flush=True,
        )
