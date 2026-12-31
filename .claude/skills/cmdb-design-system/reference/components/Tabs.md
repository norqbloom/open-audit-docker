# Tabs

同じ対象の情報を切り替える線タブ（Line tabs）。デバイス詳細の「概要／ハードウェア／ソフトウェア／設定／変更履歴」に使う。

- 高さ `size-lg`。下に `border-subtle-01` の2px線、選択中は `interactive` の2px下線＋太字。
- 数があるものは名前の後ろに `text-secondary` で添える（「ハードウェア 11」）。データのないタブは押せない状態にする。
- 左右の矢印キー・Home・End で移動する。開いているタブは URL の `#hardware` などで表し、直接開けるようにする。

## 実装（`@carbon/web-components`）

`<cds-tabs>` と `<cds-tab>` を使う。`class="cds--tabs"` の手書きはしない。各タブの `target` に中身（パネル）の `id` を書くと、選んだタブのパネルだけが表示される（ほかのパネルには部品が `hidden` を付ける）。

```html
<cds-tabs id="device-tabs" value="overview" aria-label="デバイスの情報">
  <cds-tab id="tab-overview" value="overview" target="tabpanel-overview">概要</cds-tab>
  <cds-tab id="tab-hardware" value="hardware" target="tabpanel-hardware">ハードウェア <span class="cmdb-muted">11</span></cds-tab>
  <cds-tab id="tab-settings" value="settings" target="tabpanel-settings" disabled>設定 <span class="cmdb-muted">0</span></cds-tab>
</cds-tabs>

<div id="tabpanel-overview" role="tabpanel" aria-labelledby="tab-overview" tabindex="0">…</div>
<div id="tabpanel-hardware" role="tabpanel" aria-labelledby="tab-hardware" tabindex="0" hidden>…</div>
```

- 最初に開くタブは `<cds-tabs value="…">`。最初に開かないパネルには `hidden` を付けておく（部品の準備ができるまで全部が見えないように）。
- タブを切り替えたときの処理（URL の `#hardware` を書き換える、そのパネルの表を準備する）は `cds-tabs-selected`（`event.detail.item.value`）で行う。URL から開くときや「変更履歴をすべて見る」から開くときは `tabs.value = "history"` を代入する。
- 数は `<span class="cmdb-muted">` で名前の後ろに添える。データのないタブは `disabled`（矢印キーでも飛ばされる）。
- 矢印キーで移動するとすぐ切り替わる（自動選択）。

### 2.70.0 の不具合と直し方

自動選択のとき、矢印キーで移動したあとに Enter（または Space）を押すと、最初に選ばれていたタブに戻ってしまう（タブを選んでも、部品の中の「強調中」の印が動かないため）。`open-audit-cmdb/carbon/web-components.js` で `CDSTabs.prototype._handleUserInitiatedSelectItem` を包み、選ぶたびに `resetHighlighted(選んだタブ)` を呼ぶ修正を同梱の JS に入れる（クリック・矢印キー・Home・End のすべてで効く）。

```js
import CDSTabs from '@carbon/web-components/es/components/tabs/tabs.js';

const originalSelect = CDSTabs.prototype._handleUserInitiatedSelectItem;
CDSTabs.prototype._handleUserInitiatedSelectItem = function handleUserInitiatedSelectItem(item, interactionType) {
  originalSelect.call(this, item, interactionType);
  if (this.selectionMode !== 'manual' && item && !item.disabled) this.resetHighlighted(item);
};
```

まだ移行していない画面は、移行が終わるまで従来の書き方を残す：`@carbon/styles` の `tabs`（`cds--tabs`・`cds--tab--list`・`cds--tabs__nav-item`・`cds--tabs__nav-item--selected`）。React なら `Tabs`・`TabList`・`Tab`。

## 確認項目

- [ ] タブを押すと、そのパネルだけが表示され、URL が `#hardware` などに変わる
- [ ] 左右の矢印キー・Home・End で移動でき、無効なタブは飛ばされる
- [ ] 矢印キーで移動したあとに Enter や Space を押しても、別のタブに戻らない
- [ ] URL の `#hardware`、セクション名の `#disk` で、そのタブが開いた状態で表示される
- [ ] 見た目（高さ、選択中の下線と太字、数の色、無効なタブ）が `@carbon/styles` の書き方と同じ
