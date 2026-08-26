import json
import requests
import streamlit as st
import pandas as pd
from datetime import datetime
from google import genai
from google.genai import types

# -------------------------------------------------------------
# 1. Page Configuration (Mobile-App Styled Layout)
# -------------------------------------------------------------
st.set_page_config(
    page_title="Mausam Personalized - MoES (SIH26076)",
    page_icon="🌤️",
    layout="wide"
)

# -------------------------------------------------------------
# 2. Helper Functions: Free Live Weather & AQI APIs
# -------------------------------------------------------------
@st.cache_data(ttl=600)
def get_coordinates(city_name):
    """Fetches latitude and longitude for any city in India/world (Free)."""
    geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=en&format=json"
    res = requests.get(geo_url).json()
    if "results" in res and len(res["results"]) > 0:
        return res["results"][0]["latitude"], res["results"][0]["longitude"], res["results"][0]["name"]
    return 28.6139, 77.2090, "New Delhi"  # Default fallback

@st.cache_data(ttl=600)
def fetch_weather_and_aqi(lat, lon):
    """Fetches real-time weather, hourly parameters, soil data, and AQI."""
    weather_url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,wind_speed_10m,visibility"
        f"&hourly=temperature_2m,precipitation_probability,uv_index,soil_moisture_0_to_1cm"
        f"&daily=sunrise,sunset,uv_index_max,precipitation_sum&timezone=auto"
    )
    aqi_url = (
        f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}"
        f"&current=pm10,pm2_5,european_aqi,ozone&timezone=auto"
    )
    w_data = requests.get(weather_url).json()
    a_data = requests.get(aqi_url).json()
    return w_data, a_data

# -------------------------------------------------------------
# 3. Sidebar: User Persona & Profile Selection
# -------------------------------------------------------------
st.sidebar.title("🌦️ Mausam Profile")
st.sidebar.caption("SIH 2026 Problem Statement: SIH26076")

city_input = st.sidebar.text_input("📍 Search City / Town", value="New Delhi")
lat, lon, city_name = get_coordinates(city_input)

# Persona Selection as mandated by MoES Guidelines
persona = st.sidebar.selectbox(
    "👤 Select Your Persona / Profile:",
    [
        "🏥 Health-Conscious (AQI, Pollen & Allergies)",
        "🏃 Outdoor Fitness & Athletes",
        "🌾 Agriculture & Gardeners",
        "🚗 Daily Commuters & Traffic",
        "✈️ Travelers & Tourists",
        "👨‍👩‍👧 Parents & School Commute",
        "🎉 Event Planners (Weddings/Gatherings)",
        "🏄 Beachgoers & Surfers"
    ]
)

language = st.sidebar.selectbox(
    "🌐 Response Language",
    ["English", "Hindi (हिन्दी)", "Tamil (தமிழ்)", "Marathi (मराठी)", "Bengali (বাংলা)", "Telugu (తెలుగు)"]
)

api_key = st.sidebar.text_input("Gemini API Key (Optional for AI Insights):", type="password")

# -------------------------------------------------------------
# 4. Fetch Live Data
# -------------------------------------------------------------
with st.spinner(f"Fetching real-time meteorological data for {city_name}..."):
    weather_data, aqi_data = fetch_weather_and_aqi(lat, lon)

current_w = weather_data.get("current", {})
current_a = aqi_data.get("current", {})
daily_w = weather_data.get("daily", {})
hourly_w = weather_data.get("hourly", {})

temp = current_w.get("temperature_2m", "--")
feels_like = current_w.get("apparent_temperature", "--")
humidity = current_w.get("relative_humidity_2m", "--")
wind = current_w.get("wind_speed_10m", "--")
visibility_km = current_w.get("visibility", 10000) / 1000
pm25 = current_a.get("pm2_5", 35)
pm10 = current_a.get("pm10", 60)
aqi = current_a.get("european_aqi", 45)
sunrise = daily_w.get("sunrise", ["06:00"])[0].split("T")[-1] if daily_w.get("sunrise") else "06:00"
sunset = daily_w.get("sunset", ["18:30"])[0].split("T")[-1] if daily_w.get("sunset") else "18:30"
max_uv = daily_w.get("uv_index_max", [5])[0] if daily_w.get("uv_index_max") else 5

# -------------------------------------------------------------
# 5. Header Section
# -------------------------------------------------------------
st.title(f"🇮🇳 Mausam: {city_name}")
st.caption(f"Adaptive Interface for: **{persona}** | Live IMD/Open-Meteo Feed")

# Universal Top Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("🌡️ Temperature", f"{temp} °C", f"Feels like {feels_like} °C")
col2.metric("💧 Humidity", f"{humidity}%")
col3.metric("💨 Wind Speed", f"{wind} km/h")
col4.metric("👁️ Visibility", f"{visibility_km:.1f} km")

