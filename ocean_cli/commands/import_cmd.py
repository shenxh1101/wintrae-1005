"""import 命令 - 导入观测文件、指定站点编号和时间范围"""
import os
import glob
from datetime import datetime
import click
import pandas as pd
from ..utils import (
    setup_logger,
    read_observation_file,
    parse_timestamp,
    detect_station_type,
    filter_by_station,
    filter_by_time_range,
)
from ..models import OBSERVATION_FIELDS


@click.command("import")
@click.option("--input", "-i", "input_path", required=True, type=click.Path(exists=True),
              help="观测文件路径或目录")
@click.option("--output", "-o", "output_dir", required=True, type=click.Path(),
              help="输出目录")
@click.option("--station", "-s", "stations", multiple=True,
              help="站点编号，可多次指定")
@click.option("--start-time", "start_time_str",
              help="开始时间，格式: YYYY-MM-DD HH:MM:SS")
@click.option("--end-time", "end_time_str",
              help="结束时间，格式: YYYY-MM-DD HH:MM:SS")
@click.option("--recursive/--no-recursive", default=False,
              help="递归扫描目录")
@click.option("--log-dir", "log_dir", default="./logs",
              help="日志目录")
def import_cmd(input_path, output_dir, stations, start_time_str, end_time_str, recursive, log_dir):
    """导入观测文件，支持按站点和时间范围筛选"""
    logger = setup_logger(log_dir, "import")

    logger.info("=" * 60)
    logger.info("智慧海洋数据导入工具")
    logger.info("=" * 60)
    logger.info(f"输入路径: {input_path}")
    logger.info(f"输出目录: {output_dir}")
    if stations:
        logger.info(f"筛选站点: {', '.join(stations)}")
    if start_time_str:
        logger.info(f"开始时间: {start_time_str}")
    if end_time_str:
        logger.info(f"结束时间: {end_time_str}")
    logger.info("-" * 60)

    start_time = parse_timestamp(start_time_str) if start_time_str else None
    end_time = parse_timestamp(end_time_str) if end_time_str else None

    if start_time_str and start_time is None:
        logger.error(f"开始时间格式错误: {start_time_str}")
        raise click.Abort()
    if end_time_str and end_time is None:
        logger.error(f"结束时间格式错误: {end_time_str}")
        raise click.Abort()

    files = []
    if os.path.isfile(input_path):
        files = [input_path]
    elif os.path.isdir(input_path):
        pattern = "**/*" if recursive else "*"
        for ext in [".csv", ".xlsx", ".xls", ".json"]:
            files.extend(glob.glob(os.path.join(input_path, pattern + ext), recursive=recursive))

    if not files:
        logger.error("未找到任何观测文件")
        raise click.Abort()

    logger.info(f"找到 {len(files)} 个观测文件")

    all_data = []
    for idx, filepath in enumerate(files, 1):
        logger.info(f"[{idx}/{len(files)}] 处理文件: {os.path.basename(filepath)}")
        try:
            df = read_observation_file(filepath)
            logger.info(f"  原始记录数: {len(df)}")

            if "station_id" in df.columns and "station_type" not in df.columns:
                df["station_type"] = df["station_id"].apply(
                    lambda x: detect_station_type(str(x)) if pd.notna(x) else "unknown"
                )

            if stations:
                df = filter_by_station(df, list(stations))
                logger.info(f"  按站点筛选后: {len(df)} 条")

            if "timestamp" in df.columns:
                df = filter_by_time_range(df, start_time, end_time)
                logger.info(f"  按时间筛选后: {len(df)} 条")

            for field in OBSERVATION_FIELDS:
                if field not in df.columns:
                    df[field] = None

            df = df[OBSERVATION_FIELDS]
            df["source_file"] = os.path.basename(filepath)
            all_data.append(df)
            logger.info(f"  成功导入: {len(df)} 条记录")

        except Exception as e:
            logger.error(f"  处理失败: {e}")
            continue

    if not all_data:
        logger.error("没有成功导入任何数据")
        raise click.Abort()

    merged_df = pd.concat(all_data, ignore_index=True)
    logger.info("-" * 60)
    logger.info(f"合计导入: {len(merged_df)} 条记录")
    logger.info(f"涉及站点: {merged_df['station_id'].nunique()} 个")

    if "station_type" in merged_df.columns:
        type_counts = merged_df["station_type"].value_counts()
        for stype, count in type_counts.items():
            logger.info(f"  {stype}: {count} 条")

    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"imported_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    merged_df.to_csv(output_file, index=False, encoding="utf-8-sig")
    logger.info(f"已保存到: {output_file}")

    summary_file = os.path.join(output_dir, "import_summary.txt")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("智慧海洋数据导入摘要\n")
        f.write("=" * 40 + "\n")
        f.write(f"导入时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"输入路径: {input_path}\n")
        f.write(f"总记录数: {len(merged_df)}\n")
        f.write(f"站点数: {merged_df['station_id'].nunique()}\n")
        f.write(f"输出文件: {output_file}\n")
        if stations:
            f.write(f"筛选站点: {', '.join(stations)}\n")
        if start_time:
            f.write(f"开始时间: {start_time}\n")
        if end_time:
            f.write(f"结束时间: {end_time}\n")
        f.write("\n站点明细:\n")
        for sid in sorted(merged_df["station_id"].dropna().unique()):
            cnt = len(merged_df[merged_df["station_id"] == sid])
            f.write(f"  {sid}: {cnt} 条\n")

    logger.info(f"摘要已保存到: {summary_file}")
    logger.info("导入完成!")
