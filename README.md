# xSLG Leaderboard

This repository generates a PowerPoint leaderboard showing expected slugging performance (xSLG) for batters from a Trackman CSV export.

## Overview

There are two Python scripts in this project:

- `leaderboard.py`
- `xslg-leaderboard.py`

Both scripts:

- prompt the user to select a Trackman CSV file using a file dialog
- load a trained model from `xslg-model.pkl`
- normalize batter names to handle variants like `A.J.` vs `AJ`
- compute expected bases for tracked balls in play using `ExitSpeed` and `Angle`
- aggregate batter statistics by normalized player key
- build a PowerPoint slide from `Template.pptx`
- save the result into the `Results` folder

## What the code does

### Name Normalization

The helper function `batter_match_key(name)` standardizes batter names by:

- removing periods
- trimming whitespace
- collapsing multiple spaces
- lowercasing the result

This ensures multiple spellings of the same hitter are grouped together.

### Expected Slugging (xSLG)

The scripts estimate expected bases for balls hit into play using a pre-trained joblib model.

- `ExitSpeed` and `Angle` are used as input features
- the model returns class probabilities for base values
- expected bases are computed as the weighted sum of probabilities and base values

### Aggregation and Output

Batters are grouped by the normalized key, and the output includes:

- total plate appearances (AB)
- number of balls in play (BIP)
- average exit velocity (Avg EV)
- max exit velocity (Max EV)
- average launch angle (Avg LA)
- expected slugging (`xSLG`)

The final report is saved as a PowerPoint file in the `Results` folder.

## File Descriptions

- `leaderboard.py` — main leaderboard generation script with batter key normalization and PowerPoint output
- `xslg-leaderboard.py` — alternate or updated script that also generates xSLG leaderboard output
- `Template.pptx` — PowerPoint template used as the base slide
- `xslg-model.pkl` — trained model used to compute expected slugging values

## Credits

- Author: Kellen Swanson
