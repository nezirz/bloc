# bloc 0.2.0 — Blood Lines of Code

[Read the Flutter benchmark](benchmarks/bloc-vs-cloc.md) · [Reproduce the comparison](benchmarks/README.md) · [Raw data](benchmarks/results/runs.csv)

Broji fajlove, prazne linije, komentare i kod po programskom jeziku. Izvršni program je napisan u Bloodu. Za pokretanje ne treba Perl, Python niti instaliran cloc. Git opcije zahtijevaju lokalni Git.

```sh
bloc .
bloc src tests --by-file
bloc --json --by-file-by-lang --out=report.json .
bloc --include-ext=py,js,ts --exclude-dir=vendor,dist .
bloc --match-f='\.test\.ts$' src
bloc --ignore-regex='Python|^import ' .
bloc --vcs=git .
bloc --git HEAD
bloc --git --diff HEAD~1 HEAD
bloc --diff old/ new/
bloc sources.tar.gz
printf '# comment\nprint(1)\n' | bloc --stdin-name=example.py -
bloc --show-lang
bloc --show-ext=ts
bloc --explain=Python
bloc --help
```

## Pravila

- Svaka fizička linija pripada jednoj kategoriji. Kod ima prednost nad komentarom. Prazne linije unutar blok komentara ostaju prazne. Podržani su LF, CRLF, CR, UTF-8 BOM i posljednja linija bez novog reda.
- Katalog sadrži 418 jezika i formata te 1.022 ekstenzije. Prepoznavanje koristi imena, složene ekstenzije, sadržaj i shebang. Ekstenzije razlikuju velika i mala slova. Opcija `--ignore-case-ext` koristi mala slova. `--force-lang=Python,custom` određuje jezik za posebnu ekstenziju.
- Podrazumijevano se preskaču prazni fajlovi, nepoznati formati, binarni fajlovi s NUL bajtom i duplikati po sadržaju (BLAKE3). Pri obilasku jednog direktorija od identičnih fajlova zadržava se leksikografski posljednja prepoznata putanja. Za sve kopije koristi `--skip-uniqueness`. Neprimjereno je koristiti taj prekidač samo kod jednog alata pri poređenju.
- Direktoriji .git, .hg, .svn, .blood, .toolchain i .browser-profile se preskaču pri obilasku. Za uključivanje node_modules, target, .venv i __pycache__ koristi `--include-deps`. Za praćene Git fajlove koristi `--vcs=git`. Uobičajeni obilazak ne čita .gitignore.
- Simbolički linkovi na fajlove se prate. Za linkove na poddirektorije koristi `--follow-links`. Pri obilasku je granica 100 MiB po fajlu, podesiva cijelim brojem uz `--max-file-size`.
- Python docstringovi se po pravilu računaju kao komentari. Prekidač `--docstring-as-code` ih računa kao kod. Pravila prate filtere cloc-a i mogu se razlikovati od sintakse jezika. Primjer je `/*` u stringu, koji može otvoriti komentar preko više linija. Za zaštitu stringova u jezicima poput C-a, Go-a i Groovyja koristi `--strip-str-comments`. Ova opcija zavisi od jezika. Python filter i dalje računa linije s `/*` ili `*/` kao komentare, čak i u glob izrazima.
- Opcije `--include-content`, `--exclude-content`, `--match-f`, `--not-match-f`, `--match-d`, `--not-match-d` i `--ignore-regex` koriste Blood regex PCRE podskup. Za ignorisanje linija može se ponoviti `--ignore-regex='Jezik1,Jezik2|izraz'` ili koristiti * za sve jezike.
- ZIP, TAR, TAR.GZ i TGZ se zadaju izravno kao argument. Arhive se čitaju u memoriji bez raspakivanja na disk, do 256 MiB po arhivi i raspakovanom sadržaju, uz dodatne granice Blood biblioteka. Ugniježđene arhive se ne obrađuju.

## Izvještaji

