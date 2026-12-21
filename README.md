# Open-AudIT Docker Environment (with CMDB Web UI)

Open-AudIT 6.0.4 を Docker（Apache / PHP / MariaDB 11.4 / Certbot）で構築・運用し、あわせて独自 Web UI（`open-audit-cmdb`：FastAPI + デザインシステム「CMDB Console」（IBM Carbon v11 ベース）+ DataTables）からインベントリおよびカスタムフィールドを高速に閲覧・絞り込みできるリポジトリです。

`.env` によるドメイン・アクセス制御の一元管理、Let's Encrypt によるマルチドメイン HTTPS 化、日次バックアップ、および Rocky Linux 対応済みの監査スクリプト（GUI ダウンロード連携）を備えています。

## 主な特徴

* **ドメイン・設定の一元管理:** `.env` を編集するだけで Apache VirtualHost、CodeIgniter 4 の `app.baseURL`、Certbot の対象ドメイン（`DOMAIN` / `CMDB_DOMAIN`）が自動で切り替わります。
* **管理画面と監査受信の分離制御:**
  * Open-AudIT 管理画面（Web UI / ログイン等）は `ALLOWED_IPS` および任意の Basic 認証（`ENABLE_BASIC_AUTH`）で保護します。
    * サーバー自身（`127.0.0.1` / `::1`）からのアクセスは常に許可し、Basic 認証も不要です（CMDB からの API 呼び出し用）。
  * 監視対象サーバーからの監査データ送信（`POST /index.php/input/devices` 等）は `AUDIT_ALLOWED_IPS` により独立して許可できます（Basic 認証不要）。
* **独自 CMDB Web UI（`open-audit-cmdb`）の同梱:**
  * サブドメイン（例: `cmdb.noqlix.com`）で Apache からリバースプロキシ公開し、`CMDB_ALLOWED_IPS`（および任意の `CMDB_ENABLE_BASIC_AUTH`）で個別にアクセス制御できます。
  * 閲覧・検索は MariaDB の読み取り専用ユーザー（`cmdb_read`）で直接参照するため、カスタムフィールド（`project`, `client`, `agent`, `xmonhost` 等）を含む複合絞り込みが高速に動作します。
  * 見た目はデザインシステム「CMDB Console」（IBM Carbon Design System v11 のライトテーマ Gray 10 をもとにした CMDB 用の規約）に合わせています。表示する情報は Open-AudIT 標準のデバイス画面と同じです（フォント・ライブラリはすべて同梱し CDN 不使用）。
    * **デバイス一覧:** 左側に OS / Type / Organisation / カスタムフィールドの絞り込み、右側にサーバーサイド処理の DataTables（列ごとの検索・ソート・ページング・表示列の選択・CSV 出力）。
    * **デバイス詳細:** 左側の Summary / Hardware / Software / Settings アコーディオンからセクションを開く、標準 GUI と同じ配置です（Details / Fields / Disk / Memory / Network / Software / Audit Log / Change Log など約 60 セクション）。
    * デバイスやセクションのアイコンは、Open-AudIT コンテナ内の画像を Apache の `/oa/icons/` と `/oa/device_images/` で配信しています（CMDB 側にはコピーしていません）。
  * **デバイス情報の編集:** Open-AudIT 標準のデバイス画面で編集できる項目（Name / Organisation / Status / Type / Environment / Class / Location / Owner / Purchase・保証関連の日付 など 63 項目）とカスタムフィールドを、デバイス詳細で 1 台ずつ、一覧でチェックした複数台をまとめて（最大 500 台）編集できます。
    * 一括編集では、Name / IP / Hostname / Serial / Asset Number のように 1 台ごとに異なるはずの項目は選べません。
    * Status / Type / Environment / Class の選択肢は Open-AudIT の Attributes、Organisation / Location の選択肢は `OA_API_USER` がアクセスできる組織（とその配下）のものです。
    * 監査で取得される値（OS・ハードウェアなど）を手で変えると、以後の監査ではその項目は上書きされません（Open-AudIT の仕様：ユーザー編集が優先）。
    * 監査結果の各セクション、カスタムフィールドの定義、添付ファイル、認証情報、デバイスの追加・削除は Open-AudIT 標準画面で行います。
    * 書き込みは DB 直接ではなく Open-AudIT の API（`app/oa_api.py`）経由で行うため、Open-AudIT 側の権限チェックが効き、各デバイスの Edit Log に記録されます。
    * 選択式は選択肢の値のみ、日付は `YYYY-MM-DD`、IP は IPv4/IPv6、ポート番号などは整数のみ受け付けます。空欄で保存すると値をクリアします（Name と選択式の標準項目はクリア不可）。
    * 誰が変更したか（Basic 認証のユーザー名または接続元 IP）は `open-audit-cmdb` コンテナのログにも記録されます。
    * `OA_API_USER` / `OA_API_PASS` が未設定の場合は閲覧専用になります。
