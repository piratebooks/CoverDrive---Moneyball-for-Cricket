import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import RAW_DATASET_PATH, OUTPUT_PATH_CLEANED

ipl_path = RAW_DATASET_PATH / "Ball by ball" / "IPL" / "all_matches_IPL.csv"
bbl_path = RAW_DATASET_PATH / "Ball by ball" / "BBL" / "all_matches_BBL.csv"
t20b_path = RAW_DATASET_PATH / "Ball by ball" / "T20B" / "all_matches_T20B.csv"
line = lambda: print("-" * 60)

df_ipl = pd.read_csv(ipl_path, low_memory=False)
df_bbl = pd.read_csv(bbl_path, low_memory=False)
df_t20b = pd.read_csv(t20b_path, low_memory=False)

names = ["IPL", "BBL", "T20B"]
dfs = [df_ipl, df_bbl, df_t20b]

for team_name, team_df in zip(names, dfs):
    print(f"{team_name} Loaded successfully!")
    team_df.info()
    print(team_df.sample())
    line()

df_ipl["League_ID"] = 1
df_bbl["League_ID"] = 2
df_t20b["League_ID"] = 3

df_full = pd.concat([df_ipl, df_bbl, df_t20b], ignore_index=True)
print("Merge done. Current data structure: \n")
df_full.info()
line()

cols_to_drop = [
    "other_wicket_type",
    "other_player_dismissed",
    "fielder_2",
    "fielder_3",
    "non_boundary",
    "venue",
    "ball", 
    "penalty"
]

df_full = df_full.drop(columns=cols_to_drop)
print("Unwanted Ball-By-Ball records dropped. Current file structure:")
df_full.info()
print(df_full.shape)
line()

zero_fill_cols = ["wides", "noballs", "byes", "legbyes"]
df_full[zero_fill_cols] = df_full[zero_fill_cols].fillna(0).astype("int64")
print("Added zeroes to the extras columns")

df_full["start_date"] = pd.to_datetime(df_full["start_date"])

df_full["season_year"] = df_full["season"].astype(str).str[:4].astype("int64")
df_full["over_num"] = df_full["actual_delivery"].astype("int64")
df_full = df_full.drop(columns=["season"])
for col in df_full.select_dtypes(include=["object", "string"]).columns:
    df_full[col] = df_full[col].str.split().str.join(" ").astype("string")
df_full["wicket_type"] = df_full["wicket_type"].astype("category")

print("Cleaning done. Current shape:")
df_full.info()
print(df_full.sample())
line()
