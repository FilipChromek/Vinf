"""Full outer join edge cases on tiny local Spark inputs; no external dataset."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from pyspark.sql import SparkSession
from records import read_books
from spark_job import join_data


class JoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = SparkSession.builder.master('local[2]').appName('FullOuterTests').getOrCreate()
        cls.spark.sparkContext.setLogLevel('ERROR')

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def join(self, books, wiki):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, rows in [('books', books), ('wiki', wiki)]:
                path = root / name
                path.mkdir()
                (path/'part-00000').write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf-8')
            args = SimpleNamespace(books=str(root/'books'), wiki=str(root/'wiki'),
                                   output=str(root/'joined'), partitions=2)
            stats = join_data(self.spark.sparkContext, args)
            return list(read_books(root/'joined')), stats

    def test_empty_sides(self):
        book = {'id': '1', 'title': 'Left Book', 'title_keys': ['left book']}
        wiki = {'kind': 'book', 'id': '1', 'title': 'Right Book',
                'keys': ['right book'], 'url': 'https://example.test/Right_Book'}
        for left, right, expected in [([book], [], 'fadedpage'), ([], [wiki], 'wiki'), ([], [], None)]:
            with self.subTest(expected=expected):
                rows, stats = self.join(left, right)
                self.assertEqual(len(rows), 1 if expected else 0)
                self.assertEqual(stats['records'], len(rows))
                if expected:
                    self.assertEqual(rows[0]['source'], expected)

    def test_person_in_old_cache_cannot_match_or_become_wiki_only(self):
        book = {'id': '1', 'title': 'Alice Example', 'title_keys': ['alice example']}
        person = {'kind': 'person', 'id': '2', 'title': 'Alice Example',
                  'keys': ['alice example'], 'url': 'https://example.test/Alice'}
        rows, stats = self.join([book], [person])
        self.assertEqual([row['source'] for row in rows], ['fadedpage'])
        self.assertEqual(stats['input_wiki_books'], 0)


if __name__ == '__main__':
    unittest.main()
