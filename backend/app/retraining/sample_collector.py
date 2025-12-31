
def should_collect(confidence: float, feedback: int) -> bool:
    return feedback == 1 or confidence < 0.65

def collect_sample(query, intent, answer):
    return {
        "query": query,
        "intent": intent,
        "answer": answer
    }
