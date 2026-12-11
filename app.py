import pandas as pd
import streamlit as st
from scanner.db import init_db, load_listings, upsert_listings
from scanner.scoring import score_listings

st.set_page_config(page_title="Vinted Opportunity Scanner", page_icon="🔎", layout="wide")
st.title("🔎 Vinted Opportunity Scanner")
st.caption("Repère, classe et analyse les opportunités à partir de CSV ou de sources autorisées.")
init_db()

with st.sidebar:
    st.header("Rentabilité")
    fees = st.number_input("Frais de vente estimés (%)", min_value=0.0, max_value=30.0, value=0.0, step=0.5)
    extra = st.number_input("Autres coûts par article (€)", min_value=0.0, value=0.0, step=0.5)
    min_profit = st.number_input("Bénéfice net minimum (€)", min_value=0.0, value=8.0, step=1.0)
    min_roi = st.number_input("ROI minimum (%)", min_value=0.0, value=30.0, step=5.0)

st.subheader("1. Importer des annonces")
upload = st.file_uploader("Importer un CSV", type=["csv"])
if upload is not None:
    try:
        count = upsert_listings(pd.read_csv(upload))
        st.success(f"{count} ligne(s) importée(s) ou actualisée(s).")
    except Exception as exc:
        st.error(f"Import impossible : {exc}")

with st.expander("Ajouter une annonce manuellement"):
    with st.form("manual"):
        a, b = st.columns(2)
        title = a.text_input("Titre *")
        brand = b.text_input("Marque")
        category = a.text_input("Catégorie", value="Autre")
        condition = b.selectbox("État", ["Neuf avec étiquette", "Neuf sans étiquette", "Très bon état", "Bon état", "Satisfaisant"])
        price = a.number_input("Prix d'achat (€)", min_value=0.0, step=1.0)
        resale = b.number_input("Prix de revente estimé (€)", min_value=0.0, step=1.0)
        shipping = a.number_input("Frais d'achat/transport (€)", min_value=0.0, step=0.5)
        url = b.text_input("Lien de l'annonce")
        if st.form_submit_button("Ajouter"):
            if title.strip() and price > 0:
                upsert_listings(pd.DataFrame([{"title": title, "brand": brand, "category": category, "condition": condition, "price": price, "estimated_resale_price": resale, "shipping_cost": shipping, "url": url}]))
                st.success("Annonce enregistrée.")
                st.rerun()
            else:
                st.warning("Le titre et un prix d'achat supérieur à 0 sont nécessaires.")

st.subheader("2. Flux d'opportunités")
df = load_listings()
if df.empty:
    st.info("Le scanner est prêt. Importe un CSV ou ajoute une première annonce.")
    st.stop()

df = score_listings(df, fees, extra)
c1, c2, c3 = st.columns(3)
categories = ["Toutes"] + sorted(df["category"].dropna().astype(str).unique().tolist())
brands = ["Toutes"] + sorted([x for x in df["brand"].dropna().astype(str).unique() if x.strip()])
cat = c1.selectbox("Catégorie", categories)
brand_filter = c2.selectbox("Marque", brands)
sort = c3.selectbox("Trier par", ["Score", "Bénéfice net", "ROI", "Plus récentes"])
if cat != "Toutes":
    df = df[df["category"] == cat]
if brand_filter != "Toutes":
    df = df[df["brand"] == brand_filter]
if sort == "Score":
    df = df.sort_values("opportunity_score", ascending=False)
elif sort == "Bénéfice net":
    df = df.sort_values("net_profit", ascending=False)
elif sort == "ROI":
    df = df.sort_values("roi_pct", ascending=False)
else:
    df = df.sort_values("created_at", ascending=False)

df["Statut"] = df.apply(lambda r: "À étudier" if r["net_profit"] >= min_profit and r["roi_pct"] >= min_roi else "À surveiller", axis=1)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Annonces", len(df))
m2.metric("Opportunités à étudier", int((df["Statut"] == "À étudier").sum()))
m3.metric("Bénéfice net moyen", f"{df['net_profit'].mean():.2f} €" if len(df) else "—")
m4.metric("Score moyen", f"{df['opportunity_score'].mean():.0f}/100" if len(df) else "—")

cols = ["Statut", "opportunity_score", "title", "brand", "category", "price", "estimated_resale_price", "net_profit", "roi_pct", "url"]
shown = df[cols].rename(columns={"opportunity_score": "Score /100", "title": "Article", "brand": "Marque", "category": "Catégorie", "price": "Achat (€)", "estimated_resale_price": "Revente estimée (€)", "net_profit": "Bénéfice net (€)", "roi_pct": "ROI (%)", "url": "Lien"})
st.dataframe(shown, use_container_width=True, hide_index=True)
st.download_button("Exporter les résultats CSV", df.to_csv(index=False).encode("utf-8"), "opportunities.csv", "text/csv")
st.caption("Le score sert au tri, pas de garantie de revente. Vérifie l'authenticité, l'état, la demande et les prix réellement vendus avant achat.")
