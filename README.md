# 智慧海洋命令行工具 (Smart Ocean CLI)

海洋观测站运维人员批量整理浮标和岸基站数据的命令行工具。

## 功能特性

- **import** - 导入观测文件，支持按站点编号和时间范围筛选
- **check** - 校验缺测值与异常值，自动补充设备状态
- **merge** - 合并多源数据，支持去重和排序
- **report** - 生成日报、月报、异常清单，支持历史均值比对
- **export** - 按潮位、水温、盐度筛选，转换为 CSV/Excel/JSON 格式

## 安装

```bash
pip install -e .
```

## 快速开始

### 1. 生成示例数据
```bash
python generate_samples.py
```

### 2. 导入数据
```bash
ocean import -i ./sample_data -o ./output/imported --station FB001 --station AZ001 --start-time "2026-06-01 00:00:00" --end-time "2026-06-10 23:59:59" --log-dir ./logs
```

### 3. 数据校验
```bash
ocean check -i ./output/imported/imported_data_*.csv -o ./output/checked --log-dir ./logs
```

### 4. 合并数据
```bash
ocean merge -i ./output/imported/imported_data_*.csv -o ./output/merged --log-dir ./logs
```

### 5. 生成报告
```bash
ocean report -i ./output/checked/checked_data_*.csv -o ./output/report --type all --history ./sample_data/history_data.csv --log-dir ./logs
```

### 6. 导出数据
```bash
ocean export -i ./output/merged/merged_data_*.csv -o ./output/exported --format all --water-level-min 0 --water-temp-min 20 --salinity-min 30 --log-dir ./logs
```

## 命令详解

### import 命令
| 参数 | 说明 |
|------|------|
| `-i, --input` | 观测文件路径或目录 |
| `-o, --output` | 输出目录 |
| `-s, --station` | 站点编号，可多次指定 |
| `--start-time` | 开始时间 (YYYY-MM-DD HH:MM:SS) |
| `--end-time` | 结束时间 |
| `--recursive` | 递归扫描目录 |

### check 命令
| 参数 | 说明 |
|------|------|
| `-i, --input` | 已导入的数据文件 |
| `-o, --output` | 输出目录 |
| `--anomaly-threshold` | 异常阈值 (%) |

### report 命令
| 参数 | 说明 |
|------|------|
| `--type` | daily/monthly/anomaly/history/all |
| `--history` | 历史数据文件路径 |
| `--deviation-threshold` | 历史均值偏离告警阈值 (%) |

### export 命令
| 参数 | 说明 |
|------|------|
| `--format` | csv/xlsx/json/all |
| `--water-level-min/max` | 潮位筛选 (m) |
| `--water-temp-min/max` | 水温筛选 (℃) |
| `--salinity-min/max` | 盐度筛选 (PSU) |
| `--split-by-station` | 按站点分文件导出 |

## 校验阈值

| 参数 | 最小值 | 最大值 | 单位 |
|------|--------|--------|------|
| 潮位 | -5.0 | 10.0 | m |
| 水温 | -2.0 | 35.0 | ℃ |
| 盐度 | 0.0 | 40.0 | PSU |
| 风速 | 0.0 | 50.0 | m/s |
| 气温 | -20.0 | 45.0 | ℃ |
| 气压 | 900.0 | 1050.0 | hPa |
| 浪高 | 0.0 | 20.0 | m |

## 日志

所有操作日志自动保存到 `--log-dir` 指定目录，文件名格式：
`ocean_<命令>_<时间戳>.log`
