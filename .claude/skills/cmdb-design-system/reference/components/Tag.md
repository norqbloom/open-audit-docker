# Tag

短い分類やラベルを示す丸い札。高さ24px、文字は `label-01`、角は `radius-tag`。

- 環境「本番」＝青、それ以外の環境とCIクラス＝グレー。
- 状態をタグで出すのは詳細画面の見出しだけ（緑＝稼働中）。表の中では StatusIndicator を使う。
- インシデント「対応中」＝赤、変更「予定」＝青。
- 実装（React）：`@carbon/react` の `Tag`（`type="blue" | "gray" | "green" | "red"`）。
- 実装（Jinja2 / htmx）：`cds--tag cds--tag--blue`（`--gray` `--green` `--red`）。
