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


def make_budget_waterfall_chart(
    df_sim: pd.DataFrame,
    annual_budget_eur: float | None = None,
) -> go.Figure:
    """
    Waterfall funnel showing how funded recipients narrow down after deadweight loss
    and post-grant attrition (Years 2–3).
    """
    if df_sim.empty:
        raise ValueError("df_sim must not be empty.")

    max_rec = float(df_sim["max_recipients"].iloc[0])
    net_yr1 = float(np.percentile(df_sim["net_year1_retained"], 50))
    net_yr3 = float(np.percentile(df_sim["net_year3_retained"], 50))

    dwl_count = max(0.0, max_rec - net_yr1)
    attrition_count = max(0.0, net_yr1 - net_yr3)
    dwl_share_pct = (dwl_count / max_rec * 100.0) if max_rec > 0 else 0.0

    budget_note = (
        f"{_format_eur_compact(annual_budget_eur)}/yr funds ~{max_rec:,.0f} recipients; "
        if annual_budget_eur is not None
        else f"Budget funds ~{max_rec:,.0f} recipients; "
    )

    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute", "relative", "total", "relative", "total"],
            x=[
                "1. Total Paid<br>(Max Recipients)",
                "2. Would Stay Anyway<br>(Deadweight Loss)",
                "3. Net Extra Stayers<br>(Year 1)",
                "4. Leave in Yrs 2–3<br>(Post-Grant Attrition)",
                "5. Still in Sicily<br>(Year 3)",
            ],
            y=[max_rec, -dwl_count, 0.0, -attrition_count, 0.0],
            text=[
                f"{max_rec:,.0f}",
                f"-{dwl_count:,.0f}",
                f"{net_yr1:,.1f}",
                f"-{attrition_count:,.1f}",
                f"{net_yr3:,.1f}",
            ],
            textposition="outside",
            connector=dict(line=dict(color="#CBD5E0", width=1.5, dash="dot")),
            increasing=dict(marker=dict(color="#2B6CB0")),
            decreasing=dict(marker=dict(color="#E53E3E")),
            totals=dict(marker=dict(color="#2F855A")),
            hovertemplate="<b>%{x}</b><br>Headcount: %{y:,.1f} youth<extra></extra>",
        )
    )
    max_y = max(max_rec * 1.18, 1.0)
    fig.update_layout(
        title=(
            "Where the Budget Goes: From Paid Recipients to Lasting Retention"
            f"<br><sup>{budget_note}~{dwl_share_pct:.0f}% goes to youth who would stay anyway (median scenario)</sup>"
        ),
        yaxis=dict(title="Youth Headcount (Median Draw)", range=[0.0, max_y]),
        xaxis_title="",
        template="plotly_white",
        showlegend=False,
        margin=dict(t=80, b=55, l=45, r=25),
    )
    return fig


