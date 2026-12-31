"""Charts shared by notebooks and the dashboard."""

import altair as alt
import polars as pl

BLUE = "#257de0"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


Chart = alt.LayerChart | alt.FacetChart


def style(chart: Chart, height: int) -> Chart:
    return (
        chart.properties(width="container", height=height)
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED,
            labelFontSize=12,
            title=None,
            gridColor=GRID,
            domainColor=GRID,
            ticks=False,
            labelPadding=8,
        )
    )


def monthly_line(data: pl.DataFrame) -> Chart:
    """Revenue over time, with a tooltip for the month nearest the pointer."""
    nearest = alt.selection_point(
        on="pointermove", nearest=True, encodings=["x"], empty=False, clear="pointerout"
    )
    base = alt.Chart(data).encode(
        x=alt.X("month:T", axis=alt.Axis(format="%b %Y", grid=False, labelOverlap=True)),
        y=alt.Y("revenue:Q", axis=alt.Axis(format="$,.0f", tickCount=4, domain=False)),
    )
    line = base.mark_line(color=BLUE, strokeWidth=2, strokeCap="round", strokeJoin="round")
    # Invisible full-height rules make the whole plot hoverable, not just the line.
    targets = (
        base.mark_rule(color=MUTED, strokeWidth=1)
        .encode(
            y=alt.value(0),
            y2=alt.value("height"),
            opacity=alt.condition(nearest, alt.value(0.5), alt.value(0)),
            tooltip=[
                alt.Tooltip("month:T", title="Month", format="%B %Y"),
                alt.Tooltip("revenue:Q", title="Revenue", format="$,.0f"),
            ],
        )
        .add_params(nearest)
    )
    point = base.mark_point(
        color=BLUE, filled=True, size=80, stroke="white", strokeWidth=2, opacity=1
    ).transform_filter(nearest)
    return style(alt.layer(line, targets, point), height=280)


def country_bars(data: pl.DataFrame) -> Chart:
    """Revenue per country, largest first, with the value at the end of each bar."""
    # The extra width leaves room for the value labels.
    longest = float(data["revenue"].max() or 1)  # pyright: ignore[reportArgumentType]
    base = alt.Chart(data).encode(
        y=alt.Y("country:N", sort="-x", axis=alt.Axis(domain=False)),
        x=alt.X("revenue:Q", axis=None, scale=alt.Scale(domain=[0, longest * 1.35])),
        tooltip=[
            alt.Tooltip("country:N", title="Country"),
            alt.Tooltip("revenue:Q", title="Revenue", format="$,.0f"),
        ],
    )
    bars = base.mark_bar(color=BLUE, size=20, cornerRadiusEnd=4)
    labels = base.mark_text(align="left", dx=6, color=TEXT, fontSize=12).encode(
        text=alt.Text("revenue:Q", format="$,.0f")
    )
    return style(alt.layer(bars, labels), height=max(80, 36 * data.height))
