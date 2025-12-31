"""
Confidence computation utility for chat responses.
"""
from sentence_transformers import SentenceTransformer
import numpy as np

# Load sentence transformer for semantic similarity
_model = None


def get_embedding_model():
    """Lazy load the embedding model."""
    global _model
    if _model is None:
        _model = SentenceTransformer('all-MiniLM-L6-v2')
    return _model


def compute_confidence(query: str, answer: str) -> float:
    """
    Compute confidence score based on semantic relevance between query and answer.
    
    Args:
        query: The input query
        answer: The generated answer
        
    Returns:
        Confidence score between 0 and 1
    """
    if not answer or answer.strip() == "":
        return 0.0
    
    model = get_embedding_model()
    
    # Get embeddings
    query_emb = model.encode(query, convert_to_numpy=True)
    answer_emb = model.encode(answer, convert_to_numpy=True)
    
    # Compute cosine similarity
    similarity = np.dot(query_emb, answer_emb) / (
        np.linalg.norm(query_emb) * np.linalg.norm(answer_emb)
    )
    
    # Normalize to 0-1 range (similarity can be negative)
    confidence = (similarity + 1) / 2
    
    # Apply length penalty for very short answers
    answer_words = len(answer.split())
    if answer_words < 5:
        confidence *= 0.7
    elif answer_words < 10:
        confidence *= 0.85
    
    return round(float(confidence), 3)
