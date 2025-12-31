
from datasets import load_dataset
from transformers import DistilBertForSequenceClassification, DistilBertTokenizer, Trainer, TrainingArguments

MODEL = "distilbert-base-uncased"
tokenizer = DistilBertTokenizer.from_pretrained(MODEL)
model = DistilBertForSequenceClassification.from_pretrained(MODEL, num_labels=8)

dataset = load_dataset("json", data_files="backend/data/base_dataset.jsonl")

def preprocess(batch):
    return tokenizer(batch["query"], truncation=True, padding="max_length")

dataset = dataset.map(preprocess, batched=True)

args = TrainingArguments(
    output_dir="backend/checkpoints/intent",
    per_device_train_batch_size=8,
    num_train_epochs=3,
    logging_steps=50,
    report_to="none"
)

trainer = Trainer(model=model, args=args, train_dataset=dataset["train"])
trainer.train()

model.save_pretrained("backend/checkpoints/intent")
tokenizer.save_pretrained("backend/checkpoints/intent")
