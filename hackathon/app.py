from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
import datetime
import pandas as pd
import joblib
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import os
from werkzeug.utils import secure_filename
import base64
from io import BytesIO
import re
import sys

# Import modular components
try:
    from soil_parser import parse_soil_report, PDF_AVAILABLE as SOIL_PDF_AVAILABLE
    from fertilizer_logic import generate_recommendation_report, get_crop_standard, CROP_STANDARDS
    from routes.fertilizer import register_fertilizer_routes
    MODULAR_FERTILIZER_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Modular fertilizer components not available: {e}")
    MODULAR_FERTILIZER_AVAILABLE = False
try:
    import PyPDF2
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("Warning: PDF libraries not installed. PDF extraction will not work.")
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("Warning: OpenCV not installed. Soil image recognition may not work.")

app = Flask(__name__)
CORS(app)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load models (with error handling for missing files)
crop_disease_model = None
fertilizer_model_data = None
soil_type_model = None

try:
    crop_disease_model_path = r"C:\Users\srava\Downloads\crop_disease_model.h5"
    if os.path.exists(crop_disease_model_path):
        crop_disease_model = load_model(crop_disease_model_path)
        print("Crop disease model loaded successfully")
except Exception as e:
    print(f"Warning: Could not load crop disease model: {e}")

try:
    fertilizer_model_path = r"C:\Users\srava\OneDrive\Desktop\fertilizer_model.pkl"
    if os.path.exists(fertilizer_model_path):
        fertilizer_model_data = joblib.load(fertilizer_model_path)
        print("Fertilizer model loaded successfully")
except Exception as e:
    print(f"Warning: Could not load fertilizer model: {e}")

# Try to load soil type recognition model (if available)
try:
    soil_model_path = r"C:\Users\srava\OneDrive\Desktop\soil_type_model.h5"
    if os.path.exists(soil_model_path):
        soil_type_model = load_model(soil_model_path)
        print("Soil type recognition model loaded successfully")
except Exception as e:
    print(f"Warning: Could not load soil type model: {e}")
    print("Note: Soil image recognition will use fallback method")

# Soil type classes
SOIL_TYPE_CLASSES = ["Sandy", "Loamy", "Clayey", "Black", "Red"]

# Crop disease classes
CROP_DISEASE_CLASSES = [
    "Apple___Apple_scab", "Apple___Black_rot", "Apple___Cedar_apple_rust",
    "Apple___healthy", "Corn___Cercospora_leaf_spot", "Corn___Common_rust",
    "Corn___Northern_Leaf_Blight", "Corn___healthy"
]

# Disease knowledge base with remedies
DISEASE_KNOWLEDGE = {
    "Apple___Apple_scab": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Initial symptoms appearing"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Disease spreading"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Severe infection, immediate action required"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Mancozeb or Captan",
            "application": "Spray every 7-10 days",
            "duration": "Apply for 3-4 weeks or until symptoms subside",
            "fertilizer": "Reduce nitrogen, increase potassium",
            "additional": "Remove infected leaves, ensure proper air circulation"
        }
    },
    "Apple___Black_rot": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Black lesions beginning"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Rot spreading"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Extensive rot damage"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Thiophanate-methyl or Propiconazole",
            "application": "Spray every 10-14 days",
            "duration": "Apply for 4-6 weeks",
            "fertilizer": "Apply balanced NPK fertilizer",
            "additional": "Prune affected branches, dispose of infected fruit"
        }
    },
    "Apple___Cedar_apple_rust": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Orange spots appearing"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Rust spreading"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Severe rust infection"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Myclobutanil or Propiconazole",
            "application": "Spray every 7-10 days during growing season",
            "duration": "Apply for 4-5 weeks",
            "fertilizer": "Apply sulfur-based fertilizer",
            "additional": "Remove cedar trees nearby if possible, prune infected areas"
        }
    },
    "Corn___Cercospora_leaf_spot": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Small spots on leaves"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Spots enlarging and merging"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Extensive leaf damage"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Azoxystrobin or Propiconazole",
            "application": "Spray every 10-14 days",
            "duration": "Apply for 3-4 weeks",
            "fertilizer": "Apply nitrogen-based fertilizer, increase potassium",
            "additional": "Remove infected leaves, practice crop rotation"
        }
    },
    "Corn___Common_rust": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Rust pustules forming"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Rust spreading on leaves"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Severe rust damage"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Triazole fungicides or Mancozeb",
            "application": "Spray every 7-10 days",
            "duration": "Apply for 3-4 weeks",
            "fertilizer": "Apply balanced fertilizer, ensure adequate phosphorus",
            "additional": "Use rust-resistant varieties, maintain plant spacing"
        }
    },
    "Corn___Northern_Leaf_Blight": {
        "condition_stages": {
            "initial": {"min_confidence": 0, "max_confidence": 50, "description": "Initial Stage - Very early signs, monitoring recommended"},
            "early": {"min_confidence": 50, "max_confidence": 70, "description": "Early Infection - Lesions appearing on lower leaves"},
            "moderate": {"min_confidence": 70, "max_confidence": 85, "description": "Moderate Infection - Blight spreading upward"},
            "critical": {"min_confidence": 85, "max_confidence": 100, "description": "Critical Stage - Severe blight affecting entire plant"}
        },
        "severity_mapping": {
            "Very Low": {"min_confidence": 0, "max_confidence": 50},
            "Low": {"min_confidence": 50, "max_confidence": 70},
            "Medium": {"min_confidence": 70, "max_confidence": 85},
            "High": {"min_confidence": 85, "max_confidence": 100}
        },
        "remedies": {
            "fungicide": "Pyraclostrobin or Tebuconazole",
            "application": "Spray every 7-14 days",
            "duration": "Apply for 4-6 weeks",
            "fertilizer": "Apply nitrogen fertilizer, increase potassium levels",
            "additional": "Remove infected crop residue, use resistant hybrids"
        }
    },
    "Apple___healthy": {
        "condition_stages": {
            "healthy": {"min_confidence": 0, "max_confidence": 100, "description": "Healthy - No disease detected"}
        },
        "severity_mapping": {
            "None": {"min_confidence": 0, "max_confidence": 100}
        },
        "remedies": {
            "maintenance": "Continue regular care",
            "application": "Regular monitoring",
            "duration": "Ongoing",
            "fertilizer": "Maintain balanced NPK fertilization",
            "additional": "Continue good agricultural practices"
        }
    },
    "Corn___healthy": {
        "condition_stages": {
            "healthy": {"min_confidence": 0, "max_confidence": 100, "description": "Healthy - No disease detected"}
        },
        "severity_mapping": {
            "None": {"min_confidence": 0, "max_confidence": 100}
        },
        "remedies": {
            "maintenance": "Continue regular care",
            "application": "Regular monitoring",
            "duration": "Ongoing",
            "fertilizer": "Maintain balanced NPK fertilization",
            "additional": "Continue good agricultural practices"
        }
    }
}

