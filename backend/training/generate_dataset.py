import json
import random
from pathlib import Path

OUTPUT_PATH = Path("backend/data/base_dataset.jsonl")

INTENTS = {
    "leave_policy": {
        "answers": [
            "You are entitled to 12 casual leaves per year as per company policy."
        ],
        "templates": [
            "How many casual leaves do I have?",
            "How many leaves am I allowed?",
            "What is the leave policy?",
            "If I take days off, how many are allowed?",
            "So how many days can I actually take off?",
            "If I disappear for a few days, is that okay?",
            "How strict is HR about taking leaves?",
            "Can I take leave whenever I want?",
            "What happens if I go on leave suddenly?",
            "I keep hearing about leaves, what do I really get?"
        ]
    },
    "payroll": {
        "answers": [
            "For payroll-related concerns, please contact the HR payroll team."
        ],
        "templates": [
            "I have a salary issue.",
            "My salary seems incorrect.",
            "Who should I contact for payroll?",
            "My pay does not look right.",
            "Something is off with my salary.",
            "Why does my salary look different this month?",
            "Who handles payroll issues?",
            "My payslip looks confusing."
        ]
    },
    "work_from_home": {
        "answers": [
            "Work from home is subject to manager approval as per company policy."
        ],
        "templates": [
            "Can I work from home?",
            "Is WFH allowed?",
            "If I am sick, can I work from home?",
            "Do I need approval for WFH?",
            "Can I stay home and still work?",
            "Is remote work allowed sometimes?"
        ]
    }
}

def generate_records(target_size=10000):
    records = []
    while len(records) < target_size:
        intent = random.choice(list(INTENTS.keys()))
        template = random.choice(INTENTS[intent]["templates"])
        answer = random.choice(INTENTS[intent]["answers"])

        records.append({
            "query": template,
            "intent": intent,
            "answer": answer
        })
    return records

def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    records = generate_records(15000)

    with open(OUTPUT_PATH, "w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    print(f"Generated {len(records)} samples at {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
