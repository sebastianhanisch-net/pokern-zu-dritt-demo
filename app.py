"""Pokern zu dritt: was bleibt vom Gleichgewicht? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Kuhn-Poker zu dritt: jeder Sitz nimmt seine Strategie aus einem anderen Rechenlauf. Gemessen wird, wie viel ein Sitz durch Abweichen gewinnt. Zum Vergleich dasselbe zu
zweit, dazu ein Fall aus der Literatur.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import math
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas  # noqa: F401  (vor Plotly laden: beim Kaltstart sah Plotly sonst ein halb geladenes pandas)
import streamlit as st

import pzd_constants as C
import pzd_data as D
import pzd_evaluation as ev
import pzd_familie as M
from pzd_evaluation import de, percent
from pzd_layout import dunkles_design, kopf_css
from pzd_pdf_export import bericht
from pzd_presets import bounds, init_session_state_defaults, load_permalink_settings, sidebar_presets, sync_query_params
from pzd_visualization import build_gains, build_shares, build_split

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

TITEL = "Pokern zu dritt: was bleibt vom Gleichgewicht?"

st.set_page_config(page_title=f"{TITEL} – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _ueberblick():
    o = ev.overview()
    two = ev.two_stats()
    return ev.stats(o), ev.shares(o.largest), ev.shares(two.all_gains), two, float(o.largest.max()), float(o.gains[:, 1:].max())


@st.cache_data(show_spinner=False)
def _gruppen():
    return ev.group_stats()


@st.cache_data(show_spinner=False)
def _paare(run1):
    return ev.pairs(run1), ev.explanation()


@st.cache_data(show_spinner=False)
def _laeufe():
    return [ev.run_params(seed) for seed in C.RUNS_MAIN]


@st.cache_data(show_spinner=False)
def _tabelle_vier():
    values, gains = M.table_four_gains()
    return values, gains, M.single_moves(0)


def _bruch(x) -> str:
    return str(x).replace("-", "−")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in pzd_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(f"🧩 {TITEL}")
st.markdown(
    """
Zu zweit, wenn einer gewinnt, was der andere verliert, ist ein **Gleichgewicht** ein fester Rat: Spielt man seine Strategie daraus, kann der andere nichts Zusätzliches holen.
**Zu dritt** gibt es immer noch Gleichgewichte, aber sie **passen nicht immer zusammen**: Nimmt jeder Sitz seine Strategie aus einem anderen Rechenlauf, kann sich für einen
das Abweichen lohnen. Hier sehen Sie das an einem sehr kleinen Poker: drei Sitze, vier Karten, ein Einsatz.

