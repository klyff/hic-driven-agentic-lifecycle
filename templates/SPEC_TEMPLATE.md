# Technical Specification: [SPEC-<MAIN_ISSUE_ID>-<SLUG>] <Title>

- **Main Issue Link**: #[MAIN_ISSUE_ID]
- **Sub-Issue Links**: #[SUB_ISSUE_IDS]
- **Branch**: `<branch-name>`
- **Plan File**: `.claude/plans/PLAN-<MAIN_ISSUE_ID>-<SLUG>.md`
- **Priority**: `P0` | `P1` | `P2` | `P3`
- **Severity Tag**: `severity:sev-1` | `severity:sev-2` | `severity:sev-3` | `severity:sev-4`
- **Component Tags**: `component:backend`, `component:frontend`, `component:database`, etc.

---

## 1. Problem Statement & Target State

### Current System Deficit
Provide a detailed explanation of the current gap, failure mode, vulnerability, or missing capability.

### Target Operational State
Specify the exact, verifiable system behavior once this implementation is complete.

---

## 2. Priority & Severity Rationalization

- **Priority Level (`P0`-`P3`)**: Justify why this task is scheduled at this tier. *(Example: Scheduled as P0 because it refactors the core token registry required to unblock the Sev-1 multi-repo access fix).*
- **Severity Level (`sev-1`-`sev-4`)**: State the operational, data, or security risk tier.

---

## 3. Architectural Component Footprint

List all layers, services, controllers, entities, and frontend views touched:

```
├── backend/src/main/java/com/.../
│   ├── controller/<NewOrModifiedController>.java
│   ├── service/<NewOrModifiedService>.java
│   └── entity/<ModifiedEntity>.java
├── backend/src/main/resources/db/migration/
│   └── V<next>__<migration_description>.sql
└── frontend/src/
    ├── components/<NewComponent>.tsx
    └── pages/<TargetPage>.tsx
```

---

## 4. Security & Conformity Boundaries

These constraints are non-negotiable and must be covered by the atomic tests of section 6 (database constraints only when section 6 declares the database as the core):

1. **Remote Allowlist**:
   - Only remotes named in this Spec are valid.
2. **Identity Boundary**:
   - User context comes from the authenticated identity claim (`sub`) and a verified email. No spoofed user injection.
3. **Credential Isolation**:
   - Tokens and credential URLs never leak to logs, client responses, or stored payloads.
4. **Forbidden Paths**:
   - Paths this Spec marks forbidden are not created or edited.
5. **Migration Governance**:
   - This Spec declares the next migration version.
   - Reserve that version in `WORKLOG.md`.
   - Never reuse a reserved version.
6. **Interface Policy**:
   - Functional UI components. When the stack is React, zero class components.
   - Use the project's design-system tokens. Do not invent a second visual language.

---

## 5. Interface & Data Contracts

### 5.1 API / DTO Specifications
```json
{
  "requestEndpoint": "POST /api/v1/...",
  "requestBody": {
    "field": "string"
  },
  "responseStatus": 200,
  "responseBody": {
    "status": "SUCCESS",
    "data": {}
  }
}
```

### 5.2 JSONB Schema-on-Read Structure (if applicable)
```json
{
  "sectionType": "TECH_STACK",
  "version": 1,
  "payload": {
    "detectedLanguages": ["Java", "TypeScript"],
    "confidenceScore": 0.98
  }
}
```

---

## 6. Test Surface Contract (HIC Law)

The tests of this Spec follow `law/TEST_MANIFEST.md`. They are declared here and mirrored in the transient `TEST_SURFACE.md` (never versioned). Only classes this Spec creates or changes directly (first degree) appear; every test is atomic, isolated and unnested.

- **Database is the core of this Spec (Art. 4.2)?** `No` | `Yes, declared in the Plan` (without a Plan declaration, no database, H2, SQLite, Testcontainers, migration replay or SQL appears in tests; a rule that expects a table or column asks the provider service and is tested against that service's in-memory contract)
- **External chain needed (Art. 5)?** `No` | `Yes: <N> actors (max 3), touches <Class.Method>` (a chain that does not touch this Spec's implementation is neither written nor run)
- **Runner timeout per unit**: `500 ms` (pure in-memory units)

| Class | Method | # | Test | Expected Failure Mode (Red) | Target Pass Criteria (Green) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ApprovedRepoHostValidator` | `validate(host)` | 1 | `shouldRejectUntrustedDomain` | Method undefined / does not throw | Throws `SecurityException` |
| `ReportService` | `processScan(scan)` | 1 | `shouldAssembleReportWithJsonbPayload` | Method undefined / asserts false | Returns assembled report |
| `ReportService` | `processScan(scan)` | 2 | `shouldDelegateSchemaCheckToProviderService` | Not delegated | Calls provider service contract in memory |
| `ReportDetail` | `render(props)` | 1 | `shouldRenderTelemetryCard` | Component fails to mount | Renders card with populated telemetry |

### Broken Legacy Tests Audit (Art. 3.3)
For every pre-existing test this Spec breaks, record `REMOVED` (long, inflated or obsolete), `RESTRICTED` (valid core, rewritten narrow and direct) or `FIX` (aligned with this contract, the implementation is fixed):

- `<LegacyTest>`: `REMOVED` | `RESTRICTED` | `FIX`: `<reason>`

---

## 7. Rollback & Contingency Plan

1. If schema migrations fail on local staging: run `docker compose down -v && docker compose up -d` to verify fresh replay (operational rollback, not a Spec test).
2. If feature flag or rollback is required: specify fallback configuration key and fallback behavioral branch.
