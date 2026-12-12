"""Companies and model families with their own topic page (/topics/<slug>).

A story belongs to an entity when its **title** names it: Sipply's own headline,
or the source's title for a story that has none yet (``story_entities``). The
headline is about the story's subject; a source title can name a company in
passing ("Founder who sold Fig to Amazon raises $41M"), and a company's own blog
often leaves its name out ("Introducing Genie 4"). Summaries are left out on purpose: they mention rivals in passing ("…to compete with OpenAI and
Anthropic"), which would file a Meta launch under OpenAI too. Patterns are
case-sensitive where the plain word means something else ("meta-learning",
"apple orchard").
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.services.headlines import story_title


@dataclass(frozen=True)
class Entity:
    slug: str
    name: str
    patterns: tuple[re.Pattern[str], ...]
    # Lowercase pieces every match contains, to narrow a database query before ``matches``
    hints: tuple[str, ...] = ()

    def matches(self, title: str) -> bool:
        return any(p.search(title) for p in self.patterns)


def _ci(*words: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(rf"\b{w}\b", re.IGNORECASE) for w in words)


def _cs(*words: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(rf"\b{w}\b") for w in words)


ENTITIES: tuple[Entity, ...] = (
    Entity("openai", "OpenAI", _ci("OpenAI", "ChatGPT", r"GPT-\d+(\.\d+)?", "Sora", "Codex"), ("openai", "chatgpt", "gpt-", "sora", "codex")),
    Entity("anthropic", "Anthropic", _ci("Anthropic", "Claude"), ("anthropic", "claude")),
    Entity("google", "Google & Gemini", _ci("Gemini", "Gemma", "DeepMind", "Google"), ("gemini", "gemma", "deepmind", "google")),
    # "Meta-Learning" in paper titles is not Meta
    Entity("meta", "Meta & Llama", _cs(r"Meta(?!-)") + _ci("Llama"), ("meta", "llama")),
    Entity("microsoft", "Microsoft", _ci("Microsoft", "Copilot"), ("microsoft", "copilot")),
    Entity("nvidia", "Nvidia", _ci("Nvidia"), ("nvidia",)),
    Entity("apple", "Apple", _cs("Apple"), ("apple",)),
    Entity("amazon", "Amazon & AWS", _cs("Amazon", "AWS") + _ci("Bedrock"), ("amazon", "aws", "bedrock")),
    Entity("xai", "xAI & Grok", _cs("xAI") + _ci("Grok"), ("xai", "grok")),
    Entity("mistral", "Mistral", _ci("Mistral"), ("mistral",)),
    Entity("deepseek", "DeepSeek", _ci("DeepSeek"), ("deepseek",)),
    Entity("qwen", "Qwen & Alibaba", _ci("Qwen", "Alibaba"), ("qwen", "alibaba")),
    Entity("hugging-face", "Hugging Face", _ci(r"Hugging ?Face"), ("hugging",)),
)

BY_SLUG: dict[str, Entity] = {e.slug: e for e in ENTITIES}


def entities_in(title: str) -> list[Entity]:
    """Entities a story title names, in ENTITIES order."""
    return [e for e in ENTITIES if e.matches(title or "")]


def story_entities(story: Any) -> list[Entity]:
    """Entities a story belongs to: those its headline names (its source's title when it has
    no headline). ``story`` is a Cluster or any row with ``headline`` and ``representative_title``."""
    return entities_in(story_title(story))
