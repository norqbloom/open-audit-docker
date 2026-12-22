# Carbon styles for the CMDB

`carbon.scss` selects the Carbon Design System v11 components the CMDB uses (g10 theme, `cds`
prefix, IBM Plex Sans JP first, no web-font loading). The compiled result is committed as
`../app/static/vendor/carbon/carbon.min.css`, so building the Docker image needs no Node.js.

Rebuild after adding a component to `carbon.scss` or updating Carbon:

```bash
cd open-audit-cmdb/carbon
npm install --no-save @carbon/styles@1.122.0 sass@1.109.0
npx sass --load-path=node_modules --style=compressed --no-source-map --quiet-deps \
  carbon.scss ../app/static/vendor/carbon/carbon.min.css
rm -rf node_modules package-lock.json
```

Icons come from `@carbon/icons` (`svg/32/<name>.svg`, copied to `../app/static/icons/carbon/`);
`icon('<name>')` in the templates renders them inline.
