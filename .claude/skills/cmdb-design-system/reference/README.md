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
| ヘッダー帯 | 高さ `size-lg`（48px）、面 `ui-shell-header`、下端 `ui-shell-header-border`、文字 `ui-shell-header-text`。左に製品名、右にログイン中の名前（権限）と 48px 角のアイコンボタン（アカウント設定・ログアウト） |
| サイドナビ | 幅 `size-side-nav`（256px）、面は Carbon の標準（`background`）。項目は高さ `size-sm`、文字 `heading-compact-01` / `text-secondary`。選択中は面 `layer-accent-01`、左に 3px の `interactive`。管理者だけの項目は権限のない人には出さない。画面幅 1056px 未満では隠し、ヘッダー左のメニューボタンで開く |
| 本文エリア | 面 `background`、余白は上と左右が `spacing-07`（32px）、下が `spacing-09`（48px） |
| ページ見出し | パンくず（`body-compact-01`）→ タイトル（`heading-04`）。主な操作ボタンは右上 |

## 色

- 文字は `text-primary`、補足は `text-secondary`。どちらも `background` と `layer-01` の上でコントラスト比 4.5:1 以上を満たす。
- リンクは `link-primary`、ホバーで `link-primary-hover` と下線。
- `support-warning`（黄）は**アイコンと線だけ**に使う。白地の文字には使わない（読めないため）。
- 状態は色だけで伝えない。必ずアイコンの形と文字を添える（下の「状態の表し方」）。
- 通知の面は種類ごとに `notification-success-bg`・`notification-warning-bg`・`notification-error-bg`。モーダルの後ろは `overlay` で暗くする。

## 文字

書体は IBM Plex Sans JP。IP アドレス・ホスト名・シリアル番号は IBM Plex Mono（表や属性では `code-02`、小さな補足では `code-01`）。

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

読み込み例（Google Fonts）：`https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+JP:wght@300;400;600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap`

社内ネットワークの画面など外部に出られない場合は、フォントファイル（woff2、SIL OFL 1.1）を画面と一緒に置く（Open-AudIT 連携 CMDB はこの方法）。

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

- 環境「本番」は青タグ（`tag-blue-bg` / `tag-blue-text`）。本番前・テスト・開発などはグレータグ。
- 機器のクラス（virtual server など）はグレータグ。
- アカウントの権限は、管理者が青タグ、編集者・閲覧者がグレータグ。

Open-AudIT の状態との対応：Production＝稼働中、Maintenance＝保守中、Retired＝廃止、Unallocated＝未割当（この3つは輪郭に横線）、Deleted＝削除済み・Lost＝未検出（円に ×）。

### 一覧（Data table）

- ヘッダー行は `layer-accent-01`、行は `layer-01`、行の区切りは `border-subtle-01` の下線のみ。縞模様は使わない。
- セルは折り返さない。列が入りきらないときは表全体を横スクロールにする。
- 名前の列はリンクにして詳細画面へ移動させる。
- 行を選ぶと、表の上の帯が `interactive` の一括操作バーに切り替わる（「n件選択中」＋操作＋キャンセル）。選択中の行は `layer-accent-01`。
- 表の上にタイトルと件数、ツールバー（検索、「表の設定」で表示する列を選ぶ、CSV で書き出す）。見出しの下に列ごとの検索の行。
- 既定の列と並び順は元のシステム（Open-AudIT の一覧）に合わせ、ほかの列は「表の設定」で足す。
- 表の上に絞り込みのドロップダウンを並べてよい。条件は URL に入れてブックマークできるようにする。
- 表の下にページネーション（表示件数・件数・ページ・前後ボタン）。表を横にスクロールしても動かさない。

### 詳細（デバイス詳細画面）

上から順に：パンくず → 機器の名前（`heading-04`）と状態・環境・クラスのタグ → 主な操作（右上に「Open-AudIT で開く」（Tertiary）と「編集」（Primary））→ 未設定の項目があればインライン通知 → 重要な属性6つのタイル（IP／OS／メーカー・モデル／CPU・メモリ／組織・場所／最終監査）→ タブ → 本文。

- タブは Open-AudIT の情報の分け方に合わせる：概要・ハードウェア・ソフトウェア・設定・変更履歴。数を添え、データのないタブは押せなくする。
- 概要タブは2列：左に属性のセクション（Summary・Details・IP Addresses・Location・Purchase など）、右に Fields・最近の変更（新しい5件）・そのほかの小さなセクション。ほかのタブはセクションを2列に並べる。
- 属性のセクションは StructuredList、部品の一覧（ディスク・ソフトウェアなど）は DataTable の小さな表。11行以上ある表には検索とページ送りを付ける。
- 元のシステムにない情報（関連 CI、チケット、データ品質の点数など）は作らない。

### 編集

