import numpy as np
import pandas as pd
import plotly.graph_objects as go


def _format_eur_compact(value: float) -> str:
    """Format euro amounts concisely for bar labels."""
    if not np.isfinite(value):
        return "N/A"
    if abs(value) >= 1_000_000.0:
        return f"€{value / 1_000_000.0:,.2f}M"
    if abs(value) >= 1_000.0:
        return f"€{value / 1_000.0:,.0f}k"
    return f"€{value:,.0f}"


def make_retention_distribution_chart(df_sim: pd.DataFrame) -> go.Figure:
    """Histogram of simulated net additional Year-1 retained youth with P10–P90 range."""
    if df_sim.empty:
        raise ValueError("df_sim must not be empty.")

    series = df_sim["net_year1_retained"]
    median_val = float(np.percentile(series, 50))
    p10_val = float(np.percentile(series, 10))
    p90_val = float(np.percentile(series, 90))
    max_rec = float(df_sim["max_recipients"].iloc[0])

    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=series,
            nbinsx=40,
            marker_color="#2B6CB0",
            opacity=0.85,
            name="Simulation Runs",
            hovertemplate=(
                "Net retained: %{x:.1f} youth/yr<br>"
                "Simulation runs: %{y:,}<extra></extra>"
            ),
        )
    )
    if p90_val > p10_val:
        fig.add_vrect(
            x0=p10_val,
            x1=p90_val,
            fillcolor="rgba(43, 108, 176, 0.14)",
            line_width=0,
            annotation_text=f"Likely range (P10–P90: {p10_val:.1f}–{p90_val:.1f})",
            annotation_position="top left",
        )
    fig.add_vline(
        x=median_val,
        line_dash="dash",
        line_color="#1A365D",
        line_width=2,
        annotation_text=f"Median: {median_val:.1f} net stayers/yr",
        annotation_position="top right",
    )
    fig.update_layout(
        title=(
            "Net Additional Youth Retained in Year 1"
            f"<br><sup>After deadweight loss (out of ~{max_rec:,.0f} max full recipients/yr); "
            "shaded band covers 80% of runs</sup>"
        ),
        xaxis_title="Net Additional Youth Retained / Year (vs. No-Grant Baseline)",
        yaxis_title=f"Simulation Runs (out of {len(df_sim):,})",
        template="plotly_white",
        showlegend=False,
        margin=dict(t=75, b=45, l=45, r=25),
    )
    return fig


