# -*- coding: utf-8 -*-
"""
Configuration centralisée d'Effy Pilot MPR.
Modifiable en direct pendant la démonstration (seuils SLA, tolérance financière, paramètres).
"""

CONFIG = {
    "DATE_REFERENCE": "2026-11-30",  # Date de l'export CRM fourni
    "SEUIL_COLLECTE_JOURS": 24,        # Médiane observée : 24 jours
    "SEUIL_RELANCE_INACTIVITE_JOURS": 5,  # Alerte si aucune relance depuis 7 jours
    "SEUIL_DEPOT_JOURS": 7,            # Médiane observée : 7 jours
    "SEUIL_INSTRUCTION_ANAH_JOURS": 87,# Médiane observée : 87 jours
    "SEUIL_DEMANDE_SOLDE_JOURS": 18,   # Médiane observée : 18 jours après fin travaux
    "SEUIL_VERSEMENT_SOLDE_JOURS": 60, # Médiane observée : 60 jours après demande
    "TOLERANCE_ECART_MONTANT_EUR": 1.00, # Tolérance max entre Devis TTC et Facture TTC
    "TAUX_ACOMPTE_RAC": 0.40,          # 40 % d'acompte sur le reste à charge
}

COLORS = {
    "EFFY_GREEN": "#00B074",
    "EFFY_DARK": "#0F2537",
    "CRITIQUE": "#E63946",
    "ALERTE": "#F4A261",
    "OK": "#2A9D8F",
}
