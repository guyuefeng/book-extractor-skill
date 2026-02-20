# Book Extractor - PDF书籍数字化工具

从PDF中提取章节、OCR识别、去除水印，生成结构化的Markdown文档。适用于扫描版PDF书籍的数字化处理。

## 适用场景

当你需要：
- 从扫描版PDF书籍中提取章节内容
- 对PDF进行OCR识别生成可编辑文本
- 去除图片中的水印（如NotebookLM水印）
- 将PDF书籍转换为结构化的Markdown文档
- 批量处理多本书籍

触发词：
- "提取PDF章节"
- "OCR识别书籍"
- "去除图片水印"
- "PDF数字化"
- "拆解书籍"

## 安装

```bash
# 克隆仓库
git clone https://github.com/yourusername/book-extractor-skill.git
cd book-extractor-skill

# 安装依赖
pip install -r requirements.txt

# 安装Skill
# 将 .claude/skills/book-extractor.md 复制到你的 Claude skills 目录
```

## 快速开始

### 1. 准备PDF文件

将PDF文件放在项目目录中：
```
my-book/
├── my-book.pdf
└── README.md  # 章节索引文件（如果已有）
```

### 2. 提取章节结构

```bash
book-extractor extract my-book
```

这会：
- 解析README.md获取章节列表
- 创建章节结构
- 初始化状态文件

### 3. OCR识别内容

```bash
book-extractor ocr my-book
```

支持选项：
- `--use-ocr`: 强制使用OCR
- `--engine auto|pymupdf|easyocr`: 指定OCR引擎
- `--force`: 强制重新处理
- `--chapter 001`: 只处理指定章节

### 4. 去除水印

```bash
# 自动检测并去除NotebookLM水印
book-extractor watermark my-book/chapters/*.png

# 手动指定区域
book-extractor watermark image.png --region 500,500,800,600
```

### 5. 完整流程

```bash
# 一键完成所有步骤
book-extractor run my-book
```

## 命令参考

### extract - 提取章节结构

```bash
book-extractor extract [PROJECT_DIR] [OPTIONS]
```

选项：
- `--readme PATH`: README.md路径
- `--output DIR`: 输出目录（默认：chapters）

### ocr - OCR识别

```bash
book-extractor ocr [PROJECT_DIR] [OPTIONS]
```

选项：
- `--use-ocr`: 强制使用OCR
- `--engine`: auto|pymupdf|easyocr
- `--force`: 强制重新处理所有章节
- `--chapter ID`: 只处理指定章节

### watermark - 去除水印

```bash
book-extractor watermark [INPUT_PATH] [OPTIONS]
```

选项：
- `--output PATH`: 输出路径
- `--mode`: auto|manual
- `--region X1,Y1,X2,Y2`: 手动指定区域
- `--percent`: 坐标为百分比

### run - 完整流程

```bash
book-extractor run [PROJECT_DIR] [OPTIONS]
```

执行：extract → ocr → watermark

### resume - 恢复中断的任务

```bash
book-extractor resume [PROJECT_DIR]
```

自动重试失败的章节，支持断点续传。

### status - 查看状态

```bash
book-extractor status [PROJECT_DIR]
```

显示项目进度和统计信息。

## 配置

创建 `config.yaml` 自定义行为：

```yaml
# OCR配置
ocr:
  engine: auto  # auto | pymupdf | easyocr
  min_text_length: 50
  min_chinese_ratio: 0.3
  retry_with_easyocr: true

# 水印配置
watermark:
  mode: auto
  auto:
    margin: [15, 15]
    max_size: [250, 80]

# 输出模板
chapter:
  filename_format: "{num:03d}-{title}.md"
  safe_filename: true
```

## 工作流程示例

### 扫描版PDF处理

```bash
# 1. 创建项目目录
mkdir my-book && cd my-book

# 2. 放入PDF文件
cp /path/to/book.pdf .

# 3. 如果有章节索引，创建README.md
# 格式: [标题](文件名.md) (第X页)

# 4. 执行完整流程
book-extractor run .

# 5. 检查状态
book-extractor status .

# 6. 如有失败章节，重新处理
book-extractor resume .
```

### 只处理特定章节

```bash
# 只处理第20章
book-extractor ocr my-book --chapter 020

# 使用EasyOCR处理
book-extractor ocr my-book --chapter 020 --engine easyocr
```

### 批量去水印

```bash
# 处理整个目录
book-extractor watermark ./images --output ./clean_images

# 自动检测NotebookLM水印
book-extractor watermark my-book/chapters/*.png
```

## 状态管理

处理进度保存在 `.state/` 目录：

```
.state/
├── progress.json      # 总体进度
├── chapters.json      # 章节状态
└── retry_queue.json   # 重试队列
```

每个章节的状态：
- `pending`: 待处理
- `processing`: 处理中
- `completed`: 已完成
- `failed`: 失败（可重试）

## OCR引擎选择

### PyMuPDF（推荐）
- 速度快
- 适合文本PDF
- 内置OCR支持

### EasyOCR
- 准确率高
- 适合纯扫描版
- 处理速度较慢

### Auto模式（默认）
1. 优先PyMuPDF直接提取
2. 失败则PyMuPDF OCR
3. 最后尝试EasyOCR

## 输出格式

### 章节文件
```markdown
# 章节标题

**页码：** 10-15
**分类：** 情绪管理

章节内容...
```

### 目录结构
```
project/
├── chapters/
│   ├── README.md      # 章节索引
│   ├── 001-第一章.md
│   ├── 002-第二章.md
│   └── ...
├── .state/            # 状态文件
├── original.pdf       # 原始PDF
└── config.yaml        # 配置文件（可选）
```

## 故障排除

### OCR识别失败
```bash
# 使用EasyOCR重试
book-extractor ocr my-book --engine easyocr --force
```

### 章节提取错误
- 检查README.md格式是否正确
- 确保页码信息准确

### 水印检测失败
```bash
# 手动指定区域
book-extractor watermark image.png --region 500,500,800,600
```

## 高级用法

### 自定义模板

编辑 `templates/default.yaml` 自定义输出格式。

### Python API

```python
from book_extractor import PDFExtractor, OCREngine

# 创建提取器
extractor = PDFExtractor("my-book")

# 提取结构
chapters = extractor.extract_structure()

# OCR识别
extractor.extract_all(chapters, use_ocr=True)
```

## 项目结构

```
book-extractor-skill/
├── .claude/skills/
│   └── book-extractor.md
├── book_extractor/
│   ├── __init__.py
│   ├── cli.py
│   ├── extractor.py
│   ├── ocr_engine.py
│   ├── watermark.py
│   ├── state.py
│   └── template.py
├── templates/
│   └── default.yaml
├── examples/
│   └── 正面管教A-Z/
└── README.md
```

## 依赖

- pypdf: PDF解析
- PyMuPDF: PDF处理和OCR
- easyocr: OCR识别
- Pillow: 图像处理
- PyYAML: 配置管理
- click: CLI框架
- rich: 终端美化
- tqdm: 进度条

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 更新日志

### v0.1.0 (2026-02-20)
- 初始版本
- 支持PDF章节提取
- 双引擎OCR（PyMuPDF + EasyOCR）
- 水印去除
- 状态管理和断点续传
