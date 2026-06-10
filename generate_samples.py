"""生成示例观测数据用于测试"""
import os
import random
from datetime import datetime, timedelta
import pandas as pd


def generate_sample_data(output_dir: str = "./sample_data"):
    os.makedirs(output_dir, exist_ok=True)

    stations = [
        ("FB001", "buoy", "浮标站1"),
        ("FB002", "buoy", "浮标站2"),
        ("AZ001", "shore", "岸基站1"),
        ("AZ002", "shore", "岸基站2"),
    ]

    end_time = datetime(2026, 6, 10, 12, 0, 0)
    start_time = end_time - timedelta(days=30)

    for station_id, station_type, station_name in stations:
        records = []
        current = start_time
        while current <= end_time:
            record = {
                "timestamp": current.strftime("%Y-%m-%d %H:%M:%S"),
                "station_id": station_id,
                "station_name": station_name,
                "water_level": round(random.uniform(-1.5, 3.5), 2),
                "water_temperature": round(random.uniform(18.0, 28.0), 1),
                "salinity": round(random.uniform(28.0, 35.0), 1),
                "wind_speed": round(random.uniform(0.5, 25.0), 1),
                "wind_direction": round(random.uniform(0, 360), 0),
                "air_temperature": round(random.uniform(15.0, 35.0), 1),
                "air_pressure": round(random.uniform(990.0, 1030.0), 1),
                "wave_height": round(random.uniform(0.1, 4.0), 2),
                "wave_period": round(random.uniform(3.0, 12.0), 1),
            }

            if random.random() < 0.05:
                record["water_temperature"] = round(random.uniform(-5, 40), 1)
            if random.random() < 0.03:
                record["water_level"] = None
            if random.random() < 0.02:
                record["salinity"] = 45.0

            records.append(record)
            current += timedelta(hours=1)

        df = pd.DataFrame(records)
        output_file = os.path.join(output_dir, f"{station_id}_data.csv")
        df.to_csv(output_file, index=False, encoding="utf-8-sig")
        print(f"生成: {output_file} ({len(df)} 条记录)")

    history_records = []
    current = start_time - timedelta(days=365)
    while current < start_time:
        for station_id, station_type, _ in stations:
            record = {
                "timestamp": current.strftime("%Y-%m-%d %H:%M:%S"),
                "station_id": station_id,
                "water_level": round(random.uniform(-1.0, 3.0), 2),
                "water_temperature": round(random.uniform(15.0, 30.0), 1),
                "salinity": round(random.uniform(29.0, 34.0), 1),
                "wind_speed": round(random.uniform(1.0, 20.0), 1),
                "air_temperature": round(random.uniform(12.0, 38.0), 1),
                "air_pressure": round(random.uniform(995.0, 1025.0), 1),
                "wave_height": round(random.uniform(0.2, 3.5), 2),
            }
            history_records.append(record)
        current += timedelta(hours=6)

    history_df = pd.DataFrame(history_records)
    history_file = os.path.join(output_dir, "history_data.csv")
    history_df.to_csv(history_file, index=False, encoding="utf-8-sig")
    print(f"生成: {history_file} ({len(history_df)} 条历史记录)")

    print(f"\n示例数据已生成到 {output_dir}/ 目录")
    return output_dir


if __name__ == "__main__":
    generate_sample_data()
