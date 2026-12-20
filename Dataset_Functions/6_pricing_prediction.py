from pathlib import Path
import sys
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import OUTPUT_PATH_CLEANED, run_next

df_auction = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv")
df_features = pd.read_parquet(OUTPUT_PATH_CLEANED / "batter_f_all_features.parquet")

print("Datasets loaded!")
dfs = [df_auction, df_features]

for name, df in zip(["df_auction", "df_features"], dfs):
    print(f"{name}: {df.shape}")

df_auction = df_auction[df_auction["Role_Id"].isin([1, 3, 4, 5, 6])]

print(f"df_auction after filtering for batters: {df_auction.shape}")

merged_df = pd.merge(
    df_auction,
    df_features,
    left_on= "Player_Id",
    right_on= "Batter_Id",
    how="inner"
)

merged_df = merged_df.drop("Batter_Id", axis=1)

print(f"Merged df shape: {merged_df.shape}")
is_null = merged_df.isnull().sum()
is_purse_zero = (merged_df["Player_Purse_Share_Pct"] == 0).sum()
print(f"Null values in merged df:\n{is_null}")
print(f"Rows with zero purse share: {is_purse_zero}")
count = merged_df["Player_Id"].nunique()
print(f"Unique players in merged df: {count}")

feature_cols = [
    "Strike_Rate",
    "Batting_Average",
    "Dismissal_Rate",
    "Boundary_Pct",
    "Dot_Ball_Pct",
    "PP_SR",
    "MD_SR",
    "Death_SR",
    "Non_Boundary_Strike_Rate",
    "BASRA",
    "Sixes_Per_100_Balls"
]
# Get the skeleton essentials for the feature columns the three benchmark models will be trained on
X = merged_df[feature_cols]
# Squash to log values to smoothen out the playing field. Could use log() but defensive practice
y_log = np.log1p(merged_df["Player_Purse_Share_Pct"])
y_log = pd.Series(y_log)
auction_group = merged_df["Player_Id"]

print(X.shape)
print(y_log.shape)
print(y_log.describe())
print(y_log.head(10))
unique = auction_group.nunique()
print(unique)