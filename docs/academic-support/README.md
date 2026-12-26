# Academic sponsorship and screenshot management

Implemented locally; nothing has been deployed, sent, charged or published on the online portfolio. After the reported local startup error, migrations were applied to the normal local `db.sqlite3` with a backup. Every pre-existing portfolio row/field and all original uploaded files were preserved; the academic page remains unpublished. The published page used in browser checks is a disposable fixture in `/tmp/portfolio-academic-review`.

## Root cause and changes

The existing `/add_project/<id>/add_image/` view instantiated an unbound new-image ModelForm. It never queried the saved gallery and had no individual deletion path. Edit project only bound Project fields. Login alone also allowed access to another account's projects, and the project deletion URL mutated data on GET.

The retained screenshots route and Edit project now share an ID-bound inline formset. Explicit DELETE flags, owner scoping, parent-ID validation, management fields, a stale-gallery check, CSRF and atomic writes prevent omission-based deletion. Files use unique keys and separate storage-backed WebP thumbnails. Replacement preserves image IDs, position and metadata; cover removal selects the first remaining image. A separate confirmation page handles project deletion. Both Django admin paths remain functional and enforce ownership.

The custom editor has saved/pending previews, replacement, caption, alt text, cover, numeric order, drag/drop, keyboard/touch move buttons, multiple selection, pending counts, Undo and Cancel. Pending removals disable their file inputs. An empty upload row is never saved as a blank image. Failures roll back records, retain text edits and saved previews, clean new managed orphan uploads, and request file re-selection.

`AcademicPage` holds separate editable copy and a published snapshot; `AcademicEntry` holds individual bilingual chapters, offers, funding lines, evidence, work, selected projects, future goals, contacts and optional commitments. Shared records resolve by ID and empty overrides inherit on explicit publication. Hide/remove is reversible and never deletes an underlying project. Setup runs only once for an existing page and never overwrites edits or publishes content.

The public academic template has separate navigation, social metadata, English/RTL Arabic routes, programme-specific budgets/contact subjects, native-details fallbacks enhanced with accessible dialogs, and a one-page A4 summary. The career page has only an owner dashboard link and an optional small academic link under education; its hero, CV, portrait and six anchors remain separate.

## Main files

- Media: `port_app/media.py`, `models.py`, `forms.py`, `views.py`, `signals.py`, `admin.py`, screenshot templates, `static/js/media-editor.js`, `static/css/media-editor.css`.
- Academic: `academic.py`, `academic_defaults.py`, `academic_forms.py`, `academic_storage.py`, `academic_views.py`, `templates/academic/`, `static/css/academic.css`, `static/js/academic.js`.
- Integration: `urls.py`, `templates/portfolio_base.html`, `templates/home.html`, project card/detail templates.
- Checks: `test_media.py`, `test_academic.py`, `browser-check.cjs`; isolated settings: `portfolio/local_review_settings.py`.

## Migrations and commands

Migrations `0020`–`0023` add image metadata/thumbnail fields, cleanup tasks, academic models, unique cover keys, and historical cover references. Existing file keys are preserved. Migration 0023 adds a gallery reference only when a historical cover lacks one. Its reverse deliberately retains those valid references rather than deleting media or post-upgrade edits. Schema rollback drops new editorial fields, so back up before any rollback.

For a reviewed installation, the commands are:

```sh
.venv/bin/python manage.py migrate
.venv/bin/python manage.py backfill_screenshot_thumbnails
.venv/bin/python manage.py setup_academic_support
.venv/bin/python manage.py collectstatic --noinput
```

`migrate` was subsequently run against the normal **local** database to repair the reported missing-table error. The other commands above have not been run against that database. No production database was accessed. Setup creates drafts only; publication remains an explicit owner action. Retry failed file cleanup with `manage.py cleanup_portfolio_media`. Run it periodically through the existing hosting scheduler if needed. Cleanup uses configured storage APIs, verifies references and limits deletion to application-owned screenshot keys; fallback images are excluded. Superseded originals and generated storage thumbnails are cleaned after commit. Failed cleanup is logged and retained for retry.

Historical prebuilt responsive previews in the repository's static bundle are deployment assets. This change does not delete source-controlled static files during web requests. If withdrawing a historical screenshot requires withdrawing its old static preview too, rebuild/prune those previews and invalidate any hosting/CDN caches. No private academic evidence enters the preview builder.

## Reproduce locally

Use a fresh `/tmp` review root. `prepare_review.py` backs up the existing database read-only, copies media, migrates only the copy and creates a visibly labelled synthetic image project plus a local published academic fixture.

```sh
PORTFOLIO_REVIEW_ROOT=/tmp/portfolio-review-fresh PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python docs/academic-support/prepare_review.py
PORTFOLIO_REVIEW_ROOT=/tmp/portfolio-review-fresh PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python manage.py runserver 127.0.0.1:8765 --settings=portfolio.local_review_settings --noreload
```

The review email backend is in-memory. Browser tooling was installed only under `/tmp/portfolio-browser`, not added to application dependencies. With Playwright and Chromium available, set `PLAYWRIGHT_MODULE`, `CHROMIUM_PATH` and the same `PORTFOLIO_REVIEW_ROOT`, then run `node docs/academic-support/browser-check.cjs`. The harness rejects non-local hosts and checks the test-project label before mutating it. Use a fresh fixture for each complete run.

## Verification performed

