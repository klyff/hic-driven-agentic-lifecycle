# Plan: [PLAN-<MAIN_ISSUE_ID>-<SLUG>] <Title>

- **Main Issue**: #[MAIN_ISSUE_ID]
- **Branch**: `<branch-name>`
- **Created Date**: <YYYY-MM-DD>
- **Owner / Lead Agent**: <agent-or-engineer-name>

---

## 1. Executive Summary & Objective
Briefly describe the business need, technical problem, and desired target state.

---

## 2. Issue Topology & Decomposition

| Issue # | Type (`feature`/`bug`/`refactor`) | Priority (`P0`-`P3`) | Severity (`sev-1`-`sev-4`) | Component (`backend`/`frontend`/`database`/`tool`/`script`) | Summary Description | Assigned Agent |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| #[MAIN] | Epic / Tracking | P0 | sev-2 | Cross-cutting | Architectural Anchor | Orchestrator |
| #[SUB-1] | Core | P0 | sev-2 | `component:database` | Schema Migration | Migration Agent |
| #[SUB-2] | Feature | P1 | sev-3 | `component:backend` | Service & API Controller | Backend Agent |
| #[SUB-3] | UI | P2 | sev-4 | `component:frontend` | React Component & View | Frontend Agent |

### Test Law Declarations (HIC Law)
- **Database is the core of this Spec (Art. 4.2)?** `No` | `Yes: <migration / query / persistence engine is the implementation>` (without `Yes`, tests never touch a database)
- **External chain (Art. 5)?** `No` | `Yes: <N> actors (max 3) touching <Class.Method>`

---

## 3. Dependency Execution Sequence
Execute strictly following the dependency cascade:
`Priority` -> `Severity` -> `Core Service/Impl` -> `Tools & External` -> `API` -> `Auth` -> `Frontend`

1. **Step 1 [P0]**: Prerequisite baseline setup, database migrations, or core service refactoring.
2. **Step 2 [P1]**: Integration layer, external client endpoints, and business services.
3. **Step 3 [P2]**: User-facing API routes, auth interceptors, and DTO contracts.
4. **Step 4 [P3]**: Frontend components, design system tokens, and end-to-end polish.

---

## 4. Phase Checkpoints

- [ ] **Phase 0: Pre-Flight Git Hygiene**: Checked out `dev`, pulled rebase, created working branch.
- [ ] **Phase 1: Issue Architecture**: All GitHub Main and Sub-issues created and labeled.
- [ ] **Phase 2: Technical Spec**: `SPEC-[MAIN_ISSUE_ID]-[SLUG].md` written and committed.
- [ ] **Phase 3: Test Surface (HIC Law)**: `TEST_SURFACE.md` declared (Class -> Method -> ordered atomic tests, first degree only), tests written, confirmed failing (**Red**) on the targeted tests.
- [ ] **Phase 4: Implementation Fan-Out**: Code authored to the surface.
- [ ] **Phase 5: Build, Surface Run & Issue Closure**:
  - [ ] Standalone build green with tests off (`scripts/build_standalone.sh`), `Build Gate: PASSED` set.
  - [ ] Surface run in parallel (`scripts/run_surface.py`), logs glued (`tools/test-result-glue.py`), Summary Action List says Closure.
  - [ ] `scripts/law_gate.sh` clean (no feature tests in the permanent tree, `TEST_SURFACE.md` ignored).
  - [ ] Plan and Spec markdown attached to Main Issue #[MAIN_ISSUE_ID].
  - [ ] Sub-issues updated with test evidence and closed.
  - [ ] Main Issue #[MAIN_ISSUE_ID] closed.
  - [ ] Handover and Worklog documentation updated.
