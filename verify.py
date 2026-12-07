"""Re-runnable integration test in its own temporary directory."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from records import read_books


def run(*command, env=None):
    subprocess.run(command, check=True, env=env)


def main():
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_extractors.py', '-v')
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_real_html.py', '-v')
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_compare.py', '-v')
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_sources.py', '-v')
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_join.py', '-v')
    Path('data').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='check_', dir='data') as folder:
        root = Path(folder)
        env = dict(os.environ, DEMO_ROOT=str(root), DEMO_ENRICHED=str(root/'enriched'))
        run(sys.executable, '-m', 'tests.make_demo', env=env)
        # Force one XML page to cross the 1 MiB Hadoop split boundary.
        xml = root/'wiki.xml'
        content = xml.read_text(encoding='utf-8')
        content = content.replace('A synthetic story', '<!--' + 'x' * 2200000 + '-->A synthetic story')
        xml.write_text(content, encoding='utf-8')
        common = ['spark-submit', '--master', 'local[2]', '--driver-memory', '2g', 'spark_job.py']
        for step, options in [
            ('html', ['--html', str(root/'html')]),
            ('wiki', ['--dump', str(xml), '--split-mb', '1']),
            ('join', ['--books', str(root/'html_output'), '--wiki', str(root/'wiki_output')])]:
            output = root/'enriched' if step == 'join' else root/(step+'_output')
            run(*common, step, *options, '--output', str(output), '--partitions', '2', '--report', str(root/(step+'_stats.json')))
        rows = list(read_books(root/'enriched'))
        books = {b['id']: b for b in rows}
        assert len(rows) == len(books) == 17, '8 pairs + 7 FadedPage-only + 2 wiki-only'
        originals = {b['id']: b for b in read_books(root/'html_output')}
        for book in rows:
            if book['fadedpage_id']:
                original = originals[book['fadedpage_id']]
                assert all(book[key] == value for key, value in original.items() if key != 'id')
            assert 'wiki_people' not in book, 'No person join'
            assert book['wiki_book_match']['status'] != 'ambiguous'
            assert book['wiki_book_match']['author_checked'] is False
        assert {b['fadedpage_id'] for b in rows if b['fadedpage_id']} == set(originals)
        assert {b['wiki_book_match']['wiki']['id'] for b in rows if 'wiki' in b['wiki_book_match']} == {'10','13','14','15','23','31','10000003'}
        assert books['fp:10000001:wiki:10']['source'] == 'both'
        assert books['fp:10000002:wiki:10']['source'] == 'both', 'Redirect resolves to the same article'
        assert books['fp:10000003']['source'] == 'fadedpage'
        assert books['wiki:10000003']['source'] == 'wiki', 'Source IDs must not collide'
        assert books['wiki:31']['source'] == 'wiki', 'Keep works with no usable keys'
        for book_id in ('10000004', '10000012'):
            for wiki_id in ('13', '14'):
                assert books[f'fp:{book_id}:wiki:{wiki_id}']['source'] == 'both', 'Keep all many-to-many pairs'
        assert books['fp:10000005:wiki:15']['source'] == 'both', 'Different authors must not block a match'
        for book_id in ('10000006','10000007','10000008','10000009','10000010'):
            assert books['fp:' + book_id]['source'] == 'fadedpage', book_id
        assert books['fp:10000013']['source'] == 'fadedpage', 'Keep left records with no usable keys'
        assert books['fp:10000011:wiki:23']['source'] == 'both', 'Poems remain literary works'
        joined_stats = json.loads((root/'join_stats.json').read_text())
        assert joined_stats['records_by_source'] == {'both': 8, 'fadedpage': 7, 'wiki': 2}
        assert joined_stats['input_fadedpage_books'] == 13
        assert joined_stats['input_wiki_books'] == 7
        assert joined_stats['matched_fadedpage_books'] == 6
        assert joined_stats['matched_wiki_books'] == 5
        stats = json.loads((root/'wiki_stats.json').read_text())
        assert stats['input_partitions'] > 1
        assert stats['retained_pages_by_kind'] == {'book': 7, 'redirect': 3}, 'No missing/duplicate split records or people'
        run(sys.executable, 'summarize.py', '--input', str(root/'enriched'), '--output', str(root/'reports'))
        run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_lucene.py', '-v', env=env)
    Path('reports').mkdir(exist_ok=True)
    real_html_available = Path(os.environ.get('HTML_INPUT', '/input/html')).is_dir()
    Path('reports/local_tests.json').write_text(json.dumps({'passed': True,
        'real_html_tests': 'passed' if real_html_available else 'skipped: input/html not supplied',
        'real_html_pages': 20 if real_html_available else 0,
        'synthetic_fadedpage_books':13, 'synthetic_join_rows':17,
        'checks': ['full outer join', 'wiki-only and FadedPage-only records', 'many-to-many title matches',
                   'alias deduplication', 'source ID collisions', 'preserved original fields',
                   'title without author', 'literary-work types', 'no reordered or partial titles', 'no person join',
                   'repeated authors', 'editors', 'nested infobox', 'XML input split boundary',
                   'Lucene default AND, explicit OR, phrase, fuzzy, range', 'plain index and original CSV']}), encoding='utf-8')
    print('All checks passed.')


if __name__ == '__main__':
    main()
