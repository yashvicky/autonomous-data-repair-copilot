# DR-041: V0.1 account and data-isolation design

**Status: DECIDED — implementation pending.** On 2026-12-07 the owner delegated
technical, stack and architecture decisions to the agent. For DR-041 the agent
selected the individual-account design and managed Supabase Auth with PostgreSQL.
This is not deployment authorization, permission to spend, or a claim that the
prototype can handle customer data. The original gameplan defers enterprise SSO.

## V0.1 scope

A person has an individual account, can access only their own datasets and
related resources, and explicitly approves their own repairs. User-owned data
must remain separated from every other user. Organization accounts, shared
workspaces, owner/reviewer/viewer roles, and enterprise SSO are deferred.
Adding multiple users and sharing later requires a separately approved design.

The current API has no login or ownership enforcement. Its random identifiers,
loopback guard and caller-supplied reviewer names do not establish identity.
The existing in-memory state is neither durable nor tenant-isolated.

## Provider and storage decision

Use **Supabase Auth and managed PostgreSQL** for individual sign-in and durable
application metadata. Keep Python/FastAPI for application logic and Polars and
DuckDB for data processing. Dataset files require separately secured object
storage; database row policies alone do not secure uploaded files.

This choice reduces initial operational overhead and integrates authentication
with Postgres RLS. No Supabase account, project, service, secret or paid resource
has been created. Verify cost, region, privacy terms, backups, email delivery and
usage limits before provisioning. Do not send customer data during development.

For V0.1, the authenticated user is the owner of each resource. Store the
server-verified user identifier alongside uploads, analysis results, review
snapshots, decisions, audits and exports. Authorize every read and write in the
backend and enforce ownership at the storage boundary, with Postgres RLS as defense in
depth. A caller-supplied ID, header, reviewer name or
model result never grants access. Prevent bypass via privileged service keys or
administrative database roles; test the real request path, not only policy SQL.

Use maintained authentication libraries and supported session flows. Validate
session identity server-side. Apply HTTPS, secure cookies and CSRF protections
appropriate to the final client/session design. Enforce expiry, logout and
revocation according to the chosen provider's documented behavior. Record an
approval against the authenticated user and the exact reviewed snapshot.

A production-ready upload lifecycle, protected durable audit and infrastructure
security remain separate required work under DR-042, DR-025, DR-043 and DR-045.
This proposal does not allow removing the local-only guard or using customer
data before those gates and deployment approvals are met.

## Required tests before closing DR-041

- Sign-in, logout, invalid and expired credentials; unauthenticated requests fail.
- At least two test users: each user can access their own uploads and review
  artifacts but cannot read, write, approve, audit or export the other's data,
  even with guessed identifiers or forged user headers.
- Approver identity comes from the authenticated session, not request metadata;
  changed or stale review snapshots cannot be approved.
- Identity and storage errors fail closed; ownership persists across restarts and
  is enforced for background jobs, object storage and caches when implemented.
- Tests use synthetic data; secrets and raw customer data are absent from logs.
  An independent security review is completed before customer use.

## Implementation sequence

1. Keep the local-only guard. Define an authentication adapter and verify
   provider-issued tokens server-side using supported library verification and
   configured issuer, audience, expiration and signing keys; fail closed.
2. Introduce persistent user-owned records and migrations for metadata. Use
   authenticated user IDs for ownership, deny by default and enforce RLS with
   least-privilege database roles. Never expose service credentials to clients.
3. Apply authorization to each upload, analysis, review, audit and export
   route. Bind approval to the verified user and the reviewed snapshot.
4. Test missing, invalid and expired tokens and cross-user access across every
   endpoint and real storage paths. Test persistence and restart behavior.
5. Separately finish secure object storage, durable audit, independent security
   review and deployment controls before customer use or removing the guard.

Provisioning, paid resources, production deployment, customer data and merging
remain subject to their existing authorization fences. A live integration test
requires a configured non-production provider project and credentials.

References: [Supabase Auth](https://supabase.com/docs/guides/auth),
[Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security),
[OWASP authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html),
and [OWASP multi-tenant security](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html).
