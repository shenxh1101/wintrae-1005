"""智慧海洋命令行工具主入口"""
import click
from . import __version__
from .commands import import_cmd, check_cmd, merge_cmd, report_cmd, export_cmd


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "-V", "--version", prog_name="ocean")
def cli():
    """智慧海洋命令行工具 - 海洋观测站运维数据批量整理

    提供 import、check、merge、report、export 五个核心命令，
    支持浮标与岸基站数据的导入、校验、合并、报告生成和格式转换。
    """
    pass


cli.add_command(import_cmd, name="import")
cli.add_command(check_cmd, name="check")
cli.add_command(merge_cmd, name="merge")
cli.add_command(report_cmd, name="report")
cli.add_command(export_cmd, name="export")


def main():
    cli()


if __name__ == "__main__":
    main()
