"""Compare the old index with full, FadedPage-text and Wikipedia-text searches."""
import argparse
import json
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from legacy import indexer
from compare import old_search_and
from records import read_books
from search import BookSearch

CASES = [
    ('author_doyle', 'Arthur Conan Doyle'),
    ('title_money', 'The Money Moon'),
    ('genre_scifi', 'science fiction'),
    ('storey', 'Rosika Storey'),
    ('range_wells', 'H G Wells AND (1895 OR 1896 OR 1897 OR 1898)'),
    ('sherlock', 'Sherlock Holmes'),
]


def search_source(engine, query, source, limit):
    """Use one source's text and require a document carrying that source."""
    if source not in {'fadedpage', 'wiki'}:
        raise ValueError('Source must be fadedpage or wiki')
    from org.apache.lucene.queryparser.classic import QueryParser, QueryParserBase
    from org.apache.lucene.search import BooleanQuery, BooleanClause, TermQuery
    from org.apache.lucene.index import Term

    field = 'contents' if source == 'fadedpage' else 'wiki'
    parser = QueryParser(field, engine.analyzer)
    parser.setDefaultOperator(QueryParser.Operator.AND)
    allowed = BooleanQuery.Builder()
    for value in (source, 'both'):
        allowed.add(TermQuery(Term('source', value)), BooleanClause.Occur.SHOULD)
    allowed.setMinimumNumberShouldMatch(1)
    combined = BooleanQuery.Builder()
    combined.add(QueryParserBase.parse(parser, query), BooleanClause.Occur.MUST)
    combined.add(allowed.build(), BooleanClause.Occur.FILTER)
    hits = engine.searcher.search(combined.build(), limit)
    stored = engine.searcher.storedFields()
    rows = []
    for hit in hits.scoreDocs:
        doc = stored.document(hit.doc)
        is_wiki = source == 'wiki'
        urls = json.loads(doc.get('wiki_sources') or '[]')
        rows.append({
            'id': doc.get('book_id'), 'fadedpage_id': doc.get('fadedpage_id'),
            'wiki_id': doc.get('wiki_id'), 'source': doc.get('source'),
            'title': doc.get('wiki_book_title') if is_wiki else doc.get('title'),
            'url': urls[0] if is_wiki else doc.get('url'),
            'authors': doc.get('wiki_authors') if is_wiki else doc.get('authors'),
            'year': doc.get('wiki_year') if is_wiki else doc.get('year'),
            'score': float(hit.score), 'text_source': source,
        })
    return rows


def top_five(search):
    limit = 10
    while True:
        rows = search(limit)
        selected, seen = [], set()
        for rank, row in enumerate(rows, 1):
            # Wiki rows have their canonical wiki URL, including joined rows.
            if row['url'] in seen:
                continue
            seen.add(row['url'])
            selected.append(dict(row, rank=len(selected)+1, raw_rank=rank))
            if len(selected) == 5:
                return selected
        if len(rows) < limit:
            return selected
        limit *= 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index', default='indexes/full_outer')
    parser.add_argument('--old-index', default='/input/old/index.tsv')
    parser.add_argument('--output', default='reports/evaluation_seven_20261207')
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    indexer.INDEX_TSV = args.old_index
    docs, index = indexer.nacitaj_index()
    full = BookSearch(args.index)
    groups = []
    try:
        for key, query in CASES:
            engines = {
                'old': lambda n: old_search_and(docs, index, query, 'classic', n),
                'full': lambda n: full.search(query, limit=n),
                'fadedpage': lambda n: search_source(full, query, 'fadedpage', n),
                'wikipedia': lambda n: search_source(full, query, 'wiki', n),
            }
            for name, run in engines.items():
                if key == 'range_wells' and name == 'old':
                    groups.append(dict(case=key,query=query,engine=name,results=[],unsupported=True))
                    continue
                top_five(run)
                times = []
                for _ in range(5):
                    start = time.perf_counter()
                    rows = top_five(run)
                    times.append(1000*(time.perf_counter()-start))
                groups.append(dict(case=key,query=query,engine=name,results=rows,
                                   timings_ms=times,median_ms=statistics.median(times)))
                print(key,name,[(r['title'],r.get('source')) for r in rows],flush=True)
    finally:
        full.close()
    (out/'local.json').write_text(json.dumps(dict(collected_at=datetime.now(timezone.utc).isoformat(),groups=groups),ensure_ascii=False,indent=2),encoding='utf-8')
    wanted = {r['id'] for g in groups for r in g['results']}
    originals = {}
    for b in read_books('data/books'):
        if b['id'] in wanted or any(r.get('fadedpage_id')==b['id'] for g in groups for r in g['results']):
            originals[b['id']] = b
    full_evidence = {b['id']:b for b in read_books('data/full_outer') if b['id'] in wanted}
    (out/'evidence.json').write_text(json.dumps(dict(original=originals,full_outer=full_evidence),ensure_ascii=False,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
