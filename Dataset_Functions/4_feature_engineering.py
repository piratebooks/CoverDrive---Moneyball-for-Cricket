import pandas as pd
from pathlib import Path
import numpy as np
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import OUTPUT_PATH_CLEANED, RAW_DATASET_PATH, run_next

ball_pq_path = RAW_DATASET_PATH / "Ball by ball" / "ball_by_ball_full.parquet"
players_path = OUTPUT_PATH_CLEANED / "players.csv"
df_ball = pd.read_parquet(ball_pq_path)

print("All datasets loaded!")

# Basic stats for aggrgrations in seperate dataframes. Temporary flags that wil not be added
powerplay = df_ball["Over_Num"].between(0, 5)
middle = df_ball["Over_Num"].between(6, 14)
death = df_ball["Over_Num"].between(15, 19)
# No balls aren't addded here since Is_Balls_Faced only counts legal balls faced by the batter, and wides are the only that dont count
df_ball["Is_Ball_Faced"] = (df_ball["Wides"] == 0).astype("int64")
df_ball["Is_Four"] = (df_ball["Runs_Off_Bat"] == 4).astype("int64")
df_ball["Is_Six"] = (df_ball["Runs_Off_Bat"] == 6).astype("int64")
df_ball["Is_Dot"] = ((df_ball["Runs_Off_Bat"] == 0) & (df_ball["Wides"] == 0)).astype(
    "int64"
)
df_ball["Is_Batter_Out"] = (
    df_ball["Dismissed_Player_Id"] == df_ball["Batter_Id"]
).astype("int64")
# Syntax -> if powerplay flag is 1, and and there's runs off the bat, add the value. else, put 0 and int64
df_ball["Powerplay_Runs"] = np.where(powerplay, df_ball["Runs_Off_Bat"], 0).astype("int64")
df_ball["Powerplay_Balls"] = np.where(powerplay, df_ball["Is_Ball_Faced"], 0).astype("int64")
# repeat
df_ball["Middle_Runs"] = np.where(middle, df_ball["Runs_Off_Bat"], 0).astype("int64")
df_ball["Middle_Balls"] = np.where(middle, df_ball["Is_Ball_Faced"], 0).astype("int64")

df_ball["Death_Runs"] = np.where(death, df_ball["Runs_Off_Bat"], 0).astype("int64")
df_ball["Death_Balls"] = np.where(death, df_ball["Is_Ball_Faced"], 0).astype("int64")

# To account for Superovers when the Innings become 3/4 structure. Vey rare but still, and it goes xxxxx_1/2/3
df_ball["Innings_Key"] = (
    df_ball["Match_Id"].astype(str) + "_" + df_ball["Innings"].astype(str)
)
# Grouping by batter gives row-by-row career stats per player, not season
# This means I will not get assigned Virat Kohli from 2018 for a replacement for VK in 2024

df_batters = df_ball.groupby("Batter_Id", as_index=False).agg(
    Innings_Batted=("Innings_Key", "nunique"),
    Balls_Faced=("Is_Ball_Faced", "sum"),
    Total_Runs=("Runs_Off_Bat", "sum"),
    Powerplay_Runs=("Powerplay_Runs", "sum"),
    Powerplay_Balls=("Powerplay_Balls", "sum"),
    Middle_Over_Runs=("Middle_Runs", "sum"),
    Middle_Over_Balls=("Middle_Balls", "sum"),
    Death_Over_Runs=("Death_Runs", "sum"),
    Death_Over_Balls=("Death_Balls", "sum"),
    Fours=("Is_Four", "sum"),
    Sixes=("Is_Six", "sum"),
    Dot_Balls=("Is_Dot", "sum"),
    Dismissals=("Is_Batter_Out", "sum"),
    Last_Year_Played=("Season_Year", "max"),
)

# Removing batters without more thn 20 overs faced. Just to avoid crazy strike rates, absymal boundary rates and such:
df_batters = df_batters[df_batters["Balls_Faced"] >= 120].reset_index(drop=True)
#Remove retired players and keep only players active in the dataset since 2023

