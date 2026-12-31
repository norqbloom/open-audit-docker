#!/usr/bin/env bash
set -euo pipefail

: "${DOMAIN:?DOMAIN must be set in .env}"
: "${DB_PORT:=3306}"
: "${DB_NAME:=openaudit}"
: "${DB_USER:=openaudit}"
: "${DB_PASS:?DB_PASS must be set in .env}"
: "${ALLOWED_IPS:=all}"
: "${AUDIT_ALLOWED_IPS:=all}"
: "${ENABLE_BASIC_AUTH:=false}"
: "${CMDB_DOMAIN:=}"
: "${CMDB_PORT:=8000}"
: "${CMDB_ALLOWED_IPS:=${ALLOWED_IPS}}"
: "${CMDB_ENABLE_BASIC_AUTH:=false}"
: "${TZ:=Asia/Tokyo}"

ln -snf "/usr/share/zoneinfo/${TZ}" /etc/localtime
echo "${TZ}" > /etc/timezone

# 1. 書き込み対象ディレクトリと Certbot 用ディレクトリの準備
mkdir -p /var/www/certbot/.well-known/acme-challenge
find /usr/local/open-audit -xdev ! -path /usr/local/open-audit/other/audit_linux.sh -exec chown root:www-data {} +
for dir in \
    /usr/local/open-audit/app/Attachments \
    /usr/local/open-audit/public/custom_images \
    /usr/local/open-audit/writable
do
    mkdir -p "${dir}"
    chown -R www-data:www-data "${dir}"
    chmod -R 0775 "${dir}"
done

# 2. CodeIgniter 4 用 .env の生成 (default と nodebug の両方を設定)
cat > /usr/local/open-audit/.env <<ENVEOF
CI_ENVIRONMENT = production
app.baseURL = 'https://${DOMAIN}/'

database.default.hostname = 127.0.0.1
database.default.database = ${DB_NAME}
database.default.username = ${DB_USER}
database.default.password = '${DB_PASS}'
database.default.DBDriver = MySQLi
database.default.port = ${DB_PORT}

database.nodebug.hostname = 127.0.0.1
database.nodebug.database = ${DB_NAME}
database.nodebug.username = ${DB_USER}
database.nodebug.password = '${DB_PASS}'
database.nodebug.DBDriver = MySQLi
database.nodebug.port = ${DB_PORT}
ENVEOF
chown root:www-data /usr/local/open-audit/.env
chmod 0640 /usr/local/open-audit/.env

# 3. MariaDB待機と初期スキーマ投入 (--skip-ssl でローカル接続)
echo "Waiting for MariaDB on 127.0.0.1:${DB_PORT}..."
until mariadb --skip-ssl -h 127.0.0.1 -P "${DB_PORT}" -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}" -e "SELECT 1" >/dev/null 2>&1; do
    sleep 2
done

TABLE_COUNT=$(mariadb --skip-ssl -N -s -h 127.0.0.1 -P "${DB_PORT}" -u "${DB_USER}" -p"${DB_PASS}" \
    -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='${DB_NAME}';")

if [ "${TABLE_COUNT}" -eq 0 ]; then
    echo "Importing initial Open-AudIT database schema..."
    # open-audit.sql は関数を DEFINER=`openaudit`@`localhost` で作成するが、コンテナからは
    # openaudit@'%' で接続するため SET USER 権限エラーになる。DEFINER を外して現在のユーザーで作成する。
    sed -E 's/DEFINER=`[^`]*`@`[^`]*`//g' /usr/local/open-audit/other/open-audit.sql \
        | mariadb --skip-ssl -h 127.0.0.1 -P "${DB_PORT}" -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}"
    echo "Database schema imported."
fi

# 3b. Open-AudIT が使用するストアド関数 cidr_to_mask の存在確認（旧版の初回投入で作成に失敗した環境も補完）
FUNC_COUNT=$(mariadb --skip-ssl -N -s -h 127.0.0.1 -P "${DB_PORT}" -u "${DB_USER}" -p"${DB_PASS}" \
    -e "SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='${DB_NAME}' AND routine_name='cidr_to_mask';")
if [ "${FUNC_COUNT}" -eq 0 ]; then
    echo "Creating missing database function cidr_to_mask..."
    mariadb --skip-ssl -h 127.0.0.1 -P "${DB_PORT}" -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}" <<'SQLEOF'
CREATE FUNCTION `cidr_to_mask`(cidr INT(2)) RETURNS char(15) CHARSET latin1 COLLATE latin1_swedish_ci
    DETERMINISTIC
RETURN INET_NTOA(CONV(CONCAT(REPEAT(1,cidr),REPEAT(0,32-cidr)),2,10));
SQLEOF
fi

