from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: UUID = Field(default_factory=uuid4)
    mensagem: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    session_id: UUID
    resposta: str
    transferencia_humana: bool
    motivo_transferencia: str | None = None
    resumo_para_humano: str | None = None
    status_atendimento: str


class HealthResponse(BaseModel):
    api: str
    ollama: str
    modelo: str
    modelo_disponivel: bool
