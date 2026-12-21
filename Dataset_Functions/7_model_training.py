from pathlib import Path
import joblib
import sys
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import OUTPUT_PATH_CLEANED, MODEL_PATH
df_players = pd.read_parquet(OUTPUT_PATH_CLEANED / "batter_all_players.parquet")
df_auction = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv")

print("Datasets loaded!")

merged = pd.merge(
    df_players,
    df_auction,
    left_on="Batter_Id",
    right_on = "Player_Id",
    how="left" # Need to keep ALL the player data but only matching records for auction
)

merged = merged[merged["Role_Id"]!=2] # Filter for batters only
df_priced = merged[merged["Player_Purse_Share_Pct"].notna()] # New df which has PRICED players ONLY
df_unpriced = merged[merged["Player_Purse_Share_Pct"].isna()] # New df which has UNPRICED players ONLY

print("df_players:", len(df_players))
print("After Role_Id filter:", len(merged))
print("Priced:", len(df_priced), "| Unpriced:", len(df_unpriced))
print("Role_Id counts before filter:")
print(pd.merge(df_players, df_auction, left_on="Batter_Id", right_on="Player_Id", how="left")["Role_Id"].value_counts(dropna=False))

df_priced["Prediction_Source"] = "Actual"
df_unpriced["Prediction_Source"] = "Ridge Regression"

######################
predictor = joblib.load(MODEL_PATH / "percentage_model.joblib")

features = [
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
    "Sixes_Per_100_Balls",
    "Innings_Batted"
    ]

print(df_unpriced[features].isna().sum())

df_unpriced["Player_Purse_Share_Pct"] = predictor.predict(df_unpriced[features]).clip(min=0).round(2)
# Prediction line. If the pct is negaative, make it zero

df_final = pd.concat([df_priced, df_unpriced], ignore_index=True)
print(df_final[["Batter_Id", "Player_Purse_Share_Pct", "Prediction_Source"]].tail(10))

df_final.to_parquet(OUTPUT_PATH_CLEANED / "batter_modern_with_predictions.parquet", index=False)

print(predictor)