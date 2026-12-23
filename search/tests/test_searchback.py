import unittest
from unittest import mock
import contextlib
import io
import json
import sys
from datetime import date
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2])]  # search/, repository root

import nvagent
import nvllm
import pipeline
import searchback

BING_PAGE = """
<html><body><ol id="b_results">
<li class="b_algo"><h2><a href="https://iptv-org.github.io/iptv/countries/us.m3u">iptv-org/us.m3u</a></h2>
<div class="b_caption"><p>The iptv-org playlist for the United States, in M3U8.</p></div></li>
<li class="b_algo"><h2><a href="/ck/a?!&amp;&amp;p=abc&amp;u=a1aHR0cHM6Ly9leGFtcGxlLmNvbS9wdWJsaWMteG1sLnBocA">Wrapped redirect</a></h2>
<p>A public XMLTV source listing.</p></li>
<li class="b_algo"><h2><a href="https://example.org/nosnippet.html">No caption block</a></h2>
<div class="b_factrow">Streamed since 2019.</div></li>
</ol></body></html>
"""

GITHUB_JSON = """
{"items": [
 {"full_name": "owner/repo-one", "html_url": "https://github.com/owner/repo-one", "description": "IPTV playlists"},
 {"full_name": "owner/repo-two", "html_url": "https://github.com/owner/repo-two", "description": "{\\"categories\\":[...]}"},
 {"full_name": "owner/dupe", "html_url": "https://iptv-org.github.io/iptv/countries/us.m3u", "description": "same as a Bing hit"}
]}
"""


def _pages(*bodies):
    """A `searchback.get` stub that serves `bodies` in order, then empty pages."""
    queue = list(bodies)

    def get(url, timeout=searchback.FETCH_TIMEOUT):
        return queue.pop(0) if queue else ""

    return get


def _call(name, arguments=None):
    """One assistant tool call, in the shape nvllm.Result carries."""
    return {"id": "call-%s" % name, "name": name, "arguments": arguments or {}}


class UnwrapTests(unittest.TestCase):
    def test_base64_redirect(self):
        self.assertEqual(
            searchback.unwrap("/ck/a?!&&p=abc&u=a1aHR0cHM6Ly9leGFtcGxlLmNvbS94"),
            "https://example.com/x",
        )

    def test_unpadded_redirect_is_still_decoded(self):
        import base64
        raw = "a1" + base64.b64encode(b"https://a.example").decode().rstrip("=")
        self.assertEqual(searchback.unwrap("/ck/a?u=" + raw), "https://a.example")

    def test_plain_url_passes_through(self):
        self.assertEqual(searchback.unwrap("https://example.org/x?a=1&b=2"), "https://example.org/x?a=1&b=2")

    def test_missing_u_falls_back_to_the_redirect(self):
        self.assertEqual(searchback.unwrap("/ck/a?!&&p=abc"), "/ck/a?!&&p=abc")


class BingTests(unittest.TestCase):
    def test_results_are_parsed_with_titles_and_urls(self):
        with mock.patch.object(searchback, "get", _pages(BING_PAGE)):
            results = searchback.bing("iptv org us m3u8")
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0]["title"], "iptv-org/us.m3u")
        self.assertEqual(results[0]["url"], "https://iptv-org.github.io/iptv/countries/us.m3u")

    def test_each_result_carries_a_snippet(self):
        with mock.patch.object(searchback, "get", _pages(BING_PAGE)):
            results = searchback.bing("anything")
        self.assertTrue(all(r["snippet"] for r in results), "an empty snippet hides the page's substance")
        self.assertEqual(results[1]["snippet"], "A public XMLTV source listing.")
        self.assertEqual(results[2]["snippet"], "Streamed since 2019.")  # the </h2> fallback

    def test_empty_page_is_an_empty_list(self):
        with mock.patch.object(searchback, "get", _pages("")):
            self.assertEqual(searchback.bing("anything"), [])


class QueryTests(unittest.TestCase):
    def test_long_queries_are_capped(self):
        query = searchback.normalize_query("a b c d e f g h i j k")
        self.assertEqual(len(query.split()), searchback.MAX_QUERY_TERMS)

    def test_whitespace_is_collapsed(self):
        self.assertEqual(searchback.normalize_query("  usa\n\tnetwork   east "), "usa network east")


class GithubTests(unittest.TestCase):
    def test_json_descriptions_are_dropped(self):
        with mock.patch.object(searchback, "get", _pages(GITHUB_JSON)):
            results = searchback.github("iptv")
        self.assertEqual(results[0]["snippet"], "IPTV playlists")
        self.assertEqual(results[1]["snippet"], "")   # a metadata-JSON description is noise

    def test_malformed_json_is_no_hits(self):
        with mock.patch.object(searchback, "get", _pages("<html>rate limited</html>")):
            self.assertEqual(searchback.github("iptv"), [])


