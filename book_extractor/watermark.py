#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水印处理模块 - 检测和去除图片水印
"""
import re
from pathlib import Path
from typing import Optional, Tuple, List

try:
    from PIL import Image, ImageDraw
except ImportError:
    raise ImportError("Pillow未安装，请运行: pip install Pillow")

try:
    import easyocr
except ImportError:
    easyocr = None


class WatermarkRemover:
    """水印去除器 - 自动检测NotebookLM等水印"""

    def __init__(
        self,
        mode: str = "auto",
        auto_margin: Tuple[int, int] = (15, 15),
        auto_max_size: Tuple[int, int] = (250, 80),
        auto_keywords: List[str] = None,
    ):
        """
        初始化水印去除器

        Args:
            mode: 模式 (auto | manual)
            auto_margin: 自动模式下的边距 (bottom, right)
            auto_max_size: 自动模式下的最大尺寸 (width, height)
            auto_keywords: 自动检测的关键词列表
        """
        self.mode = mode
        self.auto_margin = auto_margin
        self.auto_max_size = auto_max_size
        self.auto_keywords = auto_keywords or ["NotebookLM", "Made with"]

        # 延迟加载OCR
        self._ocr_reader = None

    @property
    def ocr_reader(self):
        """延迟加载OCR"""
        if easyocr is None:
            raise ImportError("EasyOCR未安装")

        if self._ocr_reader is None:
            print("正在初始化OCR引擎...")
            self._ocr_reader = easyocr.Reader(['en'], gpu=False)

        return self._ocr_reader

    def detect_notebooklm_watermark(self, image_path: str) -> Optional[Tuple[int, int, int, int]]:
        """
        检测NotebookLM水印位置

        Args:
            image_path: 图片路径

        Returns:
            (x1, y1, x2, y2) 或 None
        """
        img = Image.open(image_path)
        width, height = img.size

        # 提取右下角区域
        margin_bottom, margin_right = self.auto_margin
        max_width, max_height = self.auto_max_size

        # 计算检测区域
        x1 = max(0, width - max_width - margin_right)
        y1 = max(0, height - max_height - margin_bottom)
        x2 = width - margin_right
        y2 = height - margin_bottom

        # 裁剪检测区域
        crop_region = (x1, y1, x2, y2)
        cropped = img.crop(crop_region)

        # 使用OCR检测文本
        try:
            result = self.ocr_reader.readtext(cropped, paragraph=True)

            for item in result:
                if len(item) == 3:
                    bbox, text, prob = item
                    if prob > 0.5 and any(keyword in text for keyword in self.auto_keywords):
                        # 找到水印，返回在原图中的坐标
                        # bbox是相对于裁剪区域的，需要转换
                        bbox_x1, bbox_y1 = bbox[0]
                        bbox_x2, bbox_y2 = bbox[2]

                        return (
                            int(x1 + bbox_x1),
                            int(y1 + bbox_y1),
                            int(x1 + bbox_x2),
                            int(y1 + bbox_y2)
                        )
        except Exception as e:
            print(f"  检测失败: {e}")

        return None

    def remove_watermark(
        self,
        image_path: str,
        output_path: Optional[str] = None,
        region: Optional[Tuple[int, int, int, int]] = None,
        percent: bool = False
    ) -> bool:
        """
        去除图片水印

        Args:
            image_path: 输入图片路径
            output_path: 输出图片路径（如果为None，自动添加_no_watermark后缀）
            region: 手动指定区域 (x1, y1, x2, y2)
            percent: region是否为百分比

        Returns:
            是否成功去除水印
        """
        img = Image.open(image_path)
        width, height = img.size

        # 确定裁剪区域
        if region is None:
            if self.mode == "auto":
                # 自动检测
                detected_region = self.detect_notebooklm_watermark(image_path)
                if detected_region:
                    region = detected_region
                else:
                    # 未检测到，使用默认右下角区域
                    margin_bottom, margin_right = self.auto_margin
                    max_width, max_height = self.auto_max_size

                    x1 = max(0, width - max_width - margin_right)
                    y1 = max(0, height - max_height - margin_bottom)
                    x2 = width - margin_right
                    y2 = height - margin_bottom
                    region = (x1, y1, x2, y2)
            else:
                print("  手动模式需要指定region参数")
                return False

        # 转换百分比坐标
        if percent:
            x1, y1, x2, y2 = region
            region = (
                int(width * x1 / 100),
                int(height * y1 / 100),
                int(width * x2 / 100),
                int(height * y2 / 100),
            )

        # 裁剪掉水印区域
        # 方法1: 直接裁剪右下角
        x1, y1, x2, y2 = region

        # 创建新图片（用白色填充水印区域）
        result = img.copy()
        draw = ImageDraw.Draw(result)

        # 用白色填充水印区域
        draw.rectangle(region, fill="white")

        # 或者直接裁剪（如果水印在边缘）
        # if x2 >= width and y2 >= height:
        #     result = img.crop((0, 0, x1, y1))

        # 确定输出路径
        if output_path is None:
            path = Path(image_path)
            output_path = str(path.parent / f"{path.stem}_no_watermark{path.suffix}")

        # 保存结果
        result.save(output_path)
        print(f"  ✓ 已保存: {output_path}")

        return True

    def process_directory(
        self,
        input_dir: str,
        output_dir: Optional[str] = None,
        pattern: str = "*.png",
        skip_existing: bool = True
    ):
        """
        批量处理目录中的图片

        Args:
            input_dir: 输入目录
            output_dir: 输出目录（如果为None，输出到输入目录）
            pattern: 文件匹配模式
            skip_existing: 是否跳过已处理的文件
        """
        input_path = Path(input_dir)
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
        else:
            output_path = input_path

        files = list(input_path.glob(pattern))
        print(f"找到 {len(files)} 个文件")

        processed = 0
        skipped = 0

        for file in files:
            # 检查是否已处理
            if skip_existing and "no_watermark" in file.name:
                print(f"  跳过（已处理）: {file.name}")
                skipped += 1
                continue

            print(f"处理: {file.name}")
            output_file = output_path / f"{file.stem}_no_watermark{file.suffix}"

            if self.remove_watermark(str(file), str(output_file)):
                processed += 1

        print(f"\n完成！")
        print(f"  已处理: {processed}")
        print(f"  已跳过: {skipped}")
