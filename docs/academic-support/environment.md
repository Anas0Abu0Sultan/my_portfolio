Required production environment (do not upload the local `.env.local`):

- `PORTFOLIO_SECRET_KEY`: a strong secret. Retain your existing production key to preserve sessions.
- `PORTFOLIO_DEBUG=False` on production. Local ignored `.env.local` keeps the current local setting.
- `PORTFOLIO_ALLOWED_HOSTS`: comma-separated hostnames.
- `PORTFOLIO_EMAIL_HOST_PASSWORD`: existing SMTP app credential; rotate previously exposed credentials.
- `PORTFOLIO_OWNER_USERNAME`: existing public-profile owner's username (recommended; otherwise the first existing profile is selected).

No new runtime dependencies. Run `manage.py migrate` (0024–0028) before reloading new code, then `manage.py collectstatic --noinput`. Keep `private_academic/` outside every public static/media mapping. Existing uploads and the database must not be replaced.

Academic-only transfer:
`manage.py academic_transfer export /private/location/academic.json --owner EXISTING_USERNAME`
`manage.py academic_transfer import /private/location/academic.json --owner EXISTING_USERNAME --dry-run`
An explicit `--update` permits conflicting **draft** academic fields to change; repeat dry-run with it first. Shared profile/projects/experience/education are only resolved, never imported or overwritten. Missing/ambiguous references abort. Imports never publish or replace the database, and new copied files need manual approval. The JSON contains documents and personal academic copy: keep it private, do not commit it or place it in media/static. Export refuses overwriting an existing file. Imported drafts require review in both languages before publishing.

The pre-existing `.env` is already tracked in this repository despite ignore rules. It was restored unchanged. Remove it from tracking in your own release workflow and rotate previously exposed credentials; do not upload or commit `.env.local`. Source-code credentials now come exclusively from the environment.
