# DataTable

CIの一覧など、多くの行を比べて操作する表。

- ヘッダー行：面 `layer-accent-01`、文字 `heading-compact-01`。行：面 `layer-01`、高さ `size-lg`、区切りは `border-subtle-01` の下線だけ。
- セルは折り返さない（`white-space: nowrap`）。入りきらなければ表を横スクロール。
- 先頭にチェックボックス列。選ぶと上の帯が `interactive` の一括操作バーに変わり、選択中の行は `layer-accent-01`。
- 名前の列は詳細へのリンク。IPやホスト名は `code-02`。状態は StatusIndicator、環境は Tag。
- 表の上にタイトルと件数、その下にツールバー（左に Search、右に「表の設定」（Popover）と「CSV で書き出す」の Ghost ボタン）。
- 見出しの下に列ごとの検索の行を置いてよい（`size-sm` の TextInput）。
- 並べ替えは見出しのボタン。並べ替え中の列だけ見出しの面を `layer-accent-01` より一段濃くし、上向き（昇順）／下向き（降順）の矢印を出す。ほかの列はカーソルを合わせたときだけ上下の矢印。
- 既定の列と並び順は、元のシステム（Open-AudIT の一覧）に合わせる。ほかの列は「表の設定」で足す。
- 表の上に絞り込みのドロップダウン（Select）を並べてよい。選んだ条件は URL に入れ、詳細画面のリンクから付いた条件は閉じるボタン付きの Tag で出す。
- 下に Pagination。表を横にスクロールしても動かさない。
- 実装：`@carbon/styles` の `data-table`・`data-table/action`・`data-table/sort`（`cds--data-table-container`・`cds--data-table-header`・`cds--table-toolbar`・`cds--batch-actions`・`cds--data-table cds--data-table--lg cds--data-table--sort`・`cds--table-sort`）。データの読み込み・ページングを DataTables などに任せる場合も、その見た目と操作部品は使わず Carbon の部品を描く。React なら `DataTable`、`TableBatchActions`、`Pagination`。
