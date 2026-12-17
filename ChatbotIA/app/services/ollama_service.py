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

            return any(
                item.get("name") == OLLAMA_MODEL
                for item in resposta.json().get("models", [])
            )

        except (requests.RequestException, ValueError):
            return False

    def responder(self, historico: list[dict]) -> dict:
        if self._eh_pedido_de_resumo(historico):
            return self._gerar_resumo(historico)

        mensagens = [
            item for item in historico if item.get("role") in ("user", "assistant")
        ]

        contextos = [
            item["content"]
            for item in historico
            if item.get("role") == "system" and isinstance(item.get("content"), str)
        ]

        contextos = self._filtrar_contextos_redundantes(
            contextos,
            PROMPT_SISTEMA,
        )

        instrucao = PROMPT_SISTEMA

        if contextos:
            instrucao += (
                "\n\nINFORMAÇÕES DE REFERÊNCIA PARA ESTA CONVERSA:\n"
                + "\n\n".join(contextos)
                + "\n\nUtilize essas informações para fundamentar suas respostas. "
                "Considere o histórico e a intenção do cliente. "
                "Não invente informações comerciais."
            )

        try:
            dados = self._consultar_ollama(
                [
                    {
                        "role": "system",
                        "content": instrucao,
                    },
                    *mensagens,
                ],
                FORMATO_RESPOSTA,
                temperatura=0.45,
            )

            resposta = dados["resposta"]
            transferencia = dados["transferencia_humana"]
            motivo = dados["motivo_transferencia"]
            resumo = dados["resumo_para_humano"]

            if not isinstance(resposta, str) or not resposta.strip():
                raise ValueError("A resposta está vazia ou inválida.")

            if not isinstance(transferencia, bool):
                raise ValueError("transferencia_humana deve ser booleano.")

            if not isinstance(motivo, str) or not isinstance(resumo, str):
                raise ValueError("Os campos de transferência devem ser strings.")

            return {
                "resposta": resposta.strip(),
                "transferencia_humana": transferencia,
                "motivo_transferencia": (motivo.strip() if transferencia else ""),
                "resumo_para_humano": (resumo.strip() if transferencia else ""),
            }

        except (KeyError, TypeError, ValueError) as erro:
            self._registrar_erro(
                "RESPOSTA DO CHATBOT",
                erro,
            )

            raise RespostaModeloError(
                "O modelo retornou uma resposta fora do formato esperado."
            ) from erro

    @staticmethod
    def _eh_pedido_de_resumo(historico: list[dict]) -> bool:
        return any(
            item.get("role") == "system"
            and isinstance(item.get("content"), str)
            and "Gere um resumo objetivo da conversa" in item["content"]
            for item in historico
        )

    @staticmethod
    def _filtrar_contextos_redundantes(
        contextos: list[str],
        prompt_sistema: str,
    ) -> list[str]:
        prompt = " ".join(prompt_sistema.casefold().split())

        incluidos = set()
        resultado = []

        for contexto in contextos:
            blocos = []

            for bloco in contexto.split("\n\n"):
                bloco = bloco.strip()
                normalizado = " ".join(bloco.casefold().split())

                if (
                    normalizado
                    and normalizado not in prompt
                    and normalizado not in incluidos
                ):
                    blocos.append(bloco)
                    incluidos.add(normalizado)

            if blocos:
                resultado.append("\n\n".join(blocos))

        return resultado

    def _gerar_resumo(self, historico: list[dict]) -> dict:
        mensagens = [
            item for item in historico if item.get("role") in ("user", "assistant")
        ]

        instrucoes = [
            item["content"]
            for item in historico
            if item.get("role") == "system" and isinstance(item.get("content"), str)
        ]

        instrucao = (
            "Gere um resumo factual e objetivo do atendimento para um "
            "atendente humano. Priorize o que o cliente solicitou, suas "
            "dúvidas, necessidades e decisões. Considere o contexto da "
            "conversa. Não invente informações nem atribua ao cliente "
            "algo dito somente pelo assistente."
        )

        if instrucoes:
            instrucao += "\n\nORIENTAÇÕES DO ATENDIMENTO:\n" + "\n\n".join(instrucoes)

        try:
            dados = self._consultar_ollama(
                [
                    {
                        "role": "system",
                        "content": instrucao,
                    },
                    *mensagens,
                ],
                FORMATO_RESUMO,
                temperatura=0.2,
                limite_saida=256,
            )

            resumo = dados["resumo"]

            if not isinstance(resumo, str) or not resumo.strip():
                raise ValueError("O resumo está vazio ou inválido.")

            return {
                "resposta": "",
                "transferencia_humana": True,
                "motivo_transferencia": "",
                "resumo_para_humano": resumo.strip(),
            }

        except (KeyError, TypeError, ValueError) as erro:
            self._registrar_erro(
                "GERAÇÃO DO RESUMO",
                erro,
            )

            raise RespostaModeloError(
                "O Ollama não conseguiu gerar um resumo válido."
            ) from erro

    @staticmethod
    def _consultar_ollama(
        mensagens: list[dict],
        formato: dict,
        temperatura: float,
        limite_saida: int = 256,
    ) -> dict:

        corpo = {
            "model": OLLAMA_MODEL,
            "messages": mensagens,
            "stream": False,
            "format": formato,
            "options": {
                "temperature": temperatura,
                "top_p": 0.9,
                "repeat_penalty": 1.08,
                "num_ctx": 8192,
                "num_predict": limite_saida,
            },
            "keep_alive": "30m",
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
            status = erro.response.status_code if erro.response else "desconhecido"

            detalhe = erro.response.text if erro.response else str(erro)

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

            if not isinstance(dados, dict):
                raise ValueError("O conteúdo retornado não é um objeto JSON.")

            return dados

        except (KeyError, TypeError, ValueError) as erro:
            raise RespostaModeloError(
                "O Ollama retornou conteúdo JSON inválido."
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
