"""
Fertilizer Recommendation Routes
Flask route to handle fertilizer recommendation requests
"""
from flask import request, jsonify
import os
from werkzeug.utils import secure_filename
import sys

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from soil_parser import parse_soil_report, PDF_AVAILABLE
    from fertilizer_logic import generate_recommendation_report, get_crop_standard
    MODULES_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import fertilizer modules: {e}")
    MODULES_AVAILABLE = False

def register_fertilizer_routes(app, upload_folder):
    """
    Register fertilizer recommendation routes with Flask app
    """
    
    @app.route('/api/fertilizer/recommend', methods=['POST'])
    def recommend_fertilizer_from_report():
        """
        Main endpoint for fertilizer recommendation from soil report
        Accepts: crop name and soil report (PDF or text)
        Returns: fertilizer recommendations with comparison analysis
        """
        if not MODULES_AVAILABLE:
            return jsonify({"error": "Fertilizer recommendation modules not available"}), 503
        
        try:
            crop_name = request.form.get('crop', '').strip()
            if not crop_name:
                return jsonify({"error": "Crop name is required"}), 400
            
            # Check if file is uploaded
            if 'soil_report' not in request.files:
                return jsonify({"error": "Soil report file is required"}), 400
            
            file = request.files['soil_report']
            if file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            # Determine file type
            filename = secure_filename(file.filename)
            file_ext = filename.lower().split('.')[-1] if '.' in filename else ''
            
            if file_ext not in ['pdf', 'txt', 'text']:
                return jsonify({"error": "File must be PDF or text file"}), 400
            
            # Save file temporarily
            filepath = os.path.join(upload_folder, filename)
            file.save(filepath)
            
            try:
                # Parse soil report
                file_type = 'pdf' if file_ext == 'pdf' else 'text'
                
                if file_type == 'pdf' and not PDF_AVAILABLE:
                    return jsonify({"error": "PDF parsing not available. Install PyPDF2 and pdfplumber."}), 503
                
                parsed_data = parse_soil_report(filepath, file_type=file_type)
                
                # Use crop from report if not provided, or use provided crop
                final_crop = parsed_data.get('crop') or crop_name
                
                if not final_crop:
                    return jsonify({"error": "Could not determine crop name. Please specify crop."}), 400
                
                # Extract NPK values
                soil_npk = {
                    'nitrogen': parsed_data.get('nitrogen'),
                    'phosphorus': parsed_data.get('phosphorus'),
                    'potassium': parsed_data.get('potassium')
                }
                
                # Check if any NPK values were extracted
                if all(v is None for v in soil_npk.values()):
                    return jsonify({
                        "error": "Could not extract NPK values from the report. Please ensure the report contains Nitrogen, Phosphorus, and Potassium values.",
                        "extracted_text_preview": parsed_data.get('raw_text', '')[:200]
                    }), 400
                
                # Generate recommendation using modular system
                result = generate_recommendation_report(soil_npk, final_crop)
                
                if result.get("error"):
                    return jsonify(result), 400
                
                # Format response for frontend compatibility
                rec_result = result.get("recommendations", {})
                
                response_data = {
                    "success": True,
                    "soil_npk": soil_npk,
                    "crop": final_crop,
                    "comparison": result.get("comparison", {}),
                    "is_balanced": rec_result.get("is_balanced", False),
                    "message": rec_result.get("message", ""),
                    "fertilizer": rec_result.get("recommendations", [""])[0] if rec_result.get("recommendations") else None,
                    "confidence": rec_result.get("confidence", 0.0),
                    "fertilizer_details": rec_result.get("fertilizer_details", []),
                    "reasoning": rec_result.get("reasoning", []),
                    "deficiencies": rec_result.get("deficiencies", [])
                }
                
                return jsonify(response_data), 200
                
            finally:
                # Clean up uploaded file
                if os.path.exists(filepath):
                    os.remove(filepath)
        
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/fertilizer/compare', methods=['POST'])
    def compare_manual_npk():
        """
        Endpoint for manual NPK comparison (without file upload)
        Accepts: crop name and NPK values in JSON
        """
        if not MODULES_AVAILABLE:
            return jsonify({"error": "Fertilizer recommendation modules not available"}), 503
        
        try:
            data = request.json
            if not data:
                return jsonify({"error": "No data provided"}), 400
            
            crop_name = data.get('crop', '').strip()
            if not crop_name:
                return jsonify({"error": "Crop name is required"}), 400
            
            soil_npk = {
                'nitrogen': data.get('nitrogen'),
                'phosphorus': data.get('phosphorus'),
                'potassium': data.get('potassium')
            }
            
            # Validate at least one value provided
            if all(v is None for v in soil_npk.values()):
                return jsonify({"error": "At least one NPK value is required"}), 400
            
            # Generate recommendation using modular system
            result = generate_recommendation_report(soil_npk, crop_name)
            
            if result.get("error"):
                return jsonify(result), 400
            
            # Format response
            rec_result = result.get("recommendations", {})
            
            response_data = {
                "success": True,
                "soil_npk": soil_npk,
                "crop": crop_name,
                "comparison": result.get("comparison", {}),
                "is_balanced": rec_result.get("is_balanced", False),
                "message": rec_result.get("message", ""),
                "fertilizer": rec_result.get("recommendations", [""])[0] if rec_result.get("recommendations") else None,
                "confidence": rec_result.get("confidence", 0.0),
                "fertilizer_details": rec_result.get("fertilizer_details", []),
                "reasoning": rec_result.get("reasoning", []),
                "deficiencies": rec_result.get("deficiencies", [])
            }
            
            return jsonify(response_data), 200
        
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/fertilizer/crop-standards', methods=['GET'])
    def get_crop_standards():
        """
        Get standard NPK values for a crop
        """
        if not MODULES_AVAILABLE:
            return jsonify({"error": "Fertilizer modules not available"}), 503
        
        crop_name = request.args.get('crop', '').strip()
        if not crop_name:
            return jsonify({"error": "Crop name is required"}), 400
        
        standard = get_crop_standard(crop_name)
        
        if standard is None:
            from fertilizer_logic import CROP_STANDARDS
            return jsonify({
                "error": f"Crop '{crop_name}' not found in database",
                "available_crops": list(CROP_STANDARDS.keys())
            }), 404
        
        return jsonify({
            "crop": crop_name,
            "standard": standard,
            "unit": "kg/ha"
        }), 200