Tekst, JSON, XML, YAML, CSV, Markdown i SQL za SQLite. Koristi `--by-file`, `--by-file-by-lang`, `--total`, `--percent`, `--by-percent=cmb` ili `--3` za procjenu ekvivalenta u jezicima treće generacije. Faktor je 1 kad nema izvorne vrijednosti. `--quiet`, `--hide-rate` i `--sum-one` odgovaraju zadanom prikazu. Izvještaji ne sadrže podatke o brzini.

```sh
bloc --csv --csv-delimiter=';' --out=counts.csv src
bloc --sql=counts.sql --sql-project=demo src
bloc --counted=counted.txt --ignored=ignored.txt src
bloc --strip-comments=code --strip-code=comments --original-dir src/main.c
```

Izlazni izvještaji zamjenjuju sadržaj navedenog fajla. Za izdvojeni kod i komentare alat pravi **nove** fajlove s navedenim sufiksom i odbija prepisivanje. Miješane linije ostaju cijele u kodu. Izdvajanje podržava lokalne fajlove i direktorije.

`--diff` koristi relativne putanje i Myersov algoritam za poređenje koda i komentara po kategoriji. Podržava tekst i JSON, `--by-file`, `--ignore-case` i `--ignore-whitespace`. Drži oba skupa linija u memoriji. Preimenovanja, raspored praznih linija i razvrstavanje izmjena mogu se razlikovati od cloc-a. Git revizije se čitaju bez checkouta.

Izlazni kod 0 označava uspjeh, 1 grešku čitanja ili pisanja, a 2 neispravne argumente ili listu putanja.

## Izgradnja i testiranje

Testirano uz [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26). Zavisnosti regex, zip i tar zaključane su u package.lock. Iz korijena projekta može se koristiti lokalni kompajler.

```sh
export PATH="$PWD/.toolchain:$PATH"
blood pkg fetch
blood check
blood lint
blood test --release
blood build --release -o bloc
python3 tools/test_cli.py ./bloc
```

## Kompatibilnost sa cloc 2.13

Na [referentnom skupu cloc 2.13](https://github.com/AlDanial/cloc/tree/c06fce0ed268ec2a497e7997b5bd33422445cf62/tests/inputs) provjeravaju se skup putanja, jezik, broj praznih linija, komentara i koda za svaki fajl te ukupni zbirovi. [Rezultati provjere](compatibility.txt) dobijeni su lokalno na macOS-u.

| Način brojanja | Potpuno podudaranje |
| --- | ---: |
| Zadano uklanjanje duplikata | 454/454 |
| Sve kopije uz `--skip-uniqueness` | 532/532 |
| Sve kopije uz `--strip-str-comments` | 532/532 |
| Sve kopije uz `--docstring-as-code` | 532/532 |
| Sve kopije uz `--only-count-files` | 532/532 |

```sh
python3 tools/compare.py .toolchain/cloc ./bloc --strict --matrix
```

Prvi argument je putanja do lokalnog repozitorija cloc na reviziji `c06fce0ed268ec2a497e7997b5bd33422445cf62`. Skripta zahtijeva Perl za referentni program. Bez opcije `--matrix` provjerava samo sve kopije. Opcija `--strict` vraća grešku za razlike u putanjama, pojedinačnim brojevima ili zbiru.

Podudaranje obuhvata ovih pet provjera. Ono ne garantuje identičnu klasifikaciju svake pojedinačne linije, svih jezika i svih mogućih ulaza. Izlazna zaglavlja i opcije se razlikuju. Nisu implementirani svi formati arhiva, učitavanje vlastitih definicija jezika, paralelna obrada ni sabiranje postojećih izvještaja.

## Porijeklo kataloga

[tools/catalog.py](tools/catalog.py) generiše catalog.blood iz izlaza `cloc --write-lang-def-incl-dup` i dodatnih pravila. Za regenerisanje pokreni `python3 tools/catalog.py .toolchain/cloc/cloc`. Izvorni podaci [cloc](https://github.com/AlDanial/cloc) © 2006–2026 Al Danial, GPL-2.0-or-later. Licenca je priložena u [COPYING](COPYING).
