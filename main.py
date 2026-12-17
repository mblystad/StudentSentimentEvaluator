"""Analyze Norwegian course-feedback text through English VADER sentiment."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from wordcloud import WordCloud

CATEGORIES = ("Positive", "Neutral", "Negative")
COLORS = ("#2a9d8f", "#586d80", "#ca6258")
STOPWORDS = set(
    "og i jeg det at en et den til er som på de med han av ikke ikkje så men vi "
    "om da du seg har kan blir for å var meg deg oss hva hvem hvor når hvordan "
    "hvorfor alle noe noen dette disse man min ditt sin sitt vår deres hans "
    "hennes være hadde skulle kunne ville måtte gjøre si".split()
)
DEMO_ROWS = (
    ("Flott undervisning og utmerkede eksempler.", "Great teaching and excellent examples."),
    ("Kurset har tre forelesninger.", "The course has three lectures."),
    ("Forferdelig kurs, en skuffende opplevelse.", "Terrible course, a disappointing experience."),
)
REPORT_FILES = {
    "evaluations_with_sentiment.xlsx",
    "sentiment_distribution.png",
    "text_lengths.png",
    *(f"{item.lower()}.png" for item in CATEGORIES),
}


def get_sentiment(text: str, analyzer: SentimentIntensityAnalyzer) -> str:
    score = analyzer.polarity_scores(text)
    if score["compound"] >= 0.05 and score["pos"] > score["neg"]:
        return "Positive"
    if score["compound"] <= -0.05 and score["neg"] > score["pos"]:
        return "Negative"
    return "Neutral"


def read_feedback(args: argparse.Namespace) -> pd.DataFrame:
    if args.demo:
        return pd.DataFrame(DEMO_ROWS, columns=["original_text", "english_text"])

    try:
        sheet = pd.read_excel(args.input, engine="openpyxl", keep_default_na=False)
    except Exception as exc:
        raise ValueError(f"Could not read the .xlsx workbook: {exc}") from exc
    if args.text_column not in sheet.columns:
        raise ValueError(f"Workbook must contain a {args.text_column!r} column.")
    original = sheet[args.text_column]
    keep = original.map(lambda value: isinstance(value, str) and bool(value.strip()))
    if not keep.any():
        raise ValueError("The workbook contains no non-blank feedback text.")
    frame = pd.DataFrame({"original_text": original[keep].str.strip()})

    if args.translate_online:
        try:
            from deep_translator import GoogleTranslator
        except ImportError as exc:
            raise ValueError("Install requirements-online.txt for Google Translate.") from exc
        translator = GoogleTranslator(source="no", target="en")
        try:
            frame["english_text"] = frame["original_text"].map(translator.translate)
        except Exception as exc:
            raise ValueError(
                "Online translation failed. Check the service or use local English translations."
            ) from exc
    else:
        if args.english_column not in sheet.columns:
            raise ValueError(
                f"For offline analysis, supply a {args.english_column!r} column "
                "with local English translations."
            )
        frame["english_text"] = sheet.loc[keep, args.english_column]
    if not frame["english_text"].map(lambda x: isinstance(x, str) and bool(x.strip())).all():
        raise ValueError("One or more non-blank feedback rows lack English translations.")
    frame["english_text"] = frame["english_text"].str.strip()
    return frame


def save_reports(frame: pd.DataFrame, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output / "evaluations_with_sentiment.xlsx", engine="openpyxl") as writer:
        frame[["original_text", "english_text", "sentiment"]].to_excel(writer, index=False)
        # Comments are text, including any that happen to begin with '='.
        sheet = writer.book.active
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.data_type = "s"

    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    counts = frame["sentiment"].value_counts().reindex(CATEGORIES, fill_value=0)
    ax.bar(counts.index, counts.tolist(), color=COLORS)
    ax.set(title="Sentimentfordeling", ylabel="Antall utsagn")
    fig.savefig(output / "sentiment_distribution.png", dpi=150)
    plt.close(fig)

    counts_by_word = frame["original_text"].str.split().str.len()
    length_data = [
        (category, counts_by_word[frame["sentiment"] == category].tolist())
        for category in CATEGORIES
    ]
    populated = [(category, values) for category, values in length_data if values]
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    ax.boxplot([values for _, values in populated], tick_labels=[label for label, _ in populated])
    ax.set(title="Lengde på utsagn etter sentiment", ylabel="Antall ord")
    fig.savefig(output / "text_lengths.png", dpi=150)
    plt.close(fig)

    for category in CATEGORIES:
        text = " ".join(frame.loc[frame["sentiment"] == category, "original_text"])
        cloud = WordCloud(
            width=800, height=400, background_color="white",
            stopwords=STOPWORDS, random_state=42,
        )
        words = cloud.process_text(text)
        if words:
            cloud.generate_from_frequencies(words).to_file(str(output / f"{category.lower()}.png"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Use built-in fictional feedback offline.")
    source.add_argument("--input", type=Path, help="Read feedback from a local .xlsx workbook.")
    parser.add_argument("--text-column", default="original_text", help="Norwegian feedback column.")
    parser.add_argument("--english-column", default="english_text", help="Local translation column.")
    parser.add_argument("--output-dir", type=Path, default=Path("sentiment-output"))
    parser.add_argument(
        "--translate-online",
        action="store_true",
        help="Send input feedback text to Google Translate. Only for authorized, non-sensitive text.",
    )
    args = parser.parse_args()
    if args.demo and args.translate_online:
        parser.error("--demo always runs offline and cannot be used with --translate-online.")
    if args.input is not None and args.input.suffix.lower() != ".xlsx":
        parser.error("--input requires an .xlsx file.")
    if any((args.output_dir / name).exists() for name in REPORT_FILES):
        parser.error("Reports already exist. Choose a new --output-dir.")

    try:
        frame = read_feedback(args)
        analyzer = SentimentIntensityAnalyzer()
        frame["sentiment"] = frame["english_text"].map(lambda text: get_sentiment(text, analyzer))
        save_reports(frame, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Saved reports for {len(frame)} feedback rows to: {args.output_dir}")


if __name__ == "__main__":
    main()
