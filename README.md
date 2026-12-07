# Vinf — full outer join kníh a vyhľadávanie s AND

Semestrálny projekt: REGEX extrakcia údajov z FadedPage a Wikipédie,
spracovanie cez Apache Spark, prepojenie záznamov a konzolové vyhľadávanie
pomocou PyLucene. Vyhľadávanie zahŕňa knihy iba z FadedPage, literárne diela
iba z Wikipédie aj spojené dvojice. Samostatné články o autoroch/editoroch
sa neextrahujú ani nepripájajú. Mená autorov zostávajú metadátami knihy.

Táto verzia rozširuje pôvodný Kod11 o full outer join a predvolený operátor AND.
Veľké vstupné dáta a hotové Lucene indexy sa do Gitu neukladajú.
Aktuálny beh je dokončený; počty a výsledky sú v sekcii Evaluácia novej verzie.
Pri spustení v novom prostredí treba dáta a indexy vytvoriť podľa návodu nižšie.
Historické reporty pôvodného Kod11 sú v README označené osobitne.

## Čo obsahuje repozitár

| Súbor / priečinok | Úloha |
|---|---|
| `extractors.py`, `text_utils.py` | REGEX extrakcia a normalizácia názvov/mien |
| `spark_job.py` | Kroky `html`, `wiki` a `join` |
| `lucene_index.py`, `search.py` | Vytvorenie indexov a vyhľadávanie |
| `records.py`, `prepare.py` | Čítanie záznamov a príprava pôvodného extraktora pre Spark |
| `legacy/` | Pôvodný crawler, extraktor a indexer z prvého odovzdania |
| `tests/`, `verify.py` | Testy a generovanie syntetických ukážkových dát |
| `compare.py`, `compare_sources.py`, `summarize.py` | Porovnanie vyhľadávania, zdrojových variantov a prehľady joinu |
| `verify_real.py` | Historická kontrola pôvodného Kod11 voči Kod6 |
| `reports/` | Vybrané výsledky pôvodného behu nad celou kolekciou |
| `docs/` | [Dokumentácia konzultácií 3 a 4, v3](docs/Konzultacie_3_a_4_Kod11_v3.pdf) |

PDF a uložené referenčné reporty opisujú pôvodný Kod11 s ľavým joinom,
životopismi osôb a vyhľadávaním OR. Aktuálne pravidlá a príkazy sú v tomto README.

## Rýchle overenie bez veľkého datasetu

Potrebný je Docker s podporou Linux kontajnerov a Docker Compose.
Vo Windows používame Docker Desktop a PowerShell. Príkazy spúšťaj z koreňa
repozitára; prvé zostavenie potrebuje internet na stiahnutie závislostí.

```powershell
git clone https://github.com/FilipChromek/Vinf.git
cd Vinf
New-Item -ItemType Directory -Force input
docker compose build
docker compose run --rm app python verify.py
```

Test vytvorí 13 syntetických kníh z FadedPage a malé wiki XML, spustí Spark extrakciu
a join, vytvorí dočasný Lucene index a preverí dopyty. Testuje aj stránku
presahujúcu hranicu XML bloku, viacnásobné zhody, aliasy, wiki-only knihy,
zachovanie pôvodných údajov a AND/OR. Výsledkom joinu je 17 testovacích záznamov:
8 spojených dvojíc, 7 kníh iba z FadedPage a 2 iba z Wikipédie.
Dočasné dáta po sebe odstráni; nevytvorí
produkčný index pre príkaz `search`.

Tri testy nad pôvodnými HTML sú voliteľné: bez `input/html` sa výslovne
preskočia. Ak adresár dodáš, musí obsahovať pôvodnú kolekciu alebo aspoň
20 platných stránok vrátane `20071202.html` a `20090213.html`.
Výsledok aktuálneho testovania sa zapisuje do ignorovaného
`reports/local_tests.json`. `reports/tests.json` zostáva záznamom pôvodného
plného overenia, vrátane reálnych HTML.

