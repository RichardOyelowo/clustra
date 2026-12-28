# Changelog

All notable changes to Clustra are documented here.

## [1.2.2] - 2026-12-28

### Added

- `activities.model_name` (migration `3f1c2b9d8a47`): the name or title of the record at the time of the event. Every create, update and delete of an organization, team, project, task, label or milestone stores it, so the feed reads "deleted project weather" instead of "deleted : projects", and still does after the record is gone. Returned as `model_name` on the activity endpoints.
- `tests/test_activity.py`: two tests for the stored name, one after a delete.

### Fixed

- Sidebar showed every signed-in user as "Member". It now shows the user's organization role.
- Sidebar counts showed 0 for lists the page had not loaded. A count now appears only when the page knows it.
- Activity rows on the organization page and the activity page repeated the user's name under the sentence.

## [1.2.1] - 2026-12-28

### Changed

- Teams, projects, tasks, milestones, labels and settings pages flattened to match the organisation page: ruled sections instead of boxes, table headers as a rule, figures in the display face, icon tiles removed.
- Names, titles and descriptions render with a capital first letter. The API lowercases every string it stores (`app/utils/normalization.py`); the old `text-transform: capitalize` on `body` had hidden that, and removing it in 1.2.0 exposed lowercase text everywhere. Slugs, emails and ids are untouched.
- Phone widths: the top bar wraps instead of squeezing the filters to nothing, and the organisation header stacks its figures under the title.
- README screenshots retaken from a running instance.

### Fixed

- The organisation page never filled its subtitle; it now shows the description under the title.

## [1.2.0] - 2026-12-28

### Changed

- Frontend restyled on a paper and ink palette with Newsreader headings, Schibsted Grotesk text and JetBrains Mono for slugs and timestamps. Light by default, dark through `prefers-color-scheme`. Every colour is a custom property in `frontend/static/css/styles.css`; the page stylesheets no longer carry raw colour values.
- Gradients, glows, drop shadows, blur and hover lifts removed. The organisation dashboard's cards are now ruled sections, the team and member counts are figures on a rule, and the activity feed uses a coloured dot instead of an icon box.
- Sidebar: flat, amber bar on the active item, outline avatar and brand mark.
- Login, signup and reset pages: no boxed form, serif title with the amber rule, 44px fields and buttons.
- Copy fixes the old `text-transform: capitalize` body rule had been masking: "Log out", "Send reset link", "Return to sign in", "Sign up". The reset page title no longer says "Sign In".
- README screenshots retaken.

### Added

- Security headers on every response: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `Strict-Transport-Security` when the request or the proxy says HTTPS.
- `tests/test_headers.py`.

### Fixed

- `body { text-transform: capitalize }` capitalised every word on every page, including slugs, emails and descriptions. Removed.

## [1.1.0] - 2026-12-28

### Fixed

- The Docker image did not include the frontend directory, and `main.py` mounts `frontend/static` at import time, so the container failed on startup. The image now copies `frontend/`.
- `requirements.txt` asked for `sqlalchemy` without the `asyncio` extra. SQLAlchemy 2.1 no longer installs greenlet by default and the async engine needs it, so a fresh install could not start. The extra is now explicit.
- `docker-compose.yml` was an empty file. It now starts Postgres 16 with a volume and a health check, and the app waits on it.

### Added

- CI. The workflow directory had been excluded by `.gitignore`, so GitHub never had one. The job applies the migrations to an empty Postgres 16, runs the 63 tests, and builds the image.

### Changed

- README: CI badge, current test count, compose instructions, no em dashes.

## [1.0.0] - 2026-07-28

First tagged release. Multi-tenant project management API and frontend, complete backend, functional frontend, connected end to end.

### Core platform

- Organization, team, and project hierarchy with strict tenant isolation enforced at the query level, not just at the route
- Role based access control across two layers, organization roles (Owner, Admin, Member) and team roles (Lead, Contributor, Viewer), with role sets centralized in `app/utils/permissions.py`
- Full CRUD across organizations, teams, projects, tasks, labels, and milestones
- Activity logging on every create, update, and delete across all resource types, written atomically with the operation it logs
- Cascade deletes through the full hierarchy, with `created_by` and `assignee_id` set to null on user deletion rather than cascading data loss
- Member candidate endpoints at both the org and team level, so adding someone means picking from a real list instead of pasting a UUID

### Auth and the refresh token flow

- Auth handled through gatevault, access tokens short lived at 15 minutes, refresh tokens long lived at 7 days
- Refresh tokens moved to an httpOnly cookie scoped to `/auth`, no longer reachable by any JavaScript on the page
- Access tokens moved to an in-memory variable on the frontend, dropped entirely from localStorage
- `/auth/refresh` added, rotates both tokens on every call through gatevault's `OAuthHandler.async_refresh()`
- `/auth/logout` added, clears the refresh cookie server side
- `validate_user` now checks the token's `type` claim, a refresh token can no longer be used at a protected route
- `get_user_by_id` wired into `OAuthHandler` so a refresh call rejects a deleted or deactivated account instead of trusting a stale signature
- `api.js` centralizes the retry-on-401 logic, one failed request triggers one refresh and one retry, every page module just calls `await requireAuth()` and stays unaware tokens exist at all
- Fixed a real bug in gatevault where two tokens minted for the same user in the same second came out byte identical, since JWT signing is deterministic and nothing in the payload varied at that resolution. Fixed with a random `jti` claim on every token
- Fixed the login enumeration gap, missing account and wrong password used to return different status codes, both now collapse to a generic 401
- Fixed a `MissingGreenlet` crash on team creation, caused by a leftover debug query touching an expired attribute between `commit()` and `refresh()`
- Fixed the `username` field mismatch on login and signup forms, both were sending the email under the wrong form key
- Fixed `type="module"` missing from script tags that needed `import` and top level `await`

### Known gaps, deferred to v2

- Refresh token reuse detection. Rotation happens on every call, but nothing tracks token history, so a stolen refresh token replayed before the legitimate user's next refresh is not currently detectable
- Task assignee picker UI, the field and display exist, the picker for setting it does not
- Activity feed descriptions, action and model type are shown, a human readable description of the specific change is not
