from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import OLLAMA_MODEL
from app.schemas import ChatRequest, ChatResponse, HealthResponse
from app.services.atendimento_service import AtendimentoService
from app.services.ollama_service import (
    OllamaIndisponivelError,
    OllamaService,
    RespostaModeloError,
)

app = FastAPI(
    title="Atendimento Hook - Serviço de IA",
    description="Motor local de atendimento comercial do Método HOOK.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

ollama = OllamaService()
atendimento = AtendimentoService(ollama)


@app.get("/health", response_model=HealthResponse)
def health():
    disponivel = ollama.modelo_disponivel()
    return HealthResponse(
        api="online",
        ollama="online" if disponivel else "indisponível ou modelo ausente",
        modelo=OLLAMA_MODEL,
        modelo_disponivel=disponivel,
    )


@app.post("/api/chat", response_model=ChatResponse)
def conversar(request: ChatRequest):
    mensagem = request.mensagem.strip()

    if not mensagem:
        raise HTTPException(
            status_code=422,
            detail="A mensagem não pode estar vazia.",
        )

    try:
        resultado = atendimento.processar_mensagem(
            request.session_id,
            mensagem,
        )

        return ChatResponse(
            session_id=request.session_id,
            **resultado,
        )

    except OllamaIndisponivelError as erro:
        raise HTTPException(status_code=503, detail=str(erro)) from erro

    except RespostaModeloError as erro:
        raise HTTPException(status_code=502, detail=str(erro)) from erro

    except RuntimeError as erro:
        raise HTTPException(status_code=502, detail=str(erro)) from erro


@app.delete("/api/chat/{session_id}")
def reiniciar_conversa(session_id: UUID):
    removida = atendimento.reiniciar_sessao(session_id)

    return {
        "reiniciada": removida,
        "session_id": str(session_id),
    }