PowerShell alternatíva k zostaveniu a testu:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 build
powershell -ExecutionPolicy Bypass -File .\run.ps1 test
```

## Vstupné dáta a celá pipeline

Priprav túto lokálnu štruktúru. `input/` sa do kontajnera pripája ako
`/input` iba na čítanie a celý je v `.gitignore`.

```text
input/
  html/                 pôvodné HTML stránky kníh z FadedPage
  wiki.xml              rozbalený anglický Wikipedia pages-articles dump
  old/                  voliteľné súbory z prvého odovzdania
    knihy.csv           pôvodné metadáta pre kontrolované porovnanie
    index.tsv           pôvodný vlastný index pre compare.py
```

Pôvodný experiment použil dump
`enwiki-20261101-pages-articles-multistream.xml` (približne 118 GB).
Pre uvedené príkazy ho umiestni ako `input/wiki.xml`; predvolená cesta
očakáva rozbalené XML. Zdroj dumpov: [Wikimedia Downloads](https://dumps.wikimedia.org/enwiki/).
HTML pochádzajú z [FadedPage](https://www.fadedpage.com/).

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 html
powershell -ExecutionPolicy Bypass -File .\run.ps1 wiki
powershell -ExecutionPolicy Bypass -File .\run.ps1 join
powershell -ExecutionPolicy Bypass -File .\run.ps1 index
powershell -ExecutionPolicy Bypass -File .\run.ps1 search
```

- `html` vytvorí `data/books`.
- `wiki` vytvorí `data/wiki` s literárnymi dielami a presmerovaniami.
- `join` číta tieto dve cesty, vytvorí `data/full_outer`,
  `reports/full_outer_stats.json` a `reports/full_outer_links.tsv`.
- `index` vytvorí `indexes/plain_fadedpage` (každá pôvodná kniha raz)
  a `indexes/full_outer` (všetky tri skupiny výsledkov joinu).
- `search` otvorí `indexes/full_outer`; prázdny vstup ukončí konzolu.

Ak už máš hotovú extrakciu, môžeš skopírovať adresáre `books` a `wiki`
vrátane ich súborov `part-*` pod `data/` a začať krokom `join`.
Starší wiki extrakt môže obsahovať osoby: nový join ich ignoruje.
Pôvodné obohatené záznamy Kod11 nestačia, pretože neobsahujú wiki-only diela;
treba zopakovať join z extraktov `books` a `wiki` a vytvoriť nové indexy.
Dáta ani indexy sa automaticky nestiahnu. Staré `data/enriched` a
`indexes/enriched` zostávajú zachované. Spark a indexer odmietajú prepísať existujúce výstupy; na ďalší
experiment použi nové výstupné cesty cez argumenty Python skriptov.

Ak existuje `input/old/knihy.csv`, `run.ps1 index` ho použije pre pole
`contents` v oboch indexoch. Tým sa zachová pôvodný text použitý pri
porovnaní so starým indexerom. Bez tohto CSV sa `contents` zostaví
z extrahovaných kníh; aplikácia funguje, ale nejde o identický porovnávací
vstup ako v uložených reportoch. CSV musí obsahovať všetky pôvodné ID FadedPage,
nie nové zložené ID joinu. Knihy iba z Wikipédie riadok v CSV nepotrebujú.

Spark beží lokálne cez `local[4]` s pamäťou drivera 4 GB. Docker kontajner
má limit 10 GB a 4 CPU. Viacpočítačový klaster nebol overovaný.

