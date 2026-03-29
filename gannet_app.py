import streamlit as st
import gpxpy
import pandas as pd
import folium
from streamlit_folium import st_folium
import numpy as np
import plotly.express as px

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Gannet - Modo Competición", page_icon="🦅", layout="wide")

st.markdown("""
    <style>
        .stApp { background-color: #0F172A; color: white; }
        .main-header { background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(10px); padding: 25px; border-radius: 12px; text-align: center; margin-bottom: 25px; border: 1px solid #334155; }
        .metric-card { background: rgba(30, 41, 59, 0.7); border: 1px solid #475569; padding: 15px; border-radius: 12px; text-align: center; box-shadow: 2px 2px 10px rgba(0,0,0,0.2); }
        .metric-card h3 { color: #94A3B8; margin-bottom: 5px; font-size: 0.9rem; text-transform: uppercase; }
        .metric-card h2 { font-size: 2.2rem; margin: 0; font-weight: 800; }
        .metric-card p { margin: 0; font-size: 1rem; }
        .color-a { color: #FBBF24; } /* Dorado para Sesión A */
        .color-b { color: #0EA5E9; } /* Cian para Sesión B */
    </style>
""", unsafe_allow_html=True)

st.markdown("<div class='main-header'><h1 style='margin:0; font-size: 3rem;'>🦅 GANNET v1.3</h1><p style='font-size:1.3rem; color:#38BDF8; margin:0;'>Duelo de Downwinds (A vs B)</p></div>", unsafe_allow_html=True)

# --- MATEMÁTICAS ---
def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    delta_phi, delta_lambda = np.radians(lat2 - lat1), np.radians(lon2 - lon1)
    a = np.sin(delta_phi / 2)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(delta_lambda / 2)**2
    return R * (2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a)))

# --- MOTOR DE PROCESAMIENTO GPX ---
def procesar_gpx(archivo, nombre_sesion):
    gpx = gpxpy.parse(archivo)
    puntos = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                puntos.append({'Tiempo': point.time, 'Latitud': point.latitude, 'Longitud': point.longitude})
    
    if len(puntos) == 0: return None
    
    df = pd.DataFrame(puntos)
    df['Tiempo'] = pd.to_datetime(df['Tiempo'])
    if df['Tiempo'].isnull().all(): return None
    
    df['diff_dist_km'] = 0.0
    df['velocidad_kmh'] = 0.0
    
    for i in range(1, len(df)):
        dist = haversine_distance(df.iloc[i-1]['Latitud'], df.iloc[i-1]['Longitud'], df.iloc[i]['Latitud'], df.iloc[i]['Longitud'])
        tiempo = (df.iloc[i]['Tiempo'] - df.iloc[i-1]['Tiempo']).total_seconds()
        
        if tiempo > 0:
            df.at[i, 'diff_dist_km'] = dist
            df.at[i, 'velocidad_kmh'] = (dist / tiempo) * 3600
            
    # Filtro anticrash de GPS
    df = df[df['velocidad_kmh'] < 35]
    
    # Acumulamos la distancia para poder comparar perfiles
    df['distancia_acumulada_km'] = df['diff_dist_km'].cumsum()
    df['Sesión'] = nombre_sesion
    
    # Métricas
    distancia = df['diff_dist_km'].sum()
    duracion = (df['Tiempo'].iloc[-1] - df['Tiempo'].iloc[0]).total_seconds()
    vel_med = df['velocidad_kmh'][df['velocidad_kmh'] > 1.0].mean()
    vel_max = df['velocidad_kmh'].max()
    
    return df, distancia, duracion, vel_med, vel_max

# --- INTERFAZ DE CARGA DUAL ---
col_up1, col_up2 = st.columns(2)
with col_up1:
    archivo_a = st.file_uploader("🟡 Sesión A (Referencia)", type=["gpx"])
with col_up2:
    archivo_b = st.file_uploader("🔵 Sesión B (Comparativa)", type=["gpx"])

if archivo_a and archivo_b:
    with st.spinner('Analizando hidrodinámica de ambas sesiones...'):
        res_a = procesar_gpx(archivo_a, "Sesión A (Dorado)")
        res_b = procesar_gpx(archivo_b, "Sesión B (Cian)")
        
        if res_a and res_b:
            df_a, dist_a, dur_a, med_a, max_a = res_a
            df_b, dist_b, dur_b, med_b, max_b = res_b
            
            # --- PANEL DE COMPARACIÓN ---
            st.subheader("⚖️ Cuadro de Mandos Comparativo")
            
            # Helper para formatear tiempo
            def fmt_tiempo(segs):
                h, r = divmod(segs, 3600)
                m, s = divmod(r, 60)
                return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(f"<div class='metric-card'><h3>Distancia (km)</h3><h2 class='color-a'>{dist_a:.2f}</h2><h2 class='color-b' style='font-size:1.5rem;'>{dist_b:.2f}</h2></div>", unsafe_allow_html=True)
            with c2:
                st.markdown(f"<div class='metric-card'><h3>Tiempo</h3><h2 class='color-a'>{fmt_tiempo(dur_a)}</h2><h2 class='color-b' style='font-size:1.5rem;'>{fmt_tiempo(dur_b)}</h2></div>", unsafe_allow_html=True)
            with c3:
                st.markdown(f"<div class='metric-card'><h3>Vel. Media (km/h)</h3><h2 class='color-a'>{med_a:.1f}</h2><h2 class='color-b' style='font-size:1.5rem;'>{med_b:.1f}</h2></div>", unsafe_allow_html=True)
            with c4:
                st.markdown(f"<div class='metric-card'><h3>Vel. Máx (km/h)</h3><h2 class='color-a'>{max_a:.1f}</h2><h2 class='color-b' style='font-size:1.5rem;'>{max_b:.1f}</h2></div>", unsafe_allow_html=True)

            st.divider()
            
            # --- GRÁFICA DE DUELO (Velocidad vs Kilómetro) ---
            st.subheader("📈 Duelo de Ritmos: Velocidad por Kilómetro")
            df_total = pd.concat([df_a, df_b])
            
            fig = px.line(df_total, x='distancia_acumulada_km', y='velocidad_kmh', color='Sesión',
                          color_discrete_map={"Sesión A (Dorado)": "#FBBF24", "Sesión B (Cian)": "#0EA5E9"})
            
            fig.update_layout(
                template='plotly_dark', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                xaxis_title="Kilómetro del Recorrido (km)", yaxis_title="Velocidad (km/h)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig, use_container_width=True)

            # --- MAPA DUAL ---
            st.subheader("🗺️ Trazados en el Mar")
            centro_lat = df_a['Latitud'].mean()
            centro_lon = df_a['Longitud'].mean()
            m = folium.Map(location=[centro_lat, centro_lon], zoom_start=13)
            folium.TileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Esri').add_to(m)
            
            # Track A (Dorado)
            folium.PolyLine(list(zip(df_a['Latitud'], df_a['Longitud'])), color="#FBBF24", weight=5, opacity=0.8, popup="Sesión A").add_to(m)
            # Track B (Cian)
            folium.PolyLine(list(zip(df_b['Latitud'], df_b['Longitud'])), color="#0EA5E9", weight=5, opacity=0.8, popup="Sesión B").add_to(m)
            
            st_folium(m, width="100%", height=500)
            
        else:
            st.error("Ha habido un problema leyendo uno de los archivos. Asegúrate de que ambos sean exportaciones de 'Actividad'.")
else:
    st.info("👋 Sube dos entrenamientos de Suunto (.gpx) para empezar el duelo.")
