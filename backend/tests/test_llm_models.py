"""gpt-4o-mini and gpt-4.1-mini shut down on 2027-01-14: nothing may still call them."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

from app.services import summarization as S

BACKEND = Path(__file__).resolve().parents[1]


def test_no_code_calls_a_model_that_shuts_down():
    named = [
        f"{path.relative_to(BACKEND)}:{n}"
        for folder in ("app", "scripts")
        for path in (BACKEND / folder).rglob("*.py")
        for n, line in enumerate(path.read_text().splitlines(), 1)
        if re.search(r"""["']gpt-4""", line)
    ]
    assert named == []


def test_a_summary_is_asked_of_luna_without_reasoning_and_costed_at_its_price():
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        content = json.dumps(
            {"short_summary": "OpenAI released a new model that costs less to run.", "why_it_matters": "Teams can run the same work for less money."}
        )
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(prompt_tokens=1_000_000, completion_tokens=1_000_000),
        )

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    article = SimpleNamespace(id=1, cleaned_text="Body", excerpt=None, organization_name="OpenAI", title="New model")
    _, cost = S.summarize_article(client, article)

    assert calls[0]["model"] == "gpt-6-luna"
    assert calls[0]["reasoning_effort"] == "none"  # its default is medium: slower, and billed as output
    assert calls[0]["max_completion_tokens"] == 800 and "max_tokens" not in calls[0]
    assert cost == 0.10 + 0.50