# 4. アクセス制限設定の生成 (Open-AudIT)
#    - 監査データ受信 (POST /input/devices 等) は AUDIT_ALLOWED_IPS で許可 (Basic認証不要)
#    - Web UI / ログイン画面等は ALLOWED_IPS + Basic認証 で保護
CLEAN_IPS=$(echo "${ALLOWED_IPS}" | tr ',' ' ' | tr -d '"' | tr -d "'")
CLEAN_AUDIT_IPS=$(echo "${AUDIT_ALLOWED_IPS}" | tr ',' ' ' | tr -d '"' | tr -d "'")
ACCESS_CONF="/etc/apache2/conf-available/open-audit-access.conf"
{
    echo '<If "%{REQUEST_METHOD} == '\''POST'\'' && %{REQUEST_URI} =~ m#^/(open-audit/)?(index\.php/)?(input/devices|san/add_san)(/|$)#">'
    if [ "${CLEAN_AUDIT_IPS}" = "all" ] || [ -z "${CLEAN_AUDIT_IPS}" ]; then
        echo "    Require all granted"
    else
        echo "    <RequireAny>"
        echo "        Require ip 127.0.0.1"
        echo "        Require ip ::1"
        for ip in ${CLEAN_AUDIT_IPS}; do
            echo "        Require ip ${ip}"
        done
        echo "    </RequireAny>"
    fi
    echo "</If>"

    echo "<Else>"
    if [ "${ENABLE_BASIC_AUTH}" = "true" ]; then
        if [ ! -f /etc/apache2/auth/.htpasswd ]; then
            echo "ERROR: ENABLE_BASIC_AUTH=true ですが ./auth/.htpasswd が存在しません。" >&2
            exit 1
        fi
        echo "    AuthType Basic"
        echo '    AuthName "Restricted Open-AudIT"'
        echo "    AuthUserFile /etc/apache2/auth/.htpasswd"
    fi

    # 127.0.0.1 / ::1（サーバー自身および open-audit-cmdb からの API 呼び出し）は Basic 認証なしで許可
    echo "  <RequireAny>"
    echo "    Require ip 127.0.0.1"
    echo "    Require ip ::1"

    echo "    <RequireAll>"
    if [ "${CLEAN_IPS}" = "all" ] || [ -z "${CLEAN_IPS}" ]; then
        echo "        Require all granted"
    else
        echo "        <RequireAny>"
        echo "            Require ip 127.0.0.1"
        echo "            Require ip ::1"
        for ip in ${CLEAN_IPS}; do
            echo "            Require ip ${ip}"
        done
        echo "        </RequireAny>"
    fi

    if [ "${ENABLE_BASIC_AUTH}" = "true" ]; then
        echo "        Require valid-user"
    fi
    echo "    </RequireAll>"
    echo "  </RequireAny>"
    echo "</Else>"
} > "${ACCESS_CONF}"

# 4b. アクセス制限設定の生成 (CMDB)
CLEAN_CMDB_IPS=$(echo "${CMDB_ALLOWED_IPS}" | tr ',' ' ' | tr -d '"' | tr -d "'")
CMDB_ACCESS_CONF="/etc/apache2/conf-available/cmdb-access.conf"
{
    if [ "${CMDB_ENABLE_BASIC_AUTH}" = "true" ]; then
        if [ ! -f /etc/apache2/auth/.htpasswd ]; then
            echo "ERROR: CMDB_ENABLE_BASIC_AUTH=true ですが ./auth/.htpasswd が存在しません。" >&2
            exit 1
        fi
        echo "AuthType Basic"
        echo 'AuthName "Restricted CMDB"'
        echo "AuthUserFile /etc/apache2/auth/.htpasswd"
    fi

    echo "<RequireAll>"
    if [ "${CLEAN_CMDB_IPS}" = "all" ] || [ -z "${CLEAN_CMDB_IPS}" ]; then
        echo "    Require all granted"
    else
        echo "    <RequireAny>"
        echo "        Require ip 127.0.0.1"
        echo "        Require ip ::1"
        for ip in ${CLEAN_CMDB_IPS}; do
            echo "        Require ip ${ip}"
        done
        echo "    </RequireAny>"
    fi

    if [ "${CMDB_ENABLE_BASIC_AUTH}" = "true" ]; then
        echo "    Require valid-user"
    fi
    echo "</RequireAll>"
} > "${CMDB_ACCESS_CONF}"

# 5. Apache VirtualHost生成 (Open-AudIT & CMDB)
echo "ServerName ${DOMAIN}" > /etc/apache2/conf-available/servername.conf
a2enconf servername >/dev/null

envsubst '${DOMAIN}' \
    < /etc/apache2/sites-available/open-audit.conf.template \
    > /etc/apache2/sites-available/open-audit.conf
a2ensite open-audit >/dev/null

if [ -n "${CMDB_DOMAIN}" ]; then
    export DOMAIN CMDB_DOMAIN CMDB_PORT
    envsubst '${DOMAIN} ${CMDB_DOMAIN} ${CMDB_PORT}' \
        < /etc/apache2/sites-available/cmdb.conf.template \
        > /etc/apache2/sites-available/cmdb.conf
    a2ensite cmdb >/dev/null
else
    a2dissite cmdb >/dev/null 2>&1 || true
fi

# 6. Certbot取得前の初回起動用ダミー証明書作成
CERT_DIR="/etc/letsencrypt/live/${DOMAIN}"
if [ ! -f "${CERT_DIR}/fullchain.pem" ] || [ ! -f "${CERT_DIR}/privkey.pem" ]; then
    echo "Creating temporary self-signed certificate for ${DOMAIN}..."
    mkdir -p "${CERT_DIR}"
    openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
        -keyout "${CERT_DIR}/privkey.pem" \
        -out "${CERT_DIR}/fullchain.pem" \
        -subj "/CN=${DOMAIN}" >/dev/null 2>&1
fi

# 7. 古いPIDの削除・設定構文チェック・Apacheフォアグラウンド実行
rm -f /var/run/apache2/apache2.pid /var/run/crond.pid
apache2ctl configtest
cron
exec apache2ctl -D FOREGROUND
