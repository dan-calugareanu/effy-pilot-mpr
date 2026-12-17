# Effy Pilot MPR — Copilote d'accélération des dossiers MaPrimeRénov'

Application web développée dans le cadre de l'étude de cas **Alternance Chargé de Projet IA & Automatisation — Effy Rénov**.

## Lancement en local
```bash
pip install -r requirements.txt
streamlit run app.py

## Structure du projet
- `app.py` : Interface web Streamlit (Tour de contrôle CP, Relances IA, Sas anti-rejet Anah, Qualité CRM).
- `config.py` : Seuils métier centralisés (facilement modifiables en direct lors de la soutenance).
- `data_engine.py` : Nettoyage automatique de l'export CRM (dédoublonnage, détection des écarts devis/facture scoring d'urgence).
- `ai_assistant.py` : Génération de relances contextualisées et contrôle documentaire (API OpenAI avec fallback déterministe local).
- `mock_docs/` : Documents fictifs, pour tester le contrôle documentaire en direct.