## Vyhľadávanie

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Query 'title:"Two People"'
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Query 'authors:christie AND tags:mystery'
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Query 'wiki_match_method:title_exact'
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Query 'source:wiki'
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Query 'source:both AND sea'
powershell -ExecutionPolicy Bypass -File .\run.ps1 search -Author 'Rafael Sabatini' -YearFrom 1915 -YearTo 1915
```

Voľný text hľadá v `contents` a `wiki` s predvoleným **AND**. Napríklad
`war tribunal` vyžaduje obidve slová v jednom výslednom dokumente, aj keď
jedno je v pôvodnom texte a druhé v wiki texte. `war OR tribunal` explicitne
povolí aspoň jedno slovo. Podporované sú
polia, frázy, `AND`/`OR`/`NOT`, fuzzy, prefixy a filtre roku, autora a tagu.
Fuzzy dopyt nemení pravidlá joinu. Rozšírené prepínače používa priamo Python:

```powershell
docker compose run --rm app python search.py --help
docker compose run --rm app python search.py "war tribunal" --similarity bm25 --limit 5
docker compose run --rm app python search.py "detective mystery" --index indexes/plain_fadedpage --plain
```

Filter `source:fadedpage` znamená iba nepripojené knihy z ľavej strany,
`source:wiki` iba nepripojené diela z pravej strany a `source:both` prienik.
Všetky výsledky s FadedPage záznamom: `(source:fadedpage OR source:both)`.
Filter rokov používa `year`; pre wiki rok prvého vydania pridaj `--wiki-year`.
V spojenom zázname pochádza `year` z FadedPage, vo wiki-only zázname z Wikipédie.

## Pravidlá full outer joinu

Pre dielo vyžadujeme presnú zhodu celého normalizovaného názvu alebo aliasu
a vhodný literárny typ článku. Autor ani rok nie sú podmienkou prijatia.
Normalizácia zjednotí veľkosť písmen, diakritiku a interpunkciu; podporuje
aj vybrané koncové dodatky, napríklad `(novel)` alebo označenie série.
Poradie slov sa zachováva; čiastočná zhoda ani pravidlo 2/3 sa nepoužíva.

Rovnako ako v Kod6 sa typ diela určuje podľa infoboxu `book`, `novel`,
`novella`, `short story`, `poem` alebo `play`. Nie je to kontrola skutočnej
wiki kategórie Books. Presmerovania sa riešia na jeden krok.

Spark používa `fullOuterJoin` nad názvovými kľúčmi. Ak tú istú dvojicu
spojí viac aliasov, ponechá ju iba raz podľa dvojice ID. Prípadný nezhodný
alias nevytvorí ďalší nepripojený záznam, ak iný alias toho istého diela
našiel zhodu. Zachovajú sa aj záznamy bez použiteľného názvového kľúča.

| Výsledok | Pole `source` | ID dokumentu | Stav |
|---|---|---|---|
| Kniha iba z FadedPage | `fadedpage` | `fp:<id>` | `unmatched` |
| Dielo iba z Wikipédie | `wiki` | `wiki:<id>` | `wiki_only` |
| Spojená dvojica | `both` | `fp:<id>:wiki:<id>` | `matched` |

Pri viacerých zhodách sa ponechajú **všetky rôzne dvojice**. Dve knihy
z FadedPage a tri wiki články s rovnakým názvovým kľúčom vytvoria šesť
spojených záznamov. Už sa nepoužíva odmietnutie `ambiguous` ani dodatočný
výber podľa autora. Výsledky preto môžu obsahovať viac riadkov tej istej
FadedPage knihy s rôznymi wiki článkami. Samotná zhoda názvu nie je dôkazom,
že ide o rovnaké dielo.

Autor ani editor nemá samostatný join a wiki životopisy sa neindexujú.
Mená z HTML zostávajú v `authors`/`editors`; mená z infoboxu diela sa ukladajú
do `wiki_authors`. Pri spojených záznamoch pôvodné údaje neprepisujeme:
wiki rok, opis a vydavateľ zostávajú oddelené v `wiki_*` poliach.
Pri wiki-only zázname pochádzajú aj základné polia názvu, autora, roku,
opisu a URL z wiki diela, lebo FadedPage záznam neexistuje.

Plný index vytvorí jeden dokument na riadok joinu. Porovnávací plain index
obsahuje iba FadedPage knihy, každú raz, bez wiki-only záznamov a obohatenia.
Počty dokumentov v týchto dvoch indexoch preto nemusia byť rovnaké.

## Evaluácia novej verzie – 7. 12. 2026

Celý beh vytvoril 73 538 dokumentov: 7 652 iba z FadedPage, 64 353 iba
z Wikipédie a 1 533 spojených dvojíc. Zachoval 9 012 pôvodných kníh
a 65 817 wiki diel. Prepojených je 1 360 rôznych FadedPage kníh
a 1 464 rôznych wiki článkov o dielach; ostatné zostávajú samostatne.

Vyhodnotenie piatich dopytov obsahuje top 5 výsledkov, posúdenie relevantnosti,
merania rýchlosti a porovnanie s Google `site:fadedpage.com` aj katalógom FadedPage:

- [Čitateľný report v PDF](docs/evaluacia/Evaluacia_5_dopytov.pdf)
- [Report v HTML](docs/evaluacia/Evaluacia_5_dopytov.html)
- [Text vo formáte DokuWiki](docs/evaluacia/Evaluacia_DokuWiki.txt)
- [Všetky výsledky a dôvody hodnotenia](docs/evaluacia/vysledky_a_hodnotenie.tsv)
- [Metriky](docs/evaluacia/metriky.tsv) a [merania rýchlosti](docs/evaluacia/merania_rychlosti.tsv)

Report uvádza aj nulové výsledky, rozdielne zadanie katalógových polí
a obmedzenia porovnania rôznych kolekcií. Nejde o všeobecný rebríček vyhľadávačov.

Doplnková evaluácia skúša ďalších sedem dopytov podľa autora, názvu,
žánru, autora s rokom a autora s intervalom rokov. Porovnáva aj bežný
fulltext s poľami a filtrami; obsahuje 128 výsledkov s odôvodneným hodnotením.

- [Doplnkové porovnanie v PDF](docs/evaluacia_dalsie_dopyty/Evaluacia_dalsie_dopyty.pdf)
- [Doplnkové porovnanie v HTML](docs/evaluacia_dalsie_dopyty/Evaluacia_dalsie_dopyty.html)
- [Doplnkový text pre DokuWiki](docs/evaluacia_dalsie_dopyty/Evaluacia_DokuWiki.txt)
- [Výsledky a hodnotenie](docs/evaluacia_dalsie_dopyty/vysledky_a_hodnotenie.tsv)

Testy ukazujú aj obmedzenia: fráza v názve pripúšťa dlhšie názvy,
rok uvedený iba v texte neprejde číselným filtrom a rozšírenie kolekcie
môže zhoršiť poradie správnej knihy pri bežnom fulltexte.

Stručné texty na vloženie do dvoch samostatných stránok DokuWiki:

- [Konzultácia 5 – Evaluácia](docs/dokuwiki/konzultacia_5.txt)
- [Odovzdanie druhej časti projektu](docs/dokuwiki/odovzdanie_2.txt)

Aktuálne porovnanie má šesť dopytov a sedem variantov v poradí **1, 3, 4, 5, 6, 2, 7**:
pôvodný index, nový index iba nad textami FadedPage, Google iba FadedPage,
nový index iba nad wiki textami, Google iba anglická Wikipédia, celý nový index
a Google nad oboma doménami cez `(site:fadedpage.com OR site:en.wikipedia.org)`.
Zdrojové varianty zahŕňajú aj spojené záznamy; wiki výsledok používa wiki URL.
Výsledky Googlu sú prepísané z 18 screenshotov dodaných používateľom.
Obrázkové bloky sa nepočítajú medzi webové výsledky. Dokumentácia obsahuje
presné lokálne aj Google dopyty a pri celom indexe a Google OR zdroj každého výsledku.
Aktuálne [podklady a hodnotenie](docs/evaluacia_google_screenshoty) obsahujú
184 výsledkov a odôvodnenie ich relevantnosti. Skrátené Google URL nie sú domýšľané.
Pôvodné automaticky získané výsledky v `docs/evaluacia_7_variantov/` zostávajú
historickým záznamom; aktuálne Google poradie nahrádzajú dodané screenshoty.
Predchádzajúce DokuWiki texty sú v `docs/dokuwiki/archiv_pred_screenshotmi/`.

Obe aktuálne DokuWiki stránky a tabuľkové podklady možno znovu vytvoriť bez siete:

```powershell
python docs/evaluacia_google_screenshoty/prepare_results.py
python docs/evaluacia_google_screenshoty/vytvor_dokumentaciu.py
```

Lokálnu časť zopakuješ bez prestavby indexu:

```powershell
docker compose run --rm app python compare_sources.py
```

Skript vytvorí `reports/evaluation_seven_20261207/local.json` a podklady
na hodnotenie. Google sa týmto príkazom nespúšťa. `contents` obsahuje pôvodné
údaje a `wiki` úvod, dej a žánre Wikipédie; ďalšie wiki polia nie sú súčasťou
tohto spoločného fulltextového poľa. Všetky nové varianty používajú ten istý
index `indexes/full_outer` a jeho IDF; zdrojový filter nepridáva skóre.

## Pôvodné výsledky a porovnanie

Vybrané reporty v Gite pochádzajú z pôvodného behu Kod11 nad celou kolekciou:

| Ukazovateľ | Hodnota |
|---|---:|
| Knihy / dokumenty v každom indexe | 9 012 |
| Prijaté prepojenia diel | 1 256 |
| Nejednoznačné prepojenia diel | 104 |
| Knihy bez pripojeného diela | 7 652 |
| Unikátne wiki články o dielach | 1 239 |
| Unikátne wiki články o osobách | 1 199 |
| Unikátne wiki články spolu | 2 438 |

`reports/comparison.tsv` obsahuje päť dopytov, štyri varianty indexu
a top 10 výsledkov (200 riadkov). Sekcia 4.5 PDF porovnáva konkrétne knihy
a ich poradie. Relevantnosť nebola ručne vyhodnotená.

Na vytvorenie nového porovnania dodaj pôvodné `input/old/index.tsv` a
`input/old/knihy.csv`, vytvor oba Lucene indexy s týmto CSV a spusti:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1 compare
```

