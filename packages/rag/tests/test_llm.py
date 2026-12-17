"""LLM layer: chain, retries, breaker, budget, cache, JSON repair. No real LLM is called."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import BaseModel, SecretStr

from brace_rag.answer.understand import UnderstandReply
from brace_rag.llm import (
    LLM,
    Call,
    CallRecord,
    FakeProvider,
    Link,
    LLMError,
    LLMSettings,
    LLMStore,
    OpenAICompatible,
    Patience,
    Prompt,
    ProviderError,
    build_chain,
    build_llm,
    load_prompt,
)

PROMPT = Prompt("test", 1, "system text")
RATE_LIMITED = ProviderError("HTTP 429", retryable=True, failover=True)
OVERLOADED = ProviderError("HTTP 503", retryable=True, failover=True)
TIMED_OUT = ProviderError("ReadTimeout", retryable=True, failover=True)
SERVER_ERROR = ProviderError("HTTP 500", retryable=True)


class Out(BaseModel):
    n: int


class Clock:
    """A clock that only moves when told to, and a sleep that moves it."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def make(*providers: FakeProvider, clock: Clock | None = None, **kw: Any) -> LLM:
    clock = clock or Clock()
    chain = tuple(Link(f"p{i}", "m", p) for i, p in enumerate(providers))
    return LLM(chain, sleep=clock.sleep, clock=clock, **kw)


# --------------------------------------------------------------------------- chain
def test_chain_falls_through_to_the_next_provider() -> None:
    assert make(FakeProvider(), FakeProvider("hello")).complete(PROMPT, "hi") == "hello"
    with pytest.raises(LLMError, match="p0: no canned reply left"):
        make(FakeProvider()).complete(PROMPT, "hi")
    with pytest.raises(LLMError, match="no provider is configured"):
        make().complete(PROMPT, "hi")
    assert not make().available
    assert make().primary == "none"
    assert make(FakeProvider()).primary == "p0:m"


def test_server_errors_are_retried_once_with_backoff() -> None:
    clock = Clock()
    assert make(FakeProvider(SERVER_ERROR, "ok"), clock=clock).complete(PROMPT, "hi") == "ok"
    assert len(clock.slept) == 1
    assert 0.25 <= clock.slept[0] <= 0.75

    first, second = FakeProvider(SERVER_ERROR, SERVER_ERROR, "never"), FakeProvider("fallback")
    assert make(first, second).complete(PROMPT, "hi") == "fallback"
    assert len(first.calls) == 2


@pytest.mark.parametrize("error", [RATE_LIMITED, OVERLOADED, TIMED_OUT])
def test_rate_limits_overloads_and_timeouts_fail_over_at_once(error: ProviderError) -> None:
    clock = Clock()
    first, second = FakeProvider(error, "never"), FakeProvider("fallback")
    assert make(first, second, clock=clock).complete(PROMPT, "hi") == "fallback"
    assert len(first.calls) == 1  # no second try on the same provider
    assert clock.slept == []  # and no waiting


@pytest.mark.parametrize("error", [RATE_LIMITED, OVERLOADED, TIMED_OUT])
def test_the_phase_05_behaviour_can_be_switched_back_on(error: ProviderError) -> None:
    clock = Clock()
    first = FakeProvider(error, "ok")
    assert make(first, clock=clock, retry_same_provider=True).complete(PROMPT, "hi") == "ok"
    assert len(first.calls) == 2
    assert len(clock.slept) == 1


# --------------------------------------------------------------------------- eval patience
@pytest.mark.parametrize("error", [RATE_LIMITED, OVERLOADED, TIMED_OUT, SERVER_ERROR])
def test_eval_patience_retries_the_same_provider_with_backoff(error: ProviderError) -> None:
    clock = Clock()
    patience = Patience(60.0, clock=clock)
    patience.start()
    first = FakeProvider(error, error, error, "ok")
    llm = make(first, FakeProvider("never"), clock=clock, patience=patience)
    assert llm.complete(PROMPT, "hi") == "ok"
    assert clock.slept == [2.0, 4.0, 8.0]


