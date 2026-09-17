# Admin interface

## Scope

- `app.py` selects the Admin styles and sidebar only for an authenticated session whose active role is `admin`. The original role router and the Teacher/Student sidebar are retained.
- `admin_components.py` owns the Admin sidebar, page/section headings, table and empty-state helpers. User-supplied profile text is HTML-escaped.
- `admin.css` owns presentation tokens and scoped overrides.
- `views/admin_view.py` renders overview, users, academic directories and configuration.
- Authentication, API client, backend, database, shared styles, login, Teacher and Student views are unchanged.

The four Admin sections use native Streamlit tabs in the main workspace. The left sidebar is for testing role previews, profile information and logout only; it contains no Admin function menu. All tab contents remain mounted, matching the original tab behavior. Native academic tabs and role routing remain unchanged. No custom navigation session key is needed.

## Visual foundation

| Token | Value / purpose |
|---|---|
| Primary | `#244a68`, academic navy for actions, KPI values and charts |
| Background / surface | `#f6f7f9` / `#ffffff` |
| Text / secondary text | `#202d3a` / `#586777` |
| Border | `#dde3e9` |
| Spacing | 4, 8, 12, 16, 24, 32 px; larger clearance is a multiple of 32 |
| Typography | Segoe UI / Arial; title 28, section 20/18, body 14, label 13, caption 12 px |
| Corners | 6 px controls, 8 px surfaces, 4 px role label |
| Icons | Streamlit Material Symbols exclusively within Admin |

Use native Streamlit forms, widgets, tables and alerts. Keep data tables outside unnecessary card wrappers. Only real API results feed KPIs and charts; no trends or invented activity feeds are displayed.

CSS uses explicit `st-key-admin_*` containers and a small number of Streamlit `data-testid` / accessibility / widget attributes. App-level rules require the Admin workspace through `:has()`. No generated Emotion class names, JavaScript injection, global theme files or additional dependencies are used. Review the small set of attribute selectors after a Streamlit upgrade. Keyed container styling is documented in [Streamlit's container reference](https://docs.streamlit.io/develop/api-reference/layout/st.container).

## Existing behavior retained

- Account creation fields, required-field validation, default password and payload.
- Role filtering, reset to `123`, and deletion restriction for username `admin`.
- Semester creation/deletion, faculty/major creation and class listing.
- Configuration ID, date defaults, numeric bounds, checkbox value and update payload.
- Demo role preview, session `user` / `role`, logout clearing `chat_history`.
- Existing read APIs, with a shared majors result for both relevant sections.

The API client still returns empty collections for some failed requests. This UI does not add a connectivity indicator or claim that empty lists prove a successful load. Backend behavior, including authorization and configuration update semantics, is outside this change.

## Verification

Run from the project root:

```powershell
python -B -X utf8 -m unittest discover -s tests -v
```

The regression suite covers every Admin section, KPI values, user filtering and action targets, creation validation and payloads, academic actions, configuration payload/errors, empty data, role switching/CSS injection and logout. All writes are mocked and do not alter the database.

Also checked with Streamlit 1.63.0 and read-only calls to the running API: all four Admin sections render without AppTest exceptions. Source hashes confirmed that the API client, backend, login, Teacher and Student views and shared styles were unchanged. The original Teacher/Student sidebar has an identical Python AST.

Visual browser verification remains outstanding: the available computer-use surface reported no connected browsers or apps. AppTest does not verify CSS painting, overflow, focus appearance or mobile rendering. Before accepting visual QA, inspect all four sections at desktop and narrow widths, collapse/reopen the sidebar, and switch Admin → Teacher → Student → Admin to confirm appearance and contrast.