Weiter unten: **Warum gerade Sitz 1**, **alle Kombinationen** im Vergleich zu zweit, **ein Fall aus der Literatur**, **Pluribus** und die Ausklapper
**⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert Pokern zu dritt", expanded=True):
    st.markdown(
        """
1. **Das Spiel (Kuhn-Poker zu dritt):** Vier Karten 1 bis 4, jeder der drei Sitze bekommt eine andere. Jeder zahlt 1 Chip ein. Reihum schiebt man oder setzt 1 Chip; wer
   auf ein Setzen nicht mitgehen will, passt. Die höchste verbleibende Karte gewinnt den Topf.
2. **Strategie:** für jede eigene Karte und jeden bisherigen Verlauf die Wahrscheinlichkeit, zu setzen (oder mitzugehen).
3. **Gewinn durch Abweichen:** Wie viel holt ein Sitz zusätzlich, wenn er als einziger seine beste Antwort auf die beiden anderen spielt? Bei einem **Gleichgewicht** ist das
   bei allen drei Sitzen null. Alle Beträge sind **Chips je Hand**.
4. **Die Läufe:** Acht Mal wurde dasselbe Verfahren (CFR⁺, 3000 Schritte) mit anderem Zufallsstart gerechnet. Jeder Lauf für sich kommt bis auf 0,0001 an ein Gleichgewicht heran.
   Sie wählen für jeden Sitz, aus welchem Lauf seine Strategie kommt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Woher jeder Sitz seine Strategie nimmt**")
    r1 = st.slider("Sitz 1 aus Lauf", *bounds("run1_slider"), key="run1_slider", help="Lauf k ist die Rechnung mit Zufalls-Seed k.")
    r2 = st.slider("Sitz 2 aus Lauf", *bounds("run2_slider"), key="run2_slider", help="Lauf k ist die Rechnung mit Zufalls-Seed k.")
    r3 = st.slider("Sitz 3 aus Lauf", *bounds("run3_slider"), key="run3_slider", help="Lauf k ist die Rechnung mit Zufalls-Seed k.")

sync_query_params({"run1_slider": int(r1), "run2_slider": int(r2), "run3_slider": int(r3)})

settings = ev.Settings(int(r1), int(r2), int(r3))
a = _analyse(settings)
s, anteile3, anteile2, zwei, groesster, andere = _ueberblick()

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: Gewinn durch Abweichen")
for col, seat in zip(st.columns(3), range(3)):
    col.metric(f"Sitz {seat + 1} (Lauf {a.runs[seat]})", de(a.gains[seat], 4), help="Gewinn durch Abweichen, Chips je Hand")
st.plotly_chart(build_gains(a.gains, groesster), width="stretch", key="gains_chart")
st.caption(
    "Beträge in Chips je Hand. Die Höhe der Achse ist bei jeder Mischung dieselbe (größter Wert über alle 512 Kombinationen). "
    f"Wert je Sitz in dieser Mischung: Sitz 1 {de(a.values[0])}, Sitz 2 {de(a.values[1])}, Sitz 3 {de(a.values[2])} (die drei Werte ergeben zusammen null)."
)

if st.button("📄 PDF-Bericht erstellen"):
    st.session_state["pdf"] = (
        a.runs,
        bericht(
            TITEL,
            [("Sitz 1 aus Lauf", a.runs[0]), ("Sitz 2 aus Lauf", a.runs[1]), ("Sitz 3 aus Lauf", a.runs[2])]
            + [(f"Gewinn durch Abweichen Sitz {i + 1}", f"{de(a.gains[i], 5)} Chips je Hand") for i in range(3)]
            + [(f"Wert Sitz {i + 1}", f"{de(a.values[i], 5)} Chips je Hand") for i in range(3)],
            ev.verdict_mix(a)[1],
        ),
    )
pdf = st.session_state.get("pdf")
if pdf and pdf[0] == a.runs:
    st.download_button("PDF herunterladen", data=pdf[1], file_name=f"pokern-zu-dritt-{a.runs[0]}{a.runs[1]}{a.runs[2]}.pdf", mime="application/pdf")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Lohnt sich in dieser Mischung das Abweichen?")
kind, text = ev.verdict_mix(a)
getattr(st, kind)(text)

# --- Warum Sitz 1 --------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔍 Warum gerade Sitz 1?")
paare, erklaerung = _paare(int(r1))
st.markdown(
    f"""
In den acht Läufen setzt Sitz 1 am Anfang **praktisch nie** (mit jeder Karte in weniger als 0,1 % der Fälle): er schiebt. Dass sich Setzen für ihn nicht lohnt, stellen
**Sitz 2 und Sitz 3 gemeinsam** sicher. Entscheidend ist, wie oft sie mit der 3 mitgehen. In der Schreibweise der Quelle (siehe unten): **b32** ist die Wahrscheinlichkeit, mit
der Sitz 2 nach dem Setzen von Sitz 1 mit der 3 mitgeht, **c33** die von Sitz 3, wenn Sitz 2 gepasst hat. Die Summe muss in einem **Fenster** liegen:

* **mindestens 1/2**, sonst lohnt sich für Sitz 1 der **Bluff** mit der 1 und der 2: er gewinnt dann (1 − 2·(b32 + c33))/6 Chips je Hand;
* **höchstens eine Obergrenze** (nach der Quelle 1/2 + 3/4·(b11 + b21) + max(b11, b21)/4, mit b11 und b21 = wie oft Sitz 2 nach dem Schieben von Sitz 1 mit der 1 bzw. der 2 setzt), sonst lohnt sich für
  Sitz 1 das Setzen mit der **4**, weil es oft genug bezahlt wird.

Wie die beiden die Summe aufteilen, ist innerhalb der Grenzen frei, und die Läufe teilen sie sehr verschieden auf. Nimmt man b32 aus einem Lauf und c33 aus einem anderen, kann die Summe
aus dem Fenster fallen. In den 512 Kombinationen: **{erklaerung.n_outside} von {erklaerung.n_over_clear}** Fällen, in denen Sitz 1 mehr als 0,01 gewinnt, liegen außerhalb
({erklaerung.n_bluff} darunter, {erklaerung.n_value} darüber). Die Formeln sind für die Familie der Quelle abgeleitet; für die Mischungen der Läufe sind sie eine Näherung und weichen höchstens um
{de(math.ceil(1000 * erklaerung.max_error) / 1000)} Chips von der Messung ab, und wenn die Summe im Fenster liegt, gewinnt Sitz 1 höchstens {de(erklaerung.max_gain_inside)}.
"""
)
kind, text = ev.verdict_explanation(a)
getattr(st, kind)(text)
st.plotly_chart(build_split(paare, a.runs[1], a.runs[2]), width="stretch", key="split_chart")
st.caption(
    f"Jeder Punkt ist ein Paar (Lauf für Sitz 2, Lauf für Sitz 3), 64 Stück; Sitz 1 aus Lauf {a.runs[0]}. Der schwarze Ring ist Ihre Mischung. "
    "Die gestrichelte Linie ist die Formel für eine Summe unter 1/2."
)

# --- Überblick -----------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Alle Kombinationen: zu dritt gegen zu zweit")
st.markdown(
    "Zu dritt gibt es aus den acht Läufen 8·8·8 = 512 Kombinationen, davon 8 aus einem Lauf. Zum Vergleich dasselbe Spiel zu zweit (drei Karten), acht Läufe, 8·8 = 64 Kombinationen. "
    "Gezählt wird je Kombination der **größte** Gewinn eines Sitzes."
)
st.plotly_chart(build_shares(anteile3, anteile2, ["bis 0,001", "0,001 bis 0,01", "0,01 bis 0,05", "0,05 bis 0,1", "über 0,1"]), width="stretch", key="shares_chart")
kind, text = ev.verdict_overview(s)
getattr(st, kind)(text)
st.caption(f"Sitz 2 und Sitz 3 gewinnen in keiner der 512 Kombinationen mehr als {de(andere)} Chips.")
kind, text = ev.verdict_two(zwei)
getattr(st, kind)(text)
st.markdown(
    """
**Warum geht das zu zweit nicht schief?** Das folgt aus der Rechnung, nicht nur aus der Messung. Zu zweit, wenn einer gewinnt, was der andere verliert, hängt das, was ein
Sitz offenlässt, nur von seiner eigenen Strategie ab: nämlich wie viel der andere mit der besten Antwort über den Spielwert hinaus holt. Mischt man zwei Läufe, kann
niemand mehr gewinnen als die Summe dessen, was diese beiden Strategien jeweils allein offenlassen. Zu dritt gibt es keine solche feste Größe: Ein Sitz hat nicht *einen*
Gegner, und was er bekommt, hängt davon ab, wie die beiden anderen zusammenspielen.
"""
)

# --- Abhängigkeit von den Läufen -----------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🔬 Wie sehr hängt das an den Läufen?")
st.markdown("Dieselben Zahlen mit anderen acht Läufen (je 512 Kombinationen). Lauf 1 bis 8 ist die Gruppe, aus der Sie oben wählen.")
rows = _gruppen()
st.markdown(
    "| Läufe (Zufalls-Seeds) | Median gemischt | Anteil über 0,01 | größter Fall | Mischungen über 0,01, bei denen Sitz 1 vorn liegt |\n|---|---|---|---|---|\n"
    + "\n".join(
        f"| {g[0]} bis {g[-1]} | {de(r.median)} | {percent(r.share_over_clear)} | {de(r.largest)} | {r.n_over_clear_seat1} von {r.n_over_clear} |"
        for g, r in zip(C.RUN_GROUPS, rows)
    )
)
kind, text = ev.verdict_groups(rows)
getattr(st, kind)(text)

# --- Fall aus der Quelle -------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("📜 Ein Fall aus der Quelle (von Hand nachrechenbar)")
values, gains4, moves = _tabelle_vier()
st.markdown(
    f"""
Szafron, Gibson und Sturtevant (2013, S. 3 und 4) beschreiben eine ganze **Familie von Gleichgewichten** dieses Spiels. Alle haben die Werte −κ·(1/2 + β), −κ/2 und
κ·(1 + β) mit κ = 1/24; β ist eine Setzwahrscheinlichkeit von Sitz 2 zwischen 0 und 1/4. Sitz 2 kann damit Geld von Sitz 1 zu Sitz 3 verschieben und bleibt im Gleichgewicht.

Auf S. 5 geben sie eine Mischung an, in der Sitz 2 und Sitz 3 aus **verschiedenen** Gleichgewichten der Familie spielen. Ihre Werte: Sitz 1 {_bruch(values[0])}, Sitz 2
{_bruch(values[1])}, Sitz 3 {_bruch(values[2])}.

* **Sitz 1** gewinnt **{_bruch(gains4[0])}** Chips je Hand durch Abweichen: {", und ".join(f"mit der {card} setzen statt schieben (+{gain})" for card, _, _, _, gain in moves)}.
* **Sitz 2** gewinnt {_bruch(gains4[1])} (so auch die Quelle). Sitz 3 gewinnt nichts.

In dieser Mischung ist b32 = 0 und c33 = 1/4, die Summe 1/4 liegt unter 1/2: (1 − 2·1/4) / 6 = 1/12, genau der Gewinn von Sitz 1. Den Gewinn von Sitz 1 nennt die
Quelle nicht; er ist hier in Brüchen nachgerechnet.
"""
)

st.markdown("**Wo liegen die acht Läufe?** Alle acht erfüllen näherungsweise (auf 0,01) die Bedingungen einer der Teilfamilien der Quelle (c11 = 0 oder c11 = 1/2; c11 = "
            "Setzwahrscheinlichkeit von Sitz 3 mit der 1 nach zweimal Schieben), und ihre Werte stimmen mit den Formeln oben bis auf 0,0001, mit β = max(b11, b21). "
            "Die Werte unterscheiden sich darin, wie viel Sitz 2 über β von Sitz 1 zu Sitz 3 verschiebt.")
laeufe = _laeufe()
st.markdown(
    "| Lauf | Teilfamilie c11 | β | Wert Sitz 1 | Wert Sitz 2 | Wert Sitz 3 |\n|---|---|---|---|---|---|\n"
    + "\n".join(f"| {p.seed} | {de(round(p.c11 * 2) / 2, 1)} | {de(max(p.b11, p.b21))} | {de(p.values[0], 4)} | {de(p.values[1], 4)} | {de(p.values[2], 4)} |" for p in laeufe)
)

# --- Pluribus ------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🤖 Und Pluribus?")
st.markdown(
    """
Pluribus spielt No-Limit-Texas-Hold'em zu **sechst**. Für mehr als zwei Spieler gibt es keine Garantie, dass das Trainingsverfahren an ein Gleichgewicht herankommt, und selbst
wenn jeder eine Gleichgewichtsstrategie spielt, muss das zusammen keines sein (das Beispiel der Autoren: ein Ring-Spiel). Gewonnen hat Pluribus trotzdem: in 10.000 Händen
gegen fünf Profis am Tisch (täglich aus einem Kreis von 13) im Mittel **48 Tausendstel des Big Blind je Hand** (Standardfehler 25, einseitiger Test p = 0,028), nach
Verringerung des Glücksanteils mit dem Verfahren AIVAT (Brown und Sandholm 2019, S. 5). Diese Demo zeigt nur die Idee dahinter an einem kleinen Spiel; Pluribus ist damit
weder nachgebaut noch erklärt.
"""
)

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Zwei Spieler, Nullsumme** | Zu dritt passen Gleichgewichte nicht immer zusammen (diese Demo). | zu zweit: [verdeckte Information](https://sebastianhanisch-verdeckte-information-demo.streamlit.app/) |
| **Das Spiel ist klein** | Für große Spiele lässt sich nicht jeder Weg durchrechnen. | [Ziehen statt durchrechnen](https://sebastianhanisch-ziehen-statt-rechnen-demo.streamlit.app/) |
| **Alle halten sich an die Rechnung** | Wer weiß, wie die anderen abweichen, kann darauf antworten. | [Den Schwachen ausnutzen](https://sebastianhanisch-gegner-ausnutzen-demo.streamlit.app/) |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** Kuhn-Poker zu dritt mit vier Karten und Einsatz 1; alle kennen die Strategien der anderen Sitze, nur nicht deren Karten; Abweichen heißt: genau ein Sitz
wechselt zur besten Antwort, die beiden anderen bleiben.

**Grenzen:** Nur ein sehr kleines Spiel. Die Höhe der Gewinne hängt an den gewählten Läufen (Tabelle oben). Ob sich Gleichgewichte für andere Spiele ähnlich verhalten,
zeigt die Demo nicht. Teamspiele (zwei gegen einen) sind nicht dabei.

**Bekannte Probleme und Unsicherheiten:** Jeder Lauf ist nur bis auf rund 0,0001 ein Gleichgewicht. Die Formel (1 − 2·(b32 + c33)) / 6 ist aus der Familie der Quelle
abgeleitet, und die Läufe liegen nur näherungsweise in ihr. Ob es Gleichgewichte außerhalb der Familie gibt, ist nach der Quelle offen. Das Verfahren hat zu dritt keine Garantie.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind das Spiel und für jeden Sitz eine Strategie (aus einem Lauf). Gesucht ist, wie viel jeder Sitz durch alleiniges Abweichen gewinnen kann.

| Symbol | Bedeutung |
|---|---|
| $i \in \{1, 2, 3\}$ | Sitz |
| $\sigma_i$ | Strategie von Sitz $i$: je Informationsmenge (eigene Karte, bisheriger Verlauf) die Wahrscheinlichkeit für jede Aktion |
| $\sigma_{-i}$ | die Strategien der beiden anderen |
| $u_i(\sigma)$ | erwarteter Gewinn von Sitz $i$ in Chips je Hand |
| $\Delta_i(\sigma)$ | Gewinn durch Abweichen von Sitz $i$ |

$$
\Delta_i(\sigma) = \max_{\sigma_i'} u_i(\sigma_i', \sigma_{-i}) - u_i(\sigma), \qquad \sigma \text{ ist ein Gleichgewicht} \iff \Delta_i(\sigma) = 0 \text{ für alle } i,
\qquad \sum_{i=1}^{3} u_i(\sigma) = 0.
$$

**Die Läufe (CFR⁺).** Je Informationsmenge $I$ und Aktion $a$ wird ein Regret $R^t(I, a) = \max\left(R^{t-1}(I, a) + r^t(I, a),\, 0\right)$ geführt; gespielt wird
proportional zu den Regrets. Der Lauf ist die Durchschnittsstrategie $\bar\sigma(I, a) \propto \sum_{t \le 3000} t \cdot \pi_i^t(I) \, \sigma^t(I, a)$, wobei $\pi_i^t(I)$ die
Wahrscheinlichkeit ist, mit der Sitz $i$ selbst bis $I$ spielt. Anfangsregrets: gleichverteilt aus $[0, 1)$, Zufalls-Seed = Nummer des Laufs.

**Beste Antwort.** Je Informationsmenge die Aktion mit dem größeren kontrafaktischen Wert, von den späten Lagen zu den frühen. Geprüft gegen die Aufzählung aller $2^{16}$ reinen Strategien eines Sitzes.

**Zu zweit (Nullsumme, Spielwert $v$ für Sitz 1).** Mit $e_1(x) = v - \min_y u_1(x, y)$ und $e_2(y) = \max_x u_1(x, y) - v$ (was jede Strategie allein offenlässt) gilt für jede Mischung
$(x, y)$: $\Delta_1(x, y) \le e_1(x) + e_2(y)$, ebenso $\Delta_2$. Sind $x$ und $y$ aus Gleichgewichten ($e = 0$), ist auch $(x, y)$ eines.

**Literatur.** D. Szafron, R. Gibson, N. Sturtevant: A Parameterized Family of Equilibrium Profiles for Three-Player Kuhn Poker, AAMAS 2013. N. Brown, T. Sandholm:
Superhuman AI for multiplayer poker, Science 365 (2019), 885–890.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
