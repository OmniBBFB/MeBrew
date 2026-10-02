# Agent Work Reports

本项目把每轮有效协作记录为可审计的 Markdown 文件，并从这些记录生成日报、周报、日记或周记。

## 使用

- 默认行为由 [`AGENTS.md`](AGENTS.md) 开启。agent 在有效回复前调用 `.agent-reports/bin/record.py`，并在回复末尾给出三行 Recap。
- 领域问题配置在 [`.agent-reports/questions.md`](.agent-reports/questions.md)。
- 主动生成汇总时使用 [`skills/work-reports/SKILL.md`](skills/work-reports/SKILL.md)，或直接运行：

```bash
python3 .agent-reports/bin/report.py --period daily --style report
python3 .agent-reports/bin/report.py --period weekly --style journal --date 2026-09-28
```

## 展示

一条命令同时提供网页和 API，无需安装第三方依赖：

```bash
python3 serve.py
```

打开 `http://127.0.0.1:8080`，按 `Ctrl+C` 停止服务。可用 `--host` 和 `--port` 自定义监听地址与端口，例如 `python3 serve.py --port 9000`。

也可以前后端独立运行（分别在两个终端执行）：

```bash
python3 api/server.py
python3 -m http.server 8080 --directory web
```

独立运行时打开 `http://127.0.0.1:8080/?api=http://127.0.0.1:8765`。页面默认使用同一地址的 API；可用查询参数 `?api=http://host:port` 指向其他地址。

## 数据边界

`.agent-reports/entries/` 和 `.agent-reports/reports/` 是运行数据，默认不提交 Git。当前 schema 保留 `summary / done / why / domain answers`，为后续增加思维模式、行为模式与“已知知识”去重留出兼容空间。
