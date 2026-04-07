from __future__ import annotations

import base64
from typing import Any

import yaml


class ParseError(RuntimeError):
    pass


def _try_yaml_to_proxies(text: str) -> list[dict[str, Any]] | None:
    try:
        parsed = yaml.safe_load(text)
    except yaml.YAMLError:
        return None

    if isinstance(parsed, list):
        proxies = [item for item in parsed if isinstance(item, dict)]
        return proxies if proxies else None

    if isinstance(parsed, dict) and isinstance(parsed.get("proxies"), list):
        proxies = [item for item in parsed["proxies"] if isinstance(item, dict)]
        return proxies if proxies else None

    return None


def _base64_candidates(text: str) -> list[str]:
    raw = "".join(text.strip().split())
    if not raw:
        return []

    candidates = [raw]
    std_padding = (4 - len(raw) % 4) % 4
    if std_padding:
        candidates.append(raw + ("=" * std_padding))
    return list(dict.fromkeys(candidates))


def _decode_base64(text: str, url_safe: bool) -> str | None:
    for candidate in _base64_candidates(text):
        try:
            decoder = base64.urlsafe_b64decode if url_safe else base64.b64decode
            out = decoder(candidate.encode("utf-8"))
            return out.decode("utf-8", errors="strict")
        except Exception:
            continue
    return None


def parse_subscription_to_proxies(text: str) -> list[dict[str, Any]]:
    direct = _try_yaml_to_proxies(text)
    if direct is not None:
        return direct

    for url_safe in (False, True):
        decoded = _decode_base64(text, url_safe=url_safe)
        if not decoded:
            continue
        parsed = _try_yaml_to_proxies(decoded)
        if parsed is not None:
            return parsed

    raise ParseError("Unsupported subscription payload: expected YAML list/dict or base64-encoded YAML")


def validate_proxies(
    proxies: list[dict[str, Any]],
    drop_invalid_nodes: bool,
) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    required = ("name", "type", "server", "port")
    valid: list[dict[str, Any]] = []

    for idx, node in enumerate(proxies):
        missing = [field for field in required if field not in node or node[field] in (None, "")]
        if missing:
            msg = f"node[{idx}] missing required fields: {', '.join(missing)}"
            warnings.append(msg)
            if drop_invalid_nodes:
                continue
        valid.append(node)

    return valid, warnings


def build_provider_yaml(proxies: list[dict[str, Any]]) -> str:
    payload = {"proxies": proxies}
    return yaml.safe_dump(
        payload,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )
