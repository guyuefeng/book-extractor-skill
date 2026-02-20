#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR引擎模块 - 统一的文本提取接口
支持PyMuPDF内置OCR和EasyOCR双引擎切换
"""
import re
from typing import Optional, Tuple
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import easyocr
except ImportError:
    easyocr = None


class OCREngine:
    """OCR引擎 - 统一接口，智能切换"""

    def __init__(
        self,
        engine: str = "auto",
        min_text_length: int = 50,
        min_chinese_ratio: float = 0.3,
        min_confidence: float = 0.5,
        gpu: bool = False,
    ):
        """
        初始化OCR引擎

        Args:
            engine: 引擎选择 (auto | pymupdf | easyocr)
            min_text_length: 最小文本长度
            min_chinese_ratio: 最小中文字符占比
            min_confidence: 最小置信度
            gpu: 是否使用GPU加速
        """
        self.engine_mode = engine
        self.min_text_length = min_text_length
        self.min_chinese_ratio = min_chinese_ratio
        self.min_confidence = min_confidence

        # 初始化EasyOCR (延迟加载)
        self._easyocr_reader = None

        if not fitz:
            raise ImportError("PyMuPDF未安装，请运行: pip install PyMuPDF")

    @property
    def easyocr_reader(self):
        """延迟加载EasyOCR"""
        if easyocr is None:
            raise ImportError("EasyOCR未安装，请运行: pip install easyocr")

        if self._easyocr_reader is None:
            print("正在初始化EasyOCR引擎...")
            self._easyocr_reader = easyocr.Reader(['ch_sim', 'en'], gpu=False)

        return self._easyocr_reader

    def extract_text(self, page, use_ocr: bool = False) -> Tuple[str, str]:
        """
        从页面提取文本

        Args:
            page: PyMuPDF页面对象
            use_ocr: 强制使用OCR

        Returns:
            (提取的文本, 使用的引擎)
        """
        # 步骤1: 尝试直接提取文本
        if not use_ocr:
            text = page.get_text()
            if self._quality_check(text):
                return text, "direct"

        # 步骤2: 根据配置选择引擎
        if self.engine_mode == "pymupdf":
            return self._pymupdf_extract(page), "pymupdf"

        elif self.engine_mode == "easyocr":
            return self._easyocr_extract(page), "easyocr"

        else:  # auto模式
            # 先试PyMuPDF OCR
            text = self._pymupdf_extract(page)
            if self._quality_check(text):
                return text, "pymupdf"

            # 失败则用EasyOCR
            text = self._easyocr_extract(page)
            return text, "easyocr"

    def _quality_check(self, text: str) -> bool:
        """质量检查"""
        if not text or len(text.strip()) < self.min_text_length:
            return False

        # 检查中文字符占比
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        if len(text) > 0 and chinese_chars / len(text) < self.min_chinese_ratio:
            return False

        return True

    def _pymupdf_extract(self, page) -> str:
        """PyMuPDF文本提取"""
        try:
            # 尝试多种提取模式
            text = page.get_text()
            if len(text.strip()) > 100:
                return text.strip()

            # 尝试保留格式的提取
            text = page.get_text("text", flags=fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_PRESERVE_LIGATURES)
            return text.strip()

        except Exception as e:
            return f"*PyMuPDF提取错误: {str(e)}*"

    def _easyocr_extract(self, page) -> str:
        """EasyOCR提取"""
        try:
            # 获取页面图像 (2x缩放提高质量)
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")

            # OCR识别
            result = self.easyocr_reader.readtext(img_bytes, paragraph=True)

            # 提取文本
            texts = []
            for item in result:
                if len(item) == 3:
                    bbox, text, prob = item
                    if prob > self.min_confidence:
                        texts.append(text)
                elif len(item) == 2:
                    bbox, text = item
                    texts.append(text)
                elif isinstance(item, str):
                    texts.append(item)

            return '\n'.join(texts)

        except Exception as e:
            return f"*EasyOCR错误: {str(e)}*"

    def extract_from_pdf(
        self,
        pdf_path: str,
        page_num: int,
        use_ocr: bool = False
    ) -> Tuple[str, str]:
        """
        从PDF指定页面提取文本

        Args:
            pdf_path: PDF文件路径
            page_num: 页码（从1开始）
            use_ocr: 强制使用OCR

        Returns:
            (提取的文本, 使用的引擎)
        """
        doc = fitz.open(pdf_path)
        try:
            page = doc[page_num - 1]  # 转换为0-based索引
            return self.extract_text(page, use_ocr)
        finally:
            doc.close()

    def extract_range(
        self,
        pdf_path: str,
        start_page: int,
        end_page: int,
        use_ocr: bool = False
    ) -> Tuple[str, list]:
        """
        从PDF页码范围提取文本

        Args:
            pdf_path: PDF文件路径
            start_page: 起始页（从1开始）
            end_page: 结束页（从1开始）
            use_ocr: 强制使用OCR

        Returns:
            (合并的文本, 每页使用的引擎列表)
        """
        doc = fitz.open(pdf_path)
        try:
            text_parts = []
            engines = []

            for page_num in range(start_page, end_page + 1):
                page = doc[page_num - 1]
                text, engine = self.extract_text(page, use_ocr)
                if text and len(text.strip()) > 10:
                    text_parts.append(text.strip())
                    engines.append(engine)

            return "\n\n".join(text_parts), engines
        finally:
            doc.close()
