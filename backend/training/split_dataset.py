import json
import random
from pathlib import Path

SOURCE = Path("backend/data/base_dataset.jsonl")
TRAIN = Path("backend/data/train.jsonl")
VAL = Path("backend/data/val.jsonl")

def main(split_ratio=0.9):
    with open(SOURCE) as f:
        data = [json.loads(line) for line in f]

    random.shuffle(data)
    split_idx = int(len(data) * split_ratio)

    train_data = data[:split_idx]
    val_data = data[split_idx:]

    with open(TRAIN, "w") as f:
        for d in train_data:
            f.write(json.dumps(d) + "\n")

    with open(VAL, "w") as f:
        for d in val_data:
            f.write(json.dumps(d) + "\n")

    print(f"Train: {len(train_data)} | Validation: {len(val_data)}")

if __name__ == "__main__":
    main()
