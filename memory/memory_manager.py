#!/usr/bin/env python3
"""
TherapyMind Memory Manager
===========================
档案读写 CLI 工具。负责 profile.json 的创建、读取、写入、摘要。

用法:
    python memory/memory_manager.py load <user_id>
    python memory/memory_manager.py save <user_id> <json_file_path>
    python memory/memory_manager.py save <user_id> -          # 从 stdin 读取 JSON
    python memory/memory_manager.py view <user_id>
    python memory/memory_manager.py list                       # 列出所有档案
    python memory/memory_manager.py delete <user_id>           # 删除档案
    python memory/memory_manager.py export <user_id>           # 导出为可移植格式
    python memory/memory_manager.py draft-save <user_id>       # 保存会话草稿（JSON 从 stdin 读取）
    python memory/memory_manager.py draft-load <user_id>       # 读取会话草稿
    python memory/memory_manager.py draft-clear <user_id>      # 删除会话草稿
"""

import json
import os
import sys
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent  # TherapyMind 根目录
PROFILES_DIR = BASE_DIR / "memory" / "profiles"
SCHEMA_VERSION = "3.7.0"
MAX_USER_ID_LEN = 64
TZ = timezone(timedelta(hours=8))  # 北京时间

# ---------------------------------------------------------------------------
# 默认档案
# ---------------------------------------------------------------------------

def default_profile(user_id: str) -> dict:
    ts = datetime.now(TZ).isoformat(timespec="seconds")
    return {
        "schema_version": SCHEMA_VERSION,
        "user_id": user_id,
        "display_name": user_id,
        "created": ts,
        "updated": ts,
        "thinking_preference": "summary",
        "current_phase": "assessment",
        "phase_switch_mode": "confirm",
        "total_sessions": 0,
        "narrative_arc": {
            "core_issue": "",
            "discovered_patterns": [],
            "recent_progress": "",
            "next_direction": ""
        },
        "milestones": [],
        "core_issues": [],
        "identified_patterns": [],
        "approach_history": [],
        "session_log": [],
        "safety_flags": [],
        "topic_autonomy": {},
        "suds_scores": [],
        "scale_scores": []
    }

# ---------------------------------------------------------------------------
# 字段迁移 — 补全旧档案缺失字段
# ---------------------------------------------------------------------------

REQUIRED_TOP_FIELDS = {
    "schema_version", "user_id", "display_name", "created", "updated",
    "thinking_preference", "current_phase", "phase_switch_mode",
    "total_sessions", "narrative_arc", "milestones", "core_issues",
    "identified_patterns", "approach_history", "session_log",
    "safety_flags", "topic_autonomy", "suds_scores", "scale_scores"
}

REQUIRED_NARRATIVE_FIELDS = {
    "core_issue", "discovered_patterns", "recent_progress", "next_direction"
}

def migrate(data: dict, user_id: str) -> tuple[dict, bool]:
    """补全旧档案中缺失的字段。返回 (data, changed)。"""
    defaults = default_profile(user_id)
    changed = False

    # 顶层字段
    for key in REQUIRED_TOP_FIELDS:
        if key not in data:
            data[key] = defaults[key]
            changed = True

    # 保留原始的 created 时间
    if not data.get("created"):
        data["created"] = defaults["created"]
        changed = True

    # narrative_arc 子字段
    if not isinstance(data.get("narrative_arc"), dict):
        data["narrative_arc"] = defaults["narrative_arc"]
        changed = True
    else:
        for key in REQUIRED_NARRATIVE_FIELDS:
            if key not in data["narrative_arc"]:
                data["narrative_arc"][key] = defaults["narrative_arc"][key]
                changed = True

    # schema_version 升级
    data["schema_version"] = SCHEMA_VERSION

    return data, changed

# ---------------------------------------------------------------------------
# 路径工具
# ---------------------------------------------------------------------------