* **Rocky Linux 対応済み GUI テンプレート:** `scripts/audit_linux.sh` をコンテナ内の原本へ読み取り専用（`:ro`）でマウントしており、Web UI からダウンロードするだけで「Rocky Linux 対応済み＋環境ごとの送信先 URL 自動挿入済み」のスクリプトを取得できます。
* **グループ URL リダイレクト:** `/open-audit/index.php/devices?sub_resource=group&sub_resource_id=<ID>` へのアクセスを `/index.php/groups/<ID>/execute` へ 301 リダイレクトします。
* **日次バックアップ:** `db-backup` コンテナにより、MariaDB のダンプおよび関連ファイルを `./backups/` 配下へ自動保存します。

## ディレクトリ構成

```text
open-audit-docker/
├── .env.example                    # 環境変数のテンプレート
├── .gitignore                      # 機密情報・バックアップ実ファイルの除外設定
├── compose.yml                     # Docker Compose 定義（5コンテナ構成）
├── db-backup.sh                    # 日次バックアップ実行スクリプト
├── init-letsencrypt.sh             # Let's Encrypt 初回SSL証明書取得スクリプト（マルチドメイン対応）
├── auth/                           # Basic認証用 .htpasswd 配置ディレクトリ
├── backups/                        # バックアップ出力先ディレクトリ
├── open-audit/
│   ├── Dockerfile                  # Open-AudIT 6.0.4 イメージ定義（mod_proxy有効化済み）
│   ├── apache-site.conf.template   # Open-AudIT 用 Apache VirtualHost テンプレート
│   ├── cmdb-site.conf.template     # CMDB サブドメイン用 Apache VirtualHost テンプレート
│   └── entrypoint.sh               # 起動時初期化（CI4 .env / アクセス制限 / DB初期化）
├── open-audit-cmdb/
│   ├── Dockerfile                  # FastAPI + uvicorn イメージ定義
│   ├── requirements.txt            # Python 依存パッケージ
│   └── app/
│       ├── main.py                 # ルーティング（一覧・詳細・DataTables API・CSV 出力）
│       ├── db.py                   # MariaDB Read-Only 接続・検索/詳細取得クエリ
│       ├── sections.py             # デバイス詳細のセクション定義（標準 GUI と同じ構成・列）
│       ├── views.py                # 詳細画面の表示データ組み立て（タブ・タイル・通知）
│       ├── ui.py                   # 状態表示・タグの部品（デザインシステム）
│       ├── oa_api.py               # Open-AudIT JSON API クライアント（デバイス情報の更新）
│       ├── edits.py                # デバイス情報・カスタムフィールド編集の入力チェック・一括更新
│       ├── templates/              # Jinja2 テンプレート（base / devices_list / device_read）
│       └── static/                 # CSS・JS・同梱ライブラリ（vendor/README.md にライセンス一覧）
└── scripts/
    └── audit_linux.sh              # Rocky Linux 対応済み監査スクリプト原本（GUI連携用）
```

### コンテナ構成

| サービス名 | コンテナ名 | 役割 |
|---|---|---|
| `open-audit` | `open-audit-web` | Open-AudIT 6.0.4 本体（Apache / PHP）＋ CMDB リバースプロキシ |
| `open-audit-cmdb` | `open-audit-cmdb` | 独自 CMDB Web UI（FastAPI / CMDB Console デザイン / DataTables、ホストネットワークで `127.0.0.1:8000` のみ待ち受け） |
| `db` | `open-audit-db` | MariaDB 11.4（`127.0.0.1:3306`） |
| `certbot` | `open-audit-certbot` | Let's Encrypt 証明書の自動更新 |
| `db-backup` | `open-audit-backup` | DB・設定ファイルの日次バックアップ |

