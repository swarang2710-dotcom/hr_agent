from transformers import T5ForConditionalGeneration, T5Tokenizer
import torch
import os

# Get the absolute path to the checkpoint
# This file is at: backend/app/slm/flan_model.py
# Checkpoints are at: backend/checkpoints/flan_finetuned/checkpoint-9500
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
MODEL_PATH = os.path.join(BACKEND_DIR, "checkpoints", "flan_finetuned", "checkpoint-9500")

# Fallback to base model if checkpoint doesn't exist
if not os.path.exists(MODEL_PATH):
    print(f"⚠️ Checkpoint not found at {MODEL_PATH}, using base model")
    MODEL_PATH = "google/flan-t5-small"

# Tokenizer should come from base model (best practice)
BASE_TOKENIZER = "google/flan-t5-small"

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

# Load tokenizer (base)
tokenizer = T5Tokenizer.from_pretrained(BASE_TOKENIZER)

# Load fine-tuned weights
model = T5ForConditionalGeneration.from_pretrained(MODEL_PATH).to(DEVICE)
model.eval()

def generate_answer(query: str, context: str = "") -> str:
    prompt = f"""
You are an HR assistant.
Answer clearly and professionally.

Context:
{context}

Question:
{query}
"""

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        truncation=True,
        max_length=512
    ).to(DEVICE)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=128,
            temperature=0.3,
            do_sample=False
        )

    return tokenizer.decode(outputs[0], skip_special_tokens=True)
