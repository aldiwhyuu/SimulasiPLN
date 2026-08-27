"""
config.py
Konfigurasi terpusat untuk Streamlit App Nowcasting & Simulasi Waduk Cirata.
Semua angka bersumber dari log KP resmi tim WHS PLN Nusantara Power UP Cirata.
"""

SUBDAS_LIST = ["Cikundul", "Cibalagung", "Cilaku", "Cisokan", "Cimeta"]

# Horizon prediksi (versi operasional final: h+3 jam seragam)
HORIZON_JAM = 3

FEATURE_COLUMNS = ["ARR_1h", "ARR_6h", "ARR_24h", "Water_Level", "Rate_of_Rise"]

MODEL_DIR = "models"

# Rating curve resmi PLN: Q = c * (WaterLevel_m - a)^b  (disimpan sebagai referensi,
# tidak dipakai langsung di app karena input di sini sudah dalam bentuk fitur/Debit)
RATING_CURVE = {
    "Cisokan":    {"a": 0.39,  "b": 1.7237, "c": 25.291},
    "Cibalagung": {"a": 0.18,  "b": 1.721,  "c": 12.357},
    "Cimeta":     {"a": 0.309, "b": 2.71,   "c": 3.8429},
    "Cikundul":   {"a": 0.31,  "b": 2.02,   "c": 19.972},
    "Cilaku":     {"a": 0.554, "b": 2.78,   "c": 2.4857},
}

# Jarak sungai AWLR -> MUARA (km), dari laporan konsultan 2023
JARAK_MUARA_KM = {
    "Cikundul": 4.16,
    "Cibalagung": 7.48,
    "Cilaku": 10.66,
    "Cisokan": 16.88,
    "Cimeta": 16.20,
}

# Travel time ke MUARA (jam) per rezim aliran, hasil pengukuran konsultan 2023
# (kering/transisi/basah), diposisikan pada ambang status PLN sebagai proxy rezim.
TRAVEL_TIME_JAM = {
    "Cisokan":    {"kering": 9.98,  "transisi": 3.47,  "basah": 1.81},
    "Cikundul":   {"kering": 1.34,  "transisi": 0.78,  "basah": 0.65},
    "Cibalagung": {"kering": 4.83,  "transisi": 2.77,  "basah": 1.39},
    "Cimeta":     {"kering": 18.37, "transisi": 12.33, "basah": 2.99},
    "Cilaku":     {"kering": 7.59,  "transisi": 2.77,  "basah": 1.33},
}

# Threshold status resmi PLN (m3/s), sudah versi terkalibrasi ulang
# (Cilaku & Cisokan direvisi dari tabel PLN asli yang chronic AWAS - lihat log KP Bagian 3)
THRESHOLD_PLN = {
    "Cikundul":   {"NORMAL": (0, 10.29),  "WASPADA": (10.30, 110.16), "AWAS": (110.17, float("inf"))},
    "Cibalagung": {"NORMAL": (0, 10.44),  "WASPADA": (10.45, 52.68),  "AWAS": (52.69, float("inf"))},
    "Cilaku":     {"NORMAL": (0, 3.51),   "WASPADA": (3.52, 30.18),   "AWAS": (30.19, float("inf"))},
    "Cisokan":    {"NORMAL": (0, 7.55),   "WASPADA": (7.56, 54.52),   "AWAS": (54.53, float("inf"))},
    "Cimeta":     {"NORMAL": (0, 6.76),   "WASPADA": (6.77, 37.35),   "AWAS": (37.36, float("inf"))},
}

# Nilai maksimum aktual yang tercatat di test set (dipakai sebagai proxy rekor
# historis untuk safety layer rule-based - BUKAN rekor resmi PLN, hanya proxy
# dari data yang tersedia. Ganti dengan rekor resmi kalau sudah ada dari PLN.)
PROXY_REKOR_HISTORIS = {
    "Cikundul": 253.8,
    "Cibalagung": 118.5,
    "Cilaku": 98.6,
    "Cisokan": 161.8,
    "Cimeta": 98.6,
}
SAFETY_LAYER_MULTIPLIER = 2.0  # ambang "ekstrem" = N x rekor proxy

# Karakteristik Waduk Cirata (sumber: Wikipedia/PLN, cross-checked)
LUAS_WADUK_M2 = 62_000_000  # 62 km^2
KAPASITAS_TOTAL_M3 = 2_165_000_000
KAPASITAS_AKTIF_M3 = 796_000_000

# Preset skenario input untuk demo cepat (nilai ilustratif, bukan data sensor riil)
PRESET_SCENARIOS = {
    "Normal": {
        "Cikundul":   {"ARR_1h": 0.0, "ARR_6h": 0.0, "ARR_24h": 2.0, "Water_Level": 55.0, "Rate_of_Rise": 0.0},
        "Cibalagung": {"ARR_1h": 0.0, "ARR_6h": 0.0, "ARR_24h": 1.5, "Water_Level": 40.0, "Rate_of_Rise": 0.0},
        "Cilaku":     {"ARR_1h": 0.0, "ARR_6h": 0.0, "ARR_24h": 1.0, "Water_Level": 25.0, "Rate_of_Rise": 0.0},
        "Cisokan":    {"ARR_1h": 0.0, "ARR_6h": 0.0, "ARR_24h": 1.5, "Water_Level": 45.0, "Rate_of_Rise": 0.0},
        "Cimeta":     {"ARR_1h": 0.0, "ARR_6h": 0.0, "ARR_24h": 1.0, "Water_Level": 30.0, "Rate_of_Rise": 0.0},
    },
    "Hujan sedang": {
        "Cikundul":   {"ARR_1h": 8.0, "ARR_6h": 22.0, "ARR_24h": 35.0, "Water_Level": 95.0, "Rate_of_Rise": 4.5},
        "Cibalagung": {"ARR_1h": 6.0, "ARR_6h": 18.0, "ARR_24h": 28.0, "Water_Level": 70.0, "Rate_of_Rise": 3.0},
        "Cilaku":     {"ARR_1h": 5.0, "ARR_6h": 14.0, "ARR_24h": 20.0, "Water_Level": 48.0, "Rate_of_Rise": 2.0},
        "Cisokan":    {"ARR_1h": 7.0, "ARR_6h": 20.0, "ARR_24h": 30.0, "Water_Level": 80.0, "Rate_of_Rise": 3.5},
        "Cimeta":     {"ARR_1h": 5.0, "ARR_6h": 15.0, "ARR_24h": 22.0, "Water_Level": 55.0, "Rate_of_Rise": 2.2},
    },
    "Ekstrem": {
        "Cikundul":   {"ARR_1h": 28.0, "ARR_6h": 75.0, "ARR_24h": 110.0, "Water_Level": 210.0, "Rate_of_Rise": 18.0},
        "Cibalagung": {"ARR_1h": 22.0, "ARR_6h": 60.0, "ARR_24h": 90.0,  "Water_Level": 160.0, "Rate_of_Rise": 14.0},
        "Cilaku":     {"ARR_1h": 18.0, "ARR_6h": 48.0, "ARR_24h": 70.0,  "Water_Level": 110.0, "Rate_of_Rise": 10.0},
        "Cisokan":    {"ARR_1h": 24.0, "ARR_6h": 65.0, "ARR_24h": 95.0,  "Water_Level": 175.0, "Rate_of_Rise": 15.0},
        "Cimeta":     {"ARR_1h": 16.0, "ARR_6h": 45.0, "ARR_24h": 65.0,  "Water_Level": 100.0, "Rate_of_Rise": 9.0},
    },
}
