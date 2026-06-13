import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text

# --- 1. AMBIL & BERSIHKAN DATA ---
df = pd.read_csv('metro_countries_cities (1).csv')

# Perbaikan Anomali Skala length_km (Jakarta 157 -> 15.7, Delhi 34812 -> 348.12, dll)
df['length_km'] = np.where(df['length_km'] > 1000, df['length_km'] / 100, df['length_km'])
df['length_km'] = np.where((df['city'] == 'Jakarta') & (df['length_km'] == 157), 15.7, df['length_km'])

# Imputasi Nilai Ridership yang 0 dengan median wilayahnya
df['annual_ridership_mill'] = df['annual_ridership_mill'].replace(0, np.nan)
df['annual_ridership_mill'] = df.groupby('region')['annual_ridership_mill'].transform(lambda x: x.fillna(x.median()))

# --- 2. KONEKSI KE POSTGRESQL ---
# PASTIKAN password_kamu di bawah ini sudah diganti dengan password aslimu ya!
engine = create_engine('postgresql://postgres:bismillahlulusgis@localhost:5432/db_metro_bi')

print("Sedang memproses dan memasukkan data ke Data Warehouse...")

# --- 3. PROSES DATA KE TABEL DIMENSI & FAKTA ---
with engine.begin() as conn:  # Menggunakan begin() agar otomatis commit jika sukses
    for idx, row in df.iterrows():
        # Insert ke dim_country
        conn.execute(
            text("INSERT INTO dim_country (country_name, region) VALUES (:country, :region) ON CONFLICT DO NOTHING"),
            {"country": row['country'], "region": row['region']}
        )
        res_country = conn.execute(
            text("SELECT country_id FROM dim_country WHERE country_name = :country"), 
            {"country": row['country']}
        ).fetchone()
        country_id = res_country[0]

        # Insert ke dim_city
        conn.execute(
            text("INSERT INTO dim_city (city_name, country_id) VALUES (:city, :country_id) ON CONFLICT DO NOTHING"),
            {"city": row['city'], "country_id": country_id}
        )
        res_city = conn.execute(
            text("SELECT city_id FROM dim_city WHERE city_name = :city AND country_id = :country_id"), 
            {"city": row['city'], "country_id": country_id}
        ).fetchone()
        city_id = res_city[0]

        # Insert ke dim_metro_system
        conn.execute(
            text("INSERT INTO dim_metro_system (metro_name, year_established) VALUES (:name, :year) ON CONFLICT DO NOTHING"),
            {"name": row['name'], "year": int(row['year'])}
        )
        res_metro = conn.execute(
            text("SELECT metro_id FROM dim_metro_system WHERE metro_name = :name"), 
            {"name": row['name']}
        ).fetchone()
        metro_id = res_metro[0]

        # Hitung KPI Turunan (Sesuai spesifikasi Milestone 3)
        ridership = row['annual_ridership_mill']
        length = row['length_km']
        stations = row['stations']
        
        ridership_per_km = ridership / length if length > 0 else 0
        ridership_per_station = ridership / stations if stations > 0 else 0
        system_age_years = 2026 - int(row['year'])  # Tahun berjalan saat ini (2026) [cite: 6, 70, 135]

        # Insert ke Tabel Fakta Utama
        conn.execute(
            text("""INSERT INTO fact_metro_city 
            (city_id, country_id, metro_id, stations, track_length_km, annual_ridership_mill, ridership_per_km, ridership_per_station, system_age_years) 
            VALUES (:city_id, :country_id, :metro_id, :stations, :length, :ridership, :ridership_per_km, :ridership_per_station, :system_age_years)"""),
            {
                "city_id": city_id,
                "country_id": country_id,
                "metro_id": metro_id,
                "stations": int(stations),
                "length": length,
                "ridership": ridership,
                "ridership_per_km": ridership_per_km,
                "ridership_per_station": ridership_per_station,
                "system_age_years": system_age_years
            }
        )

print("Selesai! Semua data sudah bersih dan masuk ke PostgreSQL.")