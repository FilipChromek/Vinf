import unittest
from compare import old_search_and


class ComparisonTests(unittest.TestCase):
    def test_require_all_terms_before_top_limit(self):
        docs = {str(i): ('Book ' + str(i), '', '', 'https://example.test/' + str(i)) for i in range(20)}
        index = {'sea': {str(i): 100 for i in range(15)}, 'ship': {'19': 1}}
        index['sea']['19'] = 1
        for method in ('classic', 'smooth'):
            rows = old_search_and(docs, index, 'sea ship', method, limit=5)
            self.assertEqual([row['id'] for row in rows], ['19'])
        self.assertEqual(old_search_and(docs, index, 'sea absent', 'classic'), [])
        self.assertEqual(old_search_and(docs, index, '', 'classic'), [])


if __name__ == '__main__':
    unittest.main()
