from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="book-extractor",
    version="0.1.0",
    author="Your Name",
    description="PDF书籍数字化工具 - 提取章节、OCR、去水印",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pypdf>=5.0.0",
        "PyMuPDF>=1.23.0",
        "easyocr>=1.7.0",
        "Pillow>=10.0.0",
        "PyYAML>=6.0",
        "click>=8.0.0",
        "rich>=13.0.0",
        "tqdm>=4.65.0",
    ],
    entry_points={
        "console_scripts": [
            "book-extractor=book_extractor.cli:main",
        ],
    },
)
