# InlineNotification

画面の中で、その場の注意を伝える通知。デバイス詳細で台帳の未設定項目を知らせる、一括編集の確認を出す、フォームの結果を出すのに使う。

- 警告：面 `notification-warning-bg`、左に3pxの `support-warning`、20pxの警告アイコン。成功・エラーは `notification-success-bg`・`notification-error-bg` と `support-success`・`support-error`。
- 1行目に太字の要点、続けて説明（何をすればよいか）。消す必要がある通知には右端に閉じるボタン。
- 1画面に1つまで。ページ見出しのすぐ下に置く。

## 実装（`@carbon/web-components`）

`_cds.html` のマクロを呼ぶ。引数は今と同じ（`kind` は `success` `error` `warning` `info`）。

```jinja
{% macro notification(kind, title, subtitle='', role='status') -%}
<cds-inline-notification kind="{{ 'warning-alt' if kind == 'warning' else kind }}" low-contrast hide-close-button role="{{ role }}"
  status-icon-description="{{ {'success': '成功', 'error': 'エラー', 'warning': '警告', 'info': '情報'}[kind] }}">
  <span slot="title">{{ title }}</span>
  {% if subtitle %}<span slot="subtitle">{{ subtitle }}</span>{% endif %}
</cds-inline-notification>
{%- endmacro %}
```

- 文は `slot="title"` と `slot="subtitle"` に入れる。`title` 属性に書くと、マウスを乗せたときに同じ文が二重に出る。
- エラーは `role='alert'` を渡し、すぐ読み上げられるようにする。
- 閉じるボタンは標準で付く。消す必要がない通知では `hide-close-button` で隠す。
- 幅は Carbon の標準（最大 736px）のままにする。`cmdb.css` の `.cmdb-notification` は使わない。

警告の `kind` は `warning-alt`（三角のアイコン）。`warning` は丸いアイコンになるため使わない。

まだ移行していない画面（デバイス一覧・詳細など）は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `notification`（`cds--inline-notification cds--inline-notification--low-contrast cds--inline-notification--warning|success|error`）。
