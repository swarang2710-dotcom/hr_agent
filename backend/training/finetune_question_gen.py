"""
Fine-tuning Script for T5 Question Generation Model

Fine-tunes the existing T5 model on interview question generation,
HR FAQ responses, and candidate analysis tasks.
"""
import os
import json
import torch
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from datasets import Dataset, load_dataset
from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer,
    Seq2SeqTrainingArguments,
    Seq2SeqTrainer,
    DataCollatorForSeq2Seq,
    EarlyStoppingCallback,
)


@dataclass
class ModelArguments:
    """Arguments for model configuration."""
    model_name_or_path: str = field(
        default="google/flan-t5-small",
        metadata={"help": "Path to pretrained model or model identifier"}
    )
    checkpoint_path: Optional[str] = field(
        default=None,  # Start fresh from base model
        metadata={"help": "Path to existing fine-tuned checkpoint to continue from"}
    )
    use_existing_checkpoint: bool = field(
        default=False,  # Start fresh for better question generation
        metadata={"help": "Whether to start from existing checkpoint"}
    )


@dataclass
class DataArguments:
    """Arguments for data configuration."""
    train_file: str = field(
        default="backend/data/question_gen_train.jsonl",
        metadata={"help": "Path to training data file"}
    )
    val_file: str = field(
        default="backend/data/question_gen_val.jsonl",
        metadata={"help": "Path to validation data file"}
    )
    max_input_length: int = field(
        default=256,
        metadata={"help": "Maximum input sequence length"}
    )
    max_target_length: int = field(
        default=128,
        metadata={"help": "Maximum target sequence length"}
    )


def load_jsonl_data(file_path: str) -> Dataset:
    """Load JSONL data into a HuggingFace Dataset."""
    data = []
    with open(file_path, "r") as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return Dataset.from_list(data)


def preprocess_function(examples, tokenizer, max_input_length, max_target_length):
    """Preprocess examples for T5 training."""
    inputs = examples["input"]
    targets = examples["output"]
    
    # Tokenize inputs
    model_inputs = tokenizer(
        inputs,
        max_length=max_input_length,
        truncation=True,
        padding="max_length",
    )
    
    # Tokenize targets
    labels = tokenizer(
        targets,
        max_length=max_target_length,
        truncation=True,
        padding="max_length",
    )
    
    model_inputs["labels"] = labels["input_ids"]
    return model_inputs


def compute_metrics(eval_preds, tokenizer):
    """Compute evaluation metrics."""
    preds, labels = eval_preds
    
    # Decode predictions
    decoded_preds = tokenizer.batch_decode(preds, skip_special_tokens=True)
    
    # Replace -100 in labels (padding token)
    labels = [[l if l != -100 else tokenizer.pad_token_id for l in label] for label in labels]
    decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)
    
    # Simple metrics: average length and exact match rate
    avg_pred_len = sum(len(p.split()) for p in decoded_preds) / len(decoded_preds)
    exact_match = sum(1 for p, l in zip(decoded_preds, decoded_labels) if p.strip() == l.strip()) / len(decoded_preds)
    
    return {
        "avg_pred_length": avg_pred_len,
        "exact_match": exact_match,
    }


