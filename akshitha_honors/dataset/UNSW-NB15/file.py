import pandas as pd

df = pd.read_parquet("UNSW_NB15_training-set.parquet")
df.to_csv("UNSW_NB15_training-set.csv", index=False)

df = pd.read_parquet("UNSW_NB15_testing-set.parquet")
df.to_csv("UNSW_NB15_testing-set.csv", index=False)
