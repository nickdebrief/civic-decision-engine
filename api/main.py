import asyncio
import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from api.public_origin import (
    inject_canonical_link,
    inject_public_html_head,
    is_analytics_eligible_public_path,
    google_analytics_is_enabled,
    is_public_indexable_path,
    public_alias_redirect_location,
)
from api.platform_identity import PLATFORM_NAME, PLATFORM_VERSION_LABEL
from api.public_content.synthetic_evidence_catalogue import (
    SYNTHETIC_EVIDENCE_CATALOGUE,
    render_synthetic_example,
)
from api.public_content.privacy_catalogue import PRIVACY_CATALOGUE, render_privacy_notice
from api.ga4_measurement import (router as ga4_mp_router, configuration as ga4_mp_configuration,
                                 canonical_information_request_filter, context_metadata,
                                 page_context, route_metadata, cleanup_expired_admissions,
                                 periodic_cleanup)
from api.routes import records

from api.routes import health, civic, adaptation, timeline, pattern, admin_session, documents, associations, collections, archive, traceability, transmissions, governed_determination_publications, governed_report_publications

app = FastAPI(
    title=f"{PLATFORM_NAME} API",
    description="Structured API for civic case analysis, timeline detection, and pattern classification.",
    version=PLATFORM_VERSION_LABEL,
)
app.include_router(ga4_mp_router)
_ga4_cleanup_stop: asyncio.Event | None = None
_ga4_cleanup_task: asyncio.Task | None = None


@app.on_event("startup")
def initialize_stage77_custody_authority() -> None:
    """Idempotently create governed custody tables before administrative use."""
    from api.governed_report_jobs import ensure_custody_v2_tables
    conn = sqlite3.connect(os.environ.get("RECORDS_DB_PATH", "records.db"))
    try:
        conn.row_factory = sqlite3.Row
        ensure_custody_v2_tables(conn)
        conn.commit()
    finally:
        conn.close()


@app.on_event("startup")
async def start_ga4_security_cleanup() -> None:
    """Start only GA4 ledger housekeeping; it never affects app availability."""
    global _ga4_cleanup_stop, _ga4_cleanup_task
    if ga4_mp_configuration() is None:
        return
    cleanup_expired_admissions()
    _ga4_cleanup_stop = asyncio.Event()
    _ga4_cleanup_task = asyncio.create_task(periodic_cleanup(_ga4_cleanup_stop))


@app.on_event("shutdown")
async def stop_ga4_security_cleanup() -> None:
    global _ga4_cleanup_stop, _ga4_cleanup_task
    if _ga4_cleanup_stop is not None:
        _ga4_cleanup_stop.set()
    if _ga4_cleanup_task is not None:
        await _ga4_cleanup_task
    _ga4_cleanup_stop = None
    _ga4_cleanup_task = None

app.mount("/static", StaticFiles(directory="api/static"), name="static")

INDEXNOW_OWNERSHIP_KEY = "199f69ef74214688b3aff215441ae226"


@app.middleware("http")
async def canonical_public_origin_middleware(request, call_next):
    host = request.headers.get("host", "")
    location = public_alias_redirect_location(host, request.url.path, request.scope["query_string"])
    if location is not None:
        return Response(status_code=308, headers={"Location": location})
    response = await call_next(request)
    if (
        request.method != "GET"
        or not is_public_indexable_path(request.url.path)
        or response.status_code != 200
        or not response.headers.get("content-type", "").startswith("text/html")
    ):
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    # Query-bearing, authenticated and non-approved paths never receive the
    # first-party controller.  The opaque context binds a rendered exact path
    # to fixed server-selected metadata; it contains no page identifier.
    body = inject_canonical_link(body, request.url.path)
    cfg = ga4_mp_configuration()
    context = (page_context(cfg[1], request.url.path) if cfg is not None
               and route_metadata(request.url.path) is not None
               and canonical_information_request_filter(request) else None)
    if context is not None:
        bootstrap = ('<script>window.CDE_GA4_PAGE_CONTEXT=' + repr(context) + ';</script>'
                     '<script src="/static/ga4_mp_consent.js" defer></script>').encode('ascii')
        body = body.replace(b'</body>', bootstrap + b'</body>', 1)
    elif not request.url.query and is_analytics_eligible_public_path(request.url.path):
        body = inject_public_html_head(body, request.url.path, google_eligible=False)
    rewritten = Response(content=body, status_code=response.status_code)
    rewritten.raw_headers = [(key, value) for key, value in response.raw_headers
                             if key.lower() != b'content-length']
    rewritten.raw_headers.append((b'content-length', str(len(body)).encode('ascii')))
    # Cookie-dependent eligibility must not be reused across visitors by caches.
    if context is not None and google_analytics_is_enabled():
        rewritten.raw_headers = [(key, value) for key, value in rewritten.raw_headers
                                 if key.lower() != b'cache-control']
        rewritten.raw_headers.append((b'cache-control', b'private, no-store'))
    return rewritten


