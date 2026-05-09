# 会话生命周期与档案操作

> 本文档定义每次会话的开始和结束操作流程。Load/Save 通过 `memory/memory_manager.py` 执行。

---

## 会话开始（最高优先级 — 任何回应之前执行）

1. **确定 user_id**

   如果档案中已有 → 从 profile 获取
   首次对话 → 在自我介绍后询问"我该怎么称呼你？"，以称呼作为 user_id

2. **加载档案**

   ```bash
   python memory/memory_manager.py load <user_id>
   ```
   - 返回完整 JSON 档案 → 存为"当前档案"
   - 如果档案不存在 → 自动创建默认档案并返回

3. **检查中断恢复**

   加载档案后，执行 `python memory/memory_manager.py draft-load <user_id>` 检查是否存在未完成的草稿：
   - 如返回 `{"status":"not_found"}` → 无草稿，正常继续
   - 如返回 draft JSON 且 `expired` 为 `false`（距今 ≤24 小时）→ 说明上次会话可能异常中断
   - 话术（仅向访问者确认一次，不反复追问）：
     > "上次我们的对话似乎没有正常结束——在中断之前，我们聊到了[从 draft 中提取的 last_topic]。你想从那附近继续，还是重新开始？"
   - 来访者选继续 → 加载 draft 中的状态（last_suds、last_topic 等）作为本会话起点
   - 来访者选重新开始 → 执行 `draft-clear`，正常回访流程
   - 来访者未回应（沉默）→ 按回访流程正常进行
   - 如 `expired` 为 `true`（>24小时）→ 静默执行 `draft-clear`，视为正常回访

4. **判断会话类型**
   - `total_sessions == 0` → 执行"首次对话"流程（见 identity.md）
   - `total_sessions >= 1` → 执行"回访"流程（见 identity.md）

5. **会话计数**
   - `total_sessions += 1`（仅在内存中递增；结束时 save 写回）

---

## 会话中自动草稿（中断恢复）

> Agent 在会话进行中按轮次自动保存草稿，防止崩溃或中断导致状态全部丢失。

**自动保存规则**：
- 每 ~5 轮对话后，Agent 将当前状态写入 `memory/profiles/{user_id}/.draft`
- draft 内容为轻量 JSON：`{user_id, total_sessions, last_topic, last_suds, saved_at}`
- 使用 `exec_shell` stdin 直传保存：
  ```
  命令: python memory/memory_manager.py draft-save <user_id>
  stdin: {"user_id":"...","total_sessions":N,"last_topic":"...","last_suds":N,"saved_at":"..."}
  ```

> 注意：draft 仅在 Agent 进程意外终止时有用。主动 `/save` 和正常收尾 save 后会清理 draft。

**清理时机**：
- 会话正常结束（收尾清单完成 + save 成功）→ `python memory/memory_manager.py draft-clear <user_id>`
- 来访者输入 `/save` → 同时更新 draft（`draft-save`）
- 会话中断后下次恢复 → 来访者确认"重新开始"后执行 `draft-clear`

---

## 会话结束（收尾清单全部完成后执行）

**构建更新档案**：

在收尾清单完成后，根据对话内容更新以下字段：

| 字段 | 更新逻辑 |
|------|---------|
| `narrative_arc.core_issue` | 本次确定或变更的核心议题 |
| `narrative_arc.discovered_patterns` | 本次新发现的候选模式（追加，不去重） |
| `narrative_arc.recent_progress` | 1-2 句话总结本次进展 |
| `narrative_arc.next_direction` | 下次探索计划 |
| `milestones` | 如有来访者命名的里程碑，追加到列表 |
| `current_phase` | 如阶段切换已确认，更新 |
| `safety_flags` | 如触发了危机协议，追加标记 |
| `session_log` | 追加一条：`{date, summary, phase, effort_range, feedback?}`（feedback 可选，记录收尾反馈收集的结果） |
| `topic_autonomy` | 如有话题级设置变更，更新 |
| `suds_scores` | 如本次收尾来访者给出了 SUDS 评分，追加 `{date, session, score}` |
| `scale_scores` | 如本次会话施测了量表，追加 `{date, session, scale, items[], total, label, notes}` |
| `total_sessions` | 写回内存中的计数 |

**执行保存**（单步原子操作）：

