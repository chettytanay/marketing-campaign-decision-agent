"""Provider-independent LLM client with retries, vision support, and token tracking."""

from __future__ import annotations

import json
import random
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from .config import AgentConfig


class LLMError(RuntimeError):
    """Raised when an LLM request fails permanently."""


@dataclass
class ModelUsage:
    provider: str
    model: str
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0
    estimated_cost_usd: float = 0.0
    errors: int = 0


class UsageTracker:
    """Thread-safe accumulator for API calls, tokens, and estimated costs."""

    def __init__(self, config: AgentConfig) -> None:
        self._config = config
        self._lock = threading.Lock()
        self._by_model: Dict[str, ModelUsage] = {}

    def record(
        self,
        provider: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        total_tokens: int = 0,
        cached_tokens: int = 0,
        error: bool = False,
    ) -> None:
        in_price, out_price = self._config.get_model_prices(model)
        cost = (prompt_tokens / 1_000_000.0) * in_price + (
            completion_tokens / 1_000_000.0
        ) * out_price
        with self._lock:
            key = f"{provider}::{model}"
            if key not in self._by_model:
                self._by_model[key] = ModelUsage(provider=provider, model=model)
            u = self._by_model[key]
            u.calls += 1
            u.prompt_tokens += int(prompt_tokens or 0)
            u.completion_tokens += int(completion_tokens or 0)
            u.total_tokens += int(total_tokens or (prompt_tokens + completion_tokens))
            u.cached_tokens += int(cached_tokens or 0)
            u.estimated_cost_usd += cost
            if error:
                u.errors += 1

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            models = [asdict(u) for u in self._by_model.values()]
        totals = {
            "calls": sum(m["calls"] for m in models),
            "prompt_tokens": sum(m["prompt_tokens"] for m in models),
            "completion_tokens": sum(m["completion_tokens"] for m in models),
            "total_tokens": sum(m["total_tokens"] for m in models),
            "cached_tokens": sum(m["cached_tokens"] for m in models),
            "estimated_cost_usd": round(sum(m["estimated_cost_usd"] for m in models), 6),
            "errors": sum(m["errors"] for m in models),
        }
        return {"models": models, "totals": totals}

    def merge_from_file(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return
        with self._lock:
            for m in data.get("models", []):
                key = f"{m['provider']}::{m['model']}"
                if key not in self._by_model:
                    self._by_model[key] = ModelUsage(**m)
                else:
                    u = self._by_model[key]
                    u.calls += m.get("calls", 0)
                    u.prompt_tokens += m.get("prompt_tokens", 0)
                    u.completion_tokens += m.get("completion_tokens", 0)
                    u.total_tokens += m.get("total_tokens", 0)
                    u.cached_tokens += m.get("cached_tokens", 0)
                    u.estimated_cost_usd += m.get("estimated_cost_usd", 0.0)
                    u.errors += m.get("errors", 0)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        snap = self.snapshot()
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(snap, indent=2), encoding="utf-8")
        tmp.replace(path)


