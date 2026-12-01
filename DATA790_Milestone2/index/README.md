# Search index artifact

`chunks.jsonl`, `vectors.npz` and `manifest.json` are written here by `python -m app.ingest build` (run by the "Build index" GitHub Actions workflow). If they are missing or do not match the corpus, the service builds the index in memory at startup.
