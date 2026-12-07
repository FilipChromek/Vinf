"""Compare AND queries: old FadedPage index, plain FadedPage, full outer corpus."""
import argparse
import csv
import statistics
import time
from pathlib import Path
from legacy import indexer
from search import BookSearch

QUERIES = ['fiction romance', 'war tribunal', 'Rosika Storey', 'Agatha Christie', 'detective mystery']


def old_search_and(docs, index, query, method, limit=10):
    """Keep old scoring, but require every token before selecting the top results."""
    words = set(indexer.tokenizuj(query))
    if not words:
        return []
    matching = set.intersection(*(set(index.get(word, {})) for word in words))
    ranked = indexer.vyhladaj(docs, index, query, method, len(docs))
    return [{'id': book_id, 'title': docs[book_id][0], 'score': score,
             'url': docs[book_id][3], 'source': 'fadedpage'}
            for book_id, score in ranked if book_id in matching][:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old-index', default='/input/old/index.tsv')
    parser.add_argument('--plain-index', default='indexes/plain_fadedpage')
    parser.add_argument('--wiki-index', default='indexes/full_outer')
    parser.add_argument('--output', default='reports/comparison_and.tsv')
    parser.add_argument('--queries', help='Optional UTF-8 file: one plain-text query per line (no Lucene syntax)')
    args = parser.parse_args()
    indexer.INDEX_TSV = args.old_index
    docs, index = indexer.nacitaj_index()
    plain = BookSearch(args.plain_index, wiki=False)
    enriched = BookSearch(args.wiki_index)
    queries = Path(args.queries).read_text(encoding='utf-8').splitlines() if args.queries else QUERIES
    engines = {
        'old_classic_and': lambda q: old_search_and(docs, index, q, 'classic'),
        'old_smooth_and': lambda q: old_search_and(docs, index, q, 'smooth'),
        'lucene_fadedpage_and': plain.search,
        'lucene_full_outer_and': enriched.search,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(args.output, 'w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t')
            writer.writerow(['query','engine','rank','book_id','title','score','median_ms','relevant_manual','url','source'])
            for query in queries:
                if not query.strip(): continue
                for name, search in engines.items():
                    search(query)  # Warm up separately; index loading is not query time.
                    times = []
                    for _ in range(5):
                        start = time.perf_counter(); rows = search(query)
                        times.append((time.perf_counter()-start)*1000)
                    elapsed = round(statistics.median(times), 3)
                    for rank, row in enumerate(rows,1):
                        writer.writerow([query,name,rank,row['id'],row['title'],row['score'],elapsed,'',row.get('url',''),row.get('source','')])
                    if not rows: writer.writerow([query,name,0,'','','',elapsed,'','',''])
                    print(query, name, 'top:', rows[0]['title'] if rows else '-', 'ms:', elapsed)
    finally:
        plain.close(); enriched.close()
    print('Written:', args.output, '(relevance must be judged manually; scores are not comparable across engines)')
    print('The full outer index includes wiki-only works and may contain several pairs per FadedPage book.')


if __name__ == '__main__':
    main()
