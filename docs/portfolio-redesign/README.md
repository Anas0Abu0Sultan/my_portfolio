# Portfolio redesign delivery

This implementation follows the user's supplied academic/engineering brief. It preserves the existing URL names and ORM-managed content, with no frontend framework or new runtime package.

## Changes

- Rebuilt the public home with a compact portrait hero, evidence-backed highlights, three-column work grid, full-width experience entries, dedicated publication, compact education, grouped skills and contact.
- Rebuilt project details, all active portfolio management forms, sign-in, password reset and status templates on one visual system. Removed active dependency on Bootstrap/CDN scripts and duplicated inline form styles.
- Added the exact requested CSS palette, self-hosted variable Inter with fallback/swap, responsive grids, reduced-motion/print styles and visible focus indicators.
- Added reusable project, image and field partials; field errors have explicit accessibility associations. Contact uses Django validation and preserves bound input on failure. Success feedback remains beside the form after redirect.
- Separated scientific research from engineering experience without removing supporting documents or owner controls. Publication result is qualified as dataset-specific.
- Added optional responsive WebP previews. The originals and database media references are preserved.

## Files

Core presentation:
- `port_app/templates/portfolio_base.html`, `home.html`, `projects/project_detail.html`
- `port_app/templates/components/{project_card,owner_project_tools,responsive_image,form_fields}.html`
- `port_app/static/css/portfolio.css`, `port_app/static/js/portfolio.js`
- `port_app/static/fonts/` (Inter and its OFL license), `port_app/static/img/previews/`

Data and form plumbing:
- `port_app/presentation.py`, `port_app/content/verified_profile.json`
- `port_app/context_processors.py`, `portfolio/settings.py` (shared identity processor)
- `port_app/forms.py` (ContactForm), `port_app/views.py` (read-only presentation and contact feedback; bound edit errors)
- `port_app/templatetags/{portfolio_images,portfolio_forms}.py`
- `port_app/management/commands/build_portfolio_previews.py`
- `port_app/tests.py`

Shared forms and authentication:
- `port_app/templates/form_page.html`, `base.html`
- `port_app/templates/{add_personal_information,update_personal_information,add_skill,update_skill,update_education,add_experience,update_experience,add_can_do}.html`
- `port_app/templates/projects/{add_project,update_project,project_image_form}.html`
- `port_app/templates/services/{add_service,update_service}.html`
- `port_app/templates/my_registration/{login,logged_out,password_reset_form,password_reset_confirm,password_reset_done,password_reset_complete}.html`
- `port_app/templates/404.html`

## Verification

- `python manage.py check`: no issues.
- `python manage.py test port_app`: 20 tests pass, including contact validation/header injection/failure/success/CSRF, absence of optional media, dynamic edits, research separation, owner controls and form errors. Email delivery uses the in-memory backend or a mock during tests.
- JavaScript syntax check passes. Every Django template compiles; real home and three project detail requests return HTTP 200.
- Palette contrast: primary text/background 17.09:1; secondary text/card 8.13:1; primary button 12.66:1; hover button 10.06:1; control border/card 3.50:1.
- Image previews: 17 referenced media files, 4,287,856 bytes of originals versus 160,182 bytes for the smallest previews; all responsive variants total about 1.3MB. These are asset-size measurements, not a production Core Web Vitals claim.
- Original database hash changed while work was in progress because the user edited their name; the edit was confirmed and retained. A subsequent logical checkpoint verifies portfolio records remain unchanged by validation. No migration, data import or record save was run against the real database.

## Maintenance

After uploading or replacing images, regenerate previews with `python manage.py build_portfolio_previews` and restart the application to refresh its optional manifest cache. Images without an up-to-date preview fall back to the uploaded original. Preview assets and the local font use Django static files.

See `content-verification.md` for unresolved personal details and CV/version discrepancies. Nothing was deployed, published or pushed.

## Browser validation and screenshots

Real Django pages were inspected with Chromium at 360, 390, 768, 1024 and 1440px. There is no horizontal overflow at those widths. The project grid uses one, two and three columns as specified. All three detail pages render on desktop and mobile. Original PDF download succeeds. Invalid contact input is rejected without external email; valid/failure delivery is exercised only by isolated tests.

Keyboard skip-to-content, main focus, mobile menu expansion/Escape, anchor offsets, dynamic navigation highlighting and JavaScript-disabled navigation were checked. No JavaScript page errors were reported. Font and image files are served locally.

At 1440×1000, the original rendered page was **6,594px** high and the redesigned page is **4,566px** high: **30.8% less height**, including the new dedicated research content. This is measured against a frozen render of the actual original Django template, saved before implementation with its original styles and script. It is not a comparison against a mockup.

- [Before — desktop](screenshots/before-desktop-1440.png)
- [After — desktop](screenshots/after-desktop-1440.png)
- [After — first screen](screenshots/after-desktop-first-screen.png)
- [Mobile — 390px](screenshots/after-mobile-390.png)
- [Mobile — 360px](screenshots/after-mobile-360.png)
- [Research detail](screenshots/research-desktop.png)
- [Project detail](screenshots/project-detail-desktop.png)
- [Mobile sign-in](screenshots/sign-in-mobile.png)

Machine-readable measurements are in `browser-validation.json`.
