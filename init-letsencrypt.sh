#!/usr/bin/env bash
set -euo pipefail

DRY_RUN_ONLY=false
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN_ONLY=true
fi

if [ ! -f ./.env ]; then
    echo "ERROR: .env ファイルが見つかりません。cp .env.example .env で作成し設定してください。" >&2
    exit 1
fi

set -a
source ./.env
set +a

: "${DOMAIN:?ERROR: .env に DOMAIN が設定されていません}"
: "${LETSENCRYPT_EMAIL:?ERROR: .env に LETSENCRYPT_EMAIL が設定されていません}"

if [[ "${DOMAIN}" == *"example.com"* ]] || [[ "${LETSENCRYPT_EMAIL}" == *"example.com"* ]]; then
    echo "ERROR: DOMAIN または LETSENCRYPT_EMAIL がサンプル値 (example.com) のままです。.env を編集してください。" >&2
    exit 1
fi

# CMDB は COMPOSE_PROFILES に cmdb があるときだけ有効（そのときだけ CMDB_DOMAIN の証明書も取る）
CMDB_ENABLED=false
case ",${COMPOSE_PROFILES:-}," in
    *,cmdb,*) CMDB_ENABLED=true ;;
esac

DOMAIN_ARGS=(-d "${DOMAIN}")
TARGET_DOMAINS="${DOMAIN}"
if [ "${CMDB_ENABLED}" = "true" ]; then
    : "${CMDB_DOMAIN:?ERROR: COMPOSE_PROFILES に cmdb がありますが、.env の CMDB_DOMAIN が空です}"
    if [[ "${CMDB_DOMAIN}" == *"example.com"* ]]; then
        echo "ERROR: CMDB_DOMAIN がサンプル値 (example.com) のままです。.env を編集してください。" >&2
        exit 1
    fi
    DOMAIN_ARGS+=(-d "${CMDB_DOMAIN}")
    TARGET_DOMAINS="${DOMAIN}, ${CMDB_DOMAIN}"
fi

echo "1. DB と Open-AudIT (Apache) をビルド・起動します..."
docker compose up -d --build db open-audit

echo "2. open-audit コンテナの起動完了を待機しています..."
for i in $(seq 1 30); do
    STATUS=$(docker inspect -f '{{.State.Status}}' open-audit-web 2>/dev/null || echo "starting")
    if [ "${STATUS}" = "running" ] && docker compose exec -T open-audit pgrep -x apache2 >/dev/null 2>&1; then
        echo "Apache プロセスの稼働を確認しました。"
        break
    fi
    if [ "${i}" -eq 30 ]; then
        echo "ERROR: open-audit コンテナが正常起動しませんでした。ログを確認してください:" >&2
        docker compose logs --tail=40 open-audit
        exit 1
    fi
    sleep 2
done

echo "3. Certbot ドライラン (--dry-run) で疎通・認証テストを実行します (${TARGET_DOMAINS})..."
# ※ dry-run 中は仮証明書を削除しないため、失敗しても Apache は停止しません
docker compose run --rm --entrypoint certbot certbot certonly \
    --webroot -w /var/www/certbot \
    "${DOMAIN_ARGS[@]}" \
    --email "${LETSENCRYPT_EMAIL}" \
    --rsa-key-size 4096 \
    --agree-tos \
    --no-eff-email \
    --non-interactive \
    --dry-run

echo "ドライラン成功: Let's Encrypt ステージング環境からの認証が正常に通りました。"

if [ "${DRY_RUN_ONLY}" = "true" ]; then
    echo "--dry-run モードのため、本番証明書の取得はスキップして終了します。"
    echo "本番証明書を取得する場合は引数なしで ./init-letsencrypt.sh を実行してください。"
    exit 0
fi

echo "4. 仮の自己署名証明書を削除して、本番の SSL 証明書を取得します..."
docker compose run --rm --entrypoint /bin/sh certbot -c \
    "rm -rf /etc/letsencrypt/live/${DOMAIN} /etc/letsencrypt/archive/${DOMAIN} /etc/letsencrypt/renewal/${DOMAIN}.conf"

docker compose run --rm --entrypoint certbot certbot certonly \
    --webroot -w /var/www/certbot \
    --cert-name "${DOMAIN}" \
    "${DOMAIN_ARGS[@]}" \
    --email "${LETSENCRYPT_EMAIL}" \
    --rsa-key-size 4096 \
    --agree-tos \
    --no-eff-email \
    --non-interactive

echo "5. Apache に本番証明書を反映し、残りのコンテナ（certbot・db-backup、CMDB が有効なら CMDB）を起動します..."
docker compose exec open-audit apache2ctl graceful
# 有効なプロファイル（COMPOSE_PROFILES）のサービスだけが起動する
docker compose up -d --build

echo "完了: https://${DOMAIN} でアクセス可能です。"
if [ "${CMDB_ENABLED}" = "true" ]; then
    echo "CMDB: https://${CMDB_DOMAIN} でアクセス可能です（README の導入手順 4・7 で DB ユーザーと最初の管理者を作成してください）。"
else
    echo "CMDB は無効です。後から使うときは README の「CMDB を後から有効にする」を見てください。"
fi
