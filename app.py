import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==============================================================================
# 1. PAGE SETUP & STYLING
# ==============================================================================
st.set_page_config(
    page_title="Mexico Automotive Market Analysis",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #FFFFFF; }
    .block-container { max-width: 1200px; padding-top: 1.5rem; padding-bottom: 3rem; }
    .kpi-card {
        background-color: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 10px;
        padding: 15px 16px; text-align: center;
    }
    .kpi-title { color: #6B7280; font-size: 0.83rem; font-weight: 500; margin-bottom: 5px; }
    .kpi-value { color: #111827; font-size: 1.95rem; font-weight: 700; line-height: 1.15; }
    .kpi-sub { font-size: 0.79rem; margin-top: 5px; color: #6B7280; }
    .kpi-blue { color: #1D4ED8; font-weight: 600; }
    .takeaway-box {
        background-color: #F9FAFB; border-left: 4px solid #1D4ED8; border-radius: 6px;
        padding: 14px 18px; margin-top: 0.5rem; font-size: 0.92rem; color: #1F2937; line-height: 1.6;
    }
    .stat-card {
        background-color: #F9FAFB; border: 1px solid #E5E7EB; border-radius: 10px;
        padding: 14px 12px; text-align: center; margin-top: 0.4rem;
    }
    .stat-value { color: #1D4ED8; font-size: 2.1rem; font-weight: 700; line-height: 1.15; }
    .stat-label { color: #4B5563; font-size: 0.86rem; margin-top: 4px; }
    .chapter-sub { color: #4B5563; font-size: 0.95rem; margin-top: -0.4rem; margin-bottom: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# One blue accent + grays
BLUE = "#1D4ED8"
CHARCOAL = "#374151"
MID_GRAY = "#9CA3AF"
LIGHT_GRAY = "#D1D5DB"


def style_chart(fig, height=330, show_legend=False):
    """Simple, clean chart layout used by every chart."""
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=20, t=30, b=14),
        plot_bgcolor="white",
        paper_bgcolor="white",
        showlegend=show_legend,
        font=dict(family="sans-serif", size=12, color="#1F2937"),
        xaxis=dict(showgrid=False, linecolor="#E5E7EB", ticks=""),
        yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def kpi_card(title, value, highlight_text, sub_text="", value_size="1.95rem"):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">{title}</div>
            <div class="kpi-value" style="font-size:{value_size}">{value}</div>
            <div class="kpi-sub"><span class="kpi-blue">{highlight_text}</span> {sub_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def takeaway(html):
    st.markdown(f"<div class='takeaway-box'>{html}</div>", unsafe_allow_html=True)


def chapter_header(title, subtitle):
    st.divider()
    st.subheader(title)
    st.markdown(f"<p class='chapter-sub'>{subtitle}</p>", unsafe_allow_html=True)


def stat_row(items):
    """Row of big-number cards. items = list of (big value, small label)."""
    if not items:
        return
    for col, (value, label) in zip(st.columns(len(items)), items):
        with col:
            st.markdown(
                f"<div class='stat-card'><div class='stat-value'>{value}</div>"
                f"<div class='stat-label'>{label}</div></div>",
                unsafe_allow_html=True,
            )
    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)


def model_label(row):
    """'KIA' + 'KIA K3 Sedán' -> 'KIA K3 Sedán' (no repeated brand name)."""
    if row["MODEL"].lower().startswith(row["BRAND"].split()[0].lower()):
        return f"{row['MODEL']} ({row['SEGMENT']})"
    return f"{row['BRAND']} {row['MODEL']} ({row['SEGMENT']})"


def fmt(v):
    """12345 -> '12K', 1234567 -> '1.23M'."""
    return f"{v / 1e6:.2f}M" if v >= 1e6 else f"{v / 1000:.0f}K"


# ==============================================================================
# 2. LOAD DATA
# ==============================================================================
@st.cache_data
def load_data():
    df = pd.read_csv("clean_mexico_auto_sales_2015_2025.csv")
    # Small cleanup: the same model sometimes appears with a trailing "-" (e.g. "Aveo-")
    df["MODEL"] = df["MODEL"].astype(str).str.strip().str.rstrip("-").str.strip()
    df = df[df["UNITS"] > 0]  # rows with 0 units are not sales (a brand or model that had stopped selling)
    return df


if not os.path.exists("clean_mexico_auto_sales_2015_2025.csv"):
    st.error("Put clean_mexico_auto_sales_2015_2025.csv in the same folder as this app.")
    st.stop()

raw_df = load_data()

# ==============================================================================
# 3. SIDEBAR FILTERS
# ==============================================================================
with st.sidebar:
    st.header("Filters")
    st.caption("Change the period, vehicle type or origin and every chapter updates.")

    min_yr, max_yr = int(raw_df["YEAR"].min()), int(raw_df["YEAR"].max())
    year_range = st.slider("Year range", min_yr, max_yr, (min_yr, max_yr))

    type_options = ["All vehicle types"] + sorted(raw_df["VEHICLE_TYPE"].dropna().unique().tolist())
    selected_type = st.selectbox("Vehicle type", type_options)

    origin_options = ["All origins"] + sorted(raw_df["ORIGIN"].dropna().unique().tolist())
    selected_origin = st.selectbox("Manufacturing origin", origin_options)

    brand_options = ["All brands"] + sorted(raw_df["BRAND"].dropna().unique().tolist())
    selected_brand = st.selectbox("Brand", brand_options)

    st.divider()

df = raw_df[raw_df["YEAR"].between(year_range[0], year_range[1])].copy()
if selected_type != "All vehicle types":
    df = df[df["VEHICLE_TYPE"] == selected_type]
if selected_origin != "All origins":
    df = df[df["ORIGIN"] == selected_origin]

# df_mkt = whole market (all brands). Chapters 2 and 3 use it so a selected brand can be compared with the others.
df_mkt = df.copy()
if selected_brand != "All brands":
    df = df[df["BRAND"] == selected_brand]

with st.sidebar:
    st.metric("Vehicles sold (filtered)", f"{df['UNITS'].sum():,}")
    st.caption("Source: INEGI RAIAVL (2015–2025)")

if df.empty or df["UNITS"].sum() <= 0:
    st.warning("No sales match these filters. Please change the sidebar filters.")
    st.stop()

# Handy numbers used in several places
years = sorted(df["YEAR"].unique())
first_yr, last_yr = int(years[0]), int(years[-1])
total_units = df["UNITS"].sum()
annual = df.groupby("YEAR")["UNITS"].sum()

# ==============================================================================
# 4. TITLE + GENERAL KPIs
# ==============================================================================
st.title("Mexico Automotive Market Analysis")
st.caption(f"{first_yr}–{last_yr}  •  {selected_type}  •  {selected_origin}  •  {selected_brand}")

takeaway(
    "<b>My role:</b> Market analyst on the commercial strategy team of a car brand in Mexico.<br>"
    "<b>Stakeholders:</b> Sales Director • Product Planning Manager • Marketing Manager"
)
st.markdown("<br>", unsafe_allow_html=True)

brands_last = df[df["YEAR"] == last_yr]["BRAND"].nunique()
brands_first = df[df["YEAR"] == first_yr]["BRAND"].nunique()

# Coverage facts for the notes (whole registry, not affected by the sidebar filters)
reg_min, reg_max = int(raw_df["YEAR"].min()), int(raw_df["YEAR"].max())
first_reg = raw_df.groupby("BRAND")["YEAR"].min()
last_reg = raw_df.groupby("BRAND")["YEAR"].max()
entrants_txt = ", ".join(f"{b} ({y})" for y, b in sorted((y, b) for b, y in first_reg[first_reg > reg_min].items()))
leavers_txt = ", ".join(f"{b} (last year: {y})" for b, y in last_reg[last_reg < reg_max].items())
n_reg_first = raw_df[raw_df["YEAR"] == reg_min]["BRAND"].nunique()
n_reg_last = raw_df[raw_df["YEAR"] == reg_max]["BRAND"].nunique()
revised = raw_df.loc[raw_df["STATUS"].str.contains("Revisadas", na=False), "DATE"]
revised_from = revised.min()[:7] if len(revised) else None

with st.popover("ℹ️ Data coverage notes"):
    st.markdown(
        "**What this registry covers**\n\n"
        "- RAIAVL is an administrative record: INEGI publishes what the automakers affiliated with AMIA report, "
        "without statistical treatment. Brands that do not report are not visible here (for example, BYD).\n"
        f"- The number of brands grew from {n_reg_first} in {reg_min} to {n_reg_last} in {reg_max}. "
        "Part of that growth is brands entering the registry, not only the market changing. "
        f"Entered: {entrants_txt}."
        + (f" Left: {leavers_txt}." if leavers_txt else "")
        + "\n"
        + (f"- Figures are final (*Cifras Definitivas*) for the earlier months and revised (*Cifras Revisadas*) "
           f"from {revised_from} on. Companies can still revise them.\n" if revised_from else "")
        + f"- Only sales to the public in Mexico are shown, from January {reg_min} to December {reg_max}. "
        "Production, exports and hybrid/electric vehicles are not included.\n"
        "- Brands appear as reported (for example, Chrysler and Fiat are listed separately). "
        "Rows with 0 units were removed.\n"
        "- Chapter 5 leaves 2020 out of the monthly average because of the lockdowns."
    )

brand_units = df.groupby("BRAND")["UNITS"].sum().sort_values(ascending=False)
top_brand, top_brand_share = brand_units.index[0], brand_units.iloc[0] / total_units * 100


def suv_share(year):
    d = df[df["YEAR"] == year]
    return d[d["SEGMENT"] == "SUVs"]["UNITS"].sum() / d["UNITS"].sum() * 100


suv_last, suv_first = suv_share(last_yr), suv_share(first_yr)

k1, k2, k3, k4 = st.columns(4)
with k1:
    kpi_card("Total Vehicles Sold", f"{total_units / 1e6:.1f}M", f"{len(years)} years", "of sales data")
with k2:
    if selected_brand == "All brands":
        kpi_card("Top Brand", top_brand, f"{top_brand_share:.1f}%", "of all vehicles sold", value_size="1.55rem")
    else:
        brand_share_last = df["UNITS"][df["YEAR"] == last_yr].sum() / df_mkt["UNITS"][df_mkt["YEAR"] == last_yr].sum() * 100
        kpi_card(f"Market Share ({last_yr})", f"{brand_share_last:.1f}%", selected_brand, "of vehicles sold")
with k3:
    if first_yr != last_yr:
        kpi_card(f"SUV Share of Sales ({last_yr})", f"{suv_last:.0f}%", f"{round(suv_last) - round(suv_first):+d} pts", f"vs. {first_yr}")
    else:
        kpi_card(f"SUV Share of Sales ({last_yr})", f"{suv_last:.0f}%", "of", "vehicles sold")
with k4:
    if selected_brand == "All brands":
        kpi_card(f"Brands Selling in {last_yr}", f"{brands_last}", f"{brands_last - brands_first:+d}", f"vs. {first_yr}")
    else:
        models_last = df[df["YEAR"] == last_yr]["MODEL"].nunique()
        models_first = df[df["YEAR"] == first_yr]["MODEL"].nunique()
        kpi_card(f"Models Selling in {last_yr}", f"{models_last}", f"{models_last - models_first:+d}", f"vs. {first_yr}")

# ==============================================================================
# CHAPTER 1: MARKET TRAJECTORY
# ==============================================================================
chapter_header("1. Market Trajectory: Down, Crash, Recovery",
               "How many vehicles has Mexico bought each year, and where is the market now?")

ann = annual.reset_index().sort_values("YEAR")
ann["YOY"] = ann["UNITS"].pct_change() * 100

c1_left, c1_right = st.columns([1.5, 1])

with c1_left:
    st.markdown("**Vehicles sold per year**")
    fig1 = go.Figure()
    if first_yr <= 2022 and last_yr >= 2020:
        fig1.add_vrect(
            x0=max(2019.5, first_yr - 0.5), x1=min(2022.5, last_yr + 0.5),
            fillcolor="#F3F4F6", opacity=1, layer="below", line_width=0,
            annotation_text="COVID years", annotation_position="top left",
            annotation_font=dict(size=11, color=MID_GRAY),
        )
    fig1.add_trace(
        go.Scatter(
            x=ann["YEAR"], y=ann["UNITS"], mode="lines+markers+text",
            line=dict(color=CHARCOAL, width=3),
            marker=dict(size=9, color=[BLUE if y >= 2023 else CHARCOAL for y in ann["YEAR"]],
                        line=dict(width=1.5, color="white")),
            text=[fmt(v) for v in ann["UNITS"]], textposition="top center",
            textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
            hovertemplate="%{x}: %{y:,} vehicles<extra></extra>",
        )
    )
    style_chart(fig1, height=340)
    fig1.update_xaxes(dtick=1)
    fig1.update_yaxes(range=[ann["UNITS"].min() * 0.7, ann["UNITS"].max() * 1.15])
    st.plotly_chart(fig1, width="stretch")

with c1_right:
    st.markdown("**Growth vs. previous year**")
    yoy = ann.dropna(subset=["YOY"])
    if yoy.empty:
        st.info("Select at least two years to see yearly growth.")
    else:
        fig1b = go.Figure(
            go.Bar(
                x=yoy["YEAR"].astype(str), y=yoy["YOY"],
                marker_color=[BLUE if v > 0 else LIGHT_GRAY for v in yoy["YOY"]],
                text=[f"{v:+.0f}%" for v in yoy["YOY"]], textposition="outside",
                textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
                hovertemplate="%{x}: %{y:+.1f}%<extra></extra>",
            )
        )
        fig1b.add_hline(y=0, line_width=1, line_color=LIGHT_GRAY)
        style_chart(fig1b, height=340)
        fig1b.update_yaxes(range=[min(-5, yoy["YOY"].min() * 1.35), max(5, yoy["YOY"].max() * 1.35)])
        st.plotly_chart(fig1b, width="stretch")

# Biggest numbers of the story
peak_pre = annual[annual.index <= 2019]
c1_cards = []
if 2019 in annual.index and 2020 in annual.index:
    c1_cards.append((f"{(annual[2020] / annual[2019] - 1) * 100:.0f}%", "COVID crash: 2020 vs. 2019"))
if 2022 in annual.index and last_yr >= 2023:
    c1_cards.append((f"{(annual[last_yr] / annual[2022] - 1) * 100:+.0f}%", f"Recovery: {last_yr} vs. 2022"))
if len(peak_pre) >= 2 and last_yr >= 2023:
    c1_cards.append((f"{(annual[last_yr] / peak_pre.mean() - 1) * 100:+.0f}%", f"{last_yr} vs. pre-COVID average"))
stat_row(c1_cards)

if len(ann) >= 3:
    status = "back above" if len(peak_pre) >= 2 and annual.iloc[-1] > peak_pre.mean() else "recovering toward"
    takeaway(
        f"Sales are {status} pre-COVID levels"
        + (f", but yearly growth has slowed to <b>{ann['YOY'].iloc[-1]:+.1f}%</b> in {last_yr}."
           if ann["YOY"].iloc[-1] < ann["YOY"].iloc[-2] else ".")
    )

# ==============================================================================
# CHAPTER 2: COMPETITIVE LANDSCAPE
# ==============================================================================
chapter_header("2. Competitive Landscape: Big Brands Are Losing Ground",
               "Who sells the most, and who is gaining or losing market share?")
with st.popover("ℹ️ Coverage note"):
    st.markdown(
        "Brands joined the registry in different years, so some share changes are partly caused by new brands "
        f"entering the panel: {entrants_txt}. Brands that do not report (for example, BYD) are not included, "
        "so shares are shares of the **reported** market."
    )

c2_left, c2_right = st.columns(2)

with c2_left:
    st.markdown("**Top 10 brands by total sales**")
    b_all = df_mkt.groupby("BRAND", as_index=False)["UNITS"].sum().sort_values("UNITS", ascending=False)
    b_top = b_all.head(10)
    if selected_brand != "All brands" and selected_brand not in b_top["BRAND"].values:
        b_top = pd.concat([b_top, b_all[b_all["BRAND"] == selected_brand]])  # keep the selected brand visible
    b_top = b_top.sort_values("UNITS", ascending=True)
    b_top["SHARE"] = b_top["UNITS"] / df_mkt["UNITS"].sum() * 100
    leader = selected_brand if selected_brand != "All brands" else b_top["BRAND"].iloc[-1]
    fig2 = go.Figure(
        go.Bar(
            y=b_top["BRAND"], x=b_top["UNITS"], orientation="h",
            marker_color=[BLUE if b == leader else LIGHT_GRAY for b in b_top["BRAND"]],
            text=[f"{fmt(v)} ({s:.1f}%)" for v, s in zip(b_top["UNITS"], b_top["SHARE"])],
            textposition="outside", textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
        )
    )
    style_chart(fig2, height=340)
    fig2.update_xaxes(showticklabels=False, range=[0, b_top["UNITS"].max() * 1.35])
    fig2.update_yaxes(showticklabels=True)
    st.plotly_chart(fig2, width="stretch")

share = None
with c2_right:
    st.markdown(f"**Market share change: {first_yr} vs. {last_yr}**")
    if first_yr == last_yr:
        st.info("Select at least two different years to compare market share over time.")
    else:
        s_first = df_mkt[df_mkt["YEAR"] == first_yr].groupby("BRAND")["UNITS"].sum()
        s_last = df_mkt[df_mkt["YEAR"] == last_yr].groupby("BRAND")["UNITS"].sum()
        share_all = pd.DataFrame({"A": s_first / s_first.sum() * 100, "B": s_last / s_last.sum() * 100}).fillna(0)
        share = share_all.sort_values("B", ascending=False).head(8)
        if selected_brand != "All brands" and selected_brand in share_all.index and selected_brand not in share.index:
            share = pd.concat([share, share_all.loc[[selected_brand]]])  # keep the selected brand visible
        share = share.sort_values("B", ascending=True)

        fig3 = go.Figure()
        for brand, row in share.iterrows():
            fig3.add_trace(
                go.Scatter(
                    x=[row["A"], row["B"]], y=[brand, brand], mode="lines",
                    line=dict(color=BLUE if row["B"] >= row["A"] else LIGHT_GRAY, width=3),
                    showlegend=False, hoverinfo="skip",
                )
            )
        fig3.add_trace(
            go.Scatter(x=share["A"], y=share.index, mode="markers", name=str(first_yr),
                       marker=dict(color=MID_GRAY, size=10),
                       hovertemplate="%{y}: %{x:.1f}%<extra></extra>")
        )
        fig3.add_trace(
            go.Scatter(
                x=share["B"], y=share.index, mode="markers+text", name=str(last_yr),
                marker=dict(color=BLUE, size=11),
                text=[f"{v:+.1f} pts" for v in (share["B"] - share["A"])],
                textposition=["middle right" if b >= a else "middle left" for a, b in zip(share["A"], share["B"])],
                textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
                hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
            )
        )
        style_chart(fig3, height=340, show_legend=True)
        fig3.update_xaxes(ticksuffix="%", showticklabels=True,
                          range=[0, max(share["A"].max(), share["B"].max()) * 1.2])
        fig3.update_yaxes(showticklabels=True)
        st.plotly_chart(fig3, width="stretch")

if selected_brand == "All brands":
    top3 = b_top.sort_values("UNITS", ascending=False).head(3)
    c2_cards = [(f"{top3['SHARE'].sum():.0f}%", f"of sales held by the top 3: {', '.join(top3['BRAND'])}")]
    if share is not None and len(share) >= 2:
        diff = (share["B"] - share["A"]).sort_values()
        if diff.iloc[0] < 0:
            c2_cards.append((f"{diff.iloc[0]:.1f} pts", f"{diff.index[0]}: biggest share loss since {first_yr}"))
        if diff.iloc[-1] > 0:
            c2_cards.append((f"+{diff.iloc[-1]:.1f} pts", f"{diff.index[-1]}: biggest share gain since {first_yr}"))
else:
    last_units = df_mkt[df_mkt["YEAR"] == last_yr].groupby("BRAND")["UNITS"].sum()
    c2_cards = [
        (f"{last_units[selected_brand] / last_units.sum() * 100:.1f}%", f"{selected_brand}'s share of {last_yr} sales"),
        (f"#{int(last_units.rank(ascending=False)[selected_brand])}", f"{selected_brand}'s rank among all brands in {last_yr}"),
    ]
    if first_yr != last_yr:
        first_units = df_mkt[df_mkt["YEAR"] == first_yr].groupby("BRAND")["UNITS"].sum()
        change = last_units[selected_brand] / last_units.sum() * 100 - first_units.get(selected_brand, 0) / first_units.sum() * 100
        c2_cards.append((f"{change:+.1f} pts", f"change in {selected_brand}'s market share since {first_yr}"))
stat_row(c2_cards)

# ==============================================================================
# CHAPTER 3: WHERE THE VEHICLES COME FROM
# ==============================================================================
chapter_header("3. Where the Vehicles Come From: Domestic vs. Global Supply",
               "Which top brands build locally in Mexico, and how fast have imports from China grown?")
with st.popover("ℹ️ Coverage note"):
    st.markdown(
        "The country comes from the registry field *Lugar de procedencia de la unidad vehicular* "
        "(place of origin of the vehicle unit), as reported by the automakers. "
        "\"Made in\" in this chapter means that field. It shows where each vehicle came from, "
        "not which plant built it, and it says nothing about prices or tariffs. "
        "Chinese brands that do not report to INEGI (for example, BYD) are not included."
    )

c3_orig_l, c3_orig_r = st.columns([1.25, 1])

with c3_orig_l:
    st.markdown("**Where each top-10 brand's vehicles are made**")
    top_brands_orig = df_mkt.groupby("BRAND")["UNITS"].sum().nlargest(10).index.tolist()
    if selected_brand != "All brands" and selected_brand not in top_brands_orig:
        top_brands_orig.append(selected_brand)  # keep the selected brand visible
    df_orig = df_mkt[df_mkt["BRAND"].isin(top_brands_orig)].copy()
    df_orig["ORIGIN_SIMPLE"] = df_orig["COUNTRY"].apply(
        lambda c: c if c in ("Mexico", "China") else "Other imports"
    )
    groups = ["Mexico", "China", "Other imports"]

    bc = df_orig.pivot_table(index="BRAND", columns="ORIGIN_SIMPLE", values="UNITS", aggfunc="sum", fill_value=0)
    for col in groups:
        if col not in bc.columns:
            bc[col] = 0
    bc = bc[groups]
    bc_pct = bc.div(bc.sum(axis=1), axis=0) * 100
    bc_pct = bc_pct.loc[top_brands_orig[::-1]]

    fig_orig_bar = go.Figure()
    for grp, col, txt_col in [("Mexico", CHARCOAL, "white"), ("China", BLUE, "white"),
                              ("Other imports", LIGHT_GRAY, CHARCOAL)]:
        vals = bc_pct[grp]
        fig_orig_bar.add_trace(
            go.Bar(
                y=bc_pct.index, x=vals, orientation="h", name=grp, marker_color=col,
                text=[f"{v:.0f}%" if v >= 7 else "" for v in vals],
                textposition="inside", insidetextanchor="middle",
                textfont=dict(size=10.5, color=txt_col),
                hovertemplate="%{y} — " + grp + ": %{x:.1f}%<extra></extra>",
            )
        )
    style_chart(fig_orig_bar, height=380, show_legend=True)
    fig_orig_bar.update_layout(barmode="stack")
    fig_orig_bar.update_xaxes(range=[0, 100], ticksuffix="%", showticklabels=True)
    fig_orig_bar.update_yaxes(showticklabels=True)
    st.plotly_chart(fig_orig_bar, width="stretch")

with c3_orig_r:
    st.markdown("**Share of all sales by country of origin**" if selected_brand == "All brands"
                else f"**Share of {selected_brand}'s sales by country of origin**")
    yr_tot = df.groupby("YEAR")["UNITS"].sum()
    last_rank = df[df["YEAR"] == last_yr].groupby("COUNTRY")["UNITS"].sum().sort_values(ascending=False)
    line_ctry = last_rank.head(5).index.tolist()
    # Mexico and China are highlighted; every other country uses the same gray
    def line_color(c, label=False):
        if c == "Mexico":
            return CHARCOAL
        if c == "China":
            return BLUE
        return "#6B7280" if label else MID_GRAY

    series = {}
    for c in line_ctry:
        s_c = df[df["COUNTRY"] == c].groupby("YEAR")["UNITS"].sum().reindex(yr_tot.index, fill_value=0)
        series[c] = s_c / yr_tot * 100

    fig_orig_line = go.Figure()
    for c, pct in series.items():
        col = line_color(c)
        fig_orig_line.add_trace(
            go.Scatter(
                x=pct.index, y=pct.values, mode="lines+markers", name=c,
                line=dict(color=col, width=3.5 if c in ("China", "Mexico") else 2.4),
                marker=dict(size=5, color=col),
                hovertemplate=c + " %{x}: %{y:.1f}%<extra></extra>",
            )
        )

    # End-of-line labels, pushed apart so they never overlap
    y_max = max(s.max() for s in series.values())
    gap = y_max * 0.07
    ends = sorted(((s.iloc[-1], c) for c, s in series.items()))
    placed = []
    for v, c in ends:
        placed.append(max(v, placed[-1] + gap) if placed else v)
    for (v, c), y_lab in zip(ends, placed):
        fig_orig_line.add_annotation(
            x=last_yr + 0.2, y=y_lab, text=f"{c} {v:.0f}%", showarrow=False,
            xanchor="left", font=dict(size=11, color=line_color(c, label=True)),
        )

    step = 1 if len(years) <= 6 else 2
    style_chart(fig_orig_line, height=380)
    fig_orig_line.update_xaxes(tickmode="array", tickvals=[y for y in years if (y - first_yr) % step == 0],
                               range=[first_yr - 0.3, last_yr + 2.6])
    fig_orig_line.update_yaxes(showticklabels=True, ticksuffix="%", range=[0, max(y_max, max(placed)) * 1.12])
    st.plotly_chart(fig_orig_line, width="stretch")

# Big numbers
c3_cards = []
imp_last = df[df["YEAR"] == last_yr].groupby("ORIGIN")["UNITS"].sum()
if "Imported" in imp_last.index and len(imp_last) > 1:
    c3_cards.append((f"{imp_last['Imported'] / imp_last.sum() * 100:.0f}%", f"of {last_yr} sales were imported"))


def country_share(country, year):
    d = df[df["YEAR"] == year]
    return d[d["COUNTRY"] == country]["UNITS"].sum() / d["UNITS"].sum() * 100


if first_yr != last_yr:
    if country_share("Mexico", first_yr) > 0:
        c3_cards.append((f"{country_share('Mexico', first_yr):.0f}% → {country_share('Mexico', last_yr):.0f}%",
                         f"Made in Mexico, {first_yr} → {last_yr}"))
    if country_share("China", last_yr) > 0:
        c3_cards.append((f"{country_share('China', first_yr):.0f}% → {country_share('China', last_yr):.0f}%",
                         f"Made in China, {first_yr} → {last_yr}"))
ch_last_df = df[(df["YEAR"] == last_yr) & (df["COUNTRY"] == "China")]
if ch_last_df["UNITS"].sum() > 0:
    suv_in_china = ch_last_df[ch_last_df["SEGMENT"] == "SUVs"]["UNITS"].sum() / ch_last_df["UNITS"].sum() * 100
    c3_cards.append((f"{suv_in_china:.0f}%", f"of China-built vehicles sold in {last_yr} were SUVs"))
stat_row(c3_cards)

c3_lines = []
if len(bc_pct) > 0:
    most_local = bc_pct["Mexico"].idxmax()
    most_imp = (100 - bc_pct["Mexico"]).idxmax()
    c3_lines.append(
        f"<b>• Brand sourcing split:</b> {most_local} builds {bc_pct.loc[most_local, 'Mexico']:.0f}% of what it sells in Mexico, "
        f"while {most_imp} imports {100 - bc_pct.loc[most_imp, 'Mexico']:.0f}%."
    )
china = df[df["COUNTRY"] == "China"]
if not china.empty and china["UNITS"].sum() > 0:
    ch_top = china.groupby("BRAND")["UNITS"].sum().sort_values(ascending=False)
    c3_lines.append(
        f"<b>• China-built vehicles</b> come both from global brands sourcing there (led by {ch_top.index[0]}) "
        f"and from Chinese brands such as MG Motor."
    )
if c3_lines:
    takeaway("<br>".join(c3_lines))

# ==============================================================================
# CHAPTER 4: WHAT TO SELL
# ==============================================================================
chapter_header("4. What to Sell: SUVs First, Then Sedans and Pickups",
               "What are the brands we just looked at actually selling, and what do buyers want now?")

c4_left, c4_right = st.columns(2)

with c4_left:
    st.markdown(f"**Share of sales by segment: {first_yr} vs. {last_yr}**")
    seg = df.groupby(["YEAR", "SEGMENT"])["UNITS"].sum().reset_index()
    seg["SHARE"] = seg["UNITS"] / seg.groupby("YEAR")["UNITS"].transform("sum") * 100
    seg_a = seg[seg["YEAR"] == first_yr].set_index("SEGMENT")["SHARE"]
    seg_b = seg[seg["YEAR"] == last_yr].set_index("SEGMENT")["SHARE"]
    seg_order = [s for s in seg_b.sort_values(ascending=False).index if s != "Sports"]

    fig4 = go.Figure()
    if first_yr != last_yr:
        fig4.add_trace(
            go.Bar(x=seg_order, y=[seg_a.get(s, 0) for s in seg_order], name=str(first_yr),
                   marker_color=LIGHT_GRAY,
                   text=[f"{seg_a.get(s, 0):.0f}%" for s in seg_order], textposition="outside",
                   textfont=dict(size=11, color=MID_GRAY), cliponaxis=False)
        )
    fig4.add_trace(
        go.Bar(x=seg_order, y=[seg_b.get(s, 0) for s in seg_order], name=str(last_yr),
               marker_color=[BLUE if s == "SUVs" else CHARCOAL for s in seg_order],
               text=[f"{seg_b.get(s, 0):.0f}%" for s in seg_order], textposition="outside",
               textfont=dict(size=11, color=CHARCOAL), cliponaxis=False)
    )
    style_chart(fig4, height=340, show_legend=first_yr != last_yr)
    fig4.update_layout(barmode="group")
    fig4.update_yaxes(range=[0, max(seg_b.max(), seg_a.max() if len(seg_a) else 0) * 1.2])
    st.plotly_chart(fig4, width="stretch")

with c4_right:
    recent_from = max(first_yr, last_yr - 2)
    st.markdown(f"**Top 10 best-selling models, {recent_from}–{last_yr}**")
    recent = df[df["YEAR"] >= recent_from]
    m_top = (
        recent.groupby(["BRAND", "MODEL", "SEGMENT"], as_index=False)["UNITS"].sum()
        .sort_values("UNITS", ascending=False).head(10)
        .sort_values("UNITS", ascending=True)
    )
    m_top["LABEL"] = m_top.apply(model_label, axis=1)
    fig5 = go.Figure(
        go.Bar(
            y=m_top["LABEL"], x=m_top["UNITS"], orientation="h",
            marker_color=[BLUE if s == "SUVs" else LIGHT_GRAY for s in m_top["SEGMENT"]],
            text=[fmt(v) for v in m_top["UNITS"]],
            textposition="outside", textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
        )
    )
    style_chart(fig5, height=340)
    fig5.update_xaxes(showticklabels=False, range=[0, m_top["UNITS"].max() * 1.2])
    fig5.update_yaxes(showticklabels=True)
    st.plotly_chart(fig5, width="stretch")
    st.caption("Blue = SUVs")

# Big numbers
c4_cards = []
tt = df.groupby(["YEAR", "VEHICLE_TYPE"])["UNITS"].sum().unstack(fill_value=0)
if "Light Trucks" in tt.columns:
    c4_cards.append((f"{tt['Light Trucks'].iloc[-1] / tt.sum(axis=1).iloc[-1] * 100:.0f}%",
                     f"of {last_yr} sales were light trucks (SUVs, pickups, minivans)"))
if "SUVs" in seg_b.index and "SUVs" in seg_a.index and first_yr != last_yr:
    c4_cards.append((f"{seg_a['SUVs']:.0f}% → {seg_b['SUVs']:.0f}%", f"SUV share of sales, {first_yr} → {last_yr}"))
n_suv_top = int((m_top["SEGMENT"] == "SUVs").sum())
c4_cards.append((f"{n_suv_top} of 10", f"best-selling models ({recent_from}–{last_yr}) are SUVs"))
stat_row(c4_cards)

c4_lines = []
if "Subcompacts" in seg_b.index and "Compacts" in seg_b.index:
    c4_lines.append(
        f"<b>• Keep a few sedans for entry buyers:</b> subcompacts and compacts together are still "
        f"{seg_b['Subcompacts'] + seg_b['Compacts']:.0f}% of sales, and {int(m_top['SEGMENT'].isin(['Subcompacts', 'Compacts']).sum())} "
        f"of the top-10 models are in these two segments."
    )
if "Pickups" in seg_b.index and "Pickups" in seg_a.index and first_yr != last_yr:
    c4_lines.append(
        f"<b>• Pickups for business clients:</b> {seg_a['Pickups']:.0f}% of sales in {first_yr} "
        f"vs. {seg_b['Pickups']:.0f}% in {last_yr}."
    )
if c4_lines:
    takeaway("<br>".join(c4_lines))

# ==============================================================================
# CHAPTER 5: WHEN TO SELL
# ==============================================================================
chapter_header("5. When to Sell: Plan Everything Around November–December",
               "In which months do Mexican buyers actually buy?")

month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
full_names = ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December"]
even = 100 / 12

# Each month's share of its own year; the average leaves out 2020 (lockdowns distorted its months)
mm_all = df.groupby(["YEAR", "MONTH_NUM"])["UNITS"].sum().reset_index()
mm_all["SHARE"] = mm_all["UNITS"] / mm_all.groupby("YEAR")["UNITS"].transform("sum") * 100
m_years = [y for y in years if y != 2020] or years
month_share = mm_all[mm_all["YEAR"].isin(m_years)].groupby("MONTH_NUM")["SHARE"].mean().reindex(range(1, 13)).fillna(0)
vs_avg = (month_share / even - 1) * 100  # % above/below an average month

c5_left, c5_right = st.columns(2)

with c5_left:
    st.markdown("**How each month compares with an average month**")
    fig6 = go.Figure(
        go.Bar(
            x=month_names, y=vs_avg.values,
            marker_color=[BLUE if m in (11, 12) else LIGHT_GRAY for m in range(1, 13)],
            text=[f"{v:+.0f}%" for v in vs_avg.values],
            textposition="outside", textfont=dict(size=11, color=CHARCOAL), cliponaxis=False,
            hovertemplate="%{x}: %{y:+.1f}% vs. an average month<extra></extra>",
        )
    )
    fig6.add_hline(y=0, line_width=1, line_color=MID_GRAY)
    style_chart(fig6, height=340)
    fig6.update_yaxes(range=[min(-5, vs_avg.min() * 1.5), vs_avg.max() * 1.25])
    st.plotly_chart(fig6, width="stretch")
    note = " (2020 excluded because of lockdowns)" if len(m_years) < len(years) else ""
    st.caption(f"Average across {len(m_years)} years{note}.")

with c5_right:
    st.markdown("**Does the pattern repeat every year?**")
    hm = mm_all.pivot_table(index="YEAR", columns="MONTH_NUM", values="SHARE").reindex(columns=range(1, 13))
    hm_vs = (hm / even - 1) * 100
    fig7 = go.Figure(
        go.Heatmap(
            z=hm_vs.values, x=month_names, y=hm_vs.index.astype(str),
            zmin=-40, zmax=40, colorscale=[[0, "#E5E7EB"], [0.5, "#F9FAFB"], [1, BLUE]],
            text=[[f"{v:+.0f}" if pd.notna(v) else "" for v in row] for row in hm_vs.values],
            texttemplate="%{text}", textfont=dict(size=10),
            showscale=False, xgap=2, ygap=2,
            hovertemplate="%{y} %{x}: %{z:+.0f}% vs. an average month<extra></extra>",
        )
    )
    style_chart(fig7, height=340)
    fig7.update_layout(margin=dict(l=10, r=10, t=10, b=10))
    fig7.update_xaxes(side="top", showticklabels=True)
    fig7.update_yaxes(autorange="reversed", showticklabels=True)
    st.plotly_chart(fig7, width="stretch")
    st.caption("% above (blue) or below (gray) an average month, per year. 2020 is shown but not averaged.")

nov_dec = month_share[[11, 12]].sum()
low_m = int(month_share.idxmin())
stat_row([
    (f"{nov_dec:.0f}%", "of the year's sales happen in November + December"),
    (f"{vs_avg[12]:+.0f}%", "December vs. an average month"),
    (f"{full_names[low_m - 1][:3]} {month_share[low_m]:.1f}%", "slowest month of the year"),
])

takeaway(
    "<b>• Why:</b> <i>El Buen Fin</i> promotions in mid-November, then the year-end <i>aguinaldo</i> "
    "bonus and dealer quota pushes in December.<br>"
    f"<b>• Smaller peak:</b> March ({month_share[3]:.1f}%)"
    + (" is the strongest month of the first half." if month_share[3] == month_share[1:6].max() else " is also busy.")
    + "<br><b>• Action:</b> have stock and financing ready by October and start promotions in early November."
)

# ==============================================================================
# CONCLUSION: LIMITATIONS AND RECOMMENDATIONS (always the full registry, not affected by filters)
# ==============================================================================
st.divider()
st.subheader("Conclusion: What the Data Cannot See and What We Recommend")


def reg_share(mask_year, col, value):
    d = raw_df[raw_df["YEAR"] == mask_year]
    return d[d[col] == value]["UNITS"].sum() / d["UNITS"].sum() * 100


all_annual = raw_df.groupby("YEAR")["UNITS"].sum()
nd_years = [y for y in sorted(raw_df["YEAR"].unique()) if y != 2020]
nd_share = (
    raw_df[raw_df["YEAR"].isin(nd_years)].assign(NOVDEC=lambda x: x["MONTH_NUM"].isin([11, 12]))
    .groupby("NOVDEC")["UNITS"].sum().pipe(lambda g: g[True] / g.sum() * 100)
)

lim_col, rec_col = st.columns(2)

with lim_col:
    st.markdown("**What the registry cannot see**")
    st.markdown(
        "- **Brands that do not report** (for example, BYD): the real market may be larger, especially for Chinese brands.\n"
        "- **Changes in who reports:** some of the growth in brands and some share shifts come from the registry, not the market.\n"
        "- **Prices and versions:** we see units sold, not what people paid or which trims they chose.\n"
        "- **Plants, production and exports:** only sales in Mexico are shown, so we do not see how many vehicles Mexico builds or ships abroad.\n"
        "- **Origin:** the data shows where a unit came from, not which plant built it.\n"
        "- **Hybrids and electric vehicles** are not analysed here, even though they are part of where the market is heading.\n"
        f"- **Time:** the data stops in December {reg_max}, so later events are not shown."
    )

with rec_col:
    st.markdown("**What we recommend**")
    st.markdown(
        f"1. **Product Planning:** lead with SUVs ({reg_share(reg_min, 'SEGMENT', 'SUVs'):.0f}% of sales in {reg_min}, "
        f"{reg_share(reg_max, 'SEGMENT', 'SUVs'):.0f}% in {reg_max}) and keep one or two affordable compact cars for entry-level buyers.\n"
        f"2. **Sourcing:** treat where the vehicles come from as a competitive choice. Mexican-origin units are "
        f"{reg_share(reg_max, 'COUNTRY', 'Mexico'):.0f}% of sales and Chinese-origin units are {reg_share(reg_max, 'COUNTRY', 'China'):.0f}%.\n"
        f"3. **Sales and Marketing:** put stock and promotions into November and December, which bring {nd_share:.0f}% of the year's sales. "
        "Have stock and financing ready by October.\n"
        f"4. **Strategy:** do not count on the market alone to grow, since sales grew only "
        f"{(all_annual[reg_max] / all_annual[reg_max - 1] - 1) * 100:.1f}% in {reg_max}. Growth has to come from taking share, "
        "and brands like KIA and Mazda show it is possible."
    )
st.caption("This section uses the full registry (all brands and years) and does not change with the filters.")

st.divider()
st.caption("Source: INEGI RAIAVL (2015–2025) • Data cleaned in data_cleaning.ipynb")
