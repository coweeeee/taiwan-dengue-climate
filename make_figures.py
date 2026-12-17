"""
Step 2: Clean the data and build figures and tables for the dengue assessment.

Inputs:  data/dengue_daily.csv (Chinese or English Taiwan CDC file), data/weather_daily.csv
Outputs: figures/*.png and figures/*.csv
"""
import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

HOT_DAY_C = 27   # daily mean temp threshold; vector index rises fastest above ~27 °C in
                 # southern Taiwan (Tran et al. 2020, IJERPH). State this in Methods.
CDC_SRC = "Data: Taiwan CDC open data (confirmed dengue cases since 1998). Analysis: author."
WX_SRC = "Data: Open-Meteo Historical Weather API (ERA5 reanalysis). Analysis: author."

plt.rcParams.update({"figure.dpi": 150, "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})

# ---------- Column and name normalisation (works for Chinese or English file) ----------
COLS = {
    "發病日": "onset", "Date_Onset": "onset",
    "居住縣市": "county_living", "County_living": "county_living",
    "感染縣市": "county_infected", "County_infected": "county_infected",
    "是否境外移入": "imported", "Imported": "imported",
    "感染國家": "country", "Country_infected": "country",
    "確定病例數": "n", "Number_of_confirmed_cases": "n",
    "最小統計區中心點X": "lon", "Enumeration_unit_long": "lon",
    "最小統計區中心點Y": "lat", "Enumeration_unit_lat": "lat",
    "血清型": "serotype", "Serotype": "serotype",
}
ZH_COUNTY = {
    "台北市": "Taipei", "臺北市": "Taipei", "新北市": "New Taipei", "基隆市": "Keelung",
    "桃園市": "Taoyuan", "桃園縣": "Taoyuan", "新竹市": "Hsinchu City", "新竹縣": "Hsinchu County",
    "宜蘭縣": "Yilan", "苗栗縣": "Miaoli", "台中市": "Taichung", "臺中市": "Taichung",
    "台中縣": "Taichung", "臺中縣": "Taichung", "彰化縣": "Changhua", "南投縣": "Nantou",
    "雲林縣": "Yunlin", "嘉義市": "Chiayi City", "嘉義縣": "Chiayi County",
    "台南市": "Tainan", "臺南市": "Tainan", "台南縣": "Tainan", "臺南縣": "Tainan",
    "高雄市": "Kaohsiung", "高雄縣": "Kaohsiung", "屏東縣": "Pingtung", "花蓮縣": "Hualien",
    "台東縣": "Taitung", "臺東縣": "Taitung", "澎湖縣": "Penghu", "金門縣": "Kinmen",
    "連江縣": "Lienchiang",
}
REGION = {
    "Taipei": "North", "New Taipei": "North", "Keelung": "North", "Taoyuan": "North",
    "Hsinchu City": "North", "Hsinchu County": "North", "Yilan": "North",
    "Miaoli": "Central", "Taichung": "Central", "Changhua": "Central",
    "Nantou": "Central", "Yunlin": "Central",
    "Chiayi City": "South", "Chiayi County": "South", "Tainan": "South",
    "Kaohsiung": "South", "Pingtung": "South",
    "Hualien": "East", "Taitung": "East",
    "Penghu": "Islands", "Kinmen": "Islands", "Lienchiang": "Islands",
}


def norm_county(x):
    if pd.isna(x):
        return np.nan
    x = str(x).strip()
    if x in ZH_COUNTY:
        return ZH_COUNTY[x]
    for keep in ("Chiayi", "Hsinchu"):
        if x.startswith(keep):
            return f"{keep} City" if "City" in x else f"{keep} County"
    return x.replace(" City", "").replace(" County", "").strip()


def caption(fig, text):
    fig.text(0.01, 0.005, text, fontsize=7, color="0.4", ha="left", va="bottom")


def save(fig, name):
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)


def load_dengue():
    raw = pd.read_csv(os.path.join(DATA, "dengue_daily.csv"), encoding="utf-8-sig",
                      low_memory=False)
    df = raw.rename(columns={c: COLS[c] for c in raw.columns if c in COLS})
    missing = {"onset", "imported", "n"} - set(df.columns)
    if missing:
        raise SystemExit(f"Columns not recognised: {missing}. Found: {list(raw.columns)}")
    df["onset"] = pd.to_datetime(df["onset"], errors="coerce")
    df = df.dropna(subset=["onset"])
    df["n"] = pd.to_numeric(df["n"], errors="coerce").fillna(1).astype(int)
    df["local"] = ~df["imported"].astype(str).str.strip().str.lower().isin(
        ["是", "yes", "y", "true", "1"])
    # Place of transmission for local cases: county infected, else county of residence
    inf = df["county_infected"] if "county_infected" in df else pd.Series(np.nan, index=df.index)
    liv = df["county_living"] if "county_living" in df else pd.Series(np.nan, index=df.index)
    df["county"] = inf.where(inf.notna() & (inf.astype(str).str.strip() != "None"), liv).map(norm_county)
    df["region"] = df["county"].map(REGION)
    df["year"] = df["onset"].dt.year
    for c in ("lon", "lat"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    print(f"Dengue: {df['n'].sum():,} confirmed cases, "
          f"{df['onset'].min():%Y-%m-%d} to {df['onset'].max():%Y-%m-%d}; "
          f"local {df.loc[df.local, 'n'].sum():,}, imported {df.loc[~df.local, 'n'].sum():,}")
    unknown = df.loc[df.local & df["region"].isna(), "county"].dropna().unique()
    if len(unknown):
        print("  Note: unmapped county names (add to ZH_COUNTY/REGION):", unknown[:10])
    return df


# ---------- Figure 2: cases by year ----------
def fig_annual(df):
    t = df.pivot_table(index="year", columns="local", values="n", aggfunc="sum",
                       fill_value=0).rename(columns={True: "local", False: "imported"})
    t.columns.name = None
    t = t.reindex(columns=["local", "imported"], fill_value=0)
    t = t.reindex(range(t.index.min(), t.index.max() + 1), fill_value=0)
    t.to_csv(os.path.join(FIG, "annual_cases.csv"))
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(len(t))
    ax.bar(x - 0.2, t["local"].clip(lower=0.8), 0.4, color="#b2182b", label="Locally acquired")
    ax.bar(x + 0.2, t["imported"].clip(lower=0.8), 0.4, color="#92c5de", label="Imported")
    ax.set_yscale("log")
    ax.set_ylim(0.8, None)
    ax.set_xticks(x[::2])
    ax.set_xticklabels(t.index[::2], rotation=45)
    ax.set_ylabel("Confirmed cases (log scale)")
    for yr in (2015, 2023):
        if yr in t.index:
            i = list(t.index).index(yr)
            ax.annotate(f"{yr}: {t.loc[yr, 'local']:,} local", (i - 0.2, t.loc[yr, "local"]),
                        xytext=(0, 6), textcoords="offset points", ha="center", fontsize=7)
    last = t.index.max()
    ax.set_title(f"Figure 2. Confirmed dengue cases in Taiwan by year, {t.index.min()}–{last}",
                 loc="left")
    ax.legend(frameon=False, fontsize=7)
    caption(fig, f"{last} is partial-year. Log scale: each gridline is 10x the one below. " + CDC_SRC)
    save(fig, "fig2_annual_cases.png")
    print("\nCases by year (last 6):")
    print(t.tail(6).to_string())
    return t


# ---------- Figure 3: 2023 outbreak curve ----------
def fig_outbreak(df, year=2023):
    d = df[df["year"] == year]
    if d.empty:
        return
    local = d[d.local]
    top = local.groupby("county")["n"].sum().nlargest(3).index
    weeks = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="W-MON")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    bottom = np.zeros(len(weeks))
    colors = ["#b2182b", "#ef8a62", "#fddbc7"]
    for c, col in zip(top, colors):
        s = (local[local["county"] == c].set_index("onset")["n"]
             .resample("W-MON").sum().reindex(weeks, fill_value=0))
        ax.bar(weeks, s, width=6, bottom=bottom, color=col, label=f"Local: {c}")
        bottom += s.values
    other = (local[~local["county"].isin(top)].set_index("onset")["n"]
             .resample("W-MON").sum().reindex(weeks, fill_value=0))
    ax.bar(weeks, other, width=6, bottom=bottom, color="0.75", label="Local: other counties")
    imp = (d[~d.local].set_index("onset")["n"].resample("W-MON").sum()
           .reindex(weeks, fill_value=0))
    ax.plot(weeks, imp, color="#2166ac", lw=1.5, label="Imported cases")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Cases per week (by onset)")
    ax.set_title(f"Figure 3. Weekly dengue cases in Taiwan, {year} outbreak", loc="left")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    caption(fig, CDC_SRC)
    save(fig, f"fig3_outbreak_{year}.png")


# ---------- Weather ----------
def load_weather():
    path = os.path.join(DATA, "weather_daily.csv")
    if not os.path.exists(path):
        print("No weather file; skipping climate figures.")
        return None
    return pd.read_csv(path, parse_dates=["date"])


# ---------- Figure 4: climate–cases lag correlation (south) ----------
def fig_climate_lag(df, wx):
    south = ["Kaohsiung", "Tainan"]
    cases = (df[df.local & df["county"].isin(south)].set_index("onset")["n"]
             .resample("MS").sum())
    w = (wx[wx["city"].isin(south)].groupby("date")
         [["temperature_2m_mean", "temperature_2m_min", "precipitation_sum",
           "relative_humidity_2m_mean"]].mean().resample("MS")
         .agg({"temperature_2m_mean": "mean", "temperature_2m_min": "mean",
               "precipitation_sum": "sum", "relative_humidity_2m_mean": "mean"}))
    idx = w.index.intersection(pd.date_range(w.index.min(), cases.index.max(), freq="MS"))
    cases = cases.reindex(idx, fill_value=0)
    labels = {"temperature_2m_mean": "Mean temperature",
              "temperature_2m_min": "Minimum temperature",
              "precipitation_sum": "Rainfall",
              "relative_humidity_2m_mean": "Humidity"}
    rows = []
    for var, lab in labels.items():
        for lag in range(0, 5):
            pair = pd.DataFrame({"x": w[var].shift(lag).reindex(idx), "y": cases}).dropna()
            rows.append({"variable": lab, "lag_months": lag,
                         "spearman_r": round(pair.corr("spearman").iloc[0, 1], 2),
                         "n_months": len(pair)})
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(FIG, "climate_lag_correlation.csv"), index=False)
    piv = r.pivot(index="lag_months", columns="variable", values="spearman_r")[list(labels.values())]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    piv.plot.bar(ax=ax, width=0.8, color=["#b2182b", "#ef8a62", "#67a9cf", "#2166ac"])
    ax.axhline(0, color="0.3", lw=0.8)
    ax.set_xlabel("Weather measured this many months before cases")
    ax.set_ylabel("Spearman correlation with\nmonthly local cases")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=0)
    ax.set_title("Figure 4. Weather vs. later dengue cases, Kaohsiung + Tainan "
                 f"({idx.min():%Y}–{idx.max():%Y})", loc="left")
    ax.legend(frameon=False, fontsize=7, ncol=2)
    caption(fig, "Correlation only; seasonality affects both. "
                 "Data: Taiwan CDC; Open-Meteo (ERA5). Analysis: author.")
    save(fig, "fig4_climate_lag.png")
    print("\nClimate–case correlations (Kaohsiung + Tainan):")
    print(piv.to_string())


