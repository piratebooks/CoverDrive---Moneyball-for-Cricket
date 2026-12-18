## Creates the first unified ball_by_ball parquet file and saves it to RAW_DATASETS

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import RAW_DATASET_PATH, OUTPUT_PATH_CLEANED, run_next

ipl_path = RAW_DATASET_PATH / "Ball by ball" / "IPL" / "all_matches_IPL.csv"
bbl_path = RAW_DATASET_PATH / "Ball by ball" / "BBL" / "all_matches_BBL.csv"
t20b_path = RAW_DATASET_PATH / "Ball by ball" / "T20B" / "all_matches_T20B.csv"
# for the lines
line = lambda: print("-" * 60)
# low memory loads everything to memory at once so the data type can be figured out
df_ipl = pd.read_csv(ipl_path, low_memory=False)
df_bbl = pd.read_csv(bbl_path, low_memory=False)
df_t20b = pd.read_csv(t20b_path, low_memory=False)

names = ["IPL", "BBL", "T20B"]
dfs = [df_ipl, df_bbl, df_t20b]
# could use enumerate but zip is better in parallelization
for team_name, team_df in zip(names, dfs):
    print(f"{team_name} Loaded successfully!")
    team_df.info()
    print(team_df.sample())
    line()

df_full = pd.concat([df_ipl, df_bbl, df_t20b], ignore_index=True)
print("Merge done. Current data structure: \n")
df_full.info()
line()

# To avoid any mishaps in calculations, for these columns, add zeroes
zero_fill_cols = ["wides", "noballs", "byes", "legbyes"]
df_full[zero_fill_cols] = df_full[zero_fill_cols].fillna(0).astype("int64")
print("Added zeroes to the extras columns")
# Sanity check to ensure the YYYY/MM/DD ISO format is followed (it did)
df_full["start_date"] = pd.to_datetime(df_full["start_date"])

# Important - for column values like 2017/18, slice the value after its fourth integer, and convert to int64
df_full["season_year"] = df_full["season"].astype(str).str[:4].astype("int64")
# Move next to start_date
df_full.insert(
    df_full.columns.get_loc("start_date") + 1, "season_year", df_full.pop("season_year") # type: ignore
)
# Over num was previosuly 1.1/2.4/3.6 - Too granular
# Converted to int64 to get 1/2/4/15/17 etc
df_full["over_num"] = df_full["actual_delivery"].astype("int64")

# Tried to move this. Gave me issue. DO NOT touch. WILL BREAK IF TAMPERED WITH.
df_full = df_full.drop(columns=["non_boundary"])
for col in df_full.select_dtypes(include=["object", "string"]).columns:
    df_full[col] = df_full[col].str.split().str.join(" ").astype("string")
df_full["wicket_type"] = df_full["wicket_type"].astype("category")

print("Cleaning done. Current shape:")
df_full.info()
print(df_full.sample())
line()

# 1. Load 3NF dimension tables
df_teams = pd.read_csv(OUTPUT_PATH_CLEANED / "league_teams.csv")
df_players = pd.read_csv(OUTPUT_PATH_CLEANED / "players.csv")

# 2. Normalize rebranded IPL franchises and county short names to match teams.csv
team_change_map = {
    # IPL historical & rebrand mappings
    "Kings XI Punjab": "Punjab Kings",
    "Delhi Daredevils": "Delhi Capitals",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Pune Warriors": "Pune Warriors India",
    "Deccan Chargers": "Sunrisers Hyderabad",
    # Use the same names from https://caughtandbowled.com/Cricket/Twenty20 for consistency
    "Warwickshire": "Birmingham Bears",
    "Warwickshire Bears": "Birmingham Bears",
    "Derbyshire": "Derbyshire Falcons",
    "Hampshire": "Hampshire Hawks",
    "Kent": "Kent Spitfires",
    "Lancashire": "Lancashire Lightning",
    "Leicestershire": "Leicestershire Foxes",
    "Northamptonshire": "Northamptonshire Steelbacks",
    "Nottinghamshire": "Notts Outlaws",
    "Sussex": "Sussex Sharks",
    "Worcestershire": "Worcestershire Rapids",
}
#Mapping the new values
df_full[["batting_team", "bowling_team"]] = df_full[
    ["batting_team", "bowling_team"]
].replace(team_change_map)

#Found unmatched names at the end with the help of AI. changed the names to match the ones present in players.csv
cricsheet_name_fix_map = {
    "NA Saini": "Navdeep Saini",
    "Arshad Khan (2)": "Arshad Khan",
    "Josh Brown": "J Brown",
    "AP Beard": "Aaron Beard",
    "S Arora": "Salil Arora",
}
#Map the new names - saved me about 800 or so rows
for col in ["striker", "non_striker", "bowler", "player_dismissed", "fielder_1"]:
    df_full[col] = df_full[col].replace(cricsheet_name_fix_map)

#Set lookup table Cricsheet_Name | Player_ID
player_map = df_players.set_index("Cricsheet_Name")["Player_Id"]
#Then map it
player_id_columns = {
    "striker": "batter_id",
    "non_striker": "non_striker_id",
    "bowler": "bowler_id",
    "player_dismissed": "dismissed_player_id",
    "fielder_1": "fielder_1_id",
}
for source_column, id_column in player_id_columns.items():
    df_full[id_column] = df_full[source_column].map(player_map)

#Same process, but for the teams
team_map = df_teams.set_index("Team")["Team_Id"]  # Map from
team_id_columns = {
    "batting_team": "batting_team_id",
    "bowling_team": "bowling_team_id",
}
for source_column, id_column in team_id_columns.items():
    df_full[id_column] = df_full[source_column].map(team_map).astype("int64")

#Drop the unwanted columns
cols_to_drop = [
    "season",
    "striker",
    "non_striker",
    "batting_team",
    "bowling_team",
    "bowler",
    "player_dismissed",
    "fielder_1",
    "other_wicket_type",
    "other_player_dismissed",
    "fielder_2",
    "fielder_3",
    "venue",
    "ball",
    "penalty",
]

df_full = df_full.drop(columns=cols_to_drop)

#Make all the columns in df_full follow Title_Case structure for consistency
df_full.columns = [
    "_".join(word.capitalize() for word in col.split("_")) for col in df_full.columns
]

#Output as parquet - CSV is about 85mb
df_full.to_parquet(RAW_DATASET_PATH / "Ball by ball" /"ball_by_ball_full.parquet")
print("Completed! Final shape:")
print(df_full.shape)
df_full.info()

run_next(Path(__file__).resolve().with_name("4_feature_engineering.py"))