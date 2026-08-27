# Nowcasting & Simulasi Waduk Cirata — Streamlit App

App interaktif untuk menjalankan 5 model XGBoost asli (skema horizon h+3 jam,
hasil pipeline training resmi tim WHS), menghitung travel time ke titik MUARA,
mengagregasi Q_Total_MUARA, dan mengestimasi laju kenaikan muka air waduk
(inflow-only).

## Struktur file

```
app.py               # UI Streamlit utama
config.py             # Semua konstanta: rating curve, travel time, threshold, preset
routing.py             # Logika status, travel time, agregasi Q_Total_MUARA (terpisah dari UI)
models/                # 5 model XGBoost asli (.json), horizon h+3 jam
requirements.txt
```

## Jalankan di lokal

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501` di browser.

## Deploy gratis ke Streamlit Community Cloud

1. Buat repo baru di GitHub, upload seluruh isi folder ini (termasuk folder `models/`).
2. Buka https://share.streamlit.io, login dengan akun GitHub.
3. Klik **New app**, pilih repo, branch, dan `app.py` sebagai entry point.
4. Klik **Deploy** — tunggu beberapa menit, nanti dapat link publik
   (`https://<nama-app>.streamlit.app`).
5. Setiap kali kamu push commit baru ke branch tersebut, app otomatis redeploy.

Catatan: repo GitHub bisa privat (Streamlit Cloud gratis mendukung repo privat
untuk akun personal), jadi model & kode tidak perlu terbuka ke publik kalau
tidak mau.

## Yang perlu diupdate ke depan (lihat juga expander "Catatan keterbatasan" di app)

- **Saguling**: saat ini input manual/skenario. Kalau nanti ada data jarak &
  kecepatan aliran segmen Saguling-Cirata, tambahkan travel time routing yang
  sama seperti 5 sub-DAS lain (edit `config.py` + `routing.py`).
- **Outflow (turbin + spillway)**: belum ada datanya. Begitu tersedia, neraca
  deltaH bisa dibuat bersih (inflow - outflow), bukan cuma estimasi laju
  inflow seperti sekarang.
- **Kurva elevasi-luas-volume**: saat ini luas waduk dianggap konstan (62 km2).
  Untuk presisi lebih tinggi terutama saat elevasi jauh dari kondisi normal,
  ganti dengan kurva elevasi-luas-volume asli dari PLN.
- **Rezim aliran otomatis**: saat ini dipilih manual oleh user. Bisa diganti
  jadi otomatis berdasar besaran debit prediksi (interpolasi log-linear
  terhadap ambang status, sesuai rancangan di log KP).
- **PROXY_REKOR_HISTORIS** di `config.py`: masih dari nilai maksimum test set,
  bukan rekor resmi PLN — update begitu tersedia.
