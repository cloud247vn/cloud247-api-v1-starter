#!/usr/bin/env python3
"""Inspect direct or proxied exit IP via Cloud247 public telemetry endpoint."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any

CHECK_IP_URL = "https://cloud247.vn/api/check-ip.php"


def inspect_exit_ip(proxy_url: str | None = None, timeout: float = 10.0) -> dict[str, Any]:
    """Fetch JSON telemetry from Cloud247's Hanoi origin check-ip endpoint."""
    try:
        import requests  # type: ignore

        proxies = {"http": proxy_url, "https": proxy_url} if proxy_url else None
        resp = requests.get(
            CHECK_IP_URL,
            proxies=proxies,
            headers={"Accept": "application/json"},
            timeout=timeout,
        )
        resp.raise_for_status()
        return resp.json()
    except ImportError:
        if proxy_url:
            raise RuntimeError(
                "Proxy support requires 'requests' (and 'PySocks' for socks5h://). "
                "Install with: python3 -m pip install -r requirements.txt"
            )
        req = urllib.request.Request(
            CHECK_IP_URL,
            headers={"Accept": "application/json", "User-Agent": "cloud247-api-v1-starter/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check public IPv4/IPv6, PTR, ISP, ASN and networkType via Cloud247."
    )
    parser.add_argument(
        "--proxy",
        default=None,
        help="Optional proxy URL, e.g. http://user:pass@host:port or socks5h://user:pass@host:port",
    )
    parser.add_argument("--timeout", type=float, default=10.0, help="Request timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Print raw JSON output")
    args = parser.parse_args()

    try:
        info = inspect_exit_ip(proxy_url=args.proxy, timeout=args.timeout)
    except (RuntimeError, OSError, ValueError, urllib.error.URLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    geo = info.get("geo") or {}
    print(
        f"IP={info.get('ip')} ({info.get('version')}) | "
        f"PTR={info.get('hostname')} | "
        f"ISP={geo.get('isp')} | "
        f"ASN={geo.get('asn')} | "
        f"Type={geo.get('networkType')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
