"""Screening scope for round 1 (title and abstract), chosen by the team lead on 18/12/2026:
works not yet in our reference list that appear in >= 2 of the 8 queries, plus the top 30 of each query.

The top-30 ranks are taken by re-running the same 8 OpenAlex queries (same filter and relevance sort as
openalex_search.py, run 17/12/2026); only works already in sang_loc_openalex.csv are kept, so the scope is a
subset of the logged search. Abstracts are rebuilt from OpenAlex's abstract_inverted_index.

Output: scope_vong1.json (one entry per work: id, doi, title, year, venue, queries, top30_of, abstract)
"""
import csv, json, os, time, urllib.parse, urllib.request
from openalex_search_queries import QUERIES  # noqa: E402  (kept identical to openalex_search.py)

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'it5440-search-log/1.0'}


def get(params):
    url = 'https://api.openalex.org/works?' + urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))


def abstract(inv):
    if not inv:
        return ''
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return ' '.join(w for _, w in pos)


rows = {r['openalex_id']: r for r in csv.DictReader(open(os.path.join(HERE, 'sang_loc_openalex.csv'), encoding='utf-8-sig'))}
cand = {k: r for k, r in rows.items() if not r['da_co_trong_danh_muc']}
scope = {k: dict(top30_of=[]) for k, r in cand.items() if len(r['queries'].split()) >= 2}
sel = 'id,doi,title,publication_year,abstract_inverted_index'
absmap, drift = {}, {}
for name, q in QUERIES:
    res = get({'filter': f'title_and_abstract.search:{q}', 'sort': 'relevance_score:desc', 'per-page': 30, 'select': sel})['results']
    qid = name.split()[0]
    drift[qid] = 0
    for w in res:
        k = w['id'].split('/')[-1]
        absmap[k] = abstract(w.get('abstract_inverted_index'))
        if k not in rows:
            drift[qid] += 1          # new in the index since 17/12: not in the logged search, left out
            continue
        if k in cand:
            scope.setdefault(k, dict(top30_of=[]))['top30_of'].append(qid)
    time.sleep(1.5)
missing = [k for k in scope if k not in absmap]
for i in range(0, len(missing), 40):
    ids = '|'.join(missing[i:i + 40])
    for w in get({'filter': f'openalex:{ids}', 'per-page': 50, 'select': sel})['results']:
        absmap[w['id'].split('/')[-1]] = abstract(w.get('abstract_inverted_index'))
    time.sleep(1.5)
out = []
for k, v in scope.items():
    r = rows[k]
    out.append(dict(openalex_id=k, doi=r['doi'], title=r['title'], year=r['year'], venue=r['venue'], queries=r['queries'],
                    top30_of=' '.join(v['top30_of']), abstract=absmap.get(k, '')))
json.dump(dict(date=time.strftime('%Y-%m-%d'), rule='>=2 queries OR top 30 of any query (re-run)', n=len(out),
               not_in_logged_search_top30=drift, works=out), open(os.path.join(HERE, 'scope_vong1.json'), 'w', encoding='utf8'),
          indent=1, ensure_ascii=False)
print('scope', len(out), 'no abstract', sum(not w['abstract'] for w in out), 'top30 entries not in logged search', drift)
