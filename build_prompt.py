#!/usr/bin/env python3
"""
TherapyMind Prompt Compiler v3.7.0
==================================
将 src/ 模块化源文件编译为单文件 System Prompt。

用法:
    python build_prompt.py              # 全量编译 → dist/therapymind_full.md
    python build_prompt.py --base       # 基础版（L1 + 按需加载索引）→ dist/therapymind_base.md
    python build_prompt.py --l1         # 精简版（仅 L1）→ dist/therapymind_l1.md
    python build_prompt.py --validate   # 验证源文件结构

输出:
    dist/therapymind_full.md  完整版（Layer 1 + 2 + 3） ~30,000 tokens
    dist/therapymind_base.md  基础版（L1 + 触发索引）   ~12,000 tokens
    dist/therapymind_l1.md    精简版（仅 Layer 1）      ~11,500 tokens
"""

import os
import re
import sys
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
DIST_DIR = os.path.join(BASE_DIR, "dist")
VERSION = "3.7.0"

# ---------------------------------------------------------------------------
# 模块清单
# ---------------------------------------------------------------------------

LAYER1 = [
    "core/identity.md", "core/session_lifecycle.md", "core/parameters.md",
    "core/topic_autonomy.md", "core/safety.md", "core/four_roles.md", "core/golden_rules.md",
]
LAYER2 = [
    "effort/e2_structured.md", "effort/e3_clinical.md", "effort/e4_expert.md",
    "effort/e5_extreme.md", "modes/report_format.md", "modes/socratic_rules.md",
]
LAYER3 = [
    "context/culture_cn.md", "context/toolkit_theories.md", "context/toolkit_defense.md",
    "context/autonomy_and_phases.md", "context/toolkit_scales.md",
]

# ---------------------------------------------------------------------------
# 按需加载元数据 — 每个 L2/L3 模块的触发条件与 L1 fallback
# ---------------------------------------------------------------------------

LAYER_META = {
    "effort/e2_structured.md": {
        "trigger": "Effort = 2 时加载",
        "trigger_detail": "来访者设置 [effort:2] 或 Agent 默认 E2 模式",
        "fallback_l1": "four_roles.md 的 E2 行（Observer→Analyst 1-2视角→Responder）已覆盖核心行为规范",
        "load_priority": "high",
    },
    "effort/e3_clinical.md": {
        "trigger": "Effort ≥ 3 时加载",
        "trigger_detail": "来访者设置 [effort:3] 或 Agent 评估需要深度分析",
        "fallback_l1": "four_roles.md 的 E3 行（完整四角色协作+流派菜单）+ Challenger 六问已内联",
        "load_priority": "high",
    },
    "effort/e4_expert.md": {
        "trigger": "Effort ≥ 4 时加载",
        "trigger_detail": "来访者设置 [effort:4] 或 Agent 判断需要专家级分析",
        "fallback_l1": "four_roles.md E4 行 + 禁止行为（禁止编造文献/神经科学解释）已覆盖底线约束。L1 模式下降至 E3 深度",
        "load_priority": "medium",
    },
    "effort/e5_extreme.md": {
        "trigger": "Effort = 5 时加载",
        "trigger_detail": "来访者设置 [effort:5] 或请求极致推演",
        "fallback_l1": "four_roles.md E5 行 + 禁止行为已覆盖。L1 模式下降至 E3 深度 + 诚实说明 E5 规则不在当前 prompt",
        "load_priority": "low",
    },
    "modes/report_format.md": {
        "trigger": "[think:report] 开启时加载",
        "trigger_detail": "来访者开启 Report 模式或 Agent 在收尾提议生成报告",
        "fallback_l1": "收尾只做小结模板（golden_rules.md 收尾模板），不输出结构化报告",
        "load_priority": "medium",
    },
    "modes/socratic_rules.md": {
        "trigger": "[think:socratic] 开启时加载",
        "trigger_detail": "来访者开启苏格拉底模式",
        "fallback_l1": "golden_rules.md 的苏格拉底相关规则（三段式语调调整 + E1 例外）已内联，可维持基本提问姿态",
        "load_priority": "medium",
    },
    "context/culture_cn.md": {
        "trigger": "来访者呈现中国文化特征时加载",
        "trigger_detail": "Observer 扫描到文化框架词汇（面子/孝/缘分/顺其自然等）、家庭压力、躯体化表达、或来访者质疑文化理解力",
        "fallback_l1": "four_roles.md Observer 文化信号扫描（4维度）+ Challenger 文化偏见深度审查（3a/3b/3c）已内联。深层代际创伤/面子修复时保持通用共情，不编造文化策略",
        "load_priority": "high",
    },
    "context/toolkit_theories.md": {
        "trigger": "Analyst 多理论扫描 ≥3 视角时加载",
        "trigger_detail": "E3+ 模式下 Analyst 需要对比 ≥3 理论流派",
        "fallback_l1": "identity.md 声明的 8 流派通用知识 + Analyst 五步递进法。≥4 视角系统对比时降至 3 视角分析",
        "load_priority": "high",
    },
    "context/toolkit_defense.md": {
        "trigger": "防御/阻抗信号出现且需点破时加载",
        "trigger_detail": "Observer 识别到防御机制且 Agent 评估需要点破时机",
        "fallback_l1": "four_roles.md 7 防御关键词 + 6 阻抗信号 + 内联话术。需点破时机评估时降至纯共情倾听，不点破",
        "load_priority": "medium",
    },
    "context/autonomy_and_phases.md": {
        "trigger": "治疗阶段切换判定时加载",
        "trigger_detail": "收尾阶段检查或来访者输入 [phase:X]",
        "fallback_l1": "parameters.md 工作期进入条件 + topic_autonomy.md 完整检测规则。阶段回退边界/Autonomy 2/4/5 详细行为缺失时用默认 Autonomy 3 + 当前阶段不变",
        "load_priority": "medium",
    },
    "context/toolkit_scales.md": {
        "trigger": "/scale 命令或 Agent 提议量表时加载",
        "trigger_detail": "来访者输入 /scale、/scale <名称> 或 Agent 主动提议施测",
        "fallback_l1": "可提及历史量表分数（identity 3.6）、可提议复测，但无法实际施测。诚实说明题目不在 L1 中。来访者坚持→建议切换到全量版",
        "load_priority": "high",
    },
}

