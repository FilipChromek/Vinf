"""Transcribe the 18 supplied screenshots and retain measured local results."""
import copy
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = ['author_doyle', 'title_money', 'genre_scifi', 'storey', 'range_wells', 'sherlock']
ORDER = ['old', 'fadedpage', 'google_faded', 'wikipedia', 'google_wiki', 'full', 'google_both']
QUERIES = ['Arthur Conan Doyle', 'The Money Moon', 'science fiction', 'Rosika Storey',
           'H G Wells 1895..1898', 'Sherlock Holmes']

# Each tuple: visible title, relevance, reason. Image blocks are excluded.
AUTHOR = 'Biografia autora, nie konkrétne dielo.'
CATALOG = 'Katalóg viacerých kníh, nie konkrétne dielo.'
DOYLE = 'Konkrétne dielo Arthura Conana Doyla.'
SCIFI = 'Sci-fi dielo; žáner alebo obsah potvrdzuje zobrazený úryvok.'
STOREY = 'Konkrétna kniha s Madame Rosikou Storey.'
HOLMES = 'Konkrétna kniha so Sherlockom Holmesom.'
WELLS_OTHER = 'Nie je to pôvodné Wellsovo dielo vydané v rokoch 1895–1898.'
DOWNLOADS = ('Štatistika sťahovania, nie karta ani text knihy. V predchádzajúcich '
             'podkladoch má tento titul URL download-trend-chart.php?pid=20141039.')

FADED = {
    'author_doyle': [
        ('Uncollected Stories: The Unknown Conan Doyle', 1, DOYLE),
        ('The Case-Book of Sherlock Holmes (Sherlock Holmes #9)', 1, DOYLE),
        ('Edge of the Unknown', 1, DOYLE),
        ('All Books: fadedpage.com', 0, CATALOG),
        ('The Maracot Deep', 1, DOYLE)],
    'title_money': [
        ('The Money Moon, A Romance', 1, 'Karta hľadanej knihy.'),
        ('Downloads for The Money Moon, A Romance', 0, DOWNLOADS),
        ('The Money Moon, A Romance', 1, 'PDF text hľadanej knihy; označenie PDF je na screenshote.'),
        ("mother hitton's littul kittons - By CORDWAINER SMITH", 0, 'Iné dielo; zhoda slov v texte.'),
        ('Dorothy L. Sayers', 0, AUTHOR)],
    'genre_scifi': [(title, 1, SCIFI) for title in [
        'Cataclysm!', 'The Cosmic Flame', 'Scanners Live in Vain', 'Space-Wolf', 'The Eternal Man']],
    'storey': [(title, 1, STOREY) for title in [
        'The Velvet Hand. New Madame Storey Mysteries ...',
        'The Kidnapping of Madame Storey and Other Stories ...',
        'The Almost Perfect Murder. A Case Book of Madame ...',
        'Madame Storey (Madame Storey #1)', 'The Under Dogs (Madame Storey #2)']],
    'range_wells': [('A Cyclopædia of Canadian Biography', 0, WELLS_OTHER)],
    'sherlock': [
        ('The Case-Book of Sherlock Holmes (Sherlock Holmes #9)', 1, HOLMES),
        ('All Books: fadedpage.com', 0, CATALOG),
        ("The Dean's Elbow", 0, 'Kniha A. E. W. Masona; Holmes je iba zmienka v životopise.'),
        ('The Drum', 0, 'Kniha A. E. W. Masona; Holmes je iba zmienka v životopise.'),
        ('The Chinese Maze Murders (Judge Dee #2)', 0, 'Detektívom knihy je sudca Dee, nie Sherlock Holmes.')],
}
WIKI = {
    'author_doyle': [
        ('Arthur Conan Doyle', 0, AUTHOR),
        ('Arthur Conan Doyle bibliography', 0, 'Zoznam diel, nie jednotlivé dielo.'),
        ('Sherlock Holmes', 0, 'Všeobecný článok o postave, nie konkrétne dielo.'),
        ('File:Conan doyle.jpg - Wikimedia Commons', 0, 'Stránka obrazového súboru, nie dielo.'),
        ('The Adventures of Sherlock Holmes', 1, DOYLE)],
    'title_money': [
        ('Jeffery Farnol', 0, AUTHOR),
        ('The Honeymoon (2022 film)', 0, 'Iné dielo a film, nie hľadaná kniha.'),
        ('Honeymoon', 0, 'Všeobecný pojem, nie hľadaná kniha.'),
        ('File:ベールイドーム.jpg - Wikimedia Commons', 0, 'Stránka obrazového súboru, nie hľadaná kniha.'),
        ('File:Hitler and Stalin. Wonder how long the honeymoon will ...', 0, 'Stránka obrazového súboru, nie hľadaná kniha.')],
    'genre_scifi': [
        ('Science fiction', 0, 'Všeobecný článok o žánri, nie konkrétne dielo.'),
        ('Science fiction film', 0, 'Všeobecný článok o filmovom žánri, nie literárne dielo.'),
        ('Definitions of science fiction', 0, 'Definície žánru, nie konkrétne dielo.'),
        ('History of science fiction', 0, 'História žánru, nie konkrétne dielo.'),
        ('Hard science fiction', 0, 'Všeobecný článok o subžánri, nie konkrétne dielo.')],
    'storey': [
        ('Hulbert Footner', 0, AUTHOR),
        ('List of female detective characters', 0, 'Zoznam postáv, nie konkrétna kniha.'),
        ('Rosika Schwimmer', 0, 'Iná osoba; zhoda krstného mena.'),
        ('Katherine Leckie', 0, 'Biografia novinárky, nie kniha s Rosikou Storey.'),
        ('Rózsika Rothschild', 0, 'Iná osoba; Google na screenshote uvádza chýbajúce slovo Storey.')],
    'range_wells': [(title, 0, WELLS_OTHER) for title in [
        'List of people from the Borough of Woking', 'Woking', 'T. Fisher Unwin', 'Hubert Bland', 'Eduard Bernstein']],
    'sherlock': [
        ('Sherlock Holmes', 0, 'Všeobecný článok o postave, nie konkrétna kniha.'),
        ('Sherlock Holmes (2009 film)', 0, 'Film, nie kniha.'),
        ('Sherlock Holmes (1965 TV series)', 0, 'Televízny seriál, nie kniha.'),
        ('Sherlock (TV series)', 0, 'Televízny seriál, nie kniha.'),
        ('Sherlock Holmes (1984 TV series)', 0, 'Televízny seriál, nie kniha.')],
}
# OR has its own observed order, not a combination of the separate rankings.
BOTH = {
    'author_doyle': [('wiki', WIKI['author_doyle'][i]) for i in [0, 1, 3, 2, 4]],
    'title_money': [('fadedpage', FADED['title_money'][i]) for i in [0, 1, 2]] + [
        ('fadedpage', ('All Books: fadedpage.com', 0, CATALOG)), ('wiki', WIKI['title_money'][0])],
    'genre_scifi': [('wiki', WIKI['genre_scifi'][i]) for i in [0, 1, 2, 4, 3]],
    'storey': [('fadedpage', FADED['storey'][i]) for i in [0, 1, 3, 4, 2]],
    'range_wells': [('wiki', row) for row in WIKI['range_wells']],
    'sherlock': [('wiki', row) for row in WIKI['sherlock']],
}


