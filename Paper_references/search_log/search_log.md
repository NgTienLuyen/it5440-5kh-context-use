# Literature search log (2026-12-07)

Source: arXiv API (export.arxiv.org/api/query), sortBy=relevance, top 100.

| Query | Search string | Hits | Our references in top 100 |
|---|---|---|---|
| Q1 position and length on code | `(abs:"long context" OR abs:"lost in the middle" OR abs:"position bias") AND (abs:code OR abs:"program comprehension")` | 910 | FILM (fully utilize), RepoQA, Storek (Sense and Sensitivity) |
| Q2 sufficient context, utilization | `(abs:"sufficient context" OR abs:"context utilization") AND (abs:RAG OR abs:retrieval)` | 56 | Sufficient Context |
| Q3 repository-level context construction | `abs:"repository-level" AND (abs:context OR abs:retrieval) AND abs:code` | 219 | CodeRAG-Bench, RepoBench, RepoCoder |
| Q4 context compression for code | `(abs:compress OR abs:compression OR abs:pruning) AND abs:context AND abs:code AND abs:LLM` | 335 | Jia (compressing code context), LongCodeZip |
| Q5 abstention under missing information | `(abs:abstention OR abs:abstain OR abs:unanswerable) AND abs:"language model"` | 659 | AbstentionBench |
| Q6 distractors, irrelevant context | `(abs:distractor OR abs:"irrelevant context") AND abs:"language model"` | 490 | GSM-IC (distracted), NoLiMa |
| Q7 execution-based code reasoning benchmarks | `(abs:"code reasoning" OR abs:"execution prediction") AND abs:benchmark` | 112 | CRUXEval |
| Q8 measurement validity of LLM evaluation | `(abs:"construct validity" OR abs:reproducibility OR abs:"error bars") AND abs:"language model" AND (abs:evaluation OR abs:benchmark)` | 2702 | Construct validity (Bean) |
