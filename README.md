# Student Sentiment Analysis

Exploratory analysis of Norwegian course feedback via English translations and
VADER. The script writes an Excel report, sentiment distribution and text-length
plots, and Norwegian word clouds.

## Quick start: fictional offline demo

Use Python 3.11 or 3.12. From a fresh clone:

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --demo
```

On Windows, use `.\.venv\Scripts\python.exe` instead of `.venv/bin/python`.
Dependency installation requires internet access. Running the demo requires no
API keys, model downloads, internet connection, or graphical desktop. It uses
three built-in fictional comments: one positive, one neutral, and one negative.

## Analyze a workbook locally

Create an `.xlsx` workbook with `original_text` (Norwegian comments) and
`english_text` (English translations prepared locally). Blank comment rows are
ignored. Use `--text-column` and `--english-column` for different headers.

```sh
.venv/bin/python main.py --input feedback.xlsx --output-dir feedback-report
```

The output folder contains `evaluations_with_sentiment.xlsx`,
`sentiment_distribution.png`, `text_lengths.png`, and a word cloud per
sentiment category when it has words remaining after filtering. The tool will
not overwrite existing reports. The Excel export contains the original and
translated comments; store and share it accordingly.

### Optional: online translation for non-sensitive text

The original workflow is available explicitly:

```sh
.venv/bin/python -m pip install -r requirements-online.txt
.venv/bin/python main.py --input non-sensitive-example.xlsx --translate-online --output-dir online-report
```

**This sends the original comment text to Google Translate.** Do not use this
mode with real student evaluations or other private or sensitive material. It
expects `original_text` and does not require `english_text`. Google Translate
availability is not guaranteed; the offline workflow does not depend on it.

## Interpreting results

VADER scores the **English translation**, not the Norwegian original. Translation
can change tone, and fixed thresholds can miss ambiguity, sarcasm and context.
Use results as prompts for human review, not for grading feedback authors or
evaluating staff performance. Word clouds show word frequency, not themes
validated by qualitative analysis.

## License

MIT License.

Created by Magnus H. Blystad.