# ---------- Figure 5: geographic spread ----------
def fig_geography(df):
    local = df[df.local & df["county"].notna()]
    by = local.groupby(["year", "county"])["n"].sum().unstack(fill_value=0)
    by.to_csv(os.path.join(FIG, "local_cases_by_county_year.csv"))
    n_counties = (by > 0).sum(axis=1)
    share_outside_south = (local[local["region"] != "South"].groupby("year")["n"].sum()
                           .reindex(by.index, fill_value=0) / by.sum(axis=1) * 100)
    has_xy = {"lon", "lat"} <= set(df.columns) and df["lon"].between(118, 123).mean() > 0.5
    fig, axes = plt.subplots(1, 2 if has_xy else 1, figsize=(10 if has_xy else 6, 4.6),
                             squeeze=False)
    ax = axes[0, 0]
    ax.bar(by.index, n_counties, color="#ef8a62")
    ax.set_ylabel("Counties/cities with ≥1 local case")
    ax2 = ax.twinx()
    ax2.plot(by.index, share_outside_south, color="#2166ac", marker="o", ms=3, lw=1.2)
    ax2.set_ylabel("% of local cases outside the South", color="#2166ac")
    ax2.spines["right"].set_visible(True)
    ax.set_title("(a) How widespread local transmission is", loc="left", fontsize=9)
    if has_xy:
        ax = axes[0, 1]
        last = int(df["year"].max())
        periods = [("2014–2015", 2014, 2015, "#fddbc7"), ("2023", 2023, 2023, "#ef8a62"),
                   (f"2024–{last}", 2024, last, "#b2182b")]
        for lab, a, b, col in periods:
            p = local[local["year"].between(a, b) & local["lon"].between(118, 123)]
            ax.scatter(p["lon"], p["lat"], s=3 if lab.startswith("2014") else 8,
                       color=col, alpha=0.6, label=f"{lab} ({p['n'].sum():,} cases)")
        for name, (lat, lon) in {"Taipei": (25.03, 121.56), "Taoyuan": (24.99, 121.30),
                                 "Taichung": (24.15, 120.67), "Tainan": (22.99, 120.21),
                                 "Kaohsiung": (22.63, 120.30)}.items():
            ax.plot(lon, lat, "k^", ms=4)
            ax.annotate(name, (lon, lat), xytext=(-38, -9) if name == "Taoyuan" else (4, 2),
                        textcoords="offset points", fontsize=7)
        ax.set_xlim(119.9, 122.1)
        ax.set_ylim(21.8, 25.4)
        ax.set_aspect("equal")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.legend(frameon=False, fontsize=7, loc="lower right", markerscale=2)
        ax.set_title("(b) Where local cases occurred", loc="left", fontsize=9)
    fig.suptitle("Figure 5. Geographic spread of locally acquired dengue in Taiwan",
                 x=0.01, ha="left", fontsize=10)
    caption(fig, CDC_SRC)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(os.path.join(FIG, "fig5_geography.png"))
    plt.close(fig)


