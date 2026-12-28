# Popover

ボタンの近くに開く小さな面。表の「表の設定」（表示する列の選択）に使う。

- 開くボタンは Ghost のボタン（文字＋アイコン）。面は `layer-01`、角丸なし、影を付ける。開いたボタンの右端にそろえて下に開く。
- 中身は小さな見出し（`label-01`）、Checkbox の並び、最後に「標準に戻す」の Ghost ボタン（`size-sm`）。高さは画面の 60% までで、超えたら中だけスクロール。
- 変更はすぐ反映し、ブラウザに保存する（決定ボタンを置かない）。
- 面の外を押す、または Esc で閉じる。Esc のときは開いたボタンへフォーカスを戻す。
- 実装：`@carbon/styles` の `popover`（`cds--popover-container cds--popover--bottom-end cds--popover--drop-shadow`、開いた状態は `cds--popover--open`、中身は `cds--popover-content`）。React なら `Popover`。