def test_eval_patience_ends_at_the_question_deadline_then_fails_over() -> None:
    clock = Clock()
    patience = Patience(20.0, clock=clock)
    patience.start()
    busy = FakeProvider(*([RATE_LIMITED] * 10))
    llm = make(busy, FakeProvider("fallback"), clock=clock, patience=patience)
    assert llm.complete(PROMPT, "hi") == "fallback"
    assert clock.slept == [2.0, 4.0, 8.0]  # 16 more would pass the 20 s deadline
    # The deadline is per question: 6 s are left for the rest of it (2 + 4 fit, 8 more do not).
    busy_again = FakeProvider(RATE_LIMITED, RATE_LIMITED, RATE_LIMITED, "x")
    assert (
        make(busy_again, FakeProvider("y"), clock=clock, patience=patience).complete(PROMPT, "hi")
        == "y"
    )
    patience.start()  # a new question
    assert (
        make(FakeProvider(RATE_LIMITED, "x"), clock=clock, patience=patience).complete(PROMPT, "hi")
        == "x"
    )


def test_eval_patience_honours_a_stated_wait_and_skips_the_breaker() -> None:
    clock = Clock()
    patience = Patience(60.0, clock=clock)
    patience.start()
    slow = ProviderError("HTTP 429", retryable=True, failover=True, retry_after=30.0)
    assert (
        make(FakeProvider(slow, "ok"), clock=clock, patience=patience).complete(PROMPT, "hi")
        == "ok"
    )
    assert clock.slept == [30.0]
    # Four failures in a row would open the breaker in the live policy; here they are waited out.
    llm = make(FakeProvider(*([SERVER_ERROR] * 4), "ok"), clock=clock, patience=patience)
    patience.start()
    assert llm.complete(PROMPT, "hi") == "ok"


def test_eval_patience_does_not_retry_client_errors() -> None:
    clock = Clock()
    patience = Patience(60.0, clock=clock)
    patience.start()
    bad = ProviderError("HTTP 400")
    llm = make(FakeProvider(bad, "never"), FakeProvider("next"), clock=clock, patience=patience)
    assert llm.complete(PROMPT, "hi") == "next"
    assert clock.slept == []


def test_a_judge_chain_can_leave_out_the_generators_family() -> None:
    from brace_rag.llm.client import model_family

    assert model_family("openai/gpt-oss-120b") == "gpt-oss"
    assert model_family("gemini-3.6-flash") == "gemini"
    assert model_family("qwen2.5:3b-instruct") == "qwen"
    assert model_family("something-else") == "something-else"
    chain = (
        Link("groq", "openai/gpt-oss-120b", FakeProvider("groq")),
        Link("gemini", "gemini-3.6-flash", FakeProvider("gemini")),
    )
    judge = LLM(chain)
    assert judge.families == ("gpt-oss", "gemini")
    other = judge.excluding("gpt-oss")
    assert other.primary == "gemini:gemini-3.6-flash"
    assert other.complete(PROMPT, "hi") == "gemini"
    assert judge.primary == "groq:openai/gpt-oss-120b"  # the original is untouched


def test_client_errors_are_not_retried() -> None:
    first, second = FakeProvider(ProviderError("HTTP 400"), "never"), FakeProvider("fallback")
    assert make(first, second).complete(PROMPT, "hi") == "fallback"
    assert len(first.calls) == 1


def test_a_stated_wait_keeps_later_requests_away() -> None:
    clock = Clock()
    limited = ProviderError("HTTP 429", retryable=True, retry_after=3.0, failover=True)
    first, second = FakeProvider(limited, "back"), FakeProvider("fb1", "fb2")
    model = make(first, second, clock=clock)
    assert model.complete(PROMPT, "a") == "fb1"
    assert model.complete(PROMPT, "b") == "fb2"  # still inside the 3 s we were told to wait
    assert len(first.calls) == 1
    assert clock.slept == []
    clock.now += 4
    assert model.complete(PROMPT, "c") == "back"


def test_retry_after_is_honoured_or_the_provider_is_skipped() -> None:
    clock = Clock()
    short = ProviderError("HTTP 500", retryable=True, retry_after=3.0)
    assert make(FakeProvider(short, "ok"), clock=clock).complete(PROMPT, "hi") == "ok"
    assert clock.slept == [3.0]

    clock = Clock()
    long = ProviderError("HTTP 500", retryable=True, retry_after=40.0)
    first, second = FakeProvider(long, "back"), FakeProvider("fb1", "fb2")
    model = make(first, second, clock=clock)
    assert model.complete(PROMPT, "a") == "fb1"
    assert model.complete(PROMPT, "b") == "fb2"  # still inside the 40 s we were told to wait
    assert len(first.calls) == 1
    assert clock.slept == []
    clock.now += 41
    assert model.complete(PROMPT, "c") == "back"


