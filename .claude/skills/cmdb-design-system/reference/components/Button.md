# Button

操作を実行するボタン。Primary（青の塗り）・Secondary（濃いグレー）・Tertiary（青の枠線）・Ghost（文字のみ）の4種類。

- 高さは `size-lg`（48px）が標準。表のツールバーや狭い場所は `size-md`／`size-sm`。
- 文字は左寄せ、右側に 64px の余白（Carbon の決まり）。角丸なし。
- Primary は1画面に1つ。並べるときは「Tertiary ／ Primary」の順で右端に置き、間は 1px。
- 実装（React）：`@carbon/react` の `Button`（`kind="primary" | "secondary" | "tertiary" | "ghost"`）。
- 実装（Jinja2 / htmx）：`cds--btn cds--btn--primary`（`--secondary` `--tertiary` `--ghost`）。
