from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 25500


@dataclass(slots=True)
class SubscriptionConfig:
    default_url: str = ""
    user_agent: str = "Clash-verge"
    timeout_seconds: int = 15
    retries: int = 2


@dataclass(slots=True)
class OutputConfig:
    write_to_file: bool = False
    output_path: str = "./proxy-providers/airport.yaml"
    fallback_last_success: bool = True


@dataclass(slots=True)
class ValidationConfig:
    drop_invalid_nodes: bool = True


@dataclass(slots=True)
class AppConfig:
    server: ServerConfig
    subscription: SubscriptionConfig
    output: OutputConfig
    validation: ValidationConfig


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config file must be a mapping: {path}")
    return data


def _get_nested(data: dict[str, Any], *keys: str, default: Any) -> Any:
    cur: Any = data
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def load_config() -> AppConfig:
    cfg_file = Path(os.getenv("CSC_CONFIG_FILE", "config.yaml"))
    raw = _read_yaml(cfg_file)

    server = ServerConfig(
        host=os.getenv("CSC_HOST", _get_nested(raw, "server", "host", default="0.0.0.0")),
        port=int(os.getenv("CSC_PORT", _get_nested(raw, "server", "port", default=25500))),
    )

    subscription = SubscriptionConfig(
        default_url=os.getenv(
            "CSC_DEFAULT_URL", _get_nested(raw, "subscription", "default_url", default="")
        ),
        user_agent=os.getenv(
            "CSC_USER_AGENT", _get_nested(raw, "subscription", "user_agent", default="Clash-verge")
        ),
        timeout_seconds=int(
            os.getenv(
                "CSC_TIMEOUT_SECONDS", _get_nested(raw, "subscription", "timeout_seconds", default=15)
            )
        ),
        retries=int(os.getenv("CSC_RETRIES", _get_nested(raw, "subscription", "retries", default=2))),
    )

    output = OutputConfig(
        write_to_file=_env_bool(
            "CSC_WRITE_TO_FILE", _get_nested(raw, "output", "write_to_file", default=False)
        ),
        output_path=os.getenv(
            "CSC_OUTPUT_PATH", _get_nested(raw, "output", "output_path", default="./proxy-providers/airport.yaml")
        ),
        fallback_last_success=_env_bool(
            "CSC_FALLBACK_LAST_SUCCESS",
            _get_nested(raw, "output", "fallback_last_success", default=True),
        ),
    )

    validation = ValidationConfig(
        drop_invalid_nodes=_env_bool(
            "CSC_DROP_INVALID_NODES",
            _get_nested(raw, "validation", "drop_invalid_nodes", default=True),
        )
    )

    return AppConfig(server=server, subscription=subscription, output=output, validation=validation)
