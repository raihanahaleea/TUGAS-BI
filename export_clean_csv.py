import pandas as pd
from sqlalchemy import create_engine, text

# 1. Koneksi ke database PostgreSQL kamu
# Ganti 'password_kamu' dengan password asli PostgreSQL laptopmu ya!
engine = create_engine('postgresql://postgres:bismillahlulusgis@localhost:5432/db_metro_bi')

# 2. Query untuk menarik data gabungan yang sudah bersih dari tabel fakta dan dimensi
query = """
SELECT 
    c.city_name AS city,
    co.country_name AS country,
    m.metro_name AS name,
    m.year_established AS year,
    f.stations,
    f.track_length_km AS length_km,
    f.annual_ridership_mill,
    co.region,
    f.ridership_per_km,
    f.ridership_per_station,
    f.system_age_years
FROM fact_metro_city f
JOIN dim_city c ON f.city_id = c.city_id
JOIN dim_country co ON f.country_id = co.country_id
JOIN dim_metro_system m ON f.metro_id = m.metro_id;
"""

print("Mengambil data bersih dari PostgreSQL...")

# 3. Ambil data menggunakan pandas dan simpan ke file CSV baru
with engine.connect() as conn:
    df_clean = pd.read_sql(text(query), conn)

# 4. Export ke file CSV baru dengan nama 'metro_countries_cities_clean.csv'
df_clean.to_csv('metro_countries_cities_clean.csv', index=False)

print("Selesai! File 'metro_countries_cities_clean.csv' berhasil dibuat di folder kamu.")