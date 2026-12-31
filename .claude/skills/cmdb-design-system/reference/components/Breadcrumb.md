# Breadcrumb

今いる画面の位置を示し、上の階層へ戻るためのリンク列。ページタイトルのすぐ上に置く。

- 文字は `body-compact-01`。上の階層は `link-primary` のリンク、最後（今いる画面）はリンクにせず `text-primary`。
- 区切りは「/」、前後に `spacing-03`。末尾には区切りを付けない。
- 一覧のトップ画面では、分類名（「インベントリ」「管理」）だけを出してよい。

## 実装（`@carbon/web-components`）

画面には直接書かず、`_cds.html` の `breadcrumb` マクロを呼ぶ（`page_header` からも呼ばれる）。引数は今と同じ：`[(文字, リンク先 または None), …]`。

```jinja
{% macro breadcrumb(items) -%}
<cds-breadcrumb no-trailing-slash aria-label="パンくずリスト">
  {% for text, href in items %}
  <cds-breadcrumb-item>
    {% if href %}<cds-breadcrumb-link href="{{ href }}">{{ text }}</cds-breadcrumb-link>
    {% else %}<cds-breadcrumb-link{% if loop.last %} is-currentpage{% endif %}>{{ text }}</cds-breadcrumb-link>{% endif %}
  </cds-breadcrumb-item>
  {% endfor %}
</cds-breadcrumb>
{%- endmacro %}
```

- 今いる画面は `is-currentpage` を付けた `cds-breadcrumb-link`（リンクにならず、読み上げで「現在の項目」になる）。`href` を付けない。
- 区切りの「/」は部品が付ける。末尾の区切りは `no-trailing-slash` で消す。
- 見た目は `@carbon/styles` の書き方と同じ（2.70.0 で確認）。

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `breadcrumb`（`cds--breadcrumb`・`cds--breadcrumb-item`・`cds--breadcrumb-item--current`、`cds--breadcrumb--no-trailing-slash`）。React なら `Breadcrumb`。

## 確認項目

- [ ] 上の階層の文字を押すと、その画面へ移動する
- [ ] 最後（今いる画面）はリンクにならず、黒い文字で出る
- [ ] 末尾に「/」が付かない
- [ ] Tab でリンクに移動でき、フォーカスの枠が見える
