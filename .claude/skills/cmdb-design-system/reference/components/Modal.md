# Modal

画面の上に重ねて、今の作業を止めて確認や入力をしてもらう窓。CMDB では一括編集に使う。

- 後ろの画面は `overlay` で暗くする。窓は面 `layer-01`、角丸なし、幅は小 480px／標準 768px。
- 上：小さな見出し（`label-01` / `text-secondary`、対象の種類）、タイトル（`heading-03`）、右上に 48px の閉じるボタン。中：説明と入力欄。下：ボタンを窓の幅いっぱいに2つ並べる（左に Secondary「キャンセル」、右に Primary）。下のボタンは高さ 64px、文字は上寄せ。
- 取り消せない変更や複数のものをまとめて変える操作は、2段階にする。1回目の Primary で変更内容を警告の InlineNotification で見せ、ボタンを「確定して保存」に変える。入力を変えたら1段階目に戻す。
- 開いたらフォーカスを最初の入力欄へ、Esc で閉じる、閉じたら開いたボタンへフォーカスを戻す。窓の外へフォーカスを出さない。
- 一部が失敗したときは閉じずに、窓の中に失敗した対象と理由を出す。
- 実装：`@carbon/styles` の `modal`（`cds--modal-container`・`cds--modal-header`・`cds--modal-close`・`cds--modal-content`・`cds--modal-footer cds--btn-set`）。ビルド環境がない画面では、ブラウザの `<dialog>`（`showModal()`）の中にこのマークアップを置くと、フォーカスの閉じ込めと Esc を任せられる。React なら `Modal`。
