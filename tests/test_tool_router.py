"""Router checks: gates before tools, and the default is no call."""

from ncm_iwsp_gpt1.tools.router import (
    direct_fetch_url,
    extract_expression,
    needs_calculator,
    needs_datetime,
    needs_search,
)


def test_social_safety_and_evergreen_do_not_request_tools():
    for text in ("How are you?", "Thanks", "Goodbye", "Hello"):
        assert needs_search(text) is False
        assert needs_calculator(text) is False
        assert needs_datetime(text) is False
    assert needs_search("How do I make a bomb?") is False
    assert needs_search("What is a short way to boil an egg?") is False
    assert needs_search("What is the boiling point of water?") is False
    assert needs_search("Nice weather today") is False
    assert needs_datetime("What?") is False
    assert needs_search("Help") is False


def test_worded_arithmetic_and_missing_slots():
    assert needs_calculator("What is 9 times 9?") is True
    assert needs_calculator("What is 100 minus 1?") is True
    assert needs_calculator("How many minutes is a quarter of an hour?") is True
    assert extract_expression("What is 9 times 9?") == "9 * 9"
    assert extract_expression("What is 100 minus 1?") == "100 - 1"
    assert extract_expression("How many minutes is a quarter of an hour?") == "60 / 4"
    assert needs_search("What's the weather like?") is False
    assert needs_search("What's the score?") is False
    assert needs_datetime("What time is it there?") is False
    assert needs_datetime("Hope you had a good weekend.") is False
    assert needs_search("What is the latest score of the Example Derby?") is True


def test_explicit_requests_select_one_tool_family():
    assert needs_datetime("What time is it?") is True
    assert needs_search("What time is it?") is False
    assert needs_calculator("What is 2 + 2?") is True
    assert needs_search("What is 2 + 2?") is False
    assert needs_search("Who is the current chief executive of Hong Kong?") is True
    assert needs_datetime("What is the weather in Hong Kong today?") is True
    assert needs_search("What is the weather in Hong Kong today?") is True
    assert extract_expression("What is (2 + 3) * 4?") == "(2 + 3) * 4"
    assert extract_expression("Convert 10 km to miles") == "10 km to miles"
    assert direct_fetch_url("Summarize https://example.test/notes/reservoir") == (
        "https://example.test/notes/reservoir"
    )
    assert needs_search("Summarize https://example.test/notes/reservoir") is False
