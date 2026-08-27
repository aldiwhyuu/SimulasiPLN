"""
app.py
Streamlit App - Nowcasting Inflow & Simulasi Q_Total_MUARA Waduk Cirata

Memakai 5 model XGBoost asli (skema horizon h+3 jam seragam, hasil training
pipeline resmi tim WHS PLN Nusantara Power UP Cirata) yang di-load langsung
lewat library xgboost - tidak ada porting/reimplementasi model, sehingga
prediksi persis sama dengan hasil evaluasi di pipeline aslinya.

Cara jalan lokal:
    pip install -r requirements.txt
    streamlit run app.py

Cara deploy:
    1. Push folder ini ke GitHub repo (public atau private).
    2. Buka https://share.streamlit.io -> New app -> pilih repo & app.py.
    3. Selesai, dapat link publik.
"""

import os
import numpy as np
import pandas as pd
import streamlit as st
import xgboost as xgb
import altair as alt

from config import (
    SUBDAS_LIST, FEATURE_COLUMNS, MODEL_DIR, HORIZON_JAM,
    PRESET_SCENARIOS, LUAS_WADUK_M2, KAPASITAS_AKTIF_M3, KAPASITAS_TOTAL_M3,
    SAFETY_LAYER_MULTIPLIER,
)
from routing import compute_arrivals, build_q_total_timeline, estimate_delta_h_rate


st.set_page_config(page_title="Nowcasting Waduk Cirata", layout="wide")


@st.cache_resource
def load_models():
    """Load 5 model XGBoost asli dari folder models/. Di-cache supaya tidak
    reload tiap kali user interaksi dengan widget."""
    models = {}
    
    # Ambil folder tempat file app.py ini berada
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Gabungkan base_dir dengan MODEL_DIR agar path-nya absolut dan tepat
    model_folder = os.path.join(base_dir, MODEL_DIR) if not os.path.isabs(MODEL_DIR) else MODEL_DIR

    for sd in SUBDAS_LIST:
        path = os.path.join(model_folder, f"xgb_{sd}.json")
        m = xgb.XGBRegressor()
        m.load_model(path)
        models[sd] = m
    return models


def predict_all(models: dict, inputs: dict) -> dict:
    """inputs: {subdas: {feature: value}} -> {subdas: debit_pred_m3s}"""
    preds = {}
    for sd in SUBDAS_LIST:
        x = pd.DataFrame([inputs[sd]])[FEATURE_COLUMNS]
        pred = models[sd].predict(x)[0]
        preds[sd] = max(0.0, float(pred))
    return preds


def init_session_state():
    if "inputs" not in st.session_state:
        st.session_state.inputs = {
            sd: dict(PRESET_SCENARIOS["Normal"][sd]) for sd in SUBDAS_LIST
        }


def apply_preset(name: str):
    for sd in SUBDAS_LIST:
        st.session_state.inputs[sd] = dict(PRESET_SCENARIOS[name][sd])


def status_badge(status: str) -> str:
    color = {"NORMAL": "green", "WASPADA": "orange", "AWAS": "red"}[status]
    return f":{color}[**{status}**]"


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

init_session_state()

st.title("Nowcasting Inflow & Simulasi Waduk Cirata")
st.caption(
    "Model XGBoost asli (horizon h+3 jam, 5 sub-DAS) + routing travel time ke "
    "MUARA + agregasi Q_Total_MUARA. Saguling & neraca outflow masih berupa "
    "input skenario/estimasi - lihat catatan keterbatasan di bagian bawah."
)

models = load_models()

