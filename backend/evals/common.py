"""Shared by the evaluations: choosing the model, counting tokens and saving a run."""

import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path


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

    def snapshot(self) -> tuple[int, int, int]:
        return self.input_tokens, self.output_tokens, self.calls

    def since(self, before: tuple[int, int, int]) -> dict[str, int]:
        now = self.snapshot()
        return {"input_tokens": now[0] - before[0], "output_tokens": now[1] - before[1], "model_calls": now[2] - before[2]}

    def install(self) -> "UsageCollector":
        provider_logger = logging.getLogger("myprivateai.provider")
        provider_logger.setLevel(logging.INFO)
        provider_logger.addHandler(self)
        return self


def model_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--provider", choices=["openai", "ollama"], help="overrides MYPRIVATEAI_LLM_PROVIDER")
    parser.add_argument("--model", help="overrides MYPRIVATEAI_LLM_MODEL")
    parser.add_argument("--base-url", help="overrides MYPRIVATEAI_LLM_BASE_URL")
    parser.add_argument("--case", default="", help="only run cases whose ID contains this text")
    return parser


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


def save_run(results_dir: Path, cases: list[dict], **extra) -> tuple[dict, Path]:
    from app.core import config

    run = {"provider": config.LLM_PROVIDER, "model": config.LLM_MODEL,
           "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **extra, "cases": cases}
    results_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = config.LLM_MODEL.replace("/", "_").replace(":", "_")
    target = results_dir / f"{stamp}-{config.LLM_PROVIDER}-{name}.json"
    target.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return run, target
