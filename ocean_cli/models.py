"""核心数据模型与常量定义"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any

STATION_TYPES = {
    "buoy": "浮标站",
    "shore": "岸基站",
}

OBSERVATION_FIELDS = [
    "timestamp",
    "station_id",
    "station_type",
    "water_level",
    "water_temperature",
    "salinity",
    "wind_speed",
    "wind_direction",
    "air_temperature",
    "air_pressure",
    "wave_height",
    "wave_period",
    "device_status",
]

THRESHOLDS = {
    "water_level": {"min": -5.0, "max": 10.0, "unit": "m"},
    "water_temperature": {"min": -2.0, "max": 35.0, "unit": "℃"},
    "salinity": {"min": 0.0, "max": 40.0, "unit": "PSU"},
    "wind_speed": {"min": 0.0, "max": 50.0, "unit": "m/s"},
    "air_temperature": {"min": -20.0, "max": 45.0, "unit": "℃"},
    "air_pressure": {"min": 900.0, "max": 1050.0, "unit": "hPa"},
    "wave_height": {"min": 0.0, "max": 20.0, "unit": "m"},
}

DEVICE_STATUS_NORMAL = "正常"
DEVICE_STATUS_ABNORMAL = "异常"
DEVICE_STATUS_OFFLINE = "离线"
DEVICE_STATUS_UNKNOWN = "未知"


@dataclass
class ObservationRecord:
    timestamp: datetime
    station_id: str
    station_type: str
    water_level: Optional[float] = None
    water_temperature: Optional[float] = None
    salinity: Optional[float] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[float] = None
    air_temperature: Optional[float] = None
    air_pressure: Optional[float] = None
    wave_height: Optional[float] = None
    wave_period: Optional[float] = None
    device_status: str = DEVICE_STATUS_UNKNOWN
    anomalies: List[str] = field(default_factory=list)
    missing_fields: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "station_id": self.station_id,
            "station_type": self.station_type,
            "water_level": self.water_level,
            "water_temperature": self.water_temperature,
            "salinity": self.salinity,
            "wind_speed": self.wind_speed,
            "wind_direction": self.wind_direction,
            "air_temperature": self.air_temperature,
            "air_pressure": self.air_pressure,
            "wave_height": self.wave_height,
            "wave_period": self.wave_period,
            "device_status": self.device_status,
            "anomalies": ";".join(self.anomalies),
            "missing_fields": ";".join(self.missing_fields),
        }


@dataclass
class DataQualityReport:
    total_records: int = 0
    valid_records: int = 0
    missing_count: Dict[str, int] = field(default_factory=dict)
    anomaly_count: Dict[str, int] = field(default_factory=dict)
    device_status_summary: Dict[str, int] = field(default_factory=dict)
    station_stats: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    time_range: Optional[tuple] = None
