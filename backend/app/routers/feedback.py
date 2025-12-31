from fastapi import APIRouter
from pydantic import BaseModel
import json
from pathlib import Path

router = APIRouter(prefix="/feedback", tags=["feedback"])

ACTIVE_DATA = Path("backend/data/active_learning.jsonl")

class FeedbackRequest(BaseModel):
    query: str
    answer: str
    confidence: float
    rating: int  # 1 or 5

@router.post("/")
def submit_feedback(req: FeedbackRequest):

    # Trigger active learning condition
    if req.rating == 1 or req.confidence < 0.6:
        ACTIVE_DATA.parent.mkdir(parents=True, exist_ok=True)
        with open(ACTIVE_DATA, "a") as f:
            f.write(json.dumps({
                "query": req.query,
                "answer": req.answer
            }) + "\n")

    return {"status": "recorded"}