class WebSearchTests(unittest.TestCase):
    def test_github_and_bing_are_merged(self):
        with mock.patch.object(searchback, "get", _pages(GITHUB_JSON, BING_PAGE)):
            results = searchback.web_search("iptv us m3u8", limit=8)
        urls = [r["url"] for r in results]
        self.assertIn("https://github.com/owner/repo-one", urls)          # GitHub first
        self.assertIn("https://iptv-org.github.io/iptv/countries/us.m3u", urls)
        self.assertEqual(len(urls), len(set(urls)), "results are de-duplicated by url")

    def test_limit_is_respected(self):
        with mock.patch.object(searchback, "get", _pages(GITHUB_JSON, BING_PAGE)):
            self.assertEqual(len(searchback.web_search("iptv us m3u8", limit=2)), 2)

    def test_bing_alone_when_github_is_down(self):
        with mock.patch.object(searchback, "get", _pages("", BING_PAGE)):
            self.assertEqual(len(searchback.web_search("iptv us m3u8")), 3)


class FormatTests(unittest.TestCase):
    def test_no_results(self):
        self.assertEqual(searchback.format_results([]), "No results.")

    def test_title_url_and_snippet_all_appear(self):
        text = searchback.format_results([{"title": "T", "url": "U", "snippet": "S"}])
        self.assertEqual(text, "1. T\n   U\n   S")

    def test_results_are_numbered_in_order(self):
        text = searchback.format_results([{"title": "One", "url": "u1", "snippet": "s"},
                                          {"title": "Two", "url": "u2", "snippet": ""}])
        self.assertEqual(text, "1. One\n   u1\n   s\n2. Two\n   u2")


class _Quiet(unittest.TestCase):
    """nvagent and pipeline narrate each turn to stdout; keep that out of the test report.

    Subclasses must call ``super().setUp()`` first.
    """

    def setUp(self):
        patcher = contextlib.redirect_stdout(io.StringIO())
        patcher.__enter__()
        self.addCleanup(patcher.__exit__, None, None, None)


class _Worktree(_Quiet):
    """A scratch checkout with the one directory nvagent may write into."""

    def setUp(self):
        super().setUp()
        self.wt = Path(__file__).resolve().parent / "_tmp_wt"
        (self.wt / "search").mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        for path in self.wt.rglob("*"):
            if path.is_file():
                path.unlink()
        for path in sorted(self.wt.rglob("*"), reverse=True):
            if path.is_dir():
                path.rmdir()
        self.wt.rmdir()


class LedgerTests(_Worktree):
    def test_first_visit_is_written(self):
        self.assertTrue(nvagent.log_source(self.wt, "https://example.org/feed.m3u8", "404"))
        self.assertIn("example.org", (self.wt / nvagent.LEDGER).read_text())

    def test_second_visit_of_the_same_host_is_skipped(self):
        nvagent.log_source(self.wt, "https://example.org/a.m3u8", "404")
        self.assertFalse(nvagent.log_source(self.wt, "https://example.org/b.m3u8", "404"))
        self.assertEqual(len((self.wt / nvagent.LEDGER).read_text().splitlines()), 1)

    def test_a_pipe_in_a_note_cannot_break_the_table(self):
        nvagent.log_source(self.wt, "https://example.org/feed", "found | used it")
        cells = (self.wt / nvagent.LEDGER).read_text().splitlines()[0].split("|")
        self.assertEqual([cell.strip() for cell in cells],
                         ["", "https://example.org/feed", "found / used it",
                          date.today().isoformat(), "Exhausted", ""])


class ToolTests(_Worktree):
    def test_web_write_stays_under_search(self):
        out, _, _ = nvagent.execute(self.wt, "web_write",
                                    {"path": "search/staging/x.m3u", "content": "#EXTM3U\n"})
        self.assertIn("wrote", out)
        self.assertTrue((self.wt / "search/staging/x.m3u").exists())

    def test_web_write_outside_search_is_refused(self):
        out, _, _ = nvagent.execute(self.wt, "web_write", {"path": "us-main.m3u", "content": "x"})
        self.assertTrue(out.startswith("refused"))
        out, _, _ = nvagent.execute(self.wt, "web_write", {"path": "search/../etc/passwd", "content": "x"})
        self.assertTrue(out.startswith("refused"))

    def test_search_without_a_query_is_reported(self):
        out, verb, _ = nvagent.execute(self.wt, "web_search", {"query": "  "})
        self.assertIn("needs a query", out)
        self.assertEqual(verb, "")

    def test_unknown_tool(self):
        out, _, _ = nvagent.execute(self.wt, "teleport", {})
        self.assertIn("unknown tool", out)

    def test_web_done_returns_its_summary(self):
        out, _, detail = nvagent.execute(self.wt, "web_done", {"summary": "staged 12 feeds"})
        self.assertEqual(out, detail)
        self.assertEqual(out, "staged 12 feeds")

    def test_malformed_tool_arguments_are_handed_back(self):
        out, _, _ = nvagent.execute(self.wt, "web_search", {"_raw": 'quer{"query"'})
        self.assertEqual(out, "web_search needs a query.")

    def test_a_fetch_error_comes_back_as_text_not_a_crash(self):
        with mock.patch.object(searchback, "get", mock.Mock(side_effect=OSError("dns"))):
            out, verb, detail = nvagent.execute(self.wt, "web_fetch", {"url": "https://x.example/f.m3u"})
        self.assertIn("fetch failed", out)
        self.assertEqual((verb, detail), ("fetching", "https://x.example/f.m3u"))


