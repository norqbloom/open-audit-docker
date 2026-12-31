# CMDB の Carbon（スタイルと Web Components）の作り方

CMDB の画面は、IBM Carbon Design System v11 に準拠したデザインシステム「CMDB Console」で作っています。このフォルダには、画面と一緒に置く Carbon の CSS と JS を作るための設定と手順があります。ここで作るファイルは画面の表示に使うもので、CMDB の実行中にこのフォルダは使いません。

## 作るもの

| 元のファイル | できるファイル | 内容 |
|---|---|---|
| `carbon.scss` | `../app/static/vendor/carbon/carbon.min.css` | `@carbon/styles` のうち使う部品を選んだ CSS。全ページの土台（色・文字・テーマ）と、`cds--` の HTML で書く部品（表・タイル・属性の表）の見た目。g10 テーマ、クラス名の頭は `cds`、文字は IBM Plex Sans JP を先頭にし、Web フォントの読み込みはしない |
| `web-components.js` | `../app/static/vendor/carbon/carbon-web-components.min.js` | `@carbon/web-components` のうち、デザインシステムで `<cds-*>` タグとして使う部品。esbuild で1つの ES モジュールにまとめ、`<script type="module">` で読み込む |

`web-components.js` で読み込んでいる部品：ui-shell、skip-to-content、button、text-input、select、checkbox、notification、breadcrumb、tag（× 付きのタグも。これは tooltip も読み込む）、link、tabs、search、pagination、popover、modal。

できたファイルは2つともリポジトリに入れています。そのため、Docker イメージを作るときに Node.js は要りません。CDN も使いません。

## バージョン

`package.json` と `package-lock.json` で次のバージョンに固定しています。

- `@carbon/web-components` 2.70.0
- `@carbon/styles` 1.122.0

2つは同じ時期の版にそろえます。`package.json` の `overrides` で、Web Components が使う `@carbon/styles` も同じ版にしています。

## Carbon 2.70.0 の不具合の直し方

| 不具合 | 直し方と場所 |
|---|---|
| `cds-select`：値が空の項目（「すべて」「(なし)」）を選んだ状態で表示できない | `web-components.js` で `CDSSelect.prototype.updated` を包み、その項目を選んだ状態にする |
| `cds-tabs`：矢印キーで動いたあと、Enter・Space で最初のタブに戻る | `web-components.js` で `CDSTabs.prototype._handleUserInitiatedSelectItem` を包み、選んだ印を動かす |
| `cds-modal`：窓を開くとページがスクロールする | `enable-dialog-element` を使わず（`../app/templates/devices_list.html`）、開いている間の後ろのスクロールは `../app/static/js/cmdb.js` で止める |
| `cds-modal-header`：閉じるボタンの横にスクロールバーが出る | `../app/static/css/cmdb.css` で `cds-modal-header { overflow-y: visible; }` |

Carbon の新しい版で直っていたら、この直し方を外します。直っているかどうかは、画面テストで確かめられます（下の「Carbon の版を上げる」）。

## 作り直す

`carbon.scss` か `web-components.js` を変えたとき、または Carbon の版を上げたときに実行します。

```bash
cd open-audit-cmdb/carbon
npm ci --ignore-scripts
npm run build
rm -rf node_modules
```

CSS だけなら `npm run build:css`、JS だけなら `npm run build:js` でも作れます。

**`npm` は必ず `--ignore-scripts` を付けて実行します。** 付けないと、`@carbon/web-components` などの Carbon のパッケージが、インストール時に IBM の利用状況を送る仕組み（`ibmtelemetry`）を動かします。インストール時のスクリプトで要るものはありません（esbuild の本体は、別のパッケージとして入ります）。

## Carbon の版を上げる

1. 出てから2週間以上たった版を選びます。
2. `package.json` の2つのパッケージと `overrides` のバージョンを変えます。
3. `npm install --ignore-scripts` を実行し、上の手順で作り直します。
4. テスト用の環境で画面テストを流します（`../tests/e2e/README.md`）。上の不具合の直し方がまだ要るかも、ここでわかります。
5. 画面を目でも確かめます。

## 部品を足す

- **`<cds-*>` の部品：** `web-components.js` に import を足して作り直します。足してよいのは、デザインシステムの部品の説明に「実装（`@carbon/web-components`）」の節があるものだけです。
- **`cds--` の部品：** `carbon.scss` にその部品の `@use` を足して作り直します。

## アイコン

アイコンは `@carbon/icons` の `svg/32/<名前>.svg` を `../app/static/icons/carbon/` にコピーして使います。テンプレートでは `icon('<名前>')` と書くと、SVG がページの中に直接入ります。
