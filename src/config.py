from pathlib import Path

BASE_URL = "https://github.com/HowTheyVote/data/releases/latest/download"

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

# The 10th European Parliament started in July 2024.
# This keeps the first prototype focused on the current parliamentary term.
CURRENT_TERM_START_DATE = "2024-07-16"

VALID_VOTE_POSITIONS = ["FOR", "AGAINST", "ABSTENTION"]
ALL_VOTE_POSITIONS = ["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"]

# Approximate left-to-right ordering for visual grouping in the stylized hemicycle.
# Unknown/new codes are still handled and placed after the known groups.
GROUP_VISUAL_ORDER = {
    "GUE_NGL": 10,
    "THE_LEFT": 10,
    "VERTS_ALE": 20,
    "GREENS_EFA": 20,
    "S_D": 30,
    "RENEW": 40,
    "PPE": 50,
    "EPP": 50,
    "ECR": 60,
    "ID": 70,
    "PFE": 70,
    "ESN": 80,
    "NI": 90,
}
