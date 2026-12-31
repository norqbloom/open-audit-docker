---
name: cmdb-design-system
description: CMDB Console のデザインシステム（IBM Carbon v11 準拠）。画面・コンポーネント・スタイルを作る、直す、レビューするときは必ず使う。CI一覧、CI詳細、フォーム、テーブル、タグ、状態表示、ボタン、色、余白、文字サイズを扱う作業すべてが対象。
---

# CMDB Console デザインシステム

> 返答・報告・ドキュメントはすべて日本語で書く（リポジトリの `CLAUDE.md`）。

この製品の UI は **IBM Carbon Design System v11（ライトテーマ Gray 10）** に準拠する。Carbon の上に、CMDB 用の使い方のルールを足したものがこのデザインシステム。

正本は claude.ai のデザインシステム「CMDB Console」。このフォルダの `reference/` はその写し。食い違ったら正本を優先し、写しを更新する。

## 作業を始める前に読むもの

1. `reference/README.md` — 基本の考え方、画面の骨格、CMDB 固有のルール（必読）
2. 使う部品の `reference/components/<部品名>.md`（UIShell / Breadcrumb / Link / Tabs / Pagination / Button / Search / TextInput / Select / Checkbox / DataTable / StructuredList / StatusIndicator / Tag / InlineNotification / Toast / Modal / Popover）。「実装（`@carbon/web-components`）」と「確認項目」の節があれば、そのとおりに書いて確かめる
3. 値が必要なら `reference/tokens.json`（説明付き）または `reference/tokens.css`
4. 状態アイコンは `reference/icons/`

## このリポジトリでの実装方法（FastAPI ＋ Jinja2、サーバー描画）

`open-audit-cmdb/app/templates/` の Jinja2 テンプレートで画面を作る。React と htmx は使わない。動きは `app/static/js/` の素の JavaScript。

- **部品は `@carbon/web-components` の `<cds-*>` タグ**で書く。対象は、部品の説明に「実装（`@carbon/web-components`）」の節があるものだけ（UIShell、Breadcrumb、Link、Tabs、Pagination、Button、Search、TextInput、Select、Checkbox、Tag、InlineNotification、Toast、Modal、Popover）。
  - フォーム部品と通知は画面に直接書かず、`templates/_cds.html` のマクロ（`text_input`・`select`・`checkbox`・`notification`・`messages`）を呼ぶ。
  - `<cds-button type="submit">` と `<cds-text-input>` の Enter は、それだけではフォームを送信しない。送信は `static/js/cmdb.js` の共通処理が行う（画面ごとに書かない）。
  - トーストは `cmdb.toast(message, kind)`、ヘッダー帯とメニューは `templates/base.html` だけに書く。
  - パンくずは `_cds.html` の `breadcrumb`（`page_header`）、タグは `cds_tag`・`status_tag`・`environment_tag`（`app/ui.py`）と `cmdb.environmentTag`、リンクは `<cds-link>`。
  - 表の下のページ送りは `cmdb.createPagination(sizes, onPage, onSize)`（日本語の文は `cmdb.paginationText`）、小窓は `<cds-popover>` と `data-popover-toggle` を付けたボタン（開閉は `cmdb.js`）。
