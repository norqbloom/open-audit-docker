# InlineNotification

画面の中で、その場の注意を伝える通知。CI詳細でインシデントや未設定項目を知らせるのに使う。

- 警告：面 `notification-warning-bg`、左に3pxの `support-warning`、20pxの警告アイコン。
- 1行目に太字の要点、続けて説明とリンク。消す必要がある通知には右端に閉じるボタン。
- 1画面に1つまで。ページ見出しのすぐ下に置く。
- 実装（React）：`@carbon/react` の `InlineNotification`（`kind="warning"`、`lowContrast`）。
- 実装（Jinja2 / htmx）：`cds--inline-notification cds--inline-notification--warning cds--inline-notification--low-contrast`。
