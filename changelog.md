# Changelog

## Up until 2026-11-22 (Changelog generated via AI since I hadn't initalized git then):

### Ball-by-ball team analysis
- Scanned the BBL, IPL, and T20 Blast ball-by-ball folders.
- Used the `all_matches*.csv` files to identify and review team names across competitions.
- Checked for name discrepancies and teams that appeared only for a limited period.
- Specifically reviewed the Warwickshire/Birmingham Bears naming issue and the need to standardize team names before loading ball-by-ball data.

### Team normalization
- Added team-name normalization to the wider dataset design.
- Added mappings for rebranded or changed IPL franchises:
  - Kings XI Punjab -> Punjab Kings
  - Delhi Daredevils -> Delhi Capitals
  - Rising Pune Supergiants -> Rising Pune Supergiant
  - Royal Challengers Bangalore -> Royal Challengers Bengaluru
- Added team dimension records for IPL, BBL, and T20 Blast teams.
- Assigned each team to a league through `League_ID`.

## 19 November 2026

### Dataset troubleshooting
- Diagnosed an error in `datasets.py`.
- Applied the fix and rechecked the affected merge and cleaning stages.

## 20 November 2026

### Dataset script cleanup
- Removed dead code from `datasets.py`.
- Reduced unnecessary duplication and made the remaining merge and normalization flow easier to follow.

## 21 November 2026

### Removed player origin support
- Removed the `origin_id` CSV mapping and all origin-related processing from the project.
- Removed the `Player Origin` column from the auction merge.
- Removed the obsolete `player_origins.csv` deliverable.
- Simplified the auction data to the fields required for the planned database model.

## 22 November 2026

### Error fixes and code cleanup
- Fixed an indentation and execution-flow error in `player_table.py`.
- Identified and resolved the `pd` import issue by placing imports and code in valid scope.
- Reviewed `df_players.info()` and confirmed that the player DataFrame can be inspected successfully.
- Verified that `player_table.py` can extract player IDs and names from the ball-by-ball registry files.

# 2026-11-22

- Added more reusable paths in `functions.py`:
  - `BASE_PATH`
  - `OUTPUT_PATH_CLEANED`
  - `RAW_DATASET_PATH`
- Removed duplicate imports and unused variables while preserving existing comments and processing behavior.
- Removed the `League` column from the merged auction dataset

### Player extraction
- Created file `player_table.py` to build `Cleaned datasets/players.csv`
- Verified Output was consistent and truly deduplicated
- Removed some dead code relating to `league_info` to maintain 3NF

## 2026-11-23
- Used sys and subprocess to make sure `player_table.py` gets executed right after `datasets.py`

## 2026-11-24
 - Pushed to github and excluded *_info files from being tracked
 - Made the info files into 3 seperate zip files so its small and easy to track
 - Created the `README.md` file
 - Created the folder `Dataset_Functions`, such that future Streamlit and other folders will not get messed up
- Kept the shared path module at the repository root while grouping the dataset scripts in `Dataset_Functions`.

## 2026-11-25
  - Changed file names
  
## 2026-11-28
  - Renamed files once more, reordered the file structure to beter facilitate streamlit + data analysis files, with numbering this time
  - Created `3_ball_by_ball.py` (partially done), built to get meaningful data from the raw ball by ball registers

## 2026-11-30
  - Changed all the Columns in outputted CSV files to match Title_Case accross all CSV files present
  - DO NOT TOUCH non_boundary
  - Renamed CSV files
  - Dropped League_ID tag since it invokes transitive dependancy
  - Mapped the teams (standardized it accross multiple CSV files in accordance to offical names), players (striker, non-striker, etc) by mapping it with `players.csv` and dropped unused columns
  - Created `ball_by_ball.parquet` file, since its smaller and easier to handle
  - Updated .gitignore
  - Used AI to make the `run_next_step` a modular function, used in both `1_*.py` and `2_*.py`

## 2026-12-01
  - Commented `2_player_datasets.py` and `3_ball_by_ball.py`
  - Refactored the Dictionary to Dataframe line in `2_player_datasets.py`

## 2026-12-04
  - Created `4_feature_engineering.py` with only the fundamental cricket stats
  - Moved the OG parquet file to `Raw_Datasets` folder
  - Added the `run_next` function to file `3_*.py` 

## 2026-12-05
  - Added more batter feature engineering and a top-20 run-scorer summary
  - The ball-by-ball pipeline now runs feature engineering and saves its full dataset under `Raw datasets/Ball by ball/`
  - Added `requirements.txt` file via pipreqs

