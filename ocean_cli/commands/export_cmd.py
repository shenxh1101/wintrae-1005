"""export 命令 - 格式转换、按潮位水温盐度筛选"""
import os
from datetime import datetime
import click
import pandas as pd
from ..utils import (
    setup_logger,
    read_observation_file,
    filter_by_conditions,
    filter_by_station,
)


@click.command("export")
@click.option("--input", "-i", "input_file", required=True, type=click.Path(exists=True),
              help="待导出的数据文件")
@click.option("--output", "-o", "output_dir", required=True, type=click.Path(),
              help="输出目录")
@click.option("--format", "fmt", type=click.Choice(["csv", "xlsx", "json", "all"]),
              default="csv", help="导出格式")
@click.option("--station", "-s", "stations", multiple=True,
              help="站点编号筛选")
@click.option("--water-level-min", type=float, help="潮位最小值(m)")
@click.option("--water-level-max", type=float, help="潮位最大值(m)")
@click.option("--water-temp-min", type=float, help="水温最小值(℃)")
@click.option("--water-temp-max", type=float, help="水温最大值(℃)")
@click.option("--salinity-min", type=float, help="盐度最小值(PSU)")
@click.option("--salinity-max", type=float, help="盐度最大值(PSU)")
@click.option("--split-by-station/--no-split-by-station", default=False,
              help="按站点分文件导出")
@click.option("--log-dir", "log_dir", default="./logs",
              help="日志目录")
def export_cmd(
    input_file, output_dir, fmt, stations,
    water_level_min, water_level_max,
    water_temp_min, water_temp_max,
    salinity_min, salinity_max,
    split_by_station, log_dir
):
    """导出数据：格式转换、按潮位水温盐度筛选"""
    logger = setup_logger(log_dir, "export")

    logger.info("=" * 60)
    logger.info("智慧海洋数据导出工具")
    logger.info("=" * 60)
    logger.info(f"输入文件: {input_file}")
    logger.info(f"输出目录: {output_dir}")
    logger.info(f"导出格式: {fmt}")
    logger.info(f"按站点拆分: {'开启' if split_by_station else '关闭'}")

    has_filters = any([
        stations,
        water_level_min is not None, water_level_max is not None,
        water_temp_min is not None, water_temp_max is not None,
        salinity_min is not None, salinity_max is not None,
    ])
    if has_filters:
        logger.info("筛选条件:")
        if stations:
            logger.info(f"  站点: {', '.join(stations)}")
        if water_level_min is not None:
            logger.info(f"  潮位 >= {water_level_min}m")
        if water_level_max is not None:
            logger.info(f"  潮位 <= {water_level_max}m")
        if water_temp_min is not None:
            logger.info(f"  水温 >= {water_temp_min}℃")
        if water_temp_max is not None:
            logger.info(f"  水温 <= {water_temp_max}℃")
        if salinity_min is not None:
            logger.info(f"  盐度 >= {salinity_min}PSU")
        if salinity_max is not None:
            logger.info(f"  盐度 <= {salinity_max}PSU")
    logger.info("-" * 60)

    df = read_observation_file(input_file)
    logger.info(f"加载数据: {len(df)} 条记录")

    if stations:
        df = filter_by_station(df, list(stations))
        logger.info(f"按站点筛选后: {len(df)} 条")

    df = filter_by_conditions(
        df,
        water_level_min, water_level_max,
        water_temp_min, water_temp_max,
        salinity_min, salinity_max,
    )
    logger.info(f"按参数筛选后: {len(df)} 条")

    if df.empty:
        logger.warning("筛选后无数据")
        return

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    def export_data(data: pd.DataFrame, name_suffix: str = ""):
        base_name = f"exported_data{name_suffix}_{timestamp}"
        files = []

        if fmt in ["csv", "all"]:
            csv_file = os.path.join(output_dir, f"{base_name}.csv")
            data.to_csv(csv_file, index=False, encoding="utf-8-sig")
            files.append(csv_file)

        if fmt in ["xlsx", "all"]:
            xlsx_file = os.path.join(output_dir, f"{base_name}.xlsx")
            data.to_excel(xlsx_file, index=False)
            files.append(xlsx_file)

        if fmt in ["json", "all"]:
            json_file = os.path.join(output_dir, f"{base_name}.json")
            data.to_json(json_file, orient="records", force_ascii=False, indent=2)
            files.append(json_file)

        return files

    if split_by_station and "station_id" in df.columns:
        stations_list = sorted(df["station_id"].dropna().unique())
        logger.info(f"按 {len(stations_list)} 个站点拆分导出")
        all_files = []
        for sid in stations_list:
            station_df = df[df["station_id"] == sid].copy()
            safe_sid = str(sid).replace("/", "_").replace("\\", "_")
            files = export_data(station_df, f"_{safe_sid}")
            all_files.extend(files)
            logger.info(f"  站点 {sid}: {len(station_df)} 条 -> {[os.path.basename(f) for f in files]}")
    else:
        files = export_data(df)
        for f in files:
            logger.info(f"已导出: {f}")

    summary_file = os.path.join(output_dir, f"export_summary_{timestamp}.txt")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("智慧海洋数据导出摘要\n")
        f.write("=" * 40 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"输入文件: {input_file}\n")
        f.write(f"导出格式: {fmt}\n")
        f.write(f"导出记录数: {len(df)}\n")
        if stations:
            f.write(f"筛选站点: {', '.join(stations)}\n")
        if water_level_min is not None or water_level_max is not None:
            f.write(f"潮位范围: {water_level_min or '-∞'} ~ {water_level_max or '+∞'} m\n")
        if water_temp_min is not None or water_temp_max is not None:
            f.write(f"水温范围: {water_temp_min or '-∞'} ~ {water_temp_max or '+∞'} ℃\n")
        if salinity_min is not None or salinity_max is not None:
            f.write(f"盐度范围: {salinity_min or '-∞'} ~ {salinity_max or '+∞'} PSU\n")
        f.write(f"\n字段列表:\n")
        for col in df.columns:
            f.write(f"  - {col}\n")

    logger.info(f"导出摘要已保存: {summary_file}")
    logger.info("导出完成!")
