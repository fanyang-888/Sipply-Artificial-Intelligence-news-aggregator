"""A source switched off in trusted_sources.yaml is shown as off, and dev seed rows stay out of production."""

from __future__ import annotations

from app.services.source_sync import retire_switched_off_sources
from app.source_catalog.loader import load_trusted_sources


def test_sources_switched_off_in_the_yaml_are_marked_inactive(db, make_source):
    configs = load_trusted_sources(include_inactive=True)
    off = next(c for c in configs if not c.is_active)
    on = next(c for c in configs if c.is_active)
    stale = make_source(name=off.name, slug=off.slug, is_active=True)
    live = make_source(name=on.name, slug=on.slug, is_active=True)
    seed = make_source(name="Seed: Example RSS", slug=None, is_active=True)

    changed = retire_switched_off_sources(db, configs)

    assert (stale.is_active, live.is_active, seed.is_active) == (False, True, False)
    assert {off.name, "Seed: Example RSS"} <= set(changed)
    assert on.name not in changed
    assert retire_switched_off_sources(db, configs) == []


def test_the_loader_still_returns_only_active_sources_by_default():
    assert all(c.is_active for c in load_trusted_sources())
    assert any(not c.is_active for c in load_trusted_sources(include_inactive=True))


def test_no_seed_rows_in_production(monkeypatch):
    from scripts import seed_sources as seed

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(seed, "session_scope", lambda: (_ for _ in ()).throw(AssertionError("touched the db")))
    assert seed.seed_sources() == 0