## CMDB Web UI 仕様

CMDB（`open-audit-cmdb`）の現在の仕様です。機能を変更したときは、この節も合わせて更新します。

### 全体構成

| 項目 | 内容 |
| --- | --- |
| 技術 | FastAPI + Jinja2、jQuery / DataTables 2 / Bootstrap 5.3（グリッド・ドロップダウン・モーダル・トーストの部品として利用）/ IBM Plex Sans JP・Plex Mono フォント / Lucide アイコン（すべて `app/static/vendor/` に同梱、CDN 不使用） |
| デザイン | デザインシステム「CMDB Console」（IBM Carbon v11 Gray 10 ベース）。トークン（色・文字・余白・サイズ）は `app/static/css/cmdb.css` の CSS 変数 `--cds-*`、状態表示・タグの対応表は `app/ui.py` と `app/static/js/cmdb.js` |
| 読み取り | MariaDB に読み取り専用ユーザー `cmdb_read` で直接接続（`app/db.py`）。書き込みは一切しない |
| 書き込み | Open-AudIT の JSON API（`PATCH /index.php/devices/{id}`）経由のみ（`app/oa_api.py`）。`OA_API_USER` / `OA_API_PASS` が空なら閲覧専用 |
| 公開 | ホストネットワークで `127.0.0.1:${CMDB_PORT}` に待ち受け、Apache の `CMDB_DOMAIN` VirtualHost からリバースプロキシ（`CMDB_ALLOWED_IPS`・任意の Basic 認証） |
| API 接続先 | `https://127.0.0.1`（`Host: ${DOMAIN}`、証明書検証なし）。127.0.0.1 / ::1 からのアクセスは Open-AudIT の `ALLOWED_IPS`・Basic 認証の対象外 |
| アイコン | Open-AudIT コンテナ内の画像を Apache が `/oa/icons/`・`/oa/device_images/` として配信 |
| 静的ファイル | テンプレートは `static_url()` で `?v=<内容のハッシュ>` 付き URL を出力し、長期キャッシュ（immutable）。ハッシュなしの URL は `no-cache`、HTML は `no-store`。更新後に古い JS が使われることはない |

### 画面

共通の骨格（UI シェル）：黒いヘッダー帯（48px）、左に幅 256px のサイドナビ（デバイス / Open-AudIT を開く）、本文は背景 `#f4f4f4` の上に白いタイルを並べる。角丸なし、枠線ではなく面の色の違いで区切る。書体は IBM Plex Sans JP、IP・ホスト名・FQDN・シリアル・MAC・UUID は IBM Plex Mono。画面幅 767px 以下ではサイドナビが本文の上に移る。

* **デバイス一覧（`/devices`）**
  * 上部：絞り込みのドロップダウン（OS Family / Type / Status / Environment / Organisation / Location、件数付き）とカスタムフィールド（list 型は選択、それ以外は部分一致）。選ぶとすぐ反映。詳細画面の「同じ値のデバイス」リンク（Manufacturer など）で付いた条件はチップで表示し、× で外せる。
  * 表：DataTables のサーバーサイド処理（`/api/devices`）。表の上の帯に件数・検索欄・「表の設定」（表示する列の選択）・「CSV で書き出す」（`/devices/export.csv`、Excel 向け BOM 付き UTF-8）。列ごとの検索行、ソート、表の下に表示件数・件数・ページ送り。
  * 既定の列と並び順は Open-AudIT 標準の一覧と同じ（ID / Icon / Type / Name / IP / DNS FQDN / Description / OS Family / Manufacturer / Status / Identification、Name の昇順）。Organisation・Location・Model・カスタムフィールドなどは「表の設定」で表示でき、選んだ列はブラウザに保存される。
  * 並べ替え：並べ替え中の列だけに上向き（昇順）／下向き（降順）の矢印を表示し、ほかの列は見出しにカーソルを合わせると上下の矢印が出る。
  * 状態はアイコン＋文字（Production＝✓ 稼働中、Maintenance / Retired / Unallocated＝⊖、Deleted / Lost＝×）。環境は「本番」が青タグ、それ以外は灰色タグ。
  * 絞り込みは URL のクエリ（`os_family=`, `type=`, `status=`, `org_id=`, `cf_<id>=` など）で表し、ブックマーク可能。
  * 編集が有効なときは先頭にチェックボックス列が付く。行を選ぶと表の上の帯が青い一括操作バー（「n 件選択中」・項目を一括編集・キャンセル）に切り替わる。
