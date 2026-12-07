"""Write the two submission pages from the measured seven-way comparison."""
from pathlib import Path
from report_data import data, groups, ENGINES, HEADERS, LABELS, cell, score, table, timings, queries

ROOT = Path(__file__).resolve().parents[2]
ORDER = [0, 2, 3, 4, 5, 1, 6]
ENGINES = [ENGINES[i] for i in ORDER]
HEADERS = [HEADERS[i] for i in ORDER]


def results():
    parts = []
    for case in data['cases']:
        rows = []
        for rank in range(5):
            titles = []
            for engine in ENGINES:
                title = cell(case, engine, rank)
                titles.append(title)
            rows.append([rank + 1] + titles)
        parts.append('==== ' + LABELS[case] + ' ====\n\n' + queries(case) + '\n' + table(['Poradie'] + HEADERS, rows))
    parts.append('==== Relevantné / vrátené výsledky ====\n\n' + table(
        ['Dopyt'] + HEADERS,
        [[LABELS[c]] + [score(c, e) for e in ENGINES] for c in data['cases']]))
    return '\n'.join(parts)


method = """Porovnávam šesť dopytov. Lokálne výsledky sú z merania 7. 12. 2026; výsledky Googlu som prepísal z dodaných screenshotov. Uvádzam prvých päť bežných webových výsledkov v zobrazenom poradí, bez obrázkových blokov. Pomlčka znamená chýbajúci výsledok. Lokálne výsledky sú bez duplicitných URL.

^ Variant ^ Vyhľadávanie ^
| 1. Pôvodný | Pôvodný TF-IDF index; porovnávací skript vyžaduje všetky slová (AND). |
| 3. Nový FadedPage | Len pôvodný text ''contents'', zdroj FadedPage vrátane ''source:both''. |
| 4. Google FadedPage | ''site:fadedpage.com'' + dopyt. |
| 5. Nový Wikipédia | Len wiki text ''wiki'', zdroj Wikipédia vrátane ''source:both''. |
| 6. Google Wikipédia | ''site:en.wikipedia.org'' + dopyt. |
| 2. Nový celý | Texty FadedPage aj Wikipédie: ''contents'' a ''wiki''. |
| 7. Google OR | ''(site:fadedpage.com OR site:en.wikipedia.org)'' + dopyt. |

Nové varianty používajú ten istý index. Pri filtrovaní zdroja hľadám iba v jeho textoch a zobrazujem jeho URL. Pole ''wiki'' obsahuje úvod, dej a žánre. Dopyty zadávam bez úvodzoviek, predvolene s AND.

Pri celom indexe a Google OR uvádzam pri každom výsledku **[FadedPage]** alebo **[Wiki]**. Pri spojenom zázname by bolo **[FadedPage + Wiki]**. Označenie vyjadruje zdroj záznamu, nie pole, ktoré pridalo skóre. Presné dopyty sú pri každej tabuľke.

Za relevantné považujem konkrétne knihy alebo literárne diela zodpovedajúce autorovi, názvu, žánru alebo postave. Všeobecné články o autoroch, postavách, filmy a kategórie do tohto hodnotenia nepočítam.

Relevantná je karta knihy aj jej PDF text. ''Downloads for The Money Moon'' je štatistika sťahovania, preto ju nepočítam. Hodnotím výsledné stránky, nie počet rôznych kníh: karta a PDF sú dva relevantné výsledky tej istej knihy. Úplné URL zo skrátených adries na screenshotoch neodhadujem.

Pri Wellsovi hľadám jeho diela z rokov 1895–1898. Lokálny dopyt je ''H G Wells AND (1895 OR 1896 OR 1897 OR 1898)'', Google používa ''H G Wells 1895..1898''. Ide o roky v texte, nie číselný filter. Pôvodný porovnávací skript tento dopyt nepodporuje.
"""

