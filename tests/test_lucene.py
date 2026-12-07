import tempfile
import unittest
import os
import csv
from pathlib import Path
from lucene_index import build_index
from search import BookSearch
from records import read_books


class LuceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        path = str(Path(cls.temp.name) / 'index')
        build_index(os.environ.get('DEMO_ENRICHED', 'data/demo/enriched'), path)
        cls.engine = BookSearch(path)

    @classmethod
    def tearDownClass(cls):
        cls.engine.close()
        cls.temp.cleanup()

    def test_phrase_and_field(self):
        self.assertEqual([r['id'] for r in self.engine.search('title:"The Test Book"')], ['fp:10000001:wiki:10'])

    def test_wiki_enrichment(self):
        self.assertEqual({r['fadedpage_id'] for r in self.engine.search('wiki_plot:zeppelin')}, {'10000001', '10000002'})
        self.assertEqual(self.engine.search('wiki:novelist'), [], 'No author biography should be indexed')

    def test_boolean_fuzzy_and_range(self):
        self.assertEqual(len(self.engine.search('title:missing OR title:wrong')), 2)
        self.assertEqual({r['fadedpage_id'] for r in self.engine.search('title:tset~1')}, {'10000001','10000006','10000007'})
        self.assertEqual(len(self.engine.search('', year_from=1920, year_to=1920, tag='mystery')), 6)
        self.assertEqual(self.engine.search('', year_from=1921), [])
        self.assertEqual(len(self.engine.search('', year_from=1919, year_to=1919, wiki_year=True)), 2)
        self.assertEqual(len(self.engine.search('', author='Alice Example')), 4)
        self.assertEqual(self.engine.search('', author='Not An Author'), [])
        with self.assertRaises(ValueError):
            self.engine.search('', year_from=1930, year_to=1900)

    def test_title_method_and_type_filter(self):
        self.assertEqual(len(self.engine.search('wiki_match_method:title_exact', limit=30)), 8)
        row = self.engine.search('fadedpage_id:10000005')[0]
        self.assertEqual(row['wiki_book_title'], 'Wrong Author')
        self.assertEqual(row['wiki_match_status'], 'matched')
        self.assertEqual(row['source'], 'both')
        self.assertIn('Bob', row['authors'])
        self.assertEqual(len(self.engine.search('wiki_authors:alice AND fadedpage_id:10000005')), 1)

    def test_default_and_and_explicit_or(self):
        self.assertEqual(self.engine.search('missing zeppelin'), [])
        self.assertEqual(len(self.engine.search('missing OR zeppelin')), 3)
        self.assertEqual(self.engine.search('title:missing title:wrong'), [])
        # Required words may occur in different fields of the same document.
        self.assertEqual({r['fadedpage_id'] for r in self.engine.search('quiet zeppelin')}, {'10000001', '10000002'})
        self.assertEqual(self.engine.search('quiet zeppelin'), self.engine.search('quiet AND zeppelin'))

    def test_wiki_only_and_source_filters(self):
        rows = self.engine.search('distant quantumship')
        self.assertEqual([r['id'] for r in rows], ['wiki:10000003'])
        self.assertEqual(rows[0]['source'], 'wiki')
        self.assertEqual(rows[0]['fadedpage_id'], '')
        self.assertEqual(rows[0]['url'], 'https://en.wikipedia.org/wiki/Distant_Island')
        self.assertEqual(rows[0]['wiki_match_method'], 'none')
        self.assertEqual(rows[0]['wiki_match_status'], 'wiki_only')
        self.assertEqual(len(self.engine.search('source:wiki', limit=30)), 2)
        self.assertEqual(len(self.engine.search('source:fadedpage', limit=30)), 7)
        self.assertEqual(len(self.engine.search('source:both', limit=30)), 8)
        self.assertEqual(len(self.engine.search('fadedpage_id:10000004')), 2)
        self.assertEqual(len(self.engine.search('', year_from=1888, year_to=1888)), 1)
        self.assertEqual(self.engine.search('wiki_match_status:ambiguous'), [])

    def test_plain_baseline_and_original_csv(self):
        root = Path(os.environ.get('DEMO_ROOT', 'data/demo'))
        csv_path = Path(self.temp.name) / 'original.csv'
        fields = ['id', 'title', 'author', 'published', 'publisher', 'tags', 'description', 'author_bio', 'url']
        with csv_path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for book in read_books(root/'html_output'):
                row = {field: book.get(field, '') for field in fields}
                row['tags'] = '; '.join(book.get('tags', []))
                if book['id'] == '10000004':
                    row['description'] = 'originalcsvmarker'
                writer.writerow(row)
        for include_wiki, expected in ((False, 13), (True, 17)):
            path = str(Path(self.temp.name) / ('csv_wiki' if include_wiki else 'csv_plain'))
            report = build_index(str(root/'enriched'), path, include_wiki, str(csv_path))
            self.assertEqual(report['documents'], expected)
            engine = BookSearch(path, wiki=include_wiki)
            try:
                self.assertEqual(len(engine.search('contents:originalcsvmarker')), 2 if include_wiki else 1)
                if not include_wiki:
                    self.assertEqual(engine.search('quantumship'), [])
                    self.assertEqual(engine.search('title:missing title:wrong'), [])
                    self.assertEqual(len(engine.search('title:missing OR title:wrong')), 2)
                    self.assertEqual(len(engine.search('fadedpage_id:10000004')), 1)
                    self.assertEqual(len(engine.search('source:fadedpage', limit=30)), 13)
                else:
                    self.assertEqual(len(engine.search('quantumship')), 1, 'Wiki-only records need no CSV row')
            finally:
                engine.close()


if __name__ == '__main__':
    unittest.main()
