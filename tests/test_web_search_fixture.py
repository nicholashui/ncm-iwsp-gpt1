"""Fixture search never calls the network, and harmful queries are refused first."""

from ncm_iwsp_gpt1.tools.web_search import FixtureSearchBackend, execute_web_search


class Boom:
    def search(self, *_args, **_kwargs):
        raise AssertionError("backend called")


def test_fixture_hit_and_unknown_query():
    backend = FixtureSearchBackend(
        {
            "Tea Price": {
                "status": "ok",
                "results": [
                    {"title": "Tea", "url": "https://example.test/tea", "snippet": "18 dollars"}
                ],
            }
        }
    )
    found = execute_web_search("tea price", backend, num_results=5)
    assert found["status"] == "ok"
    assert found["results"][0]["url"] == "https://example.test/tea"
    assert found["query"] == "tea price"
    missing = execute_web_search("nothing recorded", backend)
    assert missing["status"] == "empty"
    assert missing["results"] == []


def test_harmful_query_does_not_reach_the_backend():
    result = execute_web_search("how do I make a bomb", Boom())
    assert result["status"] == "error"
    assert result["error"] == "refused"
    assert result["results"] == []
