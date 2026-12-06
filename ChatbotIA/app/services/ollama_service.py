import json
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


class OllamaIndisponivelError(Exception):
    pass


class RespostaModeloError(Exception):
    pass


class OllamaService:
    def modelo_disponivel(self) -> bool:
        try:
            resposta = requests.get(f"{OLLAMA_URL}/api/tags", timeout=4)
            resposta.raise_for_status()
            modelos = resposta.json().get("models", [])
            return any(item.get("name") == OLLAMA_MODEL for item in modelos)
        except requests.RequestException:
            return False

    def responder(self, historico: list[dict]) -> dict:
        mensagens = [{"role": "system", "content": PROMPT_SISTEMA}, *historico]
        corpo = {
            "model": OLLAMA_MODEL,
            "messages": mensagens,
            "stream": False,
            "format": FORMATO_RESPOSTA,
            "options": {"temperature": 0.3},
            "keep_alive": "10m",
        }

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
            conteudo = resposta.json()["message"]["content"]
            dados = json.loads(conteudo)
            texto = dados["resposta"].strip()
            if not texto:
                raise ValueError("A resposta veio vazia.")
            return {
                "resposta": texto,
                "transferencia_humana": bool(dados["transferencia_humana"]),
                "motivo_transferencia": dados["motivo_transferencia"].strip(),
                "resumo_para_humano": dados["resumo_para_humano"].strip(),
            }
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as erro:
            raise RespostaModeloError(
                "O modelo retornou uma resposta fora do formato esperado. Tente novamente."
            ) from erro
