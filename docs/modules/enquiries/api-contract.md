# StrumSpace — Enquiry API Contract

**Phase:** 2 — Enquiry Management (M2)  
**Task:** 2.3 — Enquiry Schemas and API Contract  
**Status:** Implemented — Phase 2 complete  
**Base path:** `/api/v1`

This document records the implemented HTTP contract. Authentication, ownership verification, and authorization are not implemented in M2. Routes are development/testing-only and must not be exposed publicly or used with real prospective-student data until M9 security controls are in place.

## 1. Routes

Visitor-facing routes return `EnquiryVisitorResponse`, which excludes internal follow-up timestamps. Internal routes return `EnquiryInternalResponse`, which includes those timestamps. These route distinctions are response/schema boundaries only; they do **not** enforce authentication or authorization.

| Method | Path | Access intent | Purpose | Success |
|---|---|---|---|---|
| POST | `/api/v1/enquiries` | Visitor | Create an enquiry | `201` visitor response |
| GET | `/api/v1/enquiries/{enquiry_id}` | Visitor | Retrieve an enquiry | `200` visitor response |
| PATCH | `/api/v1/enquiries/{enquiry_id}` | Visitor | Partially update visitor-managed fields | `200` visitor response |
| GET | `/api/v1/enquiries` | Internal | List and search enquiries | `200` paginated internal response |
| GET | `/api/v1/internal/enquiries/{enquiry_id}` | Internal | Retrieve an enquiry including follow-up data | `200` internal response |
| PATCH | `/api/v1/internal/enquiries/{enquiry_id}` | Internal | Partially update visitor fields, status, and follow-up data | `200` internal response |
| GET | `/api/v1/internal/enquiries` | Internal | List and search enquiries | `200` paginated internal response |

The visitor retrieval and update routes currently identify records by integer ID; no ownership check is performed. Do not treat an ID or phone number as proof of ownership.

## 2. Create request

`POST /api/v1/enquiries` accepts a JSON object with:

| Field | Required | Validation / behavior |
|---|---|---|
| `full_name` | Yes | Trimmed, non-empty, maximum 100 characters. |
| `phone_number` | Yes | Indian mobile number, 10 digits optionally prefixed by `+91`; whitespace is removed and the stored form is `+91XXXXXXXXXX`. |
| `email` | No | Valid email, maximum 254 characters; blank input normalizes to `null`. |
| `age` | No | Integer from 6 through 120 inclusive; the schema enforces `age > 5` and `age <= 120`. |
| `experience_level` | No | `BEGINNER`, `INTERMEDIATE`, or `ADVANCED`. |
| `message` | No | Maximum 1,000 characters; blank input normalizes to `null`. |

The server sets `status` to `NEW` and manages identifiers and timestamps. Extra fields are rejected. Phone and email are not unique; submitting another enquiry may create another independent record with the same phone number.

## 3. Partial updates

PATCH bodies accept only explicitly supplied fields. Omitted fields are unchanged; nullable optional fields (`email`, `age`, `experience_level`, `message`, and internal follow-up datetimes) can be cleared with `null`. Required fields cannot be set to `null`. Empty update objects and unknown fields are rejected.

Visitor PATCH allows `full_name`, `phone_number`, `email`, `age`, `experience_level`, and `message`. Visitors cannot set status or follow-up timestamps. Updating a `CLOSED` enquiry through the visitor route returns `409 ENQUIRY_CLOSED`.

Internal PATCH additionally permits `status` (`NEW`, `CONTACTED`, `INTERESTED`, `NOT_INTERESTED`, or `CLOSED`), `last_contacted_at`, and `next_follow_up_at`. Internal status changes may move between any valid statuses, including reopening a closed enquiry. Supplied datetimes must include an offset and are normalized to `Asia/Kolkata`. `last_contacted_at` cannot be in the future; when both follow-up timestamps are supplied, `next_follow_up_at` must be later than `last_contacted_at`.

A successful update refreshes `updated_at`. System-managed ID and timestamps are not update fields.

## 4. List query parameters

Both list routes support the same parameters:

| Parameter | Default | Behavior |
|---|---|---|
| `status` | — | Filter by an allowed status. |
| `experience_level` | — | Filter by an allowed experience level. |
| `search` | — | Case-insensitive substring search across name, phone, and email; trimmed; maximum 254 characters. |
| `created_from`, `created_to` | — | Inclusive creation timestamp bounds. |
| `next_follow_up_from`, `next_follow_up_to` | — | Inclusive follow-up timestamp bounds; records with `NULL` follow-up do not match these bounds. |
| `sort_by` | `CREATED_AT` | One of `CREATED_AT`, `UPDATED_AT`, `NEXT_FOLLOW_UP_AT`. |
| `order` | `DESC` | `ASC` or `DESC`. |
| `limit` | `20` | Integer from 1 through 100. |
| `offset` | `0` | Non-negative integer. |

Date-time query values must include a timezone offset and are normalized to IST. A lower bound later than its upper bound is rejected. Results are ordered by the requested sort value and then ID in the same direction, giving deterministic ordering. For `NEXT_FOLLOW_UP_AT`, null values sort last in either direction. `total` is the exact count matching filters before pagination.

## 5. Response shapes

Visitor resource responses contain `id`, visitor-managed enquiry fields, `status`, `created_at`, and `updated_at`; they omit `last_contacted_at` and `next_follow_up_at`.

Internal resource responses contain the same fields plus `last_contacted_at` and `next_follow_up_at`.

List responses use:

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

API datetimes are ISO 8601 with the `+05:30` IST offset. Database `DATETIME` values are interpreted as IST by application convention.

## 6. Errors

Errors use the shared project error envelope:

```json
{
  "error": {
    "code": "ENQUIRY_NOT_FOUND",
    "message": "Enquiry not found.",
    "details": null
  }
}
```

| Condition | Status | Code / behavior |
|---|---:|---|
| Invalid request fields or query parameters | 422 | Shared validation error response. |
| Invalid or non-positive path ID | 422 | Shared validation error response. |
| Enquiry ID does not exist | 404 | `ENQUIRY_NOT_FOUND`. |
| Visitor update on closed enquiry | 409 | `ENQUIRY_CLOSED`. |
| Database integrity conflict during create/update | 409 | `ENQUIRY_CONFLICT`; underlying database detail is not returned. |
| Unexpected failure | 500 | Shared generic server error; internal details are not returned. |

## 7. Repeated enquiry lookup

The service/repository support normalized phone-number lookup, but there is no HTTP lookup route in the implemented API. Phone-number duplicates are permitted and lookup does not prevent creation. A public, ownership-verified lookup workflow remains deferred until authentication/authorization and its contract are approved.

## 8. Implementation references

- Schemas and validation: `app/modules/enquiries/schemas.py`
- Routes and response projection: `app/modules/enquiries/router.py`
- Business rules and application errors: `app/modules/enquiries/service.py`
- Persistence and list queries: `app/modules/enquiries/repository.py`
- Table and constraints: `app/modules/enquiries/models.py`
- Migration: `alembic/versions/939e14ca304e_create_enquiries_table.py`
