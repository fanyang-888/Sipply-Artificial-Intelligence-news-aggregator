"""One real call of each kind to the model in app/llm.py, and old vs new summaries side by side.

Run it before deploying a model change (a few cents):  python scripts/check_model.py
It reads OPENAI_API_KEY the way the pipeline does and writes nothing to the database.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm import CHAT_PARAMS, MODEL
from app.services import summarization
from app.signals import answers, translate

EXAMPLES = Path(__file__).resolve().parents[1] / "data" / "finetune_eval.jsonl"
REPORT = Path(__file__).resolve().parents[1] / "data" / "model_check.md"
COMPARED = 5


def compare(client) -> None:
    """The stored examples' gpt-4o-mini outputs next to what MODEL writes from the same prompt."""
    rows = [json.loads(line) for line in EXAMPLES.read_text().splitlines()]
    out = [f"# gpt-4o-mini (old) vs {MODEL} (new)", ""]
    for i, row in enumerate([r for r in rows if r.get("task") == "cluster_summarize"][:COMPARED], 1):
        system, user, old = (m["content"] for m in row["messages"][:3])
        new, _ = summarization._call_llm(client, MODEL, system, user)
        out += [f"## Example {i}", "", "**Old**", "```json", old, "```", "**New**", "```json",
                json.dumps(new, ensure_ascii=False, indent=2), "```", ""]
    REPORT.write_text("\n".join(out))


def _required(value):
    if not value:
        raise ValueError("nothing came back")
    return value


def checks(client) -> dict:
    article = SimpleNamespace(
        id=0, title="OpenAI retires older models", organization_name="OpenAI", excerpt=None,
        cleaned_text="OpenAI said gpt-4o-mini will shut down on January 14, 2027, and named gpt-6-luna as its replacement.",
    )

    def merge_style():  # temperature 0, as the two duplicate judges ask
        r = client.chat.completions.create(
            model=MODEL, temperature=0, max_completion_tokens=1500, response_format={"type": "json_object"},
            messages=[{"role": "user", "content": 'Reply with the JSON {"same": true}'}], **CHAT_PARAMS,
        )
        return r.choices[0].message.content

    return {
        "article summary": lambda: summarization.summarize_article(client, article)[0]["short_summary"],
        "translation": lambda: _required(translate.translate_batch(client, ["OpenAI retires older models"])[0][0]),
        "duplicate judge": merge_style,
        "web search": lambda: (lambda p: f"{p['searches']} search, {len(p['citations'])} citations, "
                               f"{p['input_tokens']} in / {p['output_tokens']} out")(answers.ask(client, "Which model replaces gpt-4o-mini?")),
        f"comparison ({REPORT.name})": lambda: compare(client) or "written",
    }


def main(client=None) -> int:
    client = client or summarization._get_client()
    failed = 0
    for name, run in checks(client).items():
        try:
            print(f"OK    {name}: {str(run())[:160]}")
        except Exception as exc:
            failed += 1
            print(f"FAIL  {name}: {type(exc).__name__}: {str(exc)[:200]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
