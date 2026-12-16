"""Run statement extraction on every evaluation PDF with one model and score it.

    cd backend && .venv/bin/python -m evals.extraction.run [--provider ollama] [--model NAME]

Without options it uses the model configured in .env. Each run calls the model once per
statement summary and once per page, so hosted models are billed for those calls.
"""

import json
import time
from pathlib import Path

from evals.common import UsageCollector, configure, model_parser, save_run

DATA_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"


def run_case(pdf: Path, collector: UsageCollector) -> dict:
    from app.billing.category_settings import CategorySettings
    from app.billing.extraction import analyze_pages
    from app.core.errors import AppError
    from app.ingestion.parser import extract_pages
    from evals.extraction.scoring import score_case

    truth = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
    before = collector.snapshot()
    started = time.perf_counter()
    analysis, error = None, None
    try:
        analysis = analyze_pages(extract_pages(pdf), CategorySettings()).model_dump(mode="json")
    except AppError as failure:
        error = str(failure)
    result = score_case(truth, analysis)
    result.update(seconds=round(time.perf_counter() - started, 2), error=error, **collector.since(before), analysis=analysis)
    return result


def main() -> None:
    args = model_parser(__doc__).parse_args()
    configure(args)
    from evals.extraction.report import case_table, summary_table

    collector = UsageCollector().install()
    cases = []
    for pdf in sorted(DATA_DIR.glob("*.pdf")):
        if args.case in pdf.stem:
            cases.append(run_case(pdf, collector))
            print(f"{pdf.stem}: matched {cases[-1]['matched']}/{cases[-1]['expected_rows']} in {cases[-1]['seconds']}s", flush=True)
    run, target = save_run(RESULTS_DIR, cases)
    print("\n" + summary_table([run]) + "\n\n" + case_table(run) + f"\n\nSaved {target}")


if __name__ == "__main__":
    main()
