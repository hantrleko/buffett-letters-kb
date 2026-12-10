# 任务：继续翻译巴菲特股东信剩余段落（续）

你在仓库 `D:\Devin` 里工作。先完整阅读 `pipeline/TRANSLATE_PROMPT.md`：其中的工作流程、翻译要求、禁止事项全部继续有效。下面只写当前进度和本轮新增要求。

## 当前进度（2026-12-04 核对）

- 已完成正文（只剩 table 段，不用管）：bh-1977、bh-1978、bh-1979、bh-1980、bh-1981、bh-1987。不要重新翻译或修改这些信。
- bh-1982：已翻到 p105，还差 p106 之后的 18 段正文。
- 尚未开始：bh-1983、bh-1984、bh-1985、bh-1986、bh-1988、bh-1989、bh-1990、bh-1991、bh-1992、bh-1993，约 1,650 段。
- 1994–2024 已有译文，不要碰。

## 本轮要做的事（按顺序）

1. 补完 bh-1982：
   ```
   PYTHONIOENCODING=utf-8 pipeline/.venv/Scripts/python.exe pipeline/zh_chunk.py export bh-1982 106 30 --missing
   ```
2. 依次翻 bh-1983 → bh-1984 → bh-1985 → bh-1986 → bh-1988 → bh-1989 → bh-1990 → bh-1991 → bh-1992 → bh-1993。每封信从第 1 段开始，用 `--missing` 导出。
3. 每块建议 20–40 段（不要 5 段一块，太慢）。chunk 文件继续放在 `pipeline/chunks/`，命名 `bh-YYYY-chunk-起-止.json`，用文件写入工具写，不要用 shell heredoc。
4. 每导入一块跑一次 `pipeline/.venv/Scripts/python.exe pipeline/validate.py`，必须 `VALIDATION PASSED` 且 0 length 错误。
5. 每封信结束后用 `export bh-YYYY 1 9999 --missing` 确认只剩 table 行，再进入下一封。
6. 中途被打断时，下次从 `--missing` 导出的第一段继续即可，不需要任何额外记录。

## 根据上一轮抽查新增的要求

上一轮译文准确性很好，请保持。需要改进两点：

1. **小公司名不要整串留英文。** 没有通行中文名的公司，首次出现时意译成中文并在括号里附英文原名，之后只用中文名。例如：
   - Cornhusker Casualty Company → 康赫斯克意外险公司（Cornhusker Casualty Company）（专名音译，通名意译）
   - Kansas Fire and Casualty Company → 堪萨斯火灾与意外险公司（Kansas Fire and Casualty Company）
   - Illinois National Bank → 伊利诺伊国民银行（Illinois National Bank）
   - 同一封信里同一家公司必须用同一个中文名。glossary 里已有的公司照 glossary。
   - 人名同理：首次出现用通行音译，如“菲尔·利舍（Phil Liesche）”，之后只用中文。
2. **句子要像中文母语写作者写的。** 先理解整句意思再用中文重组语序，避免英文句式直搬。反例与改法：
   - “本年报由多样读者阅读” → “读这份年报的人形形色色”
   - “增长百分比为40%” → “增幅为40%”
   - 长句中的插入成分（括号说明、which 从句）拆成短句或前置，不要用一串“的”。
   - 巴菲特的幽默、自嘲、反讽要译出味道，不要中性化。

## 禁止事项（重申）

- 不修改 `content/letters/en/`、`content/glossary.json`、`pipeline/` 下脚本，不改已有译文（src 为 youdao 或 model 的段落）。
- 不用外部翻译 API/网站，不翻 table 段。
- 不 git commit / push。

## 完成后汇报

- 每封信：已译/总段数，table 段数。
- 最后一次 `validate.py` 的结论行。
- 拿不准的段落 pid 列表（专有名词、双关、引文、会计术语），每条一句说明。
- 本轮新出现、glossary 里没有的公司/人名及你采用的中文译名清单（方便统一）。
