"""Ask the assistant every evaluation question with one model and check the answers.

    cd backend && .venv/bin/python -m evals.assistant.run [--provider ollama] [--model NAME] [--repeat 3]

Without options it uses the model configured in .env. Each question makes two to four model
calls, so hosted models are billed for those calls.
"""

import time
from pathlib import Path

from evals.common import UsageCollector, configure, model_parser, save_run

RESULTS_DIR = Path(__file__).parent / "results"


def run_case(case, collector: UsageCollector) -> dict:
    from evals.assistant.harness import ask
    from evals.assistant.scoring import score

    before = collector.snapshot()
    started = time.perf_counter()
    trace = ask(case)
    result = score(case, trace)
    result.update(seconds=round(time.perf_counter() - started, 2), **collector.since(before),
                  reply=trace["reply"], error=trace["error"], tool_trace=trace["calls"], proposals=trace["proposals"])
    return result


def main() -> None:
    parser = model_parser(__doc__)
    parser.add_argument("--repeat", type=int, default=1, help="ask every question this many times")
    args = parser.parse_args()
    configure(args)
    from evals.assistant.cases import CASES
    from evals.assistant.report import case_table, check_table, summary_table

    collector = UsageCollector().install()
    results = []
    for case in [case for case in CASES if args.case in case.case_id] * args.repeat:
        results.append(run_case(case, collector))
        outcome = "pass" if results[-1]["passed"] else "fail " + ",".join(results[-1]["failed_checks"])
        print(f"{case.case_id}: {outcome} in {results[-1]['seconds']}s", flush=True)
    run, target = save_run(RESULTS_DIR, results, repeat=args.repeat)
    print("\n" + summary_table([run]) + "\n\n" + check_table([run]) + "\n\n" + case_table(run) + f"\n\nSaved {target}")


if __name__ == "__main__":
    main()
