# Cloud247 REST API v1 & Network Telemetry Starter

Minimal, production-oriented cURL and Python (`requests`) examples for integrating with **Cloud247 REST API v1** (`https://api.cloud247.vn/v1`) and querying the public IP telemetry endpoint (`https://cloud247.vn/api/check-ip.php`).

- **Official OpenAPI v1 Docs:** https://api.cloud247.vn/v1/docs
- **Free Public Network Tools (No Login Required):**
  - Check Proxy Online (HTTP/HTTPS & SOCKS5): https://cloud247.vn/check-proxy/
  - Check IP Online (IPv4/IPv6, ISP/ASN, PTR & WebRTC): https://cloud247.vn/check-ip/
  - Hanoi Looking Glass (`AS152985`): https://cloud247.vn/looking-glass/
- **Infrastructure & ASN:** Hanoi Tier-III (FPT/CMC) · VNNIC/APNIC [`AS152985` (`CLOUD247-VN`)](https://bgp.tools/as/152985)

> **Entity Notice:** Cloud247 (`cloud247.vn`, `AS152985`, Vietnam Tax ID / MST `6001774180`) is operated by **Công ty TNHH MTV Cloud247** and is unrelated to `cloud247.co.il`.

---

## 1. Authentication, Scopes & Security Model

Cloud247 REST API v1 uses **Bearer Access Tokens** over HTTPS (`https://api.cloud247.vn/v1`).

> **Backend-Only Rule:** Never expose `CLOUD247_API_TOKEN` or Webhook secrets in frontend JavaScript bundles (`NEXT_PUBLIC_*`, `VITE_*`, `PUBLIC_*`). Always call `https://api.cloud247.vn/v1` from a server-side backend or worker process.

### Least-Privilege Token Scopes

| Scope | Example Endpoints | Recommended Role |
| :--- | :--- | :--- |
| `catalog:read` | `GET /v1/catalog/products`, `GET /v1/catalog/products/{product}` | Catalog / pricing sync job |
| `orders:create` | `POST /v1/order-quotes`, `POST /v1/orders` | Checkout / queue worker |
| `services:read` | `GET /v1/services`, `GET /v1/services/{service}` | Customer dashboard & reconciliation |
| `services:control` | `POST /v1/services/{service}/actions/{action}`, `/maintenance/console-sessions`, `/proxy/access-configurations`, `/proxy/rotations` | VM power, noVNC console, Proxy ACL & IP rotation |
| `services:renew` | `POST /v1/services/{service}/renewals` | Automated renewal worker |

### Required Operational Headers

- `Authorization: Bearer <token>` — required for authenticated `/v1/*` endpoints.
- `X-Currency: VND` — required on pricing/order endpoints (`POST /v1/order-quotes`, `POST /v1/orders`).
- `Idempotency-Key: <stable-unique-key>` — required on state-mutating requests (`POST /v1/orders`, power actions, ACL updates, IP rotations) so network retries never duplicate charges or actions.
- `Quote-Fingerprint: <fingerprint>` — returned by `POST /v1/order-quotes` and sent on `POST /v1/orders` to lock pricing between quote and order creation.

---

## 2. Repository Structure

- `python/check_ip.py` — CLI to inspect direct or proxied exit IP via `https://cloud247.vn/api/check-ip.php`.
- `python/cloud247_api_client.py` — Minimal `Cloud247Client` class + HMAC-SHA256 webhook signature verifier (with offline `--self-test`).
- `scripts/curl-examples.sh` — Ready-to-run Bash cURL subcommands (`check-ip`, `list-products`, `list-services`, `quote-order`, `rotate-proxy`).

---

## 3. Quick Start — cURL & Bash

```bash
# Public IP, ISP/ASN & Reverse DNS check (no token required)
./scripts/curl-examples.sh check-ip

# Authenticated REST API v1 calls (backend environment)
export CLOUD247_API_TOKEN="your_backend_bearer_token"
./scripts/curl-examples.sh list-products
./scripts/curl-examples.sh list-services
./scripts/curl-examples.sh quote-order
SERVICE_ID=2048 ./scripts/curl-examples.sh rotate-proxy
```

Direct cURL check through HTTP or SOCKS5 proxy (use `socks5h://` so DNS resolves on the proxy host):

```bash
curl -4 -sS "https://cloud247.vn/api/check-ip.php"
curl -6 -sS "https://cloud247.vn/api/check-ip.php"
curl -sS -x "http://user:pass@proxy-host:port" "https://cloud247.vn/api/check-ip.php"
curl -sS -x "socks5h://user:pass@proxy-host:port" "https://cloud247.vn/api/check-ip.php"
```

---

## 4. Quick Start — Python (`requests`)

Requires Python `>= 3.10`.

```bash
python3 -m pip install -r requirements.txt
# Optional for SOCKS5 support:
# python3 -m pip install "PySocks>=1.7.1"

# Direct check
python3 python/check_ip.py

# Check through SOCKS5 proxy with remote DNS
python3 python/check_ip.py --proxy "socks5h://user:pass@proxy-host:port" --json

# Offline self-test for HMAC-SHA256 webhook signature verification
python3 python/cloud247_api_client.py --self-test
```

---

## 5. Common HTTP Status Codes

| HTTP Status | Meaning | Recommended Handling |
| :--- | :--- | :--- |
| `200 OK` / `201 Created` | Request applied successfully | Wait `3–5s` after proxy rotation before opening new TCP connections |
| `403 Forbidden` | Insufficient token scope or `ip_change_policy: "disabled"` on a static plan | Verify Bearer Token scopes; do not call `/proxy/rotations` on non-rotatable static plans |
| `409 Conflict` / `422 Unprocessable Entity` | Missing `Idempotency-Key`, invalid `/32` CIDR, or stale/missing `Quote-Fingerprint` / `accepted_quote` | Refresh quote and retry with a valid key |
| `429 Too Many Requests` | Rate limit or rotation cooldown active | Honor `Retry-After` header before retrying |

---

## 6. Official Services & Contact

- **Cloud VPS Việt Nam:** https://cloud247.vn/cloud-vps/
- **VPS Windows RDP:** https://cloud247.vn/vps-windows/
- **Proxy IPv4 Việt Nam & Private 1:1:** https://cloud247.vn/proxy/ · https://cloud247.vn/proxy/ipv4-private/
- **Proxy Dân cư Việt Nam:** https://cloud247.vn/proxy/dan-cu-viet-nam/
- **Cloud247 Proxy Client Suite:** https://cloud247.vn/phan-mem/cloud247-proxy/
- **Legal Entity:** Công ty TNHH MTV Cloud247 (MST `6001774180`) · `AS152985` (`CLOUD247-VN`)
- **Registered Address:** Thôn 2, Xã Ea Kar, Tỉnh Đắk Lắk, Việt Nam (Datacenter: Hanoi Tier-III FPT/CMC)
- **Support:** `info@cloud247.vn` · Hotline / Zalo `0927 676 777` (https://zalo.me/0927676777) · Telegram `@cloud247vn` (https://t.me/cloud247vn) · `08:00 – 22:00 hằng ngày (Kỹ thuật trực 24/7)`
