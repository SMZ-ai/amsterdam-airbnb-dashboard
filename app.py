"""
Amsterdam Airbnb - Interactive Dashboard (Course Project, Stage 2)
Data: Inside Airbnb, Amsterdam detailed listings (snapshot 16 Sep 2026), CC BY 4.0

Team: Salah Al-Zaghari (202311560), Tameem saleh (202210369), Bayan AlShatarat (202110445)
Run locally:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Amsterdam Airbnb Dashboard", page_icon="🏠", layout="wide")

# Colour-blind-safe palette (Okabe-Ito) used consistently for room types
ROOM_COLORS = {
    "Entire home/apt": "#0072B2",
    "Private room": "#E69F00",
    "Hotel room": "#009E73",
    "Shared room": "#CC79A7",
}
TEMPLATE = "plotly_white"


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv("listings_clean.csv", parse_dates=["first_review", "last_review"])
    df["price_per_guest"] = df["price"] / df["accommodates"]
    return df


df = load_data()

# ----------------------------------------------------------------------------
# Sidebar controls (global filters)
# ----------------------------------------------------------------------------
st.sidebar.header("Filters")

room_types = sorted(df["room_type"].unique())
sel_rooms = st.sidebar.multiselect("Room type", room_types, default=room_types)

neigh_all = sorted(df["neighbourhood_cleansed"].unique())
sel_neigh = st.sidebar.multiselect("Neighbourhood (empty = all)", neigh_all, default=[])

pmin, pmax = int(df["price"].min()), 1000
price_rng = st.sidebar.slider("Nightly price (USD)", pmin, pmax, (pmin, 600), step=10,
                              help="Only listings with a published price are used for price charts. "
                                   "Slider is capped at 1,000 USD; tick the box below to remove it.")
no_cap = st.sidebar.checkbox("Include listings above 1,000 USD", value=False)

guests = st.sidebar.slider("Guests accommodated", 1, int(df["accommodates"].max()), (1, 16))
superhost = st.sidebar.radio("Host type", ["All", "Superhosts only", "Regular hosts only"])
st.sidebar.caption("Hover any chart for details. Click a bar in **Overview** to "
                   "cross-filter the other views.")

# base = sidebar filters only
base = df[df["room_type"].isin(sel_rooms)
          & df["accommodates"].between(*guests)].copy()
if sel_neigh:
    base = base[base["neighbourhood_cleansed"].isin(sel_neigh)]
if superhost == "Superhosts only":
    base = base[base["host_is_superhost"] == True]  # noqa: E712
elif superhost == "Regular hosts only":
    base = base[base["host_is_superhost"] == False]  # noqa: E712
hi = 10**9 if no_cap else price_rng[1]
base = base[base["price"].isna() | base["price"].between(price_rng[0], hi)]

# ----------------------------------------------------------------------------
# Linked selection: neighbourhoods clicked in the Overview bar chart
# ----------------------------------------------------------------------------
st.session_state.setdefault("sel_ver", 0)
st.session_state.setdefault("clicked_nb", [])
bar_key = f"nb_bar_{st.session_state['sel_ver']}"


def read_click():
    try:
        pts = st.session_state[bar_key]["selection"]["points"]
        return [p["y"] for p in pts]
    except Exception:
        return []


_new = read_click()
if _new:                                   # remember the last non-empty selection
    st.session_state["clicked_nb"] = _new
clicked = st.session_state["clicked_nb"]
f = base[base["neighbourhood_cleansed"].isin(clicked)] if clicked else base
priced = f[f["has_price"]]

# ----------------------------------------------------------------------------
# Header + KPIs
# ----------------------------------------------------------------------------
st.title("🏠 Amsterdam Airbnb - Interactive Dashboard")
st.caption("Inside Airbnb, snapshot 16 Sep 2026 · Team: Salah Al-Zaghari (202311560), "
           "Tameem saleh (202210369), Bayan AlShatarat (202110445)")

if clicked:
    c1, c2 = st.columns([5, 1])
    c1.info("Cross-filter active: " + ", ".join(clicked))
    if c2.button("Clear selection"):
        st.session_state["sel_ver"] += 1
        st.session_state["clicked_nb"] = []
        st.rerun()

if f.empty:
    st.warning("No listings match the current filters. Widen the filters in the sidebar.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Listings", f"{len(f):,}")
k2.metric("With price", f"{len(priced):,}", f"{len(priced) / len(f):.0%} of listings",
          delta_color="off", delta_arrow="off")
k3.metric("Median price", f"${priced['price'].median():,.0f}" if len(priced) else "n/a")
rated = f[f["has_reviews"]]
k4.metric("Median rating", f"{rated['review_scores_rating'].median():.2f}" if len(rated) else "n/a")
k5.metric("Superhosts", f"{(f['host_is_superhost'] == True).mean():.1%}")  # noqa: E712

SECTIONS = ["📊 Overview", "🗺️ Map", "📈 Trends & ratings", "🔗 Relationships",
            "⭐ Individual: Salah Al-Zaghari (202311560)"]
section = st.radio("Section", SECTIONS, horizontal=True, label_visibility="collapsed", key="section")
st.divider()

# ----------------------------------------------------------------------------
# Overview
# ----------------------------------------------------------------------------
if section == SECTIONS[0]:
    left, right = st.columns(2)

    # Interactive version of Stage 1 Chart 1 / Fig. 3 (price distribution)
    with left:
        st.subheader("Price distribution")
        if priced.empty:
            st.info("No priced listings in this selection.")
        else:
            nb = st.slider("Number of bins", 10, 80, 40, key="bins")
            fig = px.histogram(priced, x="price", nbins=nb, color="room_type",
                               color_discrete_map=ROOM_COLORS, barmode="stack",
                               labels={"price": "Nightly price (USD)", "room_type": "Room type"},
                               template=TEMPLATE)
            fig.add_vline(x=priced["price"].median(), line_dash="dash", line_color="black",
                          annotation_text=f"median ${priced['price'].median():,.0f}")
            fig.update_layout(yaxis_title="Listings", margin=dict(t=30, b=10), legend_title=None,
                              legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig, width="stretch")

    # Interactive version of Stage 1 Chart 5 (price by room type)
    with right:
        st.subheader("Price by room type")
        if priced.empty:
            st.info("No priced listings in this selection.")
        else:
            counts = priced["room_type"].value_counts()
            fig = px.box(priced, x="room_type", y="price", color="room_type",
                         color_discrete_map=ROOM_COLORS, points=False,
                         category_orders={"room_type": list(counts.index)},
                         labels={"room_type": "", "price": "Nightly price (USD)"}, template=TEMPLATE)
            fig.update_layout(showlegend=False, margin=dict(t=30, b=10))
            fig.update_xaxes(ticktext=[f"{r}<br>(n={counts[r]:,})" for r in counts.index],
                             tickvals=list(counts.index))
            st.plotly_chart(fig, width="stretch")
            st.caption("Boxes show the quartiles; the line inside is the median. "
                       "Hotel and shared rooms have very few priced listings.")

    st.subheader("Listings per neighbourhood  ·  click bars to cross-filter all views")
    nb_counts = (base.groupby("neighbourhood_cleansed").agg(
        listings=("id", "count"), median_price=("price", "median")).reset_index()
        .sort_values("listings"))
    fig = px.bar(nb_counts, x="listings", y="neighbourhood_cleansed", orientation="h",
                 color="median_price", color_continuous_scale="Viridis",
                 labels={"neighbourhood_cleansed": "", "listings": "Listings",
                         "median_price": "Median price (USD)"},
                 hover_data={"median_price": ":.0f"}, template=TEMPLATE, height=560)
    fig.update_layout(margin=dict(t=10, b=10))
    if clicked:
        fig.update_traces(selectedpoints=[i for i, n in enumerate(nb_counts["neighbourhood_cleansed"])
                                          if n in clicked])
    st.plotly_chart(fig, width="stretch", on_select="rerun",
                    selection_mode="points", key=bar_key)

# ----------------------------------------------------------------------------
# Map
# ----------------------------------------------------------------------------
if section == SECTIONS[1]:
    st.subheader("Where are the listings?")
    m1, m2 = st.columns([1, 3])
    colour_by = m1.selectbox("Colour by", ["Nightly price", "Room type", "Rating"])
    basemap = m1.selectbox("Basemap", ["open-street-map", "carto-positron", "carto-darkmatter"],
                           help="If the map looks empty, try another basemap.")
    max_pts = m1.slider("Max points drawn", 500, 6000, 3000, step=500,
                        help="A random sample keeps the map fast.")
    mp = priced if colour_by == "Nightly price" else (rated if colour_by == "Rating" else f)
    if mp.empty:
        m2.info("No listings with that information in this selection.")
    else:
        mp = mp.sample(min(len(mp), max_pts), random_state=1)
        common = dict(lat="latitude", lon="longitude", zoom=10.6, height=620,
                      center=dict(lat=52.37, lon=4.90),
                      hover_name="name",
                      hover_data={"price": ":$,.0f", "room_type": True, "neighbourhood_cleansed": True,
                                  "review_scores_rating": ":.2f", "latitude": False, "longitude": False},
                      opacity=0.7)
        if colour_by == "Nightly price":
            fig = px.scatter_map(mp, color="price", range_color=(100, 600),
                                 color_continuous_scale="Viridis", **common)
        elif colour_by == "Room type":
            fig = px.scatter_map(mp, color="room_type", color_discrete_map=ROOM_COLORS, **common)
        else:
            fig = px.scatter_map(mp, color="review_scores_rating", range_color=(4, 5),
                                 color_continuous_scale="Viridis", **common)
        fig.update_layout(map_style=basemap, margin=dict(t=0, b=0, l=0, r=0))
        m2.plotly_chart(fig, width="stretch")
        m2.caption(f"Showing {len(mp):,} of the filtered listings. Price colour scale is capped at 100-600 USD.")

# ----------------------------------------------------------------------------
# Trends & ratings
# ----------------------------------------------------------------------------
if section == SECTIONS[2]:
    t1, t2 = st.columns(2)

    # Interactive version of Stage 1 Chart 3 (first reviews per year)
    with t1:
        st.subheader("Listings by year of first review")
        yr = (f.dropna(subset=["first_review_year"])
              .groupby(["first_review_year", "room_type"]).size().reset_index(name="listings"))
        yr["first_review_year"] = yr["first_review_year"].astype(int)
        shown = st.multiselect("Room types shown", room_types,
                               default=[r for r in ["Entire home/apt", "Private room"] if r in room_types],
                               key="trend_rooms")
        yr = yr[yr["room_type"].isin(shown)]
        if yr.empty:
            st.info("Nothing to show for this selection.")
        else:
            fig = px.line(yr, x="first_review_year", y="listings", color="room_type", markers=True,
                          color_discrete_map=ROOM_COLORS,
                          labels={"first_review_year": "Year of first review", "listings": "Listings",
                                  "room_type": ""}, template=TEMPLATE)
            fig.update_layout(legend=dict(orientation="h", y=-0.25), margin=dict(t=30, b=10))
            st.plotly_chart(fig, width="stretch")
            st.caption("Only listings active today are in the file, so older years are under-counted "
                       "(survivorship).")

    with t2:
        st.subheader("Ratings: superhosts vs regular hosts")
        min_rev = st.slider("Minimum number of reviews", 1, 50, 5, key="minrev")
        rr = f[(f["number_of_reviews"] >= min_rev) & f["review_scores_rating"].notna()].copy()
        if rr.empty:
            st.info("No listings with that many reviews in this selection.")
        else:
            rr["Host type"] = np.where(rr["host_is_superhost"] == True, "Superhost", "Regular host")  # noqa: E712
            fig = px.histogram(rr, x="review_scores_rating", color="Host type", nbins=40,
                               barmode="overlay", opacity=0.65, histnorm="percent",
                               color_discrete_map={"Superhost": "#0072B2", "Regular host": "#E69F00"},
                               labels={"review_scores_rating": "Overall rating (1-5)"}, template=TEMPLATE)
            fig.update_xaxes(range=[3.5, 5.02])
            fig.update_layout(yaxis_title="% of listings in group", legend_title=None,
                              legend=dict(orientation="h", y=-0.25), margin=dict(t=30, b=10))
            st.plotly_chart(fig, width="stretch")
            low = rr.groupby("Host type")["review_scores_rating"].apply(lambda s: (s < 4.5).mean())
            st.caption("Share of ratings below 4.5: " +
                       " · ".join(f"{k} {v:.1%}" for k, v in low.items()) +
                       ". Axis starts at 3.5 because almost all ratings are 4.8-5.0.")

    st.subheader("Review activity vs price")
    pr = priced[priced["number_of_reviews"] > 0]
    if len(pr) > 1:
        fig = px.scatter(pr.sample(min(len(pr), 3000), random_state=2), x="price", y="number_of_reviews",
                         color="room_type", color_discrete_map=ROOM_COLORS, opacity=0.55,
                         log_x=True, log_y=True, hover_name="name",
                         labels={"price": "Nightly price (USD, log)", "number_of_reviews": "Reviews (log)",
                                 "room_type": ""}, template=TEMPLATE)
        fig.update_layout(legend=dict(orientation="h", y=-0.2), margin=dict(t=10, b=10))
        st.plotly_chart(fig, width="stretch")
        st.caption("Cheaper listings tend to collect more reviews (correlation about -0.29 in Stage 1).")

# ----------------------------------------------------------------------------
# Relationships
# ----------------------------------------------------------------------------
if section == SECTIONS[3]:
    r1, r2 = st.columns(2)
    num_cols = {"Guests accommodated": "accommodates", "Bedrooms": "bedrooms", "Beds": "beds",
                "Bathrooms": "bathrooms", "Minimum nights": "minimum_nights",
                "Availability (days/yr)": "availability_365", "Number of reviews": "number_of_reviews",
                "Rating": "review_scores_rating"}
    with r1:
        st.subheader("What drives price?")
        xlabel = st.selectbox("X axis", list(num_cols), index=0)
        xcol = num_cols[xlabel]
        sc = priced.dropna(subset=[xcol])
        if sc.empty:
            st.info("No data for this combination.")
        else:
            fig = px.strip(sc.sample(min(len(sc), 2500), random_state=3), x=xcol, y="price",
                           color="room_type", color_discrete_map=ROOM_COLORS, hover_name="name",
                           labels={xcol: xlabel, "price": "Nightly price (USD)", "room_type": ""},
                           template=TEMPLATE) if sc[xcol].nunique() <= 12 else \
                px.scatter(sc.sample(min(len(sc), 2500), random_state=3), x=xcol, y="price",
                           color="room_type", color_discrete_map=ROOM_COLORS, hover_name="name",
                           opacity=0.6, trendline=None,
                           labels={xcol: xlabel, "price": "Nightly price (USD)", "room_type": ""},
                           template=TEMPLATE)
            fig.update_layout(legend=dict(orientation="h", y=-0.25), margin=dict(t=30, b=10))
            st.plotly_chart(fig, width="stretch")

    # Stage 1 correlation heatmap (Chart 7)
    with r2:
        st.subheader("Correlation heatmap")
        corr_cols = ["price", "accommodates", "bedrooms", "beds", "bathrooms", "minimum_nights",
                     "availability_365", "number_of_reviews", "reviews_per_month", "review_scores_rating"]
        if len(priced) > 10:
            corr = priced[corr_cols].corr(method="spearman")
            fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r",
                            aspect="auto", template=TEMPLATE)
            fig.update_layout(margin=dict(t=30, b=10), coloraxis_colorbar_title="rho")
            st.plotly_chart(fig, width="stretch")
            st.caption("Spearman rank correlation on priced listings (robust to the price outliers). "
                       "Correlation is not causation.")
        else:
            st.info("Not enough priced listings for a correlation matrix.")

    st.subheader("Data table")
    cols_show = ["name", "neighbourhood_cleansed", "room_type", "accommodates", "price",
                 "number_of_reviews", "review_scores_rating", "host_is_superhost"]
    st.dataframe(f[cols_show].sort_values("price", ascending=False), width="stretch", height=300)

# ----------------------------------------------------------------------------
# INDIVIDUAL COMPONENT - Salah Al-Zaghari (202311560)
# ----------------------------------------------------------------------------
if section == SECTIONS[4]:
    st.header("Neighbourhood Value Explorer")
    st.markdown("**Individual component - built by Salah Al-Zaghari (202311560).**  \n"
                "Which neighbourhoods give guests the best value? Compare price per guest, rating, "
                "demand and revenue across the city. Uses the sidebar filters (not the click selection).")

    me_base = base[base["has_price"]]
    if me_base.empty:
        st.info("No priced listings for the current sidebar filters.")
    else:
        g = (me_base.groupby("neighbourhood_cleansed")
             .agg(listings=("id", "count"),
                  median_price=("price", "median"),
                  price_per_guest=("price_per_guest", "median"),
                  median_rating=("review_scores_rating", "median"),
                  reviews_per_month=("reviews_per_month", "median"),
                  est_revenue=("estimated_revenue_l365d", "median"),
                  superhost_share=("host_is_superhost", "mean"))
             .reset_index())
        g = g.round({"median_price": 0, "price_per_guest": 1, "median_rating": 2,
                     "reviews_per_month": 2, "est_revenue": 0, "superhost_share": 3})

        metrics = {
            "Median price per guest (USD)": "price_per_guest",
            "Median nightly price (USD)": "median_price",
            "Median rating": "median_rating",
            "Median reviews per month (demand)": "reviews_per_month",
            "Median est. yearly revenue (USD)": "est_revenue",
            "Share of superhosts": "superhost_share",
        }
        a1, a2, a3 = st.columns(3)
        metric_label = a1.selectbox("Rank neighbourhoods by", list(metrics), key="me_metric")
        min_n = a2.slider("Minimum listings per neighbourhood", 1, 100, 20, key="me_min")
        order = a3.radio("Order", ["Highest first", "Lowest first"], horizontal=True, key="me_order")
        mcol = metrics[metric_label]

        gg = g[g["listings"] >= min_n].dropna(subset=[mcol])
        if gg.empty:
            st.info("No neighbourhood has that many listings - lower the minimum.")
        else:
            gg = gg.sort_values(mcol, ascending=(order == "Lowest first"))
            top_n = st.slider("Neighbourhoods shown", 3, max(3, len(gg)), min(10, len(gg)), key="me_top")
            gg_show = gg.head(top_n).iloc[::-1]

            b1, b2 = st.columns(2)
            with b1:
                fig = px.bar(gg_show, x=mcol, y="neighbourhood_cleansed", orientation="h",
                             color=mcol, color_continuous_scale="Viridis",
                             labels={mcol: metric_label, "neighbourhood_cleansed": ""},
                             hover_data={"listings": True, "median_price": ":.0f",
                                         "price_per_guest": ":.0f", "median_rating": ":.2f"},
                             title=f"{metric_label}<br><sup>Individual component: Salah Al-Zaghari (202311560)</sup>", template=TEMPLATE)
                fig.update_layout(coloraxis_showscale=False, margin=dict(t=50, b=10))
                st.plotly_chart(fig, width="stretch")

            with b2:
                fig = px.scatter(gg, x="price_per_guest", y="median_rating", size="listings",
                                 color="reviews_per_month", color_continuous_scale="Viridis",
                                 hover_name="neighbourhood_cleansed", size_max=40,
                                 labels={"price_per_guest": "Median price per guest (USD)",
                                         "median_rating": "Median rating",
                                         "reviews_per_month": "Reviews / month",
                                         "listings": "Listings"},
                                 title="Value map: price vs rating (bubble = listings)"
                                       "<br><sup>Individual component: Salah Al-Zaghari (202311560)</sup>", template=TEMPLATE)
                fig.add_vline(x=gg["price_per_guest"].median(), line_dash="dot", line_color="grey")
                fig.add_hline(y=gg["median_rating"].median(), line_dash="dot", line_color="grey")
                fig.update_layout(margin=dict(t=60, b=10))
                st.plotly_chart(fig, width="stretch")
                st.caption("Dotted lines = median of the shown neighbourhoods. "
                           "Top-left = cheaper per guest and better rated (best value).")

            # Live insight
            v = g[g["listings"] >= min_n].dropna(subset=["price_per_guest", "median_rating"])
            if len(v) >= 4:
                px_med, rt_med = v["price_per_guest"].median(), v["median_rating"].median()
                best = v[(v["price_per_guest"] <= px_med) & (v["median_rating"] >= rt_med)] \
                    .sort_values(["median_rating", "price_per_guest"], ascending=[False, True])
                cheapest = v.loc[v["price_per_guest"].idxmin()]
                priciest = v.loc[v["price_per_guest"].idxmax()]
                txt = (f"**Insight:** per guest, **{cheapest['neighbourhood_cleansed']}** is the cheapest "
                       f"(${cheapest['price_per_guest']:.0f}) and **{priciest['neighbourhood_cleansed']}** the "
                       f"most expensive (${priciest['price_per_guest']:.0f}). ")
                if len(best):
                    txt += ("Best-value neighbourhoods (cheaper than the median and better rated): " +
                            ", ".join(best["neighbourhood_cleansed"].head(3)) + ".")
                st.success(txt)

            with st.expander("Show the table behind these charts"):
                st.dataframe(gg.rename(columns={"neighbourhood_cleansed": "neighbourhood"}).round(2),
                             width="stretch")

st.divider()
st.caption("Data: Inside Airbnb (CC BY 4.0). Price findings describe only the 57% of listings that publish a price.")
