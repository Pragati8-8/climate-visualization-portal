import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
import requests
import hashlib
from datetime import datetime, timedelta

# ---------------- PAGE CONFIGURATION ----------------
st.set_page_config(
    page_title="EcoClimate Nexus",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------------- CUSTOM CSS (PASTEL THEME) ----------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;500;700&display=swap');

    /* Dynamic Animated Background - Pastel Blue & Green */
    .stApp {
        background: linear-gradient(-45deg, #A2D9FF, #C1F0DB, #89CFF0, #A8E6CF);
        background-size: 400% 400%;
        animation: gradientBG 15s ease infinite;
        font-family: 'Poppins', sans-serif;
        color: #37474f; /* Dark text for readability on light background */
    }

    @keyframes gradientBG {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* Hide Streamlit Native Elements */
    #MainMenu {visibility: hidden;} 
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Glassmorphism Cards - Lightened for Pastel Theme */
    .glass-card {
        background: rgba(255, 255, 255, 0.65);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.8);
        border-radius: 24px;
        padding: 30px;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.15);
        color: #2c3e50;
        margin-bottom: 20px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .glass-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 12px 40px 0 rgba(31, 38, 135, 0.25);
    }

    @keyframes fadeUp {
        from { opacity: 0; transform: translateY(40px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* Custom Buttons - Pastel Blue with Dark Text */
    div.stButton > button:first-child {
        background-color: #A2D9FF;
        color: #2E6171;
        font-weight: bold;
        border: 1px solid #89CFF0;
        border-radius: 50px;
        padding: 12px 30px;
        font-size: 16px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(42, 82, 152, 0.1);
        width: 100%;
    }
    div.stButton > button:first-child:hover {
        background-color: #89CFF0;
        color: #1a4a5c;
        transform: scale(1.05);
        box-shadow: 0 0 20px rgba(42, 82, 152, 0.2);
    }
    
    /* Status Indicators - Pastel Shades */
    .status-safe { color: #588157; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; } /* Muted Green */
    .status-caution { color: #e09f3e; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; } /* Muted Yellow/Orange */
    .status-danger { color: #d62828; font-weight: bold; text-transform: uppercase; letter-spacing: 1px; animation: pulse-text 1s infinite; } /* Muted Red */

    @keyframes pulse-text { 0% { opacity: 1; } 50% { opacity: 0.6; } 100% { opacity: 1; } }

    /* Input Styling */
    label { color: #2c3e50 !important; font-weight: bold; }
    .stDateInput > div > div > input, .stTextInput > div > div > input, .stSelectbox > div > div {
        background-color: rgba(255,255,255, 0.8) !important; color: #2c3e50 !important;
        border: 1px solid rgba(162, 217, 255, 0.5); border-radius: 10px;
    }
    
    /* Badge & Box Styling - Lighter backgrounds */
    .info-box {
        background: rgba(255,255,255, 0.7); border-radius: 15px; padding: 20px; margin-top: 15px; border: 1px solid rgba(162, 217, 255, 0.5);
    }
    .suggestion-item {
        background: rgba(255,255,255, 0.8); padding: 10px; border-radius: 8px; margin-bottom: 5px; border-left: 4px solid #A8D5BA; /* Pastel Green Border */
        color: #37474f;
    }
    
    /* Prediction Box Specifics */
    .prediction-box {
        background: rgba(255, 255, 255, 0.7);
        border-left: 5px solid #F7D794; /* Pastel Yellow */
        padding: 15px;
        border-radius: 8px;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.05);
        color: #2c3e50;
    }

    /* Summary List Styling */
    .summary-list ul {
        list-style-type: none;
        padding: 0;
    }
    .summary-list li {
        padding: 8px 0;
        border-bottom: 1px solid rgba(162, 217, 255, 0.3);
        font-size: 1.1rem;
        color: #2c3e50;
    }
    .summary-list li:last-child {
        border-bottom: none;
    }
</style>
""", unsafe_allow_html=True)

# ---------------- DATA & HELPER FUNCTIONS ----------------
def decode_weather_code(code):
    if code == 0: return "Clear Sky", "☀️", "#f1c40f"
    elif 1 <= code <= 3: return "Partly Cloudy", "⛅", "#f39c12"
    elif 45 <= code <= 48: return "Foggy", "🌫️", "#bdc3c7"
    elif 51 <= code <= 67: return "Rain", "🌧️", "#3498db"
    elif 71 <= code <= 77: return "Snow", "❄️", "#ecf0f1"
    elif code >= 95: return "Thunderstorm", "⛈️", "#8e44ad"
    else: return "Unknown", "🌡️", "#95a5a6"

@st.cache_data(ttl=60)
def get_lat_lon(place_name):
    try:
        url = f"https://nominatim.openstreetmap.org/search?format=json&q={place_name}"
        headers = {'User-Agent': 'ClimateAppIndia/1.0'}
        res = requests.get(url, headers=headers).json()
        if res:
            return float(res[0]['lat']), float(res[0]['lon']), res[0]['display_name'].split(',')[0]
        return None, None, None
    except:
        return None, None, None

@st.cache_data(ttl=300)
def get_weather(lat, lon):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&daily=temperature_2m_max,temperature_2m_min&timezone=auto"
        res = requests.get(url).json()
        return {
            "temp": res["current_weather"]["temperature"],
            "windspeed": res["current_weather"]["windspeed"],
            "code": res["current_weather"]["weathercode"],
            "daily_max": res["daily"]["temperature_2m_max"][0],
            "daily_min": res["daily"]["temperature_2m_min"][0]
        }
    except: return None

@st.cache_data(ttl=60)
def get_pollution_history(lat, lon):
    try:
        url = (f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}"
               f"&hourly=us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
               f"&current=us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
               f"&timezone=auto&forecast_days=1")
        res = requests.get(url).json()
        if 'hourly' in res and 'current' in res:
            hours = res['hourly'].get('time', [])
            df_hourly = pd.DataFrame({
                'Time': pd.to_datetime(hours),
                'AQI': res['hourly'].get('us_aqi'),
                'PM2.5': res['hourly'].get('pm2_5'),
                'PM10': res['hourly'].get('pm10'),
                'CO': res['hourly'].get('carbon_monoxide'),
                'NO2': res['hourly'].get('nitrogen_dioxide'),
                'SO2': res['hourly'].get('sulphur_dioxide'),
                'O3': res['hourly'].get('ozone')
            })
            curr = res['current']
            return {
                "status": "success", "current": {
                    "AQI": curr.get('us_aqi'), "PM2.5": curr.get('pm2_5'), "PM10": curr.get('pm10'),
                    "CO": curr.get('carbon_monoxide'), "NO2": curr.get('nitrogen_dioxide'), 
                    "SO2": curr.get('sulphur_dioxide'), "O3": curr.get('ozone'),
                }, "hourly": df_hourly
            }
    except: pass
    return None

def set_random_seed_from_string(s):
    seed = int(hashlib.sha256(s.encode('utf-8')).hexdigest(), 16) % (2**32)
    np.random.seed(seed)

@st.cache_data
def generate_comprehensive_data(city_name, lat):
    set_random_seed_from_string(city_name)
    dates = pd.date_range(start="1996-01-01", end="2026-12-31")
    n_days = len(dates)
    is_northern = lat > 0
    season_shift = -np.pi/2 if is_northern else np.pi/2
    day_of_year = dates.dayofyear
    
    # Temp Sim
    warming_trend = np.linspace(0, 1.2, n_days) 
    seasonal_temp = 10 * np.sin(2 * np.pi * day_of_year / 365 + season_shift)
    noise_temp = np.random.normal(0, 1.5, n_days)
    daily_max = 15 + warming_trend + seasonal_temp + noise_temp + 5
    daily_min = 15 + warming_trend + seasonal_temp + noise_temp - 5
    
    # AQI Sim
    base_aqi = 60
    seasonal_aqi = 40 * np.cos(2 * np.pi * day_of_year / 365 + season_shift) 
    daily_aqi = base_aqi + seasonal_aqi + np.random.normal(0, 10, n_days)
    daily_aqi = np.maximum(daily_aqi, 20)
    
    # GHG Sim
    sources = ["Energy", "Transport", "Industry", "Agriculture", "Waste"]
    daily_ghg = []
    for i, source in enumerate(sources):
        phase = i * (np.pi/2.5)
        vals = 80 + 20 * np.sin(2 * np.pi * day_of_year / 365 + phase) + np.random.normal(0, 5, n_days)
        vals = np.maximum(vals, 10)
        daily_ghg.append(vals)
        
    df_daily = pd.DataFrame({
        "Date": dates, "Year": dates.year, "Month": dates.month,
        "Temp_Max": daily_max, "Temp_Min": daily_min, "Temp_C": (daily_max + daily_min) / 2, "AQI": daily_aqi
    })
    for i, source in enumerate(sources):
        df_daily[source] = daily_ghg[i]
    
    df_yearly = []
    for yr in range(1996, 2027):
        df_y = df_daily[df_daily["Year"] == yr]
        if df_y.empty: continue
        df_yearly.append({
            "Year": yr, "Avg_Temp": df_y["Temp_C"].mean(), "Avg_AQI": df_y["AQI"].mean(),
            **{s: df_y[s].mean() for s in sources}
        })
    return df_daily, pd.DataFrame(df_yearly)

# ---------------- PREVENTION & GAMIFICATION LOGIC ----------------
def render_prevention():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("### 🛡️ Prevention & My Climate Impact")
    if 'prev_report_generated' not in st.session_state: st.session_state.prev_report_generated = False
    if 'prev_score' not in st.session_state: st.session_state.prev_score = 0
    if 'prev_answers' not in st.session_state: st.session_state.prev_answers = {}

    with st.form("prevention_form"):
        transport = st.radio("How do you usually travel?", ["🚌 Public transport", "🚲 Walking / Cycling", "🚗 Personal vehicle", "🚕 Cab / Auto"], index=0)
        energy = st.radio("How often do you switch off lights/fans?", ["Always 🌟", "Sometimes 🙂", "Rarely 😐", "Never ❌"], index=0)
        plastic = st.radio("How do you manage plastic waste?", ["♻️ Avoid plastic & recycle", "👜 Use reusable bags", "🛒 Sometimes use plastic", "🚯 No control on plastic use"], index=0)
        food = st.radio("Your food preference:", ["🥗 Mostly vegetarian", "🍗 Mixed diet", "🥩 Mostly non-veg"], index=0)
        water = st.radio("Do you try to save water at home?", ["Yes, actively 💧", "Sometimes", "Not really"], index=0)
        submit = st.form_submit_button("Generate Report 📊", use_container_width=True, type="primary")

    if submit:
        score = 0
        if "Public" in transport or "Walking" in transport: score += 10
        elif "Personal" in transport: score -= 5
        if "Always" in energy: score += 10
        elif "Never" in energy: score -= 5
        if "Avoid" in plastic or "reusable" in plastic: score += 15
        elif "No control" in plastic: score -= 5
        if "vegetarian" in food: score += 10
        elif "Mixed" in food: score += 5
        if "Yes" in water: score += 10
        elif "Sometimes" in water: score += 5
        st.session_state.prev_score = score
        st.session_state.prev_report_generated = True
        st.rerun()

    if st.session_state.prev_report_generated:
        score = st.session_state.prev_score
        perc = max(0, min(100, int((score / 60) * 100)))
        badge = "🌟 Eco Hero" if perc >= 80 else ("🌱 Climate Aware" if perc >= 50 else "⚠️ High Impact User")
        # Pastel Green Color for High Score
        color = "#A8D5BA" if perc >= 80 else ("#F7D794" if perc >= 50 else "#F5B7B1")
        st.markdown(f"<div class='glass-card' style='text-align:center; border-color: {color}'><h2 style='color:#2c3e50'>{badge}</h2><h1>{perc}%</h1></div>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

def run_climate_quiz():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("### 🎮 Quiz Placeholder")
    st.markdown("Test your climate knowledge here.")
    st.markdown('</div>', unsafe_allow_html=True)

# ---------------- DASHBOARD RENDERING HELPERS ----------------

def create_gauge(title, value, min_val, max_val, threshold_color, status_text):
    # Updated to use Pastel Colors for steps
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = value,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': title, 'font': {'size': 20, 'color': '#2c3e50'}}, # Dark text
        gauge = {
            'axis': {'range': [min_val, max_val], 'tickwidth': 1, 'tickcolor': "#2c3e50", 'tickfont': {'color': '#2c3e50'}},
            'bar': {'color': threshold_color, 'thickness': 0.3},
            'steps': [
                {'range': [min_val, min_val + (max_val-min_val)*0.33], 'color': "#A8D5BA"}, # Pastel Green
                {'range': [min_val + (max_val-min_val)*0.33, min_val + (max_val-min_val)*0.66], 'color': "#F7D794"}, # Pastel Yellow
                {'range': [min_val + (max_val-min_val)*0.66, max_val], 'color': "#F5B7B1"} # Pastel Red
            ],
        }
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(255,255,255,0)")
    return fig

def render_dashboard_panels(category, value, risk_level, data_context):
    """Renders the Health, Eco, Suggestions, and Comparison panels"""
    
    # ==============================
    # ADDED: Simple Future Prediction
    # ==============================
    st.markdown("#### 🔮 Simple Future Prediction")
    
    pred_title = ""
    pred_text = ""
    pred_sug = ""
    icon = ""
    border_color = "#F7D794" # Default pastel yellow for prediction

    if category == "Temperature":
        icon = "🌡️"
        pred_text = "Temperature may increase slightly in the near future."
        pred_sug = "Stay hydrated and avoid peak heat hours."
    elif category == "Air Quality":
        icon = "🌬️"
        pred_text = "Air quality may worsen if current conditions continue."
        pred_sug = "Limit outdoor activity."
    elif category == "GHG":
        icon = "🟢"
        pred_text = "Greenhouse gas levels are slowly increasing."
        pred_sug = "Reduce energy use where possible."
    elif category == "Pollution":
        icon = "🏭"
        pred_text = "Pollution levels may rise in coming days."
        pred_sug = "Avoid waste burning and reduce emissions."

    st.markdown(f"""
    <div class="prediction-box" style="border-left-color: {border_color}">
        <h4 style="margin:0 0 10px 0; display:flex; align-items:center;">
            {icon} {category} Prediction
        </h4>
        <p style="margin:0; font-size: 1.1rem;"><strong>{pred_text}</strong></p>
        <p style="margin:5px 0 0 0; font-style: italic; opacity: 0.8;">💡 {pred_sug}</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")

    # ==============================
    # EXISTING CONTENT
    # ==============================

    # Logic for Text Generation based on Risk Level
    health_text, eco_text, suggestions = "", "", []
    
    # Human Health Impact
    st.markdown("#### 🧠 Human Health Impact")
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        st.markdown(f"<div class='info-box'><strong>Status:</strong> <span class='{risk_level}'>{risk_level.replace('_', ' ').title()}</span></div>", unsafe_allow_html=True)
    
    with col_h2:
        if risk_level == "safe":
            health_text = "✅ Conditions are optimal. Minimal health risk for general population."
        elif risk_level == "caution":
            health_text = "⚡ Sensitive groups (elderly, children) may experience minor discomfort. Limit prolonged outdoor exertion."
        else: # Danger
            health_text = "⛔ High health risk. Heat exhaustion or respiratory stress likely. Avoid outdoor activities."
        st.info(health_text)

    # Living Things Impact
    st.markdown("#### 🌱 Living Things Impact")
    eco_status = "Stable" if risk_level == "safe" else "Stressed"
    if category == "Temperature":
        if value > 35: eco_text = "🔥 High evaporation causing crop stress. Wildlife seeking shade."
        elif value < 0: eco_text = "❄️ Frost damage risk to vegetation. Dormancy disruptions."
        else: eco_text = "🌿 Stable conditions for plant growth and animal activity."
    elif category in ["Air Quality", "Pollution"]:
        if value > 100: eco_text = "🍂 Acid rain potential. Reduced photosynthesis. Biodiversity under threat."
        else: eco_text = "🌿 Low pollution levels. Ecosystem functioning normally."
    elif category == "GHG":
        eco_text = "🌍 Contributing to long-term atmospheric warming. Ecosystem migration patterns shifting."
    
    st.markdown(f"<div class='info-box'>{eco_text}</div>", unsafe_allow_html=True)

    # Result-Based Suggestions
    st.markdown("#### 📝 Real-Time Suggestions")
    cols_sug = st.columns(2)
    suggestions = []
    
    if category == "Temperature":
        if value > 30: suggestions = ["💧 Stay hydrated", "❄️ Use cooling centers", "🚫 Avoid mid-day sun"]
        elif value < 5: suggestions = ["🧥 Wear layers", "🔥 Indoor heating", "🧘 Check on neighbors"]
        else: suggestions = ["🌳 Great for outdoor exercise", "🚲 Bike to work", "🪟 Ventilate naturally"]
    elif category in ["Air Quality", "Pollution"]:
        if value > 150: suggestions = ["😷 Wear masks outdoors", "🏠 Close windows", "🚫 Avoid burning trash"]
        elif value > 100: suggestions = ["⏱️ Limit outdoor time", "🌱 Plant more trees", "🚗 Reduce vehicle use"]
        else: suggestions = ["✅ Outdoor activities safe", "🧹 Keep streets clean", "🌳 Maintain green cover"]
    elif category == "GHG":
        suggestions = ["🔋 Switch to renewable energy", "🚌 Use public transit", "♻️ Improve waste recycling", "🌲 Support reforestation"]
    
    for i, s in enumerate(suggestions):
        with cols_sug[i % 2]:
            st.markdown(f"<div class='suggestion-item'>{s}</div>", unsafe_allow_html=True)

    # Comparison Section
    st.markdown("---")
    st.markdown("#### 📊 Comparison Analysis")
    
    # Simulate Context Data (City vs National vs Global)
    if category == "Temperature":
        labels = [f"{data_context['city']}", "National Avg", "Global Avg"]
        values = [value, value - 2, value + 5] # Simulated diffs
        title = "Temperature Comparison (°C)"
    elif category == "GHG":
        labels = [f"{data_context['city']}", "National Avg", "Global Target"]
        values = [value, value * 1.1, value * 0.8]
        title = "GHG Emissions (Million Tons)"
    else: # AQI/Pollution
        labels = [f"{data_context['city']}", "National Avg", "Cleanest City"]
        values = [value, value * 0.8, value * 0.4]
        title = f"{category} Index Comparison"

    # Pastel Colors for Chart
    colors = ["#F5B7B1", "#F7D794", "#A9DFBF"] 
    
    fig_comp = go.Figure([go.Bar(x=labels, y=values, marker_color=colors)])
    fig_comp.update_layout(template="plotly", height=300, margin=dict(l=0, r=0, t=30, b=0)) # Changed to plotly (light)
    st.plotly_chart(fig_comp, use_container_width=True)

# ---------------- NAVIGATION & PAGE FUNCTIONS ----------------

def init_session():
    if 'page' not in st.session_state: st.session_state.page = 'welcome'
    if 'city' not in st.session_state: st.session_state.city = 'New Delhi'

def render_welcome():
    st.markdown("""<div style="text-align: center; margin-top: 5vh; padding: 20px; animation: fadeUp 1s ease-out;">
        <h1 style="font-size: 5rem; margin-bottom: 10px; text-shadow: 0 4px 10px rgba(255,255,255, 0.5); color: #2c3e50;">EcoClimate Nexus 🌍</h1>
        <p style="font-size: 1.8rem; margin-bottom: 50px; color: #37474f; font-weight: 300;">
            Real-Time Analytics, Historical Data & <br>
            <span style="color: #588157; font-weight: bold;">Environmental Health Monitoring</span>
        </p>
    </div>""", unsafe_allow_html=True)
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        if st.button("🚀 Start Mission", use_container_width=True, type="primary"):
            st.session_state.page = 'inputs'
            st.rerun()

def render_inputs():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.markdown("### 🔧 Configure Your Mission")
    col1, col2, col3 = st.columns(3)
    with col1: city = st.text_input("Target City", "Pune")
    with col2: date = st.date_input("Time Travel Date", value=datetime.now(), min_value=datetime(1996,1,1), max_value=datetime(2026,12,31))
    with col3: year = st.selectbox("Target Year", list(range(1996, 2027)), index=list(range(1996, 2027)).index(datetime.now().year))
    
    st.markdown("---")
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        col_btn, col_back = st.columns([2, 1])
        with col_btn:
            if st.button("Analyze Data 📊", use_container_width=True):
                lat, lon, display_name = get_lat_lon(city)
                if not lat: st.error("City not found.")
                else:
                    st.session_state.city = display_name
                    st.session_state.lat = lat
                    st.session_state.lon = lon
                    st.session_state.date = date
                    st.session_state.year = year
                    st.session_state.page = 'categories'
                    st.rerun()
        with col_back:
            if st.button("⬅ Back"): st.session_state.page = 'welcome'; st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

def render_categories():
    city = st.session_state.city
    col_btn, col_title = st.columns([1, 5])
    with col_btn:
        if st.button("⬅ Back"): st.session_state.page = 'inputs'; st.rerun()
    with col_title: st.markdown(f"<h2>Mission Control: {city}</h2>", unsafe_allow_html=True)
    st.markdown("---")
    
    # PASTEL PALETTE
    categories = [
        ("Temperature", "🌡️", "temp", "#F5B7B1"),      # Pastel Red
        ("Air Quality", "🌬️", "air_quality", "#F7D794"), # Pastel Orange
        ("Greenhouse Gas", "☣️", "ghg", "#D7BDE2"),     # Pastel Purple
        ("Pollution", "🏭", "pollution_impact", "#A9CCE3"), # Pastel Blue/Gray
        ("Future Prediction", "🔮", "future", "#A2D9FF"),   # Pastel Blue
        ("Climate Quiz 🎮", "🎮", "game", "#A9DFBF"),      # Pastel Green
        ("Prevention & Impact", "🛡️", "prevention", "#A3E4D7") # Pastel Teal
    ]
    
    cols = st.columns(3)
    for i, (name, icon, key, color) in enumerate(categories):
        with cols[i % 3]:
            st.markdown(f"""<div style="background: linear-gradient(135deg, {color}CC 0%, {color}66 100%); padding: 30px; border-radius: 20px; text-align: center; border: 2px solid {color}; transition: 0.3s; margin-bottom: 15px; box-shadow: 0 4px 15px rgba(31, 38, 135, 0.1);">
                <h1 style="font-size: 3.5rem; margin: 0;">{icon}</h1>
                <h4 style="margin: 10px 0; color: #2c3e50;">{name}</h4>
            </div>""", unsafe_allow_html=True)
            if st.button(f"Access {name}", key=f"btn_{key}", use_container_width=True):
                st.session_state.analysis_type = key
                st.session_state.page = 'analysis'
                st.rerun()

def render_analysis():
    city = st.session_state.city
    lat = st.session_state.lat
    lon = st.session_state.lon
    year = st.session_state.year
    atype = st.session_state.analysis_type
    
    col_btn, col_title = st.columns([1, 5])
    with col_btn:
        if st.button("⬅ Back"): st.session_state.page = 'categories'; st.rerun()
            
    # Handle Non-Analytics Tabs
    if atype == "game": run_climate_quiz(); return
    if atype == "prevention": render_prevention(); return
    
    # Load Data
    df_daily, df_yearly = generate_comprehensive_data(city, lat)
    live_weather = get_weather(lat, lon)
    live_pollution = get_pollution_history(lat, lon)

    # ==============================
    # TEMPERATURE TAB
    # ==============================
    if atype == "temp":
        st.markdown(f"<h2>🌡️ TEMPERATURE ANALYTICS: {city}</h2>", unsafe_allow_html=True)
        
        # LIVE DASHBOARD SECTION
        col_gauge, col_metrics = st.columns([1, 1])
        
        with col_gauge:
            if live_weather:
                temp = live_weather['temp']
                # Determine Color & Risk - Updated Colors
                if temp > 35 or temp < 0: risk, color = "danger", "#F5B7B1"
                elif temp > 28 or temp < 10: risk, color = "caution", "#F7D794"
                else: risk, color = "safe", "#A8D5BA"
                
                deviation = temp - ((live_weather['daily_max'] + live_weather['daily_min'])/2)
                dev_text = f"Deviation: {deviation:+.1f}°"
                
                st.plotly_chart(create_gauge("Live Temp (°C)", temp, -10, 50, color, risk.upper()), use_container_width=True)
                
        with col_metrics:
            st.markdown(f"<h2 style='text-align:center;'>{temp}°C</h2>", unsafe_allow_html=True)
            st.markdown(f"<h5 style='text-align:center; color:{color};'>{dev_text}</h5>", unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            c1.metric("Daily High", f"{live_weather['daily_max']}°")
            c2.metric("Daily Low", f"{live_weather['daily_min']}°")

        render_dashboard_panels("Temperature", temp, risk, {'city': city})

        st.markdown("---")
        # EXISTING CONTENT: Hourly Curve & Heatmap
        col_left, col_right = st.columns([1, 1])
        with col_left:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Hourly Curve")
            # Simulation for hourly curve if API lacks granular history for specific dates
            df_hourly = pd.DataFrame({"Hour": range(24), "Temp": [
                live_weather['daily_min'] + (live_weather['daily_max']-live_weather['daily_min']) * (0.5 * (1 + np.cos(2 * np.pi * (h - 14) / 24))) 
                for h in range(24)
            ]})
            # Pastel Red for Line
            fig = go.Figure(go.Scatter(x=df_hourly["Hour"], y=df_hourly["Temp"], line=dict(color='#F5B7B1', width=3), fill='tozeroy', fillcolor='rgba(245, 183, 177, 0.4)'))
            fig.update_layout(template="plotly", xaxis_title="Hour", yaxis_title="°C", height=300, plot_bgcolor='rgba(0,0,0,0)') # Light template
            st.plotly_chart(fig, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_right:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader(f"Yearly Heatmap: {year}")
            heatmap_data = df_daily.groupby(['Year', 'Month'])['Temp_C'].mean().reset_index()
            heatmap_pivot = heatmap_data.pivot(index='Year', columns='Month', values='Temp_C')
            fig_heatmap = px.imshow(heatmap_pivot.T, labels=dict(x="Year", y="Month", color="Temp"),
                                    x=heatmap_pivot.index, y=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],
                                    color_continuous_scale='RdBu_r', template="plotly") # Light template
            fig_heatmap.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig_heatmap, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # AIR QUALITY TAB (Replaces 'pollution')
    # ==============================
    elif atype == "air_quality":
        st.markdown(f"<h2>🌬️ AIR QUALITY ANALYTICS: {city}</h2>", unsafe_allow_html=True)

        col_gauge, col_details = st.columns([1, 1])
        
        with col_gauge:
            if live_pollution:
                aqi = live_pollution['current']['AQI']
                if aqi <= 50: risk, color = "safe", "#A8D5BA"
                elif aqi <= 100: risk, color = "caution", "#F7D794"
                else: risk, color = "danger", "#F5B7B1"
                
                st.plotly_chart(create_gauge("Live AQI Index", aqi, 0, 300, color, risk.upper()), use_container_width=True)
            else:
                st.warning("Sensor Offline.")
                aqi = 50 # Fallback
                risk, color = "safe", "#A8D5BA"

        with col_details:
            st.markdown(f"<h2 style='text-align:center;'>AQI: {aqi}</h2>", unsafe_allow_html=True)
            if live_pollution:
                c1, c2, c3 = st.columns(3)
                c1.metric("PM2.5", f"{live_pollution['current']['PM2.5']}")
                c2.metric("PM10", f"{live_pollution['current']['PM10']}")
                c3.metric("NO2", f"{live_pollution['current']['NO2']}")
            
            if risk == "safe": st.info("✅ Air quality is satisfactory.")
            elif risk == "caution": st.warning("⚡ Acceptable quality. Sensitive groups should limit outdoor exertion.")
            else: st.error("⛔ Health Alert: Everyone may experience serious health effects.")

        render_dashboard_panels("Air Quality", aqi, risk, {'city': city})
        
        st.markdown("---")
        # EXISTING CONTENT: AQI Line Chart
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("24-Hour Pollutant Trend")
        if live_pollution and 'hourly' in live_pollution:
            df_p = live_pollution['hourly']
            # Pastel Colors for lines
            fig = px.line(df_p, x="Time", y=['AQI', 'PM2.5', 'PM10'], template="plotly", 
                          color_discrete_map={'AQI': '#F5B7B1', 'PM2.5': '#F7D794', 'PM10': '#A2D9FF'})
            st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # GREENHOUSE GAS TAB
    # ==============================
    elif atype == "ghg":
        st.markdown(f"<h2>☣️ GREENHOUSE GAS ANALYTICS: {city}</h2>", unsafe_allow_html=True)
        
        # SIMULATION for Real-Time Gauge (Based on Yearly Avg as real-time local flux is rare)
        df_y = df_daily[df_daily["Year"] == year]
        current_ghg = df_y["Energy"].mean() + df_y["Transport"].mean() # Aggregated Index
        
        col_gauge, col_info = st.columns([1, 1])
        with col_gauge:
            st.plotly_chart(create_gauge("CO2 Equivalent Index", current_ghg, 0, 200, "#D7BDE2", "MODERATE"), use_container_width=True)
        
        with col_info:
            st.markdown(f"<h2 style='text-align:center;'>{current_ghg:.1f} MtCO2e</h2>", unsafe_allow_html=True)
            st.markdown("<p>Simulated Real-Time Flux</p>", unsafe_allow_html=True)
            st.info("📈 Trend: *Increasing* (Yearly Analysis)")
            st.warning("⚠️ Contribution to global warming: *High*")
        
        render_dashboard_panels("GHG", current_ghg, "caution", {'city': city})

        st.markdown("---")
        # EXISTING CONTENT: Area Chart
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader(f"Emissions Sources Breakdown: {year}")
        df_long = df_y.melt(id_vars="Date", var_name="Source", value_name="Emissions", value_vars=["Energy", "Transport", "Industry", "Agriculture", "Waste"])
        # Pastel Palette for Area Chart
        fig = px.area(df_long, x="Date", y="Emissions", color="Source", template="plotly",
                      color_discrete_sequence=["#D7BDE2", "#A2D9FF", "#A3E4D7", "#A9DFBF", "#F7D794"])
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # POLLUTION IMPACT TAB (New)
    # ==============================
    elif atype == "pollution_impact":
        st.markdown(f"<h2>🏭 GENERAL POLLUTION IMPACT: {city}</h2>", unsafe_allow_html=True)
        
        # Combine AQI with a Soil/Water Factor for a "Pollution Index"
        pollution_index = 0
        if live_pollution: pollution_index = live_pollution['current']['AQI']
        # Add simulated noise for water/soil context to make it distinct
        pollution_index += np.random.randint(5, 15) 
        
        col_gauge, col_impact = st.columns([1, 1])
        with col_gauge:
            st.plotly_chart(create_gauge("Pollution Impact Index", pollution_index, 0, 200, "#A9CCE3", "MODERATE"), use_container_width=True)
            
        with col_impact:
            st.markdown(f"<h2 style='text-align:center;'>{pollution_index}</h2>", unsafe_allow_html=True)
            st.markdown("#### Impact Breakdown")
            c1, c2 = st.columns(2)
            c1.metric("Soil Risk", "Medium")
            c2.metric("Water Risk", "Low")
            st.warning("🏙️ Urban vs Rural: Urban areas showing 2x higher concentration.")

        render_dashboard_panels("Pollution", pollution_index, "caution", {'city': city})
        
        st.markdown("---")
        # URBAN VS RURAL COMPARISON CHART (Requested)
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("Urban vs Rural Pollution Concentration")
        cities = ["Urban Center", "Suburbs", "Rural Area", "Forest Reserve"]
        # Simulated data based on pollution_index
        concs = [pollution_index, pollution_index*0.7, pollution_index*0.4, pollution_index*0.1]
        # Pastel Reds
        fig_urban = px.bar(x=cities, y=concs, color=concs, color_continuous_scale=["#A8D5BA", "#F7D794", "#F5B7B1"], template="plotly")
        st.plotly_chart(fig_urban, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # MERGED: FUTURE PREDICTION TAB (Includes Summary)
    # ==============================
    elif atype == "future":
        st.markdown(f"<h2>🔮 FUTURE PREDICTION: {city}</h2>", unsafe_allow_html=True)
        
        # --- SECTION 1: GRAPH & MODEL ---
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        model = LinearRegression()
        X = df_yearly["Year"].values.reshape(-1, 1)
        y = df_yearly["Avg_Temp"].values
        model.fit(X, y)
        future_years = np.array([[2024], [2025], [2026], [2027]])
        future_preds = model.predict(future_years)
        df_plot = pd.concat([df_yearly, pd.DataFrame({"Year": [2024, 2025, 2026, 2027], "Avg_Temp": future_preds})], ignore_index=True)
        fig = go.Figure()
        # Pastel Colors
        fig.add_trace(go.Scatter(x=df_yearly["Year"], y=df_yearly["Avg_Temp"], mode='lines+markers', name='Historical', line=dict(color='#A2D9FF')))
        fig.add_trace(go.Scatter(x=[2024, 2025, 2026, 2027], y=future_preds, mode='lines+markers', name='Prediction', line=dict(color='#F5B7B1', dash='dot')))
        fig.update_layout(template="plotly", title="Temperature Projection (1996-2027)", plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True)
        st.info(f"AI predicts average temp of *{future_preds[-1]:.2f}°C* by 2027.")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # --- SECTION 2: SUMMARY CONTENT (Previously separate tab) ---
        st.markdown(f"<h2>📝 FUTURE PREDICTION SUMMARY</h2>", unsafe_allow_html=True)
        
        # Overall Future Outlook
        st.markdown(f"""
        <div class="glass-card" style="text-align: center; border-left: 5px solid #F7D794;">
            <h3 style="margin-top:0; color: #37474f;">Overall Future Outlook</h3>
            <p style="font-size: 1.2rem; margin-bottom: 0; color: #2c3e50;">Environmental conditions may become slightly stressful if current trends continue.</p>
        </div>
        """, unsafe_allow_html=True)

        # What May Happen
        st.markdown("#### ⚠️ What May Happen")
        st.markdown("""
        <div class="glass-card summary-list">
            <ul>
                <li>🌡️ Temperature may rise</li>
                <li>🌬️ Air quality may reduce</li>
                <li>🏭 Pollution levels may increase</li>
                <li>☣️ Greenhouse gases may continue to grow</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        # Do's and Don'ts Columns
        col_do, col_dont = st.columns(2)
        
        with col_do:
            st.markdown("#### ✅ What You SHOULD Do")
            st.markdown("""
            <div class="glass-card" style="border-top: 4px solid #A8D5BA; summary-list">
                <ul>
                    <li>Drink enough water</li>
                    <li>Use public transport or walk</li>
                    <li>Save electricity</li>
                    <li>Reduce waste and plastic use</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        
        with col_dont:
            st.markdown("#### ⛔ What You SHOULD NOT Do")
            st.markdown("""
            <div class="glass-card" style="border-top: 4px solid #F5B7B1; summary-list">
                <ul>
                    <li>Avoid outdoor activity during peak heat</li>
                    <li>Avoid burning waste</li>
                    <li>Avoid unnecessary vehicle use</li>
                    <li>Avoid excess energy consumption</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

# ---------------- MAIN APP ROUTER ----------------
init_session()

if st.session_state.page == 'welcome': render_welcome()
elif st.session_state.page == 'inputs': render_inputs()
elif st.session_state.page == 'categories': render_categories()
elif st.session_state.page == 'analysis': render_analysis()
else: st.session_state.page = 'welcome'; st.rerun()