from pathlib import Path
import sys
import pandas as pd
from rapidfuzz import process, fuzz

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from functions import OUTPUT_PATH_CLEANED

df_auction = pd.read_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_initial.csv")
df_players = pd.read_csv(OUTPUT_PATH_CLEANED / "players.csv")
df_auction = df_auction.rename(columns={"Player": "Auction_Player_Name"})
print("Datasets loaded!")

df_unique_auction = (
    df_auction[["Auction_Player_Name"]]
    .dropna()
    .drop_duplicates()
    .sort_values("Auction_Player_Name", ignore_index=True)
)
df_players = df_players.drop_duplicates(subset=["Cricsheet_Name"], keep=False)

print(df_unique_auction.shape)

def log_tier(name, df=df_unique_auction):
    filled = df["Player_Id"].notna().sum()
    print(f"{name}: {filled} / {len(df)} matched")

for df, col in [(df_unique_auction, "Auction_Player_Name"), (df_players, "Cricsheet_Name")]:
    df["Full_Cleaned_Name"] = (
        df[col]
        .str.lower()
        .str.strip()
        .str.replace(".", " ", regex=False)
        .str.replace("-", " ", regex=False)
    )
    # Due to dual dataframes in the for loop, if I unindent, it only runs on df_players
    # and leaves df_players maidenless essentially and gives errors
    df["Spaceless_Name"] = df["Full_Cleaned_Name"].str.replace(" ", "", regex=False)
    name_parts = df["Full_Cleaned_Name"].str.split()
    df["Surname"] = name_parts.str[-1]
    df["First_Name"] = name_parts.str[0]
    df["Init_Surname"] = (
        df["First_Name"].str[0] + " " + df["Surname"]
    ).where(name_parts.str.len() >= 2, df["First_Name"])  # type: ignore

## THE TUNNEL
# TIER 1: EXACT MATCHES
tier1 = df_players.set_index("Full_Cleaned_Name")["Player_Id"]
df_unique_auction["Player_Id"] = df_unique_auction["Full_Cleaned_Name"].map(tier1)
log_tier("Tier 1 (Exact)")

# TIER 2: SPACELESS NAMES (use a copy so df_players stays intact)
df_players_t2 = df_players.drop_duplicates(subset=["Spaceless_Name"], keep=False)
tier2 = df_players_t2.set_index("Spaceless_Name")["Player_Id"]
df_unique_auction["Player_Id"] = df_unique_auction["Player_Id"].fillna(
    df_unique_auction["Spaceless_Name"].map(tier2)
)
log_tier("Tier 2 (Spaceless)")
# TIER 3: INITIAL + SURNAME (with full-first-name collision guard)
df_players_t3 = df_players.drop_duplicates(subset=["Init_Surname"], keep=False)
t3_id = df_players_t3.set_index("Init_Surname")["Player_Id"]
t3_first = df_players_t3.set_index("Init_Surname")["First_Name"]

cand_id = df_unique_auction["Init_Surname"].map(t3_id)
cand_first = df_unique_auction["Init_Surname"].map(t3_first)

clash = (
    (df_unique_auction["First_Name"].str.len() > 2)
    & (cand_first.str.len() > 2)
    & (df_unique_auction["First_Name"] != cand_first)
)

df_unique_auction["Player_Id"] = df_unique_auction["Player_Id"].fillna(
    cand_id.where(~clash)
)
log_tier("Tier 3 (Initial + Surname)")

# TIER 4: HIGH-CONFIDENCE FUZZY MATCH
cric_names = df_players["Full_Cleaned_Name"].tolist()
cric_id_map = df_players.set_index("Full_Cleaned_Name")["Player_Id"]

fuzzy_hits = {}
for idx, row in df_unique_auction[df_unique_auction["Player_Id"].isna()].iterrows():
    result = process.extractOne(
        row["Full_Cleaned_Name"],
        cric_names,
        scorer=fuzz.token_sort_ratio,
        score_cutoff=92,
    )
    if result:
        matched_name, score, _ = result
        df_unique_auction.loc[idx, "Player_Id"] = cric_id_map[matched_name]
        fuzzy_hits[row["Auction_Player_Name"]] = (matched_name, round(score, 1))