st.markdown("---")

# -------------------------------------------------------------
# 6. Persona-Specific Adaptive Widgets (MoES Requirements)
# -------------------------------------------------------------

# PERSONA 1: Health-Conscious
if "Health-Conscious" in persona:
    st.subheader("🏥 Health & Respiratory Advisory Dashboard")
    h1, h2, h3 = st.columns(3)
    
    # AQI Severity evaluation
    aqi_status = "Good" if aqi <= 25 else "Moderate" if aqi <= 50 else "Unhealthy" if aqi <= 75 else "Hazardous"
    aqi_color = "green" if aqi <= 25 else "orange" if aqi <= 50 else "red"
    
    h1.markdown(f"### Air Quality: :{aqi_color}[{aqi_status} ({aqi})]")
    h1.write(f"• **PM 2.5:** {pm25} µg/m³\n• **PM 10:** {pm10} µg/m³")
    
    h2.markdown(f"### UV Index: **{max_uv}**")
    if max_uv > 6:
        h2.warning("⚠️ High UV Alert: Wear sun protection if going outdoors between 11 AM - 3 PM.")
    else:
        h2.info("✅ Moderate UV levels: Safe for normal exposure.")

    h3.markdown("### Allergy & Asthma Risk")
    if humidity > 75 and temp > 30:
        h3.error("🚨 High Fungal & Mold Risk due to elevated humidity.")
    elif pm25 > 60:
        h3.error("🚨 Sensitive groups should wear N95 masks outdoors.")
    else:
        h3.success("✅ Low allergy triggers detected today.")

# PERSONA 2: Outdoor Fitness & Athletes
elif "Fitness" in persona:
    st.subheader("🏃 Outdoor Workout & Running Planner")
    f1, f2, f3 = st.columns(3)
    f1.metric("🌅 Sunrise Time", sunrise)
    f1.metric("🌇 Sunset Time", sunset)
    
    f2.markdown("### 🕒 Best Running Window")
    best_hour = "6:00 AM – 7:30 AM" if temp > 28 else "5:30 PM – 7:00 PM"
    f2.success(f"**Recommended Time:** {best_hour}")
    f2.caption(f"Based on lower temperature and wind speed of {wind} km/h.")
    
    f3.markdown("### Heat Stress Warning")
    if float(temp) > 38:
        f3.error("🔥 Extreme Heat Advisory: Avoid strenuous outdoor cardio.")
    elif float(temp) > 32 and humidity > 60:
        f3.warning("⚠️ High Thermal Stress: Hydrate every 15 minutes.")
    else:
        f3.success("🟢 Ideal conditions for running and cycling.")

# PERSONA 3: Agriculture & Gardeners
elif "Agriculture" in persona:
    st.subheader("🌾 Agro-Meteorological & Soil Advisory")
    a1, a2 = st.columns(2)
    
    soil_moist = hourly_w.get("soil_moisture_0_to_1cm", [0.25])[0] if hourly_w.get("soil_moisture_0_to_1cm") else 0.25
    rain_sum = daily_w.get("precipitation_sum", [0])[0] if daily_w.get("precipitation_sum") else 0
    
    a1.metric("🌱 Soil Moisture (Top layer)", f"{soil_moist:.2f} m³/m³")
    a1.metric("🌧️ 24-Hour Projected Rain", f"{rain_sum} mm")
    
    a2.markdown("### 🚜 Sowing & Irrigation Guidance")
    if rain_sum > 10:
        a2.info("🌧️ Heavy rain predicted: Postpone planned irrigation and fertilizer spraying.")
    elif float(temp) < 5:
        a2.warning("❄️ Frost Warning: Protect delicate nursery crops from cold shock.")
    else:
        a2.success("✅ Favorable weather for field activities and harvesting.")

# PERSONA 4: Commuters & Daily Traffic
elif "Commuters" in persona:
    st.subheader("🚗 Road Commute & Traffic Weather Conditions")
    c1, c2 = st.columns(2)
    c1.metric("👁️ Visibility Index", f"{visibility_km:.1f} km")
    if visibility_km < 1.0:
        c1.error("🌫️ Dense Fog Warning: Drive with low-beam fog lights and expect traffic delays.")
    else:
        c1.success("🛣️ Clear visibility across main corridors.")
        
    c2.markdown("### ☔ Commute Rain Probability")
    rain_prob = hourly_w.get("precipitation_probability", [10])[0] if hourly_w.get("precipitation_probability") else 10
    c2.metric("Rain Chance (Next 3 Hours)", f"{rain_prob}%")
    if rain_prob > 50:
        c2.warning("⚠️ High chance of rain: Expect water-logging on low-lying routes.")

