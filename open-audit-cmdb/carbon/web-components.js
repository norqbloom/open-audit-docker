// Carbon web components used by the CMDB (bundled with esbuild, see README.md).
// Only the components that the design system "CMDB Console" implements with
// @carbon/web-components. Add a component here and rebuild when the design system adds one.
import '@carbon/web-components/es/components/ui-shell/index.js';
import '@carbon/web-components/es/components/skip-to-content/index.js';
import '@carbon/web-components/es/components/button/index.js';
import '@carbon/web-components/es/components/text-input/index.js';
import '@carbon/web-components/es/components/select/index.js';
import '@carbon/web-components/es/components/checkbox/index.js';
import '@carbon/web-components/es/components/notification/index.js';
import '@carbon/web-components/es/components/breadcrumb/breadcrumb.js';
import '@carbon/web-components/es/components/breadcrumb/breadcrumb-item.js';
import '@carbon/web-components/es/components/breadcrumb/breadcrumb-link.js';
import '@carbon/web-components/es/components/tag/tag.js';
import '@carbon/web-components/es/components/tag/dismissible-tag.js';
import '@carbon/web-components/es/components/link/link.js';
import '@carbon/web-components/es/components/tabs/tabs.js';
import '@carbon/web-components/es/components/tabs/tab.js';
import '@carbon/web-components/es/components/search/search.js';
import '@carbon/web-components/es/components/pagination/pagination.js';
import '@carbon/web-components/es/components/popover/popover.js';
import '@carbon/web-components/es/components/popover/popover-content.js';
import '@carbon/web-components/es/components/modal/modal.js';
import '@carbon/web-components/es/components/modal/modal-header.js';
import '@carbon/web-components/es/components/modal/modal-close-button.js';
import '@carbon/web-components/es/components/modal/modal-label.js';
import '@carbon/web-components/es/components/modal/modal-heading.js';
import '@carbon/web-components/es/components/modal/modal-body.js';
import '@carbon/web-components/es/components/modal/modal-footer.js';
import '@carbon/web-components/es/components/modal/modal-footer-button.js';

// Fix for cds-select 2.70.0: an item with an empty value ("すべて", "(なし)") cannot be shown as the
// selected one. When the value is empty, CDSSelect.updated() selects its placeholder option, which
// does not exist without a `placeholder`, so the field looks blank. Select the empty item instead.
import CDSSelect from '@carbon/web-components/es/components/select/select.js';

const originalUpdated = CDSSelect.prototype.updated;
CDSSelect.prototype.updated = function updated(changedProperties) {
  originalUpdated.call(this, changedProperties);
  const select = this._selectNode;
  if (changedProperties.has('value') && !this.value && select && [...select.options].some((o) => o.value === '')) {
    select.value = '';
  }
};

// Fix for cds-tabs 2.70.0 (automatic selection): after moving with the arrow keys, Enter or Space
// selected the tab that was selected first, because selecting a tab did not move the component's
// "highlighted" mark. Move it every time a tab is selected (mouse, arrow keys, Home, End).
import CDSTabs from '@carbon/web-components/es/components/tabs/tabs.js';

const originalSelectItem = CDSTabs.prototype._handleUserInitiatedSelectItem;
CDSTabs.prototype._handleUserInitiatedSelectItem = function handleUserInitiatedSelectItem(item, interactionType) {
  originalSelectItem.call(this, item, interactionType);
  if (this.selectionMode !== 'manual' && item && !item.disabled) this.resetHighlighted(item);
};
