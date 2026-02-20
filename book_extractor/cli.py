#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI入口模块 - 命令行接口
"""
import sys
from pathlib import Path

try:
    import click
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.table import Table
except ImportError:
    print("请安装依赖: pip install click rich")
    sys.exit(1)

from .extractor import PDFExtractor
from .ocr_engine import OCREngine
from .watermark import WatermarkRemover
from .state import StateManager
from .template import TemplateManager

console = Console()


@click.group()
@click.version_option(version="0.1.0")
def main():
    """Book Extractor - PDF书籍数字化工具

    从PDF中提取章节、OCR识别、去除水印，生成结构化的Markdown文档。
    """
    pass


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
@click.option("--readme", "readme_path", type=click.Path(), help="README.md路径")
@click.option("--output", "output_dir", default="chapters", help="输出目录")
def extract(project_dir, readme_path, output_dir):
    """提取章节结构"""
    console.print("[bold blue]提取章节结构[/bold blue]")

    extractor = PDFExtractor(project_dir)

    try:
        chapters = extractor.extract_structure(readme_path, output_dir)
        console.print(f"✓ 已提取 [green]{len(chapters)}[/green] 个章节")
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
@click.option("--use-ocr", is_flag=True, help="强制使用OCR")
@click.option("--engine", type=click.Choice(["auto", "pymupdf", "easyocr"]), default="auto", help="OCR引擎")
@click.option("--force", is_flag=True, help="强制重新处理")
@click.option("--chapter", "chapter_id", help="只处理指定章节")
def ocr(project_dir, use_ocr, engine, force, chapter_id):
    """OCR识别章节内容"""
    console.print("[bold blue]OCR识别章节内容[/bold blue]")

    extractor = PDFExtractor(project_dir)
    template = TemplateManager()

    # 获取章节列表
    readme_path = Path(project_dir) / template.get_project_structure()["chapters_dir"] / "README.md"

    try:
        chapters = extractor.parse_readme(readme_path)

        # 计算页码范围
        total_pages = extractor._get_total_pages()
        for i, chapter in enumerate(chapters):
            if i < len(chapters) - 1:
                chapter["end_page"] = chapters[i + 1]["page"] - 1
            else:
                chapter["end_page"] = total_pages

        # 只处理指定章节
        if chapter_id:
            chapters = [ch for ch in chapters if ch["id"] == chapter_id]
            if not chapters:
                console.print(f"[red]未找到章节: {chapter_id}[/red]")
                sys.exit(1)

        # 执行OCR
        extractor.extract_all(chapters, use_ocr=use_ocr, force=force)

    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)


@main.command()
@click.argument("input_path", type=click.Path(exists=True))
@click.option("--output", "output_path", type=click.Path(), help="输出路径")
@click.option("--mode", type=click.Choice(["auto", "manual"]), default="auto", help="处理模式")
@click.option("--region", "region_str", help="手动指定区域 (x1,y1,x2,y2)")
@click.option("--percent", is_flag=True, help="区域坐标为百分比")
def watermark(input_path, output_path, mode, region_str, percent):
    """去除图片水印"""
    console.print("[bold blue]处理图片水印[/bold blue]")

    remover = WatermarkRemover(mode=mode)

    # 解析区域
    region = None
    if region_str:
        try:
            region = tuple(map(int, region_str.split(",")))
            if len(region) != 4:
                raise ValueError
        except:
            console.print("[red]区域格式错误，应为: x1,y1,x2,y2[/red]")
            sys.exit(1)

    # 处理单个文件
    input_path = Path(input_path)
    if input_path.is_file():
        success = remover.remove_watermark(
            str(input_path),
            output_path,
            region,
            percent
        )
        if success:
            console.print("✓ 水印处理完成")
        else:
            console.print("[red]水印处理失败[/red]")

    # 处理目录
    elif input_path.is_dir():
        remover.process_directory(
            str(input_path),
            output_path,
            skip_existing=True
        )


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
def index(project_dir):
    """生成主题分组索引"""
    console.print("[bold blue]生成索引文件[/bold blue]")
    console.print("此功能需要手动配置主题分类")
    # TODO: 实现自动主题分类


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
@click.option("--use-ocr", is_flag=True, help="使用OCR")
@click.option("--force", is_flag=True, help="强制重新处理")
def run(project_dir, use_ocr, force):
    """完整流程：extract → ocr → watermark"""
    console.print("[bold blue]执行完整流程[/bold blue]")

    # 步骤1: 提取结构
    console.print("\n[step 1/3] 提取章节结构")
    extractor = PDFExtractor(project_dir)
    template = TemplateManager()

    try:
        chapters = extractor.extract_structure()
        console.print(f"✓ 已提取 {len(chapters)} 个章节")
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        sys.exit(1)

    # 步骤2: OCR识别
    console.print("\n[step 2/3] OCR识别")
    try:
        extractor.extract_all(chapters, use_ocr=use_ocr, force=force)
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        sys.exit(1)

    # 步骤3: 生成README
    console.print("\n[step 3/3] 生成README")
    readme_path = Path(project_dir) / template.get_project_structure()["chapters_dir"] / "README.md"
    try:
        template.generate_readme(
            book_title=Path(project_dir).name,
            chapters=chapters,
            start_page=chapters[0]["page"] if chapters else 1,
            end_page=chapters[-1]["end_page"] if chapters else 1,
            output_path=str(readme_path)
        )
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")

    console.print("\n[bold green]✓ 完成！[/bold green]")


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
def resume(project_dir):
    """恢复中断的任务"""
    console.print("[bold blue]恢复中断的任务[/bold blue]")

    state = StateManager(project_dir)

    if not state.can_resume():
        console.print("[yellow]没有可恢复的任务[/yellow]")
        return

    # 显示当前状态
    stats = state.get_statistics()
    console.print(f"\n当前状态:")
    console.print(f"  总数: {stats['total']}")
    console.print(f"  已完成: {stats['completed']}")
    console.print(f"  失败: {stats['failed']}")
    console.print(f"  待处理: {stats['pending']}")

    # 重试失败的章节
    failed_chapters = state.get_failed_chapters()
    if failed_chapters:
        console.print(f"\n[bold]重试 {len(failed_chapters)} 个失败的章节[/bold]")

        extractor = PDFExtractor(project_dir)
        template = TemplateManager()
        readme_path = Path(project_dir) / template.get_project_structure()["chapters_dir"] / "README.md"

        try:
            chapters = extractor.parse_readme(readme_path)
            total_pages = extractor._get_total_pages()
            for i, chapter in enumerate(chapters):
                if i < len(chapters) - 1:
                    chapter["end_page"] = chapters[i + 1]["page"] - 1
                else:
                    chapter["end_page"] = total_pages

            # 只处理失败的章节
            failed_chapters_data = [ch for ch in chapters if ch["id"] in failed_chapters]

            if failed_chapters_data:
                console.print("\n使用EasyOCR重试...")
                extractor.extract_all(failed_chapters_data, use_ocr=True, force=True)

        except Exception as e:
            console.print(f"[red]错误: {e}[/red]")
            sys.exit(1)

    console.print("\n[bold green]✓ 恢复完成[/bold green]")


@main.command()
@click.argument("project_dir", type=click.Path(exists=True))
def status(project_dir):
    """查看项目状态"""
    state = StateManager(project_dir)

    console.print(f"\n[bold]项目状态: {state.progress['project']}[/bold]")
    console.print(f"开始时间: {state.progress['started_at']}")
    console.print(f"当前步骤: {state.progress['current_step']}")

    # 统计表格
    stats = state.get_statistics()
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("状态", style="dim")
    table.add_column("数量", justify="right")

    status_map = {
        "total": "总数",
        "completed": "已完成",
        "failed": "失败",
        "pending": "待处理"
    }

    for key, label in status_map.items():
        table.add_row(label, str(stats[key]))

    console.print("\n")
    console.print(table)

    # 失败的章节
    failed = state.get_failed_chapters()
    if failed:
        console.print(f"\n[red]失败的章节 ({len(failed)}):[/red]")
        for chapter_id in failed[:10]:  # 只显示前10个
            info = state.get_chapter(chapter_id)
            console.print(f"  - {info.get('title', chapter_id)}: {info.get('error', '')}")
        if len(failed) > 10:
            console.print(f"  ... 还有 {len(failed) - 10} 个")


if __name__ == "__main__":
    main()
