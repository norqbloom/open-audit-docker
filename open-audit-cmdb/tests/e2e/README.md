# CMDB 画面テスト（Playwright）

CMDB の画面を本物のブラウザ（Chromium）で自動操作して確かめるテストです。ログイン、アカウント管理、権限、デバイス一覧、デバイス詳細と、デザインシステムの部品の確認項目を通します。

次のようなときに流します。

- CMDB の画面・テンプレート・JS・CSS を直したとき
- Carbon（`@carbon/web-components`・`@carbon/styles`）の版を上げたとき。2.70.0 の不具合の直し方（下の表）がまだ要るかも確かめられます。

> **本番では実行しないでください。** テストは一時的なアカウントを作って消し、デバイスの Description などを書き換えてから元に戻します。途中で止まると値が戻らないことがあるので、テスト用の環境で流します。

## 用意するもの

- 動いている CMDB（テスト用の環境。Docker Compose で立てたもの）と、そこにある**管理者アカウント**
- 2 台以上のデバイスが入った Open-AudIT（編集用の Open-AudIT アカウント `OA_API_USER` / `OA_API_PASS` も設定しておく）
- Node.js 20 以上

ブラウザは Playwright 1.63.0 の Chromium を使います。

```bash
cd open-audit-cmdb/tests/e2e
npm ci --ignore-scripts
npx playwright install chromium
```

`npm` は必ず `--ignore-scripts` を付けて実行します（リポジトリの決まり）。

## 実行

```bash
cd open-audit-cmdb/tests/e2e
CMDB_BASE_URL=https://cmdb.test.example \
CMDB_ADMIN_USER=admin CMDB_ADMIN_PASSWORD='<管理者のパスワード>' \
CMDB_E2E_ALLOW_WRITES=1 \
npm test
```

結果は画面に1行ずつ出ます。失敗したときは `playwright-report/`（`npx playwright show-report`）と `test-results/` に、失敗した時点の画面の様子が残ります。

一部だけ流すとき：

```bash
npm test -- specs/list.spec.js
```

```bash
npm test -- -g "一括編集"
```

### 環境変数

| 変数 | 必須 | 内容 |
|---|---|---|
| `CMDB_BASE_URL` | ○ | CMDB の URL（例 `https://cmdb.test.example`） |
| `CMDB_ADMIN_USER` / `CMDB_ADMIN_PASSWORD` | ○ | パスワードでログインできる管理者アカウント |
| `CMDB_E2E_ALLOW_WRITES` | ○ | `1` を付けたときだけ動く（本番での実行を防ぐ） |
| `CMDB_E2E_DEVICE_ID` | | 詳細画面のテストに使うデバイスの ID。省くと一覧の先頭のデバイス。26 行以上の表（ソフトウェアなど）がある機器を選ぶと、長い表のテストも通る |
| `CMDB_E2E_GOOGLE_URL` | | Google ログインのテストに使う偽の Google サーバーの URL（下の「Google ログインのテスト」）。省くとそのテストは飛ばす |
| `CMDB_E2E_RESOLVE` | | DNS に登録していないテスト用の名前を使うとき、`cmdb.test.local=127.0.0.1` のように名前と IP を指定する |
| `CMDB_E2E_NO_PROXY` | | `1` でブラウザがプロキシを使わない |

テスト用の環境が自己署名の証明書でも動きます（証明書の誤りを無視します）。

## テストの流れ

1. **準備（`global-setup.js`）**：管理者でログインし、前回の残りの `e2e-` で始まるアカウントを消してから、一時的な**編集者**と**閲覧者**を作ります。3 人のログイン状態を `.auth/` に保存します。
2. **テスト（`specs/`）**：1 本ずつ順に流します（データを書き換えるので並べて流さない）。
3. **後片付け（`global-teardown.js`）**：`e2e-` で始まるアカウントをすべて消し、`.auth/` を消します。

書き換えた値は、各テストの終わりに元の値へ戻します。一括編集の失敗のテストは、サーバーの返事を差し替えるので何も保存しません。

## 確かめていること

