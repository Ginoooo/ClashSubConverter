from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from .config import AppConfig
from .fetcher import FetchOptions, build_session, fetch_subscription, redact_url
from .parser import ParseError, build_provider_yaml, parse_subscription_to_proxies, validate_proxies


@dataclass(slots=True)
class LastSuccess:
    yaml_text: str
    updated_at: datetime
    nodes: int


@dataclass(slots=True)
class ConvertResult:
    yaml_text: str
    source_url_masked: str
    nodes: int
    warnings: list[str]
    used_fallback: bool


class SubscriptionService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.session = build_session(
            FetchOptions(
                user_agent=config.subscription.user_agent,
                timeout_seconds=config.subscription.timeout_seconds,
                retries=config.subscription.retries,
            )
        )
        self.last_success: LastSuccess | None = None
        self.last_error: str = ""
        self._lock = Lock()

    def convert(self, source_url: str) -> ConvertResult:
        source_url_masked = redact_url(source_url)
        try:
            raw = fetch_subscription(
                session=self.session,
                url=source_url,
                timeout_seconds=self.config.subscription.timeout_seconds,
            )
            proxies = parse_subscription_to_proxies(raw)
            valid, warnings = validate_proxies(
                proxies,
                drop_invalid_nodes=self.config.validation.drop_invalid_nodes,
            )
            yaml_text = build_provider_yaml(valid)
            self._persist_optional(yaml_text)
            self._update_last_success(yaml_text=yaml_text, nodes=len(valid))
            self.last_error = ""
            return ConvertResult(
                yaml_text=yaml_text,
                source_url_masked=source_url_masked,
                nodes=len(valid),
                warnings=warnings,
                used_fallback=False,
            )
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            logging.exception("convert failed for source=%s", source_url_masked)
            if self.config.output.fallback_last_success and self.last_success is not None:
                return ConvertResult(
                    yaml_text=self.last_success.yaml_text,
                    source_url_masked=source_url_masked,
                    nodes=self.last_success.nodes,
                    warnings=[f"upstream failed, returned cached result: {self.last_error}"],
                    used_fallback=True,
                )
            raise

    def health(self) -> dict[str, object]:
        with self._lock:
            updated_at = (
                self.last_success.updated_at.astimezone(timezone.utc).isoformat()
                if self.last_success is not None
                else None
            )
            nodes = self.last_success.nodes if self.last_success is not None else 0
            return {
                "ok": True,
                "last_success_at_utc": updated_at,
                "last_success_nodes": nodes,
                "last_error": self.last_error,
            }

    def _persist_optional(self, yaml_text: str) -> None:
        if not self.config.output.write_to_file:
            return
        output_path = Path(self.config.output.output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = output_path.with_suffix(output_path.suffix + ".tmp")
        temp_path.write_text(yaml_text, encoding="utf-8")
        temp_path.replace(output_path)

    def _update_last_success(self, yaml_text: str, nodes: int) -> None:
        with self._lock:
            self.last_success = LastSuccess(
                yaml_text=yaml_text,
                updated_at=datetime.now(timezone.utc),
                nodes=nodes,
            )