def get_condition_stage(confidence, disease_name):
    """Determine the condition stage based on confidence level"""
    if disease_name not in DISEASE_KNOWLEDGE:
        return {"stage": "unknown", "description": "Stage cannot be determined"}
    
    knowledge = DISEASE_KNOWLEDGE[disease_name]
    stages = knowledge.get("condition_stages", {})
    
    # Ensure confidence is within valid range
    confidence = max(0, min(100, float(confidence)))
    
    # Sort stages by min_confidence to ensure proper order
    stage_list = sorted(stages.items(), key=lambda x: x[1]["min_confidence"])
    
    # Check ranges - use exclusive upper bound for all except the last range
    for i, (stage_name, stage_data) in enumerate(stage_list):
        min_conf = float(stage_data["min_confidence"])
        max_conf = float(stage_data["max_confidence"])
        
        # Last stage uses inclusive upper bound, others use exclusive
        if i == len(stage_list) - 1:
            # Last range: inclusive on both sides
            if min_conf <= confidence <= max_conf:
                return {
                    "stage": stage_name,
                    "description": stage_data["description"]
                }
        else:
            # Not last range: inclusive lower, exclusive upper
            if min_conf <= confidence < max_conf:
                return {
                    "stage": stage_name,
                    "description": stage_data["description"]
                }
    
    return {"stage": "unknown", "description": "Stage cannot be determined"}

def get_severity_level(confidence, disease_name):
    """Determine severity level based on confidence"""
    if disease_name not in DISEASE_KNOWLEDGE:
        return "Unknown"
    
    knowledge = DISEASE_KNOWLEDGE[disease_name]
    severity_map = knowledge.get("severity_mapping", {})
    
    # Ensure confidence is within valid range
    confidence = max(0, min(100, float(confidence)))
    
    # Sort severities by min_confidence to ensure proper order
    severity_list = sorted(severity_map.items(), key=lambda x: x[1]["min_confidence"])
    
    # Check ranges - use exclusive upper bound for all except the last range
    for i, (severity, range_data) in enumerate(severity_list):
        min_conf = float(range_data["min_confidence"])
        max_conf = float(range_data["max_confidence"])
        
        # Last severity uses inclusive upper bound, others use exclusive
        if i == len(severity_list) - 1:
            # Last range: inclusive on both sides
            if min_conf <= confidence <= max_conf:
                return severity
        else:
            # Not last range: inclusive lower, exclusive upper
            if min_conf <= confidence < max_conf:
                return severity
    
    return "Unknown"

def get_remedies(disease_name):
    """Get treatment remedies for the disease"""
    if disease_name not in DISEASE_KNOWLEDGE:
        return {
            "fungicide": "Consult agricultural expert",
            "application": "Follow product instructions",
            "duration": "As recommended",
            "fertilizer": "Balanced NPK",
            "additional": "Practice good agricultural practices"
        }
    
    return DISEASE_KNOWLEDGE[disease_name].get("remedies", {})

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/weather', methods=['GET'])
def get_weather():
    city = request.args.get('city', 'Hyderabad')
    
    try:
        # Geocode city
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo_params = {"name": city, "count": 1, "language": "en", "format": "json"}
        geo_response = requests.get(geo_url, params=geo_params, timeout=10)
        
        if geo_response.status_code != 200:
            return jsonify({"error": "Geocoding failed"}), 500
        
        geo_data = geo_response.json()
        if "results" not in geo_data or not geo_data["results"]:
            return jsonify({"error": "City not found"}), 404
        
        location = geo_data["results"][0]
        lat = location["latitude"]
        lon = location["longitude"]
        
        # Fetch weather
        weather_url = "https://api.open-meteo.com/v1/forecast"
        weather_params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,relativehumidity_2m,precipitation,weathercode",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
            "forecast_days": 7,
            "timezone": "auto",
            "current_weather": True
        }
        
        weather_response = requests.get(weather_url, params=weather_params, timeout=10)
        weather_data = weather_response.json()
        
        current = weather_data.get("current_weather", {})
        hourly = weather_data.get("hourly", {})
        daily = weather_data.get("daily", {})
        
        # Calculate statistics
        temps = hourly.get("temperature_2m", [])
        prec = hourly.get("precipitation", [])
        hums = hourly.get("relativehumidity_2m", [])
        
        # Safe slicing - ensure we have at least 24 hours of data
        temps_24 = temps[:24] if len(temps) >= 24 else temps
        prec_24 = prec[:24] if len(prec) >= 24 else prec
        hums_24 = hums[:24] if len(hums) >= 24 else hums
        
        result = {
            "location": {
                "name": location.get("name", city),
                "country": location.get("country", "")
            },
            "current": {
                "temperature": current.get("temperature", 0),
                "weathercode": current.get("weathercode", 0),
                "humidity": hums[0] if len(hums) > 0 else 0
            },
            "today": {
                "avg_temp": round(sum(temps_24) / len(temps_24), 1) if temps_24 else 0,
                "max_temp": round(max(temps_24), 1) if temps_24 else 0,
                "min_temp": round(min(temps_24), 1) if temps_24 else 0,
                "avg_humidity": round(sum(hums_24) / len(hums_24), 1) if hums_24 else 0,
                "total_rainfall": round(sum(prec_24), 1) if prec_24 else 0
            },
            "forecast": []
        }
        
        # Add daily forecast
        daily_times = daily.get("time", [])
        daily_max = daily.get("temperature_2m_max", [])
        daily_min = daily.get("temperature_2m_min", [])
        daily_precip = daily.get("precipitation_sum", [])
        daily_weathercode = daily.get("weathercode", [])
        
        forecast_days = min(7, len(daily_times), len(daily_max), len(daily_min), len(daily_precip))
        for i in range(forecast_days):
            result["forecast"].append({
                "date": daily_times[i] if i < len(daily_times) else "",
                "max_temp": round(daily_max[i], 1) if i < len(daily_max) else 0,
                "min_temp": round(daily_min[i], 1) if i < len(daily_min) else 0,
                "precipitation": round(daily_precip[i], 1) if i < len(daily_precip) else 0,
                "weathercode": daily_weathercode[i] if i < len(daily_weathercode) else 0
            })
        
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Fertilizer recommendation knowledge base
FERTILIZER_RULES = {
    "Urea": {"n_content": 46, "p_content": 0, "k_content": 0, "description": "Urea - High nitrogen content (46%), ideal for nitrogen deficiency"},
    "DAP": {"n_content": 18, "p_content": 46, "k_content": 0, "description": "DAP (Diammonium Phosphate) - Nitrogen and phosphorus, ideal for P deficiency"},
    "MOP": {"n_content": 0, "p_content": 0, "k_content": 60, "description": "MOP (Muriate of Potash) - High potassium (60%), ideal for K deficiency"},
    "SSP": {"n_content": 0, "p_content": 16, "k_content": 0, "description": "SSP (Single Super Phosphate) - Phosphorus source (16%), good for P deficiency"},
    "NPK_10_26_26": {"n_content": 10, "p_content": 26, "k_content": 26, "description": "NPK 10-26-26 - Balanced NPK for overall nutrition"},
    "NPK_19_19_19": {"n_content": 19, "p_content": 19, "k_content": 19, "description": "NPK 19-19-19 - Balanced complete fertilizer"},
    "NPK_20_20_20": {"n_content": 20, "p_content": 20, "k_content": 20, "description": "NPK 20-20-20 - High balanced complete fertilizer"}
}

