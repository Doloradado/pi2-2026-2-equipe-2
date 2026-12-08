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
}

FORMATO_RESUMO = {
    "type": "object",
    "properties": {
        "resumo": {"type": "string"},
    },
    "required": ["resumo"],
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
        # A geração de resumo possui formato e instruções próprios.
        # Essa verificação mantém compatibilidade com o AtendimentoService atual.
        if any(
            item.get("role") == "system"
            and "Gere um resumo objetivo da conversa" in item.get("content", "")
            for item in historico
        ):
            return self._gerar_resumo(historico)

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

        dados_resposta, tempo_total = self._consultar_ollama(corpo)

        try:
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

            self._registrar_metricas(dados_resposta, tempo_total)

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

    def _gerar_resumo(self, historico: list[dict]) -> dict:
        mensagens_conversa = [
            item for item in historico if item.get("role") in ("user", "assistant")
        ]

        instrucoes = [
            item["content"]
            for item in historico
            if item.get("role") == "system" and isinstance(item.get("content"), str)
        ]

        instrucao_sistema = (
            "Você é responsável por resumir conversas de atendimento do Método HOOK. "
            "Sua única tarefa é produzir um resumo para um atendente humano. "
            "Não responda ao cliente e não decida sobre transferência. "
            "Resuma objetivamente a solicitação do cliente, suas dúvidas, "
            "necessidades, informações relevantes e decisões já tomadas. "
            "Utilize somente informações presentes na conversa e nas instruções. "
            "Não invente informações, não faça suposições e não acrescente "
            "dados que o cliente não forneceu. "
            "Retorne exclusivamente um JSON com o campo resumo."
        )

        if instrucoes:
            instrucao_sistema += "\n\nINSTRUÇÕES PARA O RESUMO:\n"
            instrucao_sistema += "\n\n".join(instrucoes)

        corpo = {
            "model": OLLAMA_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": instrucao_sistema,
                },
                *mensagens_conversa,
            ],
            "stream": False,
            "format": FORMATO_RESUMO,
            "options": {
                "temperature": 0.2,
            },
            "keep_alive": "10m",
        }

        dados_resposta, tempo_total = self._consultar_ollama(corpo)

        try:
            conteudo = dados_resposta["message"]["content"]
            dados = json.loads(conteudo)

            resumo = dados["resumo"]

            if not isinstance(resumo, str) or not resumo.strip():
                raise ValueError("O resumo retornado está vazio ou inválido.")

            self._registrar_metricas(dados_resposta, tempo_total)

            return {
                "resposta": "",
                "transferencia_humana": True,
                "motivo_transferencia": "",
                "resumo_para_humano": resumo.strip(),
            }

        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as erro:
            raise RespostaModeloError(
                "O Ollama não conseguiu gerar um resumo válido."
            ) from erro

    @staticmethod
    def _registrar_metricas(
        dados_resposta: dict,
        tempo_total: float,
    ) -> None:
        metricas = dados_resposta.get("eval_count", 0)
        metricas_entrada = dados_resposta.get("prompt_eval_count", 0)

        tempo_carregamento = dados_resposta.get("load_duration", 0)
        tempo_entrada = dados_resposta.get("prompt_eval_duration", 0)
        tempo_geracao = dados_resposta.get("eval_duration", 0)
        tempo_ollama_total = dados_resposta.get("total_duration", 0)

        carregamento_segundos = tempo_carregamento / 1_000_000_000
        entrada_segundos = tempo_entrada / 1_000_000_000
        geracao_segundos = tempo_geracao / 1_000_000_000
        ollama_total_segundos = tempo_ollama_total / 1_000_000_000

        velocidade_entrada = (
            metricas_entrada / entrada_segundos if entrada_segundos > 0 else 0
        )

        velocidade_geracao = metricas / geracao_segundos if geracao_segundos > 0 else 0

        tokens_cache = dados_resposta.get("prompt_eval_cached_count")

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
            f"\nVelocidade de processamento da entrada: "
            f"{velocidade_entrada:.2f} tokens/s"
            f"\nVelocidade de geração: {velocidade_geracao:.2f} tokens/s"
            f"\n",
            flush=True,
        )

    @staticmethod
    def _consultar_ollama(corpo: dict) -> tuple[dict, float]:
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

        try:
            dados_resposta = resposta.json()
        except ValueError as erro:
            raise RespostaModeloError(
                "O Ollama retornou uma resposta JSON inválida."
            ) from erro

        tempo_total = time.perf_counter() - inicio

        return dados_resposta, tempo_total
