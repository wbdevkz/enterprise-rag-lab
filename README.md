# Trace · Enterprise RAG Lab

[Java 17–21 implementation](java/) · Rank local policy passages and validate evidence before returning an answer.

[Open the interactive preview](https://wbdevkz.github.io/enterprise-rag-lab/) · [Download the standalone HTML](https://raw.githubusercontent.com/wbdevkz/enterprise-rag-lab/main/docs/index.html)

Try **Kafka replay**, open the cited passage and remove its document. Run the same question again. The preview uses three recorded Qwen3 answers for the fictional policies and browser-only text search for new questions. Files in the preview stay in the tab. The full local service supports live inference and PDF ingestion.

## Run locally

Use Python 3.12. Start in an empty working directory containing this checkout.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

Open http://127.0.0.1:8767 and select **Load banking examples**. The default SQLite profile searches passages without generating text. Stop the process before switching profiles.

For live generation on Apple Silicon, install the MLX runtime into the same environment and point it to local weights:

```sh
pip install mlx-lm==0.32.2
export MLX_MODEL=/absolute/path/to/Qwen3-8B-4bit
export HF_HUB_OFFLINE=1
python server.py
```

For PostgreSQL, set the following before starting Python. Keep the same password when reusing the database volume.

```sh
export POSTGRES_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(18))')"
docker compose up -d --wait
export RAG_DSN="postgresql://postgres:$POSTGRES_PASSWORD@127.0.0.1:55439/raglab"
python server.py
```

## Boundary decisions

```mermaid
flowchart LR
   F[PDF · MD · TXT] --> H[Content digest]
   H --> C[Page-aware chunking]
   C --> P[(pgvector or SQLite)]
   Q[Question] --> B[BM25]
   Q --> V[Trigram vector]
   P --> B
   P --> V
   V --> R[Rank fusion and lexical reranking]
   B --> R
   R --> M[Local MLX]
   M --> G[Validate source IDs]
   G --> U[Draft and original passages]
```

* Deduplication uses file bytes. Passages overlap by 80 characters within one page. Remove a file to delete its chunks and vectors from the active index.
* A 384-dimensional hashed character vector measures spelling similarity. This deliberately inexpensive baseline misses semantic paraphrases. PostgreSQL supports HNSW cosine ranking. SQLite computes exact scores. The top lexical candidates are reranked with vector rank and token coverage. Scores are not probabilities.
* Inference sees at most three passages. Unknown citation IDs suppress the draft. A valid ID does not imply entailment. Users can inspect the original text, filename, page and chunk.
* The process binds only to IPv4 loopback. One operator owns one corpus. Unencrypted documents persist locally. Use synthetic material. No authentication, tenant isolation, OCR or hostile-PDF sandbox is included. Treat the preview and documents as untrusted.
* Demo limits are 40 documents, 2 MB per file, 40 PDF pages and 160 chunks per file. Lexical scoring scans the corpus, and local generation is serialized. For a larger deployment move parsing into isolated workers, apply per-user access filters before retrieval, and benchmark dense embeddings against the lexical baseline.

## Verification

Run `python -m unittest -v` against SQLite. Set TEST_DSN only for a disposable database to exercise PostgreSQL. Rebuild the static preview with `python showcase.py`. Install `npm install --ignore-scripts --no-save jsdom@24` and run `node test_ui.cjs`. With a live MLX server and only the three sample documents, use `node test_ui.cjs --live`.

Independent portfolio project built with Codex. All examples are fictional.
