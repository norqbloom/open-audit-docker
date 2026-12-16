from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.db import get_filter_options, search_devices

app = FastAPI(title="Open-AudIT CMDB")
templates = Jinja2Templates(directory="app/templates")


def _extract_custom_filters(request: Request) -> dict[int, str]:
    filters: dict[int, str] = {}
    for key, val in request.query_params.items():
        if key.startswith("cf_") and val.strip():
            try:
                filters[int(key[3:])] = val.strip()
            except ValueError:
                continue
    return filters


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    options = get_filter_options()
    devices = search_devices(custom_fields_meta=options["custom_fields"])
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            **options,
            "devices": devices,
        },
    )


@app.get("/partials/devices", response_class=HTMLResponse)
def partial_devices(
    request: Request,
    q: str = "",
    org_id: str = "",
    os_family: str = "",
):
    options = get_filter_options()
    custom_filters = _extract_custom_filters(request)
    devices = search_devices(
        q=q.strip(),
        org_id=org_id.strip(),
        os_family=os_family.strip(),
        custom_filters=custom_filters,
        custom_fields_meta=options["custom_fields"],
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/device_rows.html",
        context={
            "devices": devices,
            "custom_fields": options["custom_fields"],
        },
    )
