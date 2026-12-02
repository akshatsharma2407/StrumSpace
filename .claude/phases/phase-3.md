# Phase 3 — Authentication and Authorization

**Status:** Not Started  
**Depends on:** Phase 1 and Phase 2

## Objective

Implement JWT-based authentication and role-based authorization for StrumSpace, integrate authentication with the existing enquiry module, and prepare the backend for MVP deployment.

The previously planned Trial Class Booking and subsequent business modules are temporarily paused.

## Architectural Decisions

- Implement authentication within the existing FastAPI modular monolith.
- Use email and password-based authentication.
- Use Argon2id for password hashing.
- Use JWT access tokens with a validity of 15 minutes.
- Use secure random refresh tokens with a fixed session validity of 7 days.
- Support refresh token rotation and revocation.
- Store refresh token hashes in MySQL.
- Use secure HttpOnly cookies for browser authentication, with appropriate CSRF protection.
- Support two roles: USER and ADMIN.
- Assign USER as the default role during public registration.
- Provision ADMIN roles manually through the database.
- Continue using MySQL 8.4 LTS, async SQLAlchemy, Alembic, Pydantic and the existing testing infrastructure.
- Continue following the approved IST timezone convention for application timestamps. Use standard Unix timestamps for JWT expiration claims.
- Manage secrets through environment variables and the existing settings configuration.

## Out of Scope

- Google or third-party login.
- Phone OTP authentication.
- Two-factor authentication.
- Email verification.
- Forgot-password and password-reset functionality.
- Login and signup rate limiting.
- Advanced role and permission management.
- Admin account management endpoints.
- User-facing session management dashboard.
- Trial booking and subsequent business modules.
- Frontend implementation and hosting.

The deferred security features must be reconsidered before opening the application to unrestricted public registration.

---

## Task 3.1 — Authentication Domain Rules and Requirements

**Status:** Not Started  
**Depends on:** Phase 1 and Phase 2

Define and finalize the authentication and authorization business rules before implementation.

**Scope:**

- Define signup, login, logout and token refresh workflows.
- Finalize registration fields and validation requirements.
- Define email normalization and uniqueness rules.
- Define password requirements.
- Define access and refresh token lifetimes.
- Define refresh token rotation, revocation and session expiry behavior.
- Support independent login sessions across different browsers and devices.
- Define USER and ADMIN permissions.
- Define manual admin provisioning.
- Define enquiry ownership and access rules.
- Decide how existing enquiries without an associated user will be handled.
- Define authentication and authorization failure scenarios.

**Acceptance Criteria:**

- [ ] Authentication workflows are documented and approved.
- [ ] Token lifecycle and session behavior are clearly defined.
- [ ] USER and ADMIN permissions are documented.
- [ ] Enquiry ownership rules are approved.
- [ ] Deferred features are explicitly documented.

**Verification:** Review and approve the authentication domain rules.

---

## Task 3.2 — Database Model and ERD

**Status:** Not Started  
**Depends on:** Task 3.1

Design the database structures required for authentication.

**Scope:**

- Design the users table.
- Design the refresh_tokens table.
- Establish the relationship between users and refresh tokens.
- Introduce a user_id foreign key in the existing enquiries table.
- Define column types, nullability, defaults and constraints.
- Enforce uniqueness of normalized account emails.
- Define appropriate indexes.
- Define refresh token rotation and revocation metadata.
- Define foreign key behavior and deletion restrictions.
- Define the migration strategy for existing enquiry records.
- Update the ERD.

**Acceptance Criteria:**

- [ ] User and refresh token data models are approved.
- [ ] Email uniqueness is enforced at the database level.
- [ ] Multiple sessions per user are supported.
- [ ] Enquiry ownership is represented correctly.
- [ ] Constraints, indexes and foreign key behavior are documented.
- [ ] Existing enquiry data migration strategy is approved.

**Verification:** Review the data model and updated ERD.

---

## Task 3.3 — Pydantic Schemas and API Contract

**Status:** Not Started  
**Depends on:** Tasks 3.1 and 3.2

Define authentication request and response schemas and the API contract before implementation.

**Scope:**

- Define signup request and response schemas.
- Define login request and response schemas.
- Define current-user response schema.
- Define refresh and logout behavior.
- Define input validation and email normalization.
- Define authentication cookie behavior and CSRF protection.
- Prevent password hashes, raw refresh tokens and other sensitive internal fields from appearing in API responses.
- Define standardized authentication and authorization errors.
- Maintain existing API versioning and response conventions.

