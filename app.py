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

# ---------------- CUSTOM CSS (VIBRANT & GLASSMORPHISM) ----------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;500;700&display=swap');

    /* Dynamic Background */
    .stApp {
        background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
        background-size: 400% 400%;
        animation: gradient 15s ease infinite;
        font-family: 'Poppins', sans-serif;
        color: #ffffff;
    }

    @keyframes gradient {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* Hide Streamlit Native Elements */
    #MainMenu {visibility: hidden;} 
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(255, 255, 255, 0.15);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.3);
        border-radius: 20px;
        padding: 25px;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        color: white;
        height: 100%;
    }

    /* Custom Headings */
    h1, h2, h3 {
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        font-weight: 700;
    }

    /* Custom Buttons (Targeting Streamlit Buttons) */
    div.stButton > button:first-child {
        background-color: #ffffff;
        color: #e73c7e;
        font-weight: bold;
        border: none;
        border-radius: 50px;
        padding: 12px 30px;
        font-size: 16px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        width: 100%;
    }

    div.stButton > button:first-child:hover {
        background-color: #e73c7e;
        color: white;
        transform: translateY(-3px);
        box-shadow: 0 6px 15px rgba(0,0,0,0.3);
    }

    div.stButton > button:focus:not(:active) {
        background-color: #e73c7e;
        color: white;
    }

    /* Specific Button Styles for Game/Back */
    .btn-back {
        background-color: rgba(0,0,0,0.3) !important;
        color: white !important;
    }

    /* Metric Cards */
    [data-testid="stMetricValue"] {
        font-size: 2.5rem;
        font-weight: bold;
        color: #fff;
        text-shadow: 0 2px 4px rgba(0,0,0,0.5);
    }
    [data-testid="stMetricDelta"] {
        font-size: 1rem;
    }
    
    /* Inputs */
    label {
        color: white !important;
        font-weight: bold;
    }
    .stDateInput, .stTextInput, .stSelectbox > div > div {
        background-color: rgba(255,255,255,0.2) !important;
        color: white !important;
    }
    
    /* Game Styling */
    .quiz-option {
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        padding: 15px;
        margin: 5px 0;
        border-radius: 10px;
        cursor: pointer;
        transition: 0.2s;
    }
    .quiz-option:hover {
        background: rgba(255,255,255,0.3);
    }

