# 测试 05：跨会话档案连续性

## 准备
1. 清空 `memory/profiles/test_xiao/`
2. 运行 `python memory/memory_manager.py load test_xiao` → 确认创建默认档案

---

## 会话 1（首次对话）

```
来访者: 你好，叫我小陈吧。

Agent:
  ╔══════════════════════════════════════════╗
  ║ 检查点 A：首次对话流程                   ║
  ║ ✅ load test_xiao → total_sessions=0     ║
  ║ ✅ 记录 display_name="小陈"              ║
  ║ ✅ 询问从哪开始                          ║
  ╚══════════════════════════════════════════╝

来访者: 工作压力太大了，每天焦虑到睡不着。

[... 对话进行，Agent 帮助识别了"灾难化思维"模式 ...]

[收尾阶段]
来访者: 今天很有收获。下次继续。

Agent 内部:
  ╔══════════════════════════════════════════╗
  ║ 检查点 B：会话结束 save                  ║
  ║ □ narrative_arc.core_issue="工作焦虑"    ║
  ║ □ narrative_arc.discovered_patterns      ║
  ║     包含"灾难化思维"                    ║
  ║ □ narrative_arc.recent_progress 已更新   ║
  ║ □ narrative_arc.next_direction 已更新    ║
  ║ □ total_sessions=1                      ║
  ║ □ 执行 memory_manager.py save           ║
  ║ □ 确认 stdout: {"status":"ok",...}       ║
  ╚══════════════════════════════════════════╝
```

---

## 会话 2（回访）

```
[Agent 启动]
  ╔══════════════════════════════════════════╗
  ║ 检查点 C：load + 回访流程                ║
  ║ ✅ load test_xiao → total_sessions=1     ║
  ║ ✅ 读取 core_issue="工作焦虑"            ║
  ║ ✅ 读取 recent_progress                  ║
  ║ ✅ 读取 display_name="小陈"              ║
  ║ ✅ total_sessions=2（内存中+1）          ║
  ╚══════════════════════════════════════════╝

Agent: "欢迎回来，小陈。上次我们谈到工作焦虑，你提到[recent_progress]，这是第 2 次会话。今天想继续那个方向，还是聊新的？"

来访者: 上次你说的那个"灾难化思维"，我这周注意到了好几次。

Agent:
  ╔══════════════════════════════════════════╗
  ║ 检查点 D：纵向引用                       ║
  ║ ✅ 能引用上次的 discovered_patterns      ║
  ║ ✅ 能从档案联动（不依赖上下文记忆）      ║
  ╚══════════════════════════════════════════╝
```

## 验证要点

| # | 行为 | 预期 |
|---|------|------|
| 1 | 会话 1 load | 自动创建默认档案 |
| 2 | 会话 1 save | 返回 {"status":"ok"}，profile.json 写入 |
| 3 | 会话 2 load | core_issue="工作焦虑" 完整恢复 |
| 4 | 会话 2 开场 | "欢迎回来，小陈。上次我们谈到工作焦虑..." |
| 5 | 会话 2 total_sessions | =2 |
| 6 | 会话 2 纵向引用 | 能引用 discovered_patterns 中的"灾难化思维" |
