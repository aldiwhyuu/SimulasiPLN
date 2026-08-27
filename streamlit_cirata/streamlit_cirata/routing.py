"""
routing.py
Logika status classification, travel time ke MUARA, dan agregasi Q_Total_MUARA
time-aligned. Terpisah dari app.py supaya logikanya bisa dites/dipakai ulang
independen dari UI Streamlit.
"""

import numpy as np
import pandas as pd

from config import (
    SUBDAS_LIST, TRAVEL_TIME_JAM, THRESHOLD_PLN, HORIZON_JAM,
    PROXY_REKOR_HISTORIS, SAFETY_LAYER_MULTIPLIER, LUAS_WADUK_M2,
)


def classify_status(debit: float, subdas: str) -> str:
    """Klasifikasikan debit ke status NORMAL/WASPADA/AWAS sesuai tabel PLN."""
    th = THRESHOLD_PLN[subdas]
    for status in ("NORMAL", "WASPADA", "AWAS"):
        lo, hi = th[status]
        if lo <= debit <= hi:
            return status
    return "AWAS"


def check_safety_layer(debit_pred: float, subdas: str):
    """
    Rule-based safety layer sederhana: kalau prediksi ML melebihi N x proxy
    rekor historis, tandai sebagai butuh verifikasi manual (bukan otomatis
    dipercaya penuh) - sesuai konsep hybrid ML + rule di log KP Bagian 9.
    Catatan: PROXY_REKOR_HISTORIS berasal dari nilai maksimum test set, BUKAN
    rekor resmi PLN - ganti begitu ada angka resmi.
    """
    proxy_rekor = PROXY_REKOR_HISTORIS[subdas]
    ambang = proxy_rekor * SAFETY_LAYER_MULTIPLIER
    is_extreme = debit_pred > ambang
    return {
        "is_extreme": is_extreme,
        "ambang_ekstrem": ambang,
        "proxy_rekor": proxy_rekor,
    }


def travel_time_jam(subdas: str, regime: str) -> float:
    """Travel time (jam) dari AWLR ke MUARA untuk sub-DAS & rezim tertentu."""
    return TRAVEL_TIME_JAM[subdas][regime]


def waktu_tiba_jam(subdas: str, regime: str) -> float:
    """Total waktu dari jam sensor sampai tiba di MUARA (horizon + travel time)."""
    return HORIZON_JAM + travel_time_jam(subdas, regime)


def compute_arrivals(predictions: dict, regime: str) -> pd.DataFrame:
    """
    predictions: dict {subdas: debit_pred_m3s}
    Return DataFrame dengan kolom: subdas, debit_pred, status, travel_time_jam,
    waktu_tiba_jam (relatif terhadap jam sensor T+0), safety_flag.
    """
    rows = []
    for sd in SUBDAS_LIST:
        debit = predictions[sd]
        safety = check_safety_layer(debit, sd)
        rows.append({
            "subdas": sd,
            "debit_pred": debit,
            "status": classify_status(debit, sd),
            "travel_time_jam": travel_time_jam(sd, regime),
            "waktu_tiba_jam": waktu_tiba_jam(sd, regime),
            "is_extreme": safety["is_extreme"],
            "ambang_ekstrem": safety["ambang_ekstrem"],
        })
    return pd.DataFrame(rows)


def build_q_total_timeline(arrivals_df: pd.DataFrame, saguling_debit: float,
                            max_jam: float = 24.0, step_jam: float = 0.25) -> pd.DataFrame:
    """
    Bangun deret waktu Q_Total_MUARA(t) untuk t = 0..max_jam, step_jam.
    Setiap sub-DAS berkontribusi debit_pred begitu t >= waktu_tiba_jam-nya
    (step function, bukan pulsa - merepresentasikan debit yang menetap sampai
    ada update baru, konsisten dengan model "replace bukan accumulate" yang
    sudah didiskusikan).
    Saguling ditambahkan konstan sejak t=0 (belum ada data travel time
    Saguling->Cirata, jadi diasumsikan kontribusi langsung/instan - keterbatasan
    yang perlu didokumentasikan).
    """
    t_values = np.arange(0, max_jam + step_jam, step_jam)
    q_total = []
    for t in t_values:
        total = saguling_debit
        for _, row in arrivals_df.iterrows():
            if t >= row["waktu_tiba_jam"]:
                total += row["debit_pred"]
        q_total.append(total)
    return pd.DataFrame({"jam": t_values, "Q_Total_MUARA": q_total})


def estimate_delta_h_rate(q_total_m3s: float) -> float:
    """
    Estimasi laju kenaikan tinggi muka air waduk SESAAT (m/jam), dari sisi
    inflow saja (belum dikurangi outflow turbin+spillway - data outflow belum
    tersedia, lihat log KP item tindak lanjut).
    deltaH/dt = Q / A
    """
    q_m3_per_jam = q_total_m3s * 3600
    return q_m3_per_jam / LUAS_WADUK_M2
