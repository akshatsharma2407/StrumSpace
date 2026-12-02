# Authentication and Authorization — Domain Rules

**Project:** StrumSpace
**Phase:** 3 — Authentication and Authorization
**Task:** 3.1 — Authentication Domain Rules and Requirements
**Status:** Approved

---

## 1. Objective

Implement a secure, production-oriented authentication and authorization system within the existing StrumSpace backend.

The authentication module must support account registration, login, persistent sessions, email verification, password management, role-based authorization and secure integration with the existing enquiry module.

Authentication will be implemented within the existing modular monolith architecture without introducing a separate authentication microservice.

---

## 2. Authentication Strategy

- Use email and password-based authentication.
- Use JWT-based access tokens.
- Use secure random refresh tokens.
- Use Argon2id for password hashing.
- Store authentication credentials in HttpOnly cookies.
- Support refresh token rotation, revocation and reuse detection.
- Support multiple independent login sessions.
- Implement role-based access control (RBAC).
- Implement login and signup rate limiting.
- Implement link-based email verification and password recovery.

---

## 3. User Registration

### 3.1 Registration Fields

| Field            | Requirement                            |
| ---------------- | -------------------------------------- |
| Full name        | Required, 2–100 characters             |
| Email            | Required, valid email format           |
| Password         | Required, must satisfy password policy |
| Confirm password | Frontend validation only               |

Phone number, age, guitar experience and other enquiry-related information are not required during registration.

### 3.2 Registration Rules

- Every account must have a unique email address.
- Email addresses are case-insensitive.
- Email addresses must be normalized consistently during registration and login.
- Duplicate email registration is not permitted.
- Every publicly registered account receives the USER role.
- Users cannot assign their own roles during registration.
- Passwords must be hashed before persistence.
- Successful registration automatically authenticates the user.
- A verification email must be initiated after successful registration.
- Newly registered users cannot access enquiry functionality until their email address is verified.

---

## 4. Password Policy

The password policy follows the principles recommended by NIST for password-based authentication without multi-factor authentication.

| Rule                            | Requirement            |
| ------------------------------- | ---------------------- |
| Minimum length                  | 15 characters          |
| Maximum length                  | 128 characters         |
| Uppercase characters            | Allowed, not mandatory |
| Lowercase characters            | Allowed, not mandatory |
| Numbers                         | Allowed, not mandatory |
| Special characters              | Allowed, not mandatory |
| Spaces                          | Allowed                |
| Common or compromised passwords | Rejected               |
| Password hashing                | Argon2id               |

### Additional Rules

- Do not silently trim or truncate passwords.
- Do not store plaintext passwords.
- Do not expose passwords or password hashes through API responses or application logs.
- Do not require periodic password changes.
- Do not enforce mandatory character-composition rules.
- Password history management is outside the current scope.

---

## 5. Login

- Users and internal team members use the same login mechanism.
- Login requires an email address and password.
- Email addresses must be normalized before account lookup.
- The supplied password must be verified against the stored password hash.
- Inactive accounts cannot authenticate.
- Successful login creates an authenticated session.
- Each successful login generates an access token and a refresh token.
- Unverified users may authenticate but cannot access protected enquiry functionality.
- Invalid credentials must produce a generic authentication error without revealing whether an account exists.

---

## 6. Access Token

| Property        | Decision                            |
| --------------- | ----------------------------------- |
| Format          | JWT                                 |
| Validity        | 15 minutes                          |
| Purpose         | Authenticate protected API requests |
| Signing secret  | Environment-based configuration     |
| Browser storage | HttpOnly cookie                     |

### Rules

- Access tokens must be cryptographically signed.
- Access tokens must contain the required identity and expiration claims.
- Expired, malformed, tampered or otherwise invalid tokens must be rejected.
- Access tokens cannot be used as refresh tokens.
- Account identity must be derived from validated authentication credentials.
- Current account status and permissions must be verified against the database.
- Application timestamps follow IST conventions, while JWT time claims use standard Unix timestamps.

Access tokens are short-lived and may remain valid until their expiration following ordinary logout unless additional server-side revocation checks are applied.

---

## 7. Refresh Token and Session Management