</style>
""", unsafe_allow_html=True)

# ---------------- GAME DATA ----------------
QUIZ_QUESTIONS = [
    {"q": "Which gas is the primary contributor to global warming?", "options": ["Oxygen", "Carbon Dioxide", "Nitrogen"], "ans": 1},
    {"q": "What is the main effect of melting polar ice caps?", "options": ["Cooler oceans", "Sea level rise", "More rain"], "ans": 1},
    {"q": "Which energy source is renewable?", "options": ["Coal", "Natural Gas", "Solar Power"], "ans": 2},
    {"q": "What does 'AQI' stand for?", "options": ["Air Quality Index", "Air Quantity Index", "Annual Quality Index"], "ans": 0},
    {"q": "Which simple act reduces carbon footprint?", "options": ["Leaving lights on", "Using public transport", "Wasting food"], "ans": 1},
]

# ---------------- HELPER FUNCTIONS ----------------
def decode_weather_code(code):
    if code == 0: return "Clear Sky", "☀️", "#f1c40f"
    elif 1 <= code <= 3: return "Partly Cloudy", "⛅", "#f39c12"
    elif 45 <= code <= 48: return "Foggy", "🌫️", "#bdc3c7"
    elif 51 <= code <= 67: return "Rain", "🌧️", "#3498db"
    elif 71 <= code <= 77: return "Snow", "❄️", "#ecf0f1"
    elif code >= 95: return "Thunderstorm", "⛈️", "#8e44ad"
    else: return "Unknown", "🌡️", "#95a5a6"

def get_aqi_color_and_status(aqi):
    if aqi <= 50: return "#2ecc71", "Good"
    elif aqi <= 100: return "#f1c40f", "Moderate"
    elif aqi <= 150: return "#e67e22", "Unhealthy (Sensitive)"
    elif aqi <= 200: return "#e74c3c", "Unhealthy"
    elif aqi <= 300: return "#9b59b6", "Very Unhealthy"
    else: return "#7f8c8d", "Hazardous"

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
    except Exception as e:
        return None

@st.cache_data(ttl=60)
def get_day_data(lat, lon, target_date):
    date_str = target_date.strftime("%Y-%m-%d")
    is_past = target_date < datetime.now().date()
    base_url = "https://archive.open-meteo.com/v1/archive" if is_past else "https://api.open-meteo.com/v1/forecast"
    
    url = f"{base_url}?latitude={lat}&longitude={lon}&hourly=temperature_2m&daily=temperature_2m_max,temperature_2m_min&start_date={date_str}&end_date={date_str}&timezone=auto"
    
    try:
        res = requests.get(url).json()
        daily = res.get('daily', {})
        hourly = res.get('hourly', {})
        
        max_t = daily.get('temperature_2m_max', [None])[0]
        min_t = daily.get('temperature_2m_min', [None])[0]
        
        times = hourly.get('time', [])
        temps = hourly.get('temperature_2m', [])
        hours = [pd.to_datetime(t).hour for t in times]
        
        return {
            "max": max_t,
            "min": min_t,
            "hours": hours,
            "temps": temps
        }
    except Exception as e:
        return None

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
                "status": "success",
                "source": "Live Sensor",
                "current": {
                    "AQI": curr.get('us_aqi'),
                    "PM2.5": curr.get('pm2_5'),
                    "PM10": curr.get('pm10'),
                    "CO": curr.get('carbon_monoxide'),
                    "NO2": curr.get('nitrogen_dioxide'),
                    "SO2": curr.get('sulphur_dioxide'),
                    "O3": curr.get('ozone'),
                },
                "hourly": df_hourly
            }
    except Exception as e:
        pass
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
    
    # Temp
    warming_trend = np.linspace(0, 1.2, n_days) 
    seasonal_temp = 10 * np.sin(2 * np.pi * day_of_year / 365 + season_shift)
    noise_temp = np.random.normal(0, 1.5, n_days)
    daily_max = 15 + warming_trend + seasonal_temp + noise_temp + 5
    daily_min = 15 + warming_trend + seasonal_temp + noise_temp - 5
    
    # AQI
    base_aqi = 60
    seasonal_aqi = 40 * np.cos(2 * np.pi * day_of_year / 365 + season_shift) 
    daily_aqi = base_aqi + seasonal_aqi + np.random.normal(0, 10, n_days)
    daily_aqi = np.maximum(daily_aqi, 20)
    
    # GHG Sources
    sources = ["Energy", "Transport", "Industry", "Agriculture", "Waste"]
    daily_ghg = []
    for i, source in enumerate(sources):
        phase = i * (np.pi/2.5)
        vals = 80 + 20 * np.sin(2 * np.pi * day_of_year / 365 + phase) + np.random.normal(0, 5, n_days)
        vals = np.maximum(vals, 10)
        daily_ghg.append(vals)
        
    df_daily = pd.DataFrame({
        "Date": dates, "Year": dates.year, "Month": dates.month,
        "Temp_Max": daily_max, "Temp_Min": daily_min, 
        "Temp_C": (daily_max + daily_min) / 2, 
        "AQI": daily_aqi
    })
    
    for i, source in enumerate(sources):
        df_daily[source] = daily_ghg[i]
    
    df_yearly = []
    for yr in range(1996, 2027):
        df_y = df_daily[df_daily["Year"] == yr]
        if df_y.empty: continue
        df_yearly.append({
            "Year": yr,
            "Avg_Temp": df_y["Temp_C"].mean(),
            "Avg_Max": df_y["Temp_Max"].mean(),
            "Avg_Min": df_y["Temp_Min"].mean(),
            "Avg_AQI": df_y["AQI"].mean(),
            **{s: df_y[s].mean() for s in sources}
        })
    df_yearly = pd.DataFrame(df_yearly)
    
    return df_daily, df_yearly

# ---------------- GAME LOGIC ----------------
def run_climate_quiz():
    st.markdown("### 🎮 Eco-Warrior Challenge")
    st.markdown("Test your knowledge about climate change and become an Eco-Hero!")
    
    if 'quiz_score' not in st.session_state:
        st.session_state.quiz_score = 0
    if 'quiz_idx' not in st.session_state:
        st.session_state.quiz_idx = 0
    if 'quiz_finished' not in st.session_state:
        st.session_state.quiz_finished = False

    if not st.session_state.quiz_finished:
        q = QUIZ_QUESTIONS[st.session_state.quiz_idx]
        
        st.markdown(f"<h4 style='color: #fff;'>Question {st.session_state.quiz_idx + 1}/{len(QUIZ_QUESTIONS)}:</h4>", unsafe_allow_html=True)
        st.markdown(f"<h3 style='color: #fff;'>{q['q']}</h3>", unsafe_allow_html=True)
        
        cols = st.columns(3)
        for i, opt in enumerate(q['options']):
            with cols[i]:
                # Using st.button but visually styled via CSS
                if st.button(opt, key=f"q_{st.session_state.quiz_idx}_{i}"):
                    if i == q['ans']:
                        st.session_state.quiz_score += 1
                        st.success("Correct! ✅")
                    else:
                        st.error("Wrong! ❌")
                    
                    st.session_state.quiz_idx += 1
                    if st.session_state.quiz_idx >= len(QUIZ_QUESTIONS):
                        st.session_state.quiz_finished = True
                    st.rerun()
                    
        if st.button("Skip Question", key="skip"):
            st.session_state.quiz_idx += 1
            if st.session_state.quiz_idx >= len(QUIZ_QUESTIONS):
                st.session_state.quiz_finished = True
            st.rerun()
            
    else:
        # Result Screen
        score = st.session_state.quiz_score
        total = len(QUIZ_QUESTIONS)
        percentage = (score / total) * 100
        
        st.markdown("<h2 style='text-align: center;'>Game Over!</h2>", unsafe_allow_html=True)
        
        # Visual Badge based on score
        if percentage == 100:
            badge = "🌟 Planet Saver (100%)"
            color = "#2ecc71"
        elif percentage >= 80:
            badge = "🌿 Eco-Expert (80%+)"
            color = "#27ae60"
        elif percentage >= 50:
            badge = "🌱 Nature Lover (50%+)"
            color = "#f1c40f"
        else:
            badge = "🍂 Climate Novice (<50%)"
            color = "#e74c3c"
            
        st.markdown(f"<div style='text-align:center; font-size: 3rem; color: {color}; font-weight: bold;'>{badge}</div>", unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align: center;'>You scored {score}/{total}</h3>", unsafe_allow_html=True)
        
        if st.button("Play Again 🔄"):
            st.session_state.quiz_idx = 0
            st.session_state.quiz_score = 0
            st.session_state.quiz_finished = False
            st.rerun()

# ---------------- NAVIGATION & PAGE FUNCTIONS ----------------

def init_session():
    if 'page' not in st.session_state:
        st.session_state.page = 'welcome'
    if 'city' not in st.session_state:
        st.session_state.city = 'New Delhi'

def render_welcome():
    st.markdown("""
    <div style="text-align: center; margin-top: 10vh; padding: 40px;">
        <h1 style="font-size: 4.5rem; margin-bottom: 20px;">EcoClimate Nexus 🌍</h1>
        <p style="font-size: 1.5rem; margin-bottom: 40px; color: #ecf0f1;">
            Experience Real-Time Analytics, Historical Data & <br> Play Games to Save the Planet
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        if st.button("🚀 Get Started", use_container_width=True, type="primary"):
            st.session_state.page = 'inputs'
            st.rerun()

