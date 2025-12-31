
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("backend/training/results.csv")

plt.figure()
plt.bar(df["model"], df["accuracy"])
plt.title("SLM Accuracy Comparison")
plt.xlabel("Model")
plt.ylabel("Accuracy")
plt.show()
