import os
import torch
import numpy as np
from datasets import load_dataset
from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback, 
    EvalPrediction
)

# ---------------- CONFIG ----------------
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
MODEL_NAME = "google/flan-t5-small"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHECKPOINT_DIR = os.path.join(BASE_DIR, "checkpoints", "flan_finetuned")

TRAIN_FILE = os.path.join(DATA_DIR, "train.jsonl")
VAL_FILE = os.path.join(DATA_DIR, "val.jsonl")

# ---------------- LOAD MODEL ----------------
tokenizer = T5Tokenizer.from_pretrained(MODEL_NAME)
model = T5ForConditionalGeneration.from_pretrained(MODEL_NAME).to(DEVICE)

# ---------------- LOAD DATASET ----------------
dataset = load_dataset(
    "json",
    data_files={
        "train": TRAIN_FILE,
        "validation": VAL_FILE
    }
)

# ---------------- PREPROCESS ----------------
def preprocess(batch):
    inputs = tokenizer(
        batch["query"],
        padding="max_length",
        truncation=True,
        max_length=128
    )

    with tokenizer.as_target_tokenizer():
        labels = tokenizer(
            batch["answer"],
            padding="max_length",
            truncation=True,
            max_length=128
        )

    inputs["labels"] = labels["input_ids"]
    return inputs

dataset = dataset.map(
    preprocess,
    batched=True,
    remove_columns=dataset["train"].column_names
)

# ---------------- METRICS (SEQ2SEQ SAFE) ----------------
def compute_metrics(eval_pred: EvalPrediction):
    predictions, labels = eval_pred

    decoded_preds = tokenizer.batch_decode(
        predictions, skip_special_tokens=True
    )

    labels = np.where(labels != -100, labels, tokenizer.pad_token_id)
    decoded_labels = tokenizer.batch_decode(
        labels, skip_special_tokens=True
    )

    exact_match = np.mean(
        [p.strip() == l.strip() for p, l in zip(decoded_preds, decoded_labels)]
    )

    return {"exact_match": exact_match}

# ---------------- TRAINING ARGS ----------------
training_args = TrainingArguments(
    output_dir=CHECKPOINT_DIR,
    per_device_train_batch_size=4,
    per_device_eval_batch_size=4,
    num_train_epochs=10,  # allow more, early stopping will decide
    evaluation_strategy="steps",
    eval_steps=500,
    logging_steps=100,
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="exact_match",
    greater_is_better=True,
    report_to="none",
    fp16=False
)

# ---------------- TRAINER ----------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=dataset["train"],
    eval_dataset=dataset["validation"],
    tokenizer=tokenizer,
    compute_metrics=compute_metrics,
    callbacks=[EarlyStoppingCallback(early_stopping_patience=2)]
)

# ---------------- TRAIN ----------------
trainer.train()

# ---------------- SAVE ----------------
model.save_pretrained(CHECKPOINT_DIR)
tokenizer.save_pretrained(CHECKPOINT_DIR)
