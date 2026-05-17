import os
import joblib
import pandas as pd
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from tkinter import Tk, filedialog

# Paths & Setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEAM_NAME = 'ORE_BEA'
TEMPLATE_FILE = os.path.join(SCRIPT_DIR, 'Template.pptx')
NAME = 'xslg_leaderboard'
MODEL_FILE = os.path.join(SCRIPT_DIR, 'xslg-model.pkl')

output_folder = os.path.join(SCRIPT_DIR, 'Results')
os.makedirs(output_folder, exist_ok=True)
PPT_OUTPUT = os.path.join(output_folder, f"{NAME}.pptx")

# File Selector
root = Tk()
root.withdraw()  
csv_file = filedialog.askopenfilename(title="Select CSV File", filetypes=[("CSV Files", "*.csv")])
if not csv_file:
    raise Exception("No file selected. Exiting.")

# --- 1. Data Cleaning and Universal PA Event Labeling ---
data = pd.read_csv(csv_file)
model = joblib.load(MODEL_FILE)

# Trackman Columns that group a unique plate appearance
pa_cols = ['GameID', 'Inning', 'Top/Bottom', 'PAofInning']
data = data.sort_values(pa_cols + ['PitchofPA'])

# Extract the absolute final pitch of each PA row
final_pitches = data.groupby(pa_cols).tail(1).copy()

def batter_match_key(name) -> str:
    """Normalize batter string so variant spellings (e.g. A.J. vs AJ) map to one key."""
    if pd.isna(name):
        return ""
    t = str(name).strip().replace(".", "")
    t = " ".join(t.split())
    return t.casefold()


def preferred_batter_display(series: pd.Series) -> str:
    """Pick the most common raw name for a group of rows sharing the same key."""
    s = series.dropna()
    if s.empty:
        return ""
    return s.value_counts().index[0]


def classify_slg_event(row):
    """Explicitly tags outcomes to differentiate an At-Bat from an official non-AB."""
    if row['KorBB'] == 'Walk' or row['PitchCall'] == 'HitByPitch':
        return 'Non-AB'  # Walks and HBPs do not count as At-Bats
    elif row['PlayResult'] == 'Sacrifice':
        return 'Non-AB'  # Sac Bunts/Flies do not count as At-Bats
    elif row['KorBB'] == 'Strikeout':
        return 'Strikeout'
    elif row['PitchCall'] == 'InPlay':
        if row['PlayResult'] in ['Single', 'Double', 'Triple', 'HomeRun']:
            return row['PlayResult']
        elif row['PlayResult'] in ['Out', 'FieldersChoice', 'Error']:
            return 'FieldedOut'
    return 'UntrackedOut'  # Default category for dropped/untracked final play outcomes

final_pitches['EventCategory'] = final_pitches.apply(classify_slg_event, axis=1)

# Filter out non-At-Bats immediately (Walks, HBPs, Sacrifices)
ab_data = final_pitches[final_pitches['EventCategory'] != 'Non-AB'].copy()

# Filter by Team Roster
team_data = ab_data[ab_data['BatterTeam'] == TEAM_NAME].copy()
team_data['BatterKey'] = team_data['Batter'].map(batter_match_key)
team_display = (
    team_data.groupby('BatterKey', sort=False)['Batter']
    .agg(Hitter=preferred_batter_display)
    .reset_index()
)

# --- 2. Calculate Actual and Expected Bases ---
base_weights = {'Strikeout': 0, 'FieldedOut': 0, 'UntrackedOut': 0, 'Single': 1, 'Double': 2, 'Triple': 3, 'HomeRun': 4}
team_data['ActualBases'] = team_data['EventCategory'].map(base_weights)

# Locate rows requiring ML model prediction: Tracked balls hit into play
bip_mask = (team_data['PitchCall'] == 'InPlay') & team_data['ExitSpeed'].notna() & team_data['Angle'].notna()

# Initialize all AB expected bases to 0.0 (Strikeouts/Untracked outs automatically become 0)
team_data['ExpectedBases'] = 0.0

if bip_mask.any():
    probabilities = model.predict_proba(team_data.loc[bip_mask, ['ExitSpeed', 'Angle']])
    # Multiply prediction probabilities by the numerical classes of the model (0, 1, 2, 3, 4)
    team_data.loc[bip_mask, 'ExpectedBases'] = np.sum(probabilities * model.classes_, axis=1)

# --- 3. Run Roster Aggregation ---
# Slugging metrics calculate total accumulated bases divided by True At-Bats
player_summary = team_data.groupby('BatterKey').agg(
    AB=('EventCategory', 'count'),
    BIP=('PitchCall', lambda x: (x == 'InPlay').sum()),
    Avg_EV=('ExitSpeed', 'mean'),
    Max_EV=('ExitSpeed', 'max'),
    Avg_LA=('Angle', 'mean'),
    Total_Actual_Bases=('ActualBases', 'sum'),
    Total_Expected_Bases=('ExpectedBases', 'sum')
).reset_index()

player_summary = player_summary.merge(team_display, on='BatterKey', how='left')
player_summary['SLG'] = player_summary['Total_Actual_Bases'] / player_summary['AB']
player_summary['xSLG'] = player_summary['Total_Expected_Bases'] / player_summary['AB']

# Formatting and Sorting
def flip_name(name):
    if ',' in name:
        last, first = [x.strip() for x in name.split(',', 1)]
        return f"{first} {last}"
    return name

player_summary['Hitter'] = player_summary['Hitter'].apply(flip_name)
player_summary = player_summary.sort_values('xSLG', ascending=False)

# --- 4. Print Table Rows to PowerPoint Slide ---
prs = Presentation(TEMPLATE_FILE)
slide = prs.slides[0]

# Build custom table mapping out all 7 columns
rows, cols = len(player_summary) + 1, 7
table = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1), Inches(9.5), Inches(0.75)).table

# Format table transparency
for r in table.rows:
    for cell in r.cells:
        cell.fill.background()

headers = ['Hitter', 'xSLG', 'Avg EV', 'Max EV', 'Avg LA', 'BIP', 'AB']
for col_idx, text in enumerate(headers):
    cell = table.cell(0, col_idx)
    cell.text = text
    for p in cell.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for run in p.runs:
            run.font.bold = True
            run.font.size = Pt(13)

for row_idx, (_, row) in enumerate(player_summary.iterrows(), start=1):
    row_values = [
        row['Hitter'], f"{row['xSLG']:.3f}", f"{row['Avg_EV']:.1f}", 
        f"{row['Max_EV']:.1f}", f"{row['Avg_LA']:.1f}°", str(int(row['BIP'])), str(int(row['AB']))
    ]
    for col_idx, val in enumerate(row_values):
        cell = table.cell(row_idx, col_idx)
        cell.text = "—" if "nan" in val.lower() else val
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for run in p.runs:
                run.font.size = Pt(11)
                if col_idx in [0, 1]:
                    run.font.bold = True

prs.save(PPT_OUTPUT)
print(f"Cleaned xSLG presentation saved to: {PPT_OUTPUT}")