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
- Confidence scores for predictions

### 🌿 Fertilizer Recommendation
- Input soil parameters (N, P, K)
- Weather conditions (temperature, humidity, rainfall)
- Crop type and soil type selection
- AI-powered fertilizer recommendations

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
├── templates/
│   └── index.html         # Main frontend HTML
├── static/
│   ├── style.css          # Styling
│   └── script.js          # Frontend JavaScript
├── uploads/               # Temporary image uploads
├── requirements.txt       # Python dependencies
├── cropdisease.py        # Original crop disease script
├── ferti.py              # Original fertilizer script
└── weather.py            # Original weather script
```

## API Endpoints

- `GET /` - Main page
- `GET /api/weather?city=<city>` - Get weather forecast
- `POST /api/fertilizer` - Get fertilizer recommendation
- `POST /api/crop-disease` - Detect crop disease from image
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

### Fertilizer Recommendation
1. Fill in all form fields:
   - Crop name
   - Soil type
   - N, P, K values
   - Temperature, Humidity, Rainfall
2. Click "Get Recommendation"
3. View the recommended fertilizer

### Crop Schedule
1. Enter a crop name (e.g., Rice, Wheat)
2. Click "Get Schedule"
3. View seasonal tasks and alerts

### Profit/Loss Calculator
1. Enter crop yield and price per quintal
2. Input all cost categories
3. Click "Calculate"
4. View profit/loss analysis

## Notes

- The application requires internet connection for weather data
- Crop disease model and fertilizer model must be available for those features to work
- Camera access requires HTTPS or localhost (secure context)
- All prices and schedules are for Indian agriculture context

## Technologies Used

- **Backend:** Flask (Python)
- **Frontend:** HTML5, CSS3, JavaScript
- **AI/ML:** TensorFlow, scikit-learn
- **APIs:** Open-Meteo Weather API

## License

This project is developed for agricultural use and educational purposes.