# Optimal NPK ranges for different crops (kg/ha)
CROP_NPK_REQUIREMENTS = {
    "Rice": {"n_min": 80, "n_max": 120, "p_min": 40, "p_max": 60, "k_min": 40, "k_max": 60},
    "Wheat": {"n_min": 100, "n_max": 150, "p_min": 50, "p_max": 80, "k_min": 40, "k_max": 60},
    "Maize": {"n_min": 120, "n_max": 180, "p_min": 40, "p_max": 60, "k_min": 40, "k_max": 80},
    "Cotton": {"n_min": 100, "n_max": 150, "p_min": 40, "p_max": 60, "k_min": 50, "k_max": 80},
    "Sugarcane": {"n_min": 150, "n_max": 250, "p_min": 50, "p_max": 80, "k_min": 80, "k_max": 120}
}

def analyze_npk_deficiencies(crop, n, p, k):
    """Analyze NPK levels and identify deficiencies"""
    deficiencies = []
    explanations = []
    
    # Get crop requirements (default to Rice if not found)
    requirements = CROP_NPK_REQUIREMENTS.get(crop.title(), CROP_NPK_REQUIREMENTS["Rice"])
    
    # Check Nitrogen
    if n < requirements["n_min"]:
        deficiency_level = (requirements["n_min"] - n) / requirements["n_min"]
        if deficiency_level > 0.5:
            severity = "Critical"
            deficiencies.append("N")
            explanations.append(f"Critical N deficiency ({n} vs required {requirements['n_min']}-{requirements['n_max']} kg/ha)")
        elif deficiency_level > 0.3:
            severity = "Moderate"
            deficiencies.append("N")
            explanations.append(f"Moderate N deficiency ({n} vs required {requirements['n_min']}-{requirements['n_max']} kg/ha)")
        else:
            severity = "Low"
            deficiencies.append("N")
            explanations.append(f"Low N detected ({n} vs required {requirements['n_min']}-{requirements['n_max']} kg/ha)")
    elif n > requirements["n_max"]:
        explanations.append(f"High N levels detected ({n} kg/ha) - may need reduction")
    
    # Check Phosphorus
    if p < requirements["p_min"]:
        deficiency_level = (requirements["p_min"] - p) / requirements["p_min"]
        if deficiency_level > 0.5:
            severity = "Critical"
            deficiencies.append("P")
            explanations.append(f"Critical P deficiency ({p} vs required {requirements['p_min']}-{requirements['p_max']} kg/ha)")
        elif deficiency_level > 0.3:
            severity = "Moderate"
            deficiencies.append("P")
            explanations.append(f"Moderate P deficiency ({p} vs required {requirements['p_min']}-{requirements['p_max']} kg/ha)")
        else:
            severity = "Low"
            deficiencies.append("P")
            explanations.append(f"Low P detected ({p} vs required {requirements['p_min']}-{requirements['p_max']} kg/ha)")
    elif p > requirements["p_max"]:
        explanations.append(f"High P levels detected ({p} kg/ha) - may need reduction")
    
    # Check Potassium
    if k < requirements["k_min"]:
        deficiency_level = (requirements["k_min"] - k) / requirements["k_min"]
        if deficiency_level > 0.5:
            severity = "Critical"
            deficiencies.append("K")
            explanations.append(f"Critical K deficiency ({k} vs required {requirements['k_min']}-{requirements['k_max']} kg/ha)")
        elif deficiency_level > 0.3:
            severity = "Moderate"
            deficiencies.append("K")
            explanations.append(f"Moderate K deficiency ({k} vs required {requirements['k_min']}-{requirements['k_max']} kg/ha)")
        else:
            severity = "Low"
            deficiencies.append("K")
            explanations.append(f"Low K detected ({k} vs required {requirements['k_min']}-{requirements['k_max']} kg/ha)")
    elif k > requirements["k_max"]:
        explanations.append(f"High K levels detected ({k} kg/ha) - may need reduction")
    
    return deficiencies, explanations