Nový beh uloží `reports/comparison_and.tsv`, takže pôvodný OR report zostane
zachovaný. Všetky varianty vyžadujú AND: pri starom indexe porovnávací skript
filtruje dokumenty obsahujúce všetky jeho tokeny ešte pred výberom top 10;
pôvodné skórovanie nemení. Tokenizácia starého indexu a Lucene sa stále líši.
Vstupné porovnávacie dopyty sú obyčajné slová, nie Lucene syntax.
Export obsahuje aj URL a zdroj, aby sa výsledky dali neskôr ručne porovnať
s Googlom. Google sa týmto skriptom nevolá. Plný index má širšiu kolekciu
než pôvodný index, preto rozdiely nie sú iba dôsledkom skórovania.
Nové reporty sa vytvoria až spustením pipeline; historické počty neplatí
automaticky prenášať na nový dump.

**Známa hranica pravidla:** Canada od Jean Newton McIlwraith (1899)
sa pripojila ku Canada (novel) od Richarda Forda (2012). Názov a typ
vyhovujú, ale ide o rôzne diela. `reports/review_observation.json`
dokladá tento prípad; nejde o úplný ručný audit všetkých zhôd.

## Historická kontrola zachovania výsledkov Kod6

`verify_real.py` kontroluje pôvodný Kod11, nie nový full outer join.
Nepoužívaj ho na overovanie novej pipeline; na tú slúži `run.ps1 test`.
Táto kontrola závisí aj od starého správania vyhľadávania, preto ju spúšťaj
v pôvodnom priečinku Kod11 s jeho kódom a referenčnými dátami Kod6.
Bežné `join`, `index`, `search` a syntetické testy tieto referenčné dáta nepotrebujú.

## Pôvodný crawler

`legacy/crawler4.py` je zachovaný kód z prvého odovzdania. Nie je súčasťou
automatickej Spark pipeline ani testu. Pri samostatnom použití potrebuje
Python balík `requests` a pracovný priečinok `html`. Veľké stiahnuté
súbory zostávajú mimo Gitu; pre novú pipeline sa HTML ukladajú do `input/html`.
