# StatusIndicator

CIの状態を、16pxのアイコンの形＋色＋文字で示す。色だけに頼らないので、色覚の違いがあっても読める。

| 状態 | 形 | トークン |
|---|---|---|
| 稼働中 | 円にチェック | `support-success` |
| 警告 | 三角に「!」 | `support-warning` |
| 未検出・停止 | 円に × | `support-error` |
| 保守中・廃止 | 円の輪郭に横線 | `icon-secondary` |

- アイコンと文字の間は `spacing-03`（8px）。文字は `body-compact-01` / `text-primary`。
- Carbon のガイドライン「Status indicators」のパターンに沿っている。
- 実装（Jinja2 / htmx）：`icons/` の SVG をインラインで置き、`fill: var(--cds-support-success)` などで色を付ける。
- 実装（React）：`@carbon/icons-react` の `CheckmarkFilled` `WarningAltFilled` `ErrorFilled` `Undefined`。
