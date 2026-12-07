# Porovnanie podľa dodaných screenshotov

Aktuálne texty pre DokuWiki:

- [Konzultácia 5](../dokuwiki/konzultacia_5.txt)
- [Odovzdanie druhej časti](../dokuwiki/odovzdanie_2.txt)

Poradie stĺpcov je **1, 3, 4, 5, 6, 2, 7**. Pre šesť dopytov uvádzame
prvých päť výsledkov v siedmich variantoch, spolu 184 vrátených položiek.
Pri celom indexe a Google OR je pri každom výsledku uvedený zdroj.

## Podklady

- `google_screenshoty.json`: prepis 18 screenshotov v poradí príloh;
  prvých šesť je FadedPage, ďalších šesť Wikipédia a posledných šesť Google OR.
  Obrázkové bloky ani odkazy v nich nie sú započítané.
- `podklady.json`: screenshotové výsledky spojené s nezmeneným lokálnym meraním
  zo 7. 12. 2026. Čas vytvorenia screenshotov nie je známy.
- `vysledky_a_hodnotenie.tsv`: poradie, názov, zdroj, presný dopyt, relevantnosť
  a jej zdôvodnenie pre každý výsledok.
- `metriky.tsv`: počty relevantných a vrátených výsledkov a lokálne časy.

Google URL sú na screenshotoch skrátené, preto ich ponechávame prázdne.
Domény a poradie sú viditeľné. Názvy s tromi bodkami zostali skrátené podľa
screenshotu. Pri PDF je samostatne uvedený formát. Označenie zdroja znamená
pôvod záznamu, nie zistenie, ktoré pole prispelo ku skóre.

## Hodnotenie

Relevantné sú konkrétne diela zodpovedajúce autorovi, názvu, žánru alebo postave.
Pri Wellsovi ide o jeho pôvodné diela z rokov 1895–1898. Všeobecné články,
biografie, bibliografie, filmové a televízne spracovania či obrázky sa nepočítajú.
Tieto stránky môžu byť užitočné pri inom vyhľadávacom zámere.

Karta knihy a jej PDF sú relevantné, hoci ide o tú istú knihu.
`Downloads for The Money Moon` je štatistika sťahovania; v predchádzajúcich
overených podkladoch má adresu `download-trend-chart.php?pid=20141039`.
Nepočítame ju ako kartu alebo text knihy.

Tabuľky uvádzajú relevantné/vrátené položky. `precision_at_5` v TSV delí počet
relevantných výsledkov piatimi aj pri menšom počte výsledkov;
`precision_returned` delí skutočne vráteným počtom. Nepodporovaný Wellsov
dopyt v starom indexe nemá vypočítané skóre. Lokálne výsledky sú bez duplicitných
URL, Google zachováva všetky zobrazené webové položky.

## Opätovné vytvorenie

Z koreňa repozitára, iba so štandardným Pythonom:

```powershell
python docs/evaluacia_google_screenshoty/prepare_results.py
python docs/evaluacia_google_screenshoty/vytvor_dokumentaciu.py
```

Prvý skript používa ručný prepis screenshotov a lokálne výsledky zo staršieho
reportu. Druhý vytvorí oba aktuálne DokuWiki texty. Ani jeden nespúšťa Google
alebo nemení index. Nové lokálne meranie spúšťa `compare_sources.py` podľa
hlavného README.