* **デバイス詳細（`/devices/{id}`）**
  * 上から：パンくず → 名前と状態・環境・クラスのタグ → 操作ボタン（「Open-AudIT で開く」、編集が有効なら「編集」）→ Owner または Maintenance Expires が空なら警告の通知 → 重要な属性のタイル 6 つ（IP / OS / メーカー・モデル / CPU・メモリ / 組織・場所 / 最終監査）→ タブ。
  * タブ：「概要」（左に Summary・Details・IP Addresses・Location・Purchase・Windows・SNMP・Cloud・Cellular・FirstWave、右に Fields・最近の変更（Edit Log の新しい 5 件）・Applications・Cluster・Credentials・Attachments・Images）、「ハードウェア」「ソフトウェア」「設定」（その分類のうちデータのあるセクションを 2 列で表示、タブの数字はセクション数）、「変更履歴」（Edit Log・Change Log・Audit Log・Discovery Log、数字は行数の合計）。
  * 各セクションは白いタイル。項目と値のセクションは「項目名（太字）／値」の表、部品のセクションは灰色の見出し行の表。11 行以上ある表にはページ送りと検索欄が付く。空の値は「—」、Owner と Maintenance Expires が空なら赤字で「未設定」。
  * URL の `#hardware` などでタブを、`#disk` などのセクション名でそのセクションを含むタブを直接開ける。
  * 定義は `app/sections.py`（セクション）と `app/views.py`（タブへの割り当て・タイル）。部品テーブルは `current = 'y'` の行のみ。ログ系は最新 1000 行まで。認証情報は名前・種類・説明のみ表示（中身は読まない）。

### 編集できる項目

Open-AudIT 6.0.4 Community の標準デバイス画面で編集できる項目と同じです（`app/sections.py` の `EDITABLE_COLUMNS`、全 63 項目）とカスタムフィールド。

| セクション | 項目（太字は選択式） |
| --- | --- |
| Summary | Name、**Organisation**、Manufacturer、OS Group、IP、**Status**、Model、OS Name、**Type**、**Environment**、Serial、Description |
| Details | Hostname、DNS Hostname、Form Factor、OS Family、Domain、DNS Domain、**Class**、OS Installation Date、FQDN、DNS FQDN、Function |
| Cellular Details | Service Number / Network / Type / Provider / Plan、Serial IMEI、Serial SIM、Unlock PIN |
| FirstWave | **NMIS Manage**（Yes/No）、NMIS Name / Notes / Group / Role / Business Service / Customer / Poller、OMK UUID |
| Location | **Location**、Owner、Switch Device ID、Switch Port、Patch Panel、Patch Panel Port |
| Purchase | Purchase Invoice / Order Number / Cost Center / Vendor / Amount / Date / Service Contract Number、Asset Number、Asset Tag、Lease Expiry Date、End Of Production / Service / Life、Warranty Duration / Expires / Status、Maintenance Expires |
| Fields | すべてのカスタムフィールド（FirstWave 用を除く） |

編集できないもの：監査で取得される各セクション（ソフトウェア・ディスク等）、カスタムフィールドの定義、添付ファイル・画像、認証情報、デバイスの追加・削除、ディスカバリー等の実行。これらは Open-AudIT 標準画面で行います。

### 編集の仕様

* **操作**
  * 詳細画面：行にカーソルを合わせると出る鉛筆（「編集」ボタンを押すと全項目に常に表示）→ 変更 →「保存」（または Enter）、「キャンセル」（または Esc）で取り消し。見出し・タイル・通知に出る項目（Name / Organisation / Location / Status / Environment / Class / Owner / Maintenance Expires / IP / Manufacturer / Model / OS Name）を保存するとページを再読み込み。
  * 一覧：行をチェック（ページをまたいで保持、見出しのチェックで表示中のページを全選択）→ 青い帯の「項目を一括編集」→ 項目と値を選んで「変更を保存」→ 画面内に変更内容の確認が出るので「確定して保存」。一度に最大 500 台。
  * 一括編集では値が既に同じデバイスは書き込まない（Edit Log を汚さない）。結果は「更新 / 変更なし / 失敗」の台数で表示。
  * 一括編集で選べない項目（1 台ごとに異なるはずのもの）：Name、IP、Serial、Hostname、DNS Hostname、FQDN、DNS FQDN、Service Number、Serial IMEI、Serial SIM、Unlock PIN、NMIS Name、OMK UUID、Asset Number、Asset Tag、Switch Port、Patch Panel Port。
