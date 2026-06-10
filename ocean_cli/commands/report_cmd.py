"""report 命令 - 生成日报月报、输出异常清单、比对历史均值"""
import os
from datetime import datetime
import click
import pandas as pd
from ..utils import (
    setup_logger,
    read_observation_file,
    parse_timestamp,
    compute_daily_stats,
    compute_monthly_stats,
    compare_with_history,
)


@click.command("report")
@click.option("--input", "-i", "input_file", required=True, type=click.Path(exists=True),
              help="已校验的数据文件")
@click.option("--output", "-o", "output_dir", required=True, type=click.Path(),
              help="输出目录")
@click.option("--type", "report_type", type=click.Choice(["daily", "monthly", "anomaly", "history", "all"]),
              default="all", help="报告类型")
@click.option("--history", "history_file", type=click.Path(exists=True),
              help="历史数据文件，用于均值比对")
@click.option("--deviation-threshold", default=20.0, type=float,
              help="历史均值偏离告警阈值(%)")
@click.option("--log-dir", "log_dir", default="./logs",
              help="日志目录")
def report_cmd(input_file, output_dir, report_type, history_file, deviation_threshold, log_dir):
    """生成数据报告：日报、月报、异常清单、历史均值比对"""
    logger = setup_logger(log_dir, "report")

    logger.info("=" * 60)
    logger.info("智慧海洋数据报告生成工具")
    logger.info("=" * 60)
    logger.info(f"输入文件: {input_file}")
    logger.info(f"输出目录: {output_dir}")
    logger.info(f"报告类型: {report_type}")
    if history_file:
        logger.info(f"历史数据: {history_file}")
        logger.info(f"偏离阈值: {deviation_threshold}%")
    logger.info("-" * 60)

    df = read_observation_file(input_file)
    logger.info(f"加载数据: {len(df)} 条记录")

    if "timestamp" in df.columns:
        df["timestamp"] = df["timestamp"].apply(
            lambda x: parse_timestamp(str(x)) if pd.notna(x) else None
        )
        df = df[df["timestamp"].notna()]

    if df.empty:
        logger.error("没有有效时间戳的数据")
        raise click.Abort()

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if report_type in ["daily", "all"]:
        daily_stats = compute_daily_stats(df)
        if not daily_stats.empty:
            daily_file = os.path.join(output_dir, f"daily_report_{timestamp}.csv")
            daily_stats.to_csv(daily_file, index=False, encoding="utf-8-sig")
            logger.info(f"日报已生成: {daily_file}")
            logger.info(f"  包含 {daily_stats['date'].nunique()} 天, {daily_stats['station_id'].nunique()} 个站点")

    if report_type in ["monthly", "all"]:
        monthly_stats = compute_monthly_stats(df)
        if not monthly_stats.empty:
            monthly_file = os.path.join(output_dir, f"monthly_report_{timestamp}.csv")
            monthly_stats.to_csv(monthly_file, index=False, encoding="utf-8-sig")
            logger.info(f"月报已生成: {monthly_file}")
            logger.info(f"  包含 {monthly_stats['month'].nunique()} 个月, {monthly_stats['station_id'].nunique()} 个站点")

    if report_type in ["anomaly", "all"]:
        anomaly_cols = ["timestamp", "station_id", "anomalies", "missing_fields", "device_status"]
        anomaly_cols = [c for c in anomaly_cols if c in df.columns]
        if "anomalies" in df.columns:
            anomaly_df = df[df["anomalies"].notna() & (df["anomalies"] != "")][anomaly_cols].copy()
            if not anomaly_df.empty:
                anomaly_file = os.path.join(output_dir, f"anomaly_report_{timestamp}.csv")
                anomaly_df.to_csv(anomaly_file, index=False, encoding="utf-8-sig")
                logger.info(f"异常清单已生成: {anomaly_file}")
                logger.info(f"  共 {len(anomaly_df)} 条异常记录")

        missing_df = df[df["missing_fields"].notna() & (df["missing_fields"] != "")][anomaly_cols].copy()
        if not missing_df.empty:
            missing_file = os.path.join(output_dir, f"missing_report_{timestamp}.csv")
            missing_df.to_csv(missing_file, index=False, encoding="utf-8-sig")
            logger.info(f"缺测清单已生成: {missing_file}")
            logger.info(f"  共 {len(missing_df)} 条缺测记录")

        offline_df = df[df["device_status"] == "离线"][anomaly_cols].copy()
        if not offline_df.empty:
            offline_file = os.path.join(output_dir, f"offline_report_{timestamp}.csv")
            offline_df.to_csv(offline_file, index=False, encoding="utf-8-sig")
            logger.info(f"离线清单已生成: {offline_file}")
            logger.info(f"  共 {len(offline_df)} 条离线记录")

    if report_type in ["history", "all"] and history_file:
        history_df = read_observation_file(history_file)
        if "timestamp" in history_df.columns:
            history_df["timestamp"] = history_df["timestamp"].apply(
                lambda x: parse_timestamp(str(x)) if pd.notna(x) else None
            )
            history_df = history_df[history_df["timestamp"].notna()]

        compare_fields = [
            "water_level", "water_temperature", "salinity",
            "wind_speed", "air_temperature", "air_pressure", "wave_height",
        ]
        history_anomalies = compare_with_history(df, history_df, compare_fields, deviation_threshold)

        if not history_anomalies.empty:
            history_file_out = os.path.join(output_dir, f"history_compare_{timestamp}.csv")
            history_anomalies.to_csv(history_file_out, index=False, encoding="utf-8-sig")
            logger.info(f"历史均值比对报告已生成: {history_file_out}")
            logger.info(f"  共 {len(history_anomalies)} 条偏离记录")

            summary_file = os.path.join(output_dir, f"history_summary_{timestamp}.txt")
            with open(summary_file, "w", encoding="utf-8") as f:
                f.write("历史均值比对摘要\n")
                f.write("=" * 40 + "\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"偏离阈值: {deviation_threshold}%\n")
                f.write(f"异常记录数: {len(history_anomalies)}\n\n")
                f.write("按字段统计:\n")
                field_counts = history_anomalies["field"].value_counts()
                for field, count in field_counts.items():
                    f.write(f"  {field}: {count} 条\n")
                f.write("\n按站点统计:\n")
                station_counts = history_anomalies["station_id"].value_counts()
                for sid, count in station_counts.items():
                    f.write(f"  {sid}: {count} 条\n")
            logger.info(f"比对摘要已保存: {summary_file}")
        else:
            logger.info("未发现明显偏离历史均值的记录")

    summary_file = os.path.join(output_dir, f"report_summary_{timestamp}.txt")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("智慧海洋数据报告摘要\n")
        f.write("=" * 40 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"输入文件: {input_file}\n")
        f.write(f"报告类型: {report_type}\n")
        f.write(f"数据记录数: {len(df)}\n")
        if "station_id" in df.columns:
            f.write(f"站点数: {df['station_id'].nunique()}\n")
        if "timestamp" in df.columns:
            f.write(f"时间范围: {df['timestamp'].min()} ~ {df['timestamp'].max()}\n")

    logger.info(f"报告摘要已保存: {summary_file}")
    logger.info("报告生成完成!")