- 43 tests passed after removing duplicate inherited test runs. Django system checks, no outstanding migrations, JavaScript syntax checks and static collection (411 files) passed.
- Automated tests cover A/B/C deletion, replacement, metadata/order/cover, deleting all and adding again, ID mismatch/omission, ownership, CSRF, invalid image bytes/size/dimensions/count, rollback, shared-file protection, cleanup retry, pathless storage, empty upload rows, and both admin editing paths.
- Publication tests cover draft isolation, withdrawal, language routes, optional cross-link independent of publication, idempotent setup, selected-project removal, separate evidence permissions, unpublished/revoked document access, and no private storage path in public output.
- Budget tests cover incomplete data, currencies, programme isolation, unconfirmed applications and restricted awards.
- A separate copy of the original database passed forward → 0019 rollback → forward migration checks, preserving all three project records and all 13 historical image references without duplication.
- Chromium checked English and Arabic at 360, 768 and 1440px: no horizontal overflow, focus containment, Escape, return focus, direct `#offers`, refresh/history, language switching, anonymous controls, private preview and non-JavaScript offer/contact operation.
- Chromium exercised Undo, multiple selection, pending-file removal, Cancel, removal of B, saved public gallery, replacement, move buttons, cover and 360px editor layout. All six career anchors, job CV URL, portrait URL and project count were retained. Four cards in the browser fixture means the three existing projects plus one synthetic test project.
- The English and Arabic sponsor summary PDFs each contain one A4 page. Screenshots were visually inspected. Emulated touch covered Move later, Remove/Undo, Cancel, and the RTL mobile menu. Pointer drag/drop reordering also passed, with Cancel retaining stored order.

Machine-readable checks: [verification.json](screenshots/verification.json). Detailed browser results: [browser-results.json](screenshots/browser-results.json).

Screenshots: [English hero](screenshots/hero-en-1440.png), [Arabic mobile hero](screenshots/hero-ar-360.png), [story](screenshots/story-en-1440.png), [offer dialog](screenshots/offer-en-1440.png), [desktop image editor](screenshots/project-image-editor-1440.png), [mobile image editor](screenshots/project-image-editor-360.png). All six language/viewport combinations are in `screenshots/`. [Print summary](screenshots/sponsor-summary-en.pdf).

## Owner steps

**Remove one screenshot:** sign in → project card → Manage screenshots (or Edit project) → Remove on the intended image → inspect the pending count → Save changes. Undo cancels a pending removal. Cancel leaves stored media unchanged. Delete project is separate and requires explicit confirmation.

**Publish the academic page:** sign in → Academic Support → edit each chapter/offer/evidence/work/translation, and save draft items → configure funding sources and checked dates → review Desktop/Mobile and Arabic previews → Save draft → Publish and confirm. Unpublish blocks both public language routes and evidence access. Toggle Cross link and Save draft to control the education link while leaving the published page shareable. Copy full/offer links from the dashboard.

**Evidence and academic CV:** the owner needs the separate `port_app.publish_public_evidence` permission, assigned through the existing user-permission admin by an authorized administrator. No ordinary staff privileges are expanded. Original private-document uploads are disabled. Upload only a manually reviewed redacted public copy, attach it to a visible draft entry and Publish. To replace a copy, upload a new one and attach it in the draft; do not overwrite the published file. Revoke approval to block access immediately. Academic CV is independent of the job CV and appears only when an approved CV copy is explicitly attached to a visible evidence entry. No CV copy was supplied here.

Default evidence storage is `private_academic/` outside MEDIA_ROOT and ignored by Git. An optional `academic_private` storage alias may provide a private remote backend. It must remain private and must never be mounted as public media/static. Files are streamed through permission/publication checks with no-store responses, not raw storage URLs. Public-copy review explicitly covers IDs, application numbers, QR codes, signatures, addresses, passport data, embedded text and metadata; there is no claim of automatic redaction.

## Remaining assets and limits

- Review the seeded offers, conditions, academic distinctions, wording and translations before publication. Offers are not funded places or enrolment confirmations.
- Supply verified programme costs, periods, currencies, checked dates, sources and award restrictions. Incomplete budgets intentionally have no total or progress bar.
- Supply manually reviewed offer letters, optional academic CV and optional approved story photos/portrait override. No evidence documents or new personal photos were fabricated.
- This checkout has only Dream Job Platform, Luminous Threads Store and Fashion Electronic. SVG Scholarships and the other live-only projects cannot be linked from records absent here. The draft prefers SVG if present at setup; otherwise it selects two existing records. TechCare/Global Communities narrative drafts use the facts supplied in the request without creating shared career records.
- Actual hosted remote storage, CDN invalidation, email delivery, physical touch hardware, external links and post-deployment behavior were not tested. Storage-error recovery was exercised in the custom dashboard; an actual remote-storage failure inside Django admin remains unverified. Storage without local filesystem paths was tested. Email sending, payments, online mutations and deployment were not performed.
- The external reference site could not be accessed. Layout and copy were created from the supplied brief.

## Intended public URLs

Career: `https://anasabusultan.pythonanywhere.com/Anas-Abu-Sultan/`

Academic English: `https://anasabusultan.pythonanywhere.com/Anas-Abu-Sultan/academic-support/`

Academic Arabic: `/Anas-Abu-Sultan/academic-support/ar/`; offers deep link adds `#offers`.

أرسل رابط الملف المهني إلى أصحاب العمل. وأرسل رابط الصفحة الأكاديمية إلى جهات المنح والدعم الدراسي، بعد نشر التحديثات ونشر الصفحة من لوحة التحكم. الرابط الأكاديمي الجديد ليس معلنًا بوصفه مباشرًا الآن.

## Local startup repair

Applied migrations 0020–0023 to the normal local database after the missing `port_app_academicpage` error. Backup: `/tmp/portfolio-local-migration-20261225T105145Z/db.sqlite3`. Verified every pre-existing portfolio field against the backup, three projects retained, 13 historical image records retained, and three additional cover-only gallery references created without copying files. The career route returns 200; both academic routes return 404 until publication. No academic page was seeded or published.