# ---------- Figure 6: warming ----------
def fig_warming(wx):
    wx = wx.copy()
    wx["year"] = wx["date"].dt.year
    full = wx.groupby("year")["date"].nunique()
    wx = wx[wx["year"].isin(full[full >= 360].index)]   # complete years only
    hot = (wx.assign(hot=wx["temperature_2m_mean"] >= HOT_DAY_C)
           .groupby(["year", "city"])["hot"].sum().unstack())
    hot.to_csv(os.path.join(FIG, "hot_days_by_city_year.csv"))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    colors = {"Kaohsiung": "#b2182b", "Tainan": "#ef8a62", "Taichung": "#999999",
              "Taoyuan": "#67a9cf", "Taipei": "#2166ac"}
    trends = []
    for city in [c for c in colors if c in hot]:
        y = hot[city]
        ax.plot(y.index, y, marker="o", ms=2.5, lw=1, color=colors[city], label=city)
        slope, icpt = np.polyfit(y.index, y.values, 1)
        ax.plot(y.index, slope * y.index + icpt, ls="--", lw=0.8, color=colors[city])
        trends.append({"city": city, "days_per_decade": round(slope * 10, 1),
                       "first_year": int(y.index.min()), "last_year": int(y.index.max())})
    ax.set_ylabel(f"Days per year with mean temp ≥ {HOT_DAY_C} °C")
    ax.set_ylim(top=ax.get_ylim()[1] * 1.12)
    ax.set_title(f"Figure 6. Hot days favouring mosquito breeding, {hot.index.min()}–{hot.index.max()}",
                 loc="left")
    ax.legend(frameon=False, fontsize=7, ncol=5, loc="upper left")
    caption(fig, "Dashed: linear trend. " + WX_SRC)
    save(fig, "fig6_hot_days.png")
    t = pd.DataFrame(trends)
    t.to_csv(os.path.join(FIG, "hot_day_trends.csv"), index=False)
    print("\nTrend in hot days (days per decade):")
    print(t.to_string(index=False))


# ---------- Figure S1: where imported cases come from ----------
def fig_imported(df, since=2023):
    imp = df[~df.local & (df["year"] >= since)]
    if imp.empty or "country" not in imp:
        return
    top = imp.groupby("country")["n"].sum().nlargest(10).sort_values()
    top.to_csv(os.path.join(FIG, "imported_by_country.csv"))
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.barh(top.index.astype(str), top.values, color="#92c5de")
    ax.set_xlabel("Imported cases")
    ax.set_title(f"Figure S1. Top countries of infection for imported cases, "
                 f"{since}–{int(df['year'].max())}", loc="left")
    caption(fig, CDC_SRC)
    save(fig, "figS1_imported_countries.png")


def main():
    df = load_dengue()
    fig_annual(df)
    fig_outbreak(df, 2023)
    fig_geography(df)
    fig_imported(df)
    wx = load_weather()
    if wx is not None:
        fig_climate_lag(df, wx)
        fig_warming(wx)
    print(f"\nFigures saved to {FIG}")


if __name__ == "__main__":
    main()
