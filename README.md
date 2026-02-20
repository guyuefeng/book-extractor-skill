# Book Extractor

PDF书籍数字化工具 - 从PDF中提取章节、OCR识别、去除水印，生成结构化的Markdown文档。

## 特性

- 📚 **智能章节提取** - 自动解析PDF结构，提取章节信息
- 🔍 **双引擎OCR** - PyMuPDF + EasyOCR，自动切换确保质量
- 🖼️ **水印去除** - 自动检测NotebookLM等水印，支持手动裁剪
- 💾 **状态管理** - 断点续传，智能重试失败章节
- 🎨 **模板系统** - 灵活自定义输出格式
- 🚀 **批量处理** - 高效处理多本书籍

## 适用场景

- 扫描版PDF书籍数字化
- NotebookLM导出内容后处理
- PDF转Markdown文档
- 批量OCR识别
- 图片水印去除

## 安装

```bash
# 克隆仓库
git clone https://github.com/yourusername/book-extractor-skill.git
cd book-extractor-skill

# 安装依赖
pip install -r requirements.txt

# 安装（可选）
pip install -e .
```

## 快速开始

### 1. 提取章节结构

```bash
book-extractor extract my-book
```

### 2. OCR识别

```bash
book-extractor ocr my-book
```

### 3. 去除水印

```bash
book-extractor watermark my-book/chapters/*.png
```

### 4. 完整流程

```bash
book-extractor run my-book
```

## 命令参考

| 命令 | 说明 |
|------|------|
| `extract` | 提取章节结构 |
| `ocr` | OCR识别内容 |
| `watermark` | 去除图片水印 |
| `run` | 完整流程 |
| `resume` | 恢复中断任务 |
| `status` | 查看项目状态 |

详细用法见 [Skill文档](.claude/skills/book-extractor.md)

## 配置示例

```yaml
# config.yaml
ocr:
  engine: auto  # auto | pymupdf | easyocr
  retry_with_easyocr: true

watermark:
  mode: auto
  auto:
    margin: [15, 15]
    max_size: [250, 80]
```

## 项目结构

```
book-extractor-skill/
├── book_extractor/       # Python包
├── templates/            # 输出模板
├── examples/             # 使用示例
└── .claude/skills/       # Claude Skill
```

## 依赖

- Python >= 3.8
- pypdf >= 5.0.0
- PyMuPDF >= 1.23.0
- easyocr >= 1.7.0
- Pillow >= 10.0.0
- PyYAML >= 6.0.0
- click >= 8.0.0
- rich >= 13.0.0

## 使用示例

### 处理扫描版PDF

```bash
# 1. 准备项目
mkdir my-book && cd my-book
cp /path/to/book.pdf .

# 2. 创建章节索引 README.md
# 格式: [标题](文件名.md) (第X页)

# 3. 执行
book-extractor run .

# 4. 查看状态
book-extractor status .
```

### 只处理特定章节

```bash
book-extractor ocr my-book --chapter 020
```

### 批量去水印

```bash
book-extractor watermark ./images --output ./clean
```

## Python API

```python
from book_extractor import PDFExtractor, OCREngine

# 提取章节
extractor = PDFExtractor("my-book")
chapters = extractor.extract_structure()

# OCR识别
extractor.extract_all(chapters, use_ocr=True)

# 去水印
from book_extractor import WatermarkRemover
remover = WatermarkRemover(mode="auto")
remover.remove_watermark("image.png", "output.png")
```

## 工作原理

```
PDF文件 → 章节提取 → OCR识别 → 格式化 → Markdown输出
              ↓          ↓
          状态管理   水印处理
```

### OCR策略

1. **直接提取** - 尝试直接读取文本（最快）
2. **PyMuPDF OCR** - 内置OCR（平衡速度和质量）
3. **EasyOCR** - 深度学习OCR（最准确但慢）

自动模式会智能切换，确保成功率。

### 状态管理

每个章节独立追踪：
- `pending` → `processing` → `completed` / `failed`
- 支持断点续传
- 失败自动重试

## 故障排除

### OCR识别失败

```bash
# 使用EasyOCR重试
book-extractor ocr my-book --engine easyocr --force
```

### 章节提取错误

检查README.md格式：
```markdown
# 正确格式
[第一章](001-第一章.md) (第1页)
[第二章](002-第二章.md) (第10页)
```

### 水印检测失败

```bash
# 手动指定区域
book-extractor watermark image.png --region 500,500,800,600
```

## 作为Claude Skill使用

1. 将 `.claude/skills/book-extractor.md` 复制到你的 `~/.claude/skills/`
2. 在Claude Code中使用：
   - "提取这本书的章节"
   - "OCR识别所有章节"
   - "去除这些图片的水印"

## 开发

```bash
# 运行测试
pytest tests/

# 代码格式化
black book_extractor/
```

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

[MIT License](LICENSE)

## 作者

Your Name

## 致谢

- PyMuPDF - PDF处理
- EasyOCR - OCR识别
- Click - CLI框架

---

**注意**: 本工具仅供个人学习和研究使用。请遵守版权法律法规。
