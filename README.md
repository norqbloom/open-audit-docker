# Open-AudIT Docker Environment

Open-AudIT 6.0.4 を Docker（Apache / PHP / MariaDB 11.4 / Certbot）で構築・運用するためのリポジトリです。

`.env` によるドメイン・アクセス制御の一元管理、Let's Encrypt による HTTPS 化、日次バックアップ、および Rocky Linux 対応済みの監査スクリプト（GUI ダウンロード連携）を備えています。

## 主な特徴

* **ドメイン・設定の一元管理:** `.env` を編集するだけで Apache VirtualHost、CodeIgniter 4 の `app.baseURL`、Certbot の対象ドメインが自動で切り替わります。

* **管理画面と監査受信の分離制御:**

  * 管理画面（Web UI / ログイン等）は `ALLOWED_IPS` および任意の Basic 認証（`ENABLE_BASIC_AUTH`）で保護します。

  * 監視対象サーバーからの監査データ送信（`POST /index.php/input/devices` 等）は `AUDIT_ALLOWED_IPS` により独立して許可できます（Basic 認証不要）。

* **Rocky Linux 対応済み GUI テンプレート:** `scripts/audit_linux.sh` をコンテナ内の原本へ読み取り専用（`:ro`）でマウントしており、Web UI からダウンロードするだけで「Rocky Linux 対応済み＋環境ごとの送信先 URL 自動挿入済み」のスクリプトを取得できます。

* **グループ URL リダイレクト:** `/open-audit/index.php/devices?sub_resource=group&sub_resource_id=<ID>` へのアクセスを `/index.php/groups/<ID>/execute` へ 301 リダイレクトします。

* **日次バックアップ:** `db-backup` コンテナにより、MariaDB のダンプおよび関連ファイルを `./backups/` 配下へ自動保存します。

## ディレクトリ構成

```
open-audit-docker/
├── .env.example                    # 環境変数のテンプレート
├── .gitignore                      # 機密情報・バックアップ実ファイルの除外設定
├── compose.yml                     # Docker Compose 定義（4コンテナ構成）
├── db-backup.sh                    # 日次バックアップ実行スクリプト
├── init-letsencrypt.sh             # Let's Encrypt 初回SSL証明書取得スクリプト
├── auth/                           # Basic認証用 .htpasswd 配置ディレクトリ
├── backups/                        # バックアップ出力先ディレクトリ
├── open-audit/
│   ├── Dockerfile                  # Open-AudIT 6.0.4 イメージ定義
│   ├── apache-site.conf.template   # Apache VirtualHost テンプレート（envsubst用）
│   └── entrypoint.sh               # 起動時初期化（CI4 .env / アクセス制限 / DB初期化）
└── scripts/
    └── audit_linux.sh              # Rocky Linux 対応済み監査スクリプト原本（GUI連携用）

```

### コンテナ構成

| サービス名 | コンテナ名 | 役割 | 
| ----- | ----- | ----- | 
| `open-audit` | `open-audit-web` | Open-AudIT 6.0.4 本体（Apache / PHP） | 
| `db` | `open-audit-db` | MariaDB 11.4（`127.0.0.1:3306`） | 
| `certbot` | `open-audit-certbot` | Let's Encrypt 証明書の自動更新 | 
| `db-backup` | `open-audit-backup` | DB・設定ファイルの日次バックアップ | 

## 導入手順（新規環境構築）

### 前提条件

* Linux サーバー（Docker Engine / Docker Compose プラグイン導入済み）

* 使用するドメインの DNS A レコードがサーバーのグローバル IP を向いていること

* ファイアウォール等で TCP `80` / `443` 番ポートが開放されていること

### 1. リポジトリの取得と `.env` の作成

```bash
git clone <リポジトリURL> open-audit-docker
cd open-audit-docker
cp .env.example .env
vi .env
```

`.env` で最低限以下を環境に合わせて設定してください。

| 変数名 | 説明 | 設定例 | 
| ----- | ----- | ----- | 
| `DOMAIN` | Open-AudIT にアクセスする FQDN | `audit.example.com` | 
| `DB_NAME` / `DB_USER` / `DB_PASS` | MariaDB の接続情報 | 任意の強固なパスワード | 
| `ALLOWED_IPS` | 管理画面へのアクセス許可 IP（スペース区切り。全許可は `all`） | `"203.0.113.10 198.51.100.0/24"` | 
| `AUDIT_ALLOWED_IPS` | 監査データ POST 送信元の許可 IP（全許可は `all`） | `"all"` | 
| `ENABLE_BASIC_AUTH` | 管理画面の Basic 認証有効化（`true` / `false`） | `false` | 
| `TZ` | タイムゾーン | `Asia/Tokyo` | 

