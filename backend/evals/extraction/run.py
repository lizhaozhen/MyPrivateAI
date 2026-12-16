"""Run statement extraction on every evaluation PDF with one model and score it.

    cd backend && .venv/bin/python -m evals.extraction.run [--provider ollama] [--model NAME]

Without options it uses the model configured in .env. Each run calls the model once per
statement summary and once per page, so hosted models are billed for those calls.
"""

import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"


class UsageCollector(logging.Handler):
    """Adds up the token counts the providers log for each call."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.input_tokens = self.output_tokens = self.calls = 0

    def emit(self, record: logging.LogRecord) -> None:
        if getattr(record, "event", None) == "provider.usage":
            self.calls += 1
            self.input_tokens += getattr(record, "input_tokens", None) or 0
            self.output_tokens += getattr(record, "output_tokens", None) or 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--provider", choices=["openai", "ollama"], help="overrides MYPRIVATEAI_LLM_PROVIDER")
    parser.add_argument("--model", help="overrides MYPRIVATEAI_LLM_MODEL")
    parser.add_argument("--base-url", help="overrides MYPRIVATEAI_LLM_BASE_URL")
    parser.add_argument("--case", default="", help="only run cases whose ID contains this text")
    return parser.parse_args()


def configure(args: argparse.Namespace) -> None:
    """Settings are read when the app modules are imported, so set them first."""
    if args.provider:
        os.environ["MYPRIVATEAI_LLM_PROVIDER"] = args.provider
        if args.provider == "ollama" and not args.base_url:
            os.environ["MYPRIVATEAI_LLM_BASE_URL"] = "http://127.0.0.1:11434"
    if args.model:
        os.environ["MYPRIVATEAI_LLM_MODEL"] = args.model
    if args.base_url:
        os.environ["MYPRIVATEAI_LLM_BASE_URL"] = args.base_url


def run_case(pdf: Path, collector: UsageCollector) -> dict:
    from app.billing.category_settings import CategorySettings
    from app.billing.extraction import analyze_pages
    from app.core.errors import AppError
    from app.ingestion.parser import extract_pages
    from evals.extraction.scoring import score_case

    truth = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
    before = (collector.input_tokens, collector.output_tokens, collector.calls)
    started = time.perf_counter()
    analysis, error = None, None
    try:
        analysis = analyze_pages(extract_pages(pdf), CategorySettings()).model_dump(mode="json")
    except AppError as failure:
        error = str(failure)
    result = score_case(truth, analysis)
    result.update(
        seconds=round(time.perf_counter() - started, 2), error=error,
        input_tokens=collector.input_tokens - before[0], output_tokens=collector.output_tokens - before[1],
        calls=collector.calls - before[2], analysis=analysis,
    )
    return result


def main() -> None:
    args = parse_args()
    configure(args)
    from app.core import config
    from evals.extraction.report import case_table, summary_table

    collector = UsageCollector()
    provider_logger = logging.getLogger("myprivateai.provider")
    provider_logger.setLevel(logging.INFO)
    provider_logger.addHandler(collector)
    cases = []
    for pdf in sorted(DATA_DIR.glob("*.pdf")):
        if args.case in pdf.stem:
            cases.append(run_case(pdf, collector))
            print(f"{pdf.stem}: matched {cases[-1]['matched']}/{cases[-1]['expected_rows']} in {cases[-1]['seconds']}s", flush=True)
    run = {"provider": config.LLM_PROVIDER, "model": config.LLM_MODEL,
           "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cases": cases}
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = RESULTS_DIR / f"{stamp}-{config.LLM_PROVIDER}-{config.LLM_MODEL.replace('/', '_').replace(':', '_')}.json"
    target.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    print("\n" + summary_table([run]) + "\n\n" + case_table(run) + f"\n\nSaved {target}")


if __name__ == "__main__":
    main()