def main():
    previous = json.loads((ROOT/'docs/evaluacia_7_variantov/podklady.json').read_text(encoding='utf-8'))
    local = [copy.deepcopy(g) for g in previous['groups'] if not g['engine'].startswith('google')]
    google = []
    for engine_number, engine in enumerate(['google_faded', 'google_wiki', 'google_both']):
        prefix = {'google_faded': 'site:fadedpage.com', 'google_wiki': 'site:en.wikipedia.org',
                  'google_both': '(site:fadedpage.com OR site:en.wikipedia.org)'}[engine]
        for case_number, (case, query) in enumerate(zip(CASES, QUERIES)):
            screenshot = engine_number * 6 + case_number + 1
            if engine == 'google_both':
                observed = BOTH[case]
            else:
                source = 'fadedpage' if engine == 'google_faded' else 'wiki'
                observed = [(source, row) for row in (FADED if source == 'fadedpage' else WIKI)[case]]
            results = []
            for rank, (source, (title, relevant, reason)) in enumerate(observed, 1):
                results.append(dict(title=title, source=source, rank=rank, raw_rank=rank,
                                    relevant=relevant, reason=reason, url='', url_verified=False,
                                    visible_domain='www.fadedpage.com' if source == 'fadedpage' else 'en.wikipedia.org',
                                    format='PDF' if case == 'title_money' and engine != 'google_wiki' and rank == 3 else '',
                                    evidence=f'user_screenshot_{screenshot:02d}',
                                    evaluation_key=f'{case}|{engine}|{rank}'))
            google.append(dict(case=case, engine=engine, query=prefix+' '+query, screenshot=screenshot,
                               provenance='user_supplied_screenshot', results=results))
    lookup = {(g['case'], g['engine']): g for g in local + google}
    data = dict(local_collected_at=previous['local_collected_at'], google_captured_at=None,
                google_provenance='18 user-supplied screenshots in attachment order; image blocks excluded',
                cases=CASES, engines=ORDER, groups=[lookup[c, e] for c in CASES for e in ORDER])
    for name, value in [('podklady.json', data), ('google_screenshoty.json', google)]:
        (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    result_rows, metrics = [], []
    for g in data['groups']:
        rows = g['results']
        relevant = sum(r['relevant'] for r in rows)
        metrics.append(dict(case=g['case'], engine=g['engine'], query=g['query'], returned_top5=len(rows),
                            relevant_top5=relevant, precision_at_5=relevant/5 if not g.get('unsupported') else '',
                            precision_returned=relevant/len(rows) if rows else '',
                            median_ms=g.get('median_ms', ''), unsupported=bool(g.get('unsupported'))))
        for r in rows:
            result_rows.append(dict(case=g['case'], engine=g['engine'], query=g['query'], rank=r['rank'],
                                    title=r['title'], source=r['source'], format=r.get('format', ''),
                                    url=r.get('url', ''), relevant=r['relevant'], reason=r['reason'],
                                    evidence=r.get('evidence', 'local_measurement_2026-12-07')))
    for name, rows in [('metriky.tsv', metrics), ('vysledky_a_hodnotenie.tsv', result_rows)]:
        with (HERE/name).open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t')
            writer.writeheader()
            writer.writerows(rows)
    assert len(google) == 18 and len(data['groups']) == 42
    assert sum(len(g['results']) for g in google) == 86 and len(result_rows) == 184
    print('Prepared 18 screenshot transcriptions, 42 comparison groups and 184 results.')


if __name__ == '__main__':
    main()