def test_each_call_carries_the_timeout() -> None:
    fake = FakeProvider("ok")
    make(fake, timeout_s=6.0).complete(PROMPT, "hi")
    assert fake.calls[0].timeout_s == 6.0


def test_eval_settings_patience_and_timeout_override() -> None:
    settings = LLMSettings(
        _env_file=None,  # type: ignore[call-arg]
        gen_chain="groq:m",
        groq_api_key=SecretStr("k"),
    )
    assert settings.llm_eval_patience_s == 60.0
    patience = Patience(settings.llm_eval_patience_s)
    llm = build_llm("generate", settings, patience=patience, timeout_s=20.0)
    assert llm._timeout == 20.0
    assert llm._patience is patience
    assert build_llm("generate", settings)._timeout == 8.0


def test_task_timeouts() -> None:
    settings = LLMSettings(_env_file=None)  # type: ignore[call-arg]
    assert settings.timeout("understand") == 6.0
    assert settings.timeout("generate") == 8.0
    assert settings.timeout("judge") == settings.llm_timeout_s == 20.0
    assert not settings.llm_retry_same_provider


def test_circuit_opens_after_three_failures_and_closes_after_a_minute() -> None:
    clock = Clock()
    bad = ProviderError("HTTP 400")
    first = FakeProvider(bad, bad, bad, "back")
    second = FakeProvider("1", "2", "3", "4")
    model = make(first, second, clock=clock)
    for i, want in enumerate(("1", "2", "3", "4")):
        assert model.complete(PROMPT, f"q{i}") == want
    assert len(first.calls) == 3  # the fourth question did not reach it
    clock.now += 61
    assert model.complete(PROMPT, "q5") == "back"


# --------------------------------------------------------------------------- budget
def test_budget_skips_a_provider_for_the_rest_of_the_day() -> None:
    now = [datetime(2026, 12, 7, 7, 30, tzinfo=UTC).timestamp()]  # 23:30 on the 6th, Pacific
    store = LLMStore(clock=lambda: now[0])
    gemini, groq = FakeProvider("g1", "g2"), FakeProvider("x1", "x2")
    chain = (Link("gemini", "m", gemini), Link("groq", "m", groq))
    model = LLM(chain, store, budgets={"gemini": 1})
    assert model.complete(PROMPT, "a") == "g1"
    assert model.complete(PROMPT, "b") == "x1"
    assert store.used_today("gemini") == 1
    assert store.used_today("groq") == 1
    now[0] += 3600  # past midnight Pacific: Gemini's quota is back; Groq's UTC day goes on
    assert model.complete(PROMPT, "c") == "g2"
    assert store.used_today("gemini") == 1
    assert store.used_today("groq") == 1


def test_budget_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "llm.sqlite"
    store = LLMStore(path)
    assert store.spend("gemini", 1)
    store.close()
    again = LLMStore(path)
    assert not again.spend("gemini", 1)
    assert again.spend("gemini", 0)  # 0 = unlimited
    again.close()


# --------------------------------------------------------------------------- cache
def test_replies_are_cached_per_prompt_version_and_scope() -> None:
    provider, store = FakeProvider("first", "second", "third"), LLMStore()
    chain = (Link("fake", "m", provider),)
    model = LLM(chain, store)
    assert model.complete(PROMPT, "hi") == "first"
    assert model.complete(PROMPT, "hi") == "first"
    assert model.complete(Prompt("test", 2, "system text"), "hi") == "second"
    assert LLM(chain, store, scope="corpus-2").complete(PROMPT, "hi") == "third"
    assert len(provider.calls) == 3


def test_fresh_runs_ask_again_but_keep_the_cache_warm() -> None:
    provider, store = FakeProvider("first", "second"), LLMStore()
    chain = (Link("fake", "m", provider),)
    assert LLM(chain, store).complete(PROMPT, "hi") == "first"
    assert LLM(chain, store, read_cache=False).complete(PROMPT, "hi") == "second"
    assert LLM(chain, store).complete(PROMPT, "hi") == "second"
    assert len(provider.calls) == 2