@app.get('/_public-analytics-status', include_in_schema=False)
def public_analytics_status(request: Request):
    # The signed render context, not a claimed path or Referer, selects a route.
    cfg = ga4_mp_configuration()
    context = request.headers.get('x-cde-analytics-context')
    eligible = (cfg is not None and context_metadata(cfg[1], context) is not None
                and request.headers.get('sec-fetch-site', 'same-origin') == 'same-origin'
                and not request.headers.getlist('cookie'))
    return JSONResponse({'enabled': bool(eligible)},
                        headers={'Cache-Control': 'private, no-store'})


@app.get("/")
def root():
    return FileResponse("api/static/index.html")


@app.get("/understanding-the-record", include_in_schema=False)
def understanding_the_record():
    """Serve the founder-authorized public orientation in its original English."""
    content = Path("api/public_content/understanding_the_record.html").read_text(encoding="utf-8")
    return HTMLResponse(content=content, headers={"Cache-Control": "no-store"})


@app.get("/understanding-the-record/synthetic-example", include_in_schema=False)
def synthetic_evidence_explainer(request: Request):
    """Serve the Founder-approved, static fictional explanatory walkthrough."""
    language = request.query_params.get("lang", "en")
    if language in SYNTHETIC_EVIDENCE_CATALOGUE:
        return HTMLResponse(
            content=render_synthetic_example(language),
            headers={"Cache-Control": "no-store"},
        )
    content = Path("api/public_content/synthetic_evidence_explainer.html").read_text(encoding="utf-8")
    return HTMLResponse(content=content, headers={"Cache-Control": "no-store"})


@app.get("/privacy", include_in_schema=False)
def privacy_notice(request: Request):
    """Serve the public privacy and optional-analytics notice without tracking."""
    content = Path("api/static/privacy.html").read_text(encoding="utf-8")
    status_marker = "<!-- CDE_ANALYTICS_STATUS -->"
    if status_marker not in content:
        raise RuntimeError("privacy_notice_status_marker_missing")
    analytics_disabled = ga4_mp_configuration() is None
    status = ('Google Analytics measurement is enabled only on approved query-free public HTML route families after a valid affirmative choice.'
              if not analytics_disabled else
              'Google Analytics is currently disabled; measurement requires both a valid affirmative choice and a separate operational enablement.')
    language = request.query_params.get("lang", "en")
    if language != "en":
        translated = render_privacy_notice(
            content, language, google_analytics_enabled=not analytics_disabled
        )
        if translated is not None:
            return HTMLResponse(content=translated, headers={"Cache-Control": "no-store"})
        if language in PRIVACY_CATALOGUE:
            return Response(status_code=503, headers={"Cache-Control": "no-store"})
    return HTMLResponse(
        content=content.replace(status_marker, status),
        headers={"Cache-Control": "no-store"},
    )


@app.api_route(
    f"/{INDEXNOW_OWNERSHIP_KEY}.txt",
    methods=["GET", "HEAD"],
    include_in_schema=False,
)
def indexnow_ownership_key():
    return Response(content=INDEXNOW_OWNERSHIP_KEY, media_type="text/plain")


app.include_router(health.router)
app.include_router(civic.router)
app.include_router(adaptation.router)
app.include_router(timeline.router)
app.include_router(pattern.router)
app.include_router(admin_session.router)
app.include_router(documents.router)
app.include_router(associations.router)
app.include_router(collections.router)
app.include_router(archive.router)
app.include_router(traceability.router)
app.include_router(transmissions.router)
app.include_router(records.router)
app.include_router(governed_determination_publications.router)
app.include_router(governed_report_publications.router)
