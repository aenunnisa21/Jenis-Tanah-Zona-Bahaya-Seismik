import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from scipy.interpolate import griddata

# Konfigurasi Halaman Utama Streamlit
st.set_page_config(page_title="Zonasi Bahaya Mikrotremor", layout="wide")

st.title("🗺️ Dashboard Geofisika: Klasifikasi Tanah & Zonasi Bahaya Seismik")
st.write("Aplikasi analisis mikrotremor dengan fitur otomatis nomor stasiun, base map satelit, dan ekspor peta.")

# ==========================================
# 📁 1. INPUT DATA CSV
# ==========================================
st.header("📁 Input Data")
uploaded_file = st.file_uploader("Upload File CSV Data Mikrotremor Anda", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    st.success("Data berhasil diunggah!")
else:
    st.info("Menggunakan data simulasi (Dummy). Silakan upload CSV Anda untuk data riil.")
    np.random.seed(42)
    n_points = 10
    x_dummy = np.random.uniform(110.392, 110.395, n_points)
    y_dummy = np.random.uniform(-7.785, -7.783, n_points)
    f0_dummy = np.random.uniform(0.8, 5.0, n_points)
    a0_dummy = np.random.uniform(1.5, 6.0, n_points)
    kg_dummy = (a0_dummy**2) / f0_dummy
    tg_dummy = 1 / f0_dummy
    df = pd.DataFrame({'X': x_dummy, 'Y': y_dummy, 'A0': a0_dummy, 'f0': f0_dummy, 'Kg': kg_dummy, 'Tg': tg_dummy})

# ==========================================
# ⚙️ 2. SIDEBAR CONTROL PANEL & MAPPING
# ==========================================
st.sidebar.header("⚙️ Pemetaan Kolom CSV")
col_x = st.sidebar.selectbox("Kolom Koordinat X (Easting/Bujur)", df.columns, index=0)
col_y = st.sidebar.selectbox("Kolom Koordinat Y (Northing/Lintang)", df.columns, index=1)
col_tg = st.sidebar.selectbox("Kolom Periode Dominan (Tg)", df.columns, index=5 if 'Tg' in df.columns else 0)
col_kg = st.sidebar.selectbox("Kolom Kerentanan Seismik (Kg)", df.columns, index=4 if 'Kg' in df.columns else 0)

st.sidebar.header("🔄 Resolusi Peta")
grid_res = st.sidebar.slider("Resolusi Grid Interpolasi Kontur", min_value=20, max_value=100, value=60, step=10)
cmap_option = st.sidebar.selectbox("Skala Warna Peta Kontur", ["Jet", "Turbo", "Rainbow", "Viridis"], index=0)

# ==========================================
# 🧠 3. LOGIKA KLASIFIKASI & PENOMORAN OTOMATIS
# ==========================================
def klasifikasi_tanah_kanai(tg):
    if tg < 0.1: return "Tipe I (Batuan Keras / Hard Rock)"
    elif 0.1 <= tg < 0.2: return "Tipe II (Tanah Keras / Stiff Soil)"
    elif 0.2 <= tg < 0.4: return "Tipe III (Tanah Sedang / Medium Soil)"
    else: return "Tipe IV (Tanah Lunak / Soft Soil)"

def klasifikasi_bahaya_seismik(kg):
    if kg < 5.0: return "Rendah"
    elif 5.0 <= kg < 10.0: return "Sedang"
    elif 10.0 <= kg < 20.0: return "Tinggi"
    else: return "Sangat Tinggi"

df['Jenis_Tanah'] = df[col_tg].apply(klasifikasi_tanah_kanai)
df['Zona_Bahaya'] = df[col_kg].apply(klasifikasi_bahaya_seismik)
df['No_Titik'] = [str(i) for i in range(1, len(df) + 1)]

st.subheader("📋 Preview Hasil Klasifikasi Tabel Data")
st.dataframe(df.head(10), use_container_width=True)

# ==========================================
# 📊 4. STATISTIK RINGKASAN
# ==========================================
st.header("📈 Analisis Statistik Wilayah")
col_stat1, col_stat2 = st.columns(2)
with col_stat1:
    fig_pie_tanah = px.pie(df, names='Jenis_Tanah', hole=0.3, color_discrete_sequence=px.colors.qualitative.Pastel)
    st.plotly_chart(fig_pie_tanah, use_container_width=True)
with col_stat2:
    fig_pie_bahaya = px.pie(df, names='Zona_Bahaya', hole=0.3, color_discrete_sequence=px.colors.qualitative.Set2)
    st.plotly_chart(fig_pie_bahaya, use_container_width=True)

# ==========================================
# 🗺️ 5. INTERPOLASI & PEMETAAN KONTUR 2D
# ==========================================
st.header("🗺️ Peta Zonasi Spasial 2D")

x_min, x_max = float(df[col_x].min()), float(df[col_x].max())
y_min, y_max = float(df[col_y].min()), float(df[col_y].max())
xi = np.linspace(x_min, x_max, grid_res)
yi = np.linspace(y_min, y_max, grid_res)
X, Y = np.meshgrid(xi, yi)
points = df[[col_x, col_y]].values

tab1, tab2 = st.tabs(["Peta Jenis Tanah (Satelit Basemap)", "Peta Kontur Tingkat Bahaya Seismik (Kg)"])

with tab1:
    st.subheader("🗺️ Peta Distribusi Jenis Tanah (Kanai, 1983) + Satelit")
    
    fig_map_tanah = px.scatter_mapbox(
        df, lat=col_y, lon=col_x, 
        color='Jenis_Tanah',
        text='No_Titik', 
        zoom=14
    )
    
    fig_map_tanah.update_traces(
        mode='markers+text', 
        textposition='top center',
        textfont=dict(size=13, color='black'),
        marker=dict(size=14)
    )
    
    fig_map_tanah.update_layout(
        mapbox=dict(
            style="white-bg",
            layers=[{
                "below": 'traces',
                "sourcetype": "raster",
                "source": ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"]
            }],
            center=dict(lat=df[col_y].mean(), lon=df[col_x].mean()),
        ),
        height=600,
        margin=dict(l=0, r=0, t=30, b=0)
    )
    st.plotly_chart(fig_map_tanah, use_container_width=True)
    
    # --- FITUR BARU: TOMBOL DOWNLOAD PETA 1 ---
    html_tanah_bytes = fig_map_tanah.to_html(include_plotlyjs='cdn').encode('utf-8')
    st.download_button(
        label="📥 Download Gambar Peta Satelit Jenis Tanah (.html)",
        data=html_tanah_bytes,
        file_name="Peta_Satelit_Jenis_Tanah.html",
        mime="text/html",
        use_container_width=True
    )

with tab2:
    st.subheader("🗺️ Peta Kontur Nilai Indeks Kerentanan Seismik (Kg)")
    
    kg_values = df[col_kg].values
    grid_kg = griddata(points, kg_values, (X, Y), method='linear')
    grid_kg_nearest = griddata(points, kg_values, (X, Y), method='nearest')
    grid_kg = np.where(np.isnan(grid_kg), grid_kg_nearest, grid_kg)
    
    fig_map_kg = go.Figure()
    fig_map_kg.add_trace(go.Contour(
        x=xi, y=yi, z=grid_kg,
        colorscale=cmap_option,
        line_showlines=True,
        contours_coloring='heatmap',
        colorbar=dict(title=dict(text="Nilai Kg", side="top"))
    ))
    
    fig_map_kg.add_trace(go.Scatter(
        x=df[col_x], y=df[col_y], 
        mode='markers+text',
        text=df['No_Titik'],
        textposition="top center",
        textfont=dict(size=11, color='black'),
        marker=dict(size=7, color='white', line=dict(width=1, color='black')),
        name='Titik Pengukuran'
    ))
    
    fig_map_kg.update_layout(xaxis_title="Longitude (X)", yaxis_title="Latitude (Y)", height=600, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_map_kg, use_container_width=True)
    
    # --- FITUR BARU: TOMBOL DOWNLOAD PETA 2 ---
    html_kg_bytes = fig_map_kg.to_html(include_plotlyjs='cdn').encode('utf-8')
    st.download_button(
        label="📥 Download Gambar Peta Kontur Seismik Kg (.html)",
        data=html_kg_bytes,
        file_name="Peta_Kontur_Kerentanan_Seismik.html",
        mime="text/html",
        use_container_width=True
    )

# ==========================================
# 📥 6. EKSPOR DATA DATA MENTAH
# ==========================================
st.header("📥 Export Data Tabel Hasil Analisis")
csv_output = df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="💾 Klik di Sini untuk Mengunduh File CSV Tabel Analisis",
    data=csv_output, file_name="Hasil_Analisis_Mikrotremor_UAS.csv", mime="text/csv", use_container_width=True
)
