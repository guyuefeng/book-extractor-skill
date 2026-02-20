#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板系统模块 - 管理输出格式和文件结构
"""
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    import yaml
except ImportError:
    raise ImportError("PyYAML未安装，请运行: pip install PyYAML")


class TemplateManager:
    """模板管理器 - 处理输出格式和文件命名"""

    def __init__(self, template_path: Optional[str] = None):
        """
        初始化模板管理器

        Args:
            template_path: 自定义模板路径（如果为None，使用默认模板）
        """
        if template_path is None:
            # 使用默认模板
            default_dir = Path(__file__).parent.parent / "templates"
            template_path = default_dir / "default.yaml"

        self.template_path = Path(template_path)
        self.config = self._load_template()

    def _load_template(self) -> Dict[str, Any]:
        """加载模板配置"""
        if self.template_path.exists():
            with open(self.template_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        return {}

    def get_config(self, key: str, default=None):
        """获取配置项"""
        keys = key.split(".")
        value = self.config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        return value if value is not None else default

    def safe_filename(self, filename: str) -> str:
        """
        生成安全文件名（移除特殊字符）

        Args:
            filename: 原始文件名

        Returns:
            安全文件名
        """
        # 移除或替换不安全字符
        safe_chars = re.sub(r'[<>:"/\\|?*]', '', filename)
        safe_chars = re.sub(r'[\s\',"]', '_', safe_chars)

        # 移除引号
        safe_chars = safe_chars.replace('"', '').replace("'", "")

        return safe_chars

    def format_chapter_filename(
        self,
        num: int,
        title: str,
        page: int
    ) -> str:
        """
        格式化章节文件名

        Args:
            num: 章节序号
            title: 章节标题
            page: 页码

        Returns:
            文件名（不含扩展名）
        """
        filename_format = self.get_config("chapter.filename_format", "{num:03d}-{title}.md")

        # 是否使用安全文件名
        if self.get_config("chapter.safe_filename", True):
            title = self.safe_filename(title)

        return filename_format.format(
            num=num,
            title=title,
            page=page
        )

    def format_chapter_content(
        self,
        title: str,
        content: str,
        page_num: int,
        end_page: int,
        category: str = ""
    ) -> str:
        """
        格式化章节内容

        Args:
            title: 章节标题
            content: 章节内容
            page_num: 起始页
            end_page: 结束页
            category: 分类

        Returns:
            格式化后的Markdown内容
        """
        template = self.get_config("content_template", "# {title}\n\n{content}")

        # 格式化内容
        lines = content.split('\n')
        formatted_lines = []
        for line in lines:
            line = line.strip()
            if line:
                formatted_lines.append(line)
            elif formatted_lines and formatted_lines[-1] != '':
                formatted_lines.append('')
        formatted_content = '\n'.join(formatted_lines)

        return template.format(
            title=title,
            content=formatted_content,
            page_num=page_num,
            end_page=end_page,
            category=category
        )

    def generate_readme(
        self,
        book_title: str,
        chapters: List[Dict[str, Any]],
        start_page: int,
        end_page: int,
        output_path: str
    ):
        """
        生成README文件

        Args:
            book_title: 书名
            chapters: 章节列表
            start_page: 起始页
            end_page: 结束页
            output_path: 输出路径
        """
        template = self.get_config("readme_template", self._default_readme_template())

        # 生成章节表格
        table_lines = ["| 章节 | 标题 | 页码 |", "|------|------|------|"]
        for ch in chapters:
            table_lines.append(f"| {ch.get('num', '')} | [{ch['title']}]({ch['filename']}) | 第{ch['page']}页 |")

        chapter_table = "\n".join(table_lines)

        # 填充模板
        readme_content = template.format(
            book_title=book_title,
            total_chapters=len(chapters),
            start_page=start_page,
            end_page=end_page,
            created_date=datetime.now().strftime("%Y-%m-%d"),
            chapter_table=chapter_table
        )

        # 写入文件
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(readme_content)

        print(f"✓ 已生成README: {output_path}")

    def _default_readme_template(self) -> str:
        """默认README模板"""
        return """# 《{book_title}》章节索引

## 文件说明

本目录包含《{book_title}》的全部章节，共{total_chapters}个独立的markdown文件。

## 文件统计

- 总章节数: {total_chapters}
- 起始页: {start_page}
- 结束页: {end_page}
- 创建日期: {created_date}

## 章节列表

{chapter_table}

## 使用说明

1. 打开任一章节文件查看内容
2. 使用浏览器的查找功能 (Ctrl+F) 搜索关键词
3. 参考主题分组索引进行分类阅读
"""

    def get_project_structure(self) -> Dict[str, str]:
        """获取项目结构配置"""
        return {
            "chapters_dir": self.get_config("project.chapters_dir", "chapters"),
            "state_dir": self.get_config("project.state_dir", ".state"),
        }

    def create_project_dirs(self, base_dir: str):
        """创建项目目录结构"""
        base_path = Path(base_dir)
        structure = self.get_project_structure()

        for dir_name in structure.values():
            dir_path = base_path / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✓ 已创建目录: {dir_path}")
