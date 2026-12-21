# Result - 2nd place, with tight guardrails in place
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.model_selection import GroupKFold, cross_validate
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from functions import OUTPUT_PATH_CLEANED

df_auction = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv")
df_features = pd.read_parquet(OUTPUT_PATH_CLEANED / "batter_all_players.parquet")


df_auction = df_auction[df_auction["Role_Id"].isin([1, 3, 4, 5, 6])]

merged_df = pd.merge(
    df_auction,
    df_features,
    left_on="Player_Id",
    right_on="Batter_Id",
    how="inner",
).drop("Batter_Id", axis=1)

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

X = merged_df[feature_cols]
y = merged_df["Player_Purse_Share_Pct"]
auction_group = merged_df["Player_Id"]

print("Welcome to XGBoost!")

xgb = XGBRegressor(
    n_estimators=150,
    max_depth=2,            # Shallow stumps/trees prevent memorizing players
    learning_rate=0.03,     # Slower, smaller updates
    min_child_weight=10,    # Requires heavier evidence before splitting
    subsample=0.7,
    colsample_bytree=0.7,
    reg_alpha=1.0,          # L1 penalty
    reg_lambda=5.0,         # L2 penalty
    objective="reg:squarederror",
    random_state=42,
    n_jobs=-1,
)

xgb_model = TransformedTargetRegressor(
    regressor=xgb,
    func=np.log1p,
    inverse_func=np.expm1,
)

scores = cross_validate(
    xgb_model,
    X,
    y,
    groups=auction_group,
    cv=GroupKFold(n_splits=5),
    scoring=["neg_mean_absolute_error", "r2"],
    return_train_score=True,
)

print(f"Train MAE: {-scores['train_neg_mean_absolute_error'].mean():.4f}")
print(f"Test MAE:  {-scores['test_neg_mean_absolute_error'].mean():.4f}")
print(f"Train R2:  {scores['train_r2'].mean():.4f}")
print(f"Test R2:   {scores['test_r2'].mean():.4f}")