### 2. （任意）Basic 認証ファイルの作成

`ENABLE_BASIC_AUTH=true` にする場合は、`auth/.htpasswd` を作成します。

```bash
# httpd-tools (RHEL系) または apache2-utils (Debian系) の htpasswd を使用
htpasswd -c auth/.htpasswd <ユーザー名>
```

### 3. コンテナのビルドと起動

```bash
docker compose up -d --build
docker compose ps
```

初回起動時は `entrypoint.sh` が MariaDB の起動を待機し、初期スキーマ投入と一時的な自己署名証明書（ダミー証明書）の作成を自動で行います。

全コンテナが `Up`（`db` は `healthy`）になっていることを確認してください。

### 4. Let's Encrypt SSL 証明書の初回取得

```bash
./init-letsencrypt.sh
```

完了後、`https://<DOMAIN>/` にブラウザでアクセスし、正規の SSL 証明書で Open-AudIT のログイン画面が表示されることを確認します。

## 監査スクリプトの運用方法（GUI 連携）

`scripts/audit_linux.sh` はコンテナ内の `/usr/local/open-audit/other/audit_linux.sh` に読み取り専用でマウントされています。

（標準の `Open-AudIT_6.0.4` からの変更点は、Rocky Linux の OS 名正規化および `SOFTWARE` / `EXECUTABLES` セクションへの `'Rocky'` 追加のみです。）

### 監視対象 Linux サーバーの登録手順

1. Open-AudIT の Web UI にログインし、Linux 用監査スクリプト（`audit_linux.sh`）をダウンロードします。

   * ダウンロード時に `# Configuration from web UI here` の直下へ、その環境の `url` や `submit_online="y"` が自動挿入されます。

2. ダウンロードしたスクリプトを監視対象サーバーへ配置し、実行します。

```bash
# 必須パッケージ（which / curl）がない場合は事前に導入
# Rocky/RHEL系: sudo dnf install -y which curl
# Ubuntu/Debian系: sudo apt-get update && sudo apt-get install -y which curl

# 改行コードが CRLF になってしまった場合の念のための変換
sed -i 's/\r$//' audit_linux.sh

# 監査の実行とサーバーへの送信
sudo bash ./audit_linux.sh
```

> **デバッグ実行:** 登録されない場合は `debugging=4` を付けて実行すると、`curl` の通信結果とサーバーからの応答本文が画面に表示されます。
>
> ```bash
> sudo bash ./audit_linux.sh debugging=4
> ```

## 設定変更・メンテナンス手順

### `.env`（IP 制限やドメイン）を変更した場合

```bash
docker compose up -d --force-recreate open-audit
docker compose exec open-audit apache2ctl configtest
```

### `open-audit/` 配下（Dockerfile / entrypoint.sh / Apache テンプレート）を変更した場合

```bash
docker compose up -d --build --force-recreate open-audit
docker compose exec open-audit apache2ctl configtest
```

### 全ファイルの静的チェック（コミット前確認）

```bash
# シェルスクリプト構文チェック
for f in db-backup.sh init-letsencrypt.sh open-audit/entrypoint.sh scripts/audit_linux.sh; do
  bash -n "$f" && echo "OK: $f"
done

# compose.yml 構文チェック
docker compose config --quiet && echo "OK: compose.yml"

# CRLF 混入チェック
grep -rn $'\r' compose.yml db-backup.sh init-letsencrypt.sh open-audit/ scripts/ || echo "OK: CRLFなし"
```

## バックアップ・リストア手順

### 1. バックアップの確認

`db-backup` コンテナにより、日次バックアップが `./backups/` 配下に保存されます。

```bash
ls -lh ./backups/
```

### 2. データベース（MariaDB）のリストア手順

DB をリストアする際は、書き込み競合を防ぐため一時的に `open-audit` コンテナを停止してから実行します。

```bash
cd ~/open-audit-docker
set -a && source ./.env && set +a

# 1. Web コンテナを停止（DB コンテナは起動したままにする）
docker compose stop open-audit

# 2. バックアップファイルを指定してリストア実行（.sql.gz の場合）
BACKUP_SQL="./backups/<対象のダンプファイル名>.sql.gz"
zcat "${BACKUP_SQL}" | docker compose exec -T db mariadb --skip-ssl -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}"

# ※ 非圧縮の .sql ファイルの場合は以下を使用
# docker compose exec -T db mariadb --skip-ssl -u "${DB_USER}" -p"${DB_PASS}" "${DB_NAME}" < ./backups/<対象のダンプファイル名>.sql

# 3. Web コンテナを再起動
docker compose start open-audit
```

