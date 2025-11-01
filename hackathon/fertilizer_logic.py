"""
Fertilizer Recommendation Logic Module
Compares soil NPK values with crop-specific standards and generates recommendations
"""
from typing import Dict, List, Tuple, Optional

# Crop-specific standard NPK requirements (kg/ha)
CROP_STANDARDS = {
    "Rice": {"nitrogen": 100, "phosphorus": 50, "potassium": 50},
    "Wheat": {"nitrogen": 120, "phosphorus": 60, "potassium": 50},
    "Maize": {"nitrogen": 150, "phosphorus": 50, "potassium": 60},
    "Corn": {"nitrogen": 150, "phosphorus": 50, "potassium": 60},
    "Cotton": {"nitrogen": 120, "phosphorus": 50, "potassium": 60},
    "Sugarcane": {"nitrogen": 200, "phosphorus": 60, "potassium": 100},
    "Barley": {"nitrogen": 80, "phosphorus": 40, "potassium": 40},
    "Potato": {"nitrogen": 120, "phosphorus": 60, "potassium": 150},
    "Tomato": {"nitrogen": 100, "phosphorus": 50, "potassium": 120},
    "Soybean": {"nitrogen": 30, "phosphorus": 60, "potassium": 40},
    "Groundnut": {"nitrogen": 20, "phosphorus": 40, "potassium": 40}
}

# Fertilizer database with NPK content
FERTILIZERS = {
    "Urea": {
        "nitrogen": 46,
        "phosphorus": 0,
        "potassium": 0,
        "description": "Urea - High nitrogen (46%)"
    },
    "Ammonium Sulphate": {
        "nitrogen": 21,
        "phosphorus": 0,
        "potassium": 0,
        "description": "Ammonium Sulphate - Nitrogen (21%) and Sulphur"
    },
    "DAP": {
        "nitrogen": 18,
        "phosphorus": 46,
        "potassium": 0,
        "description": "DAP (Diammonium Phosphate) - Nitrogen (18%) and Phosphorus (46%)"
    },
    "SSP": {
        "nitrogen": 0,
        "phosphorus": 16,
        "potassium": 0,
        "description": "SSP (Single Super Phosphate) - Phosphorus (16%)"
    },
    "MOP": {
        "nitrogen": 0,
        "phosphorus": 0,
        "potassium": 60,
        "description": "MOP (Muriate of Potash) - Potassium (60%)"
    },
    "SOP": {
        "nitrogen": 0,
        "phosphorus": 0,
        "potassium": 50,
        "description": "SOP (Sulphate of Potash) - Potassium (50%) and Sulphur"
    },
    "NPK_10_26_26": {
        "nitrogen": 10,
        "phosphorus": 26,
        "potassium": 26,
        "description": "NPK 10-26-26 - Balanced NPK for P and K deficiency"
    },
    "NPK_19_19_19": {
        "nitrogen": 19,
        "phosphorus": 19,
        "potassium": 19,
        "description": "NPK 19-19-19 - Balanced complete fertilizer"
    },
    "NPK_20_20_20": {
        "nitrogen": 20,
        "phosphorus": 20,
        "potassium": 20,
        "description": "NPK 20-20-20 - High balanced complete fertilizer"
    }
}

def get_crop_standard(crop_name: str) -> Optional[Dict[str, float]]:
    """
    Get standard NPK values for a crop
    Returns None if crop not found
    """
    # Try exact match first
    if crop_name in CROP_STANDARDS:
        return CROP_STANDARDS[crop_name].copy()
    
    # Try case-insensitive match
    crop_lower = crop_name.lower()
    for crop_key, standard in CROP_STANDARDS.items():
        if crop_key.lower() == crop_lower:
            return standard.copy()
    
    # Try partial match
    for crop_key, standard in CROP_STANDARDS.items():
        if crop_lower in crop_key.lower() or crop_key.lower() in crop_lower:
            return standard.copy()
    
    return None

def calculate_deficiency(soil_value: Optional[float], standard_value: float) -> Tuple[str, float]:
    """
    Calculate deficiency status for a nutrient
    Returns: (status, percentage_difference)
    - status: 'sufficient', 'deficient', or 'excess'
    - percentage_difference: difference as percentage of standard
    """
    if soil_value is None:
        return 'unknown', 0.0
    
    difference = soil_value - standard_value
    percentage_diff = (difference / standard_value) * 100 if standard_value > 0 else 0
    
    # ±5% tolerance for balanced
    if abs(percentage_diff) <= 5.0:
        return 'sufficient', percentage_diff
    elif percentage_diff < -5.0:
        return 'deficient', percentage_diff
    else:
        return 'excess', percentage_diff

