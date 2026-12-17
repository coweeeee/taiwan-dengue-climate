"""Table 2: lag correlations between weather and local dengue cases (Kaohsiung + Tainan),
before and after removing the seasonal cycle.

Usage: python deseasonalized_lag.py data/weather_daily.csv data/dengue_daily.csv
"""
import sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

wpath, dpath = sys.argv[1], sys.argv[2]
south = ["Kaohsiung", "Tainan"]

d = pd.read_csv(dpath, encoding="utf-8-sig", low_memory=False)
d["onset"] = pd.to_datetime(d["Date_Onset"], errors="coerce")
d = d.dropna(subset=["onset"])
d["n"] = pd.to_numeric(d["Number_of_confirmed_cases"], errors="coerce").fillna(1)
local = ~d["Imported"].astype(str).str.strip().str.lower().isin(["是", "yes", "y", "true", "1"])
inf = d["County_infected"].astype(str).str.strip()
liv = d["County_living"].astype(str).str.strip()
cty = inf.where(~inf.isin(["None", "nan"]), liv)
sel = local & cty.str.contains("Kaohsiung|Tainan|高雄|台南|臺南")
cases = d[sel].set_index("onset")["n"].resample("MS").sum()

wx = pd.read_csv(wpath, parse_dates=["date"])
cols = ["temperature_2m_mean", "temperature_2m_min", "precipitation_sum", "relative_humidity_2m_mean"]
w = (wx[wx.city.isin(south)].groupby("date")[cols].mean().resample("MS")
     .agg({"temperature_2m_mean": "mean", "temperature_2m_min": "mean",
           "precipitation_sum": "sum", "relative_humidity_2m_mean": "mean"}))
idx = w.index
cases = cases.reindex(idx, fill_value=0)
print("months:", len(idx), idx.min().date(), idx.max().date(), "total cases:", int(cases.sum()))


def anom(s):
    """Subtract each calendar month's long-run average (removes the seasonal cycle)."""
    return s - s.groupby(s.index.month).transform("mean")


y_raw = cases
y_anom = anom(np.log1p(cases))
labels = dict(zip(cols, ["Mean temp", "Min temp", "Rainfall", "Humidity"]))
rows = []
for c, lab in labels.items():
    xa = anom(w[c])
    for lag in range(5):
        p = pd.DataFrame({"x": w[c].shift(lag), "xa": xa.shift(lag), "y": y_raw, "ya": y_anom}).dropna()
        r1, p1 = spearmanr(p.x, p.y)
        r2, p2 = spearmanr(p.xa, p.ya)
        rows.append(dict(var=lab, lag=lag, n=len(p), rho_raw=round(r1, 2), p_raw=p1,
                         rho_anom=round(r2, 2), p_anom=p2))
out = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(out.to_string(index=False, float_format=lambda v: f"{v:.3g}"))

# Same, excluding the three outbreak years
ex = ~idx.year.isin([2014, 2015, 2023])
print("\nAnomaly rho, excluding 2014, 2015, 2023:")
for c, lab in labels.items():
    xa = anom(w[c])
    vals = []
    for lag in range(5):
        p = pd.DataFrame({"xa": xa.shift(lag), "ya": y_anom})[ex].dropna()
        r, pv = spearmanr(p.xa, p.ya)
        vals.append(f"{r:.2f}(p={pv:.2g})")
    print(lab, vals)
