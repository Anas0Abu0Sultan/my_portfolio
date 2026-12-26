# Academic dashboard update

Implemented locally only. No commit, GitHub push, deployment, production access, dependency change or schema migration was performed.

## Behaviour

The owner dashboard has fourteen focused sections, an accessible collapsible/mobile sidebar, an independent light/dark theme, draft/publication controls, notifications and unsaved-edit warnings. Its CSS and JavaScript load only in academic administration templates.

Chapters and experience use a combined bilingual editor with gallery previews, multiple reviewed uploads, replacement, captions, alternative text, a first/lead image, drag ordering, move buttons, Remove/Undo and upload progress. Explicit image IDs and DELETE flags protect retained relationships. Replacing a copy or changing its image metadata creates a new private storage object; the previous published copy remains valid until Publish. Removal detaches the gallery link. Shared assets remain protected.

Applications are separate from conditional/unconditional admissions in inventory, public totals and funding selectors. Status conversion retains the record ID. Archives remain available. Unknown historical admission statuses are preserved in an owner review notice rather than counted as offers. Public HTML changes are limited to the optional applications subsection, using existing offer styles and interactions.

The media library supports search, type/approval/usage filters, protected previews, file sizes and usage lists. Document categories use existing editorial JSON. Accommodation uses the existing living-expense category with a separate named line. Complete budgets retain the existing currency, period and award restrictions.

A publication ValidationError now leaves its atomic transaction before rendering errors. Submitted edits remain visible; neither the previous draft nor published snapshot is falsely reported as saved. New file keys are tracked and orphan cleanup uses the existing logged retry queue.

## Modified files

- `port_app/academic.py`
- `port_app/academic_forms.py`
- `port_app/academic_views.py`
- `port_app/templates/academic/asset.html`
- `port_app/templates/academic/copy.html`
- `port_app/templates/academic/dashboard.html`
- `port_app/templates/academic/entry.html`
- `port_app/templates/academic/offer_delete.html`
- `port_app/templates/academic/public.html`
- `port_app/urls.py`

## Created files

- `port_app/academic_dashboard.py`
- `port_app/academic_editor.py`
- `port_app/static/css/academic-admin.css`
- `port_app/static/js/academic-admin.js`
- `port_app/templates/academic/admin/base.html`
- `port_app/templates/academic/admin/entries.html`
- `port_app/templates/academic/admin/field.html`
- `port_app/templates/academic/admin/form_fields.html`
- `port_app/templates/academic/admin/funding.html`
- `port_app/templates/academic/admin/gallery.html`
- `port_app/templates/academic/admin/gallery_row.html`
- `port_app/templates/academic/admin/icon.html`
- `port_app/templates/academic/admin/icons.html`
- `port_app/templates/academic/admin/media_library.html`
- `port_app/templates/academic/admin/offers.html`
- `port_app/templates/academic/admin/overview.html`
- `port_app/templatetags/academic_admin.py`
- `port_app/test_academic_dashboard.py`

## Verification

- 64 Django tests passed in an isolated test database and temporary storage, including a storage backend without filesystem paths or public URLs.
- Checks cover inline upload, replacement, detach, shared-file safety, IDs/ownership/CSRF, review permission, rollback cleanup, duplicate submissions, order/lead image, draft isolation, publication errors, conversion, archives, historical statuses and bounded dashboard queries.
- Django system checks, `makemigrations --check --dry-run`, JavaScript syntax and Python 3.10 grammar checks passed. No migrations are required. Static collection copied 417 files to temporary storage.
- Chromium rendered all fourteen dashboard sections at 1440, 768 and 375 px without horizontal overflow. Bilingual tabs, themes, drag ordering, mobile move buttons, actual touch input, Cancel, protected image/PDF previews and upload/save/publish were exercised.
- Twelve public-route loads covered the academic primary/alias, Arabic and professional portfolio at those widths. Both authenticated preview languages, anonymous dashboard protection and Arabic application dialogs passed.
- All portfolio/academic/offer/asset rows match the initial local database. Only login/session metadata differs; it was left intact. Protected environment/configuration, models, existing migrations, public CSS/JS and professional templates are unchanged.

## Owner steps

Dashboard: `/dashboard/academic-support/`.

**Replace an image:** My Story (or Experience & Projects) → Edit / Manage Images → Replace on the chosen image → review the new public copy, captions and both alternative texts → confirm manual review → Save Draft → Preview → Publish Changes. Save keeps the old public version until publication. Remove only detaches; Undo cancels a pending removal. New uploads require the existing public-evidence approval permission.

**Convert an application:** Pending Applications → choose Conditional admission or Unconditional admission on the existing row → Change Status → Preview → Publish Changes. No duplicate university or application is created.

## Manual PythonAnywhere release

Transfer only the listed source files using the existing release process, including all new files. Preserve the server database, media, private evidence, environment files and existing Web/virtualenv configuration. From the existing project directory, with the Web app's existing virtualenv active, run:

```sh
python manage.py check
python manage.py collectstatic --noinput
```

Then use **Reload** on the existing PythonAnywhere Web tab. No `migrate`, new package installation, database replacement or setup/seeding command is needed for this change. These production commands were not run.

## Limits

Runtime tests used Python 3.12 / Django 5.1; Python 3.10 syntax was verified. A live PythonAnywhere worker and the actual configured remote storage were not exercised. Original private document uploads remain disabled; public-copy redaction and metadata review are manual. Failed file deletions retain the existing `cleanup_portfolio_media` retry path.

Local synthetic screenshots: `/tmp/academic-dashboard-review-_j7mbp60/screenshots/final-overview-1440.png`, `/tmp/academic-dashboard-review-_j7mbp60/screenshots/final-chapter-ar-375.png`.