* **選択肢**
  * Status / Type / Environment / Class：Open-AudIT の Attributes（`attributes` テーブル）。
  * Organisation：`OA_API_USER` の Orgs とその配下の組織のみ。Location：それらの組織と Default Organisation に属するロケーション。Open-AudIT の API は存在しない組織 ID でも受け付けてしまい、範囲外の組織へ移すと API から操作できなくなるため、CMDB 側で制限しています。
  * 選択肢と項目定義は 60 秒キャッシュ。現在値が選択肢にない場合は「（選択肢にない値）」として表示。
  * FirstWave の Group / Role などは標準画面では NMIS 連携から選ぶが、CMDB では自由入力。
* **入力チェック（`app/edits.py`）**
  * 日付：`YYYY-MM-DD`。空欄は Open-AudIT の「日付なし」値 `2000-01-01` として保存（カスタムフィールドは空文字）。
  * IP：IPv4 / IPv6。整数項目：0 以上の整数（空欄は 0、Switch Device ID は空）。
  * 文字数：列の長さまで（mediumtext は 10000 文字、カスタムフィールドは 1000 文字）。制御文字は除去、前後の空白は削除。
  * Name と選択式の標準項目は空にできない。選択式は選択肢以外を拒否。
* **記録**
  * Open-AudIT 側：各デバイスの Edit Log に `source=user` として記録（変更者は API 用アカウント）。ユーザー編集は監査より優先されるため、監査で取得される項目を手で変えると以後の監査ではその項目は上書きされない（Open-AudIT の仕様）。
  * CMDB 側：`cmdb.edits` ロガーに操作者（Apache の Basic 認証ユーザー名、なければ接続元 IP）と値を記録（`docker compose logs open-audit-cmdb | grep cmdb.edits`）。
* **安全対策**
  * 編集 API（`POST /api/devices/{id}/fields`、`POST /api/devices/bulk/fields`）は `X-Requested-With: cmdb` ヘッダー、JSON 本文、同一 Origin を必須とし、CSRF を防止。
  * Open-AudIT のログインセッションは CMDB 内で保持し、期限切れ（401/403）時は 1 回だけ再ログインして再試行。

### 編集 API

| メソッド・パス | 本文 | 応答 |
| --- | --- | --- |
| `POST /api/devices/{id}/fields` | `{"field": "<列名 または cf_<id>>", "value": "..."}`（旧形式 `field_id` も可） | `{"value": "<保存後の値>", "reload": true/false}` |
| `POST /api/devices/bulk/fields` | `{"field": "...", "value": "...", "device_ids": [1, 2]}` | `{"updated": n, "unchanged": n, "failed": [{"id": n, "error": "..."}]}` |

エラー時は `{"error": "<メッセージ>"}`（入力不正 400、編集無効・不正リクエスト 403、JSON 以外 415、Open-AudIT 側エラー 502）。

## 導入手順（新規環境構築）

### 前提条件

* Linux サーバー（Docker Engine / Docker Compose プラグイン導入済み）
* 使用するドメイン（`DOMAIN` および `CMDB_DOMAIN`）の DNS A レコードがサーバーのグローバル IP を向いていること
* ファイアウォール等で TCP `80` / `443` 番ポートが開放されていること

### 1. リポジトリの取得と `.env` の作成

```bash
git clone <リポジトリURL> open-audit-docker
cd open-audit-docker
cp .env.example .env
vi .env
```

`.env` で環境に合わせて以下を設定してください。

