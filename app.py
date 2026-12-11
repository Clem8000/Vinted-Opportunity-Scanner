import pandas as pd
import streamlit as st
from scanner.analytics import rank_niches
from scanner.db import init_db, load_listings, upsert_listings
from scanner.inbox import INBOX_DIR, scan_inbox
from scanner.scoring import score_listings
from scanner.source_poll import poll_authorized_source

st.set_page_config(page_title="Vinted Opportunity Scanner", page_icon="🔎", layout="wide")
init_db()

with st.sidebar:
    st.header("Rentabilité")
    fees = st.number_input("Frais de vente estimés (%)", min_value=0.0, max_value=30.0, value=0.0, step=0.5)
    extra = st.number_input("Autres coûts par article (€)", min_value=0.0, value=0.0, step=0.5)
    min_profit = st.number_input("Bénéfice net minimum (€)", min_value=0.0, value=8.0, step=1.0)
    min_roi = st.number_input("ROI minimum (%)", min_value=0.0, value=30.0, step=5.0)

@st.fragment(run_every="30s")
def dashboard():
    st.title("🔎 Vinted Opportunity Scanner")
    st.caption("Flux actualisé automatiquement toutes les 30 secondes · Données issues de sources autorisées.")

    api_result = poll_authorized_source()
    if api_result["status"] == "polled":
        st.success(f"Source API actualisée : {api_result['rows']} annonce(s) reçue(s).")
    elif api_result["status"] == "error":
        st.warning("Source API : " + api_result["message"])

    results = scan_inbox()
    new_imports = [item for item in results if item["status"] == "imported"]
    if new_imports:
        st.success(f"{len(new_imports)} nouveau(x) fichier(s) CSV importé(s) automatiquement.")
    errors = [item for item in results if item["status"].startswith("error") or item["status"].startswith("ignored")]
    for item in errors:
        st.warning(f"{item['file']} : {item['status']}")

    st.info("Dépose les nouveaux CSV dans le dossier " + INBOX_DIR.as_posix() + "/. Le tableau les détecte automatiquement.")
    uploaded = st.file_uploader("Ou importer un CSV ici", type=["csv"], key="csv_upload")
    if uploaded is not None and st.button("Importer le fichier envoyé", key="import_upload"):
        try:
            count = upsert_listings(pd.read_csv(uploaded))
            st.success(f"{count} ligne(s) ajoutée(s) ou actualisée(s).")
            st.rerun()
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

    raw = load_listings()
    if raw.empty:
        st.info("Aucune annonce pour le moment. Ajoute un CSV ou une annonce manuellement pour commencer.")
        return

    scored = score_listings(raw, fees, extra)
    feed_tab, niche_tab = st.tabs(["📡 Flux d'opportunités", "🧭 Découverte de niches"])

    with feed_tab:
        c1, c2, c3 = st.columns(3)
        categories = ["Toutes"] + sorted(scored["category"].dropna().astype(str).unique().tolist())
        brands = ["Toutes"] + sorted([x for x in scored["brand"].dropna().astype(str).unique() if x.strip()])
        cat = c1.selectbox("Catégorie", categories)
        brand_filter = c2.selectbox("Marque", brands)
        sort = c3.selectbox("Trier par", ["Score", "Bénéfice net", "ROI", "Plus récentes"])
        view = scored.copy()
        if cat != "Toutes":
            view = view[view["category"] == cat]
        if brand_filter != "Toutes":
            view = view[view["brand"] == brand_filter]
        if sort == "Score":
            view = view.sort_values("opportunity_score", ascending=False)
        elif sort == "Bénéfice net":
            view = view.sort_values("net_profit", ascending=False)
        elif sort == "ROI":
            view = view.sort_values("roi_pct", ascending=False)
        else:
            view = view.sort_values("created_at", ascending=False)
        view["Statut"] = view.apply(lambda r: "À étudier" if r["net_profit"] >= min_profit and r["roi_pct"] >= min_roi else "À surveiller", axis=1)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Annonces", len(view))
        m2.metric("Opportunités à étudier", int((view["Statut"] == "À étudier").sum()))
        m3.metric("Bénéfice net moyen", f"{view['net_profit'].mean():.2f} €" if len(view) else "—")
        m4.metric("Score moyen", f"{view['opportunity_score'].mean():.0f}/100" if len(view) else "—")
        cols = ["Statut", "opportunity_score", "title", "brand", "category", "price", "estimated_resale_price", "net_profit", "roi_pct", "url"]
        shown = view[cols].rename(columns={"opportunity_score": "Score /100", "title": "Article", "brand": "Marque", "category": "Catégorie", "price": "Achat (€)", "estimated_resale_price": "Revente estimée (€)", "net_profit": "Bénéfice net (€)", "roi_pct": "ROI (%)", "url": "Lien"})
        st.dataframe(shown, use_container_width=True, hide_index=True)
        st.download_button("Exporter les résultats CSV", view.to_csv(index=False).encode("utf-8"), "opportunities.csv", "text/csv")

    with niche_tab:
        niches = rank_niches(raw, fees, extra)
        st.subheader("Niches les plus prometteuses dans tes données")
        st.caption("Classement exploratoire basé sur les annonces importées : score moyen, bénéfice médian, ROI médian et volume observé.")
        st.dataframe(niches.rename(columns={"niche": "Niche", "annonces": "Annonces", "score_moyen": "Score moyen", "benefice_median": "Bénéfice médian (€)", "roi_median": "ROI médian (%)", "prix_achat_median": "Prix d'achat médian (€)", "fiabilite": "Échantillon", "indice_niche": "Indice /100"}), use_container_width=True, hide_index=True)
        st.warning("Ce classement ne mesure pas encore la tendance du marché ni la vitesse de vente : il dépend uniquement des annonces et estimations importées. Des données historiques et des ventes comparables seront nécessaires pour mesurer le momentum réel.")

    st.caption("Le score sert au tri, pas de garantie de revente. Vérifie l'authenticité, l'état, la demande et les prix réellement vendus avant achat.")

dashboard()
