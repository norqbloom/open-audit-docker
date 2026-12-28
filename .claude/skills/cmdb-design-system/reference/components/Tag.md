# Tag

短い分類やラベルを示す丸い札。高さ24px、文字は `label-01`、角は `radius-tag`。

- 環境「本番」＝青、それ以外の環境（本番前・テスト・開発など）と機器のクラス＝グレー。
- 状態をタグで出すのは詳細画面の見出しだけ（緑＝稼働中）。表の中では StatusIndicator を使う。
- アカウントの権限は、管理者＝青、編集者・閲覧者＝グレー。
- 実装：`@carbon/styles` の `tag`（`cds--tag cds--tag--blue|gray|green|red` の中に `cds--tag__label`）。絞り込み中の条件は閉じるボタン付きの `cds--tag--filter`。React なら `Tag`（`type="blue" | "gray" | "green" | "red"`）。
