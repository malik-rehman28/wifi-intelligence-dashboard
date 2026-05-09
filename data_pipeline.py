import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from statsmodels.tsa.arima.model import ARIMA
import scipy.stats as stats
import warnings

# Only suppress known harmless statsmodels noise — not everything
warnings.filterwarnings('ignore', category=UserWarning, module='statsmodels')


def load_and_clean_data(csv_path: str = 'wifi_data.csv') -> pd.DataFrame:
    """Load the Google Form CSV, clean it, and engineer features."""

    df = pd.read_csv(csv_path, skipinitialspace=True)

    # 1. RENAME BY POSITION (avoids text-matching issues with Google Form headers)
    #    0 = Timestamp, 1 = Location, 5 = Download Speed
    df = df.rename(columns={
        df.columns[0]: 'Timestamp',
        df.columns[1]: 'Location',
        df.columns[5]: 'Download_Mbps',
    })

    # 2. CLEAN DOWNLOAD SPEED
    #    Strip stray quotes/spaces, convert to numeric, cap at 100 Mbps
    df['Download_Mbps'] = (
        df['Download_Mbps']
        .astype(str)
        .str.replace('"', '', regex=False)
        .str.strip()
    )
    df['Download_Mbps'] = pd.to_numeric(df['Download_Mbps'], errors='coerce')
    df['Download_Mbps'] = df['Download_Mbps'].clip(upper=100)  # cap once, cleanly

    # 3. CLEAN TIMESTAMP
    #    Strip quotes and the GMT+5 suffix so pandas can parse it
    df['Timestamp'] = (
        df['Timestamp']
        .astype(str)
        .str.replace('"', '', regex=False)
        .str.replace(r'\s*GMT\+5', '', regex=True)
        .str.strip()
    )
    df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')

    # 4. DROP CORRUPTED ROWS (duplicate headers, unparseable dates, missing speeds)
    df = df.dropna(subset=['Timestamp', 'Download_Mbps'])

    # 5. FEATURE ENGINEERING
    df['Hour_of_Day']  = df['Timestamp'].dt.hour
    df['Day_of_Week']  = df['Timestamp'].dt.dayofweek
    df['Is_Peak_Hour'] = (df['Hour_of_Day'].between(8, 16)).astype(int)

    # 6. ESTIMATED LATENCY
    #    NOTE: This is derived from speed, not directly measured.
    #    High speed → low latency. Used for ARIMA time-series modelling.
    df['Latency_ms_estimated'] = df['Download_Mbps'].apply(
        lambda x: 500 if x < 2 else max(10, 100 - x)
    )

    return df


def train_rf_model(df: pd.DataFrame):
    """
    Train a Random Forest to predict download speed.
    Returns the fitted model and the column list needed for inference.
    Also prints a test-set R² so you know how well it generalises.
    """
    model_data = df[
        ['Hour_of_Day', 'Day_of_Week', 'Is_Peak_Hour', 'Location', 'Download_Mbps']
    ].dropna()

    X = pd.get_dummies(model_data[['Hour_of_Day', 'Day_of_Week', 'Is_Peak_Hour', 'Location']])
    y = model_data['Download_Mbps']

    # Hold out 20 % for evaluation
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    rf_model = RandomForestRegressor(n_estimators=100, random_state=42)
    rf_model.fit(X_train, y_train)

    r2 = rf_model.score(X_test, y_test)
    print(f"[RF] Test-set R² score: {r2:.3f}")

    return rf_model, X.columns


def train_arima_model(df: pd.DataFrame):
    """
    Fit ARIMA(1,1,1) on the estimated latency time series.
    Returns the fitted model, or None if fitting fails.
    """
    ts_data = (
        df.groupby('Timestamp')['Latency_ms_estimated']
        .mean()
        .sort_index()
    )

    try:
        model = ARIMA(ts_data.values, order=(1, 1, 1))
        return model.fit()
    except Exception as e:
        print(f"[ARIMA] Model fitting failed: {e}")
        return None


def run_anova_test(df: pd.DataFrame):
    """
    One-Way ANOVA: does location significantly affect download speed?
    Skips locations with fewer than 2 readings to avoid divide-by-zero.
    Returns (f_stat, p_value), or (0, 1.0) if there is not enough data.
    """
    locations   = df['Location'].unique()
    data_groups = [
        df[df['Location'] == loc]['Download_Mbps'].dropna()
        for loc in locations
    ]
    data_groups = [g for g in data_groups if len(g) > 1]

    if len(data_groups) < 2:
        print("[ANOVA] Not enough groups for ANOVA — returning defaults.")
        return 0, 1.0

    f_stat, p_value = stats.f_oneway(*data_groups)
    return f_stat, p_value