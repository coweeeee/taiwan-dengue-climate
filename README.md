# Dengue, climate and imported infection in Taiwan

Code, data and figures for an environmental health assessment written for NYU UGPH-GU 50
(Environmental Health in a Global World), Fall 2026.

## Contents

| Path | What it is |
|---|---|
| `data/dengue_daily.csv` | Taiwan CDC, *Dengue Daily Confirmed Cases Since 1998* (English file), downloaded Dec 2026: 107,861 cases, Jan 1998 – Dec 12, 2026 |
| `data/weather_daily.csv` | Daily weather, 2000 – Dec 2026, for Kaohsiung, Tainan, Taichung, Taoyuan and Taipei (Open-Meteo) |
| `make_figures.py` | Builds Figures 2–6, S1 and the summary tables in `figures/` |
| `remake_fig5_figS1.py` | Final versions of Figure 5 (county map) and Figure S1 used in the paper |
| `deseasonalized_lag.py` | Table 2: lag correlations before and after removing the seasonal cycle |
| `fetch_data.py`, `get_weather.py` | Download the case and weather data |
| `figures/` | All figures (PNG) and summary tables (CSV) used in the paper |

## Reproduce

```
pip install -r requirements.txt
python make_figures.py
python remake_fig5_figS1.py
python deseasonalized_lag.py data/weather_daily.csv data/dengue_daily.csv
```

The data are already in `data/`. To download fresh copies, run `python fetch_data.py` (case file)
and `python get_weather.py` (weather). Taiwan CDC's download server may not respond to connections
from outside Taiwan; the file can also be downloaded from https://data.gov.tw/en/datasets/73178.

## Methods in brief

- Cases are dated by symptom onset; local vs. imported uses the CDC's `Imported` flag.
- Local cases are located by county of infection (county of residence if missing).
- Lag analysis: monthly local cases in Kaohsiung + Tainan vs. monthly weather averaged over the two
  cities, Spearman correlation at lags of 0–4 months. Deseasonalized version subtracts each
  calendar month's 2000–2026 average (cases log-transformed first).
- Hot days: daily mean temperature ≥ 27 °C (threshold from Tran et al., 2020).

## Note on the weather data

The weather was downloaded with Open-Meteo's default "best match" historical reanalysis, which
combines ERA5 (~25 km, all years), ERA5-Land and ECMWF IFS (9 km, from 2017). The change in source
around 2017 may affect the hot-day counts in Figure 6. To use ERA5 only, add `"models": "era5"` to
the request in `get_weather.py`.

## Sources and licenses

- Taiwan Centers for Disease Control. *Dengue fever daily confirmed cases since 1998* [Data set].
  Government Open Data Platform, https://data.gov.tw/en/datasets/73178. Open Government Data License, version 1.0.
- Open-Meteo Historical Weather API, https://open-meteo.com (CC BY 4.0). Zippenfenig, P. (2023),
  https://doi.org/10.5281/zenodo.7970649; Hersbach, H., et al. (2020), The ERA5 global reanalysis,
  https://doi.org/10.1002/qj.3803.