- 窓（モーダル）は `<cds-modal prevent-close-on-click-outside>`（`enable-dialog-element` は付けない。開くとページがスクロールするため）。最初にフォーカスする欄に `data-modal-primary-focus`、開閉は `modal.open`。開いている間の後ろのスクロール止めは `cmdb.js` が行う。閉じるボタンの横にスクロールバーが出る不具合は `cmdb.css` の `cds-modal-header { overflow-y: visible; }` で直している（部品の見た目を上書きしない決まりのただ一つの例外。`reference/components/Modal.md`）。
- **表（DataTable）・タイル（白い面）・属性の表（StructuredList）は `cds--data-table`・`cds--tile`・`cds--structured-list` のまま。** `<cds-table>`・`<cds-tile>`・`<cds-structured-list>` には移さない（利用者が決定。表は列ごとの検索の行を保つため。`reference/README.md` の「サーバー描画の画面での決まり」）。表のデータの読み込み・ページング・並べ替えは DataTables（と、その動作に必要な jQuery）に任せる。
- デバイス一覧・詳細の本文も、ボタン・入力欄・選択欄・チェックボックス・通知は `<cds-*>` に移行済み（旧マクロの `_cds_legacy.html` は削除した）。JavaScript では値を部品から読み、変化は `cds-checkbox-changed`・`cds-select-selected` で受け取る。JavaScript で `cds-select` を作るときは `id` を `setAttribute` で付ける（`cds-select` には同じ名前のプロパティがあり、`el.id = …` では属性にならない）。
- `cds-select` は値が空の項目（「すべて」「(なし)」）を選ばれた状態で表示できない、`cds-tabs` は矢印キーのあとの Enter・Space で最初のタブに戻る（どちらも 2.70.0）。`open-audit-cmdb/carbon/web-components.js` の修正で直している（`reference/components/Select.md`・`Tabs.md`）。
- `cds-text-input` は `autocapitalize`・`spellcheck` を中の `<input>` に渡さない。`attrs` に書けば `cmdb.js` が写す（`reference/components/TextInput.md`）。
- **同じ画面で、同じ部品を `<cds-*>` と `cds--` の両方で作らない。**
- **読み込み**（すべて同梱。CDN は使わない。本番の環境に Node.js は入れない）:
  - 土台の CSS：`app/static/vendor/carbon/carbon.min.css`（`@carbon/styles` 1.122.0 を `open-audit-cmdb/carbon/carbon.scss` で g10 テーマにビルド。色・文字・テーマと、まだ移行していない部品のため）
  - 部品の JS：`app/static/vendor/carbon/carbon-web-components.min.js`（`@carbon/web-components` 2.70.0 の使う部品だけを esbuild でまとめたもの。`<script type="module">`。部品の一覧は `open-audit-cmdb/carbon/web-components.js`）
  - フォント：`app/static/vendor/ibm-plex/`（IBM Plex Sans JP・Plex Mono の woff2）
  - 部品を足すときは `open-audit-cmdb/carbon/` の手順（`carbon/README.md`）で作り直す。`npm install` には `--ignore-scripts` を付ける。バージョンは2つをそろえて上げる。
- **テーマ**: ページは g10（`carbon.scss` の `:root`）。ヘッダー帯は `<cds-header class="cds--g100">`。
- **独自 CSS**（`app/static/css/cmdb.css`）は配置（並び・間隔・幅）だけ。色・余白・文字は Carbon の CSS 変数を使う：`var(--cds-text-primary)`、`var(--cds-layer-01)`、`1rem`（`spacing-05`）など。`<cds-*>` の中の見た目は `kind`・`size` などの属性で選び、CSS で上書きしない。
- **アイコン**は `app/static/icons/carbon/` の Carbon 公式 SVG（`@carbon/icons` 11.94.0、Apache-2.0）を、テンプレートの `icon(name, cls, size, slot, label)` でインラインにする。`<cds-button>` の中では `slot='icon'`、アイコンだけのリンクには `label` を渡す。足すときは `@carbon/icons` の `svg/32/<名前>.svg` からコピーする。
- 正確な書き方は、まず `reference/components/` の「実装」の節。ない部品は Carbon の公式サイト（carbondesignsystem.com の各コンポーネントの Code）か Storybook で確かめる。正本の書き方どおりに動かないときは、直した内容を `reference/` に反映し、正本への変更として報告する。
- 新しい値や部品が必要になったら、勝手に足さずに、デザインシステムへの追加として提案する。

React で別の画面を作る場合は、`@carbon/react`・`@carbon/icons-react` を使い、`<Theme theme="g10">` で包む。

## トークン名の対応

このシステムの名前は Carbon と同じ。CSS では頭に `--cds-` が付く。

