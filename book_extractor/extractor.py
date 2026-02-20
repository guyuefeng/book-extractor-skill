#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF提取器模块 - 解析PDF并提取章节结构
"""
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from .state import StateManager
from .ocr_engine import OCREngine


class PDFExtractor:
    """PDF提取器 - 章节结构解析和内容提取"""

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.state = StateManager(project_dir)
        self.ocr_engine = None

        # 查找PDF文件
        self.pdf_files = self._find_pdf_files()

    def _find_pdf_files(self) -> List[str]:
        """自动查找PDF文件"""
        pdf_files = []

        # 在子目录中查找
        for subdir in self.project_dir.iterdir():
            if subdir.is_dir():
                for f in subdir.glob("*.pdf"):
                    pdf_files.append(str(f))

        # 在当前目录中查找
        for f in self.project_dir.glob("*.pdf"):
            pdf_files.append(str(f))

        # 排序：先小文件（前几页），后大文件
        pdf_files.sort(key=lambda x: os.path.getsize(x))

        return pdf_files

    def parse_readme(self, readme_path: str) -> List[Dict[str, Any]]:
        """
        解析README.md获取章节信息

        格式: [标题](文件名.md) (第X页)
        """
        readme_path = Path(readme_path)
        if not readme_path.exists():
            raise FileNotFoundError(f"README文件不存在: {readme_path}")

        with open(readme_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 匹配章节格式
        pattern = r'\[(.*?)\]\((.*?\.md)\) \(第(\d+)页\)'
        matches = re.findall(pattern, content)

        chapters = []
        for i, (title, filename, page) in enumerate(matches, 1):
            chapters.append({
                "id": filename.split(".")[0],  # 从文件名提取ID
                "num": i,
                "title": title,
                "filename": filename,
                "page": int(page),
            })

        return chapters

    def extract_structure(
        self,
        readme_path: Optional[str] = None,
        chapters_dir: str = "chapters"
    ) -> List[Dict[str, Any]]:
        """
        提取章节结构

        Args:
            readme_path: README.md路径（如果为None，使用默认路径）
            chapters_dir: 章节目录

        Returns:
            章节列表
        """
        if readme_path is None:
            readme_path = self.project_dir / chapters_dir / "README.md"
        else:
            readme_path = Path(readme_path)

        chapters = self.parse_readme(readme_path)

        # 计算总页数和结束页
        total_pages = self._get_total_pages()
        for i, chapter in enumerate(chapters):
            if i < len(chapters) - 1:
                chapter["end_page"] = chapters[i + 1]["page"] - 1
            else:
                chapter["end_page"] = total_pages

        # 初始化状态
        self.state.init_chapters(chapters)

        return chapters

    def _get_total_pages(self) -> int:
        """获取PDF总页数"""
        total = 0
        for pdf_path in self.pdf_files:
            if fitz:
                doc = fitz.open(pdf_path)
                total += len(doc)
                doc.close()
            elif PdfReader:
                pdf = PdfReader(pdf_path)
                total += len(pdf.pages)
        return total

    def _get_pdf_for_page(self, page_num: int) -> Optional[str]:
        """根据页码获取对应的PDF文件"""
        if not self.pdf_files:
            return None

        # 如果只有一个PDF
        if len(self.pdf_files) == 1:
            return self.pdf_files[0]

        # 多个PDF：根据页码判断
        # 假设第一个PDF包含前面的页
        if fitz:
            first_doc = fitz.open(self.pdf_files[0])
            first_pages = len(first_doc)
            first_doc.close()

            if page_num <= first_pages:
                return self.pdf_files[0]
            else:
                return self.pdf_files[1] if len(self.pdf_files) > 1 else self.pdf_files[0]

        return self.pdf_files[0]

    def extract_chapter_content(
        self,
        chapter: Dict[str, Any],
        use_ocr: bool = False,
        ocr_engine: OCREngine = None
    ) -> str:
        """
        提取单个章节内容

        Args:
            chapter: 章节信息字典
            use_ocr: 是否使用OCR
            ocr_engine: OCR引擎实例

        Returns:
            提取的文本内容
        """
        if ocr_engine is None:
            ocr_engine = OCREngine()

        pdf_path = self._get_pdf_for_page(chapter["page"])
        if pdf_path is None:
            return "*错误：未找到PDF文件*"

        try:
            # 单页章节
            if chapter["page"] == chapter["end_page"]:
                text, engine = ocr_engine.extract_from_pdf(
                    pdf_path,
                    chapter["page"],
                    use_ocr=use_ocr
                )
            else:
                # 多页章节
                text, engines = ocr_engine.extract_range(
                    pdf_path,
                    chapter["page"],
                    chapter["end_page"],
                    use_ocr=use_ocr
                )
                engine = ", ".join(set(engines))

            return text

        except Exception as e:
            return f"*提取错误: {str(e)}*"

    def save_chapter(
        self,
        chapter: Dict[str, Any],
        content: str,
        chapters_dir: str = "chapters"
    ):
        """
        保存章节内容

        Args:
            chapter: 章节信息
            content: 章节内容
            chapters_dir: 章节目录
        """
        output_dir = self.project_dir / chapters_dir
        output_dir.mkdir(exist_ok=True)

        filepath = output_dir / chapter["filename"]

        # 生成Markdown内容
        title = chapter["title"]
        markdown_content = f"# {title}\n\n"

        if content and len(content.strip()) > 10:
            # 格式化文本
            lines = content.split('\n')
            formatted_lines = []
            for line in lines:
                line = line.strip()
                if line:
                    formatted_lines.append(line)
                elif formatted_lines and formatted_lines[-1] != '':
                    formatted_lines.append('')
            markdown_content += '\n'.join(formatted_lines)
        else:
            markdown_content += "*注：此章节内容为空或无法从PDF提取*"

        # 写入文件
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(markdown_content)

    def extract_all(
        self,
        chapters: List[Dict[str, Any]],
        use_ocr: bool = False,
        force: bool = False
    ):
        """
        提取所有章节内容

        Args:
            chapters: 章节列表
            use_ocr: 是否使用OCR
            force: 是否强制重新处理
        """
        ocr_engine = OCREngine()
        self.state.set_current_step("extracting")

        for i, chapter in enumerate(chapters, 1):
            chapter_id = chapter["id"]

            # 跳过已完成的章节（除非force=True）
            if not force:
                state = self.state.get_chapter(chapter_id)
                if state and state.get("status") == "completed":
                    print(f"[{i}/{len(chapters)}] 跳过: {chapter['title']}")
                    continue

            print(f"[{i}/{len(chapters)}] 处理: {chapter['title']} (第{chapter['page']}-{chapter['end_page']}页)")

            # 更新状态为处理中
            self.state.update_chapter(chapter_id, "processing")

            # 提取内容
            content = self.extract_chapter_content(chapter, use_ocr, ocr_engine)

            # 保存章节
            self.save_chapter(chapter, content)

            # 更新状态
            content_length = len(content) if content else 0
            if content_length > 100:
                print(f"  ✓ 已完成 ({content_length} 字符)")
                self.state.update_chapter(chapter_id, "completed", text_length=content_length)
            elif content_length > 10:
                print(f"  ⚠ 内容较少 ({content_length} 字符)")
                self.state.update_chapter(chapter_id, "completed", text_length=content_length)
            else:
                print(f"  - 内容为空")
                self.state.update_chapter(chapter_id, "failed", error="内容为空")

            # 定期打印进度
            if i % 10 == 0:
                self.state.print_progress()

        self.state.print_progress()
        self.state.set_current_step("done")