**Proposed Endpoints:**

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/auth/signup | Register a user |
| POST | /api/v1/auth/login | Authenticate a user |
| POST | /api/v1/auth/refresh | Renew access token |
| POST | /api/v1/auth/logout | Revoke current session |
| GET | /api/v1/auth/me | Retrieve current user details |

**Acceptance Criteria:**

- [ ] Request and response schemas are implemented.
- [ ] Authentication API contract is approved.
- [ ] Cookie and token delivery behavior is documented.
- [ ] Invalid inputs produce standardized validation errors.
- [ ] Sensitive fields are excluded from responses.
- [ ] Focused schema tests pass.

**Verification:** Run schema validation tests and review the API contract.

---

## Task 3.4 — SQLAlchemy Models and Alembic Migration

**Status:** Not Started  
**Depends on:** Tasks 3.2 and 3.3

Implement the approved authentication database design.

**Scope:**

- Implement the User SQLAlchemy model.
- Implement the RefreshToken SQLAlchemy model.
- Update the existing Enquiry model with user ownership.
- Implement approved relationships, constraints and indexes.
- Generate an Alembic migration.
- Review the generated migration before execution.
- Apply the migration independently to development and test databases.
- Preserve existing enquiry data according to the approved migration strategy.

**Acceptance Criteria:**

- [ ] SQLAlchemy models match the approved data model.
- [ ] Alembic migration applies successfully to both databases.
- [ ] Existing enquiry data is preserved.
- [ ] Database constraints and relationships work correctly.
- [ ] Development and test databases remain synchronized with the migration history.
- [ ] Model and migration integration tests pass.

**Verification:** Inspect the resulting database schemas, verify migration revisions and run model tests.

---

## Task 3.5 — Password Hashing and Token Utilities

**Status:** Not Started  
**Depends on:** Tasks 3.1 and 3.3

Implement reusable authentication utilities independently of HTTP and database operations.

**Scope:**

- Install required authentication dependencies using uv.
- Implement Argon2id password hashing.
- Implement password verification.
- Implement JWT access token generation and validation.
- Include appropriate claims such as subject, issued-at and expiration.
- Implement secure random refresh token generation.
- Implement refresh token hashing.
- Configure token lifetimes and signing secrets through application settings.
- Handle expired, malformed and invalid tokens safely.

**Acceptance Criteria:**

- [ ] Passwords are never stored in plaintext.
- [ ] Correct and incorrect passwords are handled appropriately.
- [ ] Valid JWT access tokens can be generated and verified.
- [ ] Expired, malformed and tampered tokens are rejected.
- [ ] Refresh tokens are generated securely and can be hashed.
- [ ] Signing secrets are not hardcoded or exposed.
- [ ] Focused utility unit tests pass.

**Verification:** Run password hashing and token utility tests.

---

## Task 3.6 — Authentication Repository and Service

**Status:** Not Started  
**Depends on:** Tasks 3.4 and 3.5

Implement authentication business logic independently of HTTP details.

**Scope:**

- Implement user repository operations.
- Implement refresh token repository operations.
- Implement user registration.
- Handle duplicate email registration safely, including concurrent registration attempts.
- Implement credential verification and login.
- Implement refresh token issuance.
- Implement refresh token rotation and revocation.
- Preserve the original seven-day session expiry during rotation.
- Handle expired, revoked and reused refresh tokens according to the approved policy.
- Implement current-session logout.
- Reject authentication for inactive accounts.
- Establish transaction boundaries consistent with the existing session lifecycle.
- Keep multi-step operations atomic.
- Translate expected failures into standardized application exceptions.

**Acceptance Criteria:**

- [ ] Users can register and authenticate successfully.
- [ ] Duplicate account emails are handled correctly.
- [ ] Public registration cannot assign ADMIN privileges.
- [ ] Invalid credentials are rejected safely.
- [ ] Refresh tokens can renew access tokens.
- [ ] Refresh token rotation is atomic.
- [ ] Revoked, expired and reused refresh tokens are handled correctly.
- [ ] Logout revokes the current refresh session.
- [ ] Independent browser sessions remain supported.
- [ ] Focused service and repository tests pass.

**Verification:** Run repository and service tests, including relevant database transaction and concurrency scenarios.

---

## Task 3.7 — Authentication Endpoints

**Status:** Not Started  
**Depends on:** Task 3.6

Expose the approved authentication workflows through FastAPI endpoints.

**Scope:**