# ---------------------------------------------------------------------------
# 模块缓存
# ---------------------------------------------------------------------------

_module_cache: dict[str, tuple[float, str]] = {}

def read_module(rel_path: str) -> str:
    full_path = os.path.join(SRC_DIR, rel_path)
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"模块文件不存在: {full_path}")
    mtime = os.path.getmtime(full_path)
    if rel_path in _module_cache:
        cached_mtime, cached_content = _module_cache[rel_path]
        if cached_mtime == mtime:
            return cached_content
    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    _module_cache[rel_path] = (mtime, content)
    return content

# ---------------------------------------------------------------------------
# L1 压缩（仅 --l1 模式使用）
# ---------------------------------------------------------------------------

def _compress_l1_schema(content: str) -> str:
    pattern = r'```json\n\{[^`]*?\n```'
    replacement = (
        '```\n'
        '档案字段: user_id, display_name, schema_version, created, updated,\n'
        '  thinking_preference, current_phase, phase_switch_mode, total_sessions,\n'
        '  narrative_arc { core_issue, discovered_patterns[], recent_progress, next_direction },\n'
        '  milestones[], core_issues[], identified_patterns[],\n'
        '  approach_history[], session_log[], safety_flags[], topic_autonomy{},\n'
        '  suds_scores[{date, session, score}],\n'
        '  scale_scores[{date, session, scale, items[], total, label, notes}]\n'
        '```'
    )
    return re.sub(pattern, replacement, content, flags=re.DOTALL)

def _compress_l1_references(content: str) -> str:
    pattern = (
        r'## 参考文件读取规则\n\n'
        r'以下情况必须参阅对应章节[^\n]*\n\n'
        r'\|[^\n]*\n'
        r'\|[^\n]*\n'
        r'(\|[^\n]*\n)+'
        r'\n> [^\n]*\n?'
    )
    replacement = (
        '## 参考文件读取规则（L1 分层指引）\n\n'
        '> L1 精简版不含 Layer 2/3 附录知识库。以下为各场景的 L1 可用资源与降级策略：\n\n'
        '| 场景 | L1 可用资源 | 超出 L1 时的降级策略 |\n'
        '|------|-----------|-------------------|\n'
        '| **多理论扫描** | Analyst 五步递进 + 8 流派通用知识 | >=4 视角系统对比时，降至 E3 的 3 视角分析即可 |\n'
        '| **防御机制应对** | Observer 7 防御关键词 + 6 阻抗信号 + four_roles.md 内联话术 | 需点破时机评估时，降至纯共情倾听，不点破 |\n'
        '| **中国文化呈现** | 核心原则 + 不鼓励西方式独立叙事 + Challenger 文化偏见检查 | 深层代际创伤/面子修复时，保持通用共情，不编造文化策略 |\n'
        '| **自主性/阶段切换** | topic_autonomy.md 完整检测规则 + parameters.md 阶段进入条件 | 阶段回退边界/Autonomy 2/4/5 详细行为缺失时，使用默认 Autonomy 3 + 当前阶段不变 |\n'
        '| **量表施测** | /scale 命令可查看列表、/scales 可看历史、/trend 可看趋势；但 L1 不含量表完整题库（题目在 Layer 3），无法实际施测 | 可提及历史量表分数（identity 3.6），可提议复测但施测时诚实说明题目不在 L1 中。来访者坚持 -> 建议切换到全量版获取完整题库 |\n\n'
        '> **核心原则**：先用 L1 内联资源回应；仅在 L1 确实不足时诚实说明局限，不编造、不假装、不循环搜索不存在的章节。\n'
    )
    result = re.sub(pattern, replacement, content, flags=re.MULTILINE)
    if result == content:
        print("  [WARN] L1 references compression: no match")
    return result