- 編集できるのは管理者と編集者だけ。閲覧者には鉛筆・チェックボックス・一括編集を出さない。
- 1つずつの編集は StructuredList の行の中で行う（鉛筆 → 入力欄と「保存」「キャンセル」）。保存したら Toast で知らせ、入力の誤りは行の下にも出す。
- まとめての編集は、一覧で行を選んで一括操作バーの「項目を一括編集」→ Modal。保存は2段階（変更内容を見せてから確定）。

### フォームの画面（ログイン・アカウント）

- フォームは白いタイルの中に、幅 480px までで縦に並べる。項目の間は `spacing-06`。
- 決定のボタンは Primary を1つ。「キャンセル」は Ghost で Primary の左に置く。
- ログイン画面は中央に幅 416px 程度でまとめ、別の方法（Google アカウント）は Tertiary のボタンにして「または」の区切りで分ける。
- 結果（保存した・エラー）はページ見出しの下にインライン通知で出す。取り消せない削除は Danger のボタンにし、確認のため名前を入力してもらう。

### 未設定の値

担当者（Owner）や保守期限（Maintenance Expires）が未設定のときは「未設定」と書き、`text-error` にする。空欄にしない。

## コンポーネント

見本と使い方をコンポーネント欄に置いています。

- 画面の骨格と移動：UIShell、Breadcrumb、Link、Tabs、Pagination
- 操作と入力：Button、Search、TextInput、Select、Checkbox
- データの表示：DataTable、StructuredList、StatusIndicator、Tag
- 知らせる・重ねる：InlineNotification、Toast、Modal、Popover

実装では Carbon 公式の同名コンポーネントを使い、このシステムのトークンで見た目を合わせてください。React で作る画面は `@carbon/react`、サーバー描画の画面（Open-AudIT 連携 CMDB など）は `@carbon/web-components` の `<cds-*>` タグを使います。

サーバー描画の画面での決まり：

- 部品は `<cds-*>` タグ、色・文字・テーマなどページ全体の土台は `@carbon/styles`（g10 テーマ）。同じ部品を両方で作らない。
- `<cds-*>` タグで書くのは、各部品の説明に「実装（`@carbon/web-components`）」の節があるものだけ（UIShell、Breadcrumb、Link、Tabs、Pagination、Button、Search、TextInput、Select、Checkbox、Tag、InlineNotification、Toast、Modal、Popover）。ほかの部品（表・タイル・属性の表）は Carbon のクラス名（`cds--`）を付けた HTML で書く。
- **タイル（白い面）は `<cds-tile>` に移さず、`cds--tile` のクラス名で書く。** `<cds-tile>` は内側に 16px の余白を持ち、部品の中の見た目は上書きしない決まりのため、属性の表や区切りの線を面の端まで届かせる今の形にできない。動きのない白い面なので、部品にしても得るものが少ない（2026-12 に利用者が決定）。
- **属性の表（StructuredList）は `<cds-structured-list>` に移さず、`cds--structured-list` のクラス名で書く。** `<cds-structured-list>` は行の上下の余白が大きく（1行が約 36px から約 49px）、部品の中の見た目は上書きしない決まりのため、属性を詰めて一覧できる今の形にできない（2026-12 に利用者が決定）。
- **表（DataTable）は `<cds-table>` に移さず、`cds--data-table` のクラス名で書く。** `<cds-table>` は見出しの行が1本だけの前提で、列ごとの検索の行（列を指定した絞り込みと、その組み合わせ）を置けない。またサーバー側のページ送り・並べ替え・検索では、部品が表示中の行だけを自分で並べ替え・絞り込む動きを止める工夫が要る。列ごとの検索は台帳として機器を特定するのに使うため残す（2026-12 に利用者が決定。試作で確認）。
- **JS を読み込む前は `<cds-*>` を出さない。** 定義される前のタグは中の文字だけが飾りなしで見える（一括編集の窓が一瞬見える、選択欄の選択肢が並ぶなど）。共通の CSS で `:not(:defined) { visibility: hidden; }` とし、窓（`cds-modal`）と小窓の中身（`cds-popover-content`）は `display: none` にして場所も取らせない。決まりに合わせて使うタグは、すべて同梱の JS で定義されるようにする（定義されないタグは隠れたままになる）。
- JS は使う部品だけをまとめて画面と一緒に置き、CDN は使わない。本番の環境に Node.js は入れない。
- バージョンは `@carbon/web-components` 2.70.0 と `@carbon/styles` 1.122.0 をそろえて使う。

ヘッダー帯は `cds--g100` のゾーンにします。

## まだないもの

画面全体のダークテーマ（Gray 100。いまはヘッダー帯だけ）、日付を選ぶカレンダー（いまはブラウザ標準の日付入力）、関連マップ用の図の部品。必要になったら追加します。