def recommend_fertilizer_rules_based(crop, n, p, k, soil_type, temperature, humidity, rainfall):
    """Rule-based fertilizer recommendation with explanations"""
    deficiencies, explanations = analyze_npk_deficiencies(crop, n, p, k)
    
    recommendations = []
    confidence = 85.0
    reasoning = []
    
    # Primary recommendation based on deficiencies
    if "P" in deficiencies and "K" in deficiencies and "N" in deficiencies:
        # All three deficient - use balanced NPK
        recommendations.append("NPK_19_19_19")
        reasoning.append("All NPK deficient - balanced complete fertilizer recommended")
        confidence = 90.0
    elif "P" in deficiencies and "K" in deficiencies:
        # P and K deficient
        recommendations.append("NPK_10_26_26")
        reasoning.append("Phosphorus and Potassium deficient - high P&K NPK recommended")
        confidence = 88.0
    elif "P" in deficiencies and "N" in deficiencies:
        # P and N deficient - DAP or NPK
        if p < 20:  # Very low P
            recommendations.append("DAP")
            reasoning.append("Critical P deficiency - DAP recommended for high phosphorus")
            confidence = 92.0
        else:
            recommendations.append("NPK_19_19_19")
            reasoning.append("N and P deficient - balanced NPK recommended")
            confidence = 85.0
    elif "K" in deficiencies and "N" in deficiencies:
        # K and N deficient
        recommendations.append("NPK_19_19_19")
        reasoning.append("N and K deficient - balanced NPK recommended")
        confidence = 87.0
    elif "P" in deficiencies:
        # Only P deficient
        if p < 15:  # Very low P
            recommendations.append("DAP")
            reasoning.append("Critical P deficiency - DAP (18% N, 46% P) recommended")
            confidence = 95.0
        else:
            recommendations.append("SSP")
            reasoning.append("Low P detected - SSP (16% P) recommended for phosphorus correction")
            confidence = 90.0
    elif "K" in deficiencies:
        # Only K deficient
        recommendations.append("MOP")
        reasoning.append("K deficiency detected - MOP (60% K) recommended for potassium correction")
        confidence = 92.0
    elif "N" in deficiencies:
        # Only N deficient
        recommendations.append("Urea")
        reasoning.append("N deficiency detected - Urea (46% N) recommended for nitrogen correction")
        confidence = 94.0
    else:
        # All nutrients adequate - maintenance recommendation
        recommendations.append("NPK_19_19_19")
        reasoning.append("NPK levels adequate - balanced maintenance fertilizer recommended")
        confidence = 75.0
        explanations.append("All NPK levels are within acceptable range - maintenance dose recommended")
    
    # Environmental adjustments
    if temperature > 35:
        reasoning.append("High temperature detected - consider split application")
        confidence = max(70.0, confidence - 5)
    if rainfall > 100:
        reasoning.append("High rainfall - consider water-soluble fertilizers")
        confidence = max(70.0, confidence - 3)
    if humidity < 40:
        reasoning.append("Low humidity - ensure proper irrigation during application")
        confidence = max(75.0, confidence - 2)
    
    # Soil type adjustments
    if soil_type == "Sandy":
        reasoning.append("Sandy soil - nutrients leach quickly, consider frequent applications")
    elif soil_type == "Clayey":
        reasoning.append("Clayey soil - good nutrient retention, standard application suitable")
    elif soil_type == "Black":
        reasoning.append("Black soil - high fertility, may require lower doses")
        confidence = min(95.0, confidence + 5)
    
    return recommendations, confidence, reasoning, explanations

@app.route('/api/fertilizer', methods=['POST'])
def predict_fertilizer():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        crop = data.get("crop", "").strip()
        n = float(data.get("nitrogen", 0))
        p = float(data.get("phosphorus", 0))
        k = float(data.get("potassium", 0))
        temperature = float(data.get("temperature", 0))
        humidity = float(data.get("humidity", 0))
        soil_type = data.get("soil_type", "").strip()
        rainfall = float(data.get("rainfall", 0))
        
        # Validate inputs
        if not crop:
            return jsonify({"error": "Crop name is required"}), 400
        if n < 0 or p < 0 or k < 0:
            return jsonify({"error": "NPK values cannot be negative"}), 400
        
        # Try ML model first if available
        ml_prediction = None
        ml_confidence = 0.0
        
        if fertilizer_model_data is not None:
            try:
                if 'model' in fertilizer_model_data and 'label_encoders' in fertilizer_model_data and 'feature_columns' in fertilizer_model_data:
                    model = fertilizer_model_data['model']
                    label_encoders = fertilizer_model_data['label_encoders']
                    feature_columns = fertilizer_model_data['feature_columns']
                    
                    input_dict = {
                        "Crop": crop,
                        "Nitrogen": n,
                        "Phosphorus": p,
                        "Potassium": k,
                        "Temperature": temperature,
                        "Humidity": humidity,
                        "Soil_Type": soil_type,
                        "Rainfall": rainfall
                    }
                    
                    input_df = pd.DataFrame([input_dict])
                    
                    # Align columns
                    for col in feature_columns:
                        if col not in input_df.columns:
                            input_df[col] = 0
                    input_df = input_df[feature_columns]
                    
                    # Encode categorical columns
                    for col, le in label_encoders.items():
                        if col in input_df.columns:
                            input_df[col] = input_df[col].apply(
                                lambda x: x if x in le.classes_ else le.classes_[0]
                            )
                            input_df[col] = le.transform(input_df[col])
                    
                    # Predict
                    pred_result = model.predict(input_df)
                    if len(pred_result) > 0:
                        pred = pred_result[0]
                        if 'Fertilizer' in label_encoders:
                            ml_prediction = label_encoders['Fertilizer'].inverse_transform([pred])[0]
                            # Estimate ML confidence (simplified - would need prediction probabilities)
                            ml_confidence = 75.0  # Default ML confidence
            except Exception as e:
                print(f"ML model prediction failed: {e}")
        
        # Use modular recommendation system if available (more accurate)
        if MODULAR_FERTILIZER_AVAILABLE:
            soil_npk = {
                'nitrogen': n,
                'phosphorus': p,
                'potassium': k
            }
            modular_result = generate_recommendation_report(soil_npk, crop)
            
            if modular_result.get("success"):
                # Use modular result which includes comparison with standards
                comparison = modular_result.get("comparison", {})
                rec_result = modular_result.get("recommendations", {})
                
                # Combine with ML if available
                if ml_prediction and not rec_result.get("is_balanced"):
                    if ml_prediction in rec_result.get("recommendations", []):
                        rec_result["confidence"] = min(98.0, rec_result.get("confidence", 85) + 5)
                
                return jsonify({
                    "fertilizer": rec_result.get("recommendations", [""])[0] if rec_result.get("recommendations") else "None",
                    "confidence": rec_result.get("confidence", 85.0),
                    "explanations": [
                        f"N: {comparison['analysis']['nitrogen']['soil_value']} vs standard {comparison['analysis']['nitrogen']['standard_value']} ({comparison['analysis']['nitrogen']['status']})",
                        f"P: {comparison['analysis']['phosphorus']['soil_value']} vs standard {comparison['analysis']['phosphorus']['standard_value']} ({comparison['analysis']['phosphorus']['status']})",
                        f"K: {comparison['analysis']['potassium']['soil_value']} vs standard {comparison['analysis']['potassium']['standard_value']} ({comparison['analysis']['potassium']['status']})"
                    ],
                    "reasoning": rec_result.get("reasoning", []),
                    "recommendations": rec_result.get("recommendations", []),
                    "fertilizer_info": rec_result.get("fertilizer_details", [{}])[0] if rec_result.get("fertilizer_details") else {},
                    "npk_levels": {"n": n, "p": p, "k": k},
                    "crop": crop,
                    "is_balanced": rec_result.get("is_balanced", False),
                    "comparison": comparison,
                    "message": rec_result.get("message", "")
                })
        
        # Fallback to original rule-based system
        recommendations, confidence, reasoning, explanations = recommend_fertilizer_rules_based(
            crop, n, p, k, soil_type, temperature, humidity, rainfall
        )
        
        primary_recommendation = recommendations[0]
        
        # Combine ML and rule-based (if both available)
        if ml_prediction:
            if ml_prediction == primary_recommendation:
                # Both agree - boost confidence
                confidence = min(98.0, confidence + 10)
                reasoning.insert(0, f"ML model and rule-based analysis both recommend {primary_recommendation}")
            else:
                # Disagreement - use rule-based with note
                reasoning.insert(0, f"ML suggests {ml_prediction}, but rule-based analysis recommends {primary_recommendation} based on NPK deficiencies")
                confidence = max(75.0, confidence - 5)
        
        # Get fertilizer details
        fertilizer_info = FERTILIZER_RULES.get(primary_recommendation, {
            "description": f"{primary_recommendation} - Recommended based on analysis"
        })
        
        return jsonify({
            "fertilizer": primary_recommendation,
            "confidence": round(confidence, 1),
            "explanations": explanations,
            "reasoning": reasoning,
            "recommendations": recommendations,
            "fertilizer_info": fertilizer_info,
            "npk_levels": {"n": n, "p": p, "k": k},
            "crop": crop
        })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/extract-soil-report', methods=['POST'])
