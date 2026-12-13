"""Provider-independent configuration and path settings."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Tuple

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


# Default pricing in USD per 1M tokens (input, output)
DEFAULT_MODEL_PRICING: Dict[str, Tuple[float, float]] = {
    "muse-ember-1.1:free": (0.0, 0.0),
    "deepseek-v4.1-flash:free": (0.0, 0.0),
    "deepseek-v4-flash:free": (0.0, 0.0),
    "mimo-v2.5:free": (0.0, 0.0),
    "mimo-v2.6-flash:free": (0.0, 0.0),
    "muse-ember": (0.10, 0.50),
    "gemini-4-neon": (0.50, 2.00),
    "gemini-4-neon-fast": (0.20, 0.80),
    "gpt-6.2-astra": (1.50, 6.00),
    "claude-sonnet-5": (3.00, 15.00),
}


@dataclass
class AgentConfig:
    """Runtime configuration resolved from environment variables."""

    repo_root: Path = field(default_factory=lambda: Path(__file__).resolve().parents[2])
    provider: str = "openai_compat"
    base_url: str = ""
    api_key: str = ""
    anthropic_base_url: str = ""
    anthropic_api_key: str = ""
    reasoning_model: str = "muse-ember-1.1:free"
    vision_model: str = "muse-ember-1.1:free"
    fast_model: str = "muse-ember-1.1:free"
    max_tokens: int = 4096
    temperature: float = 0.0
    timeout_sec: int = 90
    max_retries: int = 6
    max_tool_turns: int = 12
    input_price_override: float | None = None
    output_price_override: float | None = None

    @property
    def code_dir(self) -> Path:
        return self.repo_root / "code"

    @property
    def dataset_dir(self) -> Path:
        return self.repo_root / "dataset"

    @property
    def cache_dir(self) -> Path:
        return self.code_dir / "cache"

    @property
    def traces_dir(self) -> Path:
        return self.code_dir / "traces"

    @property
    def evaluation_dir(self) -> Path:
        return self.code_dir / "evaluation"

    def ensure_dirs(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.traces_dir.mkdir(parents=True, exist_ok=True)
        self.evaluation_dir.mkdir(parents=True, exist_ok=True)

    def get_model_prices(self, model: str) -> Tuple[float, float]:
        if self.input_price_override is not None and self.output_price_override is not None:
            return (self.input_price_override, self.output_price_override)
        if model in DEFAULT_MODEL_PRICING:
            return DEFAULT_MODEL_PRICING[model]
        if model.endswith(":free"):
            return (0.0, 0.0)
        return (0.0, 0.0)

    @classmethod
    def from_env(cls, repo_root: Path | None = None) -> "AgentConfig":
        root = repo_root or Path(__file__).resolve().parents[2]
        if load_dotenv is not None:
            env_path = root / ".env"
            code_env = root / "code" / ".env"
            if code_env.exists():
                load_dotenv(code_env, override=False)
            elif env_path.exists():
                load_dotenv(env_path, override=False)

        provider = os.environ.get("LLM_PROVIDER", "openai_compat").strip().lower()
        base_url = (
            os.environ.get("OPENAI_BASE_URL")
            or os.environ.get("OPENAI_API_BASE")
            or "https://tokenharbor.ai/v1"
        ).strip()
        api_key = (
            os.environ.get("OPENAI_API_KEY")
            or os.environ.get("TOKENHARBOR_API_KEY")
            or ""
        ).strip()
        anth_base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").strip()
        anth_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()

        reasoning_model = os.environ.get("LLM_MODEL", "muse-ember-1.1:free").strip()
        vision_model = os.environ.get("VISION_MODEL", reasoning_model).strip()
        fast_model = os.environ.get("FAST_MODEL", reasoning_model).strip()

        in_ov = os.environ.get("LLM_INPUT_PRICE_PER_1M")
        out_ov = os.environ.get("LLM_OUTPUT_PRICE_PER_1M")

        cfg = cls(
            repo_root=root,
            provider=provider,
            base_url=base_url,
            api_key=api_key,
            anthropic_base_url=anth_base,
            anthropic_api_key=anth_key,
            reasoning_model=reasoning_model,
            vision_model=vision_model,
            fast_model=fast_model,
            max_tokens=int(os.environ.get("LLM_MAX_TOKENS", "4096")),
            temperature=float(os.environ.get("LLM_TEMPERATURE", "0.0")),
            timeout_sec=int(os.environ.get("LLM_TIMEOUT_SEC", "90")),
            max_retries=int(os.environ.get("LLM_MAX_RETRIES", "6")),
            max_tool_turns=int(os.environ.get("LLM_MAX_TOOL_TURNS", "12")),
            input_price_override=float(in_ov) if in_ov else None,
            output_price_override=float(out_ov) if out_ov else None,
        )
        cfg.ensure_dirs()
        return cfg
