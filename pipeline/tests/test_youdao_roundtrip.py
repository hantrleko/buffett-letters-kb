from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document

PIPELINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PIPELINE))
import youdao_import

EXPORT = PIPELINE / "youdao_export.py"
IMPORT = PIPELINE / "youdao_import.py"


def run_cmd(args: list[str], expect: int = 0) -> subprocess.CompletedProcess:
    result = subprocess.run(args, text=True, capture_output=True)
    assert result.returncode == expect, f"command failed ({result.returncode}): {args}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    return result


def marker_variants(number: int, index: int) -> str:
    digits = f"{number:03d}"
    variants = [
        f"[#{digits}]",
        f"［＃{digits}］",
        f"[# {digits}]",
        f"【#{digits}】",
        f"[{digits}]",
    ]
    return variants[index % len(variants)]


def test_name_and_duplication_rules() -> None:
    fixes = youdao_import.load_fixes()
    person_text, _ = youdao_import.apply_fixes("我建议直接致电凯文·克莱顿。", "I spoke with Kevin Clayton at Clayton Homes.", fixes)
    assert "凯文·克莱顿房屋" not in person_text
    company_text, _ = youdao_import.apply_fixes("克莱顿表现优于竞争对手。", "Clayton behaved better than its competitors.", fixes)
    assert "克莱顿房屋" in company_text
    deduped, count = youdao_import.dedupe_company_names("喜诗糖果糖果和中美能源能源，以及内布拉斯加家具店家具。")
    assert deduped == "喜诗糖果和中美能源，以及内布拉斯加家具店。"
    assert count == 3