def extract_soil_report():
    """Extract data from uploaded soil test PDF (Legacy endpoint - now uses modular parser)"""
    if MODULAR_FERTILIZER_AVAILABLE:
        # Use modular parser if available
        try:
            if 'pdf' not in request.files:
                return jsonify({"error": "No PDF file provided"}), 400
            
            pdf_file = request.files['pdf']
            if pdf_file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            if not pdf_file.filename.lower().endswith('.pdf'):
                return jsonify({"error": "File must be a PDF"}), 400
            
            # Save PDF temporarily
            filename = secure_filename(pdf_file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            pdf_file.save(filepath)
            
            try:
                # Use modular parser
                parsed_data = parse_soil_report(filepath, file_type='pdf')
                
                return jsonify({
                    "success": True,
                    "data": {
                        "crop": parsed_data.get("crop", ""),
                        "nitrogen": parsed_data.get("nitrogen"),
                        "phosphorus": parsed_data.get("phosphorus"),
                        "potassium": parsed_data.get("potassium"),
                        "soil_type": ""  # Not extracted in parser
                    },
                    "raw_text_preview": parsed_data.get("raw_text", "")[:500]
                })
            finally:
                # Clean up
                if os.path.exists(filepath):
                    os.remove(filepath)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    else:
        # Fallback to original implementation
        if not PDF_AVAILABLE:
            return jsonify({"error": "PDF extraction libraries not available"}), 503
        
        return jsonify({"error": "Legacy extraction temporarily unavailable"}), 503

def validate_soil_image_enhanced(img_array):
    """
    Enhanced validation using multiple techniques to detect non-soil images
    Returns: (is_valid, validation_score, validation_message, detected_objects)
    """
    validation_score = 0.0
    validation_checks = []
    detected_issues = []
    
    if len(img_array.shape) != 3:
        return False, 0.0, "Invalid image format", []
    
    # Convert to numpy array if needed
    if not isinstance(img_array, np.ndarray):
        img_array = np.array(img_array)
    
    h, w = img_array.shape[:2]
    
    # Check 1: Image dimensions
    if h < 50 or w < 50:
        return False, 0.0, "Image too small - please upload a clearer image", []
    validation_score += 10.0
    
    # Check 2: Color variance (soil has natural variation)
    r_var = np.var(img_array[:, :, 0])
    g_var = np.var(img_array[:, :, 1])
    b_var = np.var(img_array[:, :, 2])
    avg_variance = (r_var + g_var + b_var) / 3
    
    if avg_variance < 150:
        detected_issues.append("too_uniform")
        validation_checks.append(("Variance too low", False))
    elif avg_variance > 5000:
        detected_issues.append("too_varied")
        validation_checks.append(("Variance too high", False))
    else:
        validation_score += 20.0
        validation_checks.append(("Color variance OK", True))
    
    # Check 3: Color distribution analysis
    rgb_mean = img_array.mean(axis=(0, 1))
    rgb_std = img_array.std(axis=(0, 1))
    r, g, b = rgb_mean[0], rgb_mean[1], rgb_mean[2]
    
    # Soil colors are typically earth tones (browns, reds, blacks, yellows)
    # Check for unnatural dominant colors
    max_channel_idx = np.argmax(rgb_mean)
    max_val = rgb_mean[max_channel_idx]
    
    # Too much blue or green dominance (not typical of soil)
    if max_channel_idx == 2 and g > 150 and b > 150:  # Blue/cyan dominant
        detected_issues.append("blue_dominant")
        validation_checks.append(("Blue/cyan dominant - not typical soil", False))
    elif max_channel_idx == 1 and g > r + 50 and g > b + 50:  # Green dominant
        detected_issues.append("green_dominant")
        validation_checks.append(("Green dominant - not typical soil", False))
    else:
        validation_score += 15.0
        validation_checks.append(("Color distribution OK", True))
    
    # Check 4: Edge density analysis (using OpenCV if available)
    edge_score = 0.0
    if CV2_AVAILABLE:
        try:
            gray = cv2.cvtColor(img_array.astype(np.uint8), cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / (h * w)
            
            # Soil has moderate edge density (0.01 to 0.3)
            if edge_density > 0.4:
                detected_issues.append("too_many_edges")
                validation_checks.append(("Too many sharp edges - likely detailed objects", False))
            elif edge_density < 0.005:
                detected_issues.append("too_smooth")
                validation_checks.append(("Too smooth - likely not soil texture", False))
            else:
                edge_score = 20.0
                validation_score += edge_score
                validation_checks.append(("Edge density OK", True))
        except Exception as e:
            validation_checks.append(("Edge analysis unavailable", None))
    else:
        validation_checks.append(("Edge analysis not available", None))
    
    # Check 5: Texture analysis using variance in small regions
    try:
        # Divide image into blocks and check variance in each
        block_size = 32
        texture_score = 0.0
        high_var_blocks = 0
        total_blocks = 0
        
        for i in range(0, h - block_size, block_size):
            for j in range(0, w - block_size, block_size):
                block = img_array[i:i+block_size, j:j+block_size]
                block_var = np.var(block)
                total_blocks += 1
                if 200 < block_var < 3000:  # Reasonable variance range
                    high_var_blocks += 1
        
        if total_blocks > 0:
            texture_ratio = high_var_blocks / total_blocks
            if texture_ratio > 0.3:  # At least 30% blocks have soil-like texture
                texture_score = 15.0
                validation_score += texture_score
                validation_checks.append(("Texture analysis OK", True))
            else:
                detected_issues.append("poor_texture")
                validation_checks.append(("Texture not consistent with soil", False))
    except:
        validation_checks.append(("Texture analysis failed", None))
    
    # Check 6: Color range validation (soil is typically in earth tone range)
    r_channel = img_array[:, :, 0]
    g_channel = img_array[:, :, 1]
    b_channel = img_array[:, :, 2]
    
    # Calculate percentage of pixels in soil-like color ranges
    # Earth tones: brown (r>g, r>b), red (r>g+20, b<r-20), black (all low), neutral (balanced)
    earth_tone_pixels = 0
    total_pixels = h * w
    
    # Brown/red tones
    brown_red = np.sum((r_channel > g_channel) & (r_channel > b_channel - 20))
    # Black tones
    black = np.sum((r_channel < 100) & (g_channel < 100) & (b_channel < 100))
    # Neutral tones
    neutral = np.sum((np.abs(r_channel - g_channel) < 30) & (np.abs(g_channel - b_channel) < 30))
    
    earth_tone_pixels = brown_red + black + neutral
    earth_tone_ratio = earth_tone_pixels / total_pixels
    
    if earth_tone_ratio > 0.5:  # At least 50% earth tones
        validation_score += 20.0
        validation_checks.append(("Earth tone colors detected", True))
    else:
        detected_issues.append("not_earth_tones")
        validation_checks.append(("Colors not typical of soil (earth tones)", False))
    
    # Final validation decision
    validation_threshold = 60.0  # Minimum score to pass validation
    is_valid = validation_score >= validation_threshold and len(detected_issues) == 0
    
    if is_valid:
        validation_message = f"Valid soil image (score: {validation_score:.1f}/100)"
    else:
        if len(detected_issues) > 0:
            issues_str = ", ".join(detected_issues)
            validation_message = f"Image validation failed (score: {validation_score:.1f}/100). Issues: {issues_str}"
        else:
            validation_message = f"Image validation failed (score: {validation_score:.1f}/100) - please upload a clearer soil image"
    
    return is_valid, validation_score, validation_message, detected_issues

def classify_soil_enhanced(img_array):
    """
    Enhanced soil classification with improved logic
    """
    if len(img_array.shape) != 3:
        return "Unknown", 0.0, "Invalid image format"
    
    h, w = img_array.shape[:2]
    
    # Get color statistics
    r_channel = img_array[:, :, 0]
    g_channel = img_array[:, :, 1]
    b_channel = img_array[:, :, 2]
    
    avg_r = np.mean(r_channel)
    avg_g = np.mean(g_channel)
    avg_b = np.mean(b_channel)
    
    std_r = np.std(r_channel)
    std_g = np.std(g_channel)
    std_b = np.std(b_channel)
    
    # Calculate color ratios for better classification
    total_intensity = avg_r + avg_g + avg_b
    r_ratio = avg_r / total_intensity if total_intensity > 0 else 0
    g_ratio = avg_g / total_intensity if total_intensity > 0 else 0
    b_ratio = avg_b / total_intensity if total_intensity > 0 else 0
    
    # Red Soil: High red, moderate green, low blue
    # Better detection: r > 120, r > g + 20, b < 100
    if avg_r > 120 and avg_r > avg_g + 20 and avg_b < 100:
        # Additional check: red should be significantly higher
        if r_ratio > 0.45:
            confidence = min(95.0, 70.0 + min(25.0, (avg_r - avg_g) * 0.3))
            return "Red", confidence, "Red soil detected based on color analysis"
    
    # Black Soil: All channels low
    if total_intensity < 180 and avg_r < 100 and avg_g < 100 and avg_b < 100:
        confidence = min(90.0, 60.0 + (180 - total_intensity) * 0.2)
        return "Black", confidence, "Black soil detected based on low color intensity"
    
    # Sandy Soil: Light, low saturation, neutral tones
    if total_intensity > 400 and std_r < 40 and std_g < 40 and std_b < 40:
        # Light and uniform
        if abs(r_ratio - g_ratio) < 0.1 and abs(g_ratio - b_ratio) < 0.1:
            confidence = min(85.0, 55.0 + (total_intensity - 400) * 0.05)
            return "Sandy", confidence, "Sandy soil detected - light and uniform"
    
    # Clayey Soil: Medium intensity, higher saturation, often reddish-brown
    # Distinguish from Red: Red has stronger red dominance
    if 200 < total_intensity < 500:
        # Has some color variation (not uniform like sandy)
        if std_r > 30 or std_g > 30 or std_b > 30:
            # Brownish tone (r and g close, b lower)
            if abs(avg_r - avg_g) < 40 and avg_b < avg_r - 20:
                confidence = min(80.0, 50.0 + std_r * 0.5)
                return "Clayey", confidence, "Clayey soil detected - brownish with variation"
    
    # Loamy Soil: Balanced, medium intensity, moderate variation
    if 250 < total_intensity < 450:
        # Moderate variation, balanced colors
        if 25 < std_r < 50 and 25 < std_g < 50:
            if abs(r_ratio - g_ratio) < 0.15:
                confidence = min(75.0, 45.0 + std_r * 0.4)
                return "Loamy", confidence, "Loamy soil detected - balanced and moderate"
    
    # Default fallback
    # Try to classify based on dominant characteristic
    if avg_r > avg_g and avg_r > avg_b:
        if avg_r > 130:
            return "Red", 50.0, "Possibly red soil (low confidence)"
        else:
            return "Clayey", 45.0, "Possibly clayey soil (low confidence)"
    elif total_intensity < 200:
        return "Black", 50.0, "Possibly black soil (low confidence)"
    else:
        return "Loamy", 40.0, "Possibly loamy soil (low confidence)"

@app.route('/api/recognize-soil', methods=['POST'])
def recognize_soil():
    """Recognize soil type from uploaded image with validation"""
    filepath = None
    try:
        if 'image' not in request.files:
            # Handle base64 image
            data = request.json
            if 'image' not in data:
                return jsonify({"error": "No image provided"}), 400
            
            # Decode base64 image
            image_data = data['image'].split(',')[1] if ',' in data['image'] else data['image']
            img_bytes = base64.b64decode(image_data)
            img = image.load_img(BytesIO(img_bytes), target_size=(224, 224))
        else:
            file = request.files['image']
            if file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            img = image.load_img(filepath, target_size=(224, 224))
        
        # Convert to numpy array for validation
        img_array = np.array(img)
        
        # Enhanced validation
        is_valid, validation_score, validation_message, detected_issues = validate_soil_image_enhanced(img_array)
        
        # Additional confidence threshold check (70% as specified)
        CONFIDENCE_THRESHOLD = 70.0
        
        if not is_valid:
            # Clean up
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({
                "soil_type": "Invalid",
                "confidence": 0.0,
                "validation_score": round(validation_score, 1),
                "validation_passed": False,
                "error": "Invalid image — please upload a clear photo of soil.",
                "detailed_error": validation_message,
                "detected_issues": detected_issues,
                "rejected": True
            }), 200
        
        # If model is available, use it with validation
        if soil_type_model is not None:
            # Prepare image for model
            model_img_array = image.img_to_array(img)
            model_img_array = np.expand_dims(model_img_array, axis=0)
            model_img_array /= 255.0
            
            predictions = soil_type_model.predict(model_img_array, verbose=0)
            predicted_class_index = int(np.argmax(predictions, axis=1)[0])
            max_confidence = float(predictions[0][predicted_class_index] * 100)
            
            # Confidence threshold check (70% as specified)
            if max_confidence < CONFIDENCE_THRESHOLD:
                # Clean up
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({
                    "soil_type": "Unknown",
                    "confidence": round(max_confidence, 2),
                    "validation_score": round(validation_score, 1),
                    "validation_passed": True,
                    "error": f"Low confidence prediction ({max_confidence:.1f}%). Please upload a clearer image of soil.",
                    "rejected": True
                }), 200
            
            if predicted_class_index < len(SOIL_TYPE_CLASSES):
                predicted_soil = SOIL_TYPE_CLASSES[predicted_class_index]
                
                # Cross-validation: Use enhanced classifier as secondary check
                enhanced_soil, enhanced_conf, enhanced_msg = classify_soil_enhanced(img_array)
                
                # If predictions differ significantly, use the one with higher confidence
                # or average them if both are reasonably confident
                if enhanced_soil != predicted_soil:
                    # Check if both are confident
                    if max_confidence > 60 and enhanced_conf > 50:
                        # Use the model prediction but note the discrepancy
                        final_soil = predicted_soil
                        final_confidence = max_confidence
                        warning = f"Note: Enhanced analysis suggests {enhanced_soil}"
                    else:
                        # Use the more confident prediction
                        if max_confidence > enhanced_conf:
                            final_soil = predicted_soil
                            final_confidence = max_confidence
                            warning = None
                        else:
                            final_soil = enhanced_soil
                            final_confidence = enhanced_conf
                            warning = None
                else:
                    # Both agree - boost confidence slightly
                    final_soil = predicted_soil
                    final_confidence = min(100.0, max_confidence * 1.05)
                    warning = None
                
                # Clean up
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                
                result = {
                    "soil_type": final_soil,
                    "confidence": round(final_confidence, 2),
                    "validation_score": round(validation_score, 1),
                    "validation_passed": True,
                    "rejected": False
                }
                if warning:
                    result["warning"] = warning
                
                return jsonify(result)
            else:
                # Fallback to enhanced classification
                predicted_soil, confidence, message = classify_soil_enhanced(img_array)
                
                # Clean up
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                
                return jsonify({
                    "soil_type": predicted_soil,
                    "confidence": round(confidence, 2),
                    "validation_score": round(validation_score, 1),
                    "validation_passed": True,
                    "message": message,
                    "rejected": False
                })
        else:
            # Use enhanced classification method
            predicted_soil, confidence, message = classify_soil_enhanced(img_array)
            
            # Check confidence threshold
            if confidence < CONFIDENCE_THRESHOLD:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({
                    "soil_type": "Unknown",
                    "confidence": round(confidence, 2),
                    "validation_score": round(validation_score, 1),
                    "validation_passed": True,
                    "error": f"Low confidence ({confidence:.1f}%). Please upload a clearer image of soil.",
                    "rejected": True
                }), 200
            
            # Clean up
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
            
            return jsonify({
                "soil_type": predicted_soil,
                "confidence": round(confidence, 2),
                "validation_score": round(validation_score, 1),
                "validation_passed": True,
                "message": message,
                "rejected": False
            })
    except Exception as e:
        # Clean up on error
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({"error": str(e)}), 500

@app.route('/api/crop-disease', methods=['POST'])
def predict_crop_disease():
    if crop_disease_model is None:
        return jsonify({"error": "Crop disease model not available"}), 503
    
    try:
        if 'image' not in request.files:
            # Handle base64 image
            data = request.json
            if 'image' not in data:
                return jsonify({"error": "No image provided"}), 400
            
            # Decode base64 image
            image_data = data['image'].split(',')[1] if ',' in data['image'] else data['image']
            img_bytes = base64.b64decode(image_data)
            img = image.load_img(BytesIO(img_bytes), target_size=(224, 224))
        else:
            file = request.files['image']
            if file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            img = image.load_img(filepath, target_size=(224, 224))
        
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0)
        img_array /= 255.0
        
        predictions = crop_disease_model.predict(img_array)
        if len(predictions) == 0 or len(predictions[0]) == 0:
            return jsonify({"error": "Model prediction failed"}), 500
        
        predicted_class_index = int(np.argmax(predictions, axis=1)[0])
        
        # Ensure index is within range
        if predicted_class_index >= len(CROP_DISEASE_CLASSES):
            predicted_class_index = 0
        
        predicted_class = CROP_DISEASE_CLASSES[predicted_class_index]
        confidence = float(predictions[0][predicted_class_index] * 100)
        confidence_rounded = round(confidence, 2)
        
        # Get additional information
        condition_stage = get_condition_stage(confidence_rounded, predicted_class)
        severity_level = get_severity_level(confidence_rounded, predicted_class)
        remedies = get_remedies(predicted_class)
        
        # Clean up uploaded file if exists
        if 'filepath' in locals() and os.path.exists(filepath):
            os.remove(filepath)
        
        return jsonify({
            "disease": predicted_class,
            "confidence": confidence_rounded,
            "condition_stage": condition_stage,
            "severity_level": severity_level,
            "remedies": remedies
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/crop-schedule', methods=['GET'])
def get_crop_schedule():
    crop = request.args.get('crop', 'Rice').title()
    
    # Crop schedules for common Indian crops
    schedules = {
        "Rice": {
            "season": "Kharif (June-September)",
            "tasks": [
                {"period": "Preparation (May)", "task": "Land preparation and puddling"},
                {"period": "Sowing (June-July)", "task": "Nursery raising and transplanting"},
                {"period": "Vegetative (July-August)", "task": "Water management, weeding, first top dressing"},
                {"period": "Reproductive (August-September)", "task": "Second top dressing, pest control"},
                {"period": "Ripening (September-October)", "task": "Drainage, harvesting"}
            ]
        },
        "Wheat": {
            "season": "Rabi (October-March)",
            "tasks": [
                {"period": "Preparation (September)", "task": "Land preparation and seed treatment"},
                {"period": "Sowing (October-November)", "task": "Sowing with proper spacing"},
                {"period": "Vegetative (November-January)", "task": "Irrigation, weeding, first fertilizer"},
                {"period": "Reproductive (January-February)", "task": "Second fertilizer, pest management"},
                {"period": "Ripening (March)", "task": "Harvesting and threshing"}
            ]
        },
        "Cotton": {
            "season": "Kharif (May-October)",
            "tasks": [
                {"period": "Preparation (April)", "task": "Land preparation and seed selection"},
                {"period": "Sowing (May-June)", "task": "Sowing with proper spacing"},
                {"period": "Vegetative (June-August)", "task": "Thinning, weeding, irrigation"},
                {"period": "Reproductive (August-September)", "task": "Boll formation, pest control"},
                {"period": "Harvesting (October-December)", "task": "Picking in stages"}
            ]
        },
        "Sugarcane": {
            "season": "Year-round",
            "tasks": [
                {"period": "Preparation (January-February)", "task": "Land preparation and sett planting"},
                {"period": "Vegetative (March-September)", "task": "Regular irrigation, weeding, earthing up"},
                {"period": "Maturity (October-December)", "task": "Stop irrigation, harvesting"}
            ]
        }
    }
    
    schedule = schedules.get(crop, schedules["Rice"])
    return jsonify({"crop": crop, "schedule": schedule})

@app.route('/api/crop-rotation', methods=['GET'])
def get_crop_rotation():
    # Common crop rotation patterns in India
    rotations = [
        {
            "pattern": "Rice-Wheat",
            "season1": "Kharif (Rice)",
            "season2": "Rabi (Wheat)",
            "benefits": "Balances nutrient use, reduces pest buildup",
            "regions": "Punjab, Haryana, Uttar Pradesh"
        },
        {
            "pattern": "Rice-Pulses",
            "season1": "Kharif (Rice)",
            "season2": "Rabi (Pulses)",
            "benefits": "Pulses fix nitrogen, improve soil fertility",
            "regions": "Eastern India, Tamil Nadu"
        },
        {
            "pattern": "Cotton-Wheat",
            "season1": "Kharif (Cotton)",
            "season2": "Rabi (Wheat)",
            "benefits": "Diversified income, better soil structure",
            "regions": "Punjab, Haryana, Maharashtra"
        },
        {
            "pattern": "Maize-Wheat",
            "season1": "Kharif (Maize)",
            "season2": "Rabi (Wheat)",
            "benefits": "Efficient water use, high yields",
            "regions": "Bihar, Madhya Pradesh"
        },
        {
            "pattern": "Rice-Rice-Pulses",
            "season1": "Kharif (Rice)",
            "season2": "Rabi (Rice)",
            "season3": "Summer (Pulses)",
            "benefits": "Multiple cropping, higher productivity",
            "regions": "Tamil Nadu, Andhra Pradesh"
        }
    ]
    
    return jsonify({"rotations": rotations})

@app.route('/api/paddy-prices', methods=['GET'])
def get_paddy_prices():
    # State-wise paddy prices in India (sample data - can be updated with real-time data)
    prices = [
        {"state": "Punjab", "price_per_quintal": 2040, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Haryana", "price_per_quintal": 2025, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Uttar Pradesh", "price_per_quintal": 1980, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Andhra Pradesh", "price_per_quintal": 2000, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Telangana", "price_per_quintal": 1995, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Tamil Nadu", "price_per_quintal": 2010, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "West Bengal", "price_per_quintal": 1975, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Bihar", "price_per_quintal": 1965, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Odisha", "price_per_quintal": 1985, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Maharashtra", "price_per_quintal": 1990, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Karnataka", "price_per_quintal": 1988, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Gujarat", "price_per_quintal": 2005, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Madhya Pradesh", "price_per_quintal": 1970, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Rajasthan", "price_per_quintal": 1982, "grade": "Common", "last_updated": "2024-01-15"},
        {"state": "Chhattisgarh", "price_per_quintal": 1968, "grade": "Common", "last_updated": "2024-01-15"}
    ]
    
    return jsonify({"prices": prices})

# Register modular fertilizer routes
if MODULAR_FERTILIZER_AVAILABLE:
    register_fertilizer_routes(app, app.config['UPLOAD_FOLDER'])

if __name__ == '__main__':
    app.run(debug=True, port=5000)

