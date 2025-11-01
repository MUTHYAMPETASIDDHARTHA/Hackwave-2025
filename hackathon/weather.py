import requests, datetime, matplotlib.pyplot as plt

def geocode_place(place):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": place, "count": 1, "language": "en", "format": "json"}
    r = requests.get(url, params=params)
    if r.status_code != 200:
        raise RuntimeError("Geocoding failed")
    data = r.json()
    if "results" not in data or not data["results"]:
        return None
    res = data["results"][0]
    return {"name": res["name"], "country": res.get("country",""), "lat": res["latitude"], "lon": res["longitude"]}

def fetch_weather(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relativehumidity_2m,precipitation",
        "forecast_days": 1,
        "timezone": "auto",
        "current_weather": True
    }
    return requests.get(url, params=params).json()

def summarize_today(weather):
    hourly = weather.get("hourly", {})
    temps = hourly.get("temperature_2m", [])
    prec = hourly.get("precipitation", [])
    hums = hourly.get("relativehumidity_2m", [])
    times = hourly.get("time", [])
    if not temps:
        print("No hourly data available")
        return
    # Compute simple stats
    avg_temp = sum(temps)/len(temps)
    max_temp = max(temps)
    min_temp = min(temps)
    avg_hum = sum(hums)/len(hums)
    total_rain = sum(prec)

    print("🔮 *Today's Weather Prediction*")
    print(f"🌡 Avg temp: {avg_temp:.1f} °C")
    print(f"🔥 High: {max_temp:.1f} °C  ❄ Low: {min_temp:.1f} °C")
    print(f"💧 Avg humidity: {avg_hum:.0f}%")
    if total_rain > 1:
        print(f"🌧 Rain possible (~{total_rain:.1f} mm total)")
    else:
        print("☀ Mostly dry day expected")

    # Plot hourly temperature
    hours = [datetime.datetime.fromisoformat(t).hour for t in times]
    plt.figure(figsize=(10,4))
    plt.plot(hours, temps, marker='o')
    plt.title("Today's Hourly Temperature Forecast")
    plt.xlabel("Hour")
    plt.ylabel("Temperature (°C)")
    plt.grid(True)
    plt.show()

# --- Run ---
city = input("Enter city name (e.g. Hyderabad): ").strip()
geo = geocode_place(city)
if not geo:
    print("City not found.")
else:
    print(f"📍 {geo['name']}, {geo['country']}")
    weather = fetch_weather(geo["lat"], geo["lon"])
    summarize_today(weather)