class LLMClient:
    """OpenAI-compatible and Anthropic HTTP client with exponential backoff."""

    def __init__(self, config: AgentConfig, tracker: Optional[UsageTracker] = None) -> None:
        self.config = config
        self.tracker = tracker or UsageTracker(config)
        self._session_local = threading.local()

    def _get_session(self) -> requests.Session:
        sess = getattr(self._session_local, "session", None)
        if sess is None:
            sess = requests.Session()
            self._session_local.session = sess
        return sess

    def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        target_model = model or self.config.reasoning_model
        if self.config.provider == "anthropic":
            return self._anthropic_completion(
                messages=messages,
                tools=tools,
                model=target_model,
                max_tokens=max_tokens or self.config.max_tokens,
                temperature=self.config.temperature if temperature is None else temperature,
            )
        return self._openai_compat_completion(
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            model=target_model,
            max_tokens=max_tokens or self.config.max_tokens,
            temperature=self.config.temperature if temperature is None else temperature,
        )

    def _openai_compat_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
        max_tokens: int,
        temperature: float,
        tool_choice: Optional[Any] = None,
    ) -> Dict[str, Any]:
        if not self.config.api_key:
            raise LLMError(
                "No API key configured. Set OPENAI_API_KEY (or TOKENHARBOR_API_KEY) in environment."
            )
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto" if tool_choice is None else tool_choice

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "hackerrank-orchestrate-agent/1.0",
        }
        last_err: Optional[Exception] = None
        for attempt in range(self.config.max_retries + 1):
            try:
                resp = self._get_session().post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=self.config.timeout_sec,
                )
                if resp.status_code in (429, 500, 502, 503, 504):
                    retry_after = resp.headers.get("Retry-After")
                    wait_hint = None
                    if retry_after:
                        try:
                            wait_hint = min(180.0, max(1.0, float(retry_after)))
                        except ValueError:
                            wait_hint = None
                    err = LLMError(f"Transient HTTP {resp.status_code}: {resp.text[:250]}")
                    setattr(err, "retry_after", wait_hint)
                    raise err
                if resp.status_code >= 400:
                    self.tracker.record(self.config.provider, model, error=True)
                    raise LLMError(f"HTTP {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                choice = data["choices"][0]
                msg = choice["message"]
                usage = data.get("usage", {})
                prompt_tok = int(usage.get("prompt_tokens", 0) or 0)
                comp_tok = int(usage.get("completion_tokens", 0) or 0)
                tot_tok = int(usage.get("total_tokens", prompt_tok + comp_tok) or 0)
                cached_tok = int(
                    (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0
                )
                content = msg.get("content") or ""
                tool_calls = msg.get("tool_calls") or []
                if not content and not tool_calls and attempt < self.config.max_retries:
                    raise LLMError("Empty assistant message without tool_calls")
                self.tracker.record(
                    self.config.provider,
                    model,
                    prompt_tokens=prompt_tok,
                    completion_tokens=comp_tok,
                    total_tokens=tot_tok,
                    cached_tokens=cached_tok,
                )
                return {
                    "content": content,
                    "tool_calls": tool_calls,
                    "finish_reason": choice.get("finish_reason"),
                    "usage": {
                        "prompt_tokens": prompt_tok,
                        "completion_tokens": comp_tok,
                        "total_tokens": tot_tok,
                        "cached_tokens": cached_tok,
                    },
                    "model": model,
                }
            except (requests.RequestException, KeyError, ValueError, LLMError) as exc:
                last_err = exc
                if isinstance(exc, LLMError) and "HTTP 40" in str(exc) and "429" not in str(exc):
                    raise
                if attempt >= self.config.max_retries:
                    self.tracker.record(self.config.provider, model, error=True)
                    raise LLMError(f"LLM call failed after retries: {exc}") from exc
                hint = getattr(exc, "retry_after", None)
                if hint is not None:
                    sleep_s = float(hint) + random.uniform(0.5, 2.5)
                else:
                    sleep_s = min(45.0, (2 ** attempt) + random.uniform(0.3, 1.5))
                time.sleep(sleep_s)
        raise LLMError(f"LLM call failed: {last_err}")

    def _anthropic_completion(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]],
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> Dict[str, Any]:
        if not self.config.anthropic_api_key:
            raise LLMError("ANTHROPIC_API_KEY not configured.")
        url = self.config.anthropic_base_url.rstrip("/") + "/v1/messages"
        system_parts: List[str] = []
        anth_msgs: List[Dict[str, Any]] = []
        for m in messages:
            if m["role"] == "system":
                system_parts.append(str(m["content"]))
            elif m["role"] == "tool":
                anth_msgs.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": m.get("tool_call_id", "tool_0"),
                                "content": str(m["content"]),
                            }
                        ],
                    }
                )
            else:
                anth_msgs.append({"role": m["role"], "content": m["content"]})
        payload: Dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": anth_msgs,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        if tools:
            payload["tools"] = [
                {
                    "name": t["function"]["name"],
                    "description": t["function"].get("description", ""),
                    "input_schema": t["function"].get("parameters", {"type": "object"}),
                }
                for t in tools
            ]
        headers = {
            "x-api-key": self.config.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        resp = self._get_session().post(
            url, json=payload, headers=headers, timeout=self.config.timeout_sec
        )
        if resp.status_code >= 400:
            self.tracker.record("anthropic", model, error=True)
            raise LLMError(f"Anthropic HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        text_blocks: List[str] = []
        tool_calls: List[Dict[str, Any]] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text_blocks.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(
                    {
                        "id": block["id"],
                        "type": "function",
                        "function": {
                            "name": block["name"],
                            "arguments": json.dumps(block.get("input", {})),
                        },
                    }
                )
        usage = data.get("usage", {})
        in_tok = int(usage.get("input_tokens", 0) or 0)
        out_tok = int(usage.get("output_tokens", 0) or 0)
        self.tracker.record(
            "anthropic",
            model,
            prompt_tokens=in_tok,
            completion_tokens=out_tok,
            total_tokens=in_tok + out_tok,
        )
        return {
            "content": "\n".join(text_blocks),
            "tool_calls": tool_calls,
            "finish_reason": data.get("stop_reason"),
            "usage": {
                "prompt_tokens": in_tok,
                "completion_tokens": out_tok,
                "total_tokens": in_tok + out_tok,
                "cached_tokens": 0,
            },
            "model": model,
        }
