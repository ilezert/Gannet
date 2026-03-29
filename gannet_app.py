import streamlit as st
import gpxpy
import pandas as pd
import folium
from streamlit_folium import st_folium
import numpy as np # Para cálculos matemáticos
import plotly.express as px # Para la gráfica Pro

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Gannet - Surfski Performance v1.2", page_icon="🦅", layout="wide")

st.markdown("""
    <style>
        .stApp { background-color: #0F172A; color: white; } /* Fondo oscuro */
        .main-header { background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(10px); padding: 25px; border-radius: 12px; text-align: center; margin-bottom: 25px; border: 1px solid #334155; }
        .metric-card { background: rgba(30, 41, 59, 0.7); border: 1px solid #475569; padding: 20px; border-radius: 12px; text-align: center; box-shadow: 2px 2px 10px rgba(0,0,0,0.2); }
        .metric-card h3 { color: #94A3B8; margin-bottom: 5px; font-size: 1rem; text-transform: uppercase; }
        .metric-card h2 { color: #FBBF24; font-size: 2.8rem; margin: 0; font-weight: 800; } /* Dorado */
        .metric-card p { color: #38BDF8; margin: 0; font-size: 1.1rem; }
    </style>
""", unsafe_allow_html=True)

# --- CABECERA ---
st.markdown("<div class='main-header'><h1 style='margin:0; font-size: 3rem;'>🦅 GANNET</h1><p style='font-size:1.3rem; color:#38BDF8; margin:0;'>Surfski Performance Telemetry</p></div>", unsafe_allow_html=True)

# --- FUNCIÓN MATEMÁTICA: DISTANCIA GPS ---
def haversine_distance(lat1, lon1, lat2, lon2):
    # Radio de la Tierra en km
    R = 6371.0
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    delta_phi, delta_lambda = np.radians(lat2 - lat1), np.radians(lon2 - lon1)
    
    a = np.sin(delta_phi / 2)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(delta_lambda / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    return R * c

# --- CARGADOR DE ARCHIVOS ---
archivo_gpx = st.file_uploader("Sube tu archivo Suunto .gpx (Actividad)", type=["gpx"])

if archivo_gpx is not None:
    # 1. Leer el archivo GPX
    gpx = gpxpy.parse(archivo_gpx)
    
    # 2. Extraer los datos a una tabla
    puntos = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                puntos.append({
                    'Tiempo': point.time,
                    'Latitud': point.latitude,
                    'Longitud': point.longitude
                })
    
    # --- SISTEMA DE SEGURIDAD (ANTICRASH) ---
    if len(puntos) == 0:
        st.error("⚠️ ¡Alto ahí, patrón! Este archivo no tiene telemetría. Exporta la 'Actividad' real.")
    else:
        df = pd.DataFrame(puntos)
        df['Tiempo'] = pd.to_datetime(df['Tiempo']) # Asegurar formato tiempo
        
        if df['Tiempo'].isnull().all():
            st.error("⚠️ El archivo no tiene cronómetro (timestamps).")
        else:
            # ✅ MOTOR DE CÁLCULOS TÁCTICOS (v1.2)
            # Calcular diferencias de tiempo y distancia entre puntos
            df['diff_dist_km'] = 0.0
            df['diff_tiempo_seg'] = 0.0
            df['velocidad_kmh'] = 0.0
            
            for i in range(1, len(df)):
                # Distancia (Haversine)
                dist = haversine_distance(df.iloc[i-1]['Latitud'], df.iloc[i-1]['Longitud'], 
                                           df.iloc[i]['Latitud'], df.iloc[i]['Longitud'])
                
                # Tiempo (Segundos)
                tiempo = (df.iloc[i]['Tiempo'] - df.iloc[i-1]['Tiempo']).total_seconds()
                
                if tiempo > 0:
                    df.at[i, 'diff_dist_km'] = dist
                    df.at[i, 'diff_tiempo_seg'] = tiempo
                    # Calcular km/h
                    df.at[i, 'velocidad_kmh'] = (dist / tiempo) * 3600
            
            # Limpiar datos extraños (picos GPS raros)
            df = df[df['velocidad_kmh'] < 35] # Filtro de seguridad (ningún surfski va a >35kmh)
            
            # MÉTRICAS GENERALES
            distancia_total = df['diff_dist_km'].sum()
            duracion_total = df['Tiempo'].iloc[-1] - df['Tiempo'].iloc[0]
            vel_media = df['velocidad_kmh'][df['velocidad_kmh'] > 1.0].mean() # Media moviéndose a >1kmh
            vel_max = df['velocidad_kmh'].max()
            
            # --- DASHBOARD VISUAL PRO ---
            st.subheader("⏱️ Telemetría del Downwind")
            
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                st.markdown(f"<div class='metric-card'><h3>Distancia</h3><h2>{distancia_total:.2f}</h2><p>km</p></div>", unsafe_allow_html=True)
            with c2:
                # Formatear duración h:mm:ss
                horas, rem = divmod(duracion_total.total_seconds(), 3600)
                minutos, segundos = divmod(rem, 60)
                st.markdown(f"<div class='metric-card'><h3>Duración</h3><h2>{int(horas):02d}:{int(minutos):02d}</h2><p>h:mm</p></div>", unsafe_allow_html=True)
            with c3:
                st.markdown(f"<div class='metric-card'><h3>Vel. Media</h3><h2>{vel_media:.1f}</h2><p>km/h</p></div>", unsafe_allow_html=True)
            with c4:
                st.markdown(f"<div class='metric-card'><h3>Vel. Máxima</h3><h2>{vel_max:.1f}</h2><p>km/h 🔥</p></div>", unsafe_allow_html=True)

            # --- MAPA SATÉLITE ---
            st.divider()
            st.subheader("🗺️ Trazado Satélite")
            
            centro_lat = df['Latitud'].mean()
            centro_lon = df['Longitud'].mean()
            m = folium.Map(location=[centro_lat, centro_lon], zoom_start=13)
            
            # Fondo satélite limpio
            folium.TileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Esri', name='Satélite').add_to(m)
            
            coordenadas = list(zip(df['Latitud'], df['Longitud']))
            folium.PolyLine(coordenadas, color="#FBBF24", weight=5, opacity=0.9).add_to(m) # Línea dorada
            
            folium.Marker(coordenadas[0], popup="Salida", icon=folium.Icon(color="green", icon="play")).add_to(m)
            folium.Marker(coordenadas[-1], popup="Llegada", icon=folium.Icon(color="red", icon="flag")).add_to(m)
            
            st_folium(m, width="100%", height=450, key="mapa_gannet")

            # --- GRÁFICA DE VELOCIDAD PRO (PLOTLY) ---
            st.subheader("📈 Análisis de Velocidad")
            
            # Creamos la gráfica interactiva
            fig = px.line(df, x='Tiempo', y='velocidad_kmh', title="Evolución de Velocidad (km/h)",
                          labels={'Tiempo': 'Hora', 'velocidad_kmh': 'Velocidad (km/h)'})
            
            # Estilo Pro oscuro para la gráfica
            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font_color='white',
                xaxis=dict(showgrid=False),
                yaxis=dict(gridcolor='#334155')
            )
            # Línea dorada
            fig.update_traces(line_color='#FBBF24')
            
            st.plotly_chart(fig, use_container_width=True)

else:
    st.info("👋 Esperando telemetría... Exporta tu última sesión real de Surfski desde la app de Suunto y súbela aquí.")
