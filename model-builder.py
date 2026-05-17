import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# Load full dataset csv
df = pd.read_csv('Master232425.csv')

# Filter for only balls that were put into play with defined outcomes.
# Includes all TaggedHitTypes (bunts, fly balls, groundballs, etc.)
# Excludes only plays with Undefined PlayResult.
balls_in_play = df[
    df['PitchCall'].astype(str).str.strip().eq('InPlay') &
    ~df['PlayResult'].astype(str).str.strip().eq('Undefined')
].copy()

# Normalize raw PlayResult variants so common casing and spelling issues still
# map to the correct bases value.
balls_in_play['PlayResult_clean'] = (
    balls_in_play['PlayResult']
    .astype(str)
    .str.strip()
    .str.lower()
    .str.replace(r'[^a-z0-9]', '', regex=True)
)

outcome_map = {
    'single': 1,
    'double': 2,
    'triple': 3,
    'homerun': 4,
}

# Map specific outcomes to base values; everything else defaults to 0
balls_in_play['Bases'] = balls_in_play['PlayResult_clean'].map(outcome_map).fillna(0).astype(int)

# Convert features to numeric and drop invalid rows before training.
input_features = ['ExitSpeed', 'Angle']
output_label = 'Bases'
balls_in_play[input_features] = balls_in_play[input_features].apply(pd.to_numeric, errors='coerce')

# Remove rows with missing data
clean_data = balls_in_play.dropna(subset=input_features + [output_label])

X = clean_data[input_features]
y = clean_data[output_label]

# Split into train and test groups
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Initialize the model
# We use Classifier because we need the probability of each base category
rf_model = RandomForestClassifier(n_estimators=100, random_state=42)

# Train using the training set
rf_model.fit(X_train, y_train)

# To calculate xSLG, we get the probabilities for each class (0, 1, 2, 3, 4)
# prob_matrix columns correspond to the sorted unique values in y_train
probs = rf_model.predict_proba(X_test)
classes = rf_model.classes_ 

# Calculate expected value: Sum(Probability * BaseValue)
# This gives the xSLG for each plate appearance in the test set
expected_slugging = np.dot(probs, classes)

# Display sample results
test_results = X_test.copy()
test_results['Actual_Bases'] = y_test
test_results['xSLG'] = expected_slugging

print("Sample xSLG Calculations:")
print(test_results.head())

# Generate performance metrics for the classification side
predictions = rf_model.predict(X_test)
results_report = classification_report(y_test, predictions, zero_division=1)
print("\nClassification Report (Base Outcomes):\n", results_report)

# Save trained model
joblib.dump(rf_model, 'xslg-model.pkl')