conclusion = """Pri ''Sherlock Holmes'' priniesol celý nový index päť relevantných výsledkov oproti jednému v pôvodnom indexe. Pri ''The Money Moon'' sa konkrétna kniha našla v pôvodnom aj FadedPage variante, ale v prvých piatich výsledkoch celého nového indexu chýbala. Pri ''Rosika Storey'' vrátili oba indexy päť relevantných výsledkov.

Rozšírenie o Wikipédiu pomohlo najmä pri hľadaní podľa postavy, ale nezlepšilo každý dopyt. Pri autorovi môže fulltext nájsť aj jeho zmienku v cudzej knihe; na presné autorstvo používam filter autora.

Google na FadedPage našiel pri Doylovi 4/5 relevantných výsledkov, pri sci-fi a Rosike Storey 5/5. Pri ''The Money Moon'' našiel kartu aj PDF knihy, teda 2/5. Google OR mal rovnakých 2/5; celý nový index 0/5. Pri ''Sherlock Holmes'' mal nový celý index 5/5 a Google OR 0/5, pretože zobrazil článok o postave a filmové či televízne spracovania.

V 30 výsledkoch celého nového indexu je 25 z Wiki a 5 z FadedPage. Google OR má 21 z Wiki a 9 z FadedPage. OR teda nezaručuje rovnomerné zastúpenie zdrojov.

Google pri Wikipédii často uprednostnil všeobecné články pred konkrétnymi dielami. Hodnotím hľadanie kníh, nie celkovú užitočnosť Googlu. Google prehľadáva živý web a môže vynechať niektoré slová dopytu; môj index používa uloženú kolekciu a AND.
"""

links = """[[https://github.com/FilipChromek/Vinf|GitHub – FilipChromek/Vinf]]

{{:user:filip.chromek:vinf_druha_cast_2026-12-07.zip|ZIP aktuálneho kódu}}

Kód a dokumentácia sú na GitHube, kód je aj v ZIP súbore. Postup spustenia je v README; dáta a vytvorené indexy nie sú súčasťou balíka.
"""

consult = r"""====== Konzultácia 5 – Evaluácia ======

Termín: 9. 12. 2026.

===== 5.1 Hotový softvér =====

Dokončil som spracovanie dát v Sparku, full outer join s Wikipédiou, PyLucene index a konzolové vyhľadávanie. Index má 73 538 dokumentov. Pri prezentácii ukážem vyhľadávanie podľa autora, názvu, žánru a roku, aj obmedzenie na jednotlivé zdroje.

Vyhľadávanie spúšťam z priečinka projektu:

<code powershell>
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 search
</code>

===== 5.2 Porovnanie vyhľadávania =====

""" + method + '\n' + results() + '\n===== 5.3 Vyhodnotenie =====\n\n' + conclusion + """
Podrobné výsledky, prepis screenshotov a hodnotenia sú v ''docs/evaluacia_google_screenshoty/''.

===== 5.4 GitHub a kód =====

""" + links