| 変数名 | 説明 | 設定例 |
|---|---|---|
| `DOMAIN` | Open-AudIT にアクセスする FQDN | `audit.example.com` |
| `DB_NAME` / `DB_USER` / `DB_PASS` / `DB_ROOT_PASS` | MariaDB の接続情報 | 任意の強固なパスワード |
| `ALLOWED_IPS` | Open-AudIT 管理画面の許可 IP（スペース区切り。全許可は `all`） | `"203.0.113.10 198.51.100.0/24"` |
| `AUDIT_ALLOWED_IPS` | 監査データ POST 送信元の許可 IP（全許可は `all`） | `"all"` |
| `ENABLE_BASIC_AUTH` | Open-AudIT 管理画面の Basic 認証有効化（`true` / `false`） | `false` |
| `CMDB_DOMAIN` | 独自 CMDB Web UI にアクセスする FQDN（空なら無効） | `cmdb.example.com` |
| `CMDB_PORT` | ホスト内部で CMDB が待ち受けるポート | `8000` |
| `CMDB_ALLOWED_IPS` | CMDB 画面の許可 IP（スペース区切り） | `"127.0.0.1 ::1 203.0.113.10"` |
| `CMDB_ENABLE_BASIC_AUTH` | CMDB 画面の Basic 認証有効化（`true` / `false`） | `false` |
| `CMDB_DB_USER` / `CMDB_DB_PASS` | CMDB が使用する MariaDB Read-Only ユーザー情報 | `cmdb_read` / 任意のパスワード |
| `OA_API_USER` / `OA_API_PASS` | CMDB からデバイス情報を編集するための Open-AudIT アカウント（`org_admin` ロール）。空なら閲覧専用 | `cmdb_api` / 任意 |
| `TZ` | タイムゾーン | `Asia/Tokyo` |

### 2. （任意）Basic 認証ファイルの作成

`ENABLE_BASIC_AUTH=true` または `CMDB_ENABLE_BASIC_AUTH=true` にする場合は、`auth/.htpasswd` を作成します。

```bash
# httpd-tools (RHEL系) または apache2-utils (Debian系) の htpasswd を使用
htpasswd -c auth/.htpasswd <ユーザー名>
```

### 3. コンテナのビルドと起動

```bash
docker compose up -d --build
docker compose ps
```

初回起動時は `entrypoint.sh` が MariaDB の起動を待機し、初期スキーマ投入と一時的な自己署名証明書（ダミー証明書）の作成を自動で行います。全コンテナが `Up`（`db` は `healthy`）になっていることを確認してください。

### 4. MariaDB に CMDB 用 Read-Only ユーザーを作成

`open-audit-cmdb` からデータベースを安全に参照するため、`SELECT` 権限のみを持つ専用ユーザーを作成します。

```bash
set -a && source .env && set +a
docker compose exec -T db mariadb -u root -p"${DB_ROOT_PASS}" -e "
  CREATE USER IF NOT EXISTS '${CMDB_DB_USER}'@'%' IDENTIFIED BY '${CMDB_DB_PASS}';
  ALTER USER '${CMDB_DB_USER}'@'%' IDENTIFIED BY '${CMDB_DB_PASS}';
  GRANT SELECT ON \`${DB_NAME}\`.* TO '${CMDB_DB_USER}'@'%';
  FLUSH PRIVILEGES;
"
```

### 5. Let's Encrypt SSL 証明書の取得

#### 新規構築時（初回取得）

`CMDB_DOMAIN` が `.env` に設定されていれば、`DOMAIN` と `CMDB_DOMAIN` のマルチドメイン証明書を自動取得します。

```bash
./init-letsencrypt.sh
```

#### 既存の Open-AudIT 環境へ後から `CMDB_DOMAIN` を追加する場合

```bash
set -a && source .env && set +a
docker compose run --rm --entrypoint certbot certbot certonly \
  --webroot -w /var/www/certbot \
  --cert-name "${DOMAIN}" \
  --expand \
  -d "${DOMAIN}" \
  -d "${CMDB_DOMAIN}"

docker compose exec open-audit apache2ctl graceful
```

完了後、`https://<DOMAIN>/` および `https://<CMDB_DOMAIN>/` にブラウザでアクセスし、正規の SSL 証明書で画面が表示されることを確認します。

### 6. （任意）CMDB 編集用の Open-AudIT アカウントを作成

CMDB からデバイス情報を編集する場合は、Open-AudIT に専用アカウントを作成します。

