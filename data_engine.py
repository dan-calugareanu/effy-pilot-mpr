# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from config import CONFIG


DATE_COLS = [
    "date_signature", "date_dossier_complet", "date_rdv_france_renov",
    "date_depot_anah", "date_demande_complements", "date_reponse_complements",
    "date_accord_anah", "date_debut_travaux", "date_fin_travaux",
    "date_facture", "date_demande_solde", "date_renvoi_solde",
    "date_renvoi_corrige", "date_versement_solde", "date_dernier_contact"
]


def load_and_clean_data(file_source):
    """
    Charge le CSV CRM, nettoie les anomalies (doublons, formats, dates)
    et retourne (df_clean, anomalies_report).
    """
    df_raw = pd.read_csv(file_source, sep=";")
    anomalies = []

    # 1. Détection et suppression des doublons exacts d'id_dossier
    dup_ids = df_raw[df_raw.duplicated(subset=["id_dossier"], keep="first")]
    if not dup_ids.empty:
        for _, row in dup_ids.iterrows():
            anomalies.append({
                "Type": "Doublon ID dossier (supprimé)",
                "Dossier": row["id_dossier"],
                "Client": row["client"],
                "Détail": f"Ligne dupliquée à l'identique dans l'export CRM (statut : {row['statut']})."
            })
    df = df_raw.drop_duplicates(subset=["id_dossier"], keep="first").copy()

    # 2. Parsing des dates
    for col in DATE_COLS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    ref_date = pd.to_datetime(CONFIG["DATE_REFERENCE"])

    # 3. Détection des dossiers sans chargé de projets assigné
    no_cp = df[df["charge_de_projets"].isna() | (df["charge_de_projets"].astype(str).str.strip() == "")]
    for _, row in no_cp.iterrows():
        anomalies.append({
            "Type": "Chargé de projets manquant",
            "Dossier": row["id_dossier"],
            "Client": row["client"],
            "Détail": f"Aucun CP assigné (statut : {row['statut']}, MPR : {row['montant_mpr_prevu']:,.2f} €)."
        })
    df["charge_de_projets"] = df["charge_de_projets"].fillna("Non assigné")

    # 4. Téléphone manquant
    no_tel = df[df["telephone"].isna() | (df["telephone"].astype(str).str.strip() == "")]
    for _, row in no_tel.iterrows():
        anomalies.append({
            "Type": "Coordonnée manquante",
            "Dossier": row["id_dossier"],
            "Client": row["client"],
            "Détail": "Numéro de téléphone absent (bloque les relances SMS)."
        })

    # 5. Anomalies chronologiques (ex: demande solde avant facture)
    bad_chrono = df[df["date_demande_solde"].notna() & df["date_facture"].notna() & (df["date_demande_solde"] < df["date_facture"])]
    for _, row in bad_chrono.iterrows():
        anomalies.append({
            "Type": "Incohérence chronologique",
            "Dossier": row["id_dossier"],
            "Client": row["client"],
            "Détail": f"Demande de solde ({row['date_demande_solde'].strftime('%Y-%m-%d')}) antérieure à la facture ({row['date_facture'].strftime('%Y-%m-%d')})."
        })

    # 6. Écarts financiers Devis TTC vs Facture TTC
    df["ecart_devis_facture"] = np.where(
        df["montant_facture_ttc"].notna(),
        (df["montant_facture_ttc"] - df["montant_devis_ttc"]).round(2),
        0.0
    )
    df["has_ecart_financier"] = df["montant_facture_ttc"].notna() & (df["ecart_devis_facture"].abs() > CONFIG["TOLERANCE_ECART_MONTANT_EUR"])

    for _, row in df[df["has_ecart_financier"]].iterrows():
        anomalies.append({
            "Type": "Écart Devis / Facture TTC",
            "Dossier": row["id_dossier"],
            "Client": row["client"],
            "Détail": f"Devis : {row['montant_devis_ttc']:,.2f} € vs Facture : {row['montant_facture_ttc']:,.2f} € (écart : {row['ecart_devis_facture']:+,.2f} €)."
        })

    # 7. Clients multi-dossiers
    dup_clients = df[df.duplicated(subset=["client"], keep=False)]
    for client_name, grp in dup_clients.groupby("client"):
        ids = ", ".join(grp["id_dossier"].tolist())
        anomalies.append({
            "Type": "Client multi-dossiers / doublon fiche",
            "Dossier": ids,
            "Client": client_name,
            "Détail": f"{len(grp)} dossiers actifs ou historiques rattachés à ce nom."
        })

    # 8. Calcul des indicateurs métier (Reste à charge, Acompte 40%, Ancienneté étape)
    df["reste_a_charge"] = (df["montant_devis_ttc"] - df["montant_mpr_prevu"]).clip(lower=0).round(2)
    df["acompte_40_rac"] = (df["reste_a_charge"] * CONFIG["TAUX_ACOMPTE_RAC"]).round(2)

    df = df.apply(lambda r: _compute_action_priority(r, ref_date), axis=1)
    anomalies_df = pd.DataFrame(anomalies)
    return df, anomalies_df