# --- Sidebar: kontrol global ---
with st.sidebar:
    st.header("Kontrol simulasi")

    regime = st.radio(
        "Rezim aliran (untuk travel time ke MUARA)",
        options=["kering", "transisi", "basah"],
        index=1,
        help="Menentukan kecepatan aliran sungai yang dipakai untuk estimasi "
             "travel time AWLR -> MUARA. Idealnya nanti dipilih otomatis dari "
             "besaran debit, saat ini masih manual.",
    )

    st.divider()
    st.subheader("Saguling (input skenario)")
    saguling_debit = st.number_input(
        "Debit outflow Saguling saat ini (m3/s)",
        min_value=0.0, max_value=1000.0, value=140.0, step=5.0,
        help="Release Saguling adalah keputusan operasional PLN (bukan hasil "
             "limpasan alami), sehingga TIDAK diprediksi dengan ML - masukkan "
             "sesuai skenario/jadwal operasi. Jarak & travel time Saguling->Cirata "
             "belum tersedia datanya, sehingga kontribusi ini diasumsikan masuk "
             "langsung ke MUARA sejak T+0 (perlu diperbaiki begitu data tersedia).",
    )

    st.divider()
    st.subheader("Preset skenario input hujan/WL")
    preset_cols = st.columns(3)
    for i, name in enumerate(PRESET_SCENARIOS.keys()):
        if preset_cols[i].button(name, use_container_width=True):
            apply_preset(name)

# --- Input per sub-DAS ---
st.subheader("1. Input fitur per sub-DAS (kondisi sensor saat ini, T+0)")
input_cols = st.columns(5)
for i, sd in enumerate(SUBDAS_LIST):
    with input_cols[i]:
        st.markdown(f"**{sd}**")
        for feat, label, step in [
            ("ARR_1h", "ARR 1h (mm)", 0.5),
            ("ARR_6h", "ARR 6h (mm)", 1.0),
            ("ARR_24h", "ARR 24h (mm)", 1.0),
            ("Water_Level", "Water level (cm)", 1.0),
            ("Rate_of_Rise", "Rate of rise (cm/jam)", 0.5),
        ]:
            st.session_state.inputs[sd][feat] = st.number_input(
                label, value=float(st.session_state.inputs[sd][feat]),
                step=step, key=f"{sd}_{feat}", format="%.2f",
            )

run = st.button("Jalankan prediksi & simulasi", type="primary", use_container_width=True)

if run:
    preds = predict_all(models, st.session_state.inputs)
    arrivals = compute_arrivals(preds, regime)

    st.subheader("2. Prediksi debit per sub-DAS (di titik AWLR, horizon h+3 jam)")

    display_df = arrivals.copy()
    display_df["Status"] = display_df["status"].apply(status_badge)
    display_df["Debit prediksi (m3/s)"] = display_df["debit_pred"].round(2)
    display_df["Travel time ke MUARA (jam)"] = display_df["travel_time_jam"].round(2)
    display_df["Waktu tiba di MUARA (T+jam)"] = display_df["waktu_tiba_jam"].round(2)

    any_extreme = arrivals["is_extreme"].any()
    if any_extreme:
        extreme_list = arrivals.loc[arrivals["is_extreme"], "subdas"].tolist()
        st.warning(
            f"Safety layer: prediksi untuk {', '.join(extreme_list)} melebihi "
            f"{SAFETY_LAYER_MULTIPLIER:.0f}x ambang proxy rekor historis. "
            "Verifikasi manual disarankan sebelum dipakai sebagai dasar "
            "keputusan operasional - lihat catatan safety layer di bawah."
        )

    st.dataframe(
        display_df[[
            "subdas", "Debit prediksi (m3/s)", "Status",
            "Travel time ke MUARA (jam)", "Waktu tiba di MUARA (T+jam)",
        ]].rename(columns={"subdas": "Sub-DAS"}),
        hide_index=True, use_container_width=True,
    )

    st.subheader("3. Agregasi Q_Total_MUARA (proyeksi 24 jam ke depan)")
    st.caption(
        "Tiap kontribusi sub-DAS masuk ke total begitu tiba di MUARA (step "
        "function, konsisten dengan mekanisme replace-bukan-accumulate). "
        "Saguling ditambahkan konstan sejak T+0 (lihat keterbatasan di sidebar)."
    )

    timeline = build_q_total_timeline(arrivals, saguling_debit, max_jam=24.0, step_jam=0.25)

    chart = alt.Chart(timeline).mark_line(color="#0F6E56").encode(
        x=alt.X("jam", title="Jam ke depan (T+jam)"),
        y=alt.Y("Q_Total_MUARA", title="Q_Total_MUARA (m3/s)"),
        tooltip=[alt.Tooltip("jam", title="T+jam", format=".2f"),
                 alt.Tooltip("Q_Total_MUARA", title="Q total (m3/s)", format=".1f")],
    ).properties(height=320)
    st.altair_chart(chart, use_container_width=True)

    q_now = timeline["Q_Total_MUARA"].iloc[0]
    q_peak = timeline["Q_Total_MUARA"].max()
    jam_peak = timeline.loc[timeline["Q_Total_MUARA"].idxmax(), "jam"]

    m1, m2, m3 = st.columns(3)
    m1.metric("Q_Total_MUARA saat ini (T+0)", f"{q_now:.1f} m3/s")
    m2.metric("Q_Total_MUARA puncak (proyeksi 24 jam)", f"{q_peak:.1f} m3/s",
               f"di T+{jam_peak:.2f} jam")
    m3.metric("Laju kenaikan muka air (sesaat, inflow-only)",
               f"{estimate_delta_h_rate(q_peak)*100:.2f} cm/jam")

    st.info(
        "Laju kenaikan muka air di atas dihitung dari Q_Total_MUARA / luas "
        "permukaan waduk (62 km2, dianggap konstan) - **belum dikurangi "
        "outflow turbin & spillway** karena data outflow belum tersedia. "
        "Angka ini adalah estimasi kontribusi inflow terhadap kenaikan, bukan "
        "prediksi ketinggian waduk yang sebenarnya."
    )