1. Open-AudIT に管理者でログインし、**Admin → Users → Create Users** を開きます。
2. 名前（例: `cmdb_api`）とパスワードを設定し、**Roles** に `org_admin`、**Orgs** に編集対象の組織を指定して作成します。
   * Orgs に指定した組織の配下の組織も対象になります。通常は最上位の `Default Organisation` だけを選べば全組織を編集できます。
   * `user` ロールは devices の更新権限がないため、編集時にエラーになります。
3. `.env` の `OA_API_USER` / `OA_API_PASS` に設定し、CMDB コンテナを再作成します。

```bash
docker compose up -d --force-recreate open-audit-cmdb
```

CMDB のヘッダー帯右端が「編集できます（Open-AudIT 経由で保存）」になり、デバイス詳細に「編集」ボタン、一覧に行選択のチェックボックスが表示されれば有効です。Edit Log 上の変更者はこのアカウントになるため、実際の操作者は `docker compose logs open-audit-cmdb | grep cmdb.edits` で確認できます。

## 監査スクリプトの運用方法（GUI 連携）

`scripts/audit_linux.sh` はコンテナ内の `/usr/local/open-audit/other/audit_linux.sh` に読み取り専用でマウントされています。
（標準の `Open-AudIT_6.0.4` からの変更点は、Rocky Linux の OS 名正規化および `EXECUTABLES` セクションへの `'Rocky'` 追加のみです。）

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
> ```bash
> sudo bash ./audit_linux.sh debugging=4
> ```

## 設定変更・メンテナンス手順

### 既存環境をこのリポジトリの最新版に更新する場合

`git checkout` だけでは GitHub の新しいコミットは取り込まれません。必ず fetch / pull してからビルドします。

```bash
cd ~/open-audit-docker
git fetch origin
git checkout <ブランチ名>
git pull --ff-only origin <ブランチ名>
git log --oneline -3   # 最新のコミットになっているか確認
docker compose up -d --build --force-recreate open-audit open-audit-cmdb
```

`.env` は Git 管理外のため pull では変わりません。新しい設定項目は `.env.example` と見比べて追記します。

### `.env`（IP 制限やドメイン、CMDB 設定）を変更した場合

```bash
docker compose up -d --force-recreate open-audit open-audit-cmdb
docker compose exec open-audit apache2ctl configtest
```

### `open-audit/` または `open-audit-cmdb/` 配下のコードを変更した場合

```bash
# Open-AudIT (Apache) 側を変更した場合
docker compose up -d --build --force-recreate open-audit
docker compose exec open-audit apache2ctl configtest

# CMDB Web UI 側を変更した場合
docker compose up -d --build --force-recreate open-audit-cmdb
```

### CMDB Web UI を Apache を通さずに確認する場合（開発用）

`OA_PUBLIC_DIR` に Open-AudIT の `public` ディレクトリを指定すると、`/oa/icons/` と `/oa/device_images/` を uvicorn から配信するため、Apache なしでもアイコン付きで表示できます。

```bash
cd open-audit-cmdb
pip install -r requirements.txt
DB_HOST=127.0.0.1 DB_PORT=3306 DB_USER=cmdb_read DB_PASS=<パスワード> DB_NAME=openaudit \
OA_BASE_URL=https://<DOMAIN> OA_PUBLIC_DIR=/path/to/open-audit/public \
uvicorn app.main:app --reload --port 8000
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
grep -rn $'\r' compose.yml db-backup.sh init-letsencrypt.sh open-audit/ open-audit-cmdb/ scripts/ || echo "OK: CRLFなし"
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

*確認:* ブラウザで Open-AudIT および CMDB にアクセスし、登録済みのデバイス一覧や設定が復元されていることを確認してください。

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
docker compose logs --tail=50 open-audit-cmdb
docker compose logs -f open-audit-cmdb
docker compose logs --tail=50 db
docker compose logs --tail=50 certbot
docker compose logs --tail=50 db-backup
```

### 2. Apache ログ・設定の確認

```bash
# SSL アクセスログ・エラーログの確認
docker compose exec open-audit tail -n 50 /var/log/apache2/open-audit-ssl-access.log
docker compose exec open-audit tail -n 50 /var/log/apache2/open-audit-ssl-error.log

# Apache 設定構文と VirtualHost の確認
docker compose exec open-audit apache2ctl configtest
docker compose exec open-audit apache2ctl -S

# 生成されたアクセス制限設定の確認（Open-AudIT / CMDB）
docker compose exec open-audit cat /etc/apache2/conf-available/open-audit-access.conf
docker compose exec open-audit cat /etc/apache2/conf-available/cmdb-access.conf
```

