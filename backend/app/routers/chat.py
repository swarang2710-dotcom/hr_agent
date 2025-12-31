from fastapi import APIRouter
from pydantic import BaseModel
from app.slm.flan_model import generate_answer
from app.utils.confidence import compute_confidence

router = APIRouter(prefix="/chat", tags=["chat"])

class ChatRequest(BaseModel):
    query: str
    context: str | None = ""

class ChatResponse(BaseModel):
    answer: str
    confidence: float
    model: str

@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest):
    answer = generate_answer(req.query, req.context)
    confidence = compute_confidence(req.query, answer)

    return {
        "answer": answer,
        "confidence": confidence,
        "model": "flan-t5-finetuned"
    }
