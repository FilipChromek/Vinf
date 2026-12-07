"""Small formatting helpers for the DokuWiki comparison."""
import json
import re
from pathlib import Path

data = json.loads((Path(__file__).parent/'podklady.json').read_text(encoding='utf-8'))
groups = {(g['case'], g['engine']): g for g in data['groups']}
ENGINES = ['old', 'full', 'fadedpage', 'google_faded', 'wikipedia', 'google_wiki', 'google_both']
HEADERS = ['1. Pôvodný', '2. Nový celý', '3. Nový FadedPage', '4. Google FadedPage',
           '5. Nový Wikipédia', '6. Google Wikipédia', '7. Google OR']
LABELS = {'author_doyle': 'Arthur Conan Doyle', 'title_money': 'The Money Moon',
          'genre_scifi': 'science fiction', 'storey': 'Rosika Storey',
          'range_wells': 'H. G. Wells, 1895–1898', 'sherlock': 'Sherlock Holmes'}


def table(headers, rows):
    return '^ '+' ^ '.join(headers)+' ^\n'+'\n'.join(
        '| '+' | '.join(str(v).replace('|', '/') for v in row)+' |' for row in rows)+'\n'


def cell(case, engine, rank):
    group = groups[case, engine]
    if group.get('unsupported'):
        return 'Nepodporované' if rank == 0 else '—'
    if rank >= len(group['results']):
        return '—'
    row = group['results'][rank]
    title = row['title']
    if not engine.startswith('google'):
        title = re.sub(r'\s*\[AKA.*', '', title)
        title = re.sub(r'\s*\((?:Madame Storey|Sherlock Holmes|Arsène Lupin)[^)]*\)', '', title)
        for suffix in ['. A Case Book of Madame Storey', '. New Madame Storey Mysteries', '. A Madame Storey Novel']:
            title = title.replace(suffix, '')
    if row.get('format'):
        title += ' ('+row['format']+')'
    if engine in {'full', 'google_both'}:
        title += ' ['+{'fadedpage': 'FadedPage', 'wiki': 'Wiki', 'both': 'FadedPage + Wiki'}[row['source']]+']'
    return title


def score(case, engine):
    group = groups[case, engine]
    if group.get('unsupported'):
        return 'Nepodporované'
    rows = group['results']
    return str(sum(r['relevant'] for r in rows))+'/'+str(len(rows)) if rows else '0 výsledkov'


def queries(case):
    local_label = '3, 5, 2 – moje indexy' if case == 'range_wells' else '1, 3, 5, 2 – moje indexy'
    rows = [[local_label, "''"+groups[case, 'full']['query']+"''"]]
    if case == 'range_wells':
        rows.append(['1 – pôvodný index', 'Nespustené; porovnávací skript nepodporuje alternatívu rokov.'])
    for engine, label in [('google_faded', '4 – Google FadedPage'), ('google_wiki', '6 – Google Wikipédia'),
                          ('google_both', '7 – Google OR')]:
        rows.append([label, "''"+groups[case, engine]['query']+"''"])
    return table(['Variant', 'Presný dopyt'], rows)


def timings():
    engines = ['old', 'fadedpage', 'wikipedia', 'full']
    return table(['Dopyt', '1. Pôvodný [ms]', '3. Nový FadedPage [ms]', '5. Nový Wikipédia [ms]', '2. Nový celý [ms]'], [
        [LABELS[c]]+['—' if groups[c, e].get('unsupported') else f"{groups[c, e]['median_ms']:.3f}" for e in engines]
        for c in data['cases']])
