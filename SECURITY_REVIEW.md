# FESTORA security and correction notes

This review covers the supplied project source and the corrections made in this revision.

## Corrections in this revision
- Repaired the malformed `/admin` route and its indentation/decorator order.
- Added an administrator-only **Manage admins** page and route. Existing admins can create additional admins; the page intentionally does not expose admin deletion, preventing accidental removal of the final admin.
- Kept public student registration hard-coded to `role="student"`.
- Login lookup is case-insensitive within the selected role, so capitalization differences do not cause avoidable login failures. Student and admin login remain separate.
- New usernames are normalized to lowercase and checked case-insensitively against existing accounts.
- Admin and student route guards explicitly require their corresponding role.
- Enabled Flask-Login strong session protection and secure cookie flags for production/Render.
- Replaced the example SECRET_KEY with a placeholder. The real `.env` file is excluded from the clean distribution.
- Preserved the uploaded local database separately from the GitHub-ready source package; do not commit it.

## Existing local database observation
The uploaded `instance/festora.db` contains one administrator and one student. The admin account's stored password hash matches the previously discussed password `FestoraAdmin2026!`. Keep this database locally if you want to retain those accounts. Do not upload it to GitHub.

## Security limitations still requiring attention before a public production launch
- Add persistent login rate limiting / account lockout before exposing login endpoints publicly.
- Use PostgreSQL for a multi-user Render deployment; SQLite is suitable for local development but not ideal for concurrent production writes.
- Payment is simulated only; do not accept real payments without a payment provider and signed server-side verification.
- Test event capacity and inventory concurrency under simultaneous bookings.
- Review and pin third-party QR scanner assets locally or with verified integrity metadata.
- Use HTTPS, private environment variables, backups, and a data-retention policy for real student information.

This is a source-level correction and static syntax review, not a penetration test or a guarantee of zero defects.
