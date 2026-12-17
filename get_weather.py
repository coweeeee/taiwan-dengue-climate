"""Download daily weather for five Taiwanese cities from Open-Meteo (no API key).

Uses Open-Meteo's default "best match" historical reanalysis (ERA5, ERA5-Land and
ECMWF IFS). To use ERA5 only, add "models": "era5" to params below.
Output: data/weather_daily.csv (plus one cached file per city).
"""
import os, sys, time
import pandas as pd, requests

CITIES = {"Kaohsiung": (22.63, 120.30), "Tainan": (22.99, 120.21),
          "Taichung": (24.15, 120.67), "Taoyuan": (24.99, 121.30),
          "Taipei": (25.03, 121.56)}
end = (pd.Timestamp.today() - pd.Timedelta(days=7)).strftime("%Y-%m-%d")
frames = []
for city, (lat, lon) in CITIES.items():
    cache = f"data/weather_{city}.csv"
    if os.path.exists(cache):
        print(f"Weather: {city} (already downloaded)")
        frames.append(pd.read_csv(cache)); continue
    print(f"Weather: {city}")
    for attempt in range(6):
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
            "latitude": lat, "longitude": lon, "start_date": "2000-01-01",
            "end_date": end, "timezone": "Asia/Taipei",
            "daily": "temperature_2m_mean,temperature_2m_min,precipitation_sum,relative_humidity_2m_mean"},
            timeout=180)
        if r.status_code == 429:
            print("  rate limit reached; waiting 70 seconds..."); time.sleep(70); continue
        r.raise_for_status(); break
    else:
        sys.exit("Still refused. Wait an hour and run again; finished cities are kept.")
    d = pd.DataFrame(r.json()["daily"]); d["city"] = city
    d.to_csv(cache, index=False); frames.append(d); time.sleep(20)
w = pd.concat(frames).rename(columns={"time": "date"})
w.to_csv("data/weather_daily.csv", index=False)
print(f"Saved {len(w):,} city-days to data/weather_daily.csv")
