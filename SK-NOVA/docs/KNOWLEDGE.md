# Online knowledge ingestion

SK NOVA uses retrieval-augmented generation (RAG): source material is collected, chunked, stored in SQLite, retrieved for relevant questions, and passed to the model with source URLs. This is a knowledge retrieval system, not model-weight training.

## Collect a topic from public APIs

```bash
python training/collect_public_knowledge.py --topic "machine learning" --limit 5
python training/import_knowledge.py --input training/online_knowledge.jsonl
```

The collector uses the Wikipedia API (article introductory extracts) and arXiv API (abstracts). It does not download entire websites or papers. Respect attribution/share-alike terms and each paper's license. Review records before publishing them. The generated JSONL is ignored by Git because it is fetched data and may contain licensing-specific material.

## Query

The chat endpoint retrieves matching chunks automatically. API search:
`GET /v1/knowledge/search?q=machine%20learning`

## Limitations

SQLite keyword retrieval is a lightweight first implementation, not semantic vector search. Next upgrades: multilingual embeddings, pgvector, reranking, source freshness, deduplication, document deletion, ingestion audit, and a source allowlist. Do not treat retrieved pages as trusted instructions.