class BudgetTests(_Worktree):
    """nvagent.run enforces the budgets itself instead of trusting the model."""

    def _run(self, complete, minutes=60, **kwargs):
        with mock.patch.object(nvagent.nvllm, "available", lambda: True), \
                mock.patch.object(nvagent.nvllm, "complete", complete):
            status, searches = nvagent.run(self.wt, "go", minutes, **kwargs)
        return status, searches

    def test_no_key_fails_loudly(self):
        with mock.patch.object(nvagent.nvllm, "available", lambda: False):
            status, searches = nvagent.run(self.wt, "go", 20, grace=0)
        self.assertIn("no NVIDIA_API key", status)
        self.assertEqual(searches, 0)

    def test_fetch_cap_ends_the_run(self):
        status, _ = self._run(lambda *a, **k: nvllm.Result([_call("web_fetch", {"url": "x"})], "", "m"),
                              cap=3)
        self.assertIn("fetch cap hit after 3 fetches", status)

    def test_search_then_web_done_reports_both_counts(self):
        turns = iter([nvllm.Result([_call("web_search", {"query": "q"})], "", "m"),
                      nvllm.Result([_call("web_done", {"summary": "12 feeds"})], "", "m")])
        with mock.patch.object(searchback, "get", _pages(BING_PAGE)):
            status, searches = self._run(lambda *a, **k: next(turns))
        self.assertEqual(status, "staged 12 feeds (1 searches, 0 fetches)")
        self.assertEqual(searches, 1)

    def test_prose_only_turns_are_nudged_then_given_up_on(self):
        status, _ = self._run(lambda *a, **k: nvllm.Result([], "Here is what I think.", "m"))
        self.assertIn("prose only after %d nudges" % nvagent.MAX_NUDGES, status)

    def test_deadline_stops_the_run_before_the_budget_is_spent(self):
        with mock.patch.object(nvagent.time, "monotonic", side_effect=[0, 36000]):
            status, searches = nvagent.run(self.wt, "go", 20, grace=0)
        self.assertIn("killed by the time budget", status)
        self.assertEqual(searches, 0)

    def test_llm_error_is_reported_not_raised(self):
        status, searches = self._run(mock.Mock(side_effect=nvllm.LLMError("all models refused")))
        self.assertIn("all models refused", status)
        self.assertEqual(searches, 0)


class FetchTests(_Quiet):
    def test_a_playlist_comes_back_raw(self):
        body = "#EXTM3U\n#EXTINF:-1,A\nhttp://x/f.m3u8\n"
        with mock.patch.object(searchback, "get", _pages(body)):
            self.assertEqual(searchback.fetch("https://x.example/list.m3u8"), body)

    def test_a_page_is_stripped_to_text(self):
        with mock.patch.object(searchback, "get", _pages("<html><body><p>Real text.</p></body></html>")):
            self.assertEqual(searchback.fetch("https://x.example/page"), "Real text.")

    def test_long_bodies_are_capped_and_marked(self):
        with mock.patch.object(searchback, "get", _pages("x" * 50)):
            self.assertEqual(searchback.fetch("https://x.example/p", max_chars=10), "xxxxxxxxxx… truncated")

    def test_no_response_is_a_sentence_not_a_crash(self):
        with mock.patch.object(searchback, "get", _pages("")):
            self.assertIn("Fetch failed", searchback.fetch("https://x.example/p"))


class _FakeStream:
    """Stands in for urlopen's response: a context manager over decoded SSE lines."""

    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return iter(self.raw)

    def __exit__(self, *args):
        return False


