"""
Book Extractor - PDF书籍数字化工具

从PDF中提取章节、OCR识别、去除水印，生成结构化的Markdown文档。
"""

__version__ = "0.1.0"
__author__ = "Your Name"

from .extractor import PDFExtractor
from .ocr_engine import OCREngine
from .watermark import WatermarkRemover
from .state import StateManager
from .template import TemplateManager

__all__ = [
    "PDFExtractor",
    "OCREngine",
    "WatermarkRemover",
    "StateManager",
    "TemplateManager",
]