else:
    st.info("Atur input di atas (atau pakai preset di sidebar), lalu klik **Jalankan prediksi & simulasi**.")


st.divider()
with st.expander("Catatan keterbatasan & asumsi (baca sebelum dipakai untuk keputusan operasional)"):
    st.markdown(f"""
- **Model**: 5 model XGBoost asli, skema horizon **h+3 jam seragam** (bukan basis Time of Concentration) -
  dipilih karena recall AWAS jauh lebih tinggi di semua sub-DAS meski lead time lebih pendek.
- **Saguling**: bukan hasil prediksi ML - release Saguling adalah keputusan operasional PLN, dimasukkan
  sebagai input skenario manual. Jarak & travel time Saguling ke Cirata belum tersedia datanya, sehingga
  kontribusinya diasumsikan masuk instan ke MUARA (T+0) - ini penyederhanaan yang perlu diperbaiki begitu
  data jarak & kecepatan aliran segmen Saguling-Cirata tersedia.
- **Neraca deltaH**: yang ditampilkan hanya estimasi laju kenaikan dari sisi **inflow saja**. Data outflow
  (release turbin + spillway) belum tersedia, sehingga ini BUKAN prediksi ketinggian muka air waduk yang
  sebenarnya.
- **Luas permukaan waduk**: dipakai nilai konstan 62 km2 (kapasitas total {KAPASITAS_TOTAL_M3/1e9:.3f} miliar m3,
  kapasitas aktif {KAPASITAS_AKTIF_M3/1e6:.0f} juta m3). Luas riil berubah tergantung elevasi - untuk estimasi
  presisi tinggi perlu kurva elevasi-luas-volume, bukan angka tunggal.
- **Safety layer**: ambang "ekstrem" saat ini memakai proxy dari nilai maksimum di test set (BUKAN rekor
  resmi PLN). Ganti `PROXY_REKOR_HISTORIS` di `config.py` begitu ada angka rekor resmi.
- **Threshold status Cilaku & Cisokan**: sudah versi terkalibrasi ulang tim (bukan tabel PLN asli yang
  chronic AWAS) - masih menunggu klarifikasi resmi ke PLN.
- **Rezim aliran**: dipilih manual oleh user saat ini, idealnya otomatis mengikuti besaran debit hasil
  prediksi (interpolasi log-linear terhadap threshold status) seperti dirancang di log KP.
""")
