#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
状态管理模块 - 进度追踪和断点续传
"""
import os
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


class StateManager:
    """状态管理器 - 追踪处理进度"""

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.state_dir = self.project_dir / ".state"
        self.state_dir.mkdir(exist_ok=True)

        self.progress_file = self.state_dir / "progress.json"
        self.chapters_file = self.state_dir / "chapters.json"
        self.retry_file = self.state_dir / "retry_queue.json"

        self.progress = self._load_progress()
        self.chapters = self._load_chapters()

    def _load_progress(self) -> Dict[str, Any]:
        """加载总体进度"""
        if self.progress_file.exists():
            with open(self.progress_file, "r", encoding="utf-8") as f:
                return json.load(f)

        # 初始化进度
        return {
            "project": self.project_dir.name,
            "started_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "current_step": "init",
            "statistics": {
                "total": 0,
                "completed": 0,
                "failed": 0,
                "pending": 0,
            },
        }

    def _load_chapters(self) -> Dict[str, Dict[str, Any]]:
        """加载章节状态"""
        if self.chapters_file.exists():
            with open(self.chapters_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save(self):
        """保存所有状态"""
        self.progress["last_updated"] = datetime.now().isoformat()

        with open(self.progress_file, "w", encoding="utf-8") as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)

        with open(self.chapters_file, "w", encoding="utf-8") as f:
            json.dump(self.chapters, f, ensure_ascii=False, indent=2)

    def init_chapters(self, chapters: List[Dict[str, Any]]):
        """初始化章节列表"""
        self.progress["statistics"]["total"] = len(chapters)
        self.progress["statistics"]["pending"] = len(chapters)

        for chapter in chapters:
            chapter_id = chapter.get("id") or chapter.get("filename", "").split(".")[0]
            self.chapters[chapter_id] = {
                "status": "pending",
                "title": chapter.get("title", ""),
                "filename": chapter.get("filename", ""),
                "page_num": chapter.get("page", 0),
                "end_page": chapter.get("end_page", chapter.get("page", 0)),
            }

        self.save()

    def update_chapter(
        self,
        chapter_id: str,
        status: str,
        **metadata
    ):
        """更新章节状态

        Args:
            chapter_id: 章节ID
            status: 状态 (pending | processing | completed | failed)
            **metadata: 额外信息 (text_length, engine, error, etc.)
        """
        if chapter_id not in self.chapters:
            self.chapters[chapter_id] = {}

        old_status = self.chapters[chapter_id].get("status", "pending")
        self.chapters[chapter_id]["status"] = status

        # 更新统计
        if old_status != status:
            self.progress["statistics"][old_status] -= 1
            self.progress["statistics"][status] += 1

        # 添加元数据
        if status == "completed":
            self.chapters[chapter_id]["processed_at"] = datetime.now().isoformat()
            self.chapters[chapter_id].update(metadata)

        elif status == "failed":
            self.chapters[chapter_id]["error"] = metadata.get("error", "Unknown error")
            self.chapters[chapter_id]["retry_count"] = self.chapters[chapter_id].get("retry_count", 0) + 1

        self.save()

    def set_current_step(self, step: str):
        """设置当前步骤"""
        self.progress["current_step"] = step
        self.save()

    def get_chapter(self, chapter_id: str) -> Optional[Dict[str, Any]]:
        """获取单个章节状态"""
        return self.chapters.get(chapter_id)

    def get_chapters_by_status(self, status: str) -> List[str]:
        """按状态获取章节ID列表"""
        return [cid for cid, info in self.chapters.items() if info.get("status") == status]

    def get_failed_chapters(self) -> List[str]:
        """获取所有失败的章节"""
        return self.get_chapters_by_status("failed")

    def get_pending_chapters(self) -> List[str]:
        """获取所有待处理的章节"""
        return self.get_chapters_by_status("pending")

    def get_statistics(self) -> Dict[str, int]:
        """获取统计信息"""
        return self.progress["statistics"]

    def print_progress(self):
        """打印进度"""
        stats = self.progress["statistics"]
        total = stats["total"]
        completed = stats["completed"]
        failed = stats["failed"]

        progress_pct = (completed / total * 100) if total > 0 else 0

        print(f"\n进度: {completed}/{total} ({progress_pct:.1f}%)")
        print(f"  成功: {completed}")
        print(f"  失败: {failed}")
        print(f"  待处理: {stats['pending']}")

    def can_resume(self) -> bool:
        """是否可以恢复"""
        return self.progress["current_step"] not in ["init", "done"]

    def add_to_retry_queue(self, chapter_id: str, reason: str = ""):
        """添加到重试队列"""
        queue = []
        if self.retry_file.exists():
            with open(self.retry_file, "r", encoding="utf-8") as f:
                queue = json.load(f)

        queue.append({
            "chapter_id": chapter_id,
            "reason": reason,
            "added_at": datetime.now().isoformat(),
        })

        with open(self.retry_file, "w", encoding="utf-8") as f:
            json.dump(queue, f, ensure_ascii=False, indent=2)

    def get_retry_queue(self) -> List[Dict[str, str]]:
        """获取重试队列"""
        if self.retry_file.exists():
            with open(self.retry_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def clear_retry_queue(self):
        """清空重试队列"""
        if self.retry_file.exists():
            self.retry_file.unlink()
