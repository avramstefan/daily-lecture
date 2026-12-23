import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import lecture as L

NOW = 1_800_000_000
CFG = {"title": "The Paper", "place": "Bucharest", "language": "English", "max_per_source": 2, "hours": 36,
       "topics": {"Politics": {"stories": 4}, "Technology": {"stories": 2}, "Literature": {"stories": 1, "hours": 168}}}


def item(n=1, topic="Technology", age_h=1, source="Src", teaser="x" * 60):
    return L.Item(f"Title {n}", teaser, f"https://e.com/{n}", source, topic, NOW - age_h * 3600)


def test_parse_feed_strips_html_and_bad_links():
    rss = """<rss version="2.0"><channel>
    <item><title>A &amp;amp; B</title><link>https://e.com/a</link>
    <description>&lt;p&gt;Hello &lt;b&gt;world&lt;/b&gt;&lt;/p&gt;</description>
    <pubDate>Wed, 23 Dec 2026 10:00:00 GMT</pubDate></item>
    <item><title>Bad</title><link>javascript:alert(1)</link></item></channel></rss>"""
    [it] = L.parse_feed(rss.encode(), {"name": "S", "topic": "Technology"})
    assert (it.title, it.teaser, it.published) == ("A & B", "Hello world", 1798020000)


def test_shortlist_filters():
    items = [item(1), item(1), item(2, age_h=50), item(3, "Literature", 50),
             item(4, teaser="thin"), item(5), item(6, age_h=2, source="Other")]
    got = L.shortlist(items, CFG, {"https://e.com/5": NOW}, NOW)
    assert [i.title for i in got] == ["Title 1", "Title 6", "Title 3"]


def test_shortlist_caps_each_source():
    assert len(L.shortlist([item(n) for n in range(5)], CFG, {}, NOW)) == 2


def test_reply_uses_real_sources_and_respects_quota():
    items = [item(n) for n in range(4)]
    row = lambda i: {"id": i, "subject": "s", "description": "d", "why": "w", "source": "Fake"}
    text = "```json\n" + json.dumps({"stories": [row(i) for i in (99, 0, 0, 1, 2)]}) + "\n```"
    got = L.parse_reply(text, items, CFG)
    assert [s.item.link for s in got] == ["https://e.com/0", "https://e.com/1"]
    assert got[0].item.source == "Src"


def test_empty_reply_is_an_error():
    with pytest.raises(ValueError):
        L.parse_reply('{"stories": []}', [item()], CFG)


def test_lean_only_on_political_opinion():
    items = [item(1, "Politics"), item(2, "Politics"), item(3), item(4, "Politics")]
    items[0].lean = "Center"
    kinds = ["Opinion", "News", "Opinion", "Opinion"]
    leans = ["Right", "Left", "Left", "Evil"]
    rows = [{"id": i, "subject": "s", "description": "d", "why": "w", "kind": k, "lean": l}
            for i, (k, l) in enumerate(zip(kinds, leans))]
    got = L.parse_reply(json.dumps({"stories": rows}), items, CFG)
    assert [s.labels for s in got] == ["Opinion, Piece: Right, Outlet: Center",
                                       "News, Outlet: Unrated", "Opinion",
                                       "Opinion, Outlet: Unrated"]


def test_page_format_and_escaping():
    s = L.Story(item(), "Chips <b>", "Desc", "Because", "News")
    page = L.to_html([s], CFG, datetime(2026, 12, 23), ["Lost <i>"])
    assert "1. Chips &lt;b&gt;" in page and "Why does it matter?" in page
    assert "Src</a> &ndash; Technology &ndash; News" in page and "Lost &lt;i&gt;" in page


def test_feed_is_found_from_a_homepage():
    tag = '<link href="/feed.xml" type="application/rss+xml" rel="alternate">'
    assert L.find_feed(f"<head>{tag}</head>", "https://e.com/blog/") == "https://e.com/feed.xml"


