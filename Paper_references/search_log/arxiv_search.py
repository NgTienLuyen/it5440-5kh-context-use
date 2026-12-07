"""Reproducible literature-search log on the arXiv API (added after the 07/12/2026 review).

For each query: total number of hits, and which arXiv papers of our reference list appear among the
top-100 results by relevance (a recall check of the search strategy against the references we use).
Run: python arxiv_search.py   ->  search_log.json, search_log.md
"""
import json, os, re, time, urllib.parse, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OURS = {  # arXiv papers cited in the paper, id -> short label
    '2307.03172': 'Lost in the Middle', '2505.13353': 'Storek (Sense and Sensitivity)', '2406.15981': 'Serial position',
    '2406.16008': 'Found in the Middle', '2310.01427': 'Attention sorting', '2401.03065': 'CRUXEval',
    '2410.14684': 'RepoGraph', '2510.00446': 'LongCodeZip', '2603.28119': 'Jia (compressing code context)',
    '2504.13676': 'Trace Gadgets', '2310.06770': 'SWE-bench', '2310.11248': 'CrossCodeEval', '2406.06025': 'RepoQA',
    '2411.06037': 'Sufficient Context', '2408.08067': 'RAGChecker', '2511.04703': 'Construct validity (Bean)',
    '2406.11612': 'Long Code Arena', '2407.01489': 'Agentless', '2506.09038': 'AbstentionBench',
    '2207.05221': 'Kadavath', '2405.14782': 'Biderman', '2411.00640': 'Miller (error bars)', '2610.30016': 'Code Comprehensor',
    '2605.11006': 'Execution-verified benchmark',
    '2302.00093': 'GSM-IC (distracted)', '2402.14848': 'Same Task More Tokens', '2404.06654': 'RULER', '2502.05167': 'NoLiMa',
    '2503.04359': 'LongCodeU', '2310.03025': 'Retrieval meets long context', '2407.16833': 'Self-Route (RAG or LC)',
    '2406.14497': 'CodeRAG-Bench', '2407.18418': 'Wen (abstention survey)', '2310.11324': 'Sclar (prompt formatting)',
    '2308.02828': 'Ouyang (non-determinism)', '2404.16811': 'FILM (fully utilize)', '2303.12570': 'RepoCoder',
    '2306.03091': 'RepoBench', '2409.12186': 'Qwen2.5-Coder', '2608.21107': 'Lin (SE and security survey)', '2312.15223': 'Zhang (LLM4SE survey)',
}
QUERIES = [
    ('Q1 position and length on code', '(abs:"long context" OR abs:"lost in the middle" OR abs:"position bias") AND (abs:code OR abs:"program comprehension")'),
    ('Q2 sufficient context, utilization', '(abs:"sufficient context" OR abs:"context utilization") AND (abs:RAG OR abs:retrieval)'),
    ('Q3 repository-level context construction', 'abs:"repository-level" AND (abs:context OR abs:retrieval) AND abs:code'),
    ('Q4 context compression for code', '(abs:compress OR abs:compression OR abs:pruning) AND abs:context AND abs:code AND abs:LLM'),
    ('Q5 abstention under missing information', '(abs:abstention OR abs:abstain OR abs:unanswerable) AND abs:"language model"'),
    ('Q6 distractors, irrelevant context', '(abs:distractor OR abs:"irrelevant context") AND abs:"language model"'),
    ('Q7 execution-based code reasoning benchmarks', '(abs:"code reasoning" OR abs:"execution prediction") AND abs:benchmark'),
    ('Q8 measurement validity of LLM evaluation', '(abs:"construct validity" OR abs:reproducibility OR abs:"error bars") AND abs:"language model" AND (abs:evaluation OR abs:benchmark)'),
]


def fetch(q, n):
    url = 'http://export.arxiv.org/api/query?' + urllib.parse.urlencode(
        {'search_query': q, 'start': 0, 'max_results': n, 'sortBy': 'relevance'})
    x = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'it5440-search-log/1.0'}), timeout=90).read().decode()
    total = int(re.search(r'<opensearch:totalResults[^>]*>(\d+)<', x)[1])
    ids = [re.sub(r'v\d+$', '', i.split('/abs/')[-1]) for i in re.findall(r'<id>(http[^<]+/abs/[^<]+)</id>', x)]
    return total, ids


log = {'date': date.today().isoformat(), 'source': 'arXiv API (export.arxiv.org/api/query), sortBy=relevance, top 100', 'queries': []}
for name, q in QUERIES:
    total, ids = fetch(q, 100)
    found = sorted({OURS[i] for i in ids if i in OURS})
    log['queries'].append({'name': name, 'query': q, 'total_hits': total, 'top100_ours': found})
    time.sleep(3.5)  # arXiv API etiquette
json.dump(log, open(os.path.join(HERE, 'search_log.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)
md = [f"# Literature search log ({log['date']})", '', f"Source: {log['source']}.", '',
      '| Query | Search string | Hits | Our references in top 100 |', '|---|---|---|---|']
for e in log['queries']:
    md.append(f"| {e['name']} | `{e['query']}` | {e['total_hits']} | {', '.join(e['top100_ours']) or '—'} |")
open(os.path.join(HERE, 'search_log.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('\n'.join(md))
