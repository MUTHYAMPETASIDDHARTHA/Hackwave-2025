import pandas as pd
import joblib

# ===============================
# Load the saved model
# ===============================
model_file = r"C:\Users\srava\OneDrive\Desktop\fertilizer_model.pkl"
saved_data = joblib.load(model_file)

model = saved_data['model']
label_encoders = saved_data['label_encoders']
feature_columns = saved_data['feature_columns']

# ===============================
# Prediction function
# ===============================
def predict_fertilizer(input_dict):
    input_df = pd.DataFrame([input_dict])
    
    # Align columns with training data
    for col in feature_columns:
        if col not in input_df.columns:
            input_df[col] = 0
    input_df = input_df[feature_columns]
    
    # Encode categorical columns safely
    for col, le in label_encoders.items():
        if col in input_df.columns:
            input_df[col] = input_df[col].apply(
                lambda x: x if x in le.classes_ else le.classes_[0]
            )
            input_df[col] = le.transform(input_df[col])
    
    # Predict
    pred = model.predict(input_df)[0]
    fertilizer_name = label_encoders['Fertilizer'].inverse_transform([pred])[0]
    return fertilizer_name

# ===============================
# Take user input
# ===============================
print("🌾 Fertilizer Prediction")
crop = input("Enter Crop Name: ")
nitrogen = int(input("Enter Nitrogen value: "))
phosphorus = int(input("Enter Phosphorus value: "))
potassium = int(input("Enter Potassium value: "))
temperature = float(input("Enter Temperature (°C): "))
humidity = float(input("Enter Humidity (%): "))
soil_type = input("Enter Soil Type: ")
rainfall = float(input("Enter Rainfall (mm): "))

user_input = {
    "Crop": crop,
    "Nitrogen": nitrogen,
    "Phosphorus": phosphorus,
    "Potassium": potassium,
    "Temperature": temperature,
    "Humidity": humidity,
    "Soil_Type": soil_type,
    "Rainfall": rainfall
}

# ===============================
# Predict and display
# ===============================
predicted_fertilizer = predict_fertilizer(user_input)
print(f"\n🌟 Recommended Fertilizer: {predicted_fertilizer}")