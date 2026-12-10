# 巴菲特股东信中英对照知识库

一个以 Astro 构建的静态知识库，收录伯克希尔·哈撒韦 1977–2024 年全部 48 封股东信，并提供逐段中英对照阅读。全部 8,947 个段落均有中文：8,662 个正文段落，以及 285 个 `type=table` 表格段落（表格标签原位翻译，数字与列对齐保持不变）。1994–2024 年（1996 年除外）的非表格段落主要来自有道文档翻译初稿（`src: "youdao"`），1977–1993 年及 1996 年主要来自逐段模型翻译（`src: "model"`）。

已实现的主要功能包括：中英/英文/并排阅读、段落锚点、实体标注、业绩表、时间轴、知识图谱、全文搜索、高亮与笔记、阅读路径、闪卡复习、本地数据导入导出，以及移动端的响应式导航和阅读工具栏。

## 在新电脑上继续

本环境记录版本：

```text
Node.js v24.15.0
npm 11.12.1
Python 3.14.4
```

建议使用 Node.js 24 和 Python 3.12+。安装依赖：

```bash
npm ci
python -m venv pipeline/.venv
pipeline/.venv/Scripts/python -m pip install -r pipeline/requirements.txt
```

Linux/macOS 上激活或使用 venv 时，把第二条命令中的 Python 路径替换为 `pipeline/.venv/bin/python`。

启动开发服务器：

```bash
npm run dev
```

默认访问：

```text
http://localhost:4321
```

内容校验：

```bash
pipeline/.venv/Scripts/python pipeline/validate.py
```

完整构建：

```bash
npm run build
```

构建会先预计算知识图谱布局，再执行 `astro check`、`astro build` 和 Pagefind 索引。也可以用 `npm run preview` 预览构建产物。

以下目录都可以重新生成，迁移项目时不必复制：

```text
node_modules/
pipeline/.venv/
dist/
.astro/
__pycache__/
```

`pipeline/requirements.txt` 已固定管线直接依赖：

```text
requests==2.32.5
beautifulsoup4==4.14.3
pdfplumber==0.11.9
python-docx==1.2.0
```

## 内容管线

首次安装：

```bash
python -m venv pipeline/.venv
pipeline/.venv/Scripts/python -m pip install -r pipeline/requirements.txt
```

下载原始股东信（幂等，已存在文件会跳过）：

```bash
pipeline/.venv/Scripts/python pipeline/fetch.py
```

抽取为对齐 JSON：

```bash
pipeline/.venv/Scripts/python pipeline/extract.py
```

校验英文 schema、pid 连续性以及中英文 pid 对齐：

```bash
pipeline/.venv/Scripts/python pipeline/validate.py
```

翻译分片工具：

```bash
pipeline/.venv/Scripts/python pipeline/zh_chunk.py export bh-1987 1 25
pipeline/.venv/Scripts/python pipeline/zh_chunk.py export bh-1996 1 25 --missing
pipeline/.venv/Scripts/python pipeline/zh_chunk.py import bh-1987 path/to/chunk.json
```

`export` 输出 `pid|type|text`；加 `--missing` 时跳过已有译文。`import` 读取 `{ "pid": "中文译文" }` 形式的 JSON，合并到对应 zh 文件，并把新导入段落标记为 `src: "model"`；已有段落的其他元数据会保留。已完成的模型翻译分片保存在 `pipeline/chunks/`。历史翻译提示词保存在 `pipeline/prompts/`。

### 有道文档翻译流程

安装依赖后，先导出尚未翻译的段落到 Word 文件：

```bash
pipeline/.venv/Scripts/python pipeline/youdao_export.py --all
# 或只导出指定信件
pipeline/.venv/Scripts/python pipeline/youdao_export.py --ids bh-1987,bh-2008
```

导出的 `.docx` 和对应 `.manifest.json` 位于 `pipeline/youdao_out/`。导出只包含 `h`、`p`、`li` 段落，table 和 zh 文件中已有译文的 pid 会跳过。`--skip-complete` 默认开启；如需强制重新导出完整信件，使用 `--no-skip-complete`。

用户的手动操作步骤：

1. 打开有道会员客户端的“文档翻译”。
2. 逐个上传 `pipeline/youdao_out/` 中需要翻译的 `.docx`。
3. 翻译完成后下载 Word 文件。
4. 把下载的文件放入 `pipeline/youdao_in/`。文件名可以是有道改写后的名字，只要其中仍包含 `bh-YYYY` 编号，例如 `bh-1987_译文.docx`、`bh-1987(中文).docx` 或 `bh-1987-zh.docx`。

然后导回：

```bash
pipeline/.venv/Scripts/python pipeline/youdao_import.py
```

导回时会按 manifest 校验英文原文哈希，避免英文内容在导出后被改动；只写入原本缺失的 pid，不会覆盖已有译文。若需要重新导入并覆盖旧的机器翻译，可运行：

```bash
pipeline/.venv/Scripts/python pipeline/youdao_import.py --overwrite-source youdao
```

这个参数也只允许覆盖 `src` 为 `youdao` 的段落，`model` 和 `human` 译文不会被覆盖。导回报告写入 `pipeline/reports/youdao_import_report.md`；术语修正规则在 `pipeline/zh_fixes.json` 中维护。规则默认按字面文本替换，可选 `"regex": true` 将 `from` 作为正则表达式，`when_en` 用于要求英文原段命中指定正则。

实体索引（概念、公司、人物）：

```bash
pipeline/.venv/Scripts/python pipeline/annotate.py
```

`annotate.py` 读取 `content/glossary.json`、`pipeline/annotate_rules.json` 和 `content/entities/summaries.json`，生成 `content/entities/` 下的实体索引和段落反查索引。抽取报告位于 `pipeline/reports/extract_report.md`；生成的英文内容位于 `content/letters/en/`，中文译文位于 `content/letters/zh/`。

## 站点结构

- `/buffett/letters/`：信件总览。
- `/buffett/letters/bh-YYYY/`：中英对照阅读器。
- `/buffett/performance/`：伯克希尔与标普500年度业绩对比。
- `/buffett/timeline/`：公司提及时间轴。
- `/buffett/graph/`：实体知识图谱。
- `/search/`：全文搜索。
- `/notes/`：本地高亮、笔记、收藏和导入导出。
- `/paths/`：主题阅读路径。
- `/cards/`：概念闪卡复习。


## Translation pipeline status

All 48 letters have Chinese non-table translations. Table labels are maintained in `pipeline/table_labels.json` and applied with `pipeline/.venv/Scripts/python pipeline/zh_tables.py --write` (dry run by default). Validate with `pipeline/.venv/Scripts/python pipeline/validate.py`; current status is 0 glossary warnings and 0 length warnings. See `pipeline/reports/zh_tables_report.md` for table checks (currently 0 failures) and any missing dictionary templates.