def test_cache_hit_costs_no_budget_and_old_replies_are_purged() -> None:
    now = [0.0]
    store = LLMStore(clock=lambda: now[0])
    model = LLM((Link("gemini", "m", FakeProvider("x")),), store, budgets={"gemini": 1})
    assert [model.complete(PROMPT, "hi") for _ in range(3)] == ["x", "x", "x"]
    now[0] = 8 * 86_400.0
    assert store.purge(older_than_days=7) == 1
    assert store.purge(older_than_days=7) == 0


def test_cached_reply_that_no_longer_fits_is_asked_again() -> None:
    class Other(BaseModel):
        m: int

    store = LLMStore()
    model = LLM((Link("f", "m", FakeProvider('{"n": 1}', '{"m": 2}')),), store)
    assert model.complete_json(PROMPT, "q", Out).value.n == 1
    assert model.complete_json(PROMPT, "q", Other).value.m == 2
    stale = LLM((Link("f", "m", FakeProvider('{"n": 9}')),), _AlwaysStale())
    assert stale.complete_json(PROMPT, "q", Out).value.n == 9


class _AlwaysStale(LLMStore):
    def get(self, key: str) -> str | None:
        return '{"n": "not a number"}'


# --------------------------------------------------------------------------- JSON
def test_json_is_found_inside_fences_and_prose() -> None:
    done = make(FakeProvider('Sure!\n```json\n{"n": 7}\n```')).complete_json(PROMPT, "q", Out)
    assert (done.value.n, done.provider, done.cached) == (7, "p0", False)


def test_invalid_json_is_repaired_once() -> None:
    provider = FakeProvider('{"n": "secret-from-user"}', '{"n": 2}')
    assert make(provider).complete_json(PROMPT, "q", Out).value.n == 2
    assert "n: Input should be a valid integer" in provider.prompts[1]
    assert "secret-from-user" not in provider.prompts[1]


@pytest.mark.parametrize("junk", ["no json here", "{broken", '{"n": }', '{"x": 1}'])
def test_unrepairable_reply_moves_on_and_is_not_cached(junk: str) -> None:
    store = LLMStore()
    first, second = FakeProvider(junk, junk), FakeProvider('{"n": 3}')
    model = make(first, second, store=store)
    assert model.complete_json(PROMPT, "q", Out).value.n == 3
    assert len(first.calls) == 2
    with pytest.raises(LLMError, match="invalid reply"):
        make(FakeProvider(junk, junk)).complete_json(PROMPT, "q", Out)


# --------------------------------------------------------------------------- records
def test_call_records_carry_no_content() -> None:
    records: list[CallRecord] = []
    model = make(FakeProvider(SERVER_ERROR, '{"n": 1}'), on_call=records.append)
    model.complete_json(PROMPT, "my secret question", Out)
    model.complete_json(PROMPT, "my secret question", Out)
    assert [r.outcome for r in records] == ["error", "ok", "cached"]
    assert records[1].prompt == "test@1"
    assert records[1].tokens_out is not None
    assert "secret" not in repr(records)


# --------------------------------------------------------------------------- providers and settings
def _settings(**over: Any) -> LLMSettings:
    return LLMSettings(_env_file=None, **over)  # type: ignore[call-arg]


def test_build_chain_skips_what_is_not_configured() -> None:
    spec = "gemini:<flash-model>, gemini:g, groq:q, ollama:o:3b, ollama:"
    none = _settings(gemini_api_key=SecretStr(""), groq_api_key=SecretStr(""))
    assert [x.name for x in build_chain(spec, none)] == ["ollama"]
    some = _settings(gemini_api_key=SecretStr("k"), groq_api_key=SecretStr("k"))
    assert [(x.name, x.model) for x in build_chain(spec, some)] == [
        ("gemini", "g"),
        ("groq", "q"),
        ("ollama", "o:3b"),
    ]
    assert build_chain("", none) == ()
    with pytest.raises(LLMError, match="unknown provider"):
        build_chain("closedai:x", none)


def test_loadtest_chain_needs_no_network_and_passes_the_pipeline_contract() -> None:
    """``loadtest:<ms>`` (k6 load tests): a delay, then valid JSON for both prompts."""
    (link,) = build_chain("loadtest:0", _settings())
    assert (link.name, link.model) == ("loadtest", "0ms")
    for question, lang in (("Who gets it?", "en"), ("யாருக்கு கிடைக்கும்?", "ta")):
        call = Call("m", 'keys: "needs_eligibility"', f"<question>{question}</question>")
        # The real schema accepts it, so the load test runs the LLM path, not the fallback.
        qu = UnderstandReply.model_validate_json(link.provider.complete(call).text)
        assert (qu.lang, qu.intent, qu.needs_eligibility) == (lang, "scheme_info", False)
        assert question in (qu.query_en, qu.query_ta)
    en = json.loads(link.provider.complete(Call("m", "You write in English.", "q")).text)
    ta = json.loads(
        link.provider.complete(Call("m", "You write in Tamil (Tamil script).", "q")).text
    )
    assert en["answer_md"].endswith("[1].")
    assert ta["answer_md"].endswith("[1].")
    assert "திட்ட" in ta["answer_md"]


def test_build_llm_per_task_and_kill_switch() -> None:
    chains = {f"{t}_chain": f"ollama:{t}" for t in ("qu", "gen", "judge", "draft")}
    on = _settings(**chains)
    tasks = ("understand", "generate", "judge", "draft_rules")
    assert [build_llm(t, on).primary for t in tasks] == [
        "ollama:qu",
        "ollama:gen",
        "ollama:judge",
        "ollama:draft",
    ]
    assert not build_llm("generate", _settings(llm_enabled=False, **chains)).available


def _provider(response: httpx.Response, seen: list[httpx.Request] | None = None) -> Any:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return response

    return OpenAICompatible(
        "http://x/v1/", SecretStr("KEY"), httpx.MockTransport(handler), {"reasoning_effort": "low"}
    )


def test_openai_compatible_request() -> None:
    seen: list[httpx.Request] = []
    reply = {
        "choices": [{"message": {"content": "{}"}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 2},
    }
    out = _provider(httpx.Response(200, json=reply), seen).complete(Call("m", "sys", "usr", 0.1))
    assert (out.text, out.tokens_in, out.tokens_out) == ("{}", 5, 2)
    body = json.loads(seen[0].content)
    assert str(seen[0].url) == "http://x/v1/chat/completions"
    assert seen[0].headers["authorization"] == "Bearer KEY"
    assert (body["temperature"], body["reasoning_effort"]) == (0.1, "low")
    assert [m["content"] for m in body["messages"]] == ["sys", "usr"]


@pytest.mark.parametrize(
    ("response", "retryable", "wait", "failover"),
    [
        (httpx.Response(429, text="KEY", headers={"retry-after": "7"}), True, 7.0, True),
        (httpx.Response(429, text='{"retryDelay": "37s"}'), True, 37.0, True),
        (httpx.Response(503, text="KEY"), True, None, True),
        (httpx.Response(500, text="KEY"), True, None, False),
        (httpx.Response(401, text="KEY"), False, None, False),
        (httpx.Response(200, json={"choices": []}), False, None, False),
        (
            httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
            True,
            None,
            False,
        ),
        (httpx.Response(200, text="not json"), False, None, False),
    ],
)
def test_provider_errors_never_leak(
    response: httpx.Response, retryable: bool, wait: float | None, failover: bool
) -> None:
    with pytest.raises(ProviderError) as exc:
        _provider(response).complete(Call("m", "sys", "usr"))
    assert (exc.value.retryable, exc.value.retry_after) == (retryable, wait)
    assert exc.value.failover == failover
    assert "KEY" not in str(exc.value)


def test_timeouts_fail_over_and_connection_errors_retry() -> None:
    def slow(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    p = OpenAICompatible("http://x", SecretStr(""), httpx.MockTransport(slow))
    with pytest.raises(ProviderError, match="ReadTimeout") as exc:
        p.complete(Call("m", "s", "u"))
    assert (exc.value.retryable, exc.value.failover) == (True, True)
    p = OpenAICompatible("http://x", SecretStr(""), httpx.MockTransport(down))
    with pytest.raises(ProviderError, match="ConnectError") as exc:
        p.complete(Call("m", "s", "u"))
    assert (exc.value.retryable, exc.value.failover) == (True, False)


@pytest.mark.parametrize("name", ["rule_draft", "understand", "answer"])
def test_prompt_files_are_versioned(name: str) -> None:
    prompt = load_prompt(name)
    assert prompt.version >= 1
    assert "prompt_version" not in prompt.text


def test_prompt_fill_leaves_json_braces_alone() -> None:
    assert Prompt("t", 1, 'in {{lang}}: {"a": {lang}}').fill(lang="ta").text == (
        'in ta: {"a": {lang}}'
    )
