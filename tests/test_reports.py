"""CLI checks using only synthetic feedback."""

import subprocess
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook

ENTRY = Path(__file__).resolve().parents[1] / "main.py"


def run(*args):
    return subprocess.run([sys.executable, str(ENTRY), *map(str, args)], capture_output=True, text=True, timeout=30)


def test_fictional_demo(tmp_path):
    report = tmp_path / "demo"
    result = run("--demo", "--output-dir", report)
    assert result.returncode == 0, result.stderr
    assert {f.name for f in report.iterdir()} == {
        "evaluations_with_sentiment.xlsx", "positive.png", "neutral.png",
        "negative.png", "sentiment_distribution.png", "text_lengths.png",
    }
    with (report / "evaluations_with_sentiment.xlsx").open("rb") as raw:
        workbook = load_workbook(raw, read_only=True)
        result_rows = list(workbook.active.values)
        workbook.close()
    assert [row[2] for row in result_rows] == ["sentiment", "Positive", "Neutral", "Negative"]
    assert run("--demo", "--output-dir", report).returncode == 2


def test_local_workbook_handles_stop_words_blank_rows_and_text_cells(tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Original", "Translation"])
    sheet.append(["og", "The course meets twice."])
    sheet.append(["", "No comment."])
    sheet.append(["=fiktiv", "Excellent, helpful example!"])
    sheet["A4"].data_type = "s"
    file = tmp_path / "input.xlsx"
    workbook.save(file)
    report = tmp_path / "report"
    result = run("--input", file, "--text-column", "Original", "--english-column", "Translation", "--output-dir", report)
    assert result.returncode == 0, result.stderr
    assert not (report / "neutral.png").exists()
    out = load_workbook(report / "evaluations_with_sentiment.xlsx")
    assert out.active.max_row == 3
    assert out.active["A3"].value == "=fiktiv"
    assert out.active["A3"].data_type == "s"
    out.close()
