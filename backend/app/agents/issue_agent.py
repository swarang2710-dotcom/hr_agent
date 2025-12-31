
def detect_issue(text: str) -> bool:
    keywords = ["complaint", "harassment", "unfair", "issue", "problem"]
    return any(k in text.lower() for k in keywords)