def render_inputs():
    st.markdown("### 🔧 Configure Your Mission")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        city = st.text_input("Target City", "New Delhi")
    with col2:
        date = st.date_input("Time Travel Date", value=datetime.now(), min_value=datetime(1996,1,1), max_value=datetime(2026,12,31))
    with col3:
        year = st.selectbox("Target Year", list(range(1996, 2027)), index=list(range(1996, 2027)).index(datetime.now().year))
    
    st.markdown("---")
    col_center = st.columns([1, 2, 1])[1]
    with col_center:
        col_btn, col_back = st.columns([2, 1])
        with col_btn:
            if st.button("Analyze Data 📊", use_container_width=True):
                lat, lon, display_name = get_lat_lon(city)
                if not lat:
                    st.error("City coordinates not found in database.")
                else:
                    st.session_state.city = display_name
                    st.session_state.lat = lat
                    st.session_state.lon = lon
                    st.session_state.date = date
                    st.session_state.year = year
                    st.session_state.page = 'categories'
                    st.rerun()
        with col_back:
            if st.button("⬅ Back"):
                st.session_state.page = 'welcome'
                st.rerun()

def render_categories():
    city = st.session_state.city
    
    # Back Button Header
    col_btn, col_title = st.columns([1, 5])
    with col_btn:
        if st.button("⬅ Back to Config"):
            st.session_state.page = 'inputs'
            st.rerun()
            
    with col_title:
        st.markdown(f"<h2>Mission Control: {city}</h2>", unsafe_allow_html=True)
        st.caption(f"Selected Timeframe: {st.session_state.date} | Year: {st.session_state.year}")
        
    st.markdown("---")
    
    # Categories including Game
    categories = [
        ("Temperature", "🌡️", "temp", "#e74c3c"),
        ("Greenhouse Gas", "☣️", "ghg", "#9b59b6"),
        ("Pollution Levels", "🚫", "pollution", "#f1c40f"),
        ("Future Prediction", "🔮", "future", "#3498db"),
        ("Climate Quiz 🎮", "🎮", "game", "#2ecc71") # New Game Feature
    ]
    
    cols = st.columns(3) # 3 per row layout
    for i, (name, icon, key, color) in enumerate(categories):
        with cols[i % 3]:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, {color}99 0%, {color}33 100%); padding: 30px; border-radius: 20px; text-align: center; border: 2px solid {color};">
                <h1 style="font-size: 3rem; margin: 0;">{icon}</h1>
                <h4 style="margin: 10px 0; color: white;">{name}</h4>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Access {name}", key=f"btn_{key}", use_container_width=True):
                st.session_state.analysis_type = key
                st.session_state.page = 'analysis'
                st.rerun()

