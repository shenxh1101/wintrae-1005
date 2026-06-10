"""工具函数模块"""
import os
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
import pandas as pd
from .models import OBSERVATION_FIELDS, THRESHOLDS, DEVICE_STATUS_NORMAL, DEVICE_STATUS_ABNORMAL, DEVICE_STATUS_OFFLINE


def setup_logger(log_dir: str, command: str) -> logging.Logger:
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"ocean_{command}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

    logger = logging.getLogger(f"ocean_{command}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter("%(message)s")
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    logger.info(f"日志文件: {log_file}")
    return logger


def parse_timestamp(ts_str: str) -> Optional[datetime]:
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y%m%d%H%M%S",
        "%Y-%m-%dT%H:%M:%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(ts_str.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


def read_observation_file(filepath: str) -> pd.DataFrame:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(filepath)
    elif ext in [".xlsx", ".xls"]:
        df = pd.read_excel(filepath)
    elif ext == ".json":
        df = pd.read_json(filepath)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    return df


def detect_station_type(station_id: str) -> str:
    sid = station_id.upper()
    if sid.startswith("FB") or sid.startswith("BUOY") or "浮标" in station_id:
        return "buoy"
    if sid.startswith("AZ") or sid.startswith("SHORE") or "岸基" in station_id:
        return "shore"
    return "unknown"


def filter_by_station(df: pd.DataFrame, station_ids: Optional[List[str]] = None) -> pd.DataFrame:
    if not station_ids:
        return df
    return df[df["station_id"].astype(str).str.strip().isin(station_ids)].copy()


def filter_by_time_range(
    df: pd.DataFrame,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    time_col: str = "timestamp",
) -> pd.DataFrame:
    if df.empty:
        return df

    result = df.copy()
    if time_col not in result.columns:
        return result

    result[time_col] = result[time_col].apply(
        lambda x: parse_timestamp(str(x)) if pd.notna(x) else None
    )
    result = result[result[time_col].notna()]

    if start_time:
        result = result[result[time_col] >= start_time]
    if end_time:
        result = result[result[time_col] <= end_time]

    return result


def check_value_range(field: str, value: float) -> Tuple[bool, str]:
    if field not in THRESHOLDS:
        return True, ""
    th = THRESHOLDS[field]
    if value < th["min"] or value > th["max"]:
        return False, f"{field}={value}{th['unit']} 超出正常范围 [{th['min']}, {th['max']}]"
    return True, ""


def determine_device_status(row: pd.Series, missing_fields: List[str], anomalies: List[str]) -> str:
    if len(missing_fields) >= 5:
        return DEVICE_STATUS_OFFLINE
    if anomalies:
        return DEVICE_STATUS_ABNORMAL
    return DEVICE_STATUS_NORMAL


def compute_daily_stats(df: pd.DataFrame, date_col: str = "timestamp") -> pd.DataFrame:
    if df.empty:
        return df

    daily = df.copy()
    daily["date"] = daily[date_col].dt.date

    numeric_cols = [
        "water_level", "water_temperature", "salinity",
        "wind_speed", "air_temperature", "air_pressure", "wave_height",
    ]
    numeric_cols = [c for c in numeric_cols if c in daily.columns]

    agg_dict = {col: ["count", "mean", "min", "max", "std"] for col in numeric_cols}
    result = daily.groupby(["station_id", "date"]).agg(agg_dict).round(3)
    result.columns = ["_".join(col) for col in result.columns]
    return result.reset_index()


def compute_monthly_stats(df: pd.DataFrame, date_col: str = "timestamp") -> pd.DataFrame:
    if df.empty:
        return df

    monthly = df.copy()
    monthly["month"] = monthly[date_col].dt.to_period("M").astype(str)

    numeric_cols = [
        "water_level", "water_temperature", "salinity",
        "wind_speed", "air_temperature", "air_pressure", "wave_height",
    ]
    numeric_cols = [c for c in numeric_cols if c in monthly.columns]

    agg_dict = {col: ["count", "mean", "min", "max", "std"] for col in numeric_cols}
    result = monthly.groupby(["station_id", "month"]).agg(agg_dict).round(3)
    result.columns = ["_".join(col) for col in result.columns]
    return result.reset_index()


def compare_with_history(
    current_df: pd.DataFrame,
    history_df: pd.DataFrame,
    fields: List[str],
    threshold_pct: float = 20.0,
) -> pd.DataFrame:
    if current_df.empty or history_df.empty:
        return pd.DataFrame()

    anomalies = []
    for field in fields:
        if field not in current_df.columns or field not in history_df.columns:
            continue

        hist_mean = history_df[field].mean()
        if pd.isna(hist_mean) or hist_mean == 0:
            continue

        for _, row in current_df.iterrows():
            val = row.get(field)
            if pd.isna(val):
                continue
            deviation = abs((val - hist_mean) / hist_mean * 100)
            if deviation > threshold_pct:
                anomalies.append({
                    "timestamp": row.get("timestamp"),
                    "station_id": row.get("station_id"),
                    "field": field,
                    "current_value": val,
                    "historical_mean": round(hist_mean, 3),
                    "deviation_pct": round(deviation, 2),
                })

    return pd.DataFrame(anomalies)


def filter_by_conditions(
    df: pd.DataFrame,
    water_level_min: Optional[float] = None,
    water_level_max: Optional[float] = None,
    water_temp_min: Optional[float] = None,
    water_temp_max: Optional[float] = None,
    salinity_min: Optional[float] = None,
    salinity_max: Optional[float] = None,
) -> pd.DataFrame:
    result = df.copy()

    if water_level_min is not None and "water_level" in result.columns:
        result = result[result["water_level"] >= water_level_min]
    if water_level_max is not None and "water_level" in result.columns:
        result = result[result["water_level"] <= water_level_max]

    if water_temp_min is not None and "water_temperature" in result.columns:
        result = result[result["water_temperature"] >= water_temp_min]
    if water_temp_max is not None and "water_temperature" in result.columns:
        result = result[result["water_temperature"] <= water_temp_max]

    if salinity_min is not None and "salinity" in result.columns:
        result = result[result["salinity"] >= salinity_min]
    if salinity_max is not None and "salinity" in result.columns:
        result = result[result["salinity"] <= salinity_max]

    return result
