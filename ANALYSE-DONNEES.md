# Analyse des données joueurs

Du JSON de tracking au dashboard d'analyse tactique.

---

## Contexte

Une fois les vidéos annotées et le modèle de détection entraîné, chaque match produit un fichier JSON contenant la position et l'identité de chaque joueur à chaque frame. C'est ce fichier qui constitue la matière première de toute l'analyse.

---

## Format du JSON de tracking

```json
{
  "frame": 142,
  "timestamp_sec": 5.68,
  "joueurs": [
    { "id": 3, "equipe": "A", "x": 245, "y": 312, "width": 40, "height": 90, "vitesse_px_frame": 4.2 },
    { "id": 7, "equipe": "B", "x": 189, "y": 298, "width": 38, "height": 88, "vitesse_px_frame": 2.1 }
  ]
}
```

- `id` — stable entre les frames grâce à DeepSORT
- `x, y, width, height` — bounding box du joueur dans l'image
- `vitesse_px_frame` — calculée entre deux frames consécutives

---

## Analyses réalisables

### Statistiques individuelles

- **Distance** — distance totale parcourue sur le match
- **Vitesse** — vitesse max et moyenne par joueur
- **Heatmap** — zones du terrain les plus fréquentées
- **Zones** — temps passé dans chaque tiers du terrain

### Analyse collective

- **Formation** — disposition des 15 joueurs à un instant donné
- **Espacement** — distances inter-joueurs, compacité défensive
- **Phases** — détection automatique mêlée / touche / ruck / jeu ouvert

### Patterns tactiques (clustering)

En appliquant K-Means ou DBSCAN sur les séquences de positions :

- Schémas d'attaque récurrents (alignements, soutiens, placement des backs)
- Organisation défensive (ligne défensive, marquage)
- Tendances de l'équipe adverse pour le scouting

---

## Lien avec le stage en Inde

Le JSON de tracking servira de dataset de travail concret pendant le stage :

| Semaines | Matière | Application Rugby AI |
|---|---|---|
| Sem. 1–2 | Python, NumPy, Pandas | Lire le JSON, calculer vitesses et distances |
| Sem. 3 | Statistiques | Stats descriptives par joueur, évaluation des modèles |
| Sem. 5–6 | Machine Learning supervisé | Classifier automatiquement les phases de jeu |
| Sem. 7 | Clustering, Feature Engineering | Identifier les patterns tactiques récurrents |
| Sem. 8 | Deep Learning, TensorFlow/Keras | Améliorer la détection, modèle de prédiction |
| Sem. 10 | Time Series | Analyser les trajectoires dans le temps |

---

## Infrastructure

### Entraînement (GPU externe)

Le VPS actuel est CPU-only — l'entraînement YOLO/DeepSORT se fait sur des services cloud :

| Service | Coût | Usage |
|---|---|---|
| Google Colab / Kaggle | Gratuit | Prototypage, tests rapides |
| RunPod / Vast.ai | ~0.30 €/h | Entraînement final |

Budget estimé sur 1 an : **20–50 €**

### Inférence et visualisation (VPS existant)

Une fois entraîné, le modèle tourne sur le VPS dans un container Podman :

```
Vidéo → Podman (YOLO + DeepSORT) → JSON positions → Grafana dashboard
```

Aucun changement d'infrastructure nécessaire avant la phase d'inférence.

---

## Planning

| Période | Travaux |
|---|---|
| Mois 1–2 | Infrastructure VPS, CVAT, Monitoring ✅ |
| Mois 3–4 | Import vidéos, annotation ~1000 frames dans CVAT |
| Mois 5 | Stage Inde — Python, ML, Deep Learning sur données réelles |
| Mois 6–7 | Entraînement YOLO, détection basique fonctionnelle |
| Mois 8–9 | Intégration DeepSORT, IDs stables pendant le jeu |
| Mois 10–11 | Analyse tactique, heatmaps, classification des phases |
| Mois 12 | Pipeline complet + dashboard Grafana avec stats en temps réel |