df_batters = df_batters.copy()  # New df since it seemed to still use the old dataframe

# Getting the actaul aggregrated batting profiles per player, meaning its a culminated batting profile during a player's career
df_batters["Strike_Rate"] = (  # Strike Rate = (Runs Scored ÷ Balls Faced) × 100
    (df_batters["Total_Runs"] / df_batters["Balls_Faced"]) * 100
).round(2)
# To avoif inf issue
df_batters["Batting_Average"] = np.where(
    df_batters["Dismissals"] > 0,
    df_batters["Total_Runs"] / df_batters["Dismissals"],
    df_batters["Total_Runs"],
).round(2)
# Paranthesis is done to keep BODMAS and ensure round runs AFTER the maths is done
df_batters["Dismissal_Rate"] = (
    df_batters["Dismissals"] / df_batters["Balls_Faced"] * 100
).round(2)  # dismissals per 100 balls
# since theres no .round() here, no need
df_batters["Total_Boundaries"] = df_batters["Fours"] + df_batters["Sixes"]

df_batters["Boundary_Pct"] = (
    (df_batters["Total_Boundaries"] / df_batters["Balls_Faced"]) * 100
).round(2)

df_batters["Dot_Ball_Pct"] = (
    (df_batters["Dot_Balls"] / df_batters["Balls_Faced"]) * 100
).round(2)
# It acts as the fallback value to prevent a division-by-zero error (NaN or inf) #
# whenever a batter has faced zero death-over balls
df_batters["PP_SR"] = np.where(
    df_batters["Powerplay_Balls"] > 0,
    (df_batters["Powerplay_Runs"] / df_batters["Powerplay_Balls"]) * 100,
    0.0,
).round(2)

df_batters["MD_SR"] = np.where(
    df_batters["Middle_Over_Balls"] > 0,
    (df_batters["Middle_Over_Runs"] / df_batters["Middle_Over_Balls"]) * 100,
    0.0,
).round(2)

df_batters["Death_SR"] = np.where(
    df_batters["Death_Over_Balls"] > 0,
    (df_batters["Death_Over_Runs"] / df_batters["Death_Over_Balls"]) * 100,
    0.0,
).round(2)

df_batters["Boundary_Runs"] = 4 * df_batters["Fours"] + 6 * df_batters["Sixes"]

df_batters["Non_Boundary_Strike_Rate"] = (
    (
        (df_batters["Total_Runs"] - df_batters["Boundary_Runs"])
        / df_batters["Balls_Faced"]
    )
    * 100
).round(2)
# Batting and Strike Rate Aggregrate. A classic T20 metric
df_batters["BASRA"] = (df_batters["Batting_Average"] + df_batters["Strike_Rate"]).round(2)

df_batters["Sixes_Per_100_Balls"] = (
    df_batters["Sixes"] / df_batters["Balls_Faced"] * 100
).round(2)

#File size compression from god knows what but it's cool af
int_cols = df_batters.select_dtypes(include = ["int64"]).columns
float_cols = df_batters.select_dtypes(include =["float64"]).columns

# Cast to int16 and float32, since none of the values exceed 37xxx range. 
df_batters[int_cols] = df_batters[int_cols].astype("int16")
df_batters[float_cols] = df_batters[float_cols].astype("float32")

df_batters.to_parquet(OUTPUT_PATH_CLEANED / "batter_all_players.parquet", index=False)
print("Saved Original with retiree dataset! Shape:", df_batters.shape)
df_batters.info()


#Remove retired players from the mix and keep only the modern players. However, keep a copy of both files
# With or without retireees just in case
df_batters = df_batters[df_batters["Last_Year_Played"] >= 2023].reset_index(drop=True)
df_batters.to_parquet(OUTPUT_PATH_CLEANED / "batter_recent_players.parquet", index=False)
print("Saved the modern player set!")

run_next(Path(__file__).resolve().with_name("5_fuzzy_matching.py"))