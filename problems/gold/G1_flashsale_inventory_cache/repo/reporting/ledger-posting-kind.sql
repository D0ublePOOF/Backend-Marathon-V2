SELECT kind, count(*) AS postings, min(sequence) AS first_sequence, max(sequence) AS last_sequence
FROM posting_ledger WHERE sku = ? GROUP BY kind ORDER BY first_sequence;
