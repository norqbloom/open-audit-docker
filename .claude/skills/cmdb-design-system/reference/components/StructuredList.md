# StructuredList

1台の機器の属性を「項目名／値」で並べる表。デバイス詳細のセクション（Summary、Purchase、Fields など）に使う。

- タイルの中に置く。タイトルは `heading-03`、その下に行を並べる。行の区切りは `border-subtle-01` の下線だけ、最後の行は線なし。
- 項目名は幅 38%、`heading-compact-01`。値は `body-compact-01`、IP・ホスト名・シリアル・MAC は `code-02`。状態は StatusIndicator。
- 空の値は「—」（`text-secondary`）。台帳として必須の項目（Owner、Maintenance Expires）が空なら「未設定」を `text-error` で出す。
- 編集できる項目は、行にカーソルを合わせると右端に鉛筆のアイコンボタン（Ghost、`size-sm`）を出す。ページ見出しの「編集」ボタンを押すと、すべての行に出しっぱなしにする。
- 鉛筆を押すと、その行だけ TextInput / Select と「保存」（Tertiary）「キャンセル」（Ghost）に変わる。Enter で保存、Esc で取り消し。
- 同じ値の機器を一覧で探せる項目（Manufacturer など）には、リンクのアイコンボタンを添える。
- 実装：`@carbon/styles` の `structured-list`（`cds--structured-list`・`cds--structured-list-row`・`cds--structured-list-td`、`role="table"` などを付ける）。React なら `StructuredListWrapper`。
