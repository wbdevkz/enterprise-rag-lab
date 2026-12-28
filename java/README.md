# Trace · Java 17–21

Rank local policy passages and validate evidence before returning an answer.

Run `sh run.sh` here on JDK 17 or 21 for deterministic checks and sample output. [Demo.java](Demo.java) contains the domain code and assertions.

For optional inference set `LOCAL_MODEL_BIN` to an absolute path to a trusted local executable. It reads a UTF-8 prompt on stdin and returns one line on stdout. The [adapter](Model.java) limits each invocation to 30 seconds. Missing or invalid responses trigger a deterministic fallback. Only sample inputs are used. CI runs offline without weights.

Independent portfolio exercise built with Codex. The local model can suggest a choice within the evidence. A human retains responsibility for any action.

The Java CLI uses BM25 over three in-memory passages. A model response must contain the selected ID, a pipe and a verbatim sentence. This checks provenance only. Relevance still needs review. The original Python service provides the PDF, pgvector and browser workflows.
