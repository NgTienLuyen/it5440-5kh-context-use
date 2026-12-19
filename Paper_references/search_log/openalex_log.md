# Literature search log, second source (2026-12-17)

Source: OpenAlex API (api.openalex.org/works), title_and_abstract.search, sort=relevance, top 100.

| Query | Search string | Hits | Our references in top 100 |
|---|---|---|---|
| Q1 position and length on code | `("long context" OR "lost in the middle" OR "position bias") AND (code OR "program comprehension")` | 1474 | bogomolov2024lca, li2025longcodeu, liu2024repoqa, modarressi2025nolima, shi2025longcodezip, storek2026 |
| Q2 sufficient context, utilization | `("sufficient context" OR "context utilization") AND (RAG OR retrieval)` | 118 | hsieh2024found, joren2025sufficient |
| Q3 repository-level context construction | `"repository-level" AND (context OR retrieval) AND code` | 396 | liu2024repobench, ouyang2025repograph, wang2025coderagbench, zhang2023repocoder |
| Q4 context compression for code | `(compress OR compression OR pruning) AND context AND code AND LLM` | 645 | jia2026compressing, shi2025longcodezip |
| Q5 abstention under missing information | `(abstention OR abstain OR unanswerable) AND "language model"` | 1753 | kirichenko2025abstentionbench, wen2025abstention |
| Q6 distractors, irrelevant context | `(distractor OR "irrelevant context") AND "language model"` | 1316 | hsieh2024ruler, shi2023distracted |
| Q7 execution-based code reasoning benchmarks | `("code reasoning" OR "execution prediction") AND benchmark` | 154 | gu2024cruxeval |
| Q8 measurement validity of LLM evaluation | `("construct validity" OR reproducibility OR "error bars") AND "language model" AND (evaluation OR benchmark)` | 11133 | bean2025construct |

## Flow (before screening)

- Identified (top 100 of each of 8 queries): 800
- Unique after de-duplication (DOI or title): 786
- Already in our reference list: 20
- To screen on title and abstract: 766 (sheet `sang_loc_openalex.csv`; decisions by the team)
