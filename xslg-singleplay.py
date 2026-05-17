import joblib
import numpy as np

# Test values for a given batted ball 
test_exit_speed = 98
test_launch_angle = 37

# Load the previously trained xSLG model
trained_model = joblib.load('xslg-model.pkl')

def compute_xslg(exit_speed, launch_ang):
    """
    Calculates the expected Slugging Percentage (xSLG) for a single play.
    """
    # Prepare the input for the model
    input_array = np.array([[exit_speed, launch_ang]])
    
    # Get probabilities for each base outcome: [0.0, 1.0, 2.0, 3.0, 4.0]
    predicted_probs = trained_model.predict_proba(input_array)[0]
    
    # Get the class labels from the model to map them correctly 
    # (Ensures 0.0 matches Out, 1.0 matches Single, etc.)
    classes = trained_model.classes_
    
    # Calculate expected value: Sum of (Probability * BaseValue)
    xslg_value = np.dot(predicted_probs, classes)
    
    # Create a clean breakdown dictionary for printing
    # This dynamically pairs the class value with its probability
    outcome_labels = {0.0: 'Out', 1.0: 'Single', 2.0: 'Double', 3.0: 'Triple', 4.0: 'Home Run'}
    prob_breakdown = {outcome_labels[cl]: prob for cl, prob in zip(classes, predicted_probs)}
    
    return xslg_value, prob_breakdown

# Evaluate and display results
xslg_score, prob_breakdown = compute_xslg(test_exit_speed, test_launch_angle)

print(f"Batted Ball: {test_exit_speed} MPH at {test_launch_angle}°")
print(f"Calculated xSLG: {xslg_score:.3f}")
print("---")
print(f"Outcome Likelihoods:")
for event, prob in prob_breakdown.items():
    print(f"  {event}: {prob:.1%}")