from pathlib import Path
import joblib
import sys
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from functions import OUTPUT_PATH_CLEANED, MODEL_PATH, run_next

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

print("Welcome to Ridge!")
ridge_pipe = make_pipeline(
    StandardScaler(), # Scales the FEATURES so Ridge doesn't unfairly penalize smaller-scale stats with large coefficients
    # Tree models do not need this. Dunno why
    Ridge(alpha=1.0)
) #Initial value was 10.0. Changed it on a whim. Peak decision

ridge_model = TransformedTargetRegressor(
    regressor=ridge_pipe,
    func=np.log1p, # Again, only target is the purse share, to reduce skewing
    inverse_func=np.expm1,
)

ridge_scores = cross_validate(
    ridge_model,
    X,
    y,
    groups=auction_group,
    cv=GroupKFold(n_splits=10),
    scoring=["neg_mean_absolute_error", "r2"],
    return_train_score=True,
)

print(f"Train MAE: {-ridge_scores['train_neg_mean_absolute_error'].mean():.4f}")
print(f"Test MAE:  {-ridge_scores['test_neg_mean_absolute_error'].mean():.4f}")
print(f"Train R2:  {ridge_scores['train_r2'].mean():.4f}")
print(f"Test R2:   {ridge_scores['test_r2'].mean():.4f}")

final_model = ridge_model.fit(X, y)
joblib.dump(final_model, MODEL_PATH / "percentage_model.joblib")

run_next(Path(__file__).resolve().with_name("6_pricing_prediction_xgb.py"))