print(f"\nTier 4 (Fuzzy >= 92) matched: {len(fuzzy_hits)}")
for auc_name, (cric_name, score) in fuzzy_hits.items():
    print(f"  {auc_name} -> {cric_name} ({score})")
log_tier("Tier 4 (Fuzzy >= 92)")


missing_before_manual = df_unique_auction[df_unique_auction["Player_Id"].isna()]["Auction_Player_Name"].tolist()
print(f"\nMissing before manual map ({len(missing_before_manual)}):")
for name in missing_before_manual:
    print(" ", name)
# TIER 5: MANUAL OVERRIDES - created using AI
manual_id_map = {
    # Overseas stars & veterans
    "Aaron Finch": "b8d490fd",             # AJ Finch
    "Ajantha Mendis": "ea0cdc12",          # BAW Mendis
    "Albie Morkel": "c3d35165",            # JA Morkel
    "Andre Russell": "bbd41817",           # AD Russell
    "Ben Cutting": "2e11c706",             # BCJ Cutting
    "Benny Howell": "0bec3a6c",            # BAC Howell
    "Bhanuka Rajapaksa": "6c882e9a",       # PBB Rajapaksa
    "Brad Hogg": "f708a0bc",               # GB Hogg
    "Brendan Taylor": "53597be1",          # BRM Taylor
    "Cameron Green": "eaa76d3c",           # C Green
    "Chris Green": "19b9f399",             # CJ Green
    "Christopher Morris": "fb66ce1f",      # CH Morris
    "Darcy Short": "1a156c88",             # DJM Short
    "Darren Bravo": "14b14cd8",            # DM Bravo
    "Darren Sammy": "c03c6200",            # DJG Sammy
    "Daryl Mitchell": "eade4650",          # DJ Mitchell
    "Dushmantha Chameera": "327b58d3",     # PVD Chameera
    "Dwayne Bravo": "87e562a9",            # DJ Bravo
    "Dwayne Smith": "35205dfc",            # DR Smith
    "Eoin Morgan": "d2a6c0e6",             # EJG Morgan
    "Fabian Allen": "b52ffbbd",            # FA Allen
    "Finn Allen": "bf74b130",              # FH Allen
    "Gus Atkinson": "70d57519",            # AAP Atkinson
    "Hardus Viljoen": "a316d663",          # GC Viljoen
    "Jacob Oram": "3eac9d95",              # JDP Oram
    "James Neesham": "9219eff0",           # JDS Neesham
    "Jeevan Mendis": "9868bc75",           # BMAJ Mendis
    "Joe Denly": "bdadf7da",               # JL Denly
    "Kamindu Mendis": "08548b13",          # PHKD Mendis
    "Keemo Paul": "75224f22",              # KMA Paul
    "Kusal Janith Perera": "f21043a5",     # MDKJ Perera
    "Lasith Malinga": "a12e1d51",          # SL Malinga
    "Michael Hussey": "48fd7349",          # MEK Hussey
    "Moeen Ali": "bb351c23",               # MM Ali
    "Peter Handscomb": "ada15e88",         # PSP Handscomb
    "Rassie Van Der Dussen": "9948e262",   # HE van der Dussen
    "Reece Topley": "8db7f47f",            # RJW Topley
    "Ross Taylor": "b61a3e1a",             # LRPL Taylor
    "Steven Smith": "30a45b23",            # SPD Smith
    "Thisara Perera": "0f12f9df",          # NLTC Perera
    "Zahir Khan Pakteen": "786b7fe8",      # Zahir Khan
    "Zak Foulkes": "30f92334",             # ZGF Foulkes

    # Indian regulars & uncapped matches
    "Aman Khan": "378daa89",               # Aman Hakim Khan
    "Dinesh Karthik": "c03f1114",          # KD Karthik
    "Hanuma Vihari": "94253925",           # GH Vihari
    "Jitesh Sharma": "800d2d97",           # JM Sharma
    "Karn Sharma": "119678fd",             # KV Sharma
    "Kuldip Yadav": "030f3089",            # K Yadav
    "Mohd. Arshad Khan": "12314277",       # Arshad Khan
    "N. Tilak Varma": "b0482a1d",          # Tilak Varma
    "Prabhsimran Singh": "9418198b",       # P Simran Singh
    "Praveen Kumar": "e938e1bc",           # P Kumar
    "Rinku Singh": "0a509d6b",             # RK Singh
    "Rudra Pratap Singh": "c3d1402f",      # RP Singh
    "Sarfaraz Khan": "f088b960",           # SN Khan
    "Shubham Dubey": "6b2ff18f",           # SB Dubey
    "Stuart Binny": "bd17b45f",            # STR Binny
    "Suryakumar Yadav": "271f83cd",        # SA Yadav
    "Syed Khaleel Ahmed": "a2f46292",      # KK Ahmed
    "Unmukt Chand": "0c94f480",            # UBT Chand
    "Veer Pratap Singh": "d718440b",       # V Pratap Singh
    "Yashasvi Jaiswal": "6c19c6e5",        # YBK Jaiswal
    "Yudhvir Charak": "4885bbe6",          # Yudhvir Singh
    "Zaheer Khan": "91a4a398",             # Z Khan
    "Rashid Khan Arman": "5f547c8b",      # Rashid Khan
    "Gurkeerat Singh Mann": "6eb146d2",    # Gurkeerat Singh
    "Akila Dhananjaya" : "5b16a806",
    "Shahbaz Ahamad" : "f9e6e7ef"
}