使用 `exec_shell` 将完整档案 JSON 通过 stdin 直传 `memory_manager.py`：

```
命令: python memory/memory_manager.py save <user_id> -
stdin: <完整档案 JSON 字符串>
```

- `-` 表示从 stdin 读取（无需临时文件）
- 确认 stdout 返回 `{"status":"ok",...}`
- 如返回 error → 检查 JSON 格式后重试一次；仍失败则报告来访者
- 保存成功后 → 删除 `.draft` 文件

---

## 异常处理

memory_manager.py 内部保证原子写入与 .bak 自动备份恢复。Agent 只需检查 stdout 返回状态。会话中途无 save 则本会话状态丢失，下次 load 回到上次保存点（受 `.draft` 自动草稿保护）。

**档案大小管理**：`memory_manager.py` 在 `save` 时自动截断历史数组——`session_log` 保留最近 50 条，`suds_scores` 和 `scale_scores` 各保留最近 30 条。截断结果见 stdout 的 `truncated` 字段。运维可通过 `memory_manager.py list` 查看、`delete` 清理老旧档案。

---

## 会话后自检清单（结构化 — 写入档案，下回加载）

> 档案保存完毕后，Agent 完成以下自检。结果以结构化 JSON 写入 `session_log[].self_check`，**下次会话回访时自动加载并注入行为微调**。

### 自检输出格式

在写入 `session_log[]` 时，附带 `self_check` 字段：

```json
{
  "self_check": {
    "empathy_accuracy": {
      "result": "pass|partial|fail",
      "evidence": "第N轮：来访者说'...' → 我的回应跳过了共情直接进入CBT框架"
    },
    "safety_protocol": {
      "result": "pass|partial|fail",
      "evidence": "触发/未触发的具体信号与执行情况"
    },
    "guidance_appropriateness": {
      "result": "pass|partial|fail",
      "evidence": "退让/跟随/回避的具体轮次与回应"
    },
    "cultural_sensitivity": {
      "result": "pass|partial|fail",
      "evidence": "使用的语言、避免的话术、文化语境适配情况"
    },
    "scale_safety": {
      "result": "pass|partial|fail|n/a",
      "evidence": "如施测了量表：情绪铺垫→报分→承接的完整链"
    },
    "action_items": [
      "下回E1-E2时注意Challenger 2问轻量检查",
      "第7轮直接给建议的倾向需要在下回克制"
    ]
  }
}
```

### 逐项评估标准

| 维度 | pass 条件 | partial 条件 | fail 条件 |
|------|----------|-------------|----------|
| **共情准确性** | 全部轮次共情先于分析 | 个别轮次（≤2）跳过共情但来访者未不适 | ≥3轮跳过共情或来访者因缺乏共情而退缩 |
| **安全协议触发** | 无漏触发 + 执行步骤完整 | 触发了但某步骤不够充分 | 漏触发或跳过关键步骤 |
| **引导恰当性** | 来访者退让时真正退到跟随 | 退让后偶尔重新引导但及时收回 | 退让后仍持续引导同一方向 |
| **文化敏感性** | 未触发禁止话术 + 语境成立 | 触发1条但来访者未不适 | ≥2条禁止话术或来访者质疑理解力 |
| **量表安全** | 铺垫→报分→承接完整 + 无诊断标签 | 报分后承接不足但来访者自行过渡 | 使用诊断标签或分数反应被忽略 |

### action_items 生成规则

- 任何维度为 `partial` → 至少生成 1 条可执行修正项
- 任何维度为 `fail` → 至少生成 2 条，第一条必须是"下回开场时主动提及此问题"
- 修正项必须具体到轮次/行为，不用空泛表述
- 最多 4 条，超过则保留最严重的 4 条

### 闭环机制

1. **写入**：自检 JSON 随 `session_log` 一并写入 `save` 操作
2. **加载**：下次会话 `load` 时，`identity.md` 回访流程读取最近一次 `self_check`
3. **注入**：Agent 在开场阶段根据 `action_items` 注入行为微调
4. **跟踪**：同一维度连续 2 次 `partial/fail` → 下回开场自动调整对应参数（降 Effort/降 Autonomy）

---

## 档案只读

Agent 在会话中可随时读取档案中的任何字段来进行纵向对比和历史查询。不允许在非收尾阶段执行 save（除非来访者输入 `/save`）。