| ファイル | 内容 |
|---|---|
| `specs/auth.spec.js` | ログインしていないときの動き（画面はログイン画面へ、API は 401）、ログイン画面の入力欄の属性、パスワードの誤りの通知、マウス・Enter・Space でのログインとログアウト、**日本語変換を確定する Enter では送信しない**、外のサイトへの移動の禁止、CSRF |
| `specs/shell.spec.js` | ヘッダー帯とメニュー（広い画面では常に表示、スマホ幅では開閉）、手書きの `cds--btn` が残っていない、Primary ボタンは1つ、アイコンだけのボタンの名前、権限のタグ、トーストの表示時間と重なり、値の `<` `&` が文字として出る |
| `specs/accounts.spec.js` | アカウントの追加・変更・無効化・パスワードの設定と外し・削除（選択欄・チェックボックス・押したボタンの値がサーバーに届く）、必須の欄、短いパスワード、自分のパスワード変更、閲覧者と編集者の権限 |
| `specs/list.spec.js` | 検索欄、列ごとの検索、ページ送り（日本語の表示・件数の記憶・横スクロールで動かない）、並べ替え、絞り込み（選択欄・Enter・日本語変換・チップ）、「表の設定」の小窓、CSV、行の選択と一括操作バー、一括編集の窓（フォーカス・閉じ方・Tab・2段階の保存・エラー表示）と**窓を開いてもページが動かないこと** |
| `specs/detail.spec.js` | パンくず、タブ（URL の `#`、矢印キーのあとの Enter・Space）、長い表のページ送りと検索、項目の編集（保存ボタン・Enter・日本語変換・Esc・選択の項目・入力の誤り） |
| `specs/google.spec.js` | Google ログイン（登録済みのアドレスはログインでき、未登録・許可外のドメイン・未確認のアドレスは断られる） |

### Carbon 2.70.0 の不具合の直し方を見張るテスト

| 直し方（場所） | テスト |
|---|---|
| 選択欄の「すべて」「(なし)」が空白に見える（`carbon/web-components.js` の `CDSSelect`） | `list.spec.js` 「選択欄はすぐ反映し、『すべて』で外れる」 |
| タブで矢印キーのあと Enter・Space を押すと最初のタブに戻る（`carbon/web-components.js` の `CDSTabs`） | `detail.spec.js` 「押したタブのパネルだけが出て…」 |
| 窓を開くとページがスクロールする（`devices_list.html` で `enable-dialog-element` を使わない、`cmdb.js` のスクロール止め） | `list.spec.js` 「窓：開いてもページが動かず…」 |
| 閉じるボタンの横にスクロールバーが出る（`cmdb.css` の `cds-modal-header`） | `list.spec.js` 「窓：開いてもページが動かず…」（`overflow-y: visible` を確かめる） |

Carbon の版を上げたら、直し方を外して上のテストが通るか確かめます。通れば、その直し方は要りません。

## Google ログインのテスト

`fake-google/server.py` は、Google の代わりに決まったアカウントを返す偽のサーバーです（テスト用の環境だけで使う）。

1. 偽のサーバーを起動します。

   ```bash
   python3 fake-google/server.py 9999
   ```

2. テスト用の環境の CMDB に、次の環境変数を設定して起動し直します（Compose の上書きファイルなどで）。

   ```text
   GOOGLE_CLIENT_ID=test-client
   GOOGLE_CLIENT_SECRET=test-secret
   GOOGLE_AUTH_URL=http://127.0.0.1:9999/auth
   GOOGLE_TOKEN_URL=http://127.0.0.1:9999/token
   GOOGLE_USERINFO_URL=http://127.0.0.1:9999/userinfo
   GOOGLE_ALLOWED_DOMAINS=example.co.jp,example.com
   ```

   CMDB のコンテナからも偽のサーバーに届くようにします（例：コンテナを `network_mode: host` にする、または URL をコンテナから見えるアドレスにする）。

3. `CMDB_E2E_GOOGLE_URL=http://127.0.0.1:9999` を付けてテストを流します。一時的な編集者のメールアドレスが `e2e-google@example.co.jp` になり、偽のサーバーはそのアドレスでログインさせます。

## テストを足すとき

- 共通の手順（ログイン、アカウントの作成・削除、一覧を開く、値の保存など）は `helpers.js` にあります。
- 数や名前は画面から読み取り、特定のデータに頼らないように書きます。
- データを書き換えたら、`try … finally` で元の値に戻します。
- アカウントのパスワードを変えると、そのアカウントのログインがすべて切れます。保存したログイン状態（編集者・閲覧者）は使わず、テストの中で一時的なアカウントを作ってください。
