# ADR: pilot console (server-rendered)

Date: 2026-12-13. Status: proposed by the lead (task S-04, written by the lead). Decisions: D-039, D-042, D-043, D-044, D-045. Gate item: C11.

## 1. Decision

The pilot console is a server-rendered, read-only web interface inside the existing FastAPI application. It uses Jinja2 templates and htmx for small partial updates. It is an in-process client of the same API every other client uses (D-045). No token ever reaches the browser. Approve and reject buttons are the first thing to slip (D-043); until then approvals stay on the CLI and API.

## 2. Dependencies (rule 3: need, version, licence)

| Item | Need | Version and licence | Source and caveat |
|---|---|---|---|
| Jinja2 | Templates with autoescaping; FastAPI's template support requires it | **3.1.6**, BSD-3-Clause | [PyPI project page](https://pypi.org/project/Jinja2/); the exact version is pinned in `uv.lock`. The console creates an environment with autoescaping enabled for every template. |
| htmx | Partial page updates without writing JavaScript | **2.0.11**, Zero-Clause BSD (0BSD) | [Official v2.0.11 release](https://github.com/bigskysoftware/htmx/releases/tag/v2.0.11) and [tagged LICENSE](https://github.com/bigskysoftware/htmx/blob/v2.0.11/LICENSE). The official release asset is vendored; its SHA-256 and SRI are recorded below. Do not use a 4.x pre-release. |
| `httpx2` | In-process API client using `ASGITransport`; no socket or browser-facing API URL | **2.17.0**, BSD-3-Clause | [PyPI project page](https://pypi.org/project/httpx2/). It is moved from the dev group to runtime dependencies because the console imports the async ASGI transport. No second HTTP client is added; the exact version is pinned in `uv.lock`. |

htmx is **vendored**: served from the application's own static files, never from a CDN.

**Verified for S-08a:** the official v2.0.11 release asset `htmx.min.js` is 52,182 bytes and has SHA-256 `d6fdc75f204e6bdefa99b69bf1e6d4ac69b8a364f77929f45c13476b4000f717`, matching the hash displayed on the official release page. The tagged LICENSE says “Zero-Clause BSD”. The file's SRI is `sha512-YdHy6FzjD4qoyI/yWGIbsKnJHe98r96np9XeYp3ovFL+0sNP/NbDrYlSLDr5a6Ndi5sRi9GgJj+suE7yLeUMNQ==`; use the `sha512-` algorithm label (not `sha384-`). Version 2.0.11 contains the `selfRequestsOnly`, `allowScriptTags`, `allowEval` and `includeIndicatorStyles` settings. `logging` is not a 2.0.11 setting and is not configured. `allowEval: false` is required by the CSP because htmx otherwise uses dynamic function construction.

## 3. How the console reaches the backend (D-045)

- Every page handler calls the API through an in-process client (ASGI transport) with the caller's bearer token. The console therefore runs the same authentication, role checks and error handling as any client, and tests exercise the real contract.
- Error mapping: 401 sends the user to login; 403 shows a plain "not permitted" page; 404 and 422 show their message; 5xx shows a generic page with the request id and nothing else.
- Each page shows the "as of" time of its data (D-046).

## 4. Sign-in and session

- **Flow:** OIDC authorization code with PKCE (S256), `state` and `nonce`, a fixed registered redirect URI. The callback validates the ID token with the same verification code as S-02 and exchanges the code on the server.
- **Session:** a random session id in a cookie; the access token stays **server-side**. Pilot choice: an in-memory session store in the one application process (a restart signs everyone out; a second worker would break it, so the pilot runs one). A database-backed store with the token encrypted at rest comes in H1.
- **Cookie:** `HttpOnly`; `SameSite=Lax` (Strict would break the return from the identity provider); `Secure` when served over TLS; name `__Host-` prefixed where `Secure` applies. The pilot runs on loopback over plain HTTP, so `Secure` is relaxed **only** when the environment is local development, through one explicit setting, and a deployment behind TLS must set it. That is a known pilot limit, recorded in known limitations.
- **Lifetime:** the session ends when the access token expires (no refresh in the pilot); an absolute limit applies too. Logout destroys the server-side session and calls the provider's end-session endpoint if one is configured.
- **Why not a signed cookie holding the token:** the token would then sit in the browser. Rejected.

## 5. Browser security

- **Content-Security-Policy** on every console response: `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'`. No inline script or style; all CSS lives in files.
- **htmx settings** (through its configuration meta tag): `includeIndicatorStyles: false`, `allowEval: false`, `allowScriptTags: false`, `selfRequestsOnly: true`. These settings are present in pinned 2.0.11; no inline script or style is allowed.
- **Escaping:** Jinja autoescape on for every template. **`|safe`, `Markup` and disabled autoescape are forbidden for any value that comes from data.** A test scans the templates for them.
- **Other headers:** `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` and `Cache-Control: no-store` on every console response, including static assets, route errors and framework-generated unhandled 500 responses. The wrapper sits outside Starlette's `ServerErrorMiddleware`; ordinary user middleware alone does not cover that fallback response.
- **CSRF:** every non-GET request (logout now; approve and reject later) needs a per-session token sent in a header, and the server checks `Origin` or `Sec-Fetch-Site`.
- **Approval screen (later):** shows the exact payload and dry-run result, and binds the approval to the payload hash (R-18).

## 6. Structure

```
services/api/app/console/
  router.py        pages and partials
  client.py        in-process API client
  session.py       server-side sessions, cookie handling
  security.py      console-only headers + outer FastAPI stack wrapper
  csrf.py          per-session CSRF interface and checks
  errors.py        fixed, escaped console error responses
  templates.py     autoescaped Jinja environment
  templates/       base, nav, pages, partials
  static/          htmx.min.js (vendored) + checksum file + licence file, tokens.css, app.css
```

- Design tokens are CSS variables (background, surface, border, text, muted text, primary, accent, success, warning, danger, radius, shadow, spacing and type scales), taken from `docs/design/web-theme.md`.
- Accessibility: a status is never shown by colour alone (icon and label too); text at a readable size; contrast to WCAG AA; keyboard focus visible; every table has headers.

## 7. Screens for Sprint 1 (read-only)

Navigation shows an item only if its horizon has shipped and the role may use it.

**Login:** a redirect to the identity provider, then the findings list. No form of our own.

**Findings list**
```
+--------------------------------------------------------------+
| Cortex  [Findings] [Proposals] [Runs]          user · role   |
+--------------------------------------------------------------+
| Findings            as of 2026-12-17 09:30 (run #14)         |
| Severity [All v]  Type [All v]  Subject [________] [Apply]   |
| ------------------------------------------------------------ |
| ! Critical  milestone_slip   MS-2041  +24 d (limit 21)   >   |
| ▲ Warning   commitment_slip  PO-1007  +9 d (limit 7)     >   |
| ▲ Warning   missing_commit.  PO-1011  due in 12 d        >   |
| i Info      data_quality     3 unmatched records          >   |
+--------------------------------------------------------------+
```

**Finding detail**
```
< Findings
! Critical · milestone_slip · MS-2041
Measured: +24 days   Threshold: 21 days   Policy snapshot: 7f3a…
As of: 2026-12-17 09:30    Generator: findings-engine 1
Evidence
  Plan version 1 → 2026-03-01
  Plan version 4 → 2026-03-25
  (each row links to the stored version)
```

**Proposals list**
```
Proposals (read-only)
Status [All v]
  Pending   Update PO flag        PO-1007   proposed 17 Dec    >
  Pending   Expedite letter       PO-1011   proposed 17 Dec    >
  Approved  Update PO flag        PO-1002   approved by pm 16 Dec  >
```

**Proposal detail**
```
< Proposals
Update PO flag · PO-1007 · Pending · expires 20 Dec
Why: finding commitment_slip (+9 d)   Alias used: none
Payload (exact):            Payload hash: 9c1e…
  { ...as stored... }
Dry-run result:
  would change: flag = "expedite"
Approval: procurement manager (use the CLI or API in the pilot)
```

**Error and empty states:** not signed in (redirect), not permitted, no findings yet ("run `findings run`"), data older than the schedule interval (a visible stale banner).

## 8. Tests the console must pass (gate item S10)

- Every console response carries the exact CSP and the other headers; no inline script or style appears in any rendered page.
- Hostile strings (`<script>`, `"><img onerror>`, template syntax, very long text) in supplier names, finding subjects and evidence are shown as text.
- A scan of the templates finds no `|safe`, `Markup` or disabled autoescape.
- A page without a session redirects to login; a user without the role gets 403 and no data.
- The session cookie has `HttpOnly` and `SameSite`; no token appears in any response body, header (other than the cookie id) or log line.
- A POST without the CSRF token, or with a foreign origin, is refused.
- The console shows the same data as the API for the same caller (same contract).

## 9. Open questions

1. **Resolved in S-08a:** the project lock installs FastAPI 0.165.0 and `httpx2` 2.17.0. The in-process client uses `httpx2`'s async-only `ASGITransport`; move that existing package from the dev group to runtime dependencies. Jinja2 support also requires the runtime `jinja2` package.
2. Session store: in-memory for the pilot (**recommended**) or database-backed now (adds a table and encryption; not in the 5-day sprint).
3. `Secure` cookies on loopback: relax in development only (**recommended**); a TLS terminator is required before any shared deployment.
4. Token refresh: none in the pilot (**recommended**); re-login through single sign-on.