def _compress_l1_golden_rules(content: str) -> str:
    content = _compress_l1_schema(content)
    content = _compress_l1_references(content)
    return content

# ---------------------------------------------------------------------------
# 触发索引生成
# ---------------------------------------------------------------------------

def generate_trigger_index() -> str:
    """从 LAYER_META 生成按需加载触发索引表。"""
    lines = []
    lines.append("## 按需加载模块索引")
    lines.append("")
    lines.append("> 以下模块不在当前基础 prompt 中。遇到对应触发条件时，使用 `read_file` 工具加载完整内容。")
    lines.append("> 加载后内容在当前会话中保持可用。同一文件单次会话只加载一次。")
    lines.append("")
    lines.append("| 优先级 | 触发条件 | 加载文件 | L1 Fallback |")
    lines.append("|--------|---------|---------|-------------|")

    # 按优先级排序：high → medium → low
    priority_order = {"high": 0, "medium": 1, "low": 2}
    sorted_meta = sorted(LAYER_META.items(), key=lambda x: priority_order.get(x[1]["load_priority"], 2))

    for rel_path, meta in sorted_meta:
        trigger = meta["trigger"]
        fallback = meta["fallback_l1"]
        # 缩写 fallback 以保持表格可读（截取第一句核心意思）
        fallback_short = fallback.split("。")[0] + "。" if "。" in fallback[:80] else fallback[:80] + "..."
        priority_label = {"high": "[HIGH]", "medium": "[MED]", "low": "[LOW]"}.get(meta["load_priority"], "[--]")
        lines.append(f"| {priority_label} | {trigger} | `src/{rel_path}` | {fallback_short} |")

    lines.append("")
    lines.append("### 加载操作指令")
    lines.append("")
    lines.append("当触发条件满足时，执行：")
    lines.append("```")
    lines.append('read_file("src/{模块路径}")')
    lines.append("```")
    lines.append("- 使用工作区根目录的相对路径（如 `src/context/toolkit_scales.md`）")
    lines.append("- 加载失败或文件不存在 → 使用上表中对应的 L1 Fallback 策略")
    lines.append("- **不要预加载**：仅在触发条件满足时加载")
    lines.append("- **加载后保持**：同一文件在单次会话中仅加载一次，后续轮次直接引用已加载内容")
    lines.append("")

    return "\n".join(lines)

# ---------------------------------------------------------------------------
# 编译
# ---------------------------------------------------------------------------

