"""check 命令 - 校验缺测与异常值、补充设备状态"""
import os
from datetime import datetime
import click
import pandas as pd
from ..utils import (
    setup_logger,
    read_observation_file,
    parse_timestamp,
    check_value_range,
    determine_device_status,
)
from ..models import THRESHOLDS, OBSERVATION_FIELDS


@click.command("check")
@click.option("--input", "-i", "input_file", required=True, type=click.Path(exists=True),
              help="已导入的数据文件")
@click.option("--output", "-o", "output_dir", required=True, type=click.Path(),
              help="输出目录")
@click.option("--anomaly-threshold", default=20.0, type=float,
              help="历史均值偏离告警阈值(%)")
@click.option("--log-dir", "log_dir", default="./logs",
              help="日志目录")
def check_cmd(input_file, output_dir, anomaly_threshold, log_dir):
    """校验数据质量：缺测值、异常值、补充设备状态"""
    logger = setup_logger(log_dir, "check")

    logger.info("=" * 60)
    logger.info("智慧海洋数据质量校验工具")
    logger.info("=" * 60)
    logger.info(f"输入文件: {input_file}")
    logger.info(f"输出目录: {output_dir}")
    logger.info(f"异常偏离阈值: {anomaly_threshold}%")
    logger.info("-" * 60)

    df = read_observation_file(input_file)
    logger.info(f"加载数据: {len(df)} 条记录")

    if "timestamp" in df.columns:
        df["timestamp"] = df["timestamp"].apply(
            lambda x: parse_timestamp(str(x)) if pd.notna(x) else None
        )

    numeric_fields = list(THRESHOLDS.keys())

    df["missing_fields"] = ""
    df["anomalies"] = ""
    df["device_status"] = "未知"

    missing_count = {field: 0 for field in numeric_fields}
    anomaly_count = {field: 0 for field in numeric_fields}
    device_status_count = {"正常": 0, "异常": 0, "离线": 0, "未知": 0}

    anomaly_records = []

    for idx, row in df.iterrows():
        missing = []
        anomalies = []

        for field in numeric_fields:
            if field in df.columns:
                val = row.get(field)
                if pd.isna(val):
                    missing.append(field)
                    missing_count[field] += 1
                else:
                    try:
                        val_float = float(val)
                        is_valid, msg = check_value_range(field, val_float)
                        if not is_valid:
                            anomalies.append(msg)
                            anomaly_count[field] += 1
                            anomaly_records.append({
                                "row": idx + 2,
                                "timestamp": row.get("timestamp"),
                                "station_id": row.get("station_id"),
                                "field": field,
                                "value": val_float,
                                "issue": msg,
                            })
                    except (ValueError, TypeError):
                        anomalies.append(f"{field} 格式错误: {val}")
                        anomaly_count[field] += 1

        device_status = determine_device_status(row, missing, anomalies)
        device_status_count[device_status] += 1

        df.at[idx, "missing_fields"] = ";".join(missing)
        df.at[idx, "anomalies"] = ";".join(anomalies)
        df.at[idx, "device_status"] = device_status

    logger.info("-" * 60)
    logger.info("缺测统计:")
    for field, count in missing_count.items():
        if count > 0:
            pct = count / len(df) * 100
            logger.info(f"  {field}: {count} 条 ({pct:.1f}%)")

    logger.info("-" * 60)
    logger.info("异常值统计:")
    for field, count in anomaly_count.items():
        if count > 0:
            pct = count / len(df) * 100
            logger.info(f"  {field}: {count} 条 ({pct:.1f}%)")

    logger.info("-" * 60)
    logger.info("设备状态统计:")
    for status, count in device_status_count.items():
        if count > 0:
            pct = count / len(df) * 100
            logger.info(f"  {status}: {count} 条 ({pct:.1f}%)")

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    checked_file = os.path.join(output_dir, f"checked_data_{timestamp}.csv")
    df.to_csv(checked_file, index=False, encoding="utf-8-sig")
    logger.info(f"校验后数据已保存: {checked_file}")

    if anomaly_records:
        anomaly_df = pd.DataFrame(anomaly_records)
        anomaly_file = os.path.join(output_dir, f"anomaly_list_{timestamp}.csv")
        anomaly_df.to_csv(anomaly_file, index=False, encoding="utf-8-sig")
        logger.info(f"异常清单已保存: {anomaly_file}")

    quality_file = os.path.join(output_dir, f"quality_report_{timestamp}.txt")
    with open(quality_file, "w", encoding="utf-8") as f:
        f.write("智慧海洋数据质量报告\n")
        f.write("=" * 40 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"输入文件: {input_file}\n")
        f.write(f"总记录数: {len(df)}\n\n")

        f.write("一、缺测统计\n")
        f.write("-" * 30 + "\n")
        total_missing = sum(missing_count.values())
        f.write(f"总缺测次数: {total_missing}\n")
        for field, count in missing_count.items():
            th = THRESHOLDS[field]
            f.write(f"  {field} ({th['unit']}): {count} 条\n")

        f.write("\n二、异常值统计\n")
        f.write("-" * 30 + "\n")
        total_anomaly = sum(anomaly_count.values())
        f.write(f"总异常次数: {total_anomaly}\n")
        for field, count in anomaly_count.items():
            th = THRESHOLDS[field]
            f.write(f"  {field} (范围 {th['min']}-{th['max']}{th['unit']}): {count} 条\n")

        f.write("\n三、设备状态统计\n")
        f.write("-" * 30 + "\n")
        for status, count in device_status_count.items():
            f.write(f"  {status}: {count} 条\n")

        f.write("\n四、质量评分\n")
        f.write("-" * 30 + "\n")
        valid_count = device_status_count["正常"]
        quality_score = valid_count / len(df) * 100 if len(df) > 0 else 0
        f.write(f"数据质量评分: {quality_score:.1f} 分\n")
        f.write(f"完整率: {(1 - total_missing / (len(df) * len(numeric_fields))) * 100:.1f}%\n")
        f.write(f"合格率: {(1 - total_anomaly / len(df)) * 100:.1f}%\n")

    logger.info(f"质量报告已保存: {quality_file}")
    logger.info("校验完成!")
