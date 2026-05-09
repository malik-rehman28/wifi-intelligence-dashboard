"""
Wi-Fi Intelligence · DS-211 — FastAPI Backend
==============================================
Serves the static HTML/CSS/JS frontend and exposes REST API endpoints
for the ML pipeline (Random Forest, ARIMA, ANOVA).

data_pipeline.py is intentionally untouched.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import pandas as pd
import numpy as np
import os

# ── ML pipeline (NEVER modified) ──────────────────────────────────────────────
from data_pipeline import (
    load_and_clean_data,
    train_rf_model,
    train_arima_model,
    run_anova_test,
)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="Wi-Fi Intelligence · DS-211", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup: load data & train models once ────────────────────────────────────
print("[startup] Loading data and training models…")
df           = load_and_clean_data()
rf_model, rf_columns = train_rf_model(df)
arima_model  = train_arima_model(df)
f_stat, p_value = run_anova_test(df)
locations_list  = sorted(df["Location"].unique().tolist())

TASK_REQUIREMENTS = {
    "Basic Browsing / Email":      5,
    "Online Exam (Canvas / Zoom)": 15,
    "Video Call / Teams Meeting":  10,
    "Download Large Dataset":      40,
    "Upload Assignment":            8,
}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
print("[startup] API ready.")

# ── Static files (frontend) ───────────────────────────────────────────────────
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def serve_landing():
    """Serve the cinematic landing / entry page."""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/dashboard")
def serve_frontend():
    """Serve the main HTML dashboard."""
    return FileResponse(os.path.join(STATIC_DIR, "dashboard.html"))

@app.get("/planner")
def serve_planner():
    """Serve the Week Planner page."""
    return FileResponse(os.path.join(STATIC_DIR, "planner.html"))

@app.get("/zones")
def serve_zones():
    """Serve the Compare Zones page."""
    return FileResponse(os.path.join(STATIC_DIR, "zones.html"))

@app.get("/info")
def serve_info():
    """Serve the Model Info page."""
    return FileResponse(os.path.join(STATIC_DIR, "info.html"))

# ══════════════════════════════════════════════════════════════════════════════
#  API ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

# ── /api/meta — initial dashboard data ───────────────────────────────────────
@app.get("/api/meta")
def get_meta():
    """Return all static data needed to bootstrap the dashboard."""
    avg_speed   = round(float(df["Download_Mbps"].mean()), 2)
    peak_zone   = df.groupby("Location")["Download_Mbps"].mean().idxmax()
    avg_latency = round(float(df["Latency_ms_estimated"].mean()), 2)

    return {
        "avg_speed":   avg_speed,
        "peak_zone":   peak_zone,
        "avg_latency": avg_latency,
        "locations":   locations_list,
        "tasks":       list(TASK_REQUIREMENTS.keys()),
        "task_requirements": TASK_REQUIREMENTS,
        "days":        DAYS,
        "total_readings": len(df),
    }

# ── /api/predict — RF speed prediction ───────────────────────────────────────
class PredictRequest(BaseModel):
    location: str
    hour: int
    day: int
    task: str = "Basic Browsing / Email"

@app.post("/api/predict")
def predict_speed(req: PredictRequest):
    """Random Forest speed prediction for a given location/hour/day."""
    is_peak = 1 if 8 <= req.hour <= 16 else 0
    row = pd.DataFrame({
        "Hour_of_Day":  [req.hour],
        "Day_of_Week":  [req.day],
        "Is_Peak_Hour": [is_peak],
        "Location":     [req.location],
    })
    row_enc = pd.get_dummies(row).reindex(columns=rf_columns, fill_value=0)
    speed   = round(float(rf_model.predict(row_enc)[0]), 2)
    req_mbps = TASK_REQUIREMENTS.get(req.task, 5)

    if speed >= req_mbps:
        verdict, verdict_cls = "FEASIBLE", "green"
    elif speed >= req_mbps * 0.65:
        verdict, verdict_cls = "MARGINAL", "amber"
    else:
        verdict, verdict_cls = "INSUFFICIENT", "red"

    return {
        "location":      req.location,
        "predicted_mbps": speed,
        "threshold_mbps": req_mbps,
        "verdict":        verdict,
        "verdict_cls":    verdict_cls,
        "is_peak":        bool(is_peak),
    }

# ── /api/arima — ARIMA latency forecast ──────────────────────────────────────
@app.get("/api/arima")
def get_arima():
    """Return historical latency + 12-step ARIMA forecast."""
    ts = (
        df.groupby("Timestamp")["Latency_ms_estimated"]
        .mean()
        .sort_index()
        .reset_index()
    )
    historical = [round(v, 2) for v in ts["Latency_ms_estimated"].tolist()]
    labels_h   = [str(t)[:16] for t in ts["Timestamp"].tolist()]

    forecast, forecast_labels = [], []
    if arima_model:
        fc = arima_model.forecast(steps=12)
        forecast = [round(v, 2) for v in fc.tolist()]
        # Generate synthetic future timestamps for labels
        last_ts = ts["Timestamp"].iloc[-1]
        for i in range(1, 13):
            forecast_labels.append(f"F+{i}")

    return {
        "labels":           labels_h,
        "historical":       historical,
        "forecast_labels":  forecast_labels,
        "forecast":         forecast,
        "band_upper":       [round(v * 1.1, 2) for v in forecast],
        "band_lower":       [round(v * 0.9, 2) for v in forecast],
    }

# ── /api/feature-importance — RF feature importances ─────────────────────────
@app.get("/api/feature-importance")
def get_feature_importance():
    """Return top-15 RF feature importances."""
    series = (
        pd.Series(rf_model.feature_importances_, index=rf_columns)
        .sort_values(ascending=False)
        .head(15)
    )
    threshold = float(series.quantile(0.75))
    return {
        "features":   series.index.tolist(),
        "importance": [round(v, 5) for v in series.values.tolist()],
        "threshold":  round(threshold, 5),
    }

# ── /api/anova — ANOVA test results + per-location means ─────────────────────
@app.get("/api/anova")
def get_anova():
    """Return ANOVA stats and per-location average speeds."""
    loc_means = (
        df.groupby("Location")["Download_Mbps"]
        .mean()
        .sort_values(ascending=False)
    )
    return {
        "f_stat":    round(float(f_stat), 4),
        "p_value":   round(float(p_value), 6),
        "significant": bool(p_value < 0.05),
        "locations": loc_means.index.tolist(),
        "means":     [round(v, 2) for v in loc_means.values.tolist()],
    }

# ── /api/dashboard_data — single bootstrap call for the frontend ──────────────
@app.get("/api/dashboard_data")
def get_dashboard_data():
    """
    Composite endpoint: returns meta + ARIMA + RF importances + ANOVA in one
    JSON payload so the frontend only needs a single fetch on load.
    """
    # ── meta ──────────────────────────────────────────────────────────────────
    avg_speed   = round(float(df["Download_Mbps"].mean()), 2)
    peak_zone   = df.groupby("Location")["Download_Mbps"].mean().idxmax()
    avg_latency = round(float(df["Latency_ms_estimated"].mean()), 2)

    # ── ARIMA ─────────────────────────────────────────────────────────────────
    ts = (
        df.groupby("Timestamp")["Latency_ms_estimated"]
        .mean().sort_index().reset_index()
    )
    historical     = [round(v, 2) for v in ts["Latency_ms_estimated"].tolist()]
    labels_h       = [str(t)[:16] for t in ts["Timestamp"].tolist()]
    forecast, fc_labels, band_upper, band_lower = [], [], [], []
    if arima_model:
        fc          = arima_model.forecast(steps=12)
        forecast    = [round(v, 2) for v in fc.tolist()]
        fc_labels   = [f"F+{i}" for i in range(1, 13)]
        band_upper  = [round(v * 1.1, 2) for v in forecast]
        band_lower  = [round(v * 0.9, 2) for v in forecast]

    # ── RF feature importance ─────────────────────────────────────────────────
    fi_series = (
        pd.Series(rf_model.feature_importances_, index=rf_columns)
        .sort_values(ascending=False).head(15)
    )
    fi_threshold = float(fi_series.quantile(0.75))

    # ── ANOVA ─────────────────────────────────────────────────────────────────
    loc_means = (
        df.groupby("Location")["Download_Mbps"]
        .mean().sort_values(ascending=False)
    )

    return {
        # meta
        "avg_speed":        avg_speed,
        "peak_zone":        peak_zone,
        "avg_latency":      avg_latency,
        "locations":        locations_list,
        "tasks":            list(TASK_REQUIREMENTS.keys()),
        "task_requirements": TASK_REQUIREMENTS,
        "days":             DAYS,
        "total_readings":   len(df),
        # arima
        "arima": {
            "labels":          labels_h,
            "historical":      historical,
            "forecast_labels": fc_labels,
            "forecast":        forecast,
            "band_upper":      band_upper,
            "band_lower":      band_lower,
        },
        # rf importance
        "rf_importance": {
            "features":   fi_series.index.tolist(),
            "importance": [round(v, 5) for v in fi_series.values.tolist()],
            "threshold":  round(fi_threshold, 5),
        },
        # anova
        "anova": {
            "f_stat":      round(float(f_stat), 4),
            "p_value":     round(float(p_value), 6),
            "significant": bool(p_value < 0.05),
            "locations":   loc_means.index.tolist(),
            "means":       [round(v, 2) for v in loc_means.values.tolist()],
        },
    }


# ── /api/heatmap — hourly speeds per location ────────────────────────────────
@app.get("/api/heatmap")
def get_heatmap():
    """Return mean download speed by location × hour (for sparklines)."""
    pivot = (
        df.pivot_table("Download_Mbps", "Location", "Hour_of_Day", "mean")
        .fillna(0)
        .round(2)
    )
    return {
        "locations": pivot.index.tolist(),
        "hours":     [int(c) for c in pivot.columns.tolist()],
        "data":      pivot.values.tolist(),
    }