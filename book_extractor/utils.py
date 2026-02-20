#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工具函数模块
"""
import re
from pathlib import Path
from typing import List, Dict, Any


def sanitize_filename(filename: str) -> str:
    """
    生成安全的文件名

    Args:
        filename: 原始文件名

    Returns:
        安全文件名
    """
    # 移除不安全字符
    safe = re.sub(r'[<>:"/\\|?*]', '', filename)
    safe = re.sub(r'[\s\',"]', '_', safe)
    return safe.strip()


def find_pdf_files(directory: str) -> List[str]:
    """
    在目录中查找PDF文件

    Args:
        directory: 目录路径

    Returns:
        PDF文件路径列表
    """
    dir_path = Path(directory)
    pdf_files = []

    for pdf in dir_path.rglob("*.pdf"):
        pdf_files.append(str(pdf))

    return sorted(pdf_files)


def find_image_files(directory: str, patterns: List[str] = None) -> List[str]:
    """
    在目录中查找图片文件

    Args:
        directory: 目录路径
        patterns: 文件模式列表

    Returns:
        图片文件路径列表
    """
    if patterns is None:
        patterns = ["*.png", "*.jpg", "*.jpeg", "*.gif", "*.bmp"]

    dir_path = Path(directory)
    image_files = []

    for pattern in patterns:
        for img in dir_path.glob(pattern):
            image_files.append(str(img))

    return sorted(image_files)


def parse_page_range(page_str: str) -> List[int]:
    """
    解析页码范围字符串

    Args:
        page_str: 页码范围，如 "1-5,10,15-20"

    Returns:
        页码列表
    """
    pages = []
    for part in page_str.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-")
            pages.extend(range(int(start), int(end) + 1))
        else:
            pages.append(int(part))
    return pages


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小

    Args:
        size_bytes: 字节数

    Returns:
        格式化的大小字符串
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def detect_chinese(text: str) -> bool:
    """
    检测文本是否包含中文

    Args:
        text: 待检测文本

    Returns:
        是否包含中文
    """
    return bool(re.search(r'[\u4e00-\u9fff]', text))


def count_chinese_chars(text: str) -> int:
    """
    统计中文字符数量

    Args:
        text: 文本

    Returns:
        中文字符数
    """
    return len(re.findall(r'[\u4e00-\u9fff]', text))


def merge_chapters(
    chapters: List[Dict[str, Any]],
    output_path: str,
    title: str = "合并章节"
):
    """
    合并多个章节为一个文件

    Args:
        chapters: 章节列表
        output_path: 输出路径
        title: 标题
    """
    content = [f"# {title}\n"]

    for chapter in chapters:
        chapter_path = Path(chapter["path"])
        if chapter_path.exists():
            with open(chapter_path, "r", encoding="utf-8") as f:
                chapter_content = f.read()
                content.append(f"\n\n{chapter_content}")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(content))