df_unique_auction["Player_Id"] = df_unique_auction["Player_Id"].fillna(
    df_unique_auction["Auction_Player_Name"].map(manual_id_map)
)

# Print remaining leftovers to review
leftovers = df_unique_auction[df_unique_auction["Player_Id"].isna()]["Auction_Player_Name"].tolist()
print(f"\nRemaining unmatched: {len(leftovers)}")
for name in leftovers:
    print(" ", name)

# MAP BACK TO FULL AUCTION TABLE & SAVE
final_id_map = df_unique_auction.set_index("Auction_Player_Name")["Player_Id"]

# Clear false Tier-3 collisions (these players are not in players.csv) - found using AI
bad_collisions = [
    "Ansh Patel",
    "Rajan Kumar",
    "Ramesh Kumar",
    "Manan Ajay Sharma",
    "Mangesh Yadav",
    "Upendra Singh Yadav",
]
df_unique_auction.loc[
    df_unique_auction["Auction_Player_Name"].isin(bad_collisions), "Player_Id"
] = None

# MAP BACK TO FULL AUCTION TABLE & SAVE
final_id_map = df_unique_auction.set_index("Auction_Player_Name")["Player_Id"]
df_auction["Player_Id"] = df_auction["Auction_Player_Name"].map(final_id_map)
log_tier("Final Mapped Auction Table", df_auction)

# Drop rows with no Player_Id (unmatched)
df_auction = df_auction.dropna(subset=["Player_Id"])
# Drop Auction_Player_Name since it violates 3NF
df_auction = df_auction.drop("Auction_Player_Name", axis=1)
# Reset Auction_Id
df_auction["Auction_Id"] = range(1, len(df_auction) + 1)
df_auction = df_auction[["Auction_Id", "Player_Id", "Role_Id", "Amount", "Team_Id", "Year", "Max_Ipl_Purse_Id", "Player_Purse_Share_Pct"]]
log_tier("Final Mapped Auction Table (after drop)", df_auction)

df_auction.to_csv(OUTPUT_PATH_CLEANED / "merged_auction_data_final.csv", index=False)