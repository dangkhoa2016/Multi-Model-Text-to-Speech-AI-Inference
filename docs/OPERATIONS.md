# Operations and maintenance

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](OPERATIONS.vi.md)

## Monitor the service

- Confirm the selected Modal workspace/environment and required Secrets. Use the read-only database preflight in [deployment](DEPLOYMENT.md) to inspect migration revision and unresolved jobs before a deployment.
- Public `GET /v1/health` checks CPU liveness, not GPU readiness; `GET /v1/models` reports configured availability. The separate owner credential accesses `GET /v1/ops/metrics`. A client token reads only its own job status and WAV. See [API](API.md).
- After configuration changes, an explicitly authorized, bounded synthesis test can verify authenticated job completion and WAV integrity. Record its original key, status and checksum privately. CPU checks alone do not validate GPU speech.

## Recover jobs safely

A CPU scheduler can wake queued jobs without resubmitting GPU work. A stale running heartbeat can appear as `indeterminate` on GET without changing the database; a late result may still commit. A persisted `indeterminate` outcome holds its model slot. Neither condition proves the worker stopped.

Use the read-only `python scripts/reconcile_job.py JOB_ID CLIENT_ID` inspection in the deployment guide, section 6. Only after independently confirming the worker has stopped may an operator use the documented `--confirm-stopped` action to mark unresolved work failed and release its slot. Do not automatically retry running or uncertain work or use a fresh key to bypass it. Releasing a reserved slot can automatically allow a previously queued job to run via the periodic scheduler, with GPU cost even without a new POST. Verify queued work, termination evidence and operator authorization for this consequence before closing a job.

## Maintain data and control costs

Completed and operator-confirmed failed jobs and their audit records expire after the configured retention period (default seven days). Queued, running and uncertain jobs are retained. Backups and provider retention are separate.

Before stopping the app, rotating Secrets or rolling back, inspect unresolved work and verify recovery prerequisites. Follow [deployment](DEPLOYMENT.md), section 11. Rollback does not restore the database or undo migrations; Fernet rotation requires verified re-encryption. Stop the Modal app when service is no longer needed to stop the API and scheduled CPU functions. Database and Volume costs are independent; the estimated GPU ledger is not a provider bill or hard spend cap.

See [security](SECURITY.md) and [troubleshooting](TROUBLESHOOTING.md).