def make_cost_vs_dwl_chart(df_grid: pd.DataFrame, alt_label: str) -> go.Figure:
    """Plot effective cost per net retained youth against deadweight loss and break-even point."""
    if df_grid.empty:
        raise ValueError("df_grid must not be empty.")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_grid["deadweight_loss_pct"],
            y=df_grid["effective_cost_per_net_retained_eur"],
            mode="lines+markers",
            line=dict(color="#D95F02", width=3),
            marker=dict(size=6),
            name="Reddito di Restanza (Cost / Net Stayer)",
            hovertemplate=(
                "Deadweight loss: %{x:.0f}%<br>"
                "Restanza cost / net stayer: €%{y:,.0f}<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df_grid["deadweight_loss_pct"],
            y=df_grid["alternative_unit_cost_eur"],
            mode="lines",
            line=dict(color="#2B6CB0", dash="dot", width=2.5),
            name=f"Benchmark: {alt_label}",
            hovertemplate=(
                "Deadweight loss: %{x:.0f}%<br>"
                f"{alt_label}: €%{{y:,.0f}}<extra></extra>"
            ),
        )
    )

    min_x = float(df_grid["deadweight_loss_pct"].min())
    max_x = float(df_grid["deadweight_loss_pct"].max())

    if "breakeven_deadweight_loss_pct" in df_grid.columns:
        be_pct = float(df_grid["breakeven_deadweight_loss_pct"].iloc[0])
    else:
        grant = float(df_grid["effective_cost_per_net_retained_eur"].iloc[0]) * (
            1.0 - float(df_grid["deadweight_loss"].iloc[0])
        )
        alt_cost = float(df_grid["alternative_unit_cost_eur"].iloc[0])
        be_pct = float(np.clip(1.0 - grant / alt_cost, 0.0, 1.0) * 100.0)

    if min_x < be_pct < max_x:
        fig.add_vrect(
            x0=min_x,
            x1=be_pct,
            fillcolor="rgba(47, 133, 90, 0.08)",
            line_width=0,
            annotation_text="Restanza cheaper",
            annotation_position="bottom left",
        )
        fig.add_vrect(
            x0=be_pct,
            x1=max_x,
            fillcolor="rgba(217, 95, 2, 0.07)",
            line_width=0,
            annotation_text="Benchmark cheaper",
            annotation_position="bottom right",
        )
        fig.add_vline(
            x=be_pct,
            line_dash="dash",
            line_color="#4A5568",
            annotation_text=f"Break-even: {be_pct:.0f}% DWL",
            annotation_position="top right",
        )
        subtitle = (
            f"Break-even at {be_pct:.0f}% deadweight loss: above this threshold, "
            "Restanza costs more per net stayer than the benchmark"
        )
    elif be_pct <= min_x:
        fig.add_vrect(
            x0=min_x,
            x1=max_x,
            fillcolor="rgba(217, 95, 2, 0.06)",
            line_width=0,
        )
        subtitle = (
            f"Benchmark unit cost is already lower across all tested deadweight loss rates (≥{min_x:.0f}%)"
        )
    else:
        fig.add_vrect(
            x0=min_x,
            x1=max_x,
            fillcolor="rgba(47, 133, 90, 0.08)",
            line_width=0,
        )
        subtitle = (
            f"Restanza stays cheaper across all tested deadweight loss rates (≤{max_x:.0f}%)"
        )

    fig.update_layout(
        title=(
            "Break-Even Frontier: Cost per Net Retained Youth vs. Deadweight Loss"
            f"<br><sup>{subtitle}</sup>"
        ),
        xaxis=dict(
            title="Deadweight Loss (% who would have stayed in Sicily anyway)",
            ticksuffix="%",
            range=[min_x - 2.0, max_x + 2.0],
        ),
        yaxis=dict(
            title="Fiscal Cost per Youth / Benchmark Unit (€)",
            tickprefix="€",
            separatethousands=True,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        template="plotly_white",
        margin=dict(t=95, b=45, l=55, r=25),
    )
    return fig


def make_same_target_budget_chart(df_comp: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart comparing budget required to reach the same target youth count."""
    if df_comp.empty:
        raise ValueError("df_comp must not be empty.")

    ordered = df_comp.sort_values("budget_for_same_target_eur", ascending=True).copy()

    colors: list[str] = []
    for _, row in ordered.iterrows():
        policy_name = str(row["policy"])
        delta = float(row["budget_delta_vs_restanza_eur"])
        if policy_name.startswith("Reddito di Restanza"):
            colors.append("#D95F02")
        elif delta < 0:
            colors.append("#2F855A")
        else:
            colors.append("#718096")

    labels = [_format_eur_compact(float(v)) for v in ordered["budget_for_same_target_eur"]]
    customdata = np.column_stack(
        [
            ordered["unit_cost_eur"].astype(float),
            ordered["budget_delta_vs_restanza_eur"].astype(float),
            ordered["unit_label"].astype(str),
        ]
    )

    fig = go.Figure(
        go.Bar(
            x=ordered["budget_for_same_target_eur"],
            y=ordered["policy"],
            orientation="h",
            marker_color=colors,
            text=labels,
            textposition="outside",
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Required budget: €%{x:,.0f}<br>"
                "Unit cost: €%{customdata[0]:,.0f} (%{customdata[2]})<br>"
                "Delta vs. Restanza: €%{customdata[1]:+,.0f}<extra></extra>"
            ),
        )
    )
    max_budget = float(ordered["budget_for_same_target_eur"].max())
    fig.update_layout(
        title=(
            "Same-Target Budget Comparison"
            "<br><sup>Gross statutory budget to match Restanza's net headcount "
            "(green = cheaper, orange = Restanza baseline)</sup>"
        ),
        xaxis=dict(
            title="Required Annual / Program Budget (€)",
            tickprefix="€",
            separatethousands=True,
            range=[0.0, max_budget * 1.18 if max_budget > 0 else 1.0],
        ),
        yaxis_title="",
        template="plotly_white",
        margin=dict(t=75, b=45, l=20, r=45),
    )
    return fig
