"""Export readable join evidence for consultation 3, with no invented matches."""
import argparse
import csv
from pathlib import Path
from records import read_books


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='data/full_outer')
    parser.add_argument('--output', default='reports')
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    with (output/'full_outer_links.tsv').open('w',encoding='utf-8',newline='') as book_file:
        books = csv.writer(book_file,delimiter='\t')
        books.writerow(['record_id','source','fadedpage_id','title','authors','status','wiki_id','wiki_title','wiki_authors','wiki_url','fadedpage_year','wiki_year'])
        for book in read_books(args.input):
            match = book.get('wiki_book_match', {})
            wiki = match.get('wiki', {})
            books.writerow([book['id'],book['source'],book['fadedpage_id'],book['title'],
                            '; '.join(book.get('authors',[])),match.get('status'),wiki.get('id'),wiki.get('title'),
                            '; '.join(wiki.get('authors',[])),wiki.get('url'),
                            book.get('published_year') if book['fadedpage_id'] else '',wiki.get('first_publication_year')])
    print('Join evidence written to', output)


if __name__ == '__main__':
    main()
