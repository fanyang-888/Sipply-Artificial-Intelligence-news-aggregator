"""Story summaries: the model reads the articles, and filler never reaches the page."""

from __future__ import annotations

import importlib
from types import SimpleNamespace

from app.services.summarization import _apply_cluster_summary, _cluster_user_prompt, _substantive


def _article(text="", short_summary=None, excerpt=None, source="TechCrunch", title="T"):
    return SimpleNamespace(
        cleaned_text=text, short_summary=short_summary, excerpt=excerpt, organization_name=source, title=title
    )


def test_the_prompt_carries_the_article_text_not_just_its_summary():
    body = "Mazda said the crash box absorbs nearly twice the energy of a standard design. " * 20
    story = SimpleNamespace(representative_title="Mazda crash box", source_count=1)
    prompt = _cluster_user_prompt(story, [_article(body, short_summary="Mazda has a new crash box.")])
    assert "twice the energy" in prompt
    assert prompt.index("---ARTICLES---") < prompt.index("twice the energy")
    # Long text is cut to the word budget
    assert len(prompt.split()) < 1500


def test_an_article_with_no_body_falls_back_to_its_summary_and_excerpt():
    story = SimpleNamespace(representative_title="X", source_count=1)
    prompt = _cluster_user_prompt(story, [_article("Too short.", short_summary="OpenAI cut prices.", excerpt="By 50%.")])
    assert "OpenAI cut prices. By 50%." in prompt


def test_filler_is_dropped_and_specific_lines_kept():
    story = SimpleNamespace()
    _apply_cluster_summary(
        story,
        {
            "summary": "Google released Gemini 4 Neon on 3 December.",
            "takeaways": [
                "Neon costs 32% less per task than Carbon.",
                "This release highlights Google's push into agents.",
                "",
            ],
            "why_it_matters": "The launch underscores the growing demand for cheaper models.",
            "why_it_matters_pm": "For product managers: Neon is priced at $0.40 per million input tokens.",
            "why_it_matters_dev": "developers can call Neon through the Gemini API from today.",
            "why_it_matters_students": "Students can learn about AI from this.",
        },
    )
    assert story.summary == "Google released Gemini 4 Neon on 3 December."
    assert story.takeaways == ["Neon costs 32% less per task than Carbon."]
    assert story.why_it_matters is None
    assert story.why_it_matters_pm == "Neon is priced at $0.40 per million input tokens."
    assert story.why_it_matters_dev == "Developers can call Neon through the Gemini API from today."
    assert story.why_it_matters_students is None


def test_an_empty_english_field_stays_empty_in_chinese():
    tr = importlib.import_module("scripts.translate_clusters")
    story = SimpleNamespace(
        headline=None, takeaways=["One fact."], why_it_matters=None, why_it_matters_pm="Neon costs $0.40.",
        why_it_matters_dev="", why_it_matters_students=None,
    )
    tr.apply_translation(
        story,
        {
            "title_zh": "标题",
            "takeaways_zh": ["一个事实。", "多出来的"],
            "why_it_matters_zh": "编出来的",
            "why_it_matters_pm_zh": "Neon 价格 0.40 美元。",
            "why_it_matters_dev_zh": "编出来的",
            "why_it_matters_students_zh": "编出来的",
        },
    )
    assert story.takeaways_zh == ["一个事实。"]
    assert story.why_it_matters_zh is None
    assert story.why_it_matters_pm_zh == "Neon 价格 0.40 美元。"
    assert story.why_it_matters_dev_zh is None
    assert story.why_it_matters_students_zh is None


def test_the_api_sends_empty_sections_as_empty_not_a_placeholder(db, make_cluster):
    from app.api.mappers import cluster_to_response

    story = make_cluster(summary="Google released Gemini 4 Neon.", takeaways=["Neon costs 32% less."])
    out = cluster_to_response(story)
    assert [t.en for t in out.takeaways] == ["Neon costs 32% less."]
    assert out.whyItMatters.en == ""
    assert (out.audience.pm.en, out.audience.developer.en, out.audience.studentJobSeeker.en) == ("", "", "")


def test_source_differences_are_kept_only_for_a_story_with_two_sources():
    from app.services.summarization import _apply_cluster_summary

    data = {"source_differences": "Bloomberg puts the miss at 42%; TechCrunch says 40%."}
    two = SimpleNamespace(meta={"other": 1}, source_count=2)
    _apply_cluster_summary(two, data)
    assert two.meta == {"other": 1, "source_differences": "Bloomberg puts the miss at 42%; TechCrunch says 40%."}

    one = SimpleNamespace(meta={}, source_count=1)
    _apply_cluster_summary(one, data)
    assert "source_differences" not in one.meta

    # a new summary with nothing to report clears the old text and its Chinese copy
    two.meta["source_differences_zh"] = "旧"
    _apply_cluster_summary(two, {"source_differences": ""})
    assert two.meta == {"other": 1}


def test_source_differences_translation_follows_the_english_text():
    tr = importlib.import_module("scripts.translate_clusters")
    story = SimpleNamespace(headline=None, takeaways=[], meta={"source_differences": "A says 42%; B says 40%."})
    tr.apply_translation(story, {"source_differences_zh": "A 称 42%，B 称 40%。"})
    assert story.meta["source_differences_zh"] == "A 称 42%，B 称 40%。"

    story = SimpleNamespace(headline=None, takeaways=[], meta={})
    tr.apply_translation(story, {"source_differences_zh": "编出来的"})
    assert "source_differences_zh" not in story.meta


def test_reader_lines_that_say_explore_or_note_are_dropped():
    for line in (
        "Developers can explore the capabilities of Muse Video 2 for integrating media generation.",
        "Product managers should note the potential impact of export rule fines on Nvidia.",
        "Students can explore the open-source Strands Stash workspace.",
        "SkillRefiner can enhance the performance of deployed agents.",
    ):
        assert _substantive(line) is None


def test_reader_lines_with_a_concrete_fact_are_kept():
    for line in (
        "The Gemini API now includes Lyria 4, so developers can generate and edit tracks of 45 seconds to five minutes.",
        "Muse Video 2 costs $0.08 per second, below PixVerse V7.",
    ):
        assert _substantive(line) == line
