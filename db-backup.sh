#!/usr/bin/env bash
set -euo pipefail

INTERVAL="${BACKUP_INTERVAL:-24h}"
RETENTION="${BACKUP_RETENTION_DAYS:-14}"

echo "Waiting for MariaDB (db:3306) to be ready..."
until mariadb --skip-ssl -h db -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}" -e "SELECT 1" >/dev/null 2>&1; do
    sleep 5
done

run_backup() {
    local ts
    ts=$(date +%Y%m%d_%H%M%S)
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting backup (${ts})..."

    # 1. MariaDB ダンプ取得 (一時ファイルに出力して成功時のみリネーム)
    mariadb-dump --skip-ssl -h db \
        -u "${DB_USER}" -p"${DB_PASS}" \
        --single-transaction --routines --triggers --events \
        "${DB_NAME}" | gzip > "/backups/openaudit_db_${ts}.sql.gz.tmp"
    mv "/backups/openaudit_db_${ts}.sql.gz.tmp" "/backups/openaudit_db_${ts}.sql.gz"

    # 2. 永続化ボリューム（添付ファイル・画像・スクリプト・SSL証明書・CMDB アカウント）のアーカイブ
    tar czf "/backups/openaudit_files_${ts}.tar.gz.tmp" \
        -C /mnt/volumes \
        attachments custom_images scripts letsencrypt cmdb_data
    mv "/backups/openaudit_files_${ts}.tar.gz.tmp" "/backups/openaudit_files_${ts}.tar.gz"

    # 3. 保持日数を過ぎた古いバックアップを削除
    find /backups -type f -name "openaudit_*" -mtime +"${RETENTION}" -delete

    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Backup completed: openaudit_db_${ts}.sql.gz, openaudit_files_${ts}.tar.gz"
}

trap 'echo "Stopping db-backup container..."; exit 0' TERM INT

# "--once" 引数付きで呼ばれた場合は1回だけ実行して終了（手動実行用）
if [ "${1:-}" = "--once" ]; then
    run_backup
    exit 0
fi

# 毎日 03:30 (JST) に実行するループ例
TARGET_TIME="03:30"
while :; do
    NOW_EPOCH=$(date +%s)
    TARGET_EPOCH=$(date -d "today ${TARGET_TIME}" +%s)
    if [ "${NOW_EPOCH}" -ge "${TARGET_EPOCH}" ]; then
        TARGET_EPOCH=$(date -d "tomorrow ${TARGET_TIME}" +%s)
    fi
    SLEEP_SEC=$(( TARGET_EPOCH - NOW_EPOCH ))
    echo "Next backup scheduled at $(date -d "@${TARGET_EPOCH}" '+%Y-%m-%d %H:%M:%S') (in ${SLEEP_SEC}s)"
    sleep "${SLEEP_SEC}" &
    wait $!
    run_backup
done