### 3. Open-AudIT（CodeIgniter 4）アプリケーションログの確認

```bash
docker compose exec open-audit ls -lt /usr/local/open-audit/writable/logs/
docker compose exec open-audit tail -n 50 /usr/local/open-audit/writable/logs/log-$(date +%Y-%m-%d).log
```

### 4. よくある症状と確認ポイント

* **CMDB を更新した後、一覧が空になる・鉛筆ボタンが反応しない**
  * 旧版の CMDB は静的ファイルにキャッシュ指定がなく、ブラウザが更新前の JS をそのまま使っていたためです。現在はファイル内容のハッシュ付き URL で配信するため起きませんが、旧版から更新した直後は一度だけ **Ctrl + F5**（Mac は Cmd + Shift + R）で強制再読み込みしてください。
  * 確認：ページのソースで `devices_list.js?v=...` のように `?v=` が付いていれば新しい版です。
* **CMDB で項目を保存するとエラーになる**
  * `Open-AudIT へのログインに失敗しました`：`.env` の `OA_API_USER` / `OA_API_PASS` を確認し、`docker compose up -d --force-recreate open-audit-cmdb` で再作成します。
  * `no permission` / `HTTP 403`：アカウントのロールが `org_admin` か、対象デバイスの組織が Orgs（またはその配下）に含まれているか確認します。
  * Organisation / Location の選択肢に目的の組織・ロケーションが出ない：`OA_API_USER` の Orgs を確認します（選択肢は 60 秒キャッシュされます）。
  * `Open-AudIT に接続できません`：`open-audit` コンテナが起動しているか、`docker compose exec open-audit apache2ctl -S` で `DOMAIN` の VirtualHost が 443 で有効か確認します（CMDB は `https://127.0.0.1` に `Host: DOMAIN` で接続します）。
* **CMDB 画面で `Internal Server Error`（HTTP 500）が出る**
  1. `docker compose logs --tail=60 open-audit-cmdb` で Traceback を確認します。
  2. `Access denied for user 'cmdb_read'` の場合：導入手順 4 の MariaDB Read-Only ユーザー作成・パスワード再設定を実行し、`docker compose up -d --force-recreate open-audit-cmdb` で再起動します。
  3. コンテナ単体の疎通確認：`curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/` で `200` が返るか確認します。
* **別サーバーから `audit_linux.sh` を実行しても登録されない**
  1. 対象サーバーで `sudo bash ./audit_linux.sh debugging=4` を実行し、レスポンスを確認します。
  2. `403 Forbidden` の場合：`.env` の `AUDIT_ALLOWED_IPS` に送信元 IP（または `all`）が含まれているか確認し、コンテナを再作成します。
  3. 送信処理自体がスキップされる場合：対象サーバーに `which` と `curl`（または `wget`）がインストールされているか確認します。
* **初回起動ログに `ERROR 1227 ... SET USER privilege` が出ていた（旧版の entrypoint で構築した環境）**
  * 初期スキーマ投入の最後でストアド関数 `cidr_to_mask` の作成に失敗していた状態です（テーブルは投入済み）。現在の `entrypoint.sh` は起動時に関数の有無を確認して自動で作成するため、`docker compose up -d --build --force-recreate open-audit` で再作成すれば補完されます。
  * 確認: `docker compose exec -T db mariadb -u root -p"${DB_ROOT_PASS}" -N -e "SELECT routine_name FROM information_schema.routines WHERE routine_schema='${DB_NAME}';"` で `cidr_to_mask` が表示されれば OK です。
* **`http://<DOMAIN>/.well-known/acme-challenge/` にアクセスすると 404 になる**
  * **正常です。** Certbot は発行・更新時のみ一時ファイルを配置してすぐ削除するため、普段は空です。
* **公式の標準 `audit_linux.sh` との差分を確認したい**
  ```bash
  docker compose exec open-audit git -C /usr/local/open-audit diff -- other/audit_linux.sh
  ```
