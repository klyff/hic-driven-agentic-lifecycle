# HIC LAW MANIFEST — Spec-Driven Isolated Test Surface

**Version:** 1.0.0  
**Paradigm:** HIC (High Impact Contributor, High Individual Contributor) / Spec-Driven Agentic Lifecycle  
**Scope:** Repository-agnostic (Backend, Frontend, CLI, or Monorepo)

---

## 1. Purpose

In Spec-Driven workflows, monolithic suites, database coupling, in-runner E2E tests, and tests coupled to builds are the primary time and context bottlenecks. This manifest defines:
1. The **One-Shot Rollout Protocol** to update repository governance;
2. The **Law Chapter** (Articles 1–9) governing test surface, authoring, and execution;
3. The **Operational Contracts** (`TEST_SURFACE.md`, `/tmp` logs, `test-result-glue.py`, `chain-runner.py`, and Summary Agent triage);
4. **Optional Accelerators** for sub-second feedback.

---

## 2. One-Shot Rollout Protocol

Apply these rules in a single pass. Never leave legacy test rules alongside this Law.

1. **Audit Governance:** Locate all governance, agent instruction, and CI/build files (`GOVERNANCE.md`, `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, Spec/Plan templates, build scripts).
2. **Remove Legacy Rules:** Delete all prior sections governing test authoring, monolithic suite runs, in-runner E2E/integration suites, and database-backed feature tests.
3. **Prune the Project Graph (Boot-Only):** Keep at most minimal boot/startup smoke checks in the permanent project tree. Remove all feature-behavior tests from the permanent graph.
4. **Protect Transience:** Add `TEST_SURFACE.md` and `summary-input.json` to `.gitignore` in every repository.
5. **Insert the Law Chapter:** Add Section 3 below verbatim into repository governance with absolute precedence.
6. **Provision External Tooling:** Ensure `tools/test-result-glue.py` and `tools/chain-runner.py` are available and executable.
7. **Verify Acceptance Gate:**
   - [ ] Prior test authoring/execution rules removed.
   - [ ] Law Chapter (Articles 1–9) inserted into governance.
   - [ ] Zero feature-behavior tests in the permanent project graph.
   - [ ] `TEST_SURFACE.md` listed in `.gitignore`.
   - [ ] Backend and Frontend builds run standalone with all tests off.
   - [ ] `test-result-glue.py` and `/tmp` binary log contract operational.

---

## 3. The Law Chapter (Insert Into Repository Governance)

```markdown
# CHAPTER X — LAW OF TEST SURFACE, AUTHORING, AND EXECUTION (SPEC-DRIVEN)

This chapter has force of **LAW** over all agents, subagents, automation scripts, CI/CD pipelines, and reviewers in this repository. It overrides any conflicting governance rule, legacy plan, or agent instruction.

---

## Art. 1 — Project Graph (Boot-Only Rule)
1. The permanent project tree/graph may retain at most minimal boot/startup smoke checks verifying only that each component starts without wiring failure.
2. Keeping or adding feature-behavior, business-logic, UI-flow, or response-contract tests in the permanent project graph is **strictly forbidden**.
3. Any existing feature test found in the permanent graph must be detached or removed.

---

## Art. 2 — Transient `TEST_SURFACE.md`
1. Every repository (Backend and Frontend) maintains a strictly **transient** `TEST_SURFACE.md` at the repo root, listed in `.gitignore`.
2. Lifecycle is bound to a single Spec:
   - Created or overwritten when Spec validation starts;
   - Deleted upon **Closure** of the Spec;
   - Never committed or accumulated across Specs.
3. `TEST_SURFACE.md` maps modified/created units explicitly:
   `Class -> Method -> Numbered, Ordered List of Tests (1, 2, 3...)`.
4. Nested or interdependent tests are **forbidden**:
   - No nested blocks (`@Nested` in JUnit, nested `describe` in JS/TS, chained fixture classes in Python);
   - Every test must be unitary, atomic, and executable in isolation without shared mutable state.

---

## Art. 3 — Surgical Scope and Legacy Test Audit
1. Write and run tests **exclusively** on classes that directly touch code created or modified by the Spec (first-degree scope), restricted to what the implementation does and nothing else.
2. Expanding the test surface transitively or "just in case" is forbidden.
3. If an existing test breaks after a new implementation, do not assume the new code is wrong. Audit the broken test:
   - **Discard:** remove tests with bloated context, historical coupling, or obsolete behavior;
   - **Restrict:** rewrite valid core assertions narrowly around current behavior;
   - **Fix:** queue implementation fixes only when the broken test strictly matches the Spec contract.

---

## Art. 4 — Database Prohibition and Encapsulation
1. **Do not test databases.** Real databases, embedded databases (H2, SQLite), Testcontainers, migration replays, and SQL queries are forbidden in Spec tests.
2. **Sole Exception:** when the Spec Plan explicitly declares the database layer (migration, query, or persistence engine) as the core of the implementation.
3. Whenever code expects a table or column to exist:
   - Encapsulate that query or expectation inside the **provider service** responsible for creating/owning that schema;
   - Test Spec logic solely against the provider service's in-memory contract.

---

## Art. 5 — Prohibition of In-Runner E2E and External Unitary Chaining
1. Avoid E2E test classes and direct integration tests inside language runners (Maven, pure Python runners, React/Node — including full app contexts such as `@SpringBootTest`, coupled `MockMvc`, Playwright, or Cypress in unit/Spec runs).
2. When cross-endpoint validation is required, use a dedicated **external tool (Shell or Python)** executed **outside** Maven, pure Python runners, and React/Node:
   - Execute each endpoint unitarily;
   - Pass the output of step `N` as the expected input of step `N+1` (**chaining**);
   - Emit the final chain outcome.
3. **Load Limit (Max 3 Actors Rule):**
   - A chain may contain **at most 3 actors**;
   - Chaining multiple queues sequentially to simulate a long E2E flow is forbidden.
4. **Mandatory Relevance Gate (Pre-Authoring & Pre-Execution):**
   - Before writing or running any chained test, validate that it is worth running and **directly touches the Spec implementation**;
   - If it does not touch the implementation, **do not write it and do not run it**.

---

## Art. 6 — Standalone Build and Parallel Execution
1. Backend and Frontend **Builds** must always run **standalone** with all tests disabled.
2. Tests run in a **separate action** triggered only after the standalone build passes.
3. Run `TEST_SURFACE.md` units in **parallel**, allocating up to **one isolated thread/worker per atomic unit test**.
4. **Immediate Failure Isolation & Simple Counters:**
   - Isolate every failure the instant it occurs;
   - Never wait for batch aggregation before reporting or releasing a worker;
   - Track progress with simple counters only (`total`, `success`, `fail`).
5. Enforce a short per-unit timeout (`500 ms` default for pure in-memory units) to kill hidden I/O, network, or sleep leaks immediately.

---

## Art. 7 — Common Temp Directory, `test-result-glue.py`, and Summary Agent
1. All test workers write individual logs to a **common temporary directory** per run (`/tmp/spec-test-run-<run_id>/`), cleaned before dispatch.
2. **Strict Binary Log Contract:**
   - Deterministic filename: `<Class>__<Method>__<Order>.log`;
   - Only two outcomes are allowed:
     - `Success` (or `Success (cached)`)
     - `Fail` followed on the next line by `Reason: <single-line objective technical cause for Fix>` (no long stack traces).
3. After counters complete, the **Summary Agent** must invoke **`test-result-glue.py`** to:
   - Read all logs in the temp directory;
   - Cross-check against `TEST_SURFACE.md` (missing log = `Fail` with `Reason: Missing log file`);
   - Deduplicate failures by identical `Reason:` with exact counts;
   - Deliver the consolidated report.
4. From the glued report alone, the **Summary Agent** emits an **Action List** with exactly three categories:
   - **Fix:** in-scope `Fail` entries paired with their `Reason:`;
   - **Closure:** approved when 100% of the surface reports `Success`, triggering deletion of `TEST_SURFACE.md` and the temp log directory;
   - **New Issue:** out-of-scope failures, tech debt, or invalid legacy tests for later tracking.

---

## Art. 8 — Enforcement and Blocking Criteria
1. No Spec may reach **Closure** without:
   - Passing standalone build (Backend and/or Frontend);
   - Glued report from `test-result-glue.py` triaged by the Summary Agent;
   - Zero feature tests in the permanent project graph;
   - `TEST_SURFACE.md` removed from the workspace.
2. Unauthorized database tests, in-runner E2E classes, or chains exceeding 3 actors violate this Law and block acceptance.

---

## Art. 9 — Repeal and Effective Date
1. All prior test authoring and execution rules in this repository are **repealed**.
2. This Law takes effect immediately upon insertion into governance.
```

---

## 4. Operational Contracts

### 4.1 `TEST_SURFACE.md` Template

```markdown
# TEST_SURFACE (Transient)

- **Spec / Run ID:** `SPEC-2026-001`
- **Log Dir:** `/tmp/spec-test-run-SPEC-2026-001`
- **Build Gate:** `PASSED`
- **Database is the core of this Spec (Art. 4)?** `No`
- **External Chain Needed?** `No` (or `Yes - 2 actors - touches implementation: <Class.Method>`)

## Surface Map (Class -> Method -> Order of Tests)

### `OrderValidationService` (`sha256:9a1f...`)
- `validateDiscount(order, coupon)`
  1. `shouldRejectExpiredCoupon`
  2. `shouldApplyPercentageCap`
  3. `shouldDelegateSchemaCheckToProviderService`

## Broken Legacy Tests Audit
- `LegacyFullCheckoutIT` - **Action:** `REMOVED` - **Reason:** bloated context, DB coupling, obsolete flow.
```

### 4.2 Per-Test Binary Log (`/tmp/spec-test-run-<run_id>/<Class>__<Method>__<Order>.log`)

```text
Success
```
or
```text
Fail
Reason: Expected discount cap 20.00 but got 25.00 in OrderValidationService.validateDiscount
```

### 4.3 `tools/test-result-glue.py`
- Inputs: `--surface TEST_SURFACE.md --log-dir /tmp/spec-test-run-<run_id> [--format markdown|json] [--out summary-input.json]`
- Cross-checks every surface item, marks missing logs as `Fail`, deduplicates identical `Reason:` strings with counts, outputs `total`, `success`, `cached`, `fail`, and `recommended_next_phase` (`Closure` | `Fix`).

### 4.4 `tools/chain-runner.py` (External Unitary Chaining, Max 3 Actors)
- Runs outside Maven, pure Python runners, and React/Node.
- **Gate 1:** Blocks unless `touches_implementation: true` and `implementation_target` is set.
- **Gate 2:** Blocks if `len(actors) > 3`.
- Pipes Actor `N` stdout to Actor `N+1` stdin (`HIC_PREV_OUTPUT`) and writes `ExternalChain__<name>__1.log`.

### 4.5 Summary Agent Action List

```markdown
# Summary Action List — <run_id>
- **Counters:** Total: 12 | Success: 10 | Fail: 2

## 1. Fix
- [ ] `OrderValidationService.validateDiscount` (#2 `shouldApplyPercentageCap`) — **Reason:** Expected discount cap 20.00 but got 25.00

## 2. Closure
- **Status:** `BLOCKED` (Set `READY TO CLOSE` when Fail = 0; delete `TEST_SURFACE.md` and temp logs)

## 3. New Issue
- [ ] Clean up orphaned reference detected in `LegacyBillingCheckTest` (out of Spec scope).
```

---

## 5. High-Leverage Accelerators

1. **Deterministic Surface Extraction (`git diff` + AST):** generate `TEST_SURFACE.md` pairs in milliseconds without LLM repo scans.
2. **Pre-Warmed Worker Pool:** keep workers warm after standalone build to eliminate per-test runtime cold starts.
3. **Latency Circuit Breaker (`500 ms`):** kill slow unit tests immediately as suspected I/O leaks.
4. **Method Hash Fingerprinting:** skip unchanged methods in `Fix` loops (`Success (cached)`).
5. **Static Contract Enforcement:** rely on strict compiler/type-checker passes in the standalone build to catch interface drift between production code and in-memory fakes.
