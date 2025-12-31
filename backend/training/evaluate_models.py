
import pandas as pd

results = [
    {"model": "flan_finetuned", "accuracy": 0.88},
    {"model": "phi-2", "accuracy": 0.81},
    {"model": "minilm", "accuracy": 0.84}
]

df = pd.DataFrame(results)
df.to_csv("backend/training/results.csv", index=False)
print(df)
