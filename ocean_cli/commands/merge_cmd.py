"""merge 命令 - 合并多源数据"""
import os
from datetime import datetime
import click
import pandas as pd
from ..utils import (
    setup_logger,
    read_observation_file,
    parse_timestamp,
)


@click.command("merge")
@click.option("--input", "-i", "inputs", required=True, multiple=True,
              type=click.Path(exists=True),
              help="待合并的数据文件，可多次指定")
@click.option("--output", "-o", "output_dir", required=True, type=click.Path(),
              help="输出目录")
@click.option("--dedup/--no-dedup", default=True,
              help="去除重复记录")
@click.option("--sort-by", default="timestamp",
              help="排序字段")
@click.option("--log-dir", "log_dir", default="./logs",
              help="日志目录")
def merge_cmd(inputs, output_dir, dedup, sort_by, log_dir):
    """合并多源观测数据"""
    logger = setup_logger(log_dir, "merge")

    logger.info("=" * 60)
    logger.info("智慧海洋多源数据合并工具")
    logger.info("=" * 60)
    logger.info(f"输入文件数: {len(inputs)}")
    logger.info(f"去重: {'开启' if dedup else '关闭'}")
    logger.info(f"排序字段: {sort_by}")
    logger.info("-" * 60)

    dfs = []
    for idx, filepath in enumerate(inputs, 1):
        logger.info(f"[{idx}/{len(inputs)}] 加载: {os.path.basename(filepath)}")
        try:
            df = read_observation_file(filepath)
            df["source_file"] = os.path.basename(filepath)
            logger.info(f"  记录数: {len(df)}")
            logger.info(f"  字段数: {len(df.columns)}")
            dfs.append(df)
        except Exception as e:
            logger.error(f"  加载失败: {e}")
            continue

    if not dfs:
        logger.error("没有成功加载任何数据")
        raise click.Abort()

    all_columns = set()
    for df in dfs:
        all_columns.update(df.columns)
    logger.info(f"合并后总字段数: {len(all_columns)}")

    merged_df = pd.concat(dfs, ignore_index=True, sort=False)
    logger.info(f"合并后记录数: {len(merged_df)}")

    if dedup:
        dedup_cols = ["station_id", "timestamp"]
        dedup_cols = [c for c in dedup_cols if c in merged_df.columns]
        if dedup_cols:
            before = len(merged_df)
            merged_df = merged_df.drop_duplicates(subset=dedup_cols, keep="first")
            after = len(merged_df)
            logger.info(f"去除重复: {before - after} 条，剩余 {after} 条")
        else:
            logger.warning("缺少去重关键字段，跳过去重")

    if sort_by and sort_by in merged_df.columns:
        if sort_by == "timestamp":
            merged_df["timestamp"] = merged_df["timestamp"].apply(
                lambda x: parse_timestamp(str(x)) if pd.notna(x) else None
            )
        merged_df = merged_df.sort_values(by=sort_by, na_position="last")
        logger.info(f"按 {sort_by} 排序完成")

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"merged_data_{timestamp}.csv")
    merged_df.to_csv(output_file, index=False, encoding="utf-8-sig")
    logger.info(f"合并数据已保存: {output_file}")

    summary_file = os.path.join(output_dir, f"merge_summary_{timestamp}.txt")
    with open(summary_file, "w", encoding="utf-8") as f:
        f.write("智慧海洋数据合并摘要\n")
        f.write("=" * 40 + "\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"输出文件: {output_file}\n")
        f.write(f"总记录数: {len(merged_df)}\n")
        f.write(f"总字段数: {len(merged_df.columns)}\n\n")
        f.write("输入文件:\n")
        for filepath in inputs:
            f.write(f"  - {os.path.basename(filepath)}\n")
        f.write(f"\n字段列表:\n")
        for col in sorted(merged_df.columns):
            non_null = merged_df[col].notna().sum()
            pct = non_null / len(merged_df) * 100
            f.write(f"  {col}: {non_null}/{len(merged_df)} 非空 ({pct:.1f}%)\n")

    logger.info(f"合并摘要已保存: {summary_file}")
    logger.info("合并完成!")