*確認:* ブラウザで Open-AudIT にログインし、登録済みのデバイス一覧や設定が復元されていることを確認してください。

### 3. 関連ファイル（Attachments / custom_images 等）のリストア手順

ファイルバックアップ（`openaudit_files_*.tar.gz` 等）からボリューム内データを復元する場合は、まずアーカイブ内のパス構成を確認してから展開します。

```bash
# アーカイブの中身を確認
tar -tzf ./backups/<対象のファイルアーカイブ>.tar.gz | head -n 30

# 例: open-audit コンテナ内の対象ディレクトリへ復元する場合
# （アーカイブのパス構成に合わせて -C の展開先を調整してください）
docker compose exec -T open-audit tar -xzf - -C / < ./backups/<対象のファイルアーカイブ>.tar.gz

# 権限を再適用するためにコンテナを再起動（entrypoint.sh で権限が整います）
docker compose restart open-audit
```

## ログ調査・トラブルシューティング

### 1. コンテナの稼働状態・標準出力ログの確認

```bash
# 全コンテナの状態確認
docker compose ps

# 各コンテナのログ確認（直近50行 / リアルタイム追従）
docker compose logs --tail=50 open-audit
docker compose logs -f open-audit
docker compose logs --tail=50 db
docker compose logs --tail=50 certbot
docker compose logs --tail=50 db-backup
```

### 2. Apache ログ・設定の確認

```bash
# SSL アクセスログ・エラーログの確認
docker compose exec open-audit tail -n 50 /var/log/apache2/open-audit-ssl-access.log
docker compose exec open-audit tail -n 50 /var/log/apache2/open-audit-ssl-error.log

# リアルタイムでアクセスログを追う（監査スクリプト送信時のステータス確認に有効）
docker compose exec open-audit tail -f /var/log/apache2/open-audit-ssl-access.log

# Apache 設定構文と VirtualHost の確認
docker compose exec open-audit apache2ctl configtest
docker compose exec open-audit apache2ctl -S

# 生成されたアクセス制限設定（ALLOWED_IPS / AUDIT_ALLOWED_IPS）の確認
docker compose exec open-audit cat /etc/apache2/conf-available/open-audit-access.conf
```

### 3. Open-AudIT（CodeIgniter 4）アプリケーションログの確認

```bash
# アプリケーションログ一覧と最新ログの確認
docker compose exec open-audit ls -lt /usr/local/open-audit/writable/logs/
docker compose exec open-audit tail -n 50 /usr/local/open-audit/writable/logs/log-$(date +%Y-%m-%d).log
```

### 4. よくある症状と確認ポイント

* **別サーバーから `audit_linux.sh` を実行しても登録されない**

  1. 対象サーバーで `sudo bash ./audit_linux.sh debugging=4` を実行し、レスポンスを確認します。

  2. `403 Forbidden` の場合：`.env` の `AUDIT_ALLOWED_IPS` に送信元 IP（または `all`）が含まれているか確認し、コンテナを再作成します。

  3. 送信処理自体がスキップされる場合：対象サーバーに `which` と `curl`（または `wget`）がインストールされているか確認します。

  4. `HTTP 200` だが Web UI に出ない場合：Apache アクセスログで `POST /index.php/input/devices` が `200` になっているか、および CodeIgniter 4 のログにエラーが出ていないか確認します。

* **`http://<DOMAIN>/.well-known/acme-challenge/` にアクセスすると 404 になる**

  * **正常です。** Certbot は発行・更新時のみ一時ファイルを配置してすぐ削除するため、普段は空です。疎通確認したい場合は一時ファイルを置いてテストします。

  ```bash
  set -a && source ./.env && set +a
  docker compose exec open-audit sh -c 'echo "ok" > /var/www/certbot/.well-known/acme-challenge/test-check'
  curl -i "http://${DOMAIN}/.well-known/acme-challenge/test-check"
  docker compose exec open-audit rm -f /var/www/certbot/.well-known/acme-challenge/test-check
  ```

* **`apache2ctl configtest` で `AH00557` / `AH00558` の警告が出る**

  * `Syntax OK` が出ており、かつ `docker compose exec open-audit cat /etc/apache2/conf-enabled/servername.conf` で `ServerName <DOMAIN>` が設定されていれば、`network_mode: "host"` 環境特有の無害なメッセージであり運用上問題ありません。

* **公式の標準 `audit_linux.sh` との差分を確認したい**

  * コンテナ内の Git 履歴からいつでも差分を確認できます。

  ```bash
  docker compose exec open-audit git -C /usr/local/open-audit diff -- other/audit_linux.sh
  ```