def compare_with_standards(soil_npk: Dict[str, Optional[float]], crop_name: str) -> Dict:
    """
    Compare soil NPK values with crop-specific standards
    Returns analysis with deficiencies and sufficiencies
    """
    # Get crop standards
    crop_standard = get_crop_standard(crop_name)
    
    if crop_standard is None:
        return {
            "error": f"Crop '{crop_name}' not found in database",
            "is_balanced": False,
            "analysis": {}
        }
    
    n_status, n_diff = calculate_deficiency(soil_npk.get('nitrogen'), crop_standard['nitrogen'])
    p_status, p_diff = calculate_deficiency(soil_npk.get('phosphorus'), crop_standard['phosphorus'])
    k_status, k_diff = calculate_deficiency(soil_npk.get('potassium'), crop_standard['potassium'])
    
    # Check if all nutrients are balanced (±5%)
    is_balanced = (
        n_status == 'sufficient' and
        p_status == 'sufficient' and
        k_status == 'sufficient'
    )
    
    analysis = {
        'nitrogen': {
            'soil_value': soil_npk.get('nitrogen'),
            'standard_value': crop_standard['nitrogen'],
            'status': n_status,
            'difference_percent': round(n_diff, 2),
            'difference_absolute': round(soil_npk.get('nitrogen', 0) - crop_standard['nitrogen'], 2) if soil_npk.get('nitrogen') is not None else None
        },
        'phosphorus': {
            'soil_value': soil_npk.get('phosphorus'),
            'standard_value': crop_standard['phosphorus'],
            'status': p_status,
            'difference_percent': round(p_diff, 2),
            'difference_absolute': round(soil_npk.get('phosphorus', 0) - crop_standard['phosphorus'], 2) if soil_npk.get('phosphorus') is not None else None
        },
        'potassium': {
            'soil_value': soil_npk.get('potassium'),
            'standard_value': crop_standard['potassium'],
            'status': k_status,
            'difference_percent': round(k_diff, 2),
            'difference_absolute': round(soil_npk.get('potassium', 0) - crop_standard['potassium'], 2) if soil_npk.get('potassium') is not None else None
        }
    }
    
    return {
        "crop": crop_name,
        "crop_standard": crop_standard,
        "is_balanced": is_balanced,
        "analysis": analysis
    }

