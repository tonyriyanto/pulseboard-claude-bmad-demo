# PRD — PulseBoard (Product Requirements Document)

## 1. Vision produit
**PulseBoard** fournit aux équipes techniques et métiers un tableau de bord statique, lisible et instantané de l'état de santé de leur projet (KPI clés, statut global et journal des livraisons), généré en Python à partir de fichiers versionnés dans Git.

Le produit sert également de démonstrateur vivant du développement autonome piloté par **BMAD-METHOD** : chaque évolution demandée via GitHub Issue est formalisée dans `docs/stories/`, développée avec tests automatisés et publiée automatiquement sur GitHub Pages.

## 2. Utilisateurs cibles
- **Équipes Engineering / DevOps** : souhaitent consulter en un coup d'œil les indicateurs clés et l'historique des livraisons.
- **Parties prenantes / Management** : veulent un statut clair sans se connecter à un outil de monitoring complexe.
- **Agents autonomes (Claude Code)** : s'appuient sur ce PRD et l'architecture pour implémenter les nouvelles stories de manière cohérente.

## 3. Exigences fonctionnelles (Socle MVP — v0.1)
1. **Lecture des métriques** : charger les métriques depuis `data/metrics.yaml` (titre du projet, sous-titre, liste de KPI avec valeur, unité, cible, tendance et statut).
2. **Évaluation du statut global** : déterminer automatiquement l'état global du système (`operational`, `degraded`, `outage`) à partir des statuts individuels des KPI :
   - Si au moins un KPI est `critical` → statut global `outage`
   - Sinon si au moins un KPI est `warning` → statut global `degraded`
   - Sinon → statut global `operational`
3. **Rendu du tableau de bord HTML** : générer un fichier autonome `dist/index.html` responsive, épuré et lisible sur écran projeté, affichant :
   - En-tête (nom du projet, sous-titre, badge de statut global, horodatage UTC de génération)
   - Grille de cartes KPI (nom, valeur formatée, unité, tendance, description, badge de statut)
   - Section **« Livré par Claude × BMAD »** listant automatiquement toutes les stories au statut `Done` présentes dans `docs/stories/`
4. **CLI simple** : permettre de générer le site en une commande (`python -m pulseboard build`).

## 4. Exigences non-fonctionnelles
- **Simplicité** : zéro base de données, zéro dépendance lourde, build en moins de 2 secondes.
- **Qualité** : toute nouvelle fonctionnalité doit être couverte par des tests unitaires `pytest`.
- **Autonomie HTML** : le fichier `dist/index.html` généré ne doit dépendre d'aucun CDN externe bloquant afin de fonctionner même hors ligne.
- **Traçabilité** : chaque story livrée possède un fichier dédié dans `docs/stories/` avec frontmatter YAML standardisé.