submission = """====== Odovzdanie druhej časti projektu ======

Termín: 9. 12. 2026. Vyhľadávanie kníh z FadedPage a Wikipédie.

===== 1. Architektúra distribuovaného spracovania – Apache Spark =====

Pôvodný extraktor som zapojil do Spark RDD v ''spark_job.py''. ''wholeTextFiles'' načíta HTML, ''map'' z nich vytvorí knihy, ''filter'' odstráni neplatné záznamy a ''reduceByKey'' duplicity. Výstup ukladám ako JSON súbory ''part-*''.

Postup je **HTML + wiki dump → extrakcia → full outer join → PyLucene → konzola**. Spark spracúva extrakciu a join; index vytváram samostatne. Používam Docker a ''local[4]'' na jednom počítači. Pri poslednom behu som použil hotovú extrakciu 9 012 kníh a znovu spracoval Wikipédiu.

===== 2. Spracovanie Wikipedia dumpu =====

Spracoval som anglický dump ''enwiki-20261101-pages-articles-multistream.xml'' s veľkosťou približne 118,4 GB. ''TextInputFormat'' s oddeľovačom ''</page>'' ho číta po stránkach.

''extract_wiki'' vyberá ID, názov, text a presmerovania. Ponechávam hlavné články s infoboxom knihy, románu, novely, poviedky, básne alebo divadelnej hry. Rozlišovacie stránky vynechávam. ''clean_wiki'' odstraňuje referencie, šablóny, HTML a wiki formátovanie.

Získal som **65 817 článkov o literárnych dielach**. Presmerovania používam ako aliasy názvov. Samostatné články o autoroch už nepripájam.

===== 3. Integrácia dát – The Join =====

==== 3.1 Logika prepojenia ====

Wikipédiou dopĺňam opis, dej a metadáta kníh. Používam **full outer join**, aby zostali aj knihy iba z FadedPage a diela iba z Wikipédie.

Spájam podľa celého normalizovaného názvu alebo aliasu: zjednotím veľkosť písmen, diakritiku a interpunkciu, vytvorím varianty bez vybraných prípon a použijem jednokrokové presmerovania. Typ diela určujem podľa infoboxu. Autora nekontrolujem; čiastočnú zhodu ani poprehadzované slová nepoužívam.

V Sparku používam ''fullOuterJoin'', odstránim duplicitné dvojice ID a cez ''subtractByKey'' doplním nespárované záznamy. Viaceré rôzne zhody ponechávam. Rovnomenné diela rôznych autorov sa preto môžu spojiť nesprávne.

==== 3.2 Štatistika prepojenia ====

^ Údaj ^ Počet ^
| Knihy FadedPage | 9 012 |
| Wiki články o dielach | 65 817 |
| **Unikátne wiki články pripojené k FadedPage** | **1 464** |
| FadedPage knihy s aspoň jednou zhodou | 1 360 |
| Spojené dvojice | 1 533 |
| Iba FadedPage | 7 652 |
| Iba Wikipédia | 64 353 |
| **Dokumenty indexu spolu** | **73 538** |

Unikátne články počítam podľa wiki ID. Dvojíc je viac, pretože jeden záznam môže mať viac zhôd.

==== 3.3 Wiki atribúty a konflikty ====

Úvod, dej a žánre používam na tematické hľadanie. Autorov, vydavateľa, jazyk a rok prvého vydania na konkrétnejšie dopyty. ID, názov článku a URL uchovávam na identifikáciu a zobrazenie zdroja.

Pri spojených záznamoch zachovávam oba zdroje bez prepisovania:

^ Údaj ^ FadedPage ^ Wikipédia ^
| Názov | title | wiki_book_title |
| Opis | description | wiki_summary |
| Autori | authors | wiki_authors |
| Rok | year | wiki_year |
| Vydavateľ | publisher | wiki_publisher |
| Tagy a žánre | tags | wiki_genres |

Pri záznamoch iba z Wikipédie vyplním spoločné polia z wiki údajov. Životopis ''author_bio'' pochádza z pôvodného HTML; wiki životopisy v tejto verzii nepoužívam.

===== 4. Indexovanie – PyLucene =====

Index vytváram v ''lucene_index.py'' cez ''IndexWriter'' a ''FSDirectory''. Používam ''StandardAnalyzer'' a ''ClassicSimilarity'' (TF-IDF). Jeden dokument predstavuje spojenú dvojicu alebo samostatný záznam. Index ''indexes/full_outer'' má 73 538 dokumentov.

==== 4.1 Schéma indexu ====

^ Polia ^ Typ a dôvod ^
| ''title'', ''authors'', ''editors'' | TextField: hľadanie slov a fráz v názve, autoroch a editoroch. |
| ''description'', ''author_bio'', ''publisher'', ''tags'' | TextField: opis, životopis, vydavateľ a tagy. |
| ''contents'' | TextField: spoločný text pôvodných údajov; pri wiki-only záznamoch ich wiki údaje. |
| ''wiki_summary'', ''wiki_plot'', ''wiki_genres'', ''wiki_authors'', ''wiki_publisher'' | TextField: wiki úvod, dej, žánre, autori a vydavateľ. |
| ''wiki'' | TextField: spoločný wiki úvod, dej a žánre. |
| ''book_id'', ''fadedpage_id'', ''wiki_id'', ''source'' | StringField: identifikátory a zdroj fadedpage/wiki/both. |
| ''title_exact'', ''author_exact'', ''tag_exact'', ''wiki_language'' | StringField: presná zhoda celej normalizovanej hodnoty. |
| ''wiki_match_status'', ''wiki_match_method'' | StringField: stav a spôsob prepojenia. |
| ''year'', ''wiki_year'' | IntPoint + StoredField: číselné filtre a zobrazenie rokov. |
| ''url'', ''wiki_sources'', ''wiki_book_title'', ''wiki_enabled'' | StoredField: odkazy, wiki názov a príznak; iba zobrazenie, bez vyhľadávania. |

''contents'', ''wiki'', ''title_exact'', ''author_exact'' a ''tag_exact'' sú indexované bez uloženia na zobrazenie. Ostatné polia sú aj uložené; chýbajúci rok nevytváram.

==== 4.2 Typy dopytov ====

Bez uvedenia poľa hľadám v ''contents'' a ''wiki'', predvolene s AND. Konzola v ''search.py'' načíta existujúci index a vypíše zoradené výsledky.

^ Typ ^ Príklad ^
| Slová / konkrétne pole | ''Arthur Conan Doyle'', ''authors:(arthur conan doyle)'' |
| Boolean | ''tags:fiction AND tags:mystery'', ''title:sea OR title:moon'', ''tags:fiction NOT tags:romance'' |
| Fráza | ''title:"The Money Moon"'' |
| Fuzzy | ''title:interpoll~1'' |
| Presný filter | ''-Author "Arthur Conan Doyle"'', ''-Tag "science fiction"'' |
| Číselný interval | ''-YearFrom 1895 -YearTo 1898'' |
| Zdroj | ''source:fadedpage'', ''source:wiki'', ''source:both'' |

Interval rokov vrátane hraníc vytváram cez ''IntPoint.newRangeQuery''. Zápis ''year:[1895 TO 1898]'' do bežného textového parsera ho nenahrádza. Pre wiki rok má Python CLI prepínač ''--wiki-year''.

===== 5. Vyhodnotenie a porovnanie =====

""" + method + '\n' + results() + """
==== Rýchlosť vyhľadávania ====

Uvádzam medián piatich meraní po jednom zahriatí. Meriam vyhľadanie a výber výsledkov, bez otvorenia indexu a spustenia Dockeru.

""" + timings() + """
Starý index bol rýchlejší pri štyroch z piatich spoločne podporovaných dopytov. Pri ''science fiction'' bol rýchlejší nový index. Kolekcie majú odlišnú veľkosť: pôvodná má 9 012 kníh, nová 73 538 dokumentov.

==== Kvalita a relevantnosť ====

""" + conclusion + """
Podklady sú v ''docs/evaluacia_google_screenshoty/''. Lokálne meranie zopakujem cez ''docker compose run --rm app python compare_sources.py''.

===== 6. GitHub a ZIP s kódom =====

""" + links

for name, text in [('konzultacia_5.txt', consult), ('odovzdanie_2.txt', submission)]:
    path = ROOT / 'docs/dokuwiki' / name
    path.write_text(text, encoding='utf-8')
    prose = '\n'.join(line for line in text.splitlines() if not line.startswith(('|', '^')))
    print(name, 'words:', len(text.split()), 'outside tables:', len(prose.split()))