| このシステム | Carbon（CSS） |
|---|---|
| `background` `layer-01` `layer-accent-01` `layer-hover-01` `field-01` | `--cds-background` ほか同名 |
| `border-subtle-01` `border-strong-01` | `--cds-border-subtle-01` `--cds-border-strong-01` |
| `text-primary` `text-secondary` `text-placeholder` `text-on-color` `text-error` | `--cds-text-*` 同名 |
| `link-primary` `link-primary-hover` `interactive` `focus` | 同名 |
| `support-success` `support-warning` `support-error` `support-info` `icon-secondary` | 同名 |
| `button-primary-hover` `button-secondary` | `--cds-button-primary-hover` `--cds-button-secondary` |
| `tag-blue-bg` / `tag-blue-text`（green・red・gray も同様） | `--cds-tag-background-blue` / `--cds-tag-color-blue` |
| `notification-warning-bg` `notification-success-bg` `notification-error-bg` | `--cds-notification-background-warning` `-success` `-error` |
| `overlay` | `--cds-overlay` |
| `ui-shell-header*` | ヘッダー帯に `class="cds--g100"` を付ければ自動で合う（React は `<Theme theme="g100">`） |
| `heading-04` `body-01` `label-01` `code-02` など | 同名の type token（`@include type-style('body-01')`） |
| `spacing-01`〜`spacing-09` | `--cds-spacing-01`〜`09` |

## CMDB 固有のルール（要約。詳しくは README）

- **状態**は `StatusIndicator` の形で出す：16px アイコン＋文字。色だけに頼らない。
  - 稼働中 `checkmark--filled.svg`（support-success）／警告 `warning--alt--filled.svg`（support-warning）／未検出・停止 `error--filled.svg`（support-error）／保守中・廃止 `undefined.svg`（icon-secondary）。React では `CheckmarkFilled` `WarningAltFilled` `ErrorFilled` `Undefined`。
- **環境**は `Tag`：本番＝青、それ以外＝グレー。機器のクラスもグレー。アカウントの権限は管理者＝青、編集者・閲覧者＝グレー。
- **一覧**は `DataTable`：行 48px、セルは折り返さず表ごと横スクロール、名前列は詳細へのリンク、選択時は一括操作バー、下に `Pagination`（横スクロールで動かさない）。既定の列と並びは Open-AudIT の一覧に合わせる。
- IP・ホスト名・シリアル番号は等幅（表と属性は `code-02`）。
- 担当者（Owner）・保守期限（Maintenance Expires）が未設定なら、空欄にせず「未設定」と書き、`text-error` にする。
- プライマリボタンは 1 画面に 1 つ。並べるときは「Tertiary／Primary」の順で右端。
- デバイス詳細の並び：パンくず → 名前とタグ → 主な操作 → 通知 → 重要属性のタイル → タブ（概要・ハードウェア・ソフトウェア・設定・変更履歴）→ 本文。Open-AudIT にない情報（関連 CI、チケットなど）は作らない。
- 編集できるのは管理者と編集者だけ。閲覧者には編集の操作を出さない。

## 仕上げのチェック

- [ ] 色・余白・文字サイズの直書きがない（Carbon の CSS 変数とトークンだけ）
- [ ] 「実装（`@carbon/web-components`）」の節がある部品は `<cds-*>` で書き、`_cds.html` のマクロを通している。移行した画面に `class="cds--btn"` などの手書きが残っていない
- [ ] 節がない部品は `cds--` のマークアップのまま。同じ画面で同じ部品を2通りに作っていない
- [ ] 部品の説明の「確認項目」をすべて確かめた（確かめられなかったものは、そう書く）
- [ ] テスト用の環境で画面テスト（`open-audit-cmdb/tests/e2e/`、`npm test`）を流してすべて通った。新しい部品や動きには、そのテストを足した（本番では流さない）
- [ ] フォームを、マウス、Enter、Space のどれでも送信でき、日本語変換の Enter では送信されない。CSRF の値と押したボタンの `name` が届く
- [ ] アイコンだけのボタンに `tooltip-text`、アイコンだけのリンクは SVG に `aria-label` がある
- [ ] 状態はアイコンの形＋文字で出している
- [ ] 文字のコントラストが 4.5:1 以上（黄色 `support-warning` を文字色に使っていない）
- [ ] ボタン・リンク・入力にキーボードで届き、フォーカス枠が見える
- [ ] 空・読み込み中・エラーのときの表示がある
- [ ] JS を読み込む前に部品の文字や窓が見えない（`cmdb.css` の `:not(:defined)` の決まり。新しいタグは同梱の JS で定義されるようにした）
- [ ] 新しい部品の JS・CSS は同梱した（CDN を使っていない）。バージョンは `@carbon/web-components` 2.70.0・`@carbon/styles` 1.122.0
