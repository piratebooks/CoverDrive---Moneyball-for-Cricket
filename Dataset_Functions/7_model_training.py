from pathlib import Path
import joblib
import sys
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import OUTPUT_PATH_CLEANED, MODEL_PATH
df_batters = pd.read_parquet(OUTPUT_PATH_CLEANED / "batter_recent_players.parquet") #Update: Turns out I had used the wrong parquet file
df_auction_data = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv")

print("Datasets loaded!")

merged = pd.merge(
    df_batters,
    df_auction_data,
    left_on="Batter_Id",
    right_on = "Player_Id",
    how="left" # Need to keep ALL the player data but only matching records for auction
)

merged = merged[merged["Role_Id"]!=2] # Filter for batters only
df_priced = merged[merged["Player_Purse_Share_Pct"].notna()] # New df which has PRICED players ONLY
df_unpriced = merged[merged["Player_Purse_Share_Pct"].isna()] # New df which has UNPRICED players ONLY

print("df_batters:", len(df_batters))
print("After Role_Id filter:", len(merged))
print("Priced:", len(df_priced), "| Unpriced:", len(df_unpriced))
print("Role_Id counts before filter:")
print(merged["Role_Id"].value_counts(dropna=False)) #The large NaN numbers are simply players from the other leagues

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
    "Innings_Batted",
    ]

print(df_unpriced[features].isna().sum())

df_unpriced["Player_Purse_Share_Pct"] = predictor.predict(df_unpriced[features]).clip(min=0).round(2)
# Prediction line. If the pct is negaative, make it zero

print(predictor)

df_final = pd.concat([df_priced, df_unpriced], ignore_index=True)
print(df_final[["Batter_Id", "Player_Purse_Share_Pct", "Prediction_Source"]].sample(10))


nulls = df_final.isna().sum()
print(nulls[nulls > 0])

# I will be:
    # Cleaning up the unwanted columns after left join
    # Sorting based on Year
    # Keeping one row per batsman to avoid V Kohli from 2014 being given to me for 2022 replacement
    # Getting this ready for the final KNN scaling bit
cols_to_drop = [
    "Player_Id",
    "Auction_Id",
    "Role_Id",
    "Team_Id",
    "Amount",
    "Max_Ipl_Purse_Id",
]

df_final = (
    df_final
    .drop(columns=cols_to_drop)
    .sort_values("Year", ascending=True, na_position="first")
    .drop_duplicates(subset=["Batter_Id"], keep="last")
    .reset_index(drop=True)
    .rename(columns={"Year":"Last_Auction_Year"}, errors="raise")
)
# Final modifications:
    # Get Player names from players.csv
    # Remove redundant id's
    # Output the final parquet file before KNN and Streamlit
    # Probably not needed in terms of steps but what the heck
df_player_names = pd.read_csv(OUTPUT_PATH_CLEANED / "players.csv")

df_final_merged = pd.merge(
    df_final,
    df_player_names,
    left_on="Batter_Id",
    right_on="Player_Id",
    how="inner"
)

cols = ["Player_Purse_Share_Pct", "Last_Auction_Year"]
df_final_merged[cols] = df_final_merged[cols].astype("float32")
df_final_merged = df_final_merged.drop(columns=["Batter_Id"])

last_two = df_final_merged.columns[-2:].tolist()
rest = df_final_merged.columns[:-2].tolist()
df_final_merged = df_final_merged[last_two + rest] # column redordering

print(df_final_merged.info())

df_final_merged.to_parquet(OUTPUT_PATH_CLEANED / "knn_ready.parquet")
