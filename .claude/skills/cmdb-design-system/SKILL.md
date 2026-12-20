---
name: cmdb-design-system
description: CMDB Console のデザインシステム（IBM Carbon v11 準拠）。画面・コンポーネント・スタイルを作る、直す、レビューするときは必ず使う。CI一覧、CI詳細、フォーム、テーブル、タグ、状態表示、ボタン、色、余白、文字サイズを扱う作業すべてが対象。
---

# CMDB Console デザインシステム

この製品の UI は **IBM Carbon Design System v11（ライトテーマ Gray 10）** に準拠する。Carbon の上に、CMDB 用の使い方のルールを足したものがこのデザインシステム。

正本は claude.ai のデザインシステム「CMDB Console」。このフォルダの `reference/` はその写し。食い違ったら正本を優先し、写しを更新する。

## 作業を始める前に読むもの

1. `reference/README.md` — 基本の考え方、画面の骨格、CMDB 固有のルール（必読）
2. 使う部品の `reference/components/<部品名>.md`（Button / Tag / StatusIndicator / DataTable / Tabs / InlineNotification）
3. 値が必要なら `reference/tokens.json`（説明付き）または `reference/tokens.css`
4. 状態アイコンは `reference/icons/`

## このリポジトリでの実装方法（FastAPI ＋ Jinja2 ＋ htmx）

`open-audit-cmdb/app/templates/` の Jinja2 テンプレートに、Carbon の**コンパイル済み CSS** を読み込み、Carbon のクラス名（`cds--`）でマークアップする。React は使わない。

- **読み込み**（`<head>`、バージョンは固定。上げるときは公開から2週間以上たった版にする）:
  ```html
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@carbon/styles@1.121.0/css/styles.min.css">
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+JP:wght@300;400;600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
  ```
- **テーマ**: `<body class="cds--g10">`。ヘッダー帯は `<header class="cds--header cds--g100">`。
- **部品は Carbon のマークアップをそのまま使う。** 同じ見た目を独自 CSS で作らない。例:
  - ボタン `class="cds--btn cds--btn--primary"`（ほかに `--secondary` `--tertiary` `--ghost`）
  - タグ `class="cds--tag cds--tag--blue"`（`--gray` `--green` `--red`）
  - 表 `class="cds--data-table"`（`cds--data-table-container`、一括操作 `cds--batch-actions`、`cds--pagination`）
  - タブ `cds--tabs` / `cds--tabs__nav-item--selected`、通知 `cds--inline-notification cds--inline-notification--warning`
  - 正確なマークアップは Carbon の公式サイト（carbondesignsystem.com の各コンポーネントの Code）か Storybook で確認する。
- **独自 CSS が必要なとき**は、色・余白・文字を直接書かずに Carbon の CSS 変数を使う：`var(--cds-text-primary)`、`var(--cds-spacing-05)`、`var(--cds-layer-01)` など。Carbon にない CMDB 用の値だけ `reference/tokens.css` の変数を使う。
- **アイコン**は `reference/icons/` の Carbon 公式 SVG（Apache-2.0）をインラインで使う。ほかのアイコンが必要なら `@carbon/icons` の `svg/32/<名前>.svg` から足す。
- **htmx** で差し替える部分（`partials/`）も同じクラス名を使い、差し替え後も見た目が崩れないようにする。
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
| `notification-warning-bg` | `--cds-notification-background-warning` |
| `ui-shell-header*` | ヘッダーを `<Theme theme="g100">` で包めば自動で合う |
| `heading-04` `body-01` `label-01` `code-02` など | 同名の type token（`@include type-style('body-01')`） |
| `spacing-01`〜`spacing-09` | `--cds-spacing-01`〜`09` |

## CMDB 固有のルール（要約。詳しくは README）

- **状態**は `StatusIndicator` の形で出す：16px アイコン＋文字。色だけに頼らない。
  - 稼働中 `checkmark--filled.svg`（support-success）／警告 `warning--alt--filled.svg`（support-warning）／未検出・停止 `error--filled.svg`（support-error）／保守中・廃止 `undefined.svg`（icon-secondary）。React では `CheckmarkFilled` `WarningAltFilled` `ErrorFilled` `Undefined`。
- **環境**は `Tag`：本番＝`type="blue"`、それ以外＝`gray`。CI クラスも `gray`。インシデント対応中＝`red`、変更予定＝`blue`。
- **一覧**は `DataTable`：行 48px、セルは折り返さず表ごと横スクロール、名前列は詳細へのリンク、選択時は `TableBatchActions`、下に `Pagination`。
- IP・ホスト名・シリアル番号は等幅（表と属性は `code-02`）。
- 未設定の値は空欄にせず「未設定」と書き、`text-error` にする。
- プライマリボタンは 1 画面に 1 つ。並べるときは「Tertiary／Primary」の順で右端。
- CI 詳細の並び：パンくず → CI 名とタグ → 主な操作 → 通知 → 重要属性のタイル → タブ → 本文（左に属性と関連 CI、右に関連チケット・データ品質・最近の変更）。

## 仕上げのチェック

- [ ] 色・余白・文字サイズの直書きがない（トークンだけ）
- [ ] 自作の部品ではなく Carbon のマークアップ（`cds--` クラス）を使っている
- [ ] 状態はアイコンの形＋文字で出している
- [ ] 文字のコントラストが 4.5:1 以上（黄色 `support-warning` を文字色に使っていない）
- [ ] ボタン・リンク・入力にキーボードで届き、フォーカス枠が見える
- [ ] 空・読み込み中・エラーのときの表示がある