def main() -> None:
    test_name_and_duplication_rules()
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        out_dir = tmpdir / "out"
        in_dir = tmpdir / "in"
        zh_dir = tmpdir / "zh"
        zh_dir2 = tmpdir / "zh2"
        in_dir.mkdir()

        export_result = run_cmd([
            sys.executable,
            str(EXPORT),
            "--ids",
            "bh-1977",
            "--out",
            str(out_dir),
            "--zh-dir",
            str(zh_dir),
        ])
        assert "bh-1977:" in export_result.stdout
        exported_docx = out_dir / "bh-1977.docx"
        manifest_file = out_dir / "bh-1977.manifest.json"
        assert exported_docx.exists()
        assert manifest_file.exists()

        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        manifest_pids = [x["pid"] for x in manifest["paragraphs"]]
        source_doc = Document(exported_docx)
        assert len(source_doc.paragraphs) == len(manifest_pids)

        fake = Document()
        unmarked_text = "没有标记的补充文字"
        for index, para in enumerate(source_doc.paragraphs):
            marker_match = re.search(r"[#＃]\s*(\d+)", para.text)
            assert marker_match, para.text
            number = int(marker_match.group(1))
            marker = marker_variants(number, index)
            fake.add_paragraph(f"{marker} 译文{index + 1}, 金额: 100.5 美元 and 1,000 美元, 时间: 5:30 p.m.")
            if index == 1:
                fake.add_paragraph(unmarked_text)
        fake_file = in_dir / "bh-1977_译文.docx"
        fake.save(fake_file)

        first_pid = manifest_pids[0]
        zh_dir.mkdir()
        (zh_dir / "bh-1977.json").write_text(json.dumps({
            "id": "bh-1977",
            "title": "1977年致伯克希尔股东信",
            "paragraphs": [{"pid": first_pid, "text": "既有译文", "src": "model"}],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        report = tmpdir / "report.md"
        run_cmd([
            sys.executable,
            str(IMPORT),
            "--in",
            str(in_dir),
            "--out",
            str(out_dir),
            "--zh-dir",
            str(zh_dir),
            "--report",
            str(report),
        ])
        zh = json.loads((zh_dir / "bh-1977.json").read_text(encoding="utf-8"))
        rows = {x["pid"]: x for x in zh["paragraphs"]}
        assert set(manifest_pids).issubset(rows)
        assert rows[first_pid]["text"] == "既有译文"
        assert rows[first_pid]["src"] == "model"

        second_pid = manifest_pids[1]
        assert unmarked_text in rows[second_pid]["text"]
        for pid in manifest_pids[1:]:
            assert rows[pid]["src"] == "youdao"
            assert "#" not in rows[pid]["text"][:10]
            assert "＃" not in rows[pid]["text"][:10]
            assert not rows[pid]["text"].startswith(("[", "［", "【"))
        assert "100.5美元" in rows[second_pid]["text"]
        assert "1,000美元" in rows[second_pid]["text"]
        assert "5:30 p.m." in rows[second_pid]["text"]
        assert "，" in rows[second_pid]["text"]
        report_text = report.read_text(encoding="utf-8")
        assert "缺失 pid：0" in report_text
        assert "无标记合并段：1" in report_text

        rows[second_pid]["text"] = "旧机翻"
        (zh_dir / "bh-1977.json").write_text(json.dumps(zh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        base_import_cmd = [
            sys.executable,
            str(IMPORT),
            "--in",
            str(in_dir),
            "--out",
            str(out_dir),
            "--zh-dir",
            str(zh_dir),
            "--report",
            str(report),
        ]
        run_cmd(base_import_cmd)
        zh_again = json.loads((zh_dir / "bh-1977.json").read_text(encoding="utf-8"))
        row_again = {x["pid"]: x for x in zh_again["paragraphs"]}[second_pid]
        assert row_again["text"] == "旧机翻"
        run_cmd([*base_import_cmd, "--overwrite-source", "youdao"])
        zh_overwritten = json.loads((zh_dir / "bh-1977.json").read_text(encoding="utf-8"))
        row_overwritten = {x["pid"]: x for x in zh_overwritten["paragraphs"]}[second_pid]
        assert row_overwritten["text"].startswith("译文2")
        assert row_overwritten["src"] == "youdao"

        positional_in = tmpdir / "in_positional"
        positional_in.mkdir()
        positional_doc = Document()
        for index, para in enumerate(source_doc.paragraphs):
            marker_match = re.search(r"[#＃]\s*(\d+)", para.text)
            number = int(marker_match.group(1))
            if index % 4 == 1:
                positional_doc.add_paragraph(f"位置译文{index + 1}")
            else:
                positional_doc.add_paragraph(f"{marker_variants(number, index)} 位置译文{index + 1}")
        positional_doc.save(positional_in / "bh-1977-zh.docx")
        zh_positional = tmpdir / "zh_positional"
        positional_report = tmpdir / "report_positional.md"
        run_cmd([
            sys.executable,
            str(IMPORT),
            "--in",
            str(positional_in),
            "--out",
            str(out_dir),
            "--zh-dir",
            str(zh_positional),
            "--report",
            str(positional_report),
        ])
        zh_pos = json.loads((zh_positional / "bh-1977.json").read_text(encoding="utf-8"))
        rows_pos = {x["pid"]: x for x in zh_pos["paragraphs"]}
        assert set(manifest_pids).issubset(rows_pos)
        assert rows_pos[manifest_pids[1]]["text"].startswith("位置译文2")
        positional_report_text = positional_report.read_text(encoding="utf-8")
        assert "对齐方式：positional" in positional_report_text
        assert "无标记合并段：0" in positional_report_text
        assert "缺失 pid：0" in positional_report_text

        broken_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        broken_manifest["paragraphs"][0]["sha1"] = "0" * 40
        broken_file = out_dir / "bh-1977.manifest.json"
        original_manifest = manifest_file.read_text(encoding="utf-8")
        broken_file.write_text(json.dumps(broken_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rejected = run_cmd([
            sys.executable,
            str(IMPORT),
            "--in",
            str(in_dir),
            "--out",
            str(out_dir),
            "--zh-dir",
            str(zh_dir2),
            "--report",
            str(tmpdir / "report2.md"),
        ], expect=1)
        assert "英文原文哈希已变化" in rejected.stderr
        assert not (zh_dir2 / "bh-1977.json").exists()
        broken_file.write_text(original_manifest, encoding="utf-8")

    print("youdao roundtrip tests passed")


if __name__ == "__main__":
    main()
