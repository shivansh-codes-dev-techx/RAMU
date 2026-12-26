import os

# Tests must never write live-fetched government data into the real app database.
os.environ["RAMU_PERSIST_GOV_DATA"] = "0"
os.environ["DATA_GOV_API_KEY"] = ""  # unit tests must not call the live API; live smoke test reads .env itself
