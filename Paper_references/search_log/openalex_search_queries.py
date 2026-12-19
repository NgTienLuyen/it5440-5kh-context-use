"""The 8 queries of openalex_search.py (copied verbatim, 18/12/2026)."""
QUERIES = [  # same concepts as arxiv_search.py; OpenAlex boolean syntax on title and abstract
    ('Q1 position and length on code', '("long context" OR "lost in the middle" OR "position bias") AND (code OR "program comprehension")'),
    ('Q2 sufficient context, utilization', '("sufficient context" OR "context utilization") AND (RAG OR retrieval)'),
    ('Q3 repository-level context construction', '"repository-level" AND (context OR retrieval) AND code'),
    ('Q4 context compression for code', '(compress OR compression OR pruning) AND context AND code AND LLM'),
    ('Q5 abstention under missing information', '(abstention OR abstain OR unanswerable) AND "language model"'),
    ('Q6 distractors, irrelevant context', '(distractor OR "irrelevant context") AND "language model"'),
    ('Q7 execution-based code reasoning benchmarks', '("code reasoning" OR "execution prediction") AND benchmark'),
    ('Q8 measurement validity of LLM evaluation', '("construct validity" OR reproducibility OR "error bars") AND "language model" AND (evaluation OR benchmark)'),
]
