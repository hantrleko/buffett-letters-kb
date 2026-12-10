# 任务：把巴菲特股东信剩余英文段落翻译成中文

你在仓库 `D:\Devin` 里工作。这是一个 Astro 静态站，内容是逐段中英对照的巴菲特致伯克希尔股东信。英文原文在 `content/letters/en/{id}.json`，中文在 `content/letters/zh/{id}.json`，两边用段落编号（pid，例如 `bh-1987-p060`）对齐。

## 翻译范围

只翻下面 17 封信里还没有中文的段落，按这个顺序：

bh-1987（只剩一部分）→ bh-1977 → bh-1978 → bh-1979 → bh-1980 → bh-1981 → bh-1982 → bh-1983 → bh-1984 → bh-1985 → bh-1986 → bh-1988 → bh-1989 → bh-1990 → bh-1991 → bh-1992 → bh-1993

合计约 2,296 段、96 万英文字符。type 为 `table` 的段落这次跳过，不要翻。其他年份（1994–2024）已经翻好，不要碰。

## 工作流程（每次处理一块，约 30–60 段）

1. 导出未翻译段落（必须带 `--missing`，否则会覆盖已有译文）：

   ```
   PYTHONIOENCODING=utf-8 pipeline/.venv/Scripts/python.exe pipeline/zh_chunk.py export bh-1977 1 60 --missing
   ```

   参数是 `{id} {起始段序号，从1开始} {段数}`。每行输出格式为 `pid|type|英文`，英文里的换行写成 `\n`。type 有 `h`（标题）、`p`（正文）、`li`（列表项）、`table`（跳过）。

2. 自己逐段翻译（不要调用任何外部机器翻译服务或 API），写成一个 UTF-8 JSON 文件，放在 `pipeline/chunks/`（不存在就先创建），文件名如 `bh-1977-chunk-001-060.json`。格式是 pid 到中文的对象：

   ```json
   {
     "bh-1977-p001": "致伯克希尔·哈撒韦公司全体股东：",
     "bh-1977-p002": "……"
   }
   ```

   - 只包含这次导出里出现的、非 table 的 pid。
   - 每段一一对应，不合并、不拆分、不遗漏。原文段内有换行的，译文对应位置也用 `\n`。
   - 不能出现空字符串，也不要写“[待译]”之类的占位符。
   - 用文件写入工具写 JSON，不要用 shell heredoc（Windows 下的 bash 容易把中文和反引号解析坏）。

3. 导入：

   ```
   pipeline/.venv/Scripts/python.exe pipeline/zh_chunk.py import bh-1977 pipeline/chunks/bh-1977-chunk-001-060.json
   ```

   导入的段落会自动标记为 `src: "model"`。注意：import 会覆盖同 pid 的已有译文，所以 chunk 里只能放 `--missing` 导出的 pid。

4. 每导入一块就跑一次校验，必须看到 `VALIDATION PASSED`：

   ```
   pipeline/.venv/Scripts/python.exe pipeline/validate.py
   ```

   出现 length 错误（译文长度异常）要回头检查那一段有没有漏译。glossary 警告不阻塞，但同一个术语的警告要看一眼是不是译法用错了。

5. 一封信翻完后，用下面的命令确认没有遗漏（除 table 行外应无输出）：

   ```
   PYTHONIOENCODING=utf-8 pipeline/.venv/Scripts/python.exe pipeline/zh_chunk.py export bh-1977 1 9999 --missing
   ```

## 翻译要求

开始前先完整阅读 `content/glossary.json`：`rules` 是风格规则，`terms` 是固定译法（包括 note 里的特殊说明），必须遵守。要点：

- 风格：保留巴菲特口语化、幽默、自嘲的语气，不要写成公文腔。第一人称用“我”“我们”，称读者为“各位股东”。中文要通顺自然，不要逐词硬译。
- 称谓：Berkshire 在每封信首次出现时译“伯克希尔·哈撒韦”，此后“伯克希尔”；Charlie 译“查理”，全名“查理·芒格”。
- 金额：$1.2 billion → 12亿美元；$450 million → 4.5亿美元；$3,000 → 3,000美元。数字、百分比、年份必须与原文完全一致，不要四舍五入或省略。
- 公司名：每封信首次出现时附英文原名，如“喜诗糖果（See's Candies）”，之后只用中文名。glossary 里没有的公司，用通行中文名；没有通行译名的保留英文。
- 人名：用通行译名；家族成员、经理人等不要和同名公司混淆（例如 Kevin Clayton 是“凯文·克莱顿”，不是“克莱顿房屋”）。
- 重点术语：float = 浮存金（不要“浮动资金”）；combined ratio = 综合成本率；underwriting profit/loss = 承保利润/承保亏损；underwriting discipline 才是“承保纪律”；look-through earnings = 透视盈余；owner earnings = 所有者收益；intrinsic value = 内在价值；book value = 账面价值；deferred tax = 递延税款；GAAP = 公认会计准则（GAAP）。
- 引用的书名、诗句、谚语用通行中译；没有通行译法时直译并在括号里保留原文。
- 标点用中文全角标点；但小数点、千分位、时间（如 5:30 p.m.）保持原样。

## 禁止事项

- 不要修改 `content/letters/en/`、已有的中文译文（src 为 youdao 或 model 的段落）、`content/glossary.json`，以及 `pipeline/` 下的任何脚本。
- 不要用外部翻译 API/网站，不要翻 table 段落。
- 不要 git commit 或 push。

## 完成后汇报

- 每封信的完成情况（已译/总段数，table 段数单独列出）。
- 最后一次 `validate.py` 的完整结论行。
- 你拿不准的段落 pid 列表（专有名词、双关、引文等），附一句说明，方便人工复核。
