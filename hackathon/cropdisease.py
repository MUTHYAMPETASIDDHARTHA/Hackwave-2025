import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
from tkinter import Tk
from tkinter.filedialog import askopenfilename

# Hide the root Tk window
Tk().withdraw()

# Load the trained model
model_path = r"C:\Users\srava\Downloads\crop_disease_model.h5"
model = load_model(model_path)

# Define your classes
classes = ["Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust", 
           "Apple___healthy", "Corn___Cercospora_leaf_spot", "Corn___Common_rust", 
           "Corn___Northern_Leaf_Blight", "Corn___healthy"]  # Example classes

# Function to preprocess the image
def prepare_image(img_path, target_size=(224, 224)):
    img = image.load_img(img_path, target_size=target_size)
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array /= 255.0  # normalize
    return img_array

# Main loop to select images using file dialog
while True:
    print("Select an image file (or cancel to exit)...")
    img_path = askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png")])
    
    if not img_path:  # user cancelled the dialog
        print("Exiting...")
        break

    try:
        img = prepare_image(img_path)
        predictions = model.predict(img)
        predicted_class_index = np.argmax(predictions, axis=1)[0]
        predicted_class = classes[predicted_class_index]
        print(f"Predicted Crop Disease: {predicted_class}\n")
    except Exception as e:
        print(f"Error: {e}. Please try another file.\n")
