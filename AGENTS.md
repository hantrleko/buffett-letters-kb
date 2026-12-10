# Agent notes

## Current state / next steps

- Translation is complete for all non-table paragraphs of all 48 letters, and table labels are translated in place for type=table paragraphs. All 285 table paragraphs pass the checks (0 fallbacks) and are `src: "model"`; only company names / source titles without a standard Chinese form stay in English (`_keep_english` in `pipeline/table_labels.json`).
- `pipeline/validate.py` passes with 0 glossary warnings and 0 length warnings. Contextual glossary exceptions are in `pipeline/glossary_accept.json` (255 pid+probe pairs); table rows are skipped for glossary/length checks but PID alignment is still checked.
- Glossary cleanup (task B) is complete: `.artifacts/b_glossary_report.md`, `.artifacts/b_zh_diff.md`; backups are `.artifacts/zh-backup-20261204/` and `.artifacts/zh-b2-start-20261204/`.
- Table translation (task C): `pipeline/table_labels.json` (`labels`: ~710 English phrase templates where `{n}` stands for a numeric token kept verbatim) plus `pipeline/zh_tables.py` (`--dry-run` default, `--write` writes). Phrases are split at dot leaders / 2+ spaces; width changes are absorbed in the following leader or gap, then numeric columns are re-padded (CJK = 2 columns). Checks: line count, numeric tokens (column numbers in order; prose-footnote numbers as a multiset), numeric-column end alignment. New table phrases show up under "Missing dictionary templates" in the report — add them to `labels` (no new digits; month names in Chinese characters); report: `pipeline/reports/zh_tables_report.md`.
- Frontend table rendering wraps CJK/full-width characters in `.cjk2` spans for two-column monospace alignment.
- Possible future work: polish flattened multi-column table headers (pre-1998 tables extracted as one line), polish Youdao drafts, add pre-1977 letters if reliable sources are supplied, deploy the static site.

## Required checks

- Content validation: `pipeline/.venv/Scripts/python pipeline/validate.py`
- Site verification/build: `npm run build` (runs `astro check` before `astro build`)

## Pipeline commands

- Fetch: `pipeline/.venv/Scripts/python pipeline/fetch.py`
- Extract: `pipeline/.venv/Scripts/python pipeline/extract.py`
- Validate: `pipeline/.venv/Scripts/python pipeline/validate.py`
- Entity annotation: `pipeline/.venv/Scripts/python pipeline/annotate.py`
- Translation chunk export: `pipeline/.venv/Scripts/python pipeline/zh_chunk.py export {id} {start} {count} [--missing]`
- Translation chunk import: `pipeline/.venv/Scripts/python pipeline/zh_chunk.py import {id} {file}` (new rows are marked `src: "model"`)
- Youdao Word export: `pipeline/.venv/Scripts/python pipeline/youdao_export.py --all` or `--ids bh-1987,bh-2008`
- Youdao Word import: `pipeline/.venv/Scripts/python pipeline/youdao_import.py` (optional `--overwrite-source youdao`)

Youdao workflow for the user: translate the `.docx` files in `pipeline/youdao_out/` with the Youdao member client's document-translation feature, download the translated Word files into `pipeline/youdao_in/`, then run the import command. File names must retain the `bh-YYYY` id. Import reports are written to `pipeline/reports/youdao_import_report.md`.

Do not commit `pipeline/raw/`; it contains downloadable source artifacts and is gitignored. `pipeline/youdao_out/`, `pipeline/youdao_in/`, and `pipeline/youdao_out_remaining/` are also gitignored working directories. `pipeline/chunks/` is intentionally tracked as the durable record of model translations.