def test_email_has_pdf(tmp_path):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-")
    s = L.Story(item(), "Subject", "d", "w")
    msg = L.build_email([s], CFG, datetime(2026, 12, 23), pdf, "a@e.com", "b@e.com")
    assert [a.get_filename() for a in msg.iter_attachments()] == ["a.pdf"]
    assert msg["To"] == "b@e.com"


def test_shipped_config_is_valid():
    assert L.load_config()["sources"]


def test_picks_respect_quota_and_ignore_bad_ids():
    items = [item(n) for n in range(4)]
    got = L.parse_picks('{"ids": [99, "1", 3, 3, 0, 2]}', items, CFG)
    assert [i.title for i in got] == ["Title 3", "Title 0"]


def test_choosing_sees_less_text_than_writing():
    cfg = CFG | {"description_words": "90-120", "why_words": "50-70"}
    items = [item(teaser="a" * 250 + "TAIL")]
    assert "TAIL" not in L.pick_prompt(items, cfg) and "TAIL" in L.write_prompt(items, cfg)


def test_idioms_rotate_and_are_printed():
    idioms = L.load_config()["idioms"]
    first = L.todays_idioms(idioms, datetime(2026, 12, 23).date())
    second = L.todays_idioms(idioms, datetime(2026, 12, 24).date())
    assert len(first) == 2 and not {i["phrase"] for i in first} & {i["phrase"] for i in second}
    page = L.to_html([L.Story(item(), "s", "d", "w")], CFG, datetime(2026, 12, 23), idioms=first)
    assert "Source: " in page and first[0]["url"] in page


def test_drawn_idioms_are_new_and_keep_their_own_links():
    pool = [{"phrase": p} for p in ("red herring", "sea change", "cold feet")]
    drawn = L.draw_idioms(pool, {"sea change"})
    assert sorted(e["phrase"] for e in drawn) == ["cold feet", "red herring"]
    rows = [{"id": i, "meaning": "m", "origin": "o.", "example": "x", "url": "https://fake"} for i in range(2)]
    got = L.parse_idioms(json.dumps({"idioms": rows}), drawn, CFG)
    assert got[0]["phrase"] == drawn[0]["phrase"] and "wiktionary.org/wiki/" in got[0]["url"]


def test_idiom_builder_filters_and_counts_translations():
    import build_idioms as B
    text = ("==English==\n===Etymology===\nFrom the smoked fish once said to throw hounds off a trail.\n"
            "===Noun===\n# A false clue.\n* {{t+|fr|x}}\n* {{t|de|y}}\n==French==\n* {{t|ro|z}}\n")
    assert B.entry("red herring", text)["translations"] == 2
    assert B.entry("herring", text) is None
    assert B.entry("red herring", text.replace("# A", "# {{lb|en|vulgar}} A")) is None


def test_recent_headlines_are_remembered_and_shown_to_the_editor(tmp_path, monkeypatch):
    f = tmp_path / "headlines.json"
    f.write_text(json.dumps({"2026-12-22": ["Old quake"], "2026-12-01": ["Ancient"]}))
    monkeypatch.setattr(L, "PRINTED", f)
    assert L.load_printed(datetime(2026, 12, 23).date()) == {"2026-12-22": ["Old quake"]}
    assert "- Old quake" in L.pick_prompt([item()], CFG, ["Old quake"])


def test_claude_runs_on_the_subscription_without_tools_or_mail_secrets(monkeypatch):
    seen = {}

    def fake(command, **kw):
        seen.update(command=command, env=kw["env"])
        out = {"result": "hello", "usage": {"input_tokens": 1, "output_tokens": 2}}
        return L.subprocess.CompletedProcess(command, 0, json.dumps(out), "")

    monkeypatch.setattr(L.shutil, "which", lambda name: "claude")
    monkeypatch.setattr(L.subprocess, "run", fake)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "paid")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "mail")
    assert L.run_claude("prompt", {"model": "m"}) == "hello"
    assert seen["command"][seen["command"].index("--tools") + 1] == ""
    assert not {"ANTHROPIC_API_KEY", "GMAIL_APP_PASSWORD"} & set(seen["env"])