| Property         | Decision                              |
| ---------------- | ------------------------------------- |
| Format           | Cryptographically secure random token |
| Session validity | Fixed 7 days                          |
| Database storage | Token hash                            |
| Browser storage  | Persistent HttpOnly cookie            |
| Rotation         | Enabled                               |
| Revocation       | Enabled                               |
| Reuse detection  | Enabled                               |

### 7.1 Token Refresh

- A valid refresh token allows the user to obtain a new access token without entering credentials again.
- Every successful refresh generates a new access token and a replacement refresh token.
- The previously used refresh token must be invalidated.
- Rotation must preserve the original seven-day session expiration.
- Refreshing a session must not indefinitely extend its lifetime.
- Expired, revoked and invalid refresh tokens must be rejected.
- Refresh token rotation must be atomic.

### 7.2 Refresh Token Reuse

If a previously rotated refresh token is presented again:

- Reject the refresh request.
- Revoke the associated refresh session.
- Require the affected session to authenticate again.
- Preserve other independent login sessions.

Concurrent refresh requests must be handled consistently with the approved rotation and reuse policy.

The frontend should coordinate refresh requests to avoid unnecessary simultaneous token refresh operations.

### 7.3 Multiple Sessions

- A user may authenticate from multiple browsers or devices simultaneously.
- Each login creates an independent refresh session.
- Each session maintains its own expiration and revocation state.
- No maximum device or session limit is imposed at this stage.
- Revoking one session must not automatically revoke unrelated sessions.

### 7.4 Session Persistence

Users may remain authenticated across:

- Browser restarts.
- Website reloads.
- Device restarts.
- Access token expiration.

Persistent authentication is available only while the browser retains valid authentication credentials and the associated refresh session remains active.

---

## 8. Logout

- Logout applies only to the current browser session.
- The associated refresh session must be revoked.
- Authentication cookies must be cleared.
- Revoked refresh tokens cannot generate new access tokens.
- Other active sessions belonging to the same account must remain unaffected.
- A user-facing logout-all-devices feature is outside the current scope.

Password changes and password resets are exceptions to the current-session-only logout policy and require revocation of all existing sessions.

---

## 9. Rate Limiting

Rate limiting must protect authentication endpoints against brute-force attacks, credential abuse and automated account creation.

### 9.1 Approved Limits

| Endpoint | Limit                            | Tracking Identifier |
| -------- | -------------------------------- | ------------------- |
| Login    | 5 failed attempts per 15 minutes | Normalized email    |
| Login    | 20 attempts per 15 minutes       | Client IP address   |
| Signup   | 5 requests per hour              | Client IP address   |

Both login rate limits must operate simultaneously.

### 9.2 Rate-Limiting Rules

- Reject requests exceeding the configured limits.
- Return HTTP 429 Too Many Requests.
- Include the Retry-After response header.
- Reset the account-specific failed-login counter after successful authentication.
- Do not reset the IP-based request counter after successful authentication.
- Do not permanently lock accounts.
- Rate-limiting thresholds must be configurable.
- Rate-limiting state must remain consistent across application restarts and multiple application workers.
- Client IP addresses must be determined securely when operating behind a trusted reverse proxy.
- Do not blindly trust client-supplied forwarding headers.

### 9.3 Refresh Endpoint

Dedicated refresh endpoint rate limiting is deferred.

Refresh token validation, rotation, expiration, revocation and reuse detection remain mandatory.

The technical implementation and storage mechanism for rate limiting will be finalized during subsequent design tasks.

---

## 10. Email Verification

Email ownership verification is mandatory before accessing enquiry functionality.

### 10.1 Verification Policy

| Property             | Decision                              |
| -------------------- | ------------------------------------- |
| Verification method  | Email verification link               |
| Token format         | Cryptographically secure random token |
| Token validity       | 24 hours                              |
| Database storage     | Token hash                            |
| Token usage          | Single-use                            |
| Resend functionality | Supported                             |
| Resend cooldown      | 60 seconds                            |
| Resend limit         | 5 requests per hour per account       |

### 10.2 Verification Workflow

1. The user registers successfully.
2. The account is created in an unverified state.
3. The user is automatically authenticated.
4. A verification token is generated.
5. A verification link is sent to the registered email address.
6. The user opens the link and confirms verification.
7. The backend validates the token.
8. The account is marked as verified.
9. The verification token is invalidated.
10. The user becomes eligible to access enquiry functionality.