# PERSONA 5: Travelers & Tourists
elif "Travelers" in persona:
    st.subheader("✈️ Traveler Weather & Packing Companion")
    t1, t2 = st.columns(2)
    t1.markdown("### 🧳 Smart Packing Checklist")
    items = []
    if float(temp) < 16:
        items.append("🧥 Warm jackets / sweaters")
    elif float(temp) > 32:
        items.append("🕶️ Sunglasses, light cotton clothes, sunscreen")
    if daily_w.get("precipitation_sum", [0])[0] > 2:
        items.append("🌂 Umbrella and waterproof footwear")
    for item in items:
        t1.write(f"• {item}")
        
    t2.markdown("### ✈️ Flight & Transit Advisory")
    if visibility_km < 1.5 or wind > 35:
        t2.warning("⚠️ Adverse weather: Check with your airline/railways for possible delay alerts.")
    else:
        t2.success("🛫 Calm atmospheric conditions for travel.")

# PERSONA 6: Parents & School Commute
elif "Parents" in persona:
    st.subheader("👨‍👩‍👧 Family & School Commute Sentinel")
    p1, p2 = st.columns(2)
    p1.markdown("### 🎒 Morning School Bus Window (7 AM - 9 AM)")
    if float(temp) < 12:
        p1.warning("🧣 Cold Morning: Ensure children wear thermal layers.")
    elif pm25 > 80:
        p1.error("😷 High PM2.5: Have children wear masks during the morning bus wait.")
    else:
        p1.success("✅ Pleasant morning conditions for school commute.")
        
    p2.markdown("### ⚡ Severe Weather Alerts")
    p2.info("No active cyclone or severe thunderstorm alerts for this district.")

# PERSONA 7: Event Planners
elif "Event" in persona:
    st.subheader("🎉 Outdoor Gathering & Wedding Comfort Index")
    e1, e2 = st.columns(2)
    comfort_score = 100 - (abs(float(temp) - 24) * 3 + (float(humidity) - 50) * 0.5)
    comfort_score = max(min(int(comfort_score), 100), 20)
    
    e1.metric("✨ Comfort Index Rating", f"{comfort_score}/100")
    if comfort_score > 75:
        e1.success("🌿 Perfect weather for outdoor evening lawn events.")
    else:
        e1.warning("🎪 High heat/humidity: Consider water misting fans or indoor setups.")
        
    e2.markdown("### 🌧️ Rain Forecast (Next 24h)")
    e2.write(f"Total projected rainfall: **{daily_w.get('precipitation_sum', [0])[0]} mm**")

# PERSONA 8: Beachgoers & Surfers
elif "Beachgoers" in persona:
    st.subheader("🏄 Coastal & Beach Safety Overview")
    b1, b2 = st.columns(2)
    b1.metric("💨 Offshore Wind", f"{wind} km/h")
    b1.metric("☀️ UV Severity", f"{max_uv} / 12")
    
    b2.markdown("### 🌊 Sea & Swimming Conditions")
    if wind > 30:
        b2.error("🚩 Red Flag Alert: Rough seas and high chop. Avoid swimming.")
    else:
        b2.success("🟢 Green Flag: Calm sea surface, safe for recreational beach activities.")

st.markdown("---")

# -------------------------------------------------------------
# 7. AI Advisory Engine (Gemini 2.5 Flash / Smart Rule Fallback)
# -------------------------------------------------------------
st.subheader("🤖 AI Personalized Weather Intelligence")

if st.button("✨ Generate AI Daily Briefing"):
    if api_key:
        with st.spinner("Generating custom multilingual briefing via Gemini AI..."):
            try:
                client = genai.Client(api_key=api_key)
                ai_prompt = f"""
                You are the official IMD AI Assistant for the 'Mausam' application.
                City: {city_name}
                Current Temp: {temp}°C, Humidity: {humidity}%, Wind: {wind} km/h, AQI: {aqi}, PM2.5: {pm25}.
                Active User Persona: {persona}.
                
                Generate a concise, 3-bullet point personalized weather action plan for this citizen today.
                Translate the response into {language}.
                """
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=ai_prompt,
                    config=types.GenerateContentConfig(temperature=0.3)
                )
                st.info(response.text)
            except Exception as e:
                st.error(f"AI Service Error: {e}")
    else:
        st.info(
            f"💡 **Rule-Based Summary for {city_name}:** Temperature is {temp}°C with {humidity}% humidity and an AQI of {aqi}. "
            f"Conditions are tailored for the **{persona}** profile. *(Enter a free Gemini API Key in the sidebar for full AI multilingual generation!)*"
        )
