# Part 1 of 3 model testings. 
# First is random forest
# Result - dead last. Overfitted

from pathlib import Path
import sys
import pandas as pd
import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold, cross_validate

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from functions import OUTPUT_PATH_CLEANED, run_next

df_auction = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv")
df_features = pd.read_parquet(OUTPUT_PATH_CLEANED / "batter_all_players.parquet")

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
    "Sixes_Per_100_Balls",
    "Innings_Batted",
]
# Get the skeleton essentials for the feature columns the three benchmark models will be trained on
X = merged_df[feature_cols] # what it will train to predict y against
# Update: Using TransformedTargetRegressor so it epects unchanged values, so will handle log and expm1 there itself
y = merged_df["Player_Purse_Share_Pct"] #The value that'll be predicted by the model
auction_group = merged_df["Player_Id"]

print(X.shape, y.shape, auction_group.nunique())

######################
print("Welcome to Random Forest!")

rf = RandomForestRegressor(
    n_estimators=200, #Default is 100, but increasing it to 200 for stability
    max_depth=5, # Very shallow, so learns high-level details. Tried 10, overfitted. Badly
    min_samples_split=10, # Minimum number of samples required to split an internal node
    random_state=42 # Reproducibility of results
)

rf_regressor = TransformedTargetRegressor(
    regressor=rf,
    func=np.log1p, # Does the log1p automatically. Remember, this only targets the `purse_share_pct`
    # Why not use StandardScalar on them? Because it doesnt cover the huge gaps while log1/exp1m squishes and stretches the values together
    inverse_func=np.expm1 # Unsquahes as well
)
# cross_val_score works only for single metrics (cross_validate lets us track MAE + R2 + train scores together)
# Why not use .fit initally? won't give me Training, Test, MAE metrics, etc
# Reproducable, test-worthy code
# Once the winning model is chosen, we call .fit(X, y) once on all rows to build the final model

scores = cross_validate( # cross validate also does the 90/10 split so .fit doesnt need test, train columns
    # cross_validate is temporary but it allows me greater outlook into choosing my model via good metrics
    rf_regressor,
    X,
    y,
    groups=auction_group,
    cv=GroupKFold(n_splits=10),
    scoring=["neg_mean_absolute_error", "r2"],
    return_train_score=True, #Hands out the training scores
)

print(f"Train MAE: {-scores['train_neg_mean_absolute_error'].mean():.4f}")
print(f"Test MAE:  {-scores['test_neg_mean_absolute_error'].mean():.4f}")
print(f"Train R2:  {scores['train_r2'].mean():.4f}")
print(f"Test R2:   {scores['test_r2'].mean():.4f}")

run_next(Path(__file__).resolve().with_name("6_pricing_prediction_ridge.py"))