## 2026-12-06
 - Generated `requirements.txt` via pip freeze
 - Compressed `batter_features.parquet`
 - Renamed some column names
 - Added BASRA stats
 - Changed `Non_Boundary_Strike_Rate` to use `Boundary_Runs` instead of 4 - xxx, 6 -xxx

## 2026-12-07
  - Filtered retired players
  - Added two engineering parquet files:
    - One for all players (retirees included)
    - One for the modern, T20 ready players
  - Created `5_eda.py`, will release once ready
  - Removed `summary_table.csv`

## 2026-12-11
  - Added combined 2025/2026 IPL auction data in `IPL_Auction_2025_2026.csv` (manual effort combined with a deleted .py file)
  - Updated `1_primary_datasets.py` to merge the new auction data and fill missing roles from auction history and debutant mappings
  - Dropped `Role` and `Player_Origin` deletion after deriving `Role_Id`
  - Created `merged_auction_data_ipl_only.csv`
  - Added purse share of sold auction value `(sold_amount / team_auction_purse_cap) * 100.round(5)`:
    - To compensate for my lack of economics knowledge
    - Cleaner more reproducible code

## 2026-12-14
  - 3NF'd the purse values
  - Created new CSV file `max_ipl_purse.csv` that links purse caps to currencies
  - Made the code a bit more readable
  - Major update coming!!
## 2026-12-15
  - First push from new laptop (whee!:))
  - Shortened repetitive code in `1_*.py`
  - First push from my new PC!

## 2026-12-18
  - Implemented `5_fuzzy_matching.py` to fuzzy match auction dataset with player_ID
  - Used a tier system to match exact matches, partial matches, manual matches, fuzzy matches
  - Updated `requirements.txt`
  - Created `merged_auction_data_final.csv`

## 2026-12-19
  - Created `6_pricing_prediction.py`
  - Part 1 - Merge, completed 
  - Implemented the `run_next` function in `4_*.py`
  - Added dynamic counter function to show match rate in the funnel in `5_fuzzy_matching`
  
## 2026-12-20
  - Created part 2 of `6_pricing_prediction.py` - feature columns and value squashing
  - Commented some code

## 2026-12-21
> Major update here!
  - Changed 6_pricing prediction into three
  - Built three prediction models - Random Forest, Ridge, XGBoost and selected the Ridge as the optimal algorithm via `cross_validate`
  - Saved Ridge model in joblib in `ML Models` folder
  - > Important: Model offers ballpark estimates rather than precise valuations
    > since metrics alone can't capture auction-day bidding dynamics and the data itself is heavily skewed
  - Added new file path for `ML models` to host the .joblib file, accessible via `functions.py`
  - Foldered the regression models under `Dataset Functions / 6_Regression Models`
  - Minor typo and comments fixed
  - Created the final parquet file which holds modern batters with estimated and actual predicted market values for 2027 auction
  - Updated .gitignore
  - Updated `requirements.txt`
  - Chaanged the parquet files' names for better readability at a glance

## 2026-12-23
  - Created and cleaned up the final .parquet file, ensuring readiness for KNN NearestNeighbour
  - Changed .parquet files name for better readability (again)
  - Added the 2027 IPL cap value in `max_ipl_purse.csv`
  - Updated `requirements.txt

## 2026-12-25
  - Added some supporting comments for explaination
## Current file structure
```text
CoverDrive/
├── Cleaned datasets/
│   ├── batter_all_players.parquet
│   ├── batter_recent_players.parquet
│   ├── cricket_leagues.csv
│   ├── currency.csv
│   ├── knn_ready.parquet
│   ├── league_teams.csv
│   ├── max_ipl_purse.csv
│   ├── merged_auction_data_final.csv
│   ├── merged_auction_data_initial.csv
│   ├── player_roles.csv
│   └── players.csv
├── Dataset_Functions/
│   ├── 6_Regression Models/
│   │   ├── 6_pricing_prediction_rf.py
│   │   ├── 6_pricing_prediction_ridge.py
│   │   └── 6_pricing_prediction_xgb.py
│   ├── 1_primary_datasets.py
│   ├── 2_player_datasets.py
│   ├── 3_ball_by_ball.py
│   ├── 4_feature_engineering.py
│   ├── 5_fuzzy_matching.py
│   └── 7_model_training.py
├── ML models/
│   └── percentage_model.joblib
├── Raw datasets/
│   ├── Ball by ball/
│   ├── Player pricing/
│   └── Player register/
├── .gitignore
├── changelog.md
├── functions.py
├── LICENSE
├── README.md
└── requirements.txt
```