def make_macro_scale_chart(
    net_yr1_median: float,
    annual_outflow_ref: float,
) -> go.Figure:
    """Compare median Year-1 net retention against Sicily's annual youth outflow."""
    if not np.isfinite(net_yr1_median) or net_yr1_median < 0.0:
        raise ValueError("net_yr1_median must be finite and non-negative.")
    if not np.isfinite(annual_outflow_ref) or annual_outflow_ref <= 0.0:
        raise ValueError("annual_outflow_ref must be finite and strictly positive.")

    cut_pct = (net_yr1_median / annual_outflow_ref) * 100.0
    remaining = max(0.0, annual_outflow_ref - net_yr1_median)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=["Annual Youth Outflow"],
            x=[net_yr1_median],
            name="Prevented by Restanza (Net Yr 1)",
            orientation="h",
            marker_color="#2F855A",
            text=[f"{net_yr1_median:,.1f} ({cut_pct:.2f}%)"],
            textposition="outside" if cut_pct < 15.0 else "inside",
            hovertemplate="Net Year-1 retained: %{x:,.1f} youth/yr<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=["Annual Youth Outflow"],
            x=[remaining],
            name="Remaining Annual Emigration",
            orientation="h",
            marker_color="#CBD5E0",
            text=[f"~{annual_outflow_ref:,.0f} total/yr"],
            textposition="inside",
            hovertemplate="Unchanged annual outflow: %{x:,.0f} youth/yr<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="stack",
        title=(
            "Annual Outflow vs. Net Retention"
            f"<br><sup>At current settings, the program offsets ~{cut_pct:.2f}% of the ~{annual_outflow_ref:,.0f}/yr baseline</sup>"
        ),
        xaxis=dict(title="Youth / Year", range=[0.0, max(annual_outflow_ref, net_yr1_median) * 1.12]),
        yaxis_title="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0),
        template="plotly_white",
        height=240,
        margin=dict(t=85, b=40, l=25, r=30),
    )
    return fig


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
            annotation_text=f"Likely range (80% of runs: {p10_val:.1f}–{p90_val:.1f})",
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
            "Uncertainty Range: Net Year-1 Stayers Across Monte Carlo Runs"
            f"<br><sup>Out of ~{max_rec:,.0f} max recipients/yr; shaded band spans the middle 80% of plausible outcomes</sup>"
        ),
        xaxis_title="Net Additional Youth Retained / Year (vs. No-Grant Counterfactual)",
        yaxis_title=f"Simulation Runs (out of {len(df_sim):,})",
        template="plotly_white",
        showlegend=False,
        margin=dict(t=80, b=45, l=45, r=25),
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
            name="Reddito di Restanza (Net Cost / Stayer)",
            hovertemplate=(
                "Deadweight loss: %{x:.0f}%<br>"
                "Restanza net cost / stayer: €%{y:,.0f}<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df_grid["deadweight_loss_pct"],
            y=df_grid["alternative_unit_cost_eur"],
            mode="lines",
            line=dict(color="#2B6CB0", dash="dot", width=2.5),
            name=f"Gross Benchmark: {alt_label}",
            hovertemplate=(
                "Deadweight loss: %{x:.0f}%<br>"
                f"{alt_label} (gross): €%{{y:,.0f}}<extra></extra>"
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
            annotation_text="Gross benchmark cheaper",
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
            f"Break-even at {be_pct:.0f}% DWL (vs. gross benchmark): above this, "
            "Restanza's net cost exceeds the benchmark's gross unit cost"
        )
    elif be_pct <= min_x:
        fig.add_vrect(
            x0=min_x,
            x1=max_x,
            fillcolor="rgba(217, 95, 2, 0.06)",
            line_width=0,
        )
        subtitle = (
            f"Gross benchmark unit cost is lower across all tested deadweight loss rates (≥{min_x:.0f}%)"
        )
    else:
        fig.add_vrect(
            x0=min_x,
            x1=max_x,
            fillcolor="rgba(47, 133, 90, 0.08)",
            line_width=0,
        )
        subtitle = (
            f"Restanza stays cheaper than the gross benchmark across all tested DWL rates (≤{max_x:.0f}%)"
        )

    fig.update_layout(
        title=(
            "Break-Even Frontier: Net Cost per Stayer vs. Deadweight Loss"
            f"<br><sup>{subtitle}</sup>"
        ),
        xaxis=dict(
            title="Deadweight Loss (% who would have stayed in Sicily anyway)",
            ticksuffix="%",
            range=[min_x - 2.0, max_x + 2.0],
        ),
        yaxis=dict(
            title="Cost per Youth / Benchmark Unit (€)",
            tickprefix="€",
            separatethousands=True,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        template="plotly_white",
        margin=dict(t=95, b=45, l=55, r=25),
    )
    return fig


def make_same_target_budget_chart(df_comp: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart comparing Restanza's net budget vs. gross statutory benchmarks."""
    if df_comp.empty:
        raise ValueError("df_comp must not be empty.")

    ordered = df_comp.sort_values("budget_for_same_target_eur", ascending=True).copy()

    colors: list[str] = []
    display_names: list[str] = []
    for _, row in ordered.iterrows():
        policy_name = str(row["policy"])
        delta = float(row["budget_delta_vs_restanza_eur"])
        if policy_name.startswith("Reddito di Restanza"):
            colors.append("#D95F02")
            display_names.append("Reddito di Restanza [Net, after DWL]")
        else:
            display_names.append(f"{policy_name} [Gross unit cost]")
            colors.append("#2F855A" if delta < 0 else "#718096")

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
            y=display_names,
            orientation="h",
            marker_color=colors,
            text=labels,
            textposition="outside",
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Budget for same headcount: €%{x:,.0f}<br>"
                "Unit cost: €%{customdata[0]:,.0f} (%{customdata[2]})<br>"
                "Delta vs. Restanza: €%{customdata[1]:+,.0f}<extra></extra>"
            ),
        )
    )
    max_budget = float(ordered["budget_for_same_target_eur"].max())
    fig.update_layout(
        title=(
            "Same-Headcount Budget: Net Restanza vs. Gross Benchmarks"
            "<br><sup>Bars show gross statutory budget to fund the same headcount "
            "(alternatives do not deduct their own DWL/failure)</sup>"
        ),
        xaxis=dict(
            title="Required Budget (€)",
            tickprefix="€",
            separatethousands=True,
            range=[0.0, max_budget * 1.18 if max_budget > 0 else 1.0],
        ),
        yaxis_title="",
        template="plotly_white",
        margin=dict(t=80, b=45, l=20, r=45),
    )
    return fig
