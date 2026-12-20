# Dark technical portfolio implementation

**Goal:** Present existing work clearly to employers and scholarship reviewers.
**Architecture:** Add an independent public layout and stylesheet, replacing the home and project detail templates. Preserve existing Django models, views and management templates.
**Tech stack:** Django templates, CSS, vanilla JavaScript.
**Spec:** `docs/superpowers/specs/2026-12-20-portfolio-design.md`

## Constraints and review focus

Preserve existing local changes. Work in the current IDE checkout because it contains the user's uncommitted project state. No database changes or new runtime dependencies. Check absent CV/portrait/project cover, long content, anonymous versus owner tools, contact field compatibility, and mobile navigation.

## Tasks

- [x] Create a public base, dark responsive styles and progressive navigation script.
- [x] Rebuild home around projects, experience, education, skills and contact using existing records.
- [x] Rebuild project details with guarded media and full-size gallery links.
- [x] Verify Django checks, template rendering with absent optional media, real database pages, links and static assets. Inspect responsive layout in a browser if available.

Verification uses Django's test client and template rendering, without modifying the user's database. UI changes are reversible; no tests that merely duplicate markup will be added.

## Validation evidence

- `manage.py check`: no issues.
- `node --check port_app/static/js/portfolio.js`: passed.
- Read-only Django client checks: real homepage and all three projects return HTTP 200; navigation targets and owner management routes resolve; local static files exist; contact field contract and CSRF are preserved.
- Template checks: no optional CV, portrait or project cover renders without errors; empty collections render fallbacks; project description remains HTML escaped.
- Existing media references all point to files present on disk.
- `manage.py test`: no tests are defined in the repository (0 tests).
- Browser visual verification unavailable: no browser or browser automation package is installed. Responsive layout is implemented with breakpoints at 1100, 900 and 640 pixels; reduced motion and print styles are included.

Independent code review found fixed HTML image heights in project details. Both cover and gallery images now use `height: auto` for responsive sizing. No other important issues were reported.