def main():
    """Main training function."""
    # Configuration
    model_args = ModelArguments()
    data_args = DataArguments()
    
    # Output directory for new checkpoints
    output_dir = "backend/checkpoints/question_gen_finetuned"
    
    # Determine device
    if torch.cuda.is_available():
        device = "cuda"
    elif torch.backends.mps.is_available():
        device = "mps"
    else:
        device = "cpu"
    
    print(f"Using device: {device}")
    
    # Load tokenizer (from base model)
    print("Loading tokenizer...")
    tokenizer = T5Tokenizer.from_pretrained(model_args.model_name_or_path)
    
    # Load model
    if model_args.use_existing_checkpoint and Path(model_args.checkpoint_path).exists():
        print(f"Loading from existing checkpoint: {model_args.checkpoint_path}")
        model = T5ForConditionalGeneration.from_pretrained(model_args.checkpoint_path)
    else:
        print(f"Loading base model: {model_args.model_name_or_path}")
        model = T5ForConditionalGeneration.from_pretrained(model_args.model_name_or_path)
    
    # Load datasets
    print("Loading datasets...")
    train_dataset = load_jsonl_data(data_args.train_file)
    val_dataset = load_jsonl_data(data_args.val_file)
    
    print(f"Training examples: {len(train_dataset)}")
    print(f"Validation examples: {len(val_dataset)}")
    
    # Preprocess datasets
    print("Preprocessing datasets...")
    train_dataset = train_dataset.map(
        lambda x: preprocess_function(x, tokenizer, data_args.max_input_length, data_args.max_target_length),
        batched=True,
        remove_columns=train_dataset.column_names,
    )
    
    val_dataset = val_dataset.map(
        lambda x: preprocess_function(x, tokenizer, data_args.max_input_length, data_args.max_target_length),
        batched=True,
        remove_columns=val_dataset.column_names,
    )
    
    # Data collator
    data_collator = DataCollatorForSeq2Seq(
        tokenizer=tokenizer,
        model=model,
        padding=True,
    )
    
    # Training arguments with early stopping configuration
    training_args = Seq2SeqTrainingArguments(
        output_dir=output_dir,
        overwrite_output_dir=True,
        num_train_epochs=10,  # More epochs for training from scratch
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        gradient_accumulation_steps=4,
        learning_rate=5e-5,  # Higher LR for faster learning from scratch
        weight_decay=0.01,
        warmup_steps=300,
        logging_dir=f"{output_dir}/logs",
        logging_steps=100,
        eval_strategy="steps",
        eval_steps=300,  # Evaluate every 300 steps
        save_strategy="steps",
        save_steps=300,
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        predict_with_generate=True,
        generation_max_length=data_args.max_target_length,
        generation_num_beams=4,
        fp16=device == "cuda",  # Mixed precision for GPU
        report_to="none",  # Disable wandb/tensorboard
        label_smoothing_factor=0.1,  # Add label smoothing for better generalization
    )
    
    # Early stopping callback to prevent overfitting
    early_stopping_callback = EarlyStoppingCallback(
        early_stopping_patience=3,  # Stop if no improvement for 3 eval steps
        early_stopping_threshold=0.01,  # Minimum improvement threshold
    )
    
    # Initialize trainer with early stopping
    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        tokenizer=tokenizer,
        data_collator=data_collator,
        callbacks=[early_stopping_callback],
    )
    
    # Train
    print("Starting training...")
    trainer.train()
    
    # Save final model
    final_output_dir = f"{output_dir}/final"
    print(f"Saving final model to {final_output_dir}")
    trainer.save_model(final_output_dir)
    tokenizer.save_pretrained(final_output_dir)
    
    print("Training complete!")
    
    # Test the model
    print("\nTesting the fine-tuned model...")
    model.eval()
    model.to(device)
    
    test_inputs = [
        "Generate a technical interview question for a Software Engineer candidate with Python experience.",
        "Create a scenario-based question for DevOps Engineer position.",
        "Answer this HR question: What is the interview process like?",
    ]
    
    for test_input in test_inputs:
        inputs = tokenizer(test_input, return_tensors="pt", max_length=256, truncation=True)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=128,
                num_beams=4,
                temperature=0.8,
                do_sample=True,
                top_p=0.9,
                top_k=50,
                no_repeat_ngram_size=3,  # Prevent repeating 3-grams
                repetition_penalty=1.2,  # Penalize repetition
                early_stopping=True,
            )
        
        response = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"\nInput: {test_input}")
        print(f"Output: {response}")


if __name__ == "__main__":
    main()