def _compute_action_priority(row, ref_date):
    """
    Calcule pour chaque dossier :
    - jours_etape : ancienneté dans l'étape actuelle
    - niveau_urgence : Critique / À traiter / Sous contrôle / Soldé
    - score_urgence : score numérique pour trier la file d'action du CP
    - action_recommandee : action concrète à réaliser aujourd'hui
    """
    statut = row["statut"]
    jours_etape = 0
    niveau = "Sous contrôle"
    score = 10
    action = "Suivi standard"

    jours_sans_contact = (ref_date - row["date_dernier_contact"]).days if pd.notna(row["date_dernier_contact"]) else 999

    if statut == "Soldé":
        niveau = "Soldé"
        score = 0
        action = "Dossier clos (solde encaissé)"

    elif statut == "Compléments demandés par l'Anah":
        jours_etape = (ref_date - row["date_demande_complements"]).days if pd.notna(row["date_demande_complements"]) else 0
        niveau = "Critique"
        score = 100 + jours_etape
        motif = row["motif_complements"] if pd.notna(row["motif_complements"]) else "Non précisé"
        action = f"Répondre à l'Anah ({motif})"

    elif statut == "Prêt à déposer":
        jours_etape = (ref_date - row["date_dossier_complet"]).days if pd.notna(row["date_dossier_complet"]) else 0
        niveau = "Critique"
        score = 95 + jours_etape
        action = "Déposer le dossier sur le portail Anah (cash bloqué)"

    elif statut == "Travaux terminés – solde à demander":
        jours_etape = (ref_date - row["date_fin_travaux"]).days if pd.notna(row["date_fin_travaux"]) else 0
        if pd.isna(row["date_facture"]):
            niveau = "Critique"
            score = 92 + jours_etape
            action = "Relancer facture sous-traitant avant demande de solde"
        elif row["has_ecart_financier"]:
            niveau = "Critique"
            score = 90 + jours_etape
            action = f"BLOQUÉ : Corriger écart devis/facture ({row['ecart_devis_facture']:+,.2f} €) avant solde"
        elif jours_etape > CONFIG["SEUIL_DEMANDE_SOLDE_JOURS"]:
            niveau = "Critique"
            score = 85 + jours_etape
            action = f"Déposer demande de solde Anah immédiatement ({jours_etape} j depuis fin travaux)"
        else:
            niveau = "À traiter"
            score = 65 + jours_etape
            action = f"Préparer et déposer demande de solde ({row['montant_mpr_prevu']:,.0f} €)"

    elif statut == "Collecte des pièces":
        jours_etape = (ref_date - row["date_signature"]).days if pd.notna(row["date_signature"]) else 0
        pieces = row["pieces_manquantes"] if pd.notna(row["pieces_manquantes"]) else "Pièces à vérifier"
        if jours_etape > CONFIG["SEUIL_COLLECTE_JOURS"] or jours_sans_contact > CONFIG["SEUIL_RELANCE_INACTIVITE_JOURS"]:
            niveau = "Critique"
            score = 80 + min(jours_etape, 60)
            action = f"Relance urgente ({int(row['nb_relances_client'])} relances) : {pieces}"
        else:
            niveau = "À traiter"
            score = 55 + jours_etape
            action = f"Relancer pièces manquantes : {pieces}"

    elif statut == "Accordé – travaux à planifier":
        jours_etape = (ref_date - row["date_accord_anah"]).days if pd.notna(row["date_accord_anah"]) else 0
        if jours_etape > 30:
            niveau = "À traiter"
            score = 50 + jours_etape
            action = f"Planifier démarrage chantier avec {row['sous_traitant']} ({jours_etape} j post-accord)"
        else:
            niveau = "Sous contrôle"
            score = 30 + jours_etape
            action = f"Confirmer date démarrage chantier ({row['sous_traitant']})"

    elif statut == "Solde demandé":
        jours_etape = (ref_date - row["date_demande_solde"]).days if pd.notna(row["date_demande_solde"]) else 0
        if row["has_ecart_financier"]:
            niveau = "Critique"
            score = 78 + jours_etape
            action = f"Risque renvoi Anah : écart devis/facture ({row['ecart_devis_facture']:+,.2f} €) détecté"
        elif jours_etape > CONFIG["SEUIL_VERSEMENT_SOLDE_JOURS"]:
            niveau = "À traiter"
            score = 60 + jours_etape
            action = f"Relancer Anah sur paiement solde ({jours_etape} j > médiane 60 j)"
        else:
            niveau = "Sous contrôle"
            score = 20 + jours_etape
            action = f"En attente versement Anah ({jours_etape} j)"

    elif statut == "En instruction Anah":
        jours_etape = (ref_date - row["date_depot_anah"]).days if pd.notna(row["date_depot_anah"]) else 0
        if jours_etape > CONFIG["SEUIL_INSTRUCTION_ANAH_JOURS"]:
            niveau = "À traiter"
            score = 58 + jours_etape
            action = f"Instruction Anah longue ({jours_etape} j > médiane 87 j) : vérifier portail"
        else:
            niveau = "Sous contrôle"
            score = 15 + jours_etape
            action = f"Instruction Anah en cours ({jours_etape} j)"

    elif statut == "Travaux en cours":
        jours_etape = (ref_date - row["date_debut_travaux"]).days if pd.notna(row["date_debut_travaux"]) else 0
        niveau = "Sous contrôle"
        score = 25 + jours_etape
        action = f"Suivi chantier en cours ({row['sous_traitant']})"

    row["jours_etape"] = int(jours_etape)
    row["jours_sans_contact"] = int(jours_sans_contact) if jours_sans_contact != 999 else None
    row["niveau_urgence"] = niveau
    row["score_urgence"] = score
    row["action_recommandee"] = action
    return row