def sanitize_user_id(user_id: str) -> str:
    """只保留字母、数字、_- 和中文，防止路径遍历。"""
    cleaned = re.sub(r'[^\w\-\u4e00-\u9fff]', '_', user_id.strip())
    if len(cleaned) > MAX_USER_ID_LEN:
        cleaned = cleaned[:MAX_USER_ID_LEN]
    if not cleaned:
        raise ValueError("user_id 为空或仅含非法字符")
    return cleaned

def profile_dir(uid: str) -> Path:
    return PROFILES_DIR / uid

def profile_path(uid: str) -> Path:
    return profile_dir(uid) / "profile.json"

def backup_path(uid: str) -> Path:
    return profile_dir(uid) / "profile.json.bak"

def draft_path(uid: str) -> Path:
    return profile_dir(uid) / ".draft"

# ---------------------------------------------------------------------------
# 原子写入
# ---------------------------------------------------------------------------

def _atomic_write(ppath: Path, bpath: Path, data: dict) -> None:
    """原子写入：先写临时文件 → 备份旧文件 → rename"""
    ppath.parent.mkdir(parents=True, exist_ok=True)

    # 写入临时文件
    tmp = ppath.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # 备份旧文件
    if ppath.exists():
        try:
            bpath.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            ppath.rename(bpath)
        except OSError:
            pass

    # 原子 rename
    tmp.rename(ppath)

# ---------------------------------------------------------------------------
# 命令实现
# ---------------------------------------------------------------------------

def cmd_load(uid: str) -> None:
    """读取档案。不存在则自动创建。"""
    uid = sanitize_user_id(uid)
    pdir = profile_dir(uid)
    ppath = profile_path(uid)

    if ppath.exists():
        try:
            with open(ppath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            # 文件损坏，尝试从备份恢复
            bpath = backup_path(uid)
            if bpath.exists():
                with open(bpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                print(f'{{"error":"profile_corrupted","detail":"{e}"}}',
                      file=sys.stderr)
                sys.exit(1)

        # 迁移
        data, changed = migrate(data, uid)
        if changed:
            _atomic_write(ppath, backup_path(uid), data)
    else:
        data = default_profile(uid)
        pdir.mkdir(parents=True, exist_ok=True)
        _atomic_write(ppath, backup_path(uid), data)

    # 输出到 stdout
    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_save(uid: str, src_path: str) -> None:
    """保存档案。从文件读取 JSON（或 stdin 当 src_path='-'），校验后原子写入。"""
    uid = sanitize_user_id(uid)

    if src_path == "-":
        # 从 stdin 读取 JSON（Agent 通过 exec_shell 的 stdin 参数传入）
        raw = sys.stdin.read()
        if not raw.strip():
            print('{"error":"stdin_empty","detail":"no JSON received on stdin"}',
                  file=sys.stderr)
            sys.exit(1)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            print(f'{{"error":"invalid_json","detail":"{e}"}}',
                  file=sys.stderr)
            sys.exit(1)
    else:
        src = Path(src_path)
        if not src.exists():
            print(f'{{"error":"file_not_found","detail":"{src_path}"}}',
                  file=sys.stderr)
            sys.exit(1)
        try:
            with open(src, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f'{{"error":"invalid_json","detail":"{e}"}}',
                  file=sys.stderr)
            sys.exit(1)

    # 校验
    if not isinstance(data, dict):
        print('{"error":"not_a_json_object"}', file=sys.stderr)
        sys.exit(1)

    if "user_id" not in data:
        data["user_id"] = uid

    # 自动截断历史数组（防止档案无限增长）
    MAX_SESSION_LOG = 50
    MAX_SUDS = 30
    MAX_SCALE = 30
    truncated = {}
    for field, max_len in [("session_log", MAX_SESSION_LOG),
                            ("suds_scores", MAX_SUDS),
                            ("scale_scores", MAX_SCALE)]:
        arr = data.get(field, [])
        if isinstance(arr, list) and len(arr) > max_len:
            truncated[field] = len(arr) - max_len
            data[field] = arr[-max_len:]

    # 更新元数据
    data["updated"] = datetime.now(TZ).isoformat(timespec="seconds")
    data["schema_version"] = SCHEMA_VERSION

    # 原子写入
    pdir = profile_dir(uid)
    ppath = profile_path(uid)
    bpath = backup_path(uid)
    pdir.mkdir(parents=True, exist_ok=True)

    _atomic_write(ppath, bpath, data)

    result = {
        "status": "ok",
        "path": str(ppath),
        "updated": data["updated"],
        "total_sessions": data.get("total_sessions", 0)
    }
    if truncated:
        result["truncated"] = truncated
    print(json.dumps(result, ensure_ascii=False))


def cmd_view(uid: str) -> None:
    """人类可读的档案摘要"""
    uid = sanitize_user_id(uid)
    ppath = profile_path(uid)

    if not ppath.exists():
        print(f"档案不存在: {uid}（首次会话将自动创建）")
        return

    with open(ppath, "r", encoding="utf-8") as f:
        data = json.load(f)

    na = data.get("narrative_arc", {})
    ms = data.get("milestones", [])
    sf = data.get("safety_flags", [])
    ta = data.get("topic_autonomy", {})

    print(f"=== {data.get('display_name', uid)} 的档案 ===")
    print(f"用户 ID:       {data.get('user_id')}")
    print(f"总会话数:      {data.get('total_sessions', 0)}")
    print(f"当前阶段:      {data.get('current_phase', 'assessment')}")
    print(f"思考偏好:      {data.get('thinking_preference', 'summary')}")
    print(f"创建时间:      {data.get('created', '?')}")
    print(f"最后更新:      {data.get('updated', '?')}")
    print()
    print("--- 叙事线 ---")
    print(f"核心议题:      {na.get('core_issue', '(未设定)')}")
    print(f"最近进展:      {na.get('recent_progress', '(未设定)')}")
    print(f"下一步:        {na.get('next_direction', '(未设定)')}")
    discovered = na.get("discovered_patterns", [])
    identified = data.get("identified_patterns", [])
    if discovered:
        print(f"候选模式:      {', '.join(discovered)}")
    if identified:
        print(f"已确认模式:    {', '.join(identified)}")
    print()
    print(f"--- 里程碑 ({len(ms)} 个) ---")
    for m in ms[-5:]:
        print(f"  [{m.get('date', '?')}] {m.get('type', '?')} — "
              f"{m.get('description', '?')}")
    if len(ms) > 5:
        print(f"  ... 共 {len(ms)} 个，仅显示最近 5 个")
    print()
    if sf:
        print(f"--- 安全标记 ({len(sf)} 个) ---")
        for f in sf:
            print(f"  [{f.get('date', '?')}] session#{f.get('session', '?')} "
                  f"— {f.get('type', '?')}")
        print()
    if ta:
        print("--- 话题级自主性 ---")
        for topic, level in ta.items():
            print(f"  {topic}: Autonomy {level}")
        print()
    ss = data.get("suds_scores", [])
    if ss:
        print(f"--- SUDS 困扰评分 ({len(ss)} 条) ---")
        for s in ss[-10:]:
            print(f"  session#{s.get('session','?')}  "
                  f"score={s.get('score','?')}  "
                  f"[{s.get('date','?')}]")
        if len(ss) > 10:
            print(f"  ... 共 {len(ss)} 条，仅显示最近 10 条")
        print()
    sc = data.get("scale_scores", [])
    if sc:
        print(f"--- 量表施测记录 ({len(sc)} 条) ---")
        for s in sc[-10:]:
            print(f"  [{s.get('date','?')}] session#{s.get('session','?')}  "
                  f"{s.get('scale','?')}  total={s.get('total','?')}  "
                  f"{s.get('label','?')}")
        if len(sc) > 10:
            print(f"  ... 共 {len(sc)} 条，仅显示最近 10 条")
        print()


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def cmd_list() -> None:
    """列出所有档案的摘要。"""
    if not PROFILES_DIR.exists():
        print("暂无档案")
        return

    profiles = []
    for pdir in PROFILES_DIR.iterdir():
        if pdir.is_dir():
            ppath = pdir / "profile.json"
            if ppath.exists():
                try:
                    with open(ppath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    profiles.append({
                        "user_id": data.get("user_id", pdir.name),
                        "display_name": data.get("display_name", "?"),
                        "total_sessions": data.get("total_sessions", 0),
                        "current_phase": data.get("current_phase", "?"),
                        "updated": data.get("updated", "?")[:10]
                    })
                except Exception:
                    pass

    if not profiles:
        print("暂无有效档案")
        return

    print(f"{'用户ID':20s} {'称呼':12s} {'会话':>4s} {'阶段':10s} {'最后更新':>10s}")
    print("-" * 62)
    for p in profiles:
        print(f"{p['user_id']:20s} {p['display_name']:12s} {p['total_sessions']:4d} "
              f"{p['current_phase']:10s} {p['updated']:>10s}")
    print(f"\n共 {len(profiles)} 个档案")


def cmd_delete(uid: str) -> None:
    """删除档案（含备份和临时文件）。"""
    uid = sanitize_user_id(uid)
    pdir = profile_dir(uid)

    if not pdir.exists():
        print(f"档案不存在: {uid}")
        return

    import shutil
    shutil.rmtree(pdir)
    print(json.dumps({"status": "deleted", "user_id": uid}, ensure_ascii=False))


def cmd_export(uid: str) -> None:
    """导出档案为可移植的 JSON 格式（去除内部路径信息）。"""
    uid = sanitize_user_id(uid)
    ppath = profile_path(uid)

    if not ppath.exists():
        print(f'{{"error":"not_found","detail":"档案不存在: {uid}"}}', file=sys.stderr)
        sys.exit(1)

    with open(ppath, "r", encoding="utf-8") as f:
        data = json.load(f)

    export_data = {
        "exported_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "schema_version": SCHEMA_VERSION,
        "profile": data
    }
    print(json.dumps(export_data, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------------------
# Draft 命令 — 会话中断恢复
# ---------------------------------------------------------------------------

DRAFT_REQUIRED_FIELDS = {"user_id", "total_sessions", "last_topic", "last_suds", "saved_at"}

def cmd_draft_save(uid: str) -> None:
    """保存会话草稿。从 stdin 读取轻量 JSON，写入 .draft 文件。"""
    uid = sanitize_user_id(uid)
    raw = sys.stdin.read()
    if not raw.strip():
        print('{"error":"stdin_empty","detail":"no JSON received on stdin"}',
              file=sys.stderr)
        sys.exit(1)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f'{{"error":"invalid_json","detail":"{e}"}}', file=sys.stderr)
        sys.exit(1)
    if not isinstance(data, dict):
        print('{"error":"not_a_json_object"}', file=sys.stderr)
        sys.exit(1)
    # 校验必要字段
    missing = DRAFT_REQUIRED_FIELDS - set(data.keys())
    if missing:
        print(f'{{"error":"missing_fields","detail":"缺少: {", ".join(sorted(missing))}"}}',
              file=sys.stderr)
        sys.exit(1)
    # 补时间戳
    if "saved_at" not in data or not data["saved_at"]:
        data["saved_at"] = datetime.now(TZ).isoformat(timespec="seconds")
    data["user_id"] = uid

    dpath = draft_path(uid)
    dpath.parent.mkdir(parents=True, exist_ok=True)
    tmp = dpath.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.rename(dpath)

    print(json.dumps({"status": "ok", "path": str(dpath), "saved_at": data["saved_at"]},
                     ensure_ascii=False))


def cmd_draft_load(uid: str) -> None:
    """读取会话草稿。存在则返回 JSON，不存在则返回空标记。"""
    uid = sanitize_user_id(uid)
    dpath = draft_path(uid)

    if not dpath.exists():
        print(json.dumps({"status": "not_found", "user_id": uid}, ensure_ascii=False))
        return

    try:
        with open(dpath, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f'{{"error":"draft_corrupted","detail":"{e}"}}', file=sys.stderr)
        sys.exit(1)

    # 检查时效性（>24小时视为过期）
    try:
        saved_str = data.get("saved_at", "")
        saved_at = datetime.fromisoformat(saved_str)
        # 标准化为北京时间
        if saved_at.tzinfo is None:
            saved_at = saved_at.replace(tzinfo=TZ)
        now = datetime.now(TZ)
        age = now - saved_at
        data["age_hours"] = round(age.total_seconds() / 3600, 1)
        data["expired"] = age.total_seconds() > 86400
    except (ValueError, TypeError):
        data["age_hours"] = None
        data["expired"] = False

    print(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_draft_clear(uid: str) -> None:
    """删除会话草稿。幂等——草稿不存在也返回 ok。"""
    uid = sanitize_user_id(uid)
    dpath = draft_path(uid)

    existed = dpath.exists()
    if existed:
        try:
            dpath.unlink()
        except OSError as e:
            print(f'{{"error":"unlink_failed","detail":"{e}"}}', file=sys.stderr)
            sys.exit(1)

    print(json.dumps({"status": "ok", "user_id": uid, "existed": existed},
                     ensure_ascii=False))


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main():
    if len(sys.argv) < 2:
        print("用法: python memory/memory_manager.py <load|save|view|list|delete|export|draft-save|draft-load|draft-clear> <user_id> [args...]",
              file=sys.stderr)
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "list":
        cmd_list()
        return

    if cmd == "delete":
        if len(sys.argv) < 3:
            print("用法: python memory/memory_manager.py delete <user_id>", file=sys.stderr)
            sys.exit(1)
        cmd_delete(sys.argv[2])
        return

    if cmd == "export":
        if len(sys.argv) < 3:
            print("用法: python memory/memory_manager.py export <user_id>", file=sys.stderr)
            sys.exit(1)
        cmd_export(sys.argv[2])
        return

    if cmd == "draft-save":
        if len(sys.argv) < 3:
            print("用法: python memory/memory_manager.py draft-save <user_id>  (JSON 从 stdin 读取)", file=sys.stderr)
            sys.exit(1)
        cmd_draft_save(sys.argv[2])
        return

    if cmd == "draft-load":
        if len(sys.argv) < 3:
            print("用法: python memory/memory_manager.py draft-load <user_id>", file=sys.stderr)
            sys.exit(1)
        cmd_draft_load(sys.argv[2])
        return

    if cmd == "draft-clear":
        if len(sys.argv) < 3:
            print("用法: python memory/memory_manager.py draft-clear <user_id>", file=sys.stderr)
            sys.exit(1)
        cmd_draft_clear(sys.argv[2])
        return

    if len(sys.argv) < 3:
        print("用法: python memory/memory_manager.py <load|save|view|list|delete|export|draft-save|draft-load|draft-clear> <user_id> [args...]",
              file=sys.stderr)
        sys.exit(1)

    uid = sys.argv[2]

    if cmd == "load":
        cmd_load(uid)
    elif cmd == "save":
        if len(sys.argv) < 4:
            print("用法: python memory/memory_manager.py save <user_id> <json_file_path|-",
                  file=sys.stderr)
            sys.exit(1)
        cmd_save(uid, sys.argv[3])
    elif cmd == "view":
        cmd_view(uid)
    else:
        print(f"未知命令: {cmd}。可用: load, save, view, list, delete, export, draft-save, draft-load, draft-clear", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
