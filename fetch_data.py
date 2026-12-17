"""
Step 1: Download (a) every confirmed dengue case in Taiwan since 1998 and
(b) daily weather for five cities. No API keys needed.

(a) Taiwan CDC open data, "Dengue daily confirmed cases since 1998"
    https://data.gov.tw/dataset/21025  (Chinese)  /  https://data.gov.tw/en/datasets/73178 (English)
    If the automatic download fails, download the CSV by hand from either page
    and save it as data/dengue_daily.csv. Either the Chinese or English version works.

(b) Open-Meteo Historical Weather API (ERA5 reanalysis), https://open-meteo.com

Outputs: data/dengue_daily.csv, data/weather_daily.csv
"""
import io
import os
import sys
import time

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)

DENGUE_URLS = [
    "https://od.cdc.gov.tw/eic/Dengue_Daily.csv",
    "https://od.cdc.gov.tw/eic/Dengue_Daily_EN.csv",
]
CITIES = {  # name: (lat, lon)
    "Kaohsiung": (22.63, 120.30),
    "Tainan": (22.99, 120.21),
    "Taichung": (24.15, 120.67),
    "Taoyuan": (24.99, 121.30),
    "Taipei": (25.03, 121.56),
}
WEATHER_START = "2000-01-01"


def fetch_dengue():
    out = os.path.join(DATA, "dengue_daily.csv")
    if os.path.exists(out):
        print(f"Dengue file already present: {out} (delete it to re-download)")
        return
    for url in DENGUE_URLS:
        try:
            print(f"Downloading {url} ...")
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            text = r.content.decode("utf-8-sig", errors="replace")
            df = pd.read_csv(io.StringIO(text))
            df.to_csv(out, index=False, encoding="utf-8-sig")
            print(f"Saved {len(df):,} rows to {out}")
            return
        except Exception as e:
            print(f"  failed: {e}")
    sys.exit("Automatic download failed. Download the CSV by hand from "
             "https://data.gov.tw/dataset/21025 and save it as data/dengue_daily.csv")


def fetch_city(city, lat, lon, end):
    """One city, with automatic waiting if Open-Meteo's per-minute limit is hit."""
    for attempt in range(6):
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
            "latitude": lat, "longitude": lon,
            "start_date": WEATHER_START, "end_date": end,
            "daily": "temperature_2m_mean,temperature_2m_min,precipitation_sum,"
                     "relative_humidity_2m_mean",
            "timezone": "Asia/Taipei",
        }, timeout=180)
        if r.status_code == 429:
            print("  rate limit reached; waiting 70 seconds, then retrying...")
            time.sleep(70)
            continue
        r.raise_for_status()
        d = pd.DataFrame(r.json()["daily"])
        d["city"] = city
        return d
    sys.exit("Open-Meteo kept refusing. Wait an hour and run this again; "
             "cities already downloaded are kept.")


def fetch_weather():
    end = (pd.Timestamp.today() - pd.Timedelta(days=7)).strftime("%Y-%m-%d")
    frames = []
    for city, (lat, lon) in CITIES.items():
        cache = os.path.join(DATA, f"weather_{city}.csv")
        if os.path.exists(cache):            # already downloaded on an earlier run
            print(f"Weather: {city} (already downloaded)")
            frames.append(pd.read_csv(cache))
            continue
        print(f"Weather: {city}")
        d = fetch_city(city, lat, lon, end)
        d.to_csv(cache, index=False)
        frames.append(d)
        time.sleep(20)
    w = pd.concat(frames).rename(columns={"time": "date"})
    out = os.path.join(DATA, "weather_daily.csv")
    w.to_csv(out, index=False)
    print(f"Saved {len(w):,} city-days to {out}")


if __name__ == "__main__":
    fetch_dengue()
    fetch_weather()
