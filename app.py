# -*- coding: utf-8 -*-
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from pypdf import PdfReader

from ai_assistant import analyze_uploaded_document, generate_relance_message
from config import CONFIG
from data_engine import load_and_clean_data

st.set_page_config(
    page_title="Effy Rénov | Pilotage MaPrimeRénov'",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Logo Effy en SVG
EFFY_LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 92 38" width="90" height="36">'
    '<text x="0" y="29" font-family="Plus Jakarta Sans, sans-serif" font-weight="800" '
    'font-size="31" fill="#FFFFFF" letter-spacing="-1.2">effy</text>'
    '<circle cx="71" cy="24" r="4.5" fill="#FFF164"/>'
    "</svg>"
)

# Styles CSS aux couleurs d'Effy
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root { --navy:#161637; --blue:#1725C7; --yellow:#FFF164; --sky:#E9F2FB; --bg:#F7F9FC; --muted:#5A607F; --border:#E2E8F0; --red:#D92D20; --ok:#067647; }
html, body, [class*="css"] { font-family:'Plus Jakarta Sans', sans-serif !important; color:var(--navy); }
.stApp { background:var(--bg); }
.block-container { padding-top:1.5rem !important; }

/* Barre latérale */
section[data-testid="stSidebar"] { background:var(--navy); border:none; }
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] div { color:#F1F5F9; }
section[data-testid="stSidebar"] label { color:#C7D2FE !important; font-size:0.78rem !important; font-weight:600 !important; }
section[data-testid="stSidebar"] hr { border-color:#2B2B5C !important; }

/* Champs texte */
section[data-testid="stSidebar"] [data-baseweb="input"] { background:#232350 !important; border:1px solid #3F3F7A !important; border-radius:10px !important; box-shadow:none !important; overflow:hidden !important; }
section[data-testid="stSidebar"] [data-baseweb="base-input"], section[data-testid="stSidebar"] input { background:transparent !important; border:none !important; box-shadow:none !important; color:#FFF !important; }
section[data-testid="stSidebar"] input::placeholder { color:#A5B4FC !important; opacity:0.85 !important; }
section[data-testid="stSidebar"] [data-baseweb="input"] button { background:transparent !important; border:none !important; color:#E2E8F0 !important; }
section[data-testid="stSidebar"] [data-baseweb="input"] button svg, section[data-testid="stSidebar"] .stSelectbox svg { fill:#E2E8F0 !important; }
[data-testid="InputInstructions"] { display:none !important; }

/* Listes déroulantes & Paramètres SLA */
section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-testid="stExpander"],
section[data-testid="stSidebar"] [data-testid="stExpander"] summary { background:#232350 !important; border:1px solid #3F3F7A !important; border-radius:10px !important; color:#FFF !important; }
section[data-testid="stSidebar"] [data-testid="stExpanderDetails"] * { color:#F8FAFC !important; }

/* Zone d'import */
[data-testid="stFileUploaderDropzone"] { background:#232350 !important; border:1.5px dashed #5B63A8 !important; border-radius:12px !important; padding:1rem !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div { display:flex; flex-direction:column; gap:0.25rem; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > span, [data-testid="stFileUploaderDropzoneInstructions"] > div > small { font-size:0 !important; line-height:1.3 !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > span:first-of-type::before { content:"Glissez-déposez un fichier ici"; font-size:0.88rem !important; font-weight:600 !important; color:#FFF !important; display:block; }
[data-testid="stFileUploaderDropzoneInstructions"] > div > small::before { content:"Limite 200 Mo • CSV, PDF ou TXT"; font-size:0.76rem !important; color:#CBD5E1 !important; display:block; }
[data-testid="stFileUploaderDropzone"] button { background:var(--yellow) !important; color:var(--navy) !important; border:none !important; border-radius:999px !important; font-weight:700 !important; font-size:0 !important; padding:0.45rem 1.1rem !important; }
[data-testid="stFileUploaderDropzone"] button::after { content:"Parcourir les fichiers"; font-size:0.85rem !important; color:var(--navy) !important; font-weight:700 !important; }
section.main [data-testid="stFileUploaderDropzone"] { background:var(--sky) !important; border-color:var(--blue) !important; }
section.main [data-testid="stFileUploaderDropzoneInstructions"] > div > span:first-of-type::before { color:var(--navy) !important; }
section.main [data-testid="stFileUploaderDropzoneInstructions"] > div > small::before { color:var(--muted) !important; }

/* Bandeau, cartes KPI, panneaux et badges */
.effy-hero { background:linear-gradient(135deg, #161637 0%, #1725C7 100%); border-radius:20px; padding:1.8rem 2.2rem; margin-bottom:1.6rem; display:flex; justify-content:space-between; align-items:center; color:#FFF; box-shadow:0 12px 30px rgba(22,22,55,0.14); position:relative; overflow:hidden; }
.effy-pill { display:inline-block; background:var(--yellow); color:var(--navy); font-size:0.72rem; font-weight:800; padding:0.3rem 0.75rem; border-radius:999px; text-transform:uppercase; margin-bottom:0.65rem; }
.effy-hero-title { font-size:1.85rem; font-weight:800; letter-spacing:-0.03em; margin:0; color:#FFF; }
.effy-hero-sub { font-size:0.92rem; color:var(--sky); margin-top:0.35rem; }
.effy-hero-meta { background:rgba(255,255,255,0.12); border:1px solid rgba(255,255,255,0.2); border-radius:14px; padding:0.85rem 1.2rem; text-align:right; font-size:0.8rem; line-height:1.65; }
.kpi-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:1.1rem; margin-bottom:1.6rem; }
.kpi-card { background:#FFF; border:1px solid var(--border); border-radius:16px; padding:1.25rem 1.35rem; box-shadow:0 4px 16px rgba(22,22,55,0.04); }
.kpi-card.highlight { background:var(--sky); border-color:#C7DCF4; }
.kpi-card.danger { border-top:4px solid var(--red); }
.kpi-card.primary { border-top:4px solid var(--blue); }
.kpi-label { font-size:0.78rem; font-weight:700; color:var(--muted); text-transform:uppercase; margin-bottom:0.5rem; }
.kpi-value { font-size:1.75rem; font-weight:800; color:var(--navy); line-height:1.1; }
.kpi-sub { font-size:0.8rem; color:var(--muted); margin-top:0.45rem; }
.panel { background:#FFF; border:1px solid var(--border); border-radius:16px; padding:1.25rem 1.4rem; margin-bottom:1rem; }
.panel-title { font-size:0.92rem; font-weight:800; color:var(--navy); margin-bottom:0.8rem; padding-bottom:0.5rem; border-bottom:2px solid var(--sky); }
.badge { display:inline-block; font-size:0.72rem; font-weight:700; padding:0.28rem 0.7rem; border-radius:999px; text-transform:uppercase; }
.badge-ok { background:#ECFDF3; color:var(--ok); }
.badge-crit { background:#FEF3F2; color:var(--red); }

/* Onglets, boutons et tableaux */
div[data-testid="stTabs"] button[role="tab"] { font-size:0.88rem; font-weight:700; padding:0.65rem 1.2rem; color:var(--muted); border-radius:999px; margin-right:0.35rem; }
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { background:var(--blue); color:#FFF !important; }
div[data-testid="stTabs"] [data-baseweb="tab-highlight"] { display:none; }
div[data-testid="stTabs"] [data-baseweb="tab-list"] { gap:0.25rem; border-bottom:1px solid var(--border); padding-bottom:0.65rem; margin-bottom:1rem; }
.stButton > button[kind="primary"] { background:var(--blue); color:#FFF; border:none; border-radius:999px; font-weight:700; padding:0.6rem 1.5rem; }
.stButton > button[kind="primary"]:hover { background:var(--navy); color:var(--yellow); }
.stDownloadButton > button { border-radius:999px; border:1.5px solid var(--blue); color:var(--blue); font-weight:700; }
div[data-testid="stDataFrame"] { border:1px solid var(--border); border-radius:14px; overflow:hidden; }

/* Masquer Deploy et les menus par défaut tout en gardant la flèche de la barre latérale */
.stAppDeployButton, [data-testid="stAppDeployButton"], [data-testid="stDeployButton"], [data-testid="stMainMenu"], #MainMenu, footer { display:none !important; }
header[data-testid="stHeader"] { background:transparent !important; }
</style>""",
    unsafe_allow_html=True,
)

# Barre latérale : import CRM, filtres et réglages
with st.sidebar:
    st.markdown(
        f"<div style='padding:0.4rem 0 0.8rem 0;'>{EFFY_LOGO_SVG}"
        "<div style='font-size:0.8rem;font-weight:700;color:#FFF164 !important;'>"
        "Rénov • Console MaPrimeRénov'</div></div>",
        unsafe_allow_html=True,
    )
    uploaded_csv = st.file_uploader("Source CRM (.csv)", type=["csv"])
    df, anomalies_df = load_and_clean_data(uploaded_csv if uploaded_csv else "dossiers_mpr.csv")

    st.divider()
    selected_cp = st.selectbox(
        "Portefeuille chargé de projets",
        ["Tous les chargés"] + sorted(df["charge_de_projets"].unique().tolist()),
    )
    selected_st = st.selectbox(
        "Sous-traitant",
        ["Tous les sous-traitants"] + sorted(df["sous_traitant"].dropna().unique().tolist()),
    )

    st.divider()
    n8n_webhook_url = st.text_input(
        "Webhook n8n (optionnel)",
        value="https://effy-projet.app.n8n.cloud/webhook/effy-relance-mpr",
        placeholder="https://effy-projet.app.n8n.cloud/webhook/effy-relance-mpr",
    )

    st.divider()
    with st.expander("Paramètres SLA (config.py)"):
        st.markdown(
            f"Collecte pièces : <b style='color:#FFF164;'>{CONFIG['SEUIL_COLLECTE_JOURS']} j</b><br>"
            f"Inactivité relance : <b style='color:#FFF164;'>{CONFIG['SEUIL_RELANCE_INACTIVITE_JOURS']} j</b><br>"
            f"Demande de solde : <b style='color:#FFF164;'>{CONFIG['SEUIL_DEMANDE_SOLDE_JOURS']} j</b><br>"
            f"Tolérance écart : <b style='color:#FFF164;'>{CONFIG['TOLERANCE_ECART_MONTANT_EUR']:.2f} €</b>",
            unsafe_allow_html=True,
        )

    api_key = st.text_input(
        "Clé API Gemini / OpenAI (optionnel)",
        type="password",
        placeholder="AQ... ou sk-...",
        key="effy_api_key",
    )
    if api_key.strip():
        st.success("Clé OpenAI détectée" if api_key.strip().startswith("sk-") else "Clé Gemini active")

# Filtrage et calcul des KPI
df_view = df.copy()
if selected_cp != "Tous les chargés":
    df_view = df_view[df_view["charge_de_projets"] == selected_cp]
if selected_st != "Tous les sous-traitants":
    df_view = df_view[df_view["sous_traitant"] == selected_st]

actifs = df_view[df_view["statut"] != "Soldé"]
critiques = actifs[actifs["niveau_urgence"] == "Critique"]
mpr_actif = actifs["montant_mpr_prevu"].sum()
mpr_solde = actifs[actifs["statut"] == "Travaux terminés – solde à demander"]["montant_mpr_prevu"].sum()
nb_soldes = len(df_view[df_view["statut"] == "Soldé"])

# En-tête et grille KPI
st.markdown(
    f"""
<div class="effy-hero">
    <div>
        <div class="effy-pill">Effy Rénov • Copilote IA & Automatisation</div>
        <h1 class="effy-hero-title">Pilotage des dossiers MaPrimeRénov'</h1>
        <div class="effy-hero-sub">Accélération de la collecte, relances automatisées n8n et contrôle anti-rejet Anah.</div>
    </div>
    <div class="effy-hero-meta">Périmètre : <b>{selected_cp}</b><br>Export CRM : <b>{CONFIG['DATE_REFERENCE']}</b><br>Statut : <b style="color:#FFF164;">Opérationnel</b></div>
</div>
<div class="kpi-grid">
    <div class="kpi-card primary"><div class="kpi-label">Dossiers actifs</div><div class="kpi-value">{len(actifs)}<span style="font-size:1rem;color:#64748B;"> / {len(df_view)}</span></div><div class="kpi-sub">{nb_soldes} dossiers soldés sur la période</div></div>
    <div class="kpi-card highlight"><div class="kpi-label">Trésorerie MPR en cours</div><div class="kpi-value" style="color:#1725C7;">{mpr_actif:,.0f} €</div><div class="kpi-sub">Dont {mpr_solde:,.0f} € prêts à réclamer</div></div>
    <div class="kpi-card danger"><div class="kpi-label">Actions critiques</div><div class="kpi-value" style="color:#D92D20;">{len(critiques)}</div><div class="kpi-sub">SLA dépassé ou blocage avant dépôt</div></div>
    <div class="kpi-card"><div class="kpi-label">Anomalies CRM isolées</div><div class="kpi-value">{len(anomalies_df)}</div><div class="kpi-sub">Doublons et écarts filtrés à l'import</div></div>
</div>""".replace(",", " "),
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs([
    "1. File d'action prioritaire",
    "2. Relances & n8n",
    "3. Contrôle pré-dépôt Anah",
    "4. Analyse & Hygiène CRM",
])

# Onglet 1 : File d'action prioritaire
with tab1:
    c1, c2, c3 = st.columns([2, 2, 1])
    filtre_urgence = c1.multiselect(
        "Niveau de priorité",
        ["Critique", "À traiter", "Sous contrôle", "Soldé"],
        default=["Critique", "À traiter"],
    )
    recherche = c2.text_input("Recherche client ou identifiant dossier", placeholder="Ex: MPR-2026-0201")
    with c3:
        st.markdown("<div style='height:1.75rem;'></div>", unsafe_allow_html=True)
        tri_mode = st.selectbox("Tri", ["Urgence", "Montant MPR"], label_visibility="collapsed")

    df_actions = df_view.copy()
    if filtre_urgence:
        df_actions = df_actions[df_actions["niveau_urgence"].isin(filtre_urgence)]
    if recherche.strip():
        q = recherche.strip().lower()
        df_actions = df_actions[
            df_actions["id_dossier"].str.lower().str.contains(q)
            | df_actions["client"].str.lower().str.contains(q)
        ]

    tri_cols = ["score_urgence", "montant_mpr_prevu"] if tri_mode == "Urgence" else ["montant_mpr_prevu", "score_urgence"]
    df_actions = df_actions.sort_values(by=tri_cols, ascending=[False, False])

    cols = [
        "niveau_urgence",
        "id_dossier",
        "client",
        "charge_de_projets",
        "statut",
        "jours_etape",
        "montant_mpr_prevu",
        "action_recommandee",
    ]
    noms = {
        "niveau_urgence": "Priorité",
        "id_dossier": "Dossier",
        "client": "Client",
        "charge_de_projets": "CP",
        "statut": "Étape",
        "jours_etape": "Ancienneté",
        "montant_mpr_prevu": "Prime MPR",
        "action_recommandee": "Action recommandée",
    }
    st.dataframe(
        df_actions[cols].rename(columns=noms),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Prime MPR": st.column_config.NumberColumn(format="%.2f €"),
            "Ancienneté": st.column_config.NumberColumn(format="%d j"),
        },
    )
    st.download_button(
        "Exporter la sélection (CSV)",
        df_actions[cols].to_csv(index=False, sep=";").encode("utf-8"),
        file_name="actions_prioritaires_mpr.csv",
        mime="text/csv",
    )

# Onglet 2 : Relances et n8n
with tab2:
    df_collecte = df_view[df_view["statut"] == "Collecte des pièces"].sort_values(by="score_urgence", ascending=False)
    if df_collecte.empty:
        st.markdown(
            '<div class="panel"><span class="badge badge-ok">Rien à signaler</span> &nbsp; '
            "Aucun dossier en attente de pièces sur ce périmètre.</div>",
            unsafe_allow_html=True,
        )
    else:
        col_l, col_r = st.columns([1.05, 1.25], gap="large")
        with col_l:
            st.markdown('<div class="panel-title">Dossiers bloqués en collecte (Médiane : 24 jours)</div>', unsafe_allow_html=True)
            st.dataframe(
                df_collecte[["id_dossier", "client", "jours_etape", "nb_relances_client", "pieces_manquantes"]].rename(
                    columns={
                        "id_dossier": "Dossier",
                        "client": "Client",
                        "jours_etape": "Attente",
                        "nb_relances_client": "Relances",
                        "pieces_manquantes": "Pièces attendues",
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={"Attente": st.column_config.NumberColumn(format="%d j")},
            )
        with col_r:
            st.markdown('<div class="panel-title">Rédaction IA & envoi via webhook n8n</div>', unsafe_allow_html=True)
            options = {
                f"{r['id_dossier']}  |  {r['client']}  ({r['jours_etape']} j — {int(r['nb_relances_client'])} relances)": r["id_dossier"]
                for _, r in df_collecte.iterrows()
            }
            target_id = options[st.selectbox("Dossier cible", list(options.keys()))]
            row = df_collecte[df_collecte["id_dossier"] == target_id].iloc[0]

            canal = st.radio("Canal d'envoi", ["Courriel", "SMS"], horizontal=True)
            canal_api = "Email" if canal == "Courriel" else "SMS"

            # On ne régénère le texte QUE si on change de dossier ou de canal
            cache_key = f"{target_id}_{canal_api}"
            if st.session_state.get("last_relance_key") != cache_key:
                with st.spinner("Rédaction du message..."):
                    msg_text, engine = generate_relance_message(row, canal=canal_api, api_key=api_key)
                st.session_state["last_relance_key"] = cache_key
                st.session_state["last_relance_msg"] = msg_text
                st.session_state["last_relance_engine"] = engine

            st.caption(
                f"Moteur : {st.session_state['last_relance_engine']}  |  "
                f"Destinataire : {row['email']}  |  Tél : {row['telephone']}"
            )
            edited_msg = st.text_area(
                "Contenu du message (éditable)",
                value=st.session_state["last_relance_msg"],
                height=225,
            )

            if st.button("Envoyer via n8n et journaliser dans le CRM", type="primary"):
                payload = {
                    "id_dossier": target_id,
                    "client": row["client"],
                    "email": row["email"],
                    "telephone": row["telephone"],
                    "charge_de_projets": row["charge_de_projets"],
                    "canal": canal_api,
                    "pieces_manquantes": row["pieces_manquantes"],
                    "nb_relances": int(row["nb_relances_client"] or 0),
                    "message": edited_msg,
                }
                if n8n_webhook_url.strip():
                    try:
                        resp = requests.post(n8n_webhook_url.strip(), json=payload, timeout=8)
                        if resp.status_code < 300:
                            st.success(f"Webhook n8n exécuté (HTTP {resp.status_code}) — {resp.text[:180]}")
                        else:
                            st.error(f"Erreur Webhook n8n (HTTP {resp.status_code}) : {resp.text[:180]}")
                    except Exception as exc:
                        st.error(f"Impossible de joindre le Webhook n8n : {exc}")
                else:
                    st.info(
                        f"Mode simulation locale : relance {canal} validée pour {row['client']} ({target_id}). "
                        "Renseignez une URL Webhook n8n dans la barre latérale."
                    )

# Onglet 3 : Contrôle pré-dépôt Anah
with tab3:
    c_a1, c_a2 = st.columns(2, gap="large")
    dossiers_eligibles = df_view[
        df_view["statut"].isin([
            "Travaux terminés – solde à demander",
            "Prêt à déposer",
            "Compléments demandés par l'Anah",
            "Solde demandé",
        ])
    ]
    with c_a1:
        st.markdown('<div class="panel-title">Audit de cohérence CRM avant dépôt ou solde</div>', unsafe_allow_html=True)
        if dossiers_eligibles.empty:
            st.info("Aucun dossier éligible au contrôle sur ce filtre.")
        else:
            sel = st.selectbox(
                "Dossier à contrôler",
                [f"{r['id_dossier']}  |  {r['client']}  [{r['statut']}]" for _, r in dossiers_eligibles.iterrows()],
            )
            arow = dossiers_eligibles[dossiers_eligibles["id_dossier"] == sel.split("  |  ")[0]].iloc[0]

            ok_pieces = pd.isna(arow["pieces_manquantes"]) or not str(arow["pieces_manquantes"]).strip()
            ok_rdv = pd.notna(arow["date_rdv_france_renov"])
            ok_facture = pd.notna(arow["montant_facture_ttc"]) if "solde" in arow["statut"].lower() else True
            ok_mnt = not arow["has_ecart_financier"]

            fmt = lambda v: f"{v:,.2f} €".replace(",", " ")
            st.markdown(
                f'<div class="panel" style="background:#E9F2FB;border-color:#C7DCF4;">'
                f'<div style="display:flex;justify-content:space-between;margin-bottom:0.6rem;">'
                f'<strong>{arow["client"]}</strong>'
                f'<span style="color:#1725C7;font-weight:700;">{arow["code_postal"]} {arow["ville"]}</span></div>'
                f'<div style="font-size:0.88rem;line-height:1.85;">'
                f'Devis TTC : <b>{fmt(arow["montant_devis_ttc"])}</b><br>'
                f'Facture TTC : <b>{fmt(arow["montant_facture_ttc"]) if pd.notna(arow["montant_facture_ttc"]) else "Non émise"}</b><br>'
                f'Prime MPR prévue : <b style="color:#1725C7;">{fmt(arow["montant_mpr_prevu"])}</b>'
                f"</div></div>",
                unsafe_allow_html=True,
            )

            if ok_pieces and ok_rdv and ok_facture and ok_mnt:
                st.markdown('<span class="badge badge-ok">Conforme Anah</span> &nbsp; Toutes les règles CRM sont validées.', unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge badge-crit">Blocage préventif</span> &nbsp; Anomalie détectée avant soumission Anah.', unsafe_allow_html=True)
                if not ok_pieces:
                    st.warning(f"Pièces manquantes : {arow['pieces_manquantes']}")
                if not ok_rdv:
                    st.warning("Date de rendez-vous France Rénov' manquante.")
                if not ok_facture:
                    st.warning("Facture finale absente : dépôt de demande de solde impossible.")
                if not ok_mnt:
                    st.warning(f"Écart devis / facture de {arow['ecart_devis_facture']:+,.2f} €.")

    with c_a2:
        st.markdown('<div class="panel-title">Lecture et recoupement de pièce justificative</div>', unsafe_allow_html=True)
        uploaded_doc = st.file_uploader("Déposer un justificatif fictif (PDF ou TXT)", type=["pdf", "txt"])
        if uploaded_doc and not dossiers_eligibles.empty:
            if uploaded_doc.name.lower().endswith(".pdf"):
                doc_text = "\n".join([p.extract_text() or "" for p in PdfReader(uploaded_doc).pages])
            else:
                doc_text = uploaded_doc.read().decode("utf-8", errors="replace")
            extracted, checks = analyze_uploaded_document(doc_text, arow, api_key=api_key)
            st.json(extracted)
            if checks:
                st.dataframe(pd.DataFrame(checks), use_container_width=True, hide_index=True)
            else:
                st.warning("Aucun champ structuré détecté dans le document.")

# Onglet 4 : Analyse et hygiène CRM
with tab4:
    c_g1, c_g2 = st.columns(2, gap="large")
    with c_g1:
        st.markdown('<div class="panel-title">Volume de dossiers par étape</div>', unsafe_allow_html=True)
        sc = df_view["statut"].value_counts().reset_index()
        sc.columns = ["Statut", "Nombre"]
        fig1 = px.bar(sc, x="Nombre", y="Statut", orientation="h", color_discrete_sequence=["#1725C7"])
        fig1.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="#FFF",
            plot_bgcolor="#FFF",
            font=dict(family="Plus Jakarta Sans", size=12, color="#161637"),
            xaxis=dict(showgrid=True, gridcolor="#E9F2FB"),
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig1, use_container_width=True)

    with c_g2:
        st.markdown('<div class="panel-title">Répartition des motifs de retour Anah</div>', unsafe_allow_html=True)
        motifs = pd.concat([df_view["motif_complements"].dropna(), df_view["motif_renvoi_solde"].dropna()])
        if not motifs.empty:
            mc = motifs.value_counts().reset_index()
            mc.columns = ["Motif", "Occurrences"]
            fig2 = px.pie(
                mc,
                names="Motif",
                values="Occurrences",
                hole=0.58,
                color_discrete_sequence=["#161637", "#1725C7", "#FFF164", "#5B7CFA", "#94A3B8"],
            )
            fig2.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="#FFF",
                font=dict(family="Plus Jakarta Sans", size=12, color="#161637"),
                legend=dict(orientation="h", yanchor="top", y=-0.08),
            )
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<div class="panel-title" style="margin-top:1.5rem;">Rapport d\'hygiène et anomalies détectées à l\'import</div>', unsafe_allow_html=True)
    st.dataframe(anomalies_df, use_container_width=True, hide_index=True)