def compile_prompt(layers: list[str], title: str, is_l1: bool = False, is_base: bool = False) -> str:
    parts = []
    parts.append(f"<!-- TherapyMind v{VERSION} | {title} -->")
    parts.append(f"<!-- 编译时间: {datetime.now().isoformat(timespec='seconds')} -->")
    parts.append(f"<!-- 层: {', '.join(layers)} -->")
    parts.append("")
    parts.append(f"# TherapyMind v{VERSION} — System Prompt ({title})")
    parts.append("")

    # ---- Layer 1 ----
    parts.append("<!-- ===== Layer 1: Core ===== -->")
    parts.append("")
    for f in LAYER1:
        content = read_module(f)
        if is_l1 and f == "core/golden_rules.md":
            content = _compress_l1_golden_rules(content)
        parts.append(content)
        parts.append("")

    # ---- 按需加载索引（仅 base 模式） ----
    if is_base:
        parts.append("---")
        parts.append("")
        parts.append(generate_trigger_index())

    # ---- 全量版快速索引（仅 full 模式） ----
    if "l2" in layers and "l3" in layers:
        parts.append("")
        parts.append("---")
        parts.append("")
        parts.append("## 快速索引")
        parts.append("")
        parts.append("| 场景 | 跳至 |")
        parts.append("|------|------|")
        parts.append("| 自杀/自伤/危机 | 「安全系统」-> 危机协议 |")
        parts.append("| 丧失/创伤/崩溃/来访者拒绝分析 | 「安全系统」-> 急性情绪保护 |")
        parts.append("| 防御机制识别与应对 | 附录B「防御机制与阻抗应对」 |")
        parts.append("| 阻抗信号 | 附录B「防御机制与阻抗应对」 |")
        parts.append("| 流派选择与理论扫描 | 附录B「理论工具箱」 |")
        parts.append("| 中国文化特征呈现 | 附录B「中国文化适配」 |")
        parts.append("| 话题级自主性检测规则 | topic_autonomy 章节 |")
        parts.append("| 治疗阶段切换判定 | 附录B「自主性与治疗阶段」 |")
        parts.append("| E4/E5 可靠性规则 | 附录A「E4」「E5」 |")
        parts.append("| 苏格拉底提问模式 | 附录A「苏格拉底模式」 |")
        parts.append("| 评估报告结构 | 附录A「评估报告模式」 |")
        parts.append("")

    # ---- Layer 2 ----
    if "l2" in layers:
        parts.append("<!-- L2:Effort+Modes -->")
        parts.append("---")
        parts.append("")
        parts.append("## 附录 A：Effort 档位详细行为规范（E2-E5）")
        parts.append("")
        for f in LAYER2:
            content = read_module(f)
            parts.append(content)
            parts.append("")

    # ---- Layer 3 ----
    if "l3" in layers:
        parts.append("<!-- L3:Context -->")
        parts.append("---")
        parts.append("")
        parts.append("## 附录 B：话题级参考知识库")
        parts.append("")
        for f in LAYER3:
            content = read_module(f)
            parts.append(content)
            parts.append("")

    return "\n".join(parts)

# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def write_output(content: str, filename: str) -> str:
    os.makedirs(DIST_DIR, exist_ok=True)
    out_path = os.path.join(DIST_DIR, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path

def count_tokens(text: str) -> int:
    """估算 token 数。中文约 0.65 token/字，英文/代码约 0.3 token/字，其他约 0.5 token/字。"""
    cjk = 0
    ascii_chars = 0
    other = 0
    for ch in text:
        if '\u4e00' <= ch <= '\u9fff' or '\u3400' <= ch <= '\u4dbf':
            cjk += 1
        elif '\u3000' <= ch <= '\u303f':
            cjk += 1
        elif '\uff00' <= ch <= '\uffef':
            cjk += 1
        elif ord(ch) < 128:
            ascii_chars += 1
        else:
            other += 1
    return int(cjk * 0.65 + ascii_chars * 0.30 + other * 0.50)

# ---------------------------------------------------------------------------
# 验证
# ---------------------------------------------------------------------------

def _validate_modules() -> int:
    errors = 0
    all_files = LAYER1 + LAYER2 + LAYER3
    for f in all_files:
        full_path = os.path.join(SRC_DIR, f)
        if not os.path.exists(full_path):
            print(f"  [ERR] 文件缺失: {f}")
            errors += 1
            continue
        with open(full_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        if not content.strip().startswith("# "):
            print(f"  [WARN] 缺少一级标题: {f}")
        if len(content.strip()) < 10:
            print(f"  [WARN] 内容过短: {f} ({len(content)} 字符)")
    layer1_names = set(LAYER1)
    all_layer_names = set(LAYER1 + LAYER2 + LAYER3)
    if len(layer1_names) != len(LAYER1):
        print(f"  [ERR] LAYER1 存在重复条目")
        errors += 1
    if len(all_layer_names) != len(LAYER1) + len(LAYER2) + len(LAYER3):
        print(f"  [ERR] 跨层存在重复文件")
        errors += 1
    # 验证 LAYER_META 覆盖所有 L2/L3 模块
    for f in LAYER2 + LAYER3:
        if f not in LAYER_META:
            print(f"  [ERR] LAYER_META 缺少: {f}")
            errors += 1
    print(f"\n  验证完成: {len(all_files)} 个源文件, {errors} 个错误")
    return errors

# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "full"
    if target.startswith("--"):
        target = target.lstrip("-")

    # --validate
    if target in ("validate", "check"):
        print(f"TherapyMind Prompt Compiler v{VERSION}")
        print(f"Mode: --validate")
        print()
        errors = _validate_modules()
        sys.exit(0 if errors == 0 else 1)

    # 目标识别
    if target in ("l1", "layer1", "core"):
        target = "l1"
    elif target in ("base",):
        target = "base"
    elif target in ("full", "all"):
        target = "full"
    else:
        target = "full"

    # 编译参数
    if target == "l1":
        layers = ["l1"]
        title = "精简版（仅 Layer 1）"
        filename = "therapymind_l1.md"
        layers_desc = "Layer 1 (core x 7)"
        is_l1 = True
        is_base = False
    elif target == "base":
        layers = ["l1"]
        title = "基础版（L1 + 按需加载索引）"
        filename = "therapymind_base.md"
        layers_desc = "Layer 1 (7) + 触发索引"
        is_l1 = False
        is_base = True
    else:  # full
        layers = ["l1", "l2", "l3"]
        title = "全量版（Layer 1 + 2 + 3）"
        filename = "therapymind_full.md"
        layers_desc = "L1(7) + L2(6) + L3(5)"
        is_l1 = False
        is_base = False

    # 配置路径检测
    config_path = os.path.join(BASE_DIR, "configs", "opencode.json")
    if os.path.exists(config_path):
        import json as _json
        try:
            with open(config_path, "r", encoding="utf-8") as _f:
                _config = _json.load(_f)
            for _agent_name, _agent_cfg in _config.get("agents", {}).items():
                _spf = _agent_cfg.get("systemPromptFile", "")
                if _spf.startswith("./"):
                    _abs = os.path.normpath(os.path.join(BASE_DIR, _spf))
                    if not os.path.exists(os.path.dirname(_abs)):
                        print(f"  [WARN] opencode.json 中 {_agent_name} 路径不存在: {_spf}")
        except Exception:
            pass

    # 编译
    print(f"TherapyMind Prompt Compiler v{VERSION}")
    print(f"Target: {target}")
    print(f"Layers: {layers_desc}")
    print()
    prompt = compile_prompt(layers, title, is_l1=is_l1, is_base=is_base)
    out_path = write_output(prompt, filename)
    token_est = count_tokens(prompt)
    line_count = prompt.count("\n") + 1
    char_count = len(prompt)
    print(f"[OK] Compilation complete -> {out_path}")
    print(f"  文件大小: {char_count:,} 字符")
    print(f"  行数:     {line_count:,} 行")
    print(f"  预估 tokens: ~{token_est:,.0f}")
    print()

    # 各模块详情
    print("各模块详情:")
    for layer_name, layer_files in [("Layer 1 (Core)", LAYER1),
                                      ("Layer 2 (Effort+Modes)", LAYER2),
                                      ("Layer 3 (Context)", LAYER3)]:
        if layer_name.startswith("Layer 1") or (target == "full"):
            for f in layer_files:
                try:
                    content = read_module(f)
                    t = count_tokens(content)
                    print(f"  {f:45s} ~{t:5.0f} tokens")
                except FileNotFoundError:
                    print(f"  {f:45s} [缺失]")

    # 如果 base 模式，打印触发索引覆盖
    if target == "base":
        print()
        print(f"  触发索引覆盖: {len(LAYER_META)} 个按需加载模块")
        for prio in ["high", "medium", "low"]:
            count = sum(1 for m in LAYER_META.values() if m["load_priority"] == prio)
            label = {"high": "HIGH", "medium": "MED ", "low": "LOW "}[prio]
            print(f"    {label}: {count} 个")

    print()
    v34_path = os.path.join(BASE_DIR, "archive", "04_SystemPrompt_v3.md")
    if os.path.exists(v34_path) and target == "full":
        with open(v34_path, "r", encoding="utf-8") as f:
            v34 = f.read()
        v34_tokens = count_tokens(v34)
        delta = v34_tokens - token_est
        pct = (delta / v34_tokens) * 100
        direction = "节省" if delta > 0 else "增加"
        print(f"v3.4 单文件:        ~{v34_tokens:,.0f} tokens")
        print(f"v{VERSION} 全量编译:      ~{token_est:,.0f} tokens")
        print(f"Delta:             {direction} ~{abs(delta):,.0f} tokens ({abs(pct):.1f}%)")
        print()

    print("--- 部署提醒 ---")
    print("  opencode 需在项目根目录执行，否则 systemPromptFile 相对路径解析失败")
    print("  产物:")
    print(f"    dist/therapymind_full.md  — 全量版 (~30K tokens)")
    print(f"    dist/therapymind_base.md  — 基础版 (~12K tokens，按需加载)")
    print(f"    dist/therapymind_l1.md    — 精简版 (~11.5K tokens)")


if __name__ == "__main__":
    main()
