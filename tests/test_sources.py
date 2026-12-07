"""Source-specific evaluation must not mix original and Wikipedia text."""
import json
import tempfile
import unittest
from pathlib import Path
from compare_sources import search_source, top_five
from lucene_index import build_index
from search import BookSearch
from spark_job import finish_book


class SourceSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        wiki = dict(id='10', title='Wiki title', url='https://en.wikipedia.org/wiki/Wiki_title',
                    authors=['Wiki Author'], summary='wikimarker', plot='', genres=[],
                    first_publication_year=2001, language='English', publisher='')
        books = [dict(id=str(n), title='Original title '+str(n), url='https://www.fadedpage.com/showbook.php?pid='+str(n),
                      authors=['Original Author'], published_year=1920, description='originalmarker',
                      author='Original Author', tags=[], author_bio='', publisher='') for n in (1,2)]
        rows = [finish_book(b,wiki) for b in books]
        rows.append(finish_book(None,dict(wiki,id='11',title='Only Wikipedia',url='https://en.wikipedia.org/wiki/Only_Wikipedia')))
        path=root/'books.jsonl'
        path.write_text('\n'.join(json.dumps(r) for r in rows),encoding='utf-8')
        build_index(str(path),str(root/'index'))
        cls.engine=BookSearch(str(root/'index'))

    @classmethod
    def tearDownClass(cls):
        cls.engine.close();cls.temp.cleanup()

    def test_text_does_not_cross_sources(self):
        self.assertEqual(search_source(self.engine,'wikimarker','fadedpage',10),[])
        self.assertEqual(search_source(self.engine,'originalmarker','wiki',10),[])
        self.assertEqual(len(search_source(self.engine,'originalmarker','fadedpage',10)),2)

    def test_joined_wiki_uses_wiki_metadata_and_is_deduplicated(self):
        rows=top_five(lambda n:search_source(self.engine,'wikimarker','wiki',n))
        self.assertEqual({r['wiki_id'] for r in rows},{'10','11'})
        joined=next(r for r in rows if r['wiki_id']=='10')
        self.assertEqual(joined['source'],'both')
        self.assertEqual(joined['url'],'https://en.wikipedia.org/wiki/Wiki_title')
        self.assertEqual(joined['title'],'Wiki title')
        self.assertEqual(joined['authors'],'Wiki Author')
        self.assertEqual(joined['year'],'2001')


if __name__ == '__main__':
    unittest.main()