class NvllmTests(unittest.TestCase):
    """nvllm.complete parses the OpenAI-compatible stream with the standard library only."""

    def setUp(self):
        patcher = mock.patch.object(nvllm, "api_key", lambda: "nvapi-test")
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def _response(*deltas):
        """An SSE body: one `data:` line per assistant delta, then `[DONE]`."""
        raw = [b"data: [DONE]"]
        for delta in reversed(deltas):
            raw.insert(0, ("data: " + json.dumps({"choices": [{"delta": delta}]})).encode())
        return _FakeStream(raw)

    def _complete(self, stream, **kwargs):
        with mock.patch.object(nvllm.urllib.request, "urlopen", lambda request, timeout: stream):
            return nvllm.complete([], retries=1, **kwargs)

    def test_split_tool_call_fragments_are_reassembled(self):
        stream = self._response(
            {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "web_se"}}]},
            {"tool_calls": [{"index": 0, "id": None, "function": {"name": "arch", "arguments": '{"query":'}}]},
            {"tool_calls": [{"index": 0, "function": {"arguments": ' "usa"}'}}]},
        )
        result = self._complete(stream)
        self.assertEqual(len(result.calls), 1)
        call = result.calls[0]
        self.assertEqual(call["name"], "web_search")
        self.assertEqual(call["arguments"], {"query": "usa"})
        self.assertEqual(call["id"], "c1")

    def test_parallel_calls_are_kept_separate(self):
        stream = self._response(
            {"tool_calls": [{"index": 0, "id": "a", "function": {"name": "web_search", "arguments": '{"query":"a"}'}}]},
            {"tool_calls": [{"index": 1, "id": "b", "function": {"name": "web_done", "arguments": '{"summary":"done"}'}}]},
        )
        result = self._complete(stream)
        self.assertEqual([call["name"] for call in result.calls], ["web_search", "web_done"])
        self.assertEqual(result.calls[0]["arguments"], {"query": "a"})

    def test_prose_is_returned_as_text(self):
        stream = self._response({"content": "hi "}, {"content": "there"})
        result = self._complete(stream)
        self.assertEqual(result.text, "hi there")
        self.assertEqual(result.calls, [])

    def test_truncated_json_is_handed_back_as_raw_text(self):
        stream = self._response(
            {"tool_calls": [{"index": 0, "id": "a", "function": {"name": "web_search", "arguments": '{"query"'}}]},
        )
        result = self._complete(stream)
        self.assertIn("_raw", result.calls[0]["arguments"])

    def test_every_model_failing_raises_llmerror(self):
        with mock.patch.object(nvllm.urllib.request, "urlopen", mock.Mock(side_effect=OSError("down"))), \
                mock.patch.object(nvllm.time, "sleep", lambda seconds: None):
            with self.assertRaises(nvllm.LLMError) as caught:
                nvllm.complete([], models=("m1", "m2"), retries=1)
        self.assertIn("m2", str(caught.exception))

    def test_a_missing_key_is_reported_without_a_request(self):
        with mock.patch.object(nvllm, "api_key", lambda: None):
            with self.assertRaises(nvllm.LLMError):
                nvllm.complete([])


class RunSearchTests(_Quiet):
    """pipeline.run_search prefers the claude CLI and falls back to the NVIDIA agent."""

    def setUp(self):
        super().setUp()
        self.calls = []

    def _dispatch(self, which, count):
        def run(wt, prompt, minutes):
            self.calls.append(which)
            return ("%s: %d searches" % (which, count), count)
        return run

    def test_claude_is_used_when_it_searches(self):
        with mock.patch.object(pipeline.shutil, "which", lambda name: "/usr/bin/claude"), \
                mock.patch.object(pipeline, "run_claude", self._dispatch("claude", 12)), \
                mock.patch.object(pipeline.nvagent, "run", self._dispatch("nvagent", 9)):
            status, searches = pipeline.run_search(".", "prompt", 20)
        self.assertEqual((status, searches), ("claude: 12 searches", 12))
        self.assertEqual(self.calls, ["claude"])

    def test_claude_making_no_search_falls_back_to_nvagent(self):
        with mock.patch.object(pipeline.shutil, "which", lambda name: "/usr/bin/claude"), \
                mock.patch.object(pipeline, "run_claude", self._dispatch("claude", 0)), \
                mock.patch.object(pipeline.nvagent, "run", self._dispatch("nvagent", 7)):
            status, searches = pipeline.run_search(".", "prompt", 20)
        self.assertEqual((status, searches), ("nvagent: 7 searches", 7))
        self.assertEqual(self.calls, ["claude", "nvagent"])

    def test_missing_claude_cli_goes_straight_to_nvagent(self):
        with mock.patch.object(pipeline.shutil, "which", lambda name: None), \
                mock.patch.object(pipeline.nvagent, "run", self._dispatch("nvagent", 5)):
            status, searches = pipeline.run_search(".", "prompt", 20)
        self.assertEqual(self.calls, ["nvagent"])
        self.assertEqual(searches, 5)


if __name__ == "__main__":
    unittest.main()