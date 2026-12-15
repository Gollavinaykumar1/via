# VIA acceptance matrix — 14 phases

This matrix defines release gates. A phase is PASS only when its automated test and evidence artifact exist on the candidate commit. A source file, demo screenshot, green lint, or healthy API alone is not acceptance evidence.

| Phase | Capability area | Measurable acceptance criteria | Required evidence |
|---|---|---|---|
| 1 | Core platform, persistence, authentication, containers | Fresh install starts API/DB/cache; register/verify/login; invalid credentials rejected; no default secrets; restart preserves data | CI integration run, migration log, auth tests |
| 2 | Async jobs, WebSockets, inter-agent transport | Job state transitions pending→running→completed/failed; unauthorized socket rejected; per-user job isolation; reconnect does not leak events | Multi-user API tests, socket tests, worker logs |
| 3 | Agent departments and meetings | CEO selects valid departments; each selected agent reports status; meeting history isolated by owner; failures are explicit | Deterministic mocked-agent tests |
| 4 | Generated-code verification | Syntax, dependency resolution, imports and tests run only in isolated sandbox; CPU/memory/time/network limits enforced; failed checks block publishing | Sandbox escape and resource-limit tests |
| 5 | Chat, intent routing, full-stack generation | Chat/build/analyze route correctly; frontend/backend contracts agree; generated files satisfy fixtures | Golden prompt fixtures, API contract tests |
| 6 | UI, tracing, QA, CI/CD baseline | Critical UI journeys work; trace correlates job/agents; CI test/lint/image build pass; correctness is not inferred from output size | Playwright smoke suite, CI run, trace sample |
| 7 | Frontend generation | Two independent React/Vite prompts generate; npm install/build succeeds; API base URL and routes match backend | Two reproducible generated-app artifacts |
| 8 | Automated bug fixing | Seed syntax/import/API-contract/frontend-build defects; repair loop fixes within bounded attempts; unresolved defects fail closed | Defect-injection suite and before/after diffs |
| 9 | Database provisioning | Provision disposable DB; apply migrations; CRUD and restart persistence; credentials absent from logs; cleanup succeeds | Ephemeral DB integration report |
| 10 | Multiple languages/frameworks | Python/FastAPI and one additional backend stack generate, build, run and pass the same CRUD contract | Language matrix and contract report |
| 11 | Collaboration and coordination | Dependency-aware execution; independent agents can run concurrently; retries use bounded backoff; aggregation reports partial failure | Coordination tests with injected latency/failures |
| 12 | Mobile application generation | Generate one mobile sample; static analysis/build succeeds; simulator smoke test or documented device test passes | Build artifact and smoke-test evidence |
| 13 | Voice commands | Speech-to-intent handles permission denial, noise, timeout and confirmation; external actions require explicit confirmation | Audio fixture and consent/action tests |
| 14 | Custom AI training/adaptation | Dataset validation, tenant isolation, evaluation baseline, regression suite, version pinning and rollback; no cross-tenant data leakage | Evaluation report, data lineage, rollback test |

## Release decision

- Phase statuses: NOT_STARTED, IN_PROGRESS, BLOCKED, PASS.
- No phase is PASS without its required evidence.
- Production release requires security-critical phases 1, 2, 4, 8 and 9 to PASS, plus an approved operational rollback rehearsal.
- Roadmap descriptions are not evidence of implementation. Unimplemented features remain NOT_STARTED.