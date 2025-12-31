"""
Fine-tune T5 for Interview Question Generation - GPU Optimized

This script fine-tunes T5 specifically for generating interview questions.
Checkpoints are saved separately from the FAQ chatbot model.

Checkpoint Directory: checkpoints/question_recommender/
"""
import os
import sys
import json
import torch
import argparse
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from pathlib import Path

from datasets import Dataset, load_dataset
from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer,
    Seq2SeqTrainingArguments,
    Seq2SeqTrainer,
    DataCollatorForSeq2Seq,
    EarlyStoppingCallback
)


def get_device_info():
    """Get device information for training."""
    if torch.cuda.is_available():
        device = "cuda"
        device_name = torch.cuda.get_device_name(0)
        memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        print(f"🚀 GPU Available: {device_name} ({memory:.1f} GB)")
        return device, True
    elif torch.backends.mps.is_available():
        device = "mps"
        print("🍎 Apple Silicon MPS Available")
        return device, True
    else:
        device = "cpu"
        print("💻 Using CPU (GPU not available)")
        return device, False


@dataclass
class ModelArguments:
    """Arguments for model configuration."""
    model_name: str = field(
        default="google/flan-t5-small",
        metadata={"help": "Base T5 model to fine-tune"}
    )
    max_input_length: int = field(
        default=256,
        metadata={"help": "Maximum input sequence length"}
    )
    max_target_length: int = field(
        default=128,
        metadata={"help": "Maximum target sequence length"}
    )


@dataclass
class DataArguments:
    """Arguments for data configuration."""
    train_file: str = field(
        default="data/question_training.jsonl",
        metadata={"help": "Path to training data JSONL file"}
    )
    val_file: Optional[str] = field(
        default=None,
        metadata={"help": "Path to validation data (optional, will split from train if not provided)"}
    )
    val_split: float = field(
        default=0.1,
        metadata={"help": "Validation split ratio if val_file not provided"}
    )


@dataclass
class TrainingConfig:
    """Training configuration with GPU optimization."""
    output_dir: str = field(
        default="checkpoints/question_recommender",
        metadata={"help": "Output directory for checkpoints"}
    )
    num_train_epochs: int = field(default=5)
    per_device_train_batch_size: int = field(default=8)
    per_device_eval_batch_size: int = field(default=8)
    gradient_accumulation_steps: int = field(default=2)
    learning_rate: float = field(default=3e-5)
    weight_decay: float = field(default=0.01)
    warmup_ratio: float = field(default=0.1)
    logging_steps: int = field(default=50)
    eval_steps: int = field(default=200)
    save_steps: int = field(default=500)
    save_total_limit: int = field(default=3)
    load_best_model_at_end: bool = field(default=True)
    metric_for_best_model: str = field(default="eval_loss")
    fp16: bool = field(default=False)  # Set based on GPU capability
    bf16: bool = field(default=False)  # For newer GPUs


