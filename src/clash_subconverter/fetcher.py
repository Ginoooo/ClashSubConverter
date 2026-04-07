from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


@dataclass(slots=True)
class FetchOptions:
    user_agent: str
    timeout_seconds: int
    retries: int


def build_session(options: FetchOptions) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=max(options.retries, 0),
        connect=max(options.retries, 0),
        read=max(options.retries, 0),
        backoff_factor=0.3,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": options.user_agent})
    return session


def fetch_subscription(session: requests.Session, url: str, timeout_seconds: int) -> str:
    response = session.get(url, timeout=timeout_seconds)
    response.raise_for_status()
    response.encoding = response.encoding or "utf-8"
    return response.text


def redact_url(url: str) -> str:
    parts = urlsplit(url)
    if not parts.query:
        return url

    masked_items = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in {"token", "key", "password", "pass", "auth", "secret"}:
            masked_items.append((key, "***"))
        else:
            masked_items.append((key, value))

    masked_query = urlencode(masked_items)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, masked_query, parts.fragment))
