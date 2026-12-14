import itertools
import os
import time

from openai import OpenAI

from . import config

# Mistral tokenizers reject chat_template kwargs; set MADEF_NO_THINK_KWARG=1 for them
_EXTRA = {} if os.environ.get("MADEF_NO_THINK_KWARG") else {"chat_template_kwargs": {"enable_thinking": False}}
_client = OpenAI(base_url=config.BASE_URL, api_key="local", timeout=600)
# MADEF_BASE_URLS="url1,url2,...": spread calls over several servers (round robin); used for bulk judging
_URLS = [u for u in os.environ.get("MADEF_BASE_URLS", "").split(",") if u]
_pool = itertools.cycle([OpenAI(base_url=u, api_key="local", timeout=600) for u in _URLS]) if _URLS else None


def complete_json_usage(system: str, user: str, schema: dict, seed: int, name: str = "out") -> tuple[str, dict]:
    """Ask the local model for JSON constrained to `schema`. Returns (raw text, usage) where usage holds
    prompt_tokens, completion_tokens and seconds (wall time of this one call)."""
    t = time.perf_counter()
    client = next(_pool) if _pool else _client
    resp = client.chat.completions.create(
        model=config.MODEL,
        temperature=config.TEMPERATURE,
        seed=seed,
        max_tokens=6000,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_schema", "json_schema": {"name": name, "schema": schema}},
        extra_body=_EXTRA,
    )
    u = resp.usage
    usage = {"calls": 1, "prompt_tokens": u.prompt_tokens if u else 0, "completion_tokens": u.completion_tokens if u else 0,
             "seconds": round(time.perf_counter() - t, 3)}
    return resp.choices[0].message.content or "", usage


def complete_json(system: str, user: str, schema: dict, seed: int, name: str = "out") -> str:
    return complete_json_usage(system, user, schema, seed, name)[0]


def add_usage(total: dict, u: dict) -> dict:
    for k in ("calls", "prompt_tokens", "completion_tokens", "seconds"):
        total[k] = round(total.get(k, 0) + u.get(k, 0), 3)
    return total
