# AgriSmart - Agriculture Management Platform

A comprehensive web application for Indian farmers that provides weather forecasts, crop disease detection, fertilizer recommendations, crop scheduling, crop rotation guides, profit/loss calculations, and paddy price information.

## Features

### 🌤️ Weather Forecast
- Real-time weather data for any city in India
- Current temperature, humidity, and rainfall
- 7-day weather forecast
- Hourly temperature trends

### 🔬 Crop Disease Detection
- Camera integration for live image capture
- Image upload option
- AI-powered disease detection using TensorFlow
- Condition stage, severity level, and treatment recommendations
- Confidence scores for predictions

### 🌿 Fertilizer Recommendation
- **Data-driven recommendations based on crop-specific NPK standards**
- Manual NPK input from soil analysis reports
- Crop-specific standard value comparison (±5% tolerance)
- Automatic deficiency detection (N, P, K)
- Balanced soil detection - alerts when no fertilizer is needed
- Soil type detection via image recognition
- Recommendations include:
  - Specific fertilizer suggestions (Urea, DAP, MOP, SSP, SOP, NPK compounds)
  - Detailed reasoning and explanations
  - NPK comparison tables (soil vs standard values)
  - Confidence scores

### 📅 Crop Schedule & Alerts
- Seasonal crop schedules for common crops
- Task breakdown by growth stages
- Month-wise agricultural activities

### 🔄 Crop Rotation Guide
- Common crop rotation patterns in India
- Benefits of each rotation
- Regional recommendations

### 💰 Profit/Loss Calculator
- Input crop yield and pricing
- Detailed cost breakdown
- Automatic profit/loss calculation
- Profit margin analysis

### 💵 Paddy Prices Dashboard
- State-wise paddy prices across India
- Current market rates
- Price updates

## Installation

1. **Clone or download the project**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ensure model files are in place:**
   - Crop Disease Model: `C:\Users\srava\Downloads\crop_disease_model.h5`
   - Fertilizer Model: `C:\Users\srava\OneDrive\Desktop\fertilizer_model.pkl`
   - Soil Type Model: `soil_type_model.h5` (optional, for soil image recognition)
   
   Note: If your model files are in different locations, update the paths in `app.py`.

4. **Run the Flask application:**
   ```bash
   python app.py
   ```

5. **Open your browser and navigate to:**
   ```
   http://localhost:5000
   ```

## Project Structure

```
hackathon/
├── app.py                 # Flask backend application
├── soil_parser.py         # NPK extraction from soil reports (PDF/text)
├── fertilizer_logic.py    # Crop standards, comparison, and recommendation logic
├── routes/
│   ├── __init__.py
│   └── fertilizer.py      # Fertilizer recommendation API routes
├── templates/
│   └── index.html         # Main frontend HTML
├── static/
│   ├── style.css          # Styling
│   └── script.js          # Frontend JavaScript
├── uploads/               # Temporary file uploads
├── requirements.txt       # Python dependencies
├── cropdisease.py        # Original crop disease script
├── ferti.py              # Original fertilizer script
└── weather.py            # Original weather script
```

## API Endpoints

- `GET /` - Main page
- `GET /api/weather?city=<city>` - Get weather forecast
- `POST /api/fertilizer` - Get fertilizer recommendation (manual NPK input)
- `POST /api/fertilizer/recommend` - Get fertilizer recommendation from soil report file
- `POST /api/fertilizer/compare` - Compare NPK values with crop standards
- `GET /api/fertilizer/crop-standards?crop=<crop>` - Get standard NPK values for a crop
- `POST /api/crop-disease` - Detect crop disease from image
- `POST /api/recognize-soil` - Detect soil type from image
- `POST /api/extract-soil-report` - Extract NPK from PDF soil report
- `GET /api/crop-schedule?crop=<crop>` - Get crop schedule
- `GET /api/crop-rotation` - Get crop rotation patterns
- `GET /api/paddy-prices` - Get paddy prices across India

## Usage

### Weather Forecast
1. Enter a city name in the search box
2. Click "Get Weather"
3. View current conditions and 7-day forecast

### Crop Disease Detection
1. Click "Start Camera" to use your device camera
2. Position the crop leaf in view
3. Click "Capture & Analyze"
4. Or upload an image file using "Upload Image"
5. View disease prediction with condition stage, severity, and treatment recommendations

### Fertilizer Recommendation
1. **Manual Input (Recommended):**
   - Enter crop name (e.g., Rice, Wheat, Maize)
   - Enter NPK values from your soil analysis report
   - Select or detect soil type (via image upload)
   - Click "Get Recommendation"
   - View comparison with crop-specific standards and fertilizer suggestions

2. **Soil Image Recognition (Optional):**
   - Upload or capture soil image
   - System automatically detects soil type
   - Detected type is auto-filled in the form

3. **Results Include:**
   - NPK comparison table (soil value vs crop standard)
   - Deficiency/sufficiency status for each nutrient
   - Recommended fertilizer with NPK content
   - Detailed reasoning for the recommendation
   - Balanced soil notification if no fertilizer needed

### Crop Schedule
1. Enter a crop name (e.g., Rice, Wheat)
2. Click "Get Schedule"
3. View seasonal tasks and alerts

### Profit/Loss Calculator
1. Enter crop yield and price per quintal
2. Input all cost categories
3. Click "Calculate"
4. View profit/loss analysis

## Fertilizer Recommendation System

The fertilizer recommendation system uses a data-driven approach:

1. **Crop-Specific Standards:** Each crop has defined NPK requirements (kg/ha)
2. **Comparison Logic:** Soil NPK values are compared with crop standards
3. **±5% Tolerance:** Values within ±5% are considered "balanced" (no fertilizer needed)
4. **Deficiency Detection:** Identifies which nutrients are below standard
5. **Smart Recommendations:**
   - Single deficiency → Specific fertilizer (Urea for N, DAP for P, MOP for K)
   - Multiple deficiencies → Compound fertilizers (NPK 10-26-26, 19-19-19, etc.)
   - All balanced → "No fertilizer needed" message

**Supported Crops:** Rice, Wheat, Maize, Cotton, Sugarcane, Barley, Potato, Tomato, Soybean, Groundnut

## Notes

- The application requires internet connection for weather data
- Crop disease model and fertilizer model must be available for those features to work
- Camera access requires HTTPS or localhost (secure context)
- All prices and schedules are for Indian agriculture context
- Soil image recognition uses enhanced validation to reject non-soil images
- PDF soil report extraction supports both pdfplumber and PyPDF2 libraries

## Technologies Used

- **Backend:** Flask (Python)
- **Frontend:** HTML5, CSS3, JavaScript
- **AI/ML:** TensorFlow, scikit-learn
- **APIs:** Open-Meteo Weather API
- **PDF Processing:** pdfplumber, PyPDF2
- **Image Processing:** OpenCV (for soil validation)

## License

This project is developed for agricultural use and educational purposes.