def recommend_fertilizers(comparison_result: Dict) -> Dict:
    """
    Generate fertilizer recommendations based on NPK deficiencies
    """
    if comparison_result.get("error"):
        return {
            "recommendations": [],
            "message": comparison_result["error"],
            "confidence": 0.0
        }
    
    # If soil is balanced, return balanced message
    if comparison_result.get("is_balanced"):
        return {
            "recommendations": [],
            "is_balanced": True,
            "message": "✅ The soil is balanced and does not require any additional fertilizers.",
            "confidence": 100.0,
            "explanation": "All NPK values are within ±5% of the standard values for this crop."
        }
    
    analysis = comparison_result.get("analysis", {})
    deficiencies = []
    recommendations = []
    reasoning = []
    confidence = 85.0
    
    # Check each nutrient
    n_analysis = analysis.get('nitrogen', {})
    p_analysis = analysis.get('phosphorus', {})
    k_analysis = analysis.get('potassium', {})
    
    n_deficient = n_analysis.get('status') == 'deficient'
    p_deficient = p_analysis.get('status') == 'deficient'
    k_deficient = k_analysis.get('status') == 'deficient'
    
    if n_deficient:
        deficiencies.append("N")
    if p_deficient:
        deficiencies.append("P")
    if k_deficient:
        deficiencies.append("K")
    
    # Recommendation logic based on deficiencies
    if len(deficiencies) == 0:
        # All sufficient or excess - no fertilizer needed
        return {
            "recommendations": [],
            "is_balanced": True,
            "message": "✅ The soil is balanced and does not require any additional fertilizers.",
            "confidence": 100.0,
            "explanation": "All NPK values meet or exceed the standard requirements for this crop."
        }
    
    elif len(deficiencies) == 3:
        # All three deficient
        recommendations.append("NPK_19_19_19")
        reasoning.append("All NPK nutrients are deficient - balanced complete fertilizer (NPK 19-19-19) recommended")
        confidence = 95.0
    
    elif n_deficient and p_deficient and k_deficient:
        # All deficient
        recommendations.append("NPK_19_19_19")
        reasoning.append("Multiple deficiencies detected - complete balanced fertilizer recommended")
        confidence = 95.0
    
    elif p_deficient and k_deficient:
        # P and K deficient
        recommendations.append("NPK_10_26_26")
        reasoning.append(f"Phosphorus and Potassium deficient (P: {p_analysis.get('difference_absolute', 0):.1f} kg/ha, K: {k_analysis.get('difference_absolute', 0):.1f} kg/ha) - High P&K NPK recommended")
        confidence = 92.0
    
    elif n_deficient and p_deficient:
        # N and P deficient
        if p_analysis.get('difference_percent', 0) < -30:  # Very low P
            recommendations.append("DAP")
            reasoning.append(f"Critical P deficiency ({p_analysis.get('difference_percent', 0):.1f}% below standard) - DAP (18% N, 46% P) recommended")
            confidence = 95.0
        else:
            recommendations.append("NPK_19_19_19")
            reasoning.append(f"N and P deficient - Balanced NPK recommended")
            confidence = 88.0
    
    elif n_deficient and k_deficient:
        # N and K deficient
        recommendations.append("NPK_19_19_19")
        reasoning.append(f"N and K deficient - Balanced NPK recommended")
        confidence = 87.0
    
    elif n_deficient:
        # Only N deficient
        n_diff = abs(n_analysis.get('difference_absolute', 0))
        if n_diff > 50:  # Large deficiency
            recommendations.append("Urea")
            reasoning.append(f"High N deficiency ({n_diff:.1f} kg/ha below standard) - Urea (46% N) recommended for nitrogen correction")
        else:
            recommendations.append("Ammonium Sulphate")
            reasoning.append(f"Moderate N deficiency ({n_diff:.1f} kg/ha below standard) - Ammonium Sulphate (21% N) recommended")
        confidence = 94.0
    
    elif p_deficient:
        # Only P deficient
        p_diff = abs(p_analysis.get('difference_absolute', 0))
        if p_diff > 30:  # Large deficiency
            recommendations.append("DAP")
            reasoning.append(f"High P deficiency ({p_diff:.1f} kg/ha below standard) - DAP (46% P) recommended for phosphorus correction")
        else:
            recommendations.append("SSP")
            reasoning.append(f"Moderate P deficiency ({p_diff:.1f} kg/ha below standard) - SSP (16% P) recommended for phosphorus correction")
        confidence = 93.0
    
    elif k_deficient:
        # Only K deficient
        k_diff = abs(k_analysis.get('difference_absolute', 0))
        if k_diff > 40:  # Large deficiency
            recommendations.append("MOP")
            reasoning.append(f"High K deficiency ({k_diff:.1f} kg/ha below standard) - MOP (60% K) recommended for potassium correction")
        else:
            recommendations.append("SOP")
            reasoning.append(f"Moderate K deficiency ({k_diff:.1f} kg/ha below standard) - SOP (50% K) recommended")
        confidence = 92.0
    
    # Build fertilizer details
    fertilizer_details = []
    for fert_name in recommendations:
        if fert_name in FERTILIZERS:
            fert_info = FERTILIZERS[fert_name].copy()
            fert_info['name'] = fert_name
            fertilizer_details.append(fert_info)
    
    return {
        "recommendations": recommendations,
        "fertilizer_details": fertilizer_details,
        "is_balanced": False,
        "deficiencies": deficiencies,
        "reasoning": reasoning,
        "confidence": confidence,
        "message": f"Recommended: {', '.join(recommendations)}"
    }

def generate_recommendation_report(soil_npk: Dict[str, Optional[float]], crop_name: str) -> Dict:
    """
    Main function to generate complete fertilizer recommendation
    """
    # Compare with standards
    comparison = compare_with_standards(soil_npk, crop_name)
    
    if comparison.get("error"):
        return {
            "error": comparison["error"],
            "soil_npk": soil_npk,
            "crop": crop_name
        }
    
    # Generate recommendations
    recommendations = recommend_fertilizers(comparison)
    
    return {
        "soil_npk": soil_npk,
        "crop": crop_name,
        "comparison": comparison,
        "recommendations": recommendations,
        "success": True
    }

