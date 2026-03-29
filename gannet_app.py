import streamlit as st
import gpxpy
import pandas as pd
import plotly.express as px
import folium
from streamlit_folium import st_folium

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Gannet - Surfski Performance", page_icon="🦅", layout="wide")

st.markdown("""
    <style>
        .main-header { background-color: #0F172A; color: white; padding: 20px; border-radius: 12px; text-align: center; margin-bottom: 20px; }
        .metric-box { background-color: #F8FAFC; border-left: 5px solid #0EA5E9; padding: 15px; border-radius: 8px; box-shadow: 2px 2px 5px rgba(0,0,0,0.05); }
    </style>
""", unsafe_allow_html=True)

# --- CABECERA ---
st.markdown("<div class='main-header'><h1>🦅 GANNET</h1><p style='font-size:1.2rem; color:#38BDF8;'>Surfski Performance Telemetry</p></div>", unsafe_allow_html=True)

# --- CARGADOR DE ARCHIVOS ---
st.subheader("⏱️ Sube tu sesión de Suunto")
archivo_gpx = st.file_uploader("Sube tu archivo .gpx aquí", type=["gpx"])

if archivo_gpx is not None:
    # 1. Leer el archivo GPX
    gpx = gpxpy.parse(archivo_gpx)
    
    # 2. Extraer los datos a una tabla (Pandas)
    puntos = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                puntos.append({
                    'Tiempo': point.time,
                    'Latitud': point.latitude,
                    'Longitud': point.longitude,
                    'Elevacion': point.elevation
                })
    
    df_entreno = pd.DataFrame(puntos)
    
    # 3. Mostrar resumen rápido
    st.success(f"✅ ¡Sesión cargada con éxito! {len(df_entreno)} puntos de telemetría analizados.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"<div class='metric-box'><b>Inicio:</b> {df_entreno['Tiempo'].iloc[0].strftime('%d/%m/%Y %H:%M')}</div>", unsafe_allow_html=True)
    with col2:
        st.markdown(f"<div class='metric-box'><b>Fin:</b> {df_entreno['Tiempo'].iloc[-1].strftime('%d/%m/%Y %H:%M')}</div>", unsafe_allow_html=True)

    # 4. Dibujar el track en el mapa
    st.subheader("🗺️ Track de la sesión")
    
    # Centrar el mapa en el punto medio del entreno
    centro_lat = df_entreno['Latitud'].mean()
    centro_lon = df_entreno['Longitud'].mean()
    
    m = folium.Map(location=[centro_lat, centro_lon], zoom_start=13)
    folium.TileLayer('https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Esri').add_to(m)
    
    # Dibujar la línea de la ruta
    coordenadas = list(zip(df_entreno['Latitud'], df_entreno['Longitud']))
    folium.PolyLine(coordenadas, color="#38BDF8", weight=4, opacity=0.8).add_to(m)
    
    # Marcar Inicio y Fin
    folium.Marker(coordenadas[0], popup="Salida", icon=folium.Icon(color="green", icon="play")).add_to(m)
    folium.Marker(coordenadas[-1], popup="Llegada", icon=folium.Icon(color="red", icon="stop")).add_to(m)
    
    st_folium(m, width="100%", height=400)

else:
    st.info("👋 Esperando datos... Exporta tu última sesión de Surfski desde la app de Suunto en formato .gpx y súbela aquí.")
