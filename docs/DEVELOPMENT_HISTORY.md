# Engineering design overview

> 🌐 Language / Ngôn ngữ: **English** | [Tiếng Việt](DEVELOPMENT_HISTORY.vi.md)

| Design choice | Reason and trade-off |
| --- | --- |
| CPU gateway and independent GPU workers | Authentication and discovery need no GPU; cold starts affect latency. |
| Durable encrypted PostgreSQL jobs | Preserves job ownership and idempotency across restarts; requires retention and backups. |
| Redis shared quotas | Coordinates client limits across replicas; protected requests depend on Redis availability. |
| Explicit reconciliation | Avoids duplicate paid GPU inference when execution is uncertain; operator intervention may be needed. |
| Model-specific schemas and runtime versions | Retains each model's controls and dependencies; configurations still require validation. |
| Notebook as a CPU API client | Compare audio without downloading weights locally; remote costs and model rights still apply. |

See [architecture](ARCHITECTURE.md) and [verification](RELEASE_EVIDENCE.md).
