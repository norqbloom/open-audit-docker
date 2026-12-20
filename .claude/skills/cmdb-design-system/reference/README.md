# CMDB Console

構成管理（CMDB）画面のためのデザインシステムです。IBM の **Carbon Design System v11**（オープンソース、Apache License 2.0）のライトテーマ（Gray 10）を土台にし、CMDB で必要な「CIの状態」「環境」「一括操作」などの使い方を足しています。IBM 公式のものではありません。

## 基本の考え方

- **データが主役。** 画面の飾りは最小限にし、表と属性を読みやすくする。色は意味があるところにだけ使う。
- **決まった値だけを使う。** 色・文字・余白は下のトークンから選ぶ。新しい値を足したくなったら、まずこのシステムに追加する。
- **角丸なし、線は少なく。** Carbon にならい、ボタン・入力欄・タイル・表は `radius-none`。面の違い（`background` と `layer-01`）で区切り、枠線は使わない。
- **強いボタンは1画面に1つ。** 青い塗りのプライマリボタンはその画面の主な操作だけ。他は枠線（Tertiary）かゴースト。

## 画面の骨格（UI Shell）

| 部位 | 指定 |
|---|---|
| ヘッダー帯 | 高さ `size-lg`（48px）、面 `ui-shell-header`、下端 `ui-shell-header-border`、文字 `ui-shell-header-text` |
| サイドナビ | 幅 `size-side-nav`（256px）、面 `layer-01`、右端に `border-subtle-01`。項目は高さ `size-sm`、文字 `heading-compact-01` / `text-secondary`。選択中は面 `layer-accent-01`、左に 3px の `interactive` |
| 本文エリア | 面 `background`、余白は上と左右が `spacing-07`（32px）、下が `spacing-09`（48px） |
| ページ見出し | パンくず（`body-compact-01`）→ タイトル（`heading-04`）。主な操作ボタンは右上 |

## 色

- 文字は `text-primary`、補足は `text-secondary`。どちらも `background` と `layer-01` の上でコントラスト比 4.5:1 以上を満たす。
- リンクは `link-primary`、ホバーで `link-primary-hover` と下線。
- `support-warning`（黄）は**アイコンと線だけ**に使う。白地の文字には使わない（読めないため）。
- 状態は色だけで伝えない。必ずアイコンの形と文字を添える（下の「状態の表し方」）。

## 文字

書体は IBM Plex Sans JP（Google Fonts）。IP アドレス・ホスト名・シリアル番号は IBM Plex Mono（表や属性では `code-02`、小さな補足では `code-01`）。

| スタイル | 用途 |
|---|---|
| `heading-04` 28/36 | ページタイトル |
| `heading-03` 20/28 | セクション・タイル・表のタイトル |
| `heading-compact-01` 14/18 太字 | 表のヘッダー、属性名、選択中タブ |
| `body-01` 14/20 | 本文、通知 |
| `body-compact-01` 14/18 | 表のセル、ボタン、ドロップダウン |
| `label-01` 12/16 | 入力欄やタイルのラベル、タグ |
| `code-02` 14/20 等幅 | 表や属性の IP・ホスト名 |

文字間隔は Carbon と同じく、14px の本文・表・小見出しが 0.16px、12px のラベルと等幅が 0.32px、見出しは 0。

読み込み例：`https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+JP:wght@300;400;600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap`

## 余白とサイズ

余白は `spacing-01`〜`spacing-09`（2・4・8・12・16・24・32・40・48px）から選ぶ。操作部品の高さは `size-sm` 32px／`size-md` 40px／`size-lg` 48px の3段階。表の行・ボタン・タブ・ページネーションは標準で 48px。

## CMDB での使い方

### 状態の表し方（Status indicator）

表やリストでは、16px のアイコン＋文字で示す。

| 状態 | アイコン | 色 |
|---|---|---|
| 稼働中 | 円にチェック | `support-success` |
| 警告 | 三角に「!」 | `support-warning`（「!」は `text-primary`） |
| 未検出・停止 | 円に × | `support-error` |
| 保守中・廃止 | 円の輪郭に横線 | `icon-secondary` |

詳細画面の見出しなど目立たせたい場所だけ、タグ（緑・赤）を使ってよい。

### 環境とクラス（Tag）

- 環境「本番」は青タグ（`tag-blue-bg` / `tag-blue-text`）。ステージング・開発はグレータグ。
- CI クラスはグレータグ。
- インシデント「対応中」は赤タグ、変更「予定」は青タグ。

### 一覧（Data table）

- ヘッダー行は `layer-accent-01`、行は `layer-01`、行の区切りは `border-subtle-01` の下線のみ。縞模様は使わない。
- セルは折り返さない。列が入りきらないときは表全体を横スクロールにする。
- 名前の列はリンクにして詳細画面へ移動させる。
- 行を選ぶと、表の上の帯が `interactive` の一括操作バーに切り替わる（「n件選択中」＋操作＋キャンセル）。選択中の行は `layer-accent-01`。
- 表の下にページネーション（表示件数・件数・ページ・前後ボタン）。

### 詳細（CI詳細画面）

上から順に：パンくず → CI名（`heading-04`）と状態・環境・クラスのタグ → 主な操作 → 注意があればインライン通知 → 重要な属性6つのタイル → タブ（概要・属性・関連・変更履歴・関連チケット・ドキュメント）→ 本文（左に属性と関連CIの表、右に関連チケット・データ品質・最近の変更）。

### 未設定の値

オーナーや保守契約が未設定のときは「未設定」と書き、`text-error` にする。空欄にしない。

## コンポーネント

Button、Tag、StatusIndicator、DataTable、Tabs、InlineNotification の見本と使い方を、コンポーネント欄に置いています。実装では Carbon 公式の `@carbon/react` の同名コンポーネントを使い、このシステムのトークンで見た目を合わせてください。

## まだないもの

ダークテーマ（Gray 100）、モーダル、フォーム一式（テキスト入力・日付・チェックボックスの単体）、関連マップ用の図の部品。必要になったら追加します。
