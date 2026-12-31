#!/usr/bin/env bash
# Open-AudIT だけで運用している環境で、あとから CMDB を有効にする。
# 先に .env に COMPOSE_PROFILES=cmdb と CMDB の項目（CMDB_DOMAIN・CMDB_DB_PASS など）を書いておく。
#   ./enable-cmdb.sh            証明書に CMDB のドメインを足し、Apache を設定し直して CMDB を起動する
#   ./enable-cmdb.sh --dry-run  証明書の取得をテストするだけ（何も変えない）
set -euo pipefail

DRY_RUN_ONLY=false
if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN_ONLY=true
fi

if [ ! -f ./.env ]; then
    echo "ERROR: .env ファイルが見つかりません。" >&2
    exit 1
fi

set -a
source ./.env
set +a

: "${DOMAIN:?ERROR: .env に DOMAIN が設定されていません}"
: "${LETSENCRYPT_EMAIL:?ERROR: .env に LETSENCRYPT_EMAIL が設定されていません}"

case ",${COMPOSE_PROFILES:-}," in
    *,cmdb,*) ;;
    *)
        echo "ERROR: .env の COMPOSE_PROFILES に cmdb がありません。COMPOSE_PROFILES=cmdb と書いてから実行してください。" >&2
        exit 1 ;;
esac
: "${CMDB_DOMAIN:?ERROR: .env に CMDB_DOMAIN が設定されていません}"
if [[ "${CMDB_DOMAIN}" == *"example.com"* ]]; then
    echo "ERROR: CMDB_DOMAIN がサンプル値 (example.com) のままです。.env を編集してください。" >&2
    exit 1
fi
if [ -z "${CMDB_DB_PASS:-}" ]; then
    echo "ERROR: .env の CMDB_DB_PASS が空です。README の導入手順 4 で読み取り専用の DB ユーザーを作り、そのパスワードを書いてください。" >&2
    exit 1
fi

echo "1. Open-AudIT（Apache）を設定し直します（CMDB の VirtualHost を追加）..."
docker compose up -d open-audit
for i in $(seq 1 30); do
    if docker compose exec -T open-audit pgrep -x apache2 >/dev/null 2>&1; then
        break
    fi
    if [ "${i}" -eq 30 ]; then
        echo "ERROR: open-audit コンテナが正常起動しませんでした。ログを確認してください:" >&2
        docker compose logs --tail=40 open-audit
        exit 1
    fi
    sleep 2
done

# 今の証明書に CMDB_DOMAIN を足す（--expand。Open-AudIT のドメインはそのまま）
CERT_ARGS=(--webroot -w /var/www/certbot --cert-name "${DOMAIN}" -d "${DOMAIN}" -d "${CMDB_DOMAIN}"
    --email "${LETSENCRYPT_EMAIL}" --rsa-key-size 4096 --agree-tos --no-eff-email --non-interactive --expand)

echo "2. Certbot ドライラン (--dry-run) で ${CMDB_DOMAIN} の認証をテストします..."
docker compose run --rm --entrypoint certbot certbot certonly "${CERT_ARGS[@]}" --dry-run

if [ "${DRY_RUN_ONLY}" = "true" ]; then
    echo "--dry-run モードのため、ここで終了します（証明書と CMDB はまだ変えていません）。"
    exit 0
fi

echo "3. 証明書に ${CMDB_DOMAIN} を追加します..."
docker compose run --rm --entrypoint certbot certbot certonly "${CERT_ARGS[@]}"
docker compose exec open-audit apache2ctl graceful

echo "4. CMDB コンテナをビルドして起動します..."
docker compose up -d --build open-audit-cmdb

echo "完了: CMDB は https://${CMDB_DOMAIN} でアクセスできます。"
echo "最初の管理者がまだいない場合は、次のコマンドで作成してください（README の導入手順 7）:"
echo "  docker compose exec open-audit-cmdb python -m app.manage create-user <ユーザー名> --role admin"