### 10.3 Verification Rules

- Invalid, expired and previously consumed verification tokens must be rejected.
- Verification tokens cannot be used for authentication or password recovery.
- Verification links must use a trusted application URL.
- Requesting another verification email invalidates the previously issued verification token.
- Resend requests must respect the approved cooldown and rate limit.
- Unverified users may log in, log out, refresh their sessions and request verification emails.
- Unverified users cannot access enquiry functionality.
- Email verification must not assign or modify account roles.

The email delivery provider will be selected during implementation.

---

## 11. Password Management

### 11.1 Forgot Password

- Users may request password recovery using their registered email address.
- The backend generates a secure password reset token.
- A password reset link is sent to the registered email address.
- Responses must not reveal whether the supplied email address belongs to an existing account.
- Password recovery requests must be protected against excessive email requests.

### 11.2 Reset Password

| Property        | Decision                              |
| --------------- | ------------------------------------- |
| Recovery method | Email-based reset link                |
| Token format    | Cryptographically secure random token |
| Token validity  | 15 minutes                            |
| Token storage   | Hashed                                |
| Token usage     | Single-use                            |

Rules:

- The reset token must be valid, unexpired and unused.
- The new password must satisfy the approved password policy.
- The new password must be hashed using Argon2id.
- The reset token must be invalidated after successful use.
- All existing refresh sessions belonging to the account must be revoked.
- Previously issued password reset tokens must be invalidated.
- The user must authenticate again using the new password.
- Previously issued access tokens must no longer authorize protected requests after a successful password reset.

### 11.3 Change Password

- The user must be authenticated.
- The current password must be supplied and verified.
- The new password must satisfy the approved password policy.
- The updated password must be hashed before persistence.
- All existing refresh sessions must be revoked.
- Previously issued access tokens must no longer authorize protected requests.
- The user must authenticate again using the new password.

Password updates and associated session invalidation must be handled atomically.

---

## 12. Role-Based Access Control

The application supports two roles.

### 12.1 USER

Represents a regular registered user or prospective student.

Every account created through public registration receives this role.

### 12.2 ADMIN

Represents an authorized internal team member responsible for managing enquiries and accessing the internal dashboard.

### 12.3 Permission Matrix

| Operation                        | USER       | ADMIN      |
| -------------------------------- | ---------- | ---------- |
| Submit enquiry                   | Allowed    | Allowed    |
| View own enquiries               | Allowed    | Allowed    |
| Update own non-closed enquiries  | Allowed    | Allowed    |
| Update closed enquiries          | Restricted | Allowed    |
| View all enquiries               | Restricted | Allowed    |
| Search and filter all enquiries  | Restricted | Allowed    |
| Update other users' enquiries    | Restricted | Allowed    |
| Change enquiry status            | Restricted | Allowed    |
| Access internal enquiry fields   | Restricted | Allowed    |
| Manage follow-ups                | Restricted | Allowed    |
| Access internal dashboard        | Restricted | Allowed    |
| Assign account roles through API | Restricted | Restricted |

Email verification and active-account requirements apply to protected enquiry operations.

### 12.4 Admin Provisioning

- Internal team members use the standard registration and login mechanisms.
- ADMIN privileges are assigned manually through an authorized database administration operation.
- No public admin registration endpoint is permitted.
- Role assignment must never be controlled by client-supplied signup data.
- Administrative permissions must be verified against the current database role.
- Frontend visibility and navigation restrictions are not substitutes for backend authorization.

---

## 13. Enquiry Module Integration

The existing enquiry module must be integrated with authenticated user accounts.

### 13.1 Enquiry Ownership

- Every newly created enquiry must belong to an authenticated user.
- Enquiry ownership is determined by the authenticated user's ID.
- The backend assigns the user ID from the authenticated identity.
- Client-supplied user IDs must not be trusted for ownership assignment.
- Regular users can retrieve only their own enquiries.
- Regular users can update only their own eligible enquiries.
- Internal team members may access and manage all enquiries.

### 13.2 Repeated Enquiries

- Multiple enquiries associated with the same phone number remain permitted.
- Multiple enquiries associated with the same user account remain permitted.
- Phone numbers must not be used as proof of account identity or enquiry ownership.
- Repeated-enquiry detection must respect account ownership for regular users.
- Admins may retrieve matching enquiries across accounts.
- Existing enquiry business rules remain applicable.

