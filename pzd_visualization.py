"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import pzd_constants as C

SEATS = ("Sitz 1", "Sitz 2", "Sitz 3")


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), showlegend=legend, legend=dict(orientation="h", y=-0.3),
                      plot_bgcolor="rgba(0,0,0,0)", separators=", ")
    return lock_axes(fig)


def build_gains(gains, ceiling: float):
    """Gewinn durch Abweichen je Sitz; die y-Achse bleibt bei jeder Mischung gleich (`ceiling` = größter Wert über alle Kombinationen)."""
    fig = go.Figure(go.Bar(x=list(SEATS), y=list(gains), marker_color=list(C.COLOR_SEATS), text=[f"{g:.4f}".replace(".", ",") for g in gains],
                           textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{y:.5f} Chips<extra></extra>"))
    fig.update_yaxes(title_text="Chips je Hand", range=[0, ceiling * 1.15])
    return _base(fig)


def build_shares(three, two, labels):
    """Anteil der Mischungen je Größenklasse des größten Gewinns: zu dritt gegen zu zweit."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=[100 * v for v in three], name="zu dritt (512 Kombinationen)", marker_color=C.COLOR_SEATS[0],
                         hovertemplate="%{x}: %{y:.1f} %<extra>zu dritt</extra>"))
    fig.add_trace(go.Bar(x=labels, y=[100 * v for v in two], name="zu zweit (64 Kombinationen)", marker_color=C.COLOR_SEATS[2],
                         hovertemplate="%{x}: %{y:.1f} %<extra>zu zweit</extra>"))
    fig.update_yaxes(title_text="Anteil der Kombinationen (%)", range=[0, 108])
    fig.update_xaxes(title_text="größter Gewinn durch Abweichen (Chips je Hand)", type="category")
    fig.update_layout(barmode="group")
    return _base(fig, height=380, legend=True)


def build_split(rows, current_run2: int, current_run3: int):
    """Alle 64 Paare aus Sitz 2 und Sitz 3: waagerecht die Summe b32 + c33, senkrecht der Gewinn von Sitz 1. Gestrichelt die Formel unterhalb von 1/2."""
    fig = go.Figure()
    styles = {"bluff": ("Summe unter 1/2", C.COLOR_LOSS, "circle"), "inside": ("Summe im Fenster", C.COLOR_SEATS[2], "circle-open"),
              "value": ("Summe über dem Fenster", C.COLOR_SEATS[1], "diamond")}
    for kind, (name, color, symbol) in styles.items():
        part = [r for r in rows if (r.total < 0.5) == (kind == "bluff") and (kind != "inside" or r.total <= r.upper) and (kind != "value" or r.total > r.upper)]
        fig.add_trace(go.Scatter(
            x=[r.total for r in part], y=[r.gain1 for r in part], mode="markers", name=name, marker=dict(size=10, color=color, symbol=symbol, line=dict(width=1.5, color=color)),
            customdata=[[r.run2, r.run3, r.upper] for r in part],
            hovertemplate="Sitz 2 aus Lauf %{customdata[0]}, Sitz 3 aus Lauf %{customdata[1]}<br>b32 + c33 = %{x:.3f} (Fenster bis %{customdata[2]:.2f})<br>Gewinn Sitz 1: %{y:.4f}<extra></extra>",
        ))
    fig.add_trace(go.Scatter(x=[0.0, 0.5], y=[1 / 6, 0.0], mode="lines", name="Formel (1 − 2·Summe)/6", line=dict(color="#555555", dash="dash"), hoverinfo="skip"))
    current = next(r for r in rows if r.run2 == current_run2 and r.run3 == current_run3)
    fig.add_trace(go.Scatter(x=[current.total], y=[current.gain1], mode="markers", name="Ihre Mischung", marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(width=3, color="#111111")),
                             hoverinfo="skip"))
    x_max = max(r.total for r in rows)
    y_max = max(max(r.gain1 for r in rows), 0.02)
    fig.add_vline(x=0.5, line=dict(color="#999999", width=1, dash="dot"))
    fig.update_xaxes(title_text="b32 + c33 (wie oft Sitz 2 und Sitz 3 mit der 3 mitgehen)", range=[0, max(x_max, 0.9) * 1.05])
    fig.update_yaxes(title_text="Gewinn Sitz 1 (Chips je Hand)", range=[-0.008, y_max * 1.1])
    return _base(fig, height=420, legend=True)
