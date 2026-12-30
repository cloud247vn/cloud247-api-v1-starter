#!/usr/bin/env python3
"""Minimal Cloud247 REST API v1 client and HMAC-SHA256 webhook verifier."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import os
import sys
import time
import uuid
from typing import Any

ALLOWED_VM_ACTIONS = frozenset({"start", "restart", "power-off"})


class Cloud247Client:
    """Backend-only client for https://api.cloud247.vn/v1."""

    def __init__(
        self,
        token: str,
        base_url: str = "https://api.cloud247.vn/v1",
        currency: str = "VND",
        timeout: float = 15.0,
    ) -> None:
        import requests  # type: ignore

        if not token:
            raise ValueError("API token must not be empty")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "X-Currency": currency,
            }
        )

    def list_products(self) -> dict[str, Any]:
        resp = self.session.get(f"{self.base_url}/catalog/products", timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def list_services(self) -> dict[str, Any]:
        resp = self.session.get(f"{self.base_url}/services", timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()

    def create_order_quote(self, payload: dict[str, Any]) -> dict[str, Any]:
        resp = self.session.post(
            f"{self.base_url}/order-quotes",
            json=payload,
            headers={"Accept-Language": "vi"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def create_order(
        self,
        payload: dict[str, Any],
        quote_fingerprint: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        resp = self.session.post(
            f"{self.base_url}/orders",
            json=payload,
            headers={
                "Quote-Fingerprint": quote_fingerprint,
                "Idempotency-Key": idempotency_key,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def control_service(
        self,
        service_id: int | str,
        action: str,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        if action not in ALLOWED_VM_ACTIONS:
            raise ValueError(f"Unsupported action '{action}'. Expected one of: {sorted(ALLOWED_VM_ACTIONS)}")
        headers = {"Idempotency-Key": idempotency_key or f"vm-{action}-{service_id}-{uuid.uuid4()}"}
        resp = self.session.post(
            f"{self.base_url}/services/{service_id}/actions/{action}",
            headers=headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def create_console_session(self, service_id: int | str) -> dict[str, Any]:
        resp = self.session.post(
            f"{self.base_url}/services/{service_id}/maintenance/console-sessions",
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def update_proxy_acl(
        self,
        service_id: int | str,
        username: str,
        allowed_cidrs: list[str],
        new_password: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"username": username, "allowed_cidrs": allowed_cidrs}
        if new_password:
            payload["new_password"] = new_password
        headers = {"Idempotency-Key": idempotency_key or f"acl-{service_id}-{uuid.uuid4()}"}
        resp = self.session.post(
            f"{self.base_url}/services/{service_id}/proxy/access-configurations",
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def rotate_proxy_ip(
        self,
        service_id: int | str,
        accepted_quote: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload = {"accepted_quote": accepted_quote} if accepted_quote else {}
        headers = {"Idempotency-Key": idempotency_key or f"rot-{service_id}-{uuid.uuid4()}"}
        resp = self.session.post(
            f"{self.base_url}/services/{service_id}/proxy/rotations",
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()


def verify_webhook_signature(
    raw_body: bytes,
    timestamp_header: str,
    signature_header: str,
    webhook_secret: str,
    max_skew_seconds: int = 300,
    now_epoch: int | None = None,
) -> bool:
    """Verify Cloud247 HMAC-SHA256 webhook signature on exact raw HTTP body."""
    try:
        ts = int(timestamp_header)
    except (TypeError, ValueError):
        return False

    current = int(time.time()) if now_epoch is None else int(now_epoch)
    if abs(current - ts) > max_skew_seconds:
        return False

    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    expected_hex = hmac.new(
        webhook_secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()
    provided_hex = (signature_header or "").removeprefix("sha256=").strip()
    return hmac.compare_digest(expected_hex, provided_hex)


def run_self_test() -> int:
    """Run offline unit checks for verify_webhook_signature()."""
    test_secret = "unit-test-only-signing-key"
    test_body = b'{"event":"service.provisioned","service_id":2048}'
    fixed_now = 1798600000
    ts_str = str(fixed_now)
    valid_sig = hmac.new(
        test_secret.encode("utf-8"),
        f"{ts_str}.".encode("utf-8") + test_body,
        hashlib.sha256,
    ).hexdigest()

    checks = [
        ("valid_raw_hex", verify_webhook_signature(test_body, ts_str, valid_sig, test_secret, now_epoch=fixed_now) is True),
        ("valid_prefixed", verify_webhook_signature(test_body, ts_str, f"sha256={valid_sig}", test_secret, now_epoch=fixed_now) is True),
        ("invalid_sig", verify_webhook_signature(test_body, ts_str, "0" * 64, test_secret, now_epoch=fixed_now) is False),
        ("tampered_body", verify_webhook_signature(b'{"event":"tampered"}', ts_str, valid_sig, test_secret, now_epoch=fixed_now) is False),
        ("expired_ts", verify_webhook_signature(test_body, str(fixed_now - 301), valid_sig, test_secret, now_epoch=fixed_now) is False),
        ("bad_ts_format", verify_webhook_signature(test_body, "invalid-ts", valid_sig, test_secret, now_epoch=fixed_now) is False),
    ]
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if failed:
        print(f"SELF_TEST FAILED: {', '.join(failed)}", file=sys.stderr)
        return 1
    print("SELF_TEST PASS (6/6)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Cloud247 REST API v1 client helper.")
    parser.add_argument("--self-test", action="store_true", help="Run offline HMAC webhook verification self-test")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    token = os.environ.get("CLOUD247_API_TOKEN", "")
    if not token:
        print("Set CLOUD247_API_TOKEN or run with --self-test", file=sys.stderr)
        return 1

    client = Cloud247Client(token)
    services = client.list_services()
    print(f"Loaded services payload keys: {list(services.keys())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