- Implement POST /api/v1/auth/signup.
- Implement POST /api/v1/auth/login.
- Implement POST /api/v1/auth/refresh.
- Implement POST /api/v1/auth/logout.
- Implement GET /api/v1/auth/me.
- Implement authentication cookie creation and removal.
- Implement the approved CSRF protection mechanism.
- Implement a reusable current-user authentication dependency.
- Maintain standardized error responses.
- Register the authentication router.
- Update OpenAPI documentation.

**Acceptance Criteria:**

- [ ] All approved authentication endpoints are operational.
- [ ] Login issues the required authentication credentials.
- [ ] Refresh renews the access token without requiring credentials again.
- [ ] Logout revokes the refresh session and clears authentication cookies.
- [ ] Current-user endpoint returns safe account information, including role.
- [ ] Unauthenticated requests to protected endpoints return 401.
- [ ] Authentication errors do not expose sensitive implementation details.
- [ ] Endpoint integration tests pass.

**Verification:** Test authentication endpoints through Swagger where applicable and automated HTTP integration tests.

---

## Task 3.8 — Authorization and Enquiry Module Integration

**Status:** Not Started  
**Depends on:** Task 3.7

Secure the existing enquiry module using authentication, account ownership and role-based authorization.

**Scope:**

- Implement reusable role-based authorization dependencies.
- Protect existing enquiry endpoints.
- Associate newly created enquiries with the authenticated user's ID.
- Allow USER accounts to retrieve their own enquiries.
- Allow USER accounts to update their own eligible enquiries.
- Preserve the existing restriction on visitor updates to closed enquiries.
- Restrict internal fields and status updates to ADMIN accounts.
- Allow ADMIN accounts to retrieve and manage all enquiries.
- Verify administrative privileges against the current database role.
- Preserve the existing repeated-phone enquiry policy.
- Restrict repeated-enquiry results visible to regular users according to account ownership.
- Prevent users from accessing other users' enquiries through manipulated request parameters.
- Preserve existing enquiry business rules wherever compatible with authentication.

**Acceptance Criteria:**

- [ ] All enquiry endpoints require authentication.
- [ ] Newly created enquiries are associated with the authenticated user.
- [ ] Users can access and update only their own eligible enquiries.
- [ ] Users cannot modify internal fields or enquiry status.
- [ ] Admins can access and manage all enquiries.
- [ ] Regular users cannot access admin-only operations.
- [ ] Multiple enquiries using the same phone number remain permitted.
- [ ] Unauthorized and forbidden operations return appropriate errors.
- [ ] Existing enquiry tests are updated and pass.
- [ ] Ownership and authorization integration tests pass.

**Verification:** Test enquiry operations using unauthenticated, USER and ADMIN accounts.

---

## Task 3.9 — Testing, Security Verification and Phase Closure

**Status:** Not Started  
**Depends on:** Tasks 3.1–3.8

Verify the complete authentication workflow and prepare the backend for MVP integration.

**Scope:**

- Run the complete automated test suite.
- Verify signup, login, refresh and logout workflows.
- Verify access token expiration behavior.
- Verify refresh token expiration, rotation, reuse and revocation.
- Verify independent browser sessions.
- Verify duplicate email registration handling.
- Verify USER and ADMIN access restrictions.
- Verify enquiry ownership enforcement.
- Verify relevant concurrent database operations.
- Verify authentication cookies and CSRF protection.
- Verify secrets are excluded from version control and logs.
- Document environment variables required for authentication.
- Document manual admin provisioning.
- Update README, API documentation and phase status.
- Document deferred security features and deployment limitations.

**Acceptance Criteria:**

- [ ] Complete test suite passes.
- [ ] Authentication and authorization workflows are verified.
- [ ] Token lifecycle behaves according to approved rules.
- [ ] No sensitive credentials or signing secrets are exposed.
- [ ] Existing enquiry functionality remains operational.
- [ ] Authentication configuration and admin provisioning are documented.
- [ ] Development and test database migrations are synchronized.
- [ ] Deferred features and deployment requirements are documented.
- [ ] Phase 3 is reviewed and approved.

**Verification:** Run the complete test suite and perform a final authentication and authorization review.

---

## Phase 3 Definition of Done

- Users can register, log in and log out.
- Authentication persists across browser restarts for up to seven days, provided the refresh session remains valid.
- Expired access tokens can be renewed automatically.
- Refresh sessions support rotation and revocation.
- USER and ADMIN roles are enforced by the backend.
- Users can submit and manage their own enquiries.
- Internal team members can manage all enquiries.
- Existing enquiry business rules remain functional.
- All migrations and automated tests pass.
- The backend is ready for frontend integration and controlled MVP deployment.
