# MeBrew

把日常对话与决策，酿成自己的长期积累。仓库包含默认记录的 `$mebrew` 和按需生成回顾的 `$brew-reports`；`decision-log` 保留原名。

记录本轮回答与长期议题的起因、推进和解决事实，用于可信日报、周报、日记与周记。目标见 [INTENT.md](INTENT.md)，首版规则见 [SPEC.md](SPEC.md)。知识库不在首版范围。

## 使用

需要 Python 3.10+，无需第三方依赖。在本仓库运行命令。

有效交互默认通过 MeBrew skill 记录，不要求回复末尾固定 Recap。记录入口是 [mebrew skill](skills/mebrew/SKILL.md)，底层命令为 `python3 -m mebrew record --input <JSON文件> --cwd <交互所在目录>`。Python 包、技能运行器和安装副本统一使用 `mebrew`；JSON schema 和 API 协议保持不变。

安装或更新本地 Codex 技能：`python3 scripts/install-skills.py`。旧技能与配置会归档到 `~/.codex/skill-backups/`；安装器将 `bbsd`、`work-reports` 的旧技能目录和配置替换为 `mebrew`、`brew-reports`，保留其他技能（包括 `decision-log`）。新版携带独立运行代码，可从任意目录使用。`python3 scripts/install-skills.py --enable-default` 在用户级 AGENTS.md 启用默认记录；普通安装保留既有启用状态并更新默认指令中的名称。`$brew-reports` 仍按需生成报告。修改运行代码后需重新安装以更新技能中的副本。

新用户的数据默认保存在 `~/.mebrew/`。已有 `~/.bbsd/` 且尚无 `~/.mebrew/` 时，继续使用原库，历史记录和配置无需搬移。`MEBREW_HOME` 可显式指定目录，并兼容旧的 `BBSD_HOME`（新变量优先）。以下配置与报告路径均相对于实际选用的库。格式、patch/link 与区域配置见 [record-format.md](skills/mebrew/record-format.md)。历史只追加；原文的反向链接在读取时计算，无需改写旧记录。LLM 判断议题关联，不分配稳定议题 ID。

```bash
python3 -m mebrew search --query '区域'
python3 -m mebrew inspect entries/2026-10-19/120000-000000.json
python3 -m mebrew report --period daily --style report
python3 -m mebrew report --period weekly --style journal --region 工作
```

报告是记录的确定性函数，应用所有已知修正后按原记录日期筛选。默认输出标准输出，`--output <路径>` 保存派生报告；保存到实际用户库 `reports/` 下的 Markdown 可通过网页查看。旧 agent-reports 数据、脚本与配置已清理，不再提供旧归档入口。schema 1 数据即使重新出现也不参与新记录检索或报告。

## 决策记录

决策记录随有效交互默认开启：在同一条记录的 `decisions` 中保留重要选择、当时理由、证据和实际结果，细则见 [decision-recording.md](skills/mebrew/decision-recording.md)。普通解释可为空；建议待用户选择时标记待定。暂停全部记录同时暂停决策，也可单独暂停决策。当前仅记录、检索和展示，不做复盘评分或思维模式推断。既有 schema 2 无该字段时按空列表读取，无需迁移；纠错仍追加 patch。安装更新后，技能携带该规则和代码。

## 区域配置

在实际用户库的 `config.json` 配置目录（配置可手动维护，首版不提供设置界面）：

```json
{"regions":{"工作":["~/bigai"],"个人":["~/app"]}}
```

按议题起始目录打标签，最长匹配优先，未配置为“未分类”。恢复与追问继承所关联前序的起点标签。

## 只读展示

```bash
python3 serve.py
```

打开 http://127.0.0.1:8080 。也可单独运行 `python3 api/server.py`，前端使用 `?api=http://127.0.0.1:8765` 指定 API。serve 不支持记录增删。

## 验证

```bash
python3 -m unittest discover -s tests -v
```
