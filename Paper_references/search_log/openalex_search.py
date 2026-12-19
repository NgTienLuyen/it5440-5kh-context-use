"""Second search source after the second review (15/12/2026): the same eight queries on OpenAlex.

OpenAlex indexes journals and proceedings (ACM, IEEE, ACL Anthology, Springer, ...) as well as arXiv, so it
covers the sources the arXiv-only log missed.  (Semantic Scholar was tried first and refused with HTTP 429.)
For each query: total number of hits and the top 100 by relevance on title and abstract.
Then: de-duplication across queries, which works are already in our reference list (DOI or title match),
and a screening sheet for the team (sang_loc_openalex.csv) with the decision columns left blank.

Run: python openalex_search.py  ->  openalex_log.json, openalex_log.md, sang_loc_openalex.csv
"""
import csv, json, os, re, time, urllib.parse, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'it5440-search-log/1.0'}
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
OURS = json.load(open(os.path.join(HERE, 'our_references.json'), encoding='utf8'))
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()
OUR_DOI = {v['doi'].lower(): k for k, v in OURS.items() if v.get('doi')}
OUR_TITLE = {norm(v['title']): k for k, v in OURS.items()}


def ours(w):
    doi = (w.get('doi') or '').lower().replace('https://doi.org/', '')
    if doi in OUR_DOI:
        return OUR_DOI[doi]
    t = norm(w.get('title'))
    for ot, k in OUR_TITLE.items():
        if t and (t == ot or (len(ot) > 25 and (t.startswith(ot) or ot.startswith(t)))):
            return k
    return None


def fetch(q):
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode({
        'filter': f'title_and_abstract.search:{q}', 'sort': 'relevance_score:desc', 'per-page': 100,
        'select': 'id,doi,title,publication_year,type,primary_location,relevance_score'})
    x = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
    return x['meta']['count'], x['results']


log = {'date': date.today().isoformat(), 'source': 'OpenAlex API (api.openalex.org/works), title_and_abstract.search, sort=relevance, top 100',
       'queries': []}
works = {}
for name, q in QUERIES:
    total, res = fetch(q)
    found = sorted({ours(w) for w in res} - {None})
    log['queries'].append({'name': name, 'query': q, 'total_hits': total, 'top100': len(res), 'top100_ours': found})
    for w in res:
        key = (w.get('doi') or '').lower() or norm(w.get('title'))
        e = works.setdefault(key, dict(w=w, queries=[]))
        e['queries'].append(name.split()[0])
    time.sleep(1.5)

identified = sum(q['top100'] for q in log['queries'])
in_list = [e for e in works.values() if ours(e['w'])]
log['flow'] = {'identified_top100_total': identified, 'unique_after_dedup': len(works), 'already_in_reference_list': len(in_list),
               'to_screen': len(works) - len(in_list)}
json.dump(log, open(os.path.join(HERE, 'openalex_log.json'), 'w', encoding='utf8'), indent=1, ensure_ascii=False)

with open(os.path.join(HERE, 'sang_loc_openalex.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    wr = csv.writer(f)
    wr.writerow(['openalex_id', 'doi', 'title', 'year', 'type', 'venue', 'queries', 'da_co_trong_danh_muc',
                 'quyet_dinh_ten_tom_tat (giu/loai)', 'ly_do_loai (E1-E5)', 'quyet_dinh_toan_van (giu/loai)', 'nguoi_sang_loc'])
    for e in sorted(works.values(), key=lambda e: (-len(e['queries']), -(e['w'].get('relevance_score') or 0))):
        w = e['w']
        src = ((w.get('primary_location') or {}).get('source') or {}).get('display_name', '')
        wr.writerow([w['id'].split('/')[-1], w.get('doi') or '', w.get('title') or '', w.get('publication_year') or '', w.get('type') or '', src,
                     ' '.join(sorted(set(e['queries']))), ours(w) or '', '', '', '', ''])

md = [f"# Literature search log, second source ({log['date']})", '', f"Source: {log['source']}.", '',
      '| Query | Search string | Hits | Our references in top 100 |', '|---|---|---|---|']
for e in log['queries']:
    md.append(f"| {e['name']} | `{e['query']}` | {e['total_hits']} | {', '.join(e['top100_ours']) or '—'} |")
fl = log['flow']
md += ['', '## Flow (before screening)', '',
       f"- Identified (top 100 of each of 8 queries): {fl['identified_top100_total']}",
       f"- Unique after de-duplication (DOI or title): {fl['unique_after_dedup']}",
       f"- Already in our reference list: {fl['already_in_reference_list']}",
       f"- To screen on title and abstract: {fl['to_screen']} (sheet `sang_loc_openalex.csv`; decisions by the team)"]
open(os.path.join(HERE, 'openalex_log.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('\n'.join(md))
