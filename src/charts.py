import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def make_retention_distribution_chart(df_sim: pd.DataFrame) -> go.Figure:
    """Histogram of simulated net additional Year-1 retained youth."""
    fig = px.histogram(
        df_sim,
        x="net_year1_retained",
        nbins=40,
        title="Net Additional Youth Retained in Year 1 (After Deadweight Loss)",
        labels={
            "net_year1_retained": "Net Additional Youth Retained / Year",
            "count": "Simulation Draws",
        },
    )
    median_val = float(df_sim["net_year1_retained"].median())
    fig.add_vline(
        x=median_val,
        line_dash="dash",
        annotation_text=f"Median: {median_val:.1f}",
        annotation_position="top right",
    )
    fig.update_layout(template="plotly_white", margin=dict(t=50, b=40, l=40, r=20))
    return fig


def make_cost_vs_dwl_chart(df_grid: pd.DataFrame, alt_label: str) -> go.Figure:
    """Plot effective cost per net retained youth as deadweight loss rises."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_grid["deadweight_loss_pct"],
            y=df_grid["effective_cost_per_net_retained_eur"],
            mode="lines+markers",
            name="Reddito di Restanza (Cost / Net Stayer)",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df_grid["deadweight_loss_pct"],
            y=df_grid["alternative_unit_cost_eur"],
            mode="lines",
            line=dict(dash="dot"),
            name=f"Benchmark: {alt_label}",
        )
    )
    fig.update_layout(
        title="Effective Cost per Net Retained Youth vs. Deadweight Loss",
        xaxis_title="Deadweight Loss (% of recipients who would stay anyway)",
        yaxis_title="Cost per Net Youth (€)",
        template="plotly_white",
        margin=dict(t=50, b=40, l=40, r=20),
    )
    return fig


def make_same_target_budget_chart(df_comp: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart comparing budget required to reach the same target youth count."""
    ordered = df_comp.sort_values("budget_for_same_target_eur", ascending=True)
    fig = px.bar(
        ordered,
        x="budget_for_same_target_eur",
        y="policy",
        orientation="h",
        title="Budget Required to Achieve the Same Target Retention / Impact",
        labels={
            "budget_for_same_target_eur": "Required Annual Budget (€)",
            "policy": "",
        },
    )
    fig.update_layout(template="plotly_white", margin=dict(t=50, b=40, l=40, r=20))
    return fig