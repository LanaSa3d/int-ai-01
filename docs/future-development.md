# Future Development Recommendations

These items are outside the accepted local prototype. They should begin only after a stakeholder
approves the deployment target and a larger bilingual evaluation dataset.

1. Expand Arabic synthetic evaluation sources and add human relevance judgments for ranked
   metrics such as Recall@5, Precision@5, and mean reciprocal rank.
2. Add production identity, network, backup, monitoring, and incident-response controls before
   connecting any real organization data.
3. Add distributed rate limiting and repeatable load tests for the selected hosting environment.
4. Evaluate OCR only if scanned documents become an approved requirement.
5. Consider hybrid retrieval or reranking only when measured retrieval errors justify the added
   complexity.
6. Add live platform APIs or workflow actions only through separately authorized, auditable tools.

The current 0.45 similarity threshold, Top K of five, and local model choices remain prototype
settings. A production decision requires a larger reviewed dataset and measured hardware targets.
