# Carbon styles and web components for the CMDB

The CMDB is built with the Carbon Design System v11 (design system "CMDB Console"):

- `carbon.scss` selects the `@carbon/styles` components (g10 theme, `cds` prefix, IBM Plex Sans JP first,
  no web-font loading). It is the base of every page (colours, type, theme) and styles the components
  that are written as `cds--` HTML (data table, tile, structured list).
  Output: `../app/static/vendor/carbon/carbon.min.css`.
- `web-components.js` imports the `@carbon/web-components` that the design system implements as
  `<cds-*>` tags: ui-shell, skip-to-content, button, text-input, select, checkbox, notification,
  breadcrumb, tag (with the dismissible tag, which also pulls in the tooltip), link, tabs, search,
  pagination, popover, modal.
  esbuild bundles them into one ES module: `../app/static/vendor/carbon/carbon-web-components.min.js`
  (loaded with `<script type="module">`). It also carries one local fix: `cds-select` 2.70.0 cannot show
  an item with an empty value ("すべて", "(なし)") as selected, so `CDSSelect.prototype.updated` is wrapped
  to select that item. A second fix is for `cds-tabs` 2.70.0: after the arrow keys, Enter or Space went
  back to the first selected tab, so `CDSTabs.prototype._handleUserInitiatedSelectItem` is wrapped to
  move the highlighted mark. Remove the fixes when a Carbon release handles them.

Both outputs are committed, so building the Docker image needs no Node.js and no CDN is used.
Versions are pinned in `package.json` / `package-lock.json`: `@carbon/web-components` 2.70.0 and
`@carbon/styles` 1.122.0 (keep the two in step: `overrides` forces the styles that the web components
depend on to the same version).

## Rebuild

Run after changing `carbon.scss` or `web-components.js`, or when updating Carbon:

```bash
cd open-audit-cmdb/carbon
npm ci --ignore-scripts
npm run build
rm -rf node_modules
```

Always pass `--ignore-scripts`: `@carbon/web-components` and other Carbon packages run IBM's usage
telemetry tool (`ibmtelemetry`) from a `postinstall` script otherwise. Nothing is needed from install
scripts (esbuild's platform binary comes from its optional dependency).

To update Carbon, change the versions in `package.json` (both packages, and `overrides`), run
`npm install --ignore-scripts`, rebuild, run the browser tests on a test stack
(`../tests/e2e/README.md`; they also tell whether the local fixes above are still needed), and check the pages. Use releases that have been out for at
least two weeks.

To add a web component, import it in `web-components.js` (only components whose page in the design
system has an "実装（`@carbon/web-components`）" section) and rebuild. To add a `cds--` component, add its
`@use` to `carbon.scss` and rebuild.

Icons come from `@carbon/icons` (`svg/32/<name>.svg`, copied to `../app/static/icons/carbon/`);
`icon('<name>')` in the templates renders them inline.