### 13.3 Existing Records

There are currently no existing enquiry records requiring migration to authenticated user accounts.

The new ownership relationship can therefore be introduced without a legacy record-mapping process.

The absence of existing records must be verified before applying the migration.

---

## 14. Security Requirements

### 14.1 Browser Authentication

- Authentication cookies must use the HttpOnly attribute.
- Production authentication cookies must use the Secure attribute.
- Appropriate SameSite cookie settings must be configured.
- Cookie-based authentication must include CSRF protection.
- Authentication tokens must not be stored in browser local storage.
- Authentication cookies must have appropriate expiration and scope settings.

### 14.2 Transport Security

- HTTPS is mandatory for hosted environments handling real authentication credentials.
- Local development may use HTTP with explicitly configured development-only cookie settings.
- Development security exceptions must not carry over into production.

### 14.3 Secret Management

- JWT signing secrets, database credentials and email service credentials must be supplied through secure environment-based configuration.
- Secrets must not be hardcoded in application source code.
- Local environment files containing secrets must be excluded from version control.
- Production secrets must be configured through the hosting environment.
- Sensitive credentials must not appear in application logs or API responses.
- Development, testing and production environments must use independent secret values.

### 14.4 Authorization

- Every protected request must be authenticated by the backend.
- Account status, role and ownership must be enforced independently of frontend behavior.
- Inactive accounts must not access protected resources.
- Password changes and resets must invalidate existing authentication credentials.
- Users must not gain elevated privileges through manipulated request bodies, URLs, headers or tokens.

### 14.5 Authentication Events

Important authentication events should be recorded through the application's logging mechanism, including:

- Successful and failed login attempts.
- Rate-limit violations.
- Email verification events.
- Password changes and resets.
- Refresh token reuse detection.
- Session revocation.

Passwords, raw authentication tokens and signing secrets must never be included in logs.

---

## 15. Error Handling

Authentication and authorization failures must follow the existing standardized application error structure.

| Scenario                                  | HTTP Status              |
| ----------------------------------------- | ------------------------ |
| Duplicate registration email              | 409 Conflict             |
| Invalid login credentials                 | 401 Unauthorized         |
| Missing authentication credentials        | 401 Unauthorized         |
| Invalid or expired access token           | 401 Unauthorized         |
| Invalid, expired or revoked refresh token | 401 Unauthorized         |
| Inactive account                          | 401 Unauthorized         |
| Unverified account accessing enquiries    | 403 Forbidden            |
| Insufficient role permissions             | 403 Forbidden            |
| Accessing another user's enquiry          | 404 Not Found            |
| Missing enquiry                           | 404 Not Found            |
| Invalid request data                      | 422 Unprocessable Entity |
| Rate limit exceeded                       | 429 Too Many Requests    |

Detailed error codes, response schemas and verification/reset token error responses will be finalized in the API contract.

Error responses must not expose stack traces, SQL errors, authentication secrets or sensitive implementation details.

---

## 16. Out of Scope

The following features are deferred:

- Google and other third-party authentication providers.
- Phone OTP authentication.
- Passwordless authentication.
- Multi-factor authentication.
- Advanced role and permission management.
- Public admin registration.
- Admin account management endpoints.
- Account deletion functionality.
- User-facing session management dashboard.
- Logout-all-devices functionality.
- Dedicated refresh endpoint rate limiting.
- Password history and periodic password expiration.
- Trial class booking and subsequent business modules.

---

## 17. Implementation Constraints

- Continue using the existing FastAPI modular monolith.
- Continue using MySQL 8.4 LTS.
- Continue using asynchronous SQLAlchemy.
- Manage schema changes through Alembic.
- Use Pydantic for configuration and schema validation.
- Manage dependencies through uv.
- Follow existing API versioning and standardized error conventions.
- Preserve development and test database isolation.
- Follow the approved IST convention for application timestamps.
- Maintain explicit and consistent transaction boundaries.
- Avoid unnecessary infrastructure, dependencies and abstractions.

Technical implementation choices not finalized in this document will be addressed during the corresponding database design, API contract and implementation tasks.

---
