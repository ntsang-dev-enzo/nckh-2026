# Admin interface

## Scope

- `app.py` selects the Admin styles only for an authenticated session whose active role is `admin`. Admin renders its own left rail within the main workspace. The original role router and the Teacher/Student sidebar are retained.
- `admin_components.py` owns the Admin sidebar, page/section headings, table and empty-state helpers. User-supplied profile text is HTML-escaped.
- `admin.css` owns presentation tokens and scoped overrides.
- `views/admin_view.py` renders overview, users, academic directories and configuration.
- Authentication, API client, backend, database, shared styles, login, Teacher and Student views are unchanged.

The four Admin sections use native Streamlit buttons in a persistent left column: Tổng quan, Người dùng, Danh mục đào tạo and Cấu hình hệ thống. There are no radio controls, top navigation tabs or collapsible navigation drawers. Each button has a Material icon; the selected button uses a pale blue background and a blue left indicator. Selection is stored in the presentation-only `st.session_state.admin_section` key by a button callback.

The left rail includes branding, the four destinations, profile information and the existing logout action. The rail is 232 px wide on desktop and 200 px on smaller laptops; the active content occupies the right column. The navigation selection is cleared on logout, while the existing `clear_login_session()` and rerun remain unchanged. There is no role-switch control.

Each section renders into a stable `admin_page_*` container. `apply_admin_section_visibility()` hides only the inactive containers with scoped CSS. All section widgets stay mounted, like the previous tabs, to preserve filters, selected accounts and form state across navigation. This is presentation state, not an authorization mechanism. All eight existing data reads still execute once per rerun. Native academic sub-tabs remain unchanged.

The overview uses a shared KPI strip above separate chart and report panels. The user list has a filter/count toolbar and an adjacent account-action panel. System configuration keeps one form and one submit action, with deadlines and registration limits grouped beside maintenance settings. Page headers use an academic breadcrumb and a restrained blue left border.

## Visual foundation

| Token | Value / purpose |
|---|---|
| Primary | `#1e3a8a`, blue for navigation, actions, KPI values and chart |
| Background / surface | `#f8fafc` / `#ffffff` |
| Text / secondary text | `#0f172a` / `#64748b` |
| Border | `#e2e8f0` |
| Spacing | 4, 8, 12, 16, 24, 32 px; larger clearance is a multiple of 32 |
| Typography | Existing font stack with system fallbacks, no downloads; title 27, section 20/17, body 14, label 13, caption 12 px |
| Corners | 6 px controls, 8 px surfaces |
| Icons | Streamlit Material Symbols exclusively within Admin |

Use native Streamlit forms, widgets, tables and alerts. Keep data tables outside unnecessary card wrappers. Only real API results feed KPIs and charts; no trends or invented activity feeds are displayed.

CSS uses explicit `st-key-admin_*` containers and a small number of Streamlit `data-testid` / accessibility / widget attributes. App-level rules require the Admin workspace through `:has()`. No generated Emotion class names, JavaScript injection, global theme files or additional dependencies are used. Review the small set of attribute selectors after a Streamlit upgrade. Keyed container styling is documented in [Streamlit's container reference](https://docs.streamlit.io/develop/api-reference/layout/st.container).

## Existing behavior retained

- Account creation fields, required-field validation, default password and payload.
- Role filtering, reset to `123`, and deletion restriction for username `admin`.
- Semester creation/deletion, faculty/major creation and class listing.
- Configuration ID, date defaults, numeric bounds, checkbox value and update payload.
- Authenticated role routing, session `user` / `role`, logout clearing `chat_history`.
- Existing read APIs, with a shared majors result for both relevant sections.

The API client still returns empty collections for some failed requests. This UI does not add a connectivity indicator or claim that empty lists prove a successful load. Backend behavior, including authorization and configuration update semantics, is outside this change.

## Verification

Run from the project root:

```powershell
python -B -X utf8 -m unittest discover -s tests -v
```

The Admin regression suite covers every main-workspace destination and visibility rule, KPI values, user filtering and action targets, creation validation and payloads, academic actions, configuration payload/errors, empty data, authenticated role routing/CSS injection and logout. Additional checks exercise session restoration, filter/account persistence across navigation, configuration values after a failed save and one read per resource per rerun. All writes are mocked and do not alter the database.

Validation uses Streamlit 1.63.0 AppTest. The old test expecting a `role_switcher` widget was updated to exercise existing authenticated-role routing; the removed widget was not reintroduced. API client, backend, authentication/session, login, Teacher and Student views and shared styles remain outside the implementation change. `app.py` only changes the placement of the Admin rail; its role router and the Teacher/Student sidebar body are preserved.

Visual browser verification remains outstanding: the available computer-use surface reported no connected browsers or apps. AppTest does not verify CSS painting, overflow, focus appearance or mobile rendering. Before accepting visual QA, inspect all four left-menu destinations at desktop and narrow widths, verify keyboard focus and button activation, and check login and each authenticated role separately. At widths up to 1100 px, the KPI row wraps and user/config side panels stack; at 900 px padding shrinks, at 640 px the rail stacks openly above content, and at 480 px KPIs become one column.
