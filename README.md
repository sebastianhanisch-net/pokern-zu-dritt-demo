# Pokern zu dritt: was bleibt vom Gleichgewicht? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-pokern-zu-dritt-demo.streamlit.app/)**

Stück der Linie **Spiele mit verdeckter Information** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ausgangspunkt ist die
[verdeckte-information-demo](https://github.com/sebastian-hanisch/verdeckte-information-demo) (Kuhn-Poker zu zweit, CFR). Alles davor setzt zwei Spieler voraus; dieses Stück nimmt
den dritten dazu. Vehikel ist **Kuhn-Poker zu dritt**: vier Karten, je eine pro Sitz, ein Einsatz. Es ist eine Miniatur und zeigt nur die Idee hinter Fragen, die bei
Pokerprogrammen für sechs Spieler wie Pluribus auftreten.

## Warum dieses Problem

Zu zweit, wenn einer gewinnt, was der andere verliert, ist ein Gleichgewicht ein fester Rat: Wer seine Strategie daraus spielt, kann dabei nicht schlechter fahren, egal welche
Gleichgewichtsstrategie der andere spielt. **Mit drei Spielern gibt es weiterhin Gleichgewichte, aber sie passen nicht immer zusammen:** Nimmt jeder Sitz seine Strategie
aus einem anderen Rechenlauf, kann sich für einen das Abweichen lohnen. Die Kernfrage: *Was bleibt vom Gleichgewicht bei drei Spielern?*

## Modell

Vier Karten 1 bis 4, jeder der drei Sitze bekommt eine andere (24 Austeilungen, gleich wahrscheinlich), jeder zahlt 1 ein. Reihum ab Sitz 1 schiebt man oder setzt 1; nach einem
Setzen passen die beiden anderen nacheinander oder gehen mit; schieben alle, gewinnt die höchste Karte. Je Sitz 16 Informationsmengen (eigene Karte und bisheriger Verlauf), zusammen
48. Eine **Strategie** gibt für jede die Wahrscheinlichkeit zu setzen (oder mitzugehen) an. Der **Gewinn durch Abweichen** eines Sitzes ist der Wert seiner besten Antwort auf die
beiden anderen minus sein Wert jetzt, in Chips je Hand; ein Gleichgewicht hat dort bei allen drei Sitzen null. Die Formeln stehen in der App im Ausklapper „📐 Mathematische Formulierung“.
Regeln und Familie der Gleichgewichte nach Szafron, Gibson und Sturtevant (AAMAS 2013).

## Methodik

* **Läufe:** CFR⁺ (abwechselnd, gekappte Regrets, linear gewichtete Durchschnittsstrategie, 3000 Schritte, Zufallsstart mit SplitMix64), acht Läufe mit den Zufalls-Seeds 1 bis 8.
  Weitere Läufe 9 bis 48 zeigen, wie sehr die Zahlen an der Auswahl hängen. Alle Läufe liegen vorgerechnet in `data/tables.json` (`tools/make_grid.py`).
  Für drei Spieler gibt es keine Garantie, dass das Verfahren an ein Gleichgewicht herankommt.
* **Mischungen:** Sitz 1, 2 und 3 nehmen ihre Strategie aus je einem Lauf, 8·8·8 = 512 Kombinationen, davon 8 aus einem einzigen Lauf.
* **Beste Antwort:** je Informationsmenge von den späten Lagen zu den frühen; geprüft gegen die Aufzählung aller 2¹⁶ reinen Strategien eines Sitzes.
* **Zu zweit:** dasselbe mit Kuhn zu zweit (drei Karten) und dem Code der Wurzeldemo, 8 Läufe, 64 Kombinationen.

## Befunde (gemessen, keine Behauptungen)

Alle Beträge in Chips je Hand (Einsatz 1); je Kombination zählt der größte Gewinn eines Sitzes. Die Zahlen gelten für die genannten Läufe.

| Frage | Befund | Test |
|---|---|---|
| Sind die einzelnen Läufe Gleichgewichte? | Alle acht Läufe: kein Sitz gewinnt durch Abweichen mehr als 0,0001. | `test_claims.py` |
| Passen die Läufe zusammen? | 504 gemischte Kombinationen der Läufe 1 bis 8: Median 0,009; in 45 % über 0,01; in 24 % höchstens 0,001; höchstens 0,142 (Läufe 8 / 3 / 6). | `test_claims.py` |
| Wer profitiert? | In allen 227 gemischten Kombinationen mit mehr als 0,01 ist es Sitz 1, der am meisten gewinnt. Sitz 2 und 3 gewinnen in keiner Kombination mehr als 0,005. | `test_claims.py` |
| Hängt das an den acht Läufen? | Sechs Gruppen zu je acht Läufen (1–8, 9–16, …, 41–48): Median 0,008 bis 0,015; Anteil über 0,01 zwischen 40 % und 54 %; größter Fall 0,094 bis 0,146. In jeder Gruppe liegt Sitz 1 in allen Fällen über 0,01 vorn. | `test_claims.py` |
| Und zu zweit? | Alle 64 Kombinationen höchstens 0,0003, wie ein Lauf allein. Das folgt aus der Rechnung: Der Gewinn einer Mischung ist höchstens die Summe dessen, was die zwei Strategien jeweils allein offenlassen. | `test_claims.py`, `test_oracle_pokern_zu_dritt.py` |
| Warum gerade Sitz 1? | Sitz 1 setzt am Anfang in den acht Läufen praktisch nie (mit jeder Karte unter 0,1 %). Sitz 2 und 3 halten ihn davon ab, indem sie mit der 3 oft genug, aber nicht zu oft mitgehen (die acht Läufe teilen das verschieden auf: b32 von 0,00 bis 0,46). Mit b32 (Sitz 2) und c33 (Sitz 3) muss die Summe in einem Fenster von 1/2 bis 1/2 + 3/4·(b11 + b21) + max(b11, b21)/4 liegen (b11, b21: wie oft Sitz 2 nach dem Schieben von Sitz 1 mit der 1 bzw. 2 setzt). Alle 227 Fälle über 0,01 liegen außerhalb: 176 darunter (Bluff mit 1 und 2 lohnt), 51 darüber (Setzen mit der 4 lohnt). | `test_claims.py` |
| Wie genau sind die Formeln? | Unterhalb gewinnt Sitz 1 nach der Formel (1 − 2·Summe)/6, oberhalb (Summe − Obergrenze)/12. Verschiebt man in Strategien der Familie (c11 = 0) nur b32 und c33, ist das exakt; bei den 512 Kombinationen der Läufe weicht es höchstens um 0,008 ab. Liegt die Summe im Fenster, gewinnt Sitz 1 höchstens 0,004. | `test_claims.py`, `test_oracle_pokern_zu_dritt.py` |
| Wo liegen die Läufe? | Alle acht erfüllen näherungsweise (auf 0,01) die Bedingungen einer Teilfamilie der Quelle: vier mit c11 = 0 (Läufe 1, 2, 5, 6), vier mit c11 = 1/2 (Läufe 3, 4, 7, 8); ihre Werte stimmen mit den Formeln auf 0,0001. | `test_claims.py` |
| Verschiedene Werte trotz Gleichgewicht | Sitz 3 erhält zwischen 0,044 und 0,049, Sitz 1 zwischen −0,028 und −0,023, Sitz 2 jedes Mal −0,021 (= −1/48): Sitz 2 verschiebt Geld zwischen den beiden anderen. | `test_claims.py` |
| Fall aus der Quelle | Mischung der Tabelle 4 (Szafron u. a., S. 5): Werte −1/48, −1/32, 5/96; Sitz 1 gewinnt durch Setzen mit der 1 und der 2 zusammen 1/12 (in der Quelle nicht genannt), Sitz 2 1/96 (so auch die Quelle). | `test_claims.py`, `test_oracle_pokern_zu_dritt.py` |

## Ehrliche Grenzen

* Ein sehr kleines Spiel; wie weit sich die Befunde auf große Spiele übertragen, zeigt die Demo nicht.
* Die Höhe der Gewinne hängt an den gewählten Läufen; die Voreinstellung (Läufe 1 / 2 / 3) zeigt nur einen kleinen Gewinn (0,004).
* Die Formeln für die Obergrenze sind aus der Familie der Quelle abgeleitet; ob es Gleichgewichte außerhalb der Familie gibt, ist nach der Quelle offen.
* Die acht wählbaren Läufe sind Gleichgewichte nur bis auf 0,0001 (alle 48 bis auf 0,00015).
* Pluribus (Brown und Sandholm 2019) spielt zu sechst No-Limit-Hold'em; die App nennt dessen Ergebnis nur zur Einordnung, nicht als Ergebnis dieser Demo.
* Teamspiele (zwei gegen einen) gehören nicht in diese Linie.

## Befunde und Korrekturen gegenüber dem Plan

* Die Kernzahlen der Vormessung sind mit dem Code der Demo wiedergefunden (Median 0,009, 45 %, höchstens 0,142, Sitz 1 in 227 von 227).
* Die Vermutung zu Sitz 1 hält, aber nicht nur auf einer Seite: Nicht nur eine zu kleine Summe b32 + c33 lohnt den Bluff, auch eine zu große lohnt das Setzen mit der 4 (51 der 227 Fälle).
* „Gemischte Läufe sind zu zweit nie schlechter als die Teile“ stimmt für die Lücke zum Spielwert, nicht wörtlich für den Gewinn durch Abweichen (gemischt 0,00027 gegen 0,00026
  aus einem Lauf). Die Aussage lautet deshalb: höchstens die Summe der Lücken der beiden Strategien.
* Neu: die Kennzahlen für fünf weitere Gruppen von Läufen, die Einordnung der Läufe in die Teilfamilien und die Ansicht zur Summe b32 + c33.
* Beim Gegenlesen des Plans ergaben acht Läufe mit anderer Zufallsquelle einen Median von 0,004 und höchstens 0,086. Unsere fünf zusätzlichen Gruppen (Seeds 9 bis 48) liegen mit
  Median 0,008 bis 0,015 und höchstens 0,094 bis 0,146 darüber. Beides zusammen heißt: Die Höhe hängt an den Läufen; die Demo nennt deshalb immer die Läufe dazu.

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
```

Testzahl: 115.

* **Orakel** (`test_oracle_pokern_zu_dritt.py`): eigene Spielregeln und Rekursion, Aufzählung aller 2¹⁶ reinen Strategien, Familie und Formel in Brüchen, CFR⁺ unabhängig nachgebaut (ein
  Schritt in Brüchen, 20 Schritte in Gleitkomma), Spielwert zu zweit als LP.
* **Zahlen** (`test_claims.py`): die Messzahlen dieser Seite (ohne die Gegenlese-Zahlen 0,004 und 0,086 aus der Planung); **Verdikte** (`test_verdicts.py`); **Läufe neu gerechnet** als Band (`test_runs.py`).
* **Oberfläche, Presets, Layout, Footer, Randfälle, Kopien, Neuladen, Laufzeit-Importe.**

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `pzd_spiel.py` | Kuhn zu dritt: Baum, Bewertung, beste Antwort (numpy, auch in Brüchen) |
| `pzd_cfr3.py` | CFR⁺ für drei Spieler |
| `pzd_familie.py` | Gleichgewichtsfamilie und Tabelle 4 der Quelle in Brüchen |
| `pzd_zwei.py` | Gegenprobe zu zweit |
| `pzd_data.py`, `data/tables.json` | vorgerechnete Läufe |
| `pzd_evaluation.py` | Kennzahlen und Verdikte |
| `pzd_visualization.py`, `pzd_layout.py`, `pzd_presets.py`, `pzd_constants.py`, `pzd_pdf_export.py` | Abbildungen, Kopf, Presets, Konstanten, PDF |
| `pzd_games.py`, `pzd_tree.py`, `pzd_cfr.py`, `pzd_rng.py`, `pzd_strategy.py` | wörtliche Kopien aus der Wurzeldemo (`tests/test_copies.py`) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/make_grid.py` | rechnet die Läufe vor |
| `.github/workflows/tests.yml`, `.streamlit/config.toml`, `requirements*.txt` | CI, Einstellungen, Pakete |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

* Größere Spiele oder mehr als drei Spieler; Sampling statt voller Durchläufe (siehe [Ziehen statt durchrechnen](https://sebastianhanisch-ziehen-statt-rechnen-demo.streamlit.app/)).
* Andere Lösungsbegriffe (korreliertes Gleichgewicht: [korreliert-demo](https://sebastianhanisch-korreliert-demo.streamlit.app/), Lernen mit vielen Spielern in Normalform: [noregret-demo](https://sebastianhanisch-noregret-demo.streamlit.app/)).
* Das Ausnutzen bekannter Gegner (siehe [Den Schwachen ausnutzen](https://sebastianhanisch-gegner-ausnutzen-demo.streamlit.app/)).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2. Die CI läuft mit Python 3.12.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
