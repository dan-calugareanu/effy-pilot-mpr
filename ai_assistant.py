# -*- coding: utf-8 -*-
import json
import re
import requests


def _call_llm(prompt: str, api_key: str, system: str = "Tu es un assistant opérationnel pour Effy Rénov."):
    """Appelle Gemini (SDK officiel google-genai) ou OpenAI selon la clé."""
    key = (api_key or "").strip()
    if not key:
        return None, "Modèle local (aucune clé saisie)"

    # 1. Appel Gemini (clé AQ... ou AIza...)
    if not key.startswith("sk-"):
        # Essai avec le SDK officiel google-genai (compatible AQ... et AIza...)
        try:
            from google import genai
            client = genai.Client(api_key=key)
            resp = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=f"{system}\n\n{prompt}",
            )
            if resp and getattr(resp, "text", None):
                return resp.text.strip(), "Gemini (gemini-3.8-flash)"
        except Exception:
            pass

        # Essai en REST direct si le SDK n'est pas installé
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent?key={key}"
            r = requests.post(
                url,
                json={
                    "system_instruction": {"parts": [{"text": system}]},
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.3
                                         "thinkingConfig": {"thinkingBudget": 0},
                                        },
                },
                timeout=15,
            )
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            return text, "Gemini (gemini-3.8-flash)"
        except Exception as exc:
            return None, "Modèle local (Gemini indisponible momentanément)"

    # 2. Appel OpenAI (clé sk-...)
    try:
        r = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini",
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=15,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
        return text, "OpenAI (gpt-4o-mini)"
    except Exception as exc:
        return None, f"Erreur OpenAI : {exc}"


def generate_relance_message(row, canal: str = "Email", api_key: str = ""):
    """Rédige une relance client (Email ou SMS) pour un dossier en collecte de pièces."""
    client = row["client"]
    dossier = row["id_dossier"]
    pieces = row["pieces_manquantes"] or "les justificatifs demandés"
    jours = int(row["jours_etape"])
    nb_rel = int(row["nb_relances_client"] or 0)
    cp = row["charge_de_projets"]

    prompt = (
        f"Rédige une relance client en français pour Effy Rénov (canal : {canal}).\n"
        f"- Client : {client}\n- Dossier : {dossier}\n- Pièces manquantes : {pieces}\n"
        f"- En attente depuis : {jours} jours\n- Relances déjà envoyées : {nb_rel}\n"
        f"- Signé par : {cp}, chargé de projets Effy Rénov.\n"
        f"Si SMS : 300 caractères max. Si Email : objet + corps court et structuré."
    )

    ai_text, engine = _call_llm(prompt, api_key)
    if ai_text:
        return ai_text, engine

    # Repli local si pas de clé ou erreur
    if canal == "SMS":
        return (
            f"Bonjour {client}, votre dossier MaPrimeRénov' ({dossier}) est en attente depuis {jours} j. "
            f"Merci de nous transmettre : {pieces} afin de déposer votre demande à l'Anah. — {cp}, Effy Rénov",
            engine,
        )
    return (
        f"Objet : Votre dossier MaPrimeRénov' ({dossier}) – pièces attendues\n\n"
        f"Bonjour {client},\n\n"
        f"Pour avancer sur le dépôt de votre dossier auprès de l'Anah (en attente depuis {jours} jours), "
        f"il nous manque encore les éléments suivants :\n- {pieces}\n\n"
        f"Pouvez-vous nous les transmettre en répondant à ce message ou par SMS ?\n\n"
        f"Merci d'avance,\n{cp}\nChargé de projets – Effy Rénov",
        engine,
    )


def analyze_uploaded_document(doc_text: str, arow, api_key: str = ""):
    """Extrait les infos clés d'un justificatif et les recoupe avec le dossier CRM."""
    extracted = {}
    if api_key and api_key.strip():
        prompt = (
            "Extrais au format JSON strict (sans texte autour) les champs suivants depuis ce document :\n"
            '{"client": "...", "code_postal": "...", "montant_ttc": 0.0, "type_document": "..."}\n\n'
            f"Document :\n{doc_text[:4000]}"
        )
        raw, _ = _call_llm(prompt, api_key, system="Tu extrais des données JSON strictes.")
        if raw:
            m = re.search(r"\{.*\}", raw, re.S)
            if m:
                try:
                    extracted = json.loads(m.group(0))
                except json.JSONDecodeError:
                    extracted = {}

    if not extracted:
        cp_m = re.search(r"\b(\d{5})\b", doc_text)
        mnt_m = re.search(r"(\d[\d\s]*[.,]\d{2})\s*€", doc_text)
        extracted = {
            "client": arow["client"] if arow["client"].lower() in doc_text.lower() else "Non détecté",
            "code_postal": cp_m.group(1) if cp_m else "Non détecté",
            "montant_ttc": float(mnt_m.group(1).replace(" ", "").replace(",", ".")) if mnt_m else None,
            "type_document": "Justificatif importé",
        }

    checks = []
    if extracted.get("client"):
        ok = str(arow["client"]).lower() in str(extracted["client"]).lower()
        checks.append({"Champ": "Client", "Document": extracted["client"], "CRM": arow["client"], "Statut": "OK" if ok else "Écart"})
    if extracted.get("code_postal"):
        ok = str(arow["code_postal"]) == str(extracted["code_postal"])
        checks.append({"Champ": "Code postal", "Document": extracted["code_postal"], "CRM": arow["code_postal"], "Statut": "OK" if ok else "Écart"})
    if extracted.get("montant_ttc") is not None:
        ref = arow["montant_devis_ttc"]
        ok = abs(float(extracted["montant_ttc"]) - float(ref)) <= 1.0
        checks.append({"Champ": "Montant TTC", "Document": f"{float(extracted['montant_ttc']):.2f} €", "CRM": f"{float(ref):.2f} €", "Statut": "OK" if ok else "Écart"})

    return extracted, checks