def generate_training_data(output_path: str, num_examples: int = 1000):
    """Generate synthetic training data for question generation."""
    print("📝 Generating training data...")
    
    # Skills by domain
    skills_by_domain = {
        "backend": ["Python", "Java", "Node.js", "Go", "Rust", "Django", "FastAPI", "Spring Boot"],
        "frontend": ["React", "Vue.js", "Angular", "TypeScript", "JavaScript", "HTML/CSS", "Next.js"],
        "data": ["SQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "Apache Kafka"],
        "devops": ["Docker", "Kubernetes", "AWS", "GCP", "Azure", "Terraform", "CI/CD", "Jenkins"],
        "ml": ["TensorFlow", "PyTorch", "Scikit-learn", "NLP", "Computer Vision", "Deep Learning"]
    }
    
    job_titles = [
        "Software Engineer", "Senior Developer", "Backend Engineer", "Frontend Developer",
        "Full Stack Developer", "DevOps Engineer", "Data Engineer", "ML Engineer",
        "Tech Lead", "Engineering Manager"
    ]
    
    question_types = {
        "technical": [
            "Explain how {skill} works and its key concepts.",
            "What are the advantages and disadvantages of using {skill}?",
            "How would you implement {skill} in a production environment?",
            "What best practices do you follow when working with {skill}?",
            "Can you explain the architecture of a {skill} application?",
            "How do you handle errors and exceptions in {skill}?",
            "What performance optimization techniques do you use with {skill}?",
            "How does {skill} compare to its alternatives?"
        ],
        "behavioral": [
            "Tell me about a challenging project you worked on.",
            "How do you handle disagreements with team members?",
            "Describe a time when you had to learn something new quickly.",
            "How do you prioritize tasks when facing multiple deadlines?",
            "Tell me about a time you received constructive criticism.",
            "How do you stay updated with new technologies?",
            "Describe your approach to code reviews.",
            "Tell me about a time you mentored a junior developer."
        ],
        "scenario": [
            "How would you debug a production issue with {skill}?",
            "Design a system that uses {skill} for scalability.",
            "How would you migrate a legacy system to use {skill}?",
            "What would you do if your {skill} implementation was failing under load?",
            "How would you approach testing a complex {skill} feature?",
            "Describe your approach to documenting {skill} code.",
            "How would you onboard a new team member to your {skill} codebase?",
            "What security considerations do you have when using {skill}?"
        ]
    }
    
    examples = []
    
    for i in range(num_examples):
        import random
        
        # Pick random elements
        domain = random.choice(list(skills_by_domain.keys()))
        skill = random.choice(skills_by_domain[domain])
        job_title = random.choice(job_titles)
        q_type = random.choice(list(question_types.keys()))
        template = random.choice(question_types[q_type])
        
        # Create input prompt
        if "{skill}" in template:
            question = template.format(skill=skill)
            input_text = f"Generate a {q_type} interview question for {job_title} about {skill}"
        else:
            question = template
            input_text = f"Generate a {q_type} interview question for {job_title}"
        
        examples.append({
            "input": input_text,
            "output": question,
            "task": "question_generation",
            "skill": skill if "{skill}" in template else None,
            "question_type": q_type
        })
    
    # Write to file
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w') as f:
        for example in examples:
            f.write(json.dumps(example) + '\n')
    
    print(f"✅ Generated {len(examples)} training examples to {output_path}")
    return output_path


def load_training_data(train_file: str, val_file: Optional[str], val_split: float):
    """Load and prepare training data."""
    
    # Generate data if file doesn't exist
    if not os.path.exists(train_file):
        print(f"⚠️ Training file not found: {train_file}")
        generate_training_data(train_file, num_examples=1200)
    
    # Load training data
    with open(train_file, 'r') as f:
        data = [json.loads(line) for line in f if line.strip()]
    
    print(f"📊 Loaded {len(data)} training examples")
    
    # Create dataset
    dataset = Dataset.from_list(data)
    
    # Split if no validation file
    if val_file and os.path.exists(val_file):
        with open(val_file, 'r') as f:
            val_data = [json.loads(line) for line in f if line.strip()]
        val_dataset = Dataset.from_list(val_data)
        train_dataset = dataset
    else:
        split = dataset.train_test_split(test_size=val_split, seed=42)
        train_dataset = split['train']
        val_dataset = split['test']
    
    print(f"📊 Train: {len(train_dataset)}, Validation: {len(val_dataset)}")
    
    return train_dataset, val_dataset


def preprocess_function(examples, tokenizer, max_input_length, max_target_length):
    """Preprocess examples for T5 training."""
    inputs = examples['input']
    targets = examples['output']
    
    model_inputs = tokenizer(
        inputs,
        max_length=max_input_length,
        truncation=True,
        padding='max_length'
    )
    
    labels = tokenizer(
        targets,
        max_length=max_target_length,
        truncation=True,
        padding='max_length'
    )
    
    model_inputs['labels'] = labels['input_ids']
    return model_inputs


def main():
    parser = argparse.ArgumentParser(description="Fine-tune T5 for Question Generation")
    
    # Model arguments
    parser.add_argument("--model_name", type=str, default="google/flan-t5-small")
    parser.add_argument("--max_input_length", type=int, default=256)
    parser.add_argument("--max_target_length", type=int, default=128)
    
    # Data arguments
    parser.add_argument("--train_file", type=str, default="data/question_training.jsonl")
    parser.add_argument("--val_file", type=str, default=None)
    parser.add_argument("--val_split", type=float, default=0.1)
    
    # Training arguments
    parser.add_argument("--output_dir", type=str, default="checkpoints/question_recommender")
    parser.add_argument("--num_epochs", type=int, default=5)
    parser.add_argument("--batch_size", type=int, default=8)
    parser.add_argument("--learning_rate", type=float, default=3e-5)
    parser.add_argument("--gradient_accumulation_steps", type=int, default=2)
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("🎯 T5 Question Recommender Fine-tuning")
    print("=" * 60)
    
    # Get device info
    device, has_gpu = get_device_info()
    
    # Adjust batch size for GPU/CPU
    if has_gpu and device == "cuda":
        # Check GPU memory and adjust
        gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        if gpu_memory >= 16:
            args.batch_size = 16
        elif gpu_memory >= 8:
            args.batch_size = 8
        else:
            args.batch_size = 4
        print(f"📊 Adjusted batch size: {args.batch_size}")
    elif device == "mps":
        args.batch_size = 8
    else:
        args.batch_size = 4
    
    # Load tokenizer and model
    print(f"\n📥 Loading model: {args.model_name}")
    tokenizer = T5Tokenizer.from_pretrained(args.model_name)
    model = T5ForConditionalGeneration.from_pretrained(args.model_name)
    
    # Move model to device
    if device == "cuda":
        model = model.cuda()
    elif device == "mps":
        model = model.to("mps")
    
    print(f"📊 Model parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # Load data
    train_dataset, val_dataset = load_training_data(
        args.train_file, args.val_file, args.val_split
    )
    
    # Preprocess data
    print("\n🔄 Preprocessing data...")
    train_dataset = train_dataset.map(
        lambda x: preprocess_function(x, tokenizer, args.max_input_length, args.max_target_length),
        batched=True,
        remove_columns=train_dataset.column_names
    )
    val_dataset = val_dataset.map(
        lambda x: preprocess_function(x, tokenizer, args.max_input_length, args.max_target_length),
        batched=True,
        remove_columns=val_dataset.column_names
    )
    
    # Data collator
    data_collator = DataCollatorForSeq2Seq(tokenizer, model=model)
    
    # Training arguments with GPU optimization
    training_args = Seq2SeqTrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.num_epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        learning_rate=args.learning_rate,
        weight_decay=0.01,
        warmup_ratio=0.1,
        logging_dir=f"{args.output_dir}/logs",
        logging_steps=50,
        eval_strategy="steps",
        eval_steps=200,
        save_strategy="steps",
        save_steps=500,
        save_total_limit=3,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        predict_with_generate=True,
        generation_max_length=args.max_target_length,
        # GPU optimizations
        fp16=device == "cuda" and torch.cuda.is_bf16_supported() == False,
        bf16=device == "cuda" and torch.cuda.is_bf16_supported(),
        dataloader_num_workers=4 if has_gpu else 0,
        dataloader_pin_memory=has_gpu,
        # Gradient checkpointing for memory efficiency
        gradient_checkpointing=True,
        optim="adamw_torch",
        report_to="none",
    )
    
    # Create trainer
    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        tokenizer=tokenizer,
        data_collator=data_collator,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=3)]
    )
    
    # Train
    print("\n🏋️ Starting training...")
    print(f"   Device: {device}")
    print(f"   Epochs: {args.num_epochs}")
    print(f"   Batch size: {args.batch_size}")
    print(f"   Learning rate: {args.learning_rate}")
    print(f"   Output: {args.output_dir}")
    print()
    
    train_result = trainer.train()
    
    # Save final model
    final_path = os.path.join(args.output_dir, "final")
    trainer.save_model(final_path)
    tokenizer.save_pretrained(final_path)
    
    print("\n" + "=" * 60)
    print("✅ Training Complete!")
    print("=" * 60)
    print(f"📊 Final train loss: {train_result.training_loss:.4f}")
    print(f"💾 Model saved to: {final_path}")
    
    # Test generation
    print("\n🧪 Testing generation...")
    model.eval()
    
    test_prompts = [
        "Generate a technical interview question for Software Engineer about Python",
        "Generate a behavioral interview question for Tech Lead",
        "Generate a scenario interview question for DevOps Engineer about Kubernetes"
    ]
    
    for prompt in test_prompts:
        inputs = tokenizer(prompt, return_tensors="pt", max_length=256, truncation=True)
        if device == "cuda":
            inputs = {k: v.cuda() for k, v in inputs.items()}
        elif device == "mps":
            inputs = {k: v.to("mps") for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_length=100,
                num_beams=4,
                early_stopping=True
            )
        
        generated = tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"\n📝 Prompt: {prompt}")
        print(f"   Generated: {generated}")


if __name__ == "__main__":
    main()
