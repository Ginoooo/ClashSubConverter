from __future__ import annotations

import base64

from src.clash_subconverter.parser import parse_subscription_to_proxies, validate_proxies


def test_parse_yaml_list_payload() -> None:
    payload = """
- name: NodeA
  type: vless
  server: a.example.com
  port: 443
  uuid: 11111111-1111-1111-1111-111111111111
"""
    proxies = parse_subscription_to_proxies(payload)
    assert len(proxies) == 1
    assert proxies[0]["type"] == "vless"


def test_parse_base64_yaml_payload() -> None:
    raw = """
proxies:
  - name: NodeB
    type: vmess
    server: b.example.com
    port: 443
    uuid: 22222222-2222-2222-2222-222222222222
""".strip()
    encoded = base64.b64encode(raw.encode("utf-8")).decode("utf-8")
    proxies = parse_subscription_to_proxies(encoded)
    assert len(proxies) == 1
    assert proxies[0]["name"] == "NodeB"


def test_validate_proxies_drop_invalid() -> None:
    proxies = [
        {"name": "ok", "type": "vless", "server": "c.example.com", "port": 443},
        {"name": "bad", "type": "vless", "server": "d.example.com"},
    ]
    valid, warnings = validate_proxies(proxies, drop_invalid_nodes=True)
    assert len(valid) == 1
    assert len(warnings) == 1
