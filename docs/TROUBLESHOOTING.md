# Troubleshooting

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](TROUBLESHOOTING.vi.md)

Start with the HTTP status and job state, not a new POST. Keep tokens, prompts and reference audio private. See the [API contract](API.md) for limits and [deployment](DEPLOYMENT.md), sections 6 and 11, for operator commands.

| Symptom | Likely cause | Safe action |
| --- | --- | --- |
| HTTP 401 | Missing or invalid Bearer token | Check the gateway URL and your own raw token in the secret store; do not print it. |
| HTTP 429 | Pre-auth limit, temporary peer lockout, job/poll quota or estimated budget | Read `Retry-After`; reduce polling or wait. Only a confirmed gateway job-rate rejection supports bounded retry with the original key. Reconcile ambiguous admission first. |
| HTTP 403 on reference cloning | Feature disabled or client unauthorized by operator policy | Review operator permissions and actual speaker consent; never bypass the policy. |
| HTTP 422 | Invalid input or model options, including missing required reference consent declaration | Correct the request according to the model schema; independently establish speaker consent. |
| HTTP 409 | Idempotency key conflicts with a different payload, or audio is not ready | Inspect the existing job using its original identity; poll if not ready. Do not replace the key to evade a conflict. |
| HTTP 404 | Job missing, expired or belongs to another client | Check the original client and job ID and retention window. No cross-client access is permitted. |
| HTTP 503 | Model disabled or dependency unavailable | Check the catalog and operator configuration, PostgreSQL/Redis and runtime logs; do not bypass fail-closed checks. For Higgs verify the immutable image and usage rights. |
| Job remains `queued` | Dispatcher or database unavailable, or model slot occupied | Inspect CPU scheduler, PostgreSQL and unresolved jobs. Allow the scheduler to wake queued work. |
| Stale `running` / `indeterminate` | Missing heartbeat or uncertain GPU outcome | Inspect the worker and database; a stale GET warning is not proof of termination. Never automatically retry; follow [operations](OPERATIONS.md) before reconciliation. |
| Missing or invalid WAV | Job not completed, retention, access, encryption or invalid PCM | Check job ownership/status, retention, encryption configuration and logs. Preserve the original request identity. |
| Checkpoint or dependency lock mismatch | Corrupt data or unexpected revision | Verify checkpoint integrity, XZ artifact and original SHA-256. Never change hashes to accept corruption. |

If a job ID is known, use GET rather than resubmission. A notebook polling timeout does not change the server state. A prior indeterminate job reserves the model slot even if the GPU container has stopped; a healthy scheduler can therefore leave new jobs queued. Inspect the original job, worker call and container evidence before reconciliation. The MOSS worker logs bounded allowlisted upstream HTTP status/type/code/parameter values, never raw response bodies, prompts or credentials; unknown values remain unknown. This does not establish the cause of a previous HTTP error. Admission policy can reject a replay even when the original job exists; retention also limits deduplication. See [security](SECURITY.md) for the trust and recovery boundaries.
