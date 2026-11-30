from __future__ import annotations

from html import escape
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from api import archive_collection_memberships as acm
from api import archive_collections as ac
from api.document_intake import intake_root
from api.public_navigation import (
    PUBLIC_GOVERNANCE_TABLE_CSS,
    PUBLIC_NAVIGATION_CSS,
    archive_back_link,
    object_type_badge,
    public_breadcrumbs,
    public_primary_navigation,
    sanitize_archive_return,
)

router = APIRouter()

BOUNDARY_TEXT = (
    "This collection provides governed context for independently governed public objects. "
    "Collection identity does not merge records, documents, associations, or transmissions; copy their "
    "contents; alter their provenance or lifecycle; establish evidential sufficiency; "
    "or make the collection proof of any shared claim."
)


def _not_found(exc: Exception):
    raise HTTPException(status_code=404, detail="public_collection_not_found") from exc


def _display(value: object) -> str:
    if value is None or value == "":
        return "—"
    return str(value)


def _date(value: object) -> str:
    return _display(value).split("T", 1)[0]


def _visibility_label(value: object) -> str:
    return "Public" if int(value or 0) == 1 else "Private"


def _active_label(value: object) -> str:
    return "Active" if int(value or 0) == 1 else "Inactive"


def _date_range(item: dict) -> str:
    start = item.get("date_from")
    end = item.get("date_to")
    if start and end:
        return f"{start} to {end}"
    if start:
        return f"From {start}"
    if end:
        return f"To {end}"
    return "—"


def _query_string(filters: dict[str, object], *, page: int | None = None, page_size: int | None = None) -> str:
    params: dict[str, object] = {}
    for key in ("q", "category", "institution", "created_year", "coverage_year"):
        value = filters.get(key)
        if value:
            params[key] = value
    if page is not None:
        params["page"] = page
    if page_size is not None:
        params["page_size"] = page_size
    return urlencode(params)


def _option_list(options: list[str], selected: str, *, blank_label: str, labels: dict[str, str] | None = None) -> str:
    blank_keys = {'Any institution / source': 'ui_any_institution_source', 'Any category': 'ui_any_category', 'Any created year': 'ui_any_created_year', 'Any coverage year': 'ui_any_coverage_year', 'Any document format': 'ui_any_document_format'}
    blank_attr = f' data-cde-public-i18n="{blank_keys[blank_label]}"' if blank_label in blank_keys else ''
    rendered = [f'<option value=""{blank_attr}>{escape(blank_label)}</option>']
    label_map = labels or {}
    for option in options:
        rendered.append(
            f'<option value="{escape(option)}"{" selected" if selected == option else ""}>{escape(label_map.get(option, option))}</option>'
        )
    return "".join(rendered)


def _page_size_options(selected: int) -> str:
    return "".join(
        f'<option value="{size}"{" selected" if selected == size else ""}>{size}</option>'
        for size in ac.PUBLIC_COLLECTION_PAGE_SIZE_OPTIONS
    )


def _active_filter_summary(filters: dict[str, object]) -> str:
    labels = {
        "q": "Search",
        "category": "Category",
        "institution": "Institution / source",
        "created_year": "Created year",
        "coverage_year": "Declared coverage year",
    }
    active = [
        f"{labels[key]}: {filters[key]}"
        for key in labels
        if filters.get(key)
    ]
    return "; ".join(str(item) for item in active) if active else "None"


def _render_collection_index_rows(rows: list[dict]) -> str:
    rendered = []
    for item in rows:
        reference = str(item.get("public_reference") or "")
        rendered.append(
            f"""<tr>
              <td class="public-collection-reference table-cell--identifier"><a href="/collections/{escape(reference)}">{escape(reference)}</a></td>
              <td class="public-collection-title table-cell--content"><strong>{escape(_display(item.get('title')))}</strong>{f'<p>{escape(str(item.get("subtitle") or ""))}</p>' if item.get("subtitle") else ''}</td>
              <td class="public-collection-source table-cell--content">{escape(_display(item.get('institution_source')))}</td>
              <td class="public-collection-category table-cell--label">{escape(ac.category_label(item.get('category')))}</td>
              <td class="public-collection-date-range table-cell--compact">{escape(_date_range(item))}</td>
              <td class="public-collection-member-count table-cell--compact">{int(item.get('visible_member_count') or 0)}</td>
              <td class="public-collection-created table-cell--compact">{escape(_date(item.get('created_at')))}</td>
              <td class="public-collection-actions table-cell--action"><a href="/collections/{escape(reference)}" data-cde-public-i18n="ui_view_collection">View collection</a></td>
            </tr>"""
        )
    return "".join(rendered)


@router.get("/collections", response_class=HTMLResponse)
def public_collection_index(
    q: str | None = None,
    category: str | None = None,
    institution: str | None = None,
    created_year: str | None = None,
    coverage_year: str | None = None,
    page: int | str | None = 1,
    page_size: int | str | None = 25,
):
    conn = ac.get_db()
    try:
        result = ac.list_public_collection_index(
            conn,
            q=q,
            category=category,
            institution=institution,
            created_year=created_year,
            coverage_year=coverage_year,
            page=page,
            page_size=page_size,
        )
        for row in result["rows"]:
            collection = ac.get_public_collection(conn, str(row.get("public_reference") or ""))
            row["visible_member_count"] = len(
                acm.list_public_collection_memberships(conn, int(collection["id"]), root=intake_root())
            )
    finally:
        conn.close()
    filters = result["filters"]
    rows_html = _render_collection_index_rows(result["rows"])
    if rows_html:
        body_rows = rows_html
    elif _active_filter_summary(filters) == "None":
        body_rows = '<tr><td class="public-collection-empty" colspan="8" data-cde-public-i18n="ui_no_collections">No eligible public archive collections are currently listed.</td></tr>'
    else:
        body_rows = '<tr><td class="public-collection-empty" colspan="8" data-cde-public-i18n="ui_no_collection_matches">No public archive collections match the selected filters.</td></tr>'
    previous_link = ""
    next_link = ""
    if result["page"] > 1:
        previous_link = f'<a href="/collections?{escape(_query_string(filters, page=result["page"] - 1, page_size=result["page_size"]))}" data-cde-public-i18n="ui_previous_page">Previous page</a>'
    if result["page"] < result["page_count"]:
        next_link = f'<a href="/collections?{escape(_query_string(filters, page=result["page"] + 1, page_size=result["page_size"]))}" data-cde-public-i18n="ui_next_page">Next page</a>'
    options = result["options"]
    return HTMLResponse(content=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Public Archive Collections | Civic Decision Engine</title><link rel="canonical" href="/collections"><meta name="description" content="Public index of governed archive collection identities in the Civic Decision Engine."><style>*{{box-sizing:border-box}}body{{margin:0;background:#f7f7f4;color:#1f2933;font-family:system-ui,sans-serif}}main.public-collection-index{{width:min(1180px,calc(100% - 32px));margin:32px auto 64px}}h1,h2{{color:#143a52}}a{{color:#245d61}}{PUBLIC_NAVIGATION_CSS}{PUBLIC_GOVERNANCE_TABLE_CSS}.public-collection-boundary,.public-collection-summary{{padding:14px 16px;border-left:4px solid #2e8b9a;background:#fff;line-height:1.55}}.public-collection-summary{{margin:18px 0;border-left-color:#143a52}}.public-collection-filters{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;background:#fff;border:1px solid #d8d4ca;padding:16px;margin:22px 0}}.public-collection-filters label{{display:grid;gap:6px;color:#555;font:.78rem ui-monospace,monospace;text-transform:uppercase}}.public-collection-filters input,.public-collection-filters select{{width:100%;padding:9px;border:1px solid #c9c6bd;background:#fff;font:.92rem system-ui,sans-serif}}.public-collection-filters button,.public-collection-filters a{{width:max-content;padding:9px 12px;border:0;background:#245d61;color:#fff;cursor:pointer;text-decoration:none;display:inline-block}}.public-collection-table{{min-width:1120px;font-size:.9rem}}.public-collection-table th,.public-collection-table td{{overflow-wrap:normal;word-break:normal}}.public-collection-reference{{min-width:210px}}.public-collection-title{{min-width:260px;width:30%}}.public-collection-title p{{margin:.35rem 0 0;color:#555;line-height:1.45}}.public-collection-source,.public-collection-category{{min-width:170px}}.public-collection-member-count{{min-width:120px}}.public-collection-actions{{min-width:140px}}.public-collection-empty{{text-align:center;color:#555;padding:18px}}.public-collection-pagination{{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:18px 0}}@media(max-width:760px){{.public-collection-filters{{grid-template-columns:1fr}}.public-collection-table{{min-width:1040px}}}}</style></head><body><main class="public-collection-index">{public_primary_navigation(active="collections")}{public_breadcrumbs([("Home", "/"), ("Archive", "/archive"), ("Collections", None)])}<h1 data-cde-public-i18n="ui_public_archive_collections">Public Archive Collections</h1><p class="public-collection-boundary">{escape(BOUNDARY_TEXT)} Public collection listing does not imply evidential sufficiency, factual truth, authorship, legal status, responsibility, or external validation.</p><section class="public-collection-summary"><p><strong data-cde-public-i18n="ui_total_collections">Total matching public collections:</strong> {int(result['total'])}</p><p><strong data-cde-public-i18n="ui_active_filters_colon">Active filters:</strong> {escape(_active_filter_summary(filters))}</p><p><strong data-cde-public-i18n="ui_page_colon">Page:</strong> {int(result['page'])} of {int(result['page_count'])}</p></section><form class="public-collection-filters" method="get" action="/collections"><label><span data-cde-public-i18n="ui_search">Search</span><input name="q" value="{escape(str(filters['q']))}" placeholder="Reference, title, source, category, or public note" data-cde-public-placeholder="ui_collection_search_hint"></label><label><span data-cde-public-i18n="ui_category">Category</span><select name="category">{_option_list(options['categories'], str(filters['category']), blank_label='Any category', labels=ac.COLLECTION_CATEGORIES)}</select></label><label><span data-cde-public-i18n="ui_institution_source">Institution / source</span><select name="institution">{_option_list(options['institutions'], str(filters['institution']), blank_label='Any institution / source')}</select></label><label><span data-cde-public-i18n="ui_created_year">Created year</span><select name="created_year">{_option_list(options['created_years'], str(filters['created_year']), blank_label='Any created year')}</select></label><label><span data-cde-public-i18n="ui_coverage_year">Declared coverage year</span><select name="coverage_year">{_option_list(options['coverage_years'], str(filters['coverage_year']), blank_label='Any coverage year')}</select></label><label><span data-cde-public-i18n="ui_page_size">Page size</span><select name="page_size">{_page_size_options(int(result['page_size']))}</select></label><button type="submit" data-cde-public-i18n="ui_apply_filters">Apply filters</button><a href="/collections" data-cde-public-i18n="ui_clear_filters">Clear filters</a></form><div class="public-collection-pagination"><span data-cde-page-full data-cde-page-current="{int(result['page'])}" data-cde-page-total="{int(result['page_count'])}">Page {int(result['page'])} of {int(result['page_count'])}</span>{previous_link}{next_link}</div><div class="public-collection-results governance-table-wrap" role="region" aria-label="Public Archive Collections table" data-cde-public-aria="ui_public_archive_collections_table"><table class="public-collection-table governance-table governance-table--dense"><thead><tr><th scope="col" class="public-collection-reference table-cell--identifier" data-cde-public-i18n="ui_public_collection_reference">Public collection reference</th><th scope="col" class="public-collection-title table-cell--content" data-cde-public-i18n="ui_collection">Collection</th><th scope="col" class="public-collection-source table-cell--content" data-cde-public-i18n="ui_institution_source">Institution / source</th><th scope="col" class="public-collection-category table-cell--label" data-cde-public-i18n="ui_category">Category</th><th scope="col" class="public-collection-date-range table-cell--compact" data-cde-public-i18n="ui_date_range">Declared date range</th><th scope="col" class="public-collection-member-count table-cell--compact" data-cde-public-i18n="ui_visible_members">Visible members</th><th scope="col" class="public-collection-created table-cell--compact" data-cde-public-i18n="ui_created_date">Created date</th><th scope="col" class="public-collection-actions table-cell--action" data-cde-public-i18n="ui_actions">Actions</th></tr></thead><tbody>{body_rows}</tbody></table></div><div class="public-collection-pagination"><span data-cde-page-full data-cde-page-current="{int(result['page'])}" data-cde-page-total="{int(result['page_count'])}">Page {int(result['page'])} of {int(result['page_count'])}</span>{previous_link}{next_link}</div></main></body></html>""")


def _render_collection_pathway(events: list[dict]) -> str:
    rows = "".join(
        f"""<tr>
          <td class="public-collection-pathway-timestamp table-cell--timestamp">{escape(_display(event.get('timestamp')))}</td>
          <td class="public-collection-pathway-action table-cell--action">{escape(_display(event.get('action_label')))}</td>
          <td class="public-collection-pathway-actor table-cell--compact">{escape(_display(event.get('actor')))}</td>
          <td class="public-collection-pathway-state table-cell--note">{escape(_display(event.get('state_change')))}</td>
        </tr>"""
        for event in events
    ) or '<tr><td colspan="4">No public-safe collection pathway entries are available.</td></tr>'
    return f"""<section class="public-collection-pathway"><h2 data-cde-public-i18n="ui_collection_pathway">Collection Pathway</h2><p class="public-collection-boundary">Collection Pathway is a public-safe projection of the collection history. It remains separate from document Publication Pathway, Publication Provenance, Association Pathway, Administrative Audit, and record verification history.</p><div class="public-collection-pathway-wrapper governance-table-wrap" role="region" aria-label="Collection Pathway table" data-cde-public-aria="ui_collection_pathway_table"><table class="public-collection-pathway-table governance-table governance-table--dense"><thead><tr><th scope="col" class="public-collection-pathway-timestamp table-cell--timestamp" data-cde-public-i18n="ui_timestamp">Timestamp</th><th scope="col" class="public-collection-pathway-action table-cell--action" data-cde-public-i18n="ui_action">Action</th><th scope="col" class="public-collection-pathway-actor table-cell--compact" data-cde-public-i18n="ui_recorded_actor">Recorded actor</th><th scope="col" class="public-collection-pathway-state table-cell--note" data-cde-public-i18n="ui_public_safe_state_change">Public-safe state change</th></tr></thead><tbody>{rows}</tbody></table></div></section>"""


def _render_collection_members(memberships: list[dict]) -> str:
    def member_badge(item: dict) -> str:
        member_type = str(item.get("member_type") or "")
        return object_type_badge(member_type) if member_type else escape(_display(item.get("member_type_label")))

    rows = "".join(
        f"""<tr>
          <td class="public-collection-member-sequence table-cell--compact">Member {escape(_display(item.get('sequence_position')))} of {escape(_display(item.get('sequence_total')))}</td>
          <td class="public-collection-member-reference table-cell--identifier">{escape(_display(item.get('membership_reference')))}</td>
          <td class="public-collection-member-type table-cell--label">{member_badge(item)}</td>
          <td class="public-collection-member-document table-cell--content"><a href="{escape(str(item.get('member_url') or '#'))}">{escape(_display(item.get('member_title')))}</a>{f'<p>{escape(str(item.get("member_summary") or ""))}</p>' if item.get('member_summary') else ''}</td>
          <td class="public-collection-member-document-reference table-cell--identifier">{escape(_display(item.get('member_public_reference')))}</td>
          <td class="public-collection-member-format table-cell--label">{escape(_display(item.get('member_format')))}</td>
          <td class="public-collection-member-status table-cell--label">{escape(_display(item.get('member_status_label')))}</td>
          <td class="public-collection-member-section table-cell--label">{escape(_display(item.get('section_label')))}</td>
          <td class="public-collection-member-previous table-cell--action">{f'<a href="{escape(str(item.get("previous_member_url") or "#"))}" data-cde-public-i18n="ui_previous_in_collection">Previous in collection</a>' if item.get('previous_member_url') else 'Beginning of collection sequence'}</td>
          <td class="public-collection-member-next table-cell--action">{f'<a href="{escape(str(item.get("next_member_url") or "#"))}" data-cde-public-i18n="ui_next_in_collection">Next in collection</a>' if item.get('next_member_url') else 'End of collection sequence'}</td>
        </tr>"""
        for item in memberships
    )
    if not rows:
        rows = '<tr><td colspan="10" class="public-collection-empty">No active governed public members are currently visible for this collection.</td></tr>'
    return f"""<section class="public-collection-members"><h2 data-cde-public-i18n="ui_governed_members">Governed Collection Members</h2><p class="public-collection-boundary">This collection presents governed memberships in declared sequence order. Each item remains an independently governed public object with its own identity, provenance, lifecycle, relationships, and public page. The collection does not own, contain, or absorb its members. Sequence records navigational continuity only.</p><div class="public-collection-members-wrapper governance-table-wrap" role="region" aria-label="Governed Collection Members table" data-cde-public-aria="ui_governed_members_table"><table class="public-collection-members-table governance-table governance-table--dense"><thead><tr><th scope="col" class="public-collection-member-sequence table-cell--compact" data-cde-public-i18n="ui_public_position">Public position</th><th scope="col" class="public-collection-member-reference table-cell--identifier" data-cde-public-i18n="ui_membership_reference">Membership reference</th><th scope="col" class="public-collection-member-type table-cell--label" data-cde-public-i18n="ui_member_type">Member type</th><th scope="col" class="public-collection-member-document table-cell--content" data-cde-public-i18n="ui_member_object">Member object</th><th scope="col" class="public-collection-member-document-reference table-cell--identifier" data-cde-public-i18n="ui_public_reference">Public reference</th><th scope="col" class="public-collection-member-format table-cell--label" data-cde-public-i18n="ui_format_relationship">Format or relationship</th><th scope="col" class="public-collection-member-status table-cell--label" data-cde-public-i18n="ui_public_status">Public status</th><th scope="col" class="public-collection-member-section table-cell--label" data-cde-public-i18n="ui_section">Section</th><th scope="col" class="public-collection-member-previous table-cell--action" data-cde-public-i18n="ui_previous_plain">Previous</th><th scope="col" class="public-collection-member-next table-cell--action" data-cde-public-i18n="ui_next_plain">Next</th></tr></thead><tbody>{rows}</tbody></table></div></section>"""


@router.get("/collections/{collection_reference}", response_class=HTMLResponse)
def public_collection_page(collection_reference: str, return_to: str | None = None):
    conn = ac.get_db()
    try:
        collection = ac.get_public_collection(conn, collection_reference)
        pathway = ac.public_collection_history(conn, collection["id"])
        memberships = acm.collection_sequence(conn, collection["id"], root=intake_root(), public_only=True)["members"]
    except ValueError as exc:
        _not_found(exc)
    finally:
        conn.close()

    reference = str(collection.get("public_reference") or "")
    archive_return = sanitize_archive_return(return_to)
    canonical = f"/collections/{escape(reference)}"
    fields = (
        ("Public collection reference", reference),
        ("Title", collection.get("title")),
        ("Subtitle", collection.get("subtitle")),
        ("Institution / source", collection.get("institution_source")),
        ("Category", ac.category_label(collection.get("category"))),
        ("Description", collection.get("description")),
        ("Public note", collection.get("public_note")),
        ("Declared date range", _date_range(collection)),
        ("Visible member count", len(memberships)),
        ("Created date", collection.get("created_at")),
        ("Current state", _active_label(collection.get("is_active"))),
        ("Public visibility", _visibility_label(collection.get("is_public"))),
    )
    rows = "".join(
        f"<tr><th>{escape(label)}</th><td>{escape(_display(value))}</td></tr>"
        for label, value in fields
    )
    pathway_html = _render_collection_pathway(pathway)
    members_html = _render_collection_members(memberships)
    return HTMLResponse(content=f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{escape(_display(collection.get('title')))} | Public Archive Collection</title><link rel="canonical" href="{canonical}"><meta name="description" content="Public archive collection {escape(reference)}: {escape(_display(collection.get('title')))}."><style>*{{box-sizing:border-box}}body{{margin:0;background:#f7f7f4;color:#1f2933;font-family:system-ui,sans-serif}}main{{width:min(1120px,calc(100% - 32px));margin:32px auto 64px}}h1,h2{{color:#143a52}}a{{color:#245d61}}{PUBLIC_NAVIGATION_CSS}{PUBLIC_GOVERNANCE_TABLE_CSS}.public-collection-reference{{font:700 .9rem ui-monospace,monospace;letter-spacing:.03em;color:#555}}.public-collection-boundary{{padding:14px;border-left:4px solid #2e8b9a;background:#fff;line-height:1.55}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{padding:10px;border:1px solid #e1dfd8;text-align:left;vertical-align:top;overflow-wrap:break-word;word-break:normal}}th{{width:230px;background:#faf9f5;color:#555}}.public-collection-members-table{{min-width:1420px;table-layout:auto}}.public-collection-members-table th{{background:#143a52;color:#fff;width:auto}}.public-collection-members-table th,.public-collection-members-table td,.public-collection-pathway-table th,.public-collection-pathway-table td{{overflow-wrap:normal;word-break:normal}}.public-collection-member-sequence{{min-width:130px;white-space:nowrap}}.public-collection-member-reference{{min-width:220px;font-family:ui-monospace,monospace}}.public-collection-member-type{{min-width:180px;white-space:nowrap}}.public-collection-member-document{{min-width:300px;width:30%}}.public-collection-member-document p{{margin:.35rem 0 0;color:#555;line-height:1.45}}.public-collection-member-document-reference{{min-width:200px}}.public-collection-member-format,.public-collection-member-status,.public-collection-member-section{{min-width:140px;white-space:nowrap}}.public-collection-member-previous,.public-collection-member-next{{min-width:190px}}.public-collection-pathway-table{{min-width:900px;table-layout:auto}}.public-collection-pathway-timestamp{{min-width:180px;white-space:nowrap}}.public-collection-pathway-action,.public-collection-pathway-actor{{min-width:150px}}.public-collection-pathway-state{{min-width:300px;width:100%}}.public-collection-empty{{padding:14px;background:#fff;border:1px solid #e1dfd8}}</style></head><body><main class="public-collection-detail">{public_primary_navigation(active="collections")}{public_breadcrumbs([("Home", "/"), ("Archive", archive_return), ("Collections", "/archive?type=public_collection"), (_display(collection.get("title")), None)])}{archive_back_link(archive_return)}<p>{object_type_badge("public_collection")}</p><p class="public-collection-reference">{escape(reference)}</p><h1>{escape(_display(collection.get('title')))}</h1><section class="public-collection-summary"><h2 data-cde-public-i18n="ui_collection_summary">Collection Summary</h2><table>{rows}</table></section><section><h2>Collection Governance Boundary</h2><p class="public-collection-boundary">{escape(BOUNDARY_TEXT)} Removing an object from a collection does not delete or invalidate that object, and object-level changes do not silently rewrite collection membership history.</p></section>{members_html}{pathway_html}</main></body></html>""")
