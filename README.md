# EU Parliament Hemicycle Explorer

Interactive civic-tech prototype for exploring European Parliament roll-call votes.

## MVP goals

1. Load public HowTheyVote CSV exports.
2. Compute MEP-level metrics:
   - attendance rate
   - abstention rate
   - group rebellion index
   - group loyalty
3. Generate a stylized hemicycle layout.
4. Run a Streamlit app where each square represents a MEP.
5. Switch between coloring by political group and coloring by vote position for a selected roll-call vote.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows PowerShell
pip install -r requirements.txt
```

## Build processed data

```bash
python -m src.build_dataset
```

This downloads the latest public CSV exports from HowTheyVote's stable GitHub release links.

## Run app

```bash
streamlit run app.py
```

## Run tests

```bash
pytest
```

## Methodological note

A MEP is counted as rebelling when their active vote (`FOR`, `AGAINST`, or `ABSTENTION`) differs from the plurality position of their European political group in that same vote. `DID_NOT_VOTE` is treated as non-participation and is excluded from the rebellion denominator.

This is an analytical convention, not an official European Parliament metric.
