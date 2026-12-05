# TEST_SURFACE (Transient)

- **Spec / Run ID:** `<RUN_ID>`
- **Log Dir:** `/tmp/spec-test-run-<RUN_ID>`
- **Build Gate:** `PENDING` (set to `PASSED` only after the Backend / Frontend Standalone build is green)
- **Database is the core of this Spec (Art. 4)?** `No` (or `Yes - declared in PLAN-<MAIN_ISSUE_ID>-<SLUG>.md`)
- **External Chain Needed?** `No` (or `Yes - <N> actors (max 3) - touches implementation: <Class.Method>`)

> Transient file (HIC Law, Art. 2): lives for one Spec, is overwritten at the start of the Spec's validation, is deleted at Closure, and is listed in `.gitignore`. Never commit it.
> Only classes the Spec creates or changes directly. Every test is atomic and isolated: no `@Nested`, no nested `describe`, no chained fixtures.

## Surface Map (Class -> Method -> Order of Tests)

### `<ClassName>` (`sha256:<method-hash-optional>`)
- `<methodName(args)>`
  1. `<shouldDoTheFirstThing>`
  2. `<shouldDoTheSecondThing>`

## Broken Legacy Tests Audit
- `<LegacyTestName>` - **Action:** `REMOVED` | `RESTRICTED` | `FIX` - **Reason:** `<long context, DB dependency, tests behavior that no longer exists, ...>`
