
from statsbombpy import sb
from dotenv import load_dotenv
import pandas as pd
import os

load_dotenv()
CREDS = {"user": os.environ["SB_USER"], "passwd": os.environ["SB_PASS"]}
COMP_ID = 13
SEASON_ID = 318


# Ir buscar os jogos da liga e filtrar os do Estrela
matches = sb.matches(competition_id=COMP_ID, season_id=SEASON_ID, creds=CREDS)
print(matches.columns.tolist())

matches.to_parquet("events_final.parquet", index=False)
print("Done")
