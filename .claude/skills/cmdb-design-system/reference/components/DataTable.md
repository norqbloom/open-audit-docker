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

## 実装（`@carbon/styles` のまま）

`<cds-table>` には移さない（全体の決まり「サーバー描画の画面での決まり」）。理由：`<cds-table>` は見出しの行が1本だけの前提で、列ごとの検索の行を置くと入力欄が1列ずれ、「すべて選択」も効かなくなった（2.70.0 の試作で確認）。サーバー側のページ送り・並べ替え・検索では、部品が表示中の行だけを並べ替え・絞り込む動きを止める工夫も要る。

- 表は `@carbon/styles` のクラス名（上の「実装」）で書き、データの読み込み・ページング・並べ替えは DataTables に任せる。DataTables の見た目と操作部品は使わない。
- 表の中に置く部品（チェックボックス・リンク・タグ・状態表示）と、表の上下の部品（検索欄・ページ送り・一括操作バーのボタン・「表の設定」の小窓）は、それぞれの部品の `<cds-*>` を使う。
