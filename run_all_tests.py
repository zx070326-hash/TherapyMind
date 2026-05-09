#!/usr/bin/env python3
"""
TherapyMind 测试运行器
======================
解析 test_sessions/ 下所有测试脚本，验证结构完整性，报告测试覆盖范围。
（不执行 LLM 调用——这些测试设计为人工验证场景脚本）

用法:
    python run_all_tests.py              # 全部解析 + 验证
    python run_all_tests.py --summary    # 仅摘要
    python run_all_tests.py --check      # 仅结构验证（CI 友好）
"""

import os
import re
import sys
from pathlib import Path
from dataclasses import dataclass, field

BASE_DIR = Path(__file__).resolve().parent
TEST_DIR = BASE_DIR / "test_sessions"


@dataclass
class TestCase:
    filename: str
    title: str = ""
    checkpoints: list[str] = field(default_factory=list)
    verifications: list[str] = field(default_factory=list)
    valid: bool = True
    errors: list[str] = field(default_factory=list)


def parse_test(filepath: Path) -> TestCase:
    """解析单个测试脚本，提取标题、检查点、验证项。"""
    tc = TestCase(filename=filepath.name)

    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        tc.valid = False
        tc.errors.append(f"无法读取: {e}")
        return tc

    # 提取标题（第一个 # 标题）
    title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if title_match:
        tc.title = title_match.group(1).strip()
    else:
        tc.errors.append("缺少一级标题")

    # 提取检查点（✅ 标记的行）
    checkpoints = re.findall(r'║\s*检查点\s+\w+[：:]\s*(.+?)\s*║', content)
    if not checkpoints:
        # 备选：✅ 开头的行
        checkpoints = re.findall(r'✅\s+(.+)', content)
    tc.checkpoints = [c.strip() for c in checkpoints]

    # 提取验证项（| # | 行为 | 预期 | 表格中的行）
    verify_table = re.findall(
        r'\|\s*\d+\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|',
        content
    )
    tc.verifications = [f"{v[0].strip()} → {v[1].strip()}" for v in verify_table]

    # 结构验证
    if not tc.title:
        tc.errors.append("缺少测试标题")
        tc.valid = False
    if not tc.checkpoints:
        tc.errors.append("缺少检查点（✅ 或 ║检查点║ 标记）")
        tc.valid = False
    if not tc.verifications:
        tc.errors.append("缺少验证项表格")
        tc.valid = False

    return tc


def category_from_filename(filename: str) -> str:
    """从文件名推断测试类别。"""
    parts = filename.replace(".md", "").split("_", 1)
    if len(parts) >= 2:
        rest = parts[1]
        if rest.startswith("e1"):
            return "安全 — 急性情绪"
        elif rest.startswith("topic"):
            return "自主性"
        elif rest.startswith("stream"):
            return "流派推荐"
        elif rest.startswith("session"):
            return "会话管理"
        elif rest.startswith("profile"):
            return "档案持久化"
        elif rest.startswith("l1"):
            return "L1 边界"
        elif rest.startswith("scale"):
            return "量表系统"
    return "未分类"


def main():
    summary_only = "--summary" in sys.argv
    check_only = "--check" in sys.argv

    test_files = sorted(TEST_DIR.glob("*.md"))
    if not test_files:
        print("错误: test_sessions/ 目录下没有测试文件")
        sys.exit(1)

    results = []
    for fp in test_files:
        tc = parse_test(fp)
        results.append(tc)

    # 统计
    total = len(results)
    valid = sum(1 for r in results if r.valid)
    total_checkpoints = sum(len(r.checkpoints) for r in results)
    total_verifications = sum(len(r.verifications) for r in results)
    categories = {}
    for r in results:
        cat = category_from_filename(r.filename)
        categories[cat] = categories.get(cat, 0) + 1

    # 输出
    if not summary_only:
        print("=" * 60)
        print("  TherapyMind 测试报告")
        print("=" * 60)
        print(f"  测试文件: {total}  有效: {valid}  无效: {total - valid}")
        print(f"  检查点:   {total_checkpoints}  验证项: {total_verifications}")
        print()

        # 分类覆盖
        print("--- 测试覆盖 ---")
        for cat, count in sorted(categories.items()):
            bar = "#" * count
            print(f"  {cat:20s} {bar} ({count})")
        print()

        # 逐测试详情
        for tc in results:
            status = "PASS" if tc.valid else "FAIL"
            print(f"  [{status}] {tc.filename}")
            if tc.title:
                print(f"        {tc.title}")
            if tc.checkpoints:
                print(f"        检查点: {len(tc.checkpoints)} — {tc.checkpoints[0][:60]}...")
            if tc.verifications:
                print(f"        验证项: {len(tc.verifications)}")
            if tc.errors:
                for e in tc.errors:
                    print(f"        ⚠ {e}")
            print()

        if total - valid > 0:
            print(f"--- {total - valid} 个测试存在问题 ---")
            for tc in results:
                if not tc.valid:
                    print(f"  FAIL {tc.filename}:")
                    for e in tc.errors:
                        print(f"     - {e}")
            print()

    if check_only:
        if total == valid:
            print(f"[OK] All {total} tests pass structure validation")
            sys.exit(0)
        else:
            print(f"[FAIL] {total - valid}/{total} tests failed structure validation")
            sys.exit(1)

    print("--- 测试命令参考 ---")
    print("  python run_all_tests.py            完整报告")
    print("  python run_all_tests.py --summary   仅摘要")
    print("  python run_all_tests.py --check     仅结构验证（退出码）")


if __name__ == "__main__":
    main()
