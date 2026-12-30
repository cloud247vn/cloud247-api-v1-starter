#!/usr/bin/env bash
set -euo pipefail

API_BASE="${CLOUD247_API_BASE:-https://api.cloud247.vn/v1}"
CHECK_IP_URL="${CLOUD247_CHECK_IP_URL:-https://cloud247.vn/api/check-ip.php}"

usage() {
  cat <<'EOF'
Usage: scripts/curl-examples.sh <command>

Commands:
  check-ip       Query public IP telemetry endpoint (no token required)
  list-products  GET /v1/catalog/products (requires CLOUD247_API_TOKEN)
  list-services  GET /v1/services (requires CLOUD247_API_TOKEN)
  quote-order    POST /v1/order-quotes example for product_id=24 (requires CLOUD247_API_TOKEN)
  rotate-proxy   Quote & trigger rotation for SERVICE_ID (requires CLOUD247_API_TOKEN, SERVICE_ID)
EOF
}

cmd="${1:-}"
case "${cmd}" in
  check-ip)
    curl -sS "${CHECK_IP_URL}" -H "Accept: application/json"
    echo
    ;;
  list-products)
    : "${CLOUD247_API_TOKEN:?Set CLOUD247_API_TOKEN in environment}"
    curl -sS "${API_BASE}/catalog/products" \
      -H "Authorization: Bearer ${CLOUD247_API_TOKEN}" \
      -H "Accept: application/json" \
      -H "X-Currency: VND"
    echo
    ;;
  list-services)
    : "${CLOUD247_API_TOKEN:?Set CLOUD247_API_TOKEN in environment}"
    curl -sS "${API_BASE}/services" \
      -H "Authorization: Bearer ${CLOUD247_API_TOKEN}" \
      -H "Accept: application/json"
    echo
    ;;
  quote-order)
    : "${CLOUD247_API_TOKEN:?Set CLOUD247_API_TOKEN in environment}"
    ORDER_PAYLOAD='{
      "items": [
        {
          "product_id": 24,
          "billing_cycle_id": 5,
          "qty": 2,
          "auto_renew": true,
          "configuration": {
            "protocol": "socks5",
            "auth_mode": "userpass",
            "password": "ChangeMe-Strong-Pass!247"
          },
          "units": [
            { "configuration": { "username": "pxu_worker01" } },
            { "configuration": { "username": "pxu_worker02" } }
          ],
          "addons": []
        }
      ],
      "promotion_code": null
    }'
    curl -sS -X POST "${API_BASE}/order-quotes" \
      -H "Authorization: Bearer ${CLOUD247_API_TOKEN}" \
      -H "Accept: application/json" \
      -H "Accept-Language: vi" \
      -H "X-Currency: VND" \
      -H "Content-Type: application/json" \
      -d "${ORDER_PAYLOAD}"
    echo
    ;;
  rotate-proxy)
    : "${CLOUD247_API_TOKEN:?Set CLOUD247_API_TOKEN in environment}"
    : "${SERVICE_ID:?Set SERVICE_ID in environment}"
    curl -sS "${API_BASE}/services/${SERVICE_ID}/proxy/rotations/quote" \
      -H "Authorization: Bearer ${CLOUD247_API_TOKEN}" \
      -H "Accept: application/json"
    echo
    curl -sS -X POST "${API_BASE}/services/${SERVICE_ID}/proxy/rotations" \
      -H "Authorization: Bearer ${CLOUD247_API_TOKEN}" \
      -H "Accept: application/json" \
      -H "Content-Type: application/json" \
      -H "Idempotency-Key: rot-${SERVICE_ID}-$(date +%s)" \
      -d '{}'
    echo
    ;;
  *)
    usage
    exit 1
    ;;
esac