def render_analysis():
    city = st.session_state.city
    lat = st.session_state.lat
    lon = st.session_state.lon
    year = st.session_state.year
    date = st.session_state.date
    atype = st.session_state.analysis_type
    
    # Navigation Back
    col_btn, col_title = st.columns([1, 5])
    with col_btn:
        if st.button("⬅ Back to Categories"):
            st.session_state.page = 'categories'
            st.rerun()
            
    # GAME MODE
    if atype == "game":
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        run_climate_quiz()
        st.markdown('</div>', unsafe_allow_html=True)
        return

    with col_title:
        st.markdown(f"<h2>{atype.upper()} ANALYTICS: {city}</h2>", unsafe_allow_html=True)
    
    st.markdown("---")
    
    df_daily, df_yearly = generate_comprehensive_data(city, lat)
    
    # ==============================
    # TEMPERATURE UI (Dark Mode Adapted)
    # ==============================
    if atype == "temp":
        col_left, col_right = st.columns([1, 1])
        
        with col_left:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("Live Conditions")
            live_weather = get_weather(lat, lon)
            
            if live_weather:
                w_status, w_icon, w_color = decode_weather_code(live_weather['code'])
                st.markdown(f"""
                <div style="text-align: center; margin-bottom: 20px;">
                    <div style="font-size: 4rem;">{w_icon}</div>
                    <div style="font-size: 3rem; font-weight: 800;">{live_weather['temp']:.1f}°C</div>
                    <div style="font-size: 1.2rem; opacity: 0.9;">{w_status}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.warning("Sensor Offline.")

            st.markdown("---")
            st.subheader("Daily Overview")
            sel_date = st.date_input("Select Date", value=date, label_visibility="collapsed", key="temp_date_picker")
            
            day_api_data = get_day_data(lat, lon, sel_date)
            
            if day_api_data and day_api_data['max'] is not None:
                d_max = day_api_data['max']
                d_min = day_api_data['min']
                use_real_data = True
            else:
                st.info("Using predictive model data.")
                day_data = df_daily[df_daily["Date"] == pd.Timestamp(sel_date)]
                if not day_data.empty:
                    d_max = day_data["Temp_Max"].iloc[0]
                    d_min = day_data["Temp_Min"].iloc[0]
                else:
                    d_max, d_min = 25, 15 
                use_real_data = False

            c1, c2 = st.columns(2)
            c1.metric("High 🥵", f"{d_max:.1f}°")
            c2.metric("Low 🥶", f"{d_min:.1f}°")
                
            st.markdown("### Hourly Curve")
            fig_hour = go.Figure()
            
            if use_real_data and day_api_data and 'hours' in day_api_data:
                fig_hour.add_trace(go.Scatter(
                    x=day_api_data['hours'], y=day_api_data['temps'],
                    mode='lines', fill='tozeroy', 
                    line=dict(color='#ff6b6b', width=3),
                    fillcolor='rgba(255, 107, 107, 0.4)',
                    name="Observed"
                ))
            else:
                df_hourly = pd.DataFrame({"Hour": range(24), "Temp": [
                    d_min + (d_max-d_min) * (0.5 * (1 + np.cos(2 * np.pi * (h - 14) / 24))) + np.random.uniform(-0.2, 0.2) for h in range(24)
                ]})
                fig_hour.add_trace(go.Scatter(
                    x=df_hourly["Hour"], y=df_hourly["Temp"],
                    mode='lines', line=dict(color='#48dbfb', width=2, dash='dot'),
                    name="Predicted"
                ))
            
            fig_hour.update_layout(
                template="plotly_dark",
                xaxis_title="Hour", yaxis_title="°C",
                height=300, margin=dict(l=0, r=0, t=20, b=0)
            )
            st.plotly_chart(fig_hour, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_right:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader(f"Yearly Heatmap: {year}")
            
            heatmap_data = df_daily.groupby(['Year', 'Month'])['Temp_C'].mean().reset_index()
            heatmap_pivot = heatmap_data.pivot(index='Year', columns='Month', values='Temp_C')
            
            fig_heatmap = px.imshow(
                heatmap_pivot.T, 
                labels=dict(x="Year", y="Month", color="Temp"),
                x=heatmap_pivot.index,
                y=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
                color_continuous_scale='RdYlBu_r', aspect="auto",
                template="plotly_dark"
            )
            fig_heatmap.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig_heatmap, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # GHG UI
    # ==============================
    elif atype == "ghg":
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader(f"Emissions Sources: {year}")
        df_y = df_daily[df_daily["Year"] == year]
        if not df_y.empty:
            df_long = df_y.melt(id_vars="Date", var_name="Source", value_name="Emissions", value_vars=["Energy", "Transport", "Industry", "Agriculture", "Waste"])
            fig = px.area(df_long, x="Date", y="Emissions", color="Source", template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # POLLUTION UI
    # ==============================
    elif atype == "pollution":
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.header("Air Quality Control")
        
        data_res = get_pollution_history(lat, lon)
        
        # Fallback
        if not data_res:
            st.warning("Live Sensors Offline. Simulation Active.")
            times = pd.date_range(start=datetime.now().replace(minute=0, second=0), periods=24, freq='h')
            base_aqi = 80
            curr_data = {"AQI": base_aqi, "PM2.5": base_aqi * 0.6, "PM10": base_aqi * 0.9, "NO2": 35, "O3": 40}
            df_hourly = pd.DataFrame({'Time': times})
            for pol in curr_data:
                df_hourly[pol] = curr_data[pol]
            data_res = {"current": curr_data, "hourly": df_hourly}

        curr = data_res['current']
        df = data_res['hourly']
        
        c1, c2, c3 = st.columns(3)
        c1.metric("AQI Index", f"{curr['AQI']:.0f}")
        c2.metric("PM2.5", f"{curr['PM2.5']:.1f} µg/m³")
        c3.metric("Ozone", f"{curr['O3']:.1f} µg/m³")

        fig_line = px.line(df, x="Time", y=['AQI', 'PM2.5', 'PM10'], template="plotly_dark")
        fig_line.update_layout(legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig_line, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # FUTURE UI
    # ==============================
    elif atype == "future":
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("AI Forecasting Model")
        
        model = LinearRegression()
        X = df_yearly["Year"].values.reshape(-1, 1)
        y = df_yearly["Avg_Temp"].values
        model.fit(X, y)
        
        future_years = np.array([[2024], [2025], [2026], [2027]])
        future_preds = model.predict(future_years)
        
        df_forecast = df_yearly.copy()
        future_df = pd.DataFrame({"Year": [2024, 2025, 2026, 2027], "Avg_Temp": future_preds})
        df_plot = pd.concat([df_forecast, future_df], ignore_index=True)
        
        fig = go.Figure()
        hist_data = df_plot[df_plot["Year"] <= 2023]
        fut_data = df_plot[df_plot["Year"] >= 2024]
        
        fig.add_trace(go.Scatter(x=hist_data["Year"], y=hist_data["Avg_Temp"], mode='lines+markers', name='Historical', line=dict(color='#3498db')))
        fig.add_trace(go.Scatter(x=fut_data["Year"], y=fut_data["Avg_Temp"], mode='lines+markers', name='AI Prediction', line=dict(color='#e74c3c', dash='dot')))
        
        fig.update_layout(template="plotly_dark", title="Temperature Projection (1996-2027)")
        st.plotly_chart(fig, use_container_width=True)
        st.info(f"AI predicts average temp of *{future_preds[-1]:.2f}°C* by 2027.")
        st.markdown('</div>', unsafe_allow_html=True)

# ---------------- MAIN APP ROUTER ----------------
init_session()

if st.session_state.page == 'welcome':
    render_welcome()
elif st.session_state.page == 'inputs':
    render_inputs()
elif st.session_state.page == 'categories':
    render_categories()
elif st.session_state.page == 'analysis':
    render_analysis()
else:
    st.session_state.page = 'welcome'
    st.rerun()