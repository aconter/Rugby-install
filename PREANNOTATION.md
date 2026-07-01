# Pré-annotation — Paramètres et décisions

> Historique des réglages testés sur la vidéo RCO-SC GRAULHET et justifications.

---

## Paramètres actuels (validés)

| Paramètre | Valeur | Rôle |
|-----------|--------|------|
| `conf` | `0.10` | Seuil de confiance — détecte quasi tous les joueurs y compris loin de la caméra |
| `iou` | `0.20` | NMS — supprime les boîtes qui se chevauchent à plus de 20% |
| `max_det` | `35` | Maximum de détections par frame (30 joueurs + arbitres + marge) |
| `agnostic_nms` | `True` | NMS global toutes classes — élimine les sous-détections corps/torse/jambes |
| `model` | `yolov8n.pt` | Modèle générique COCO — sera remplacé par le modèle rugby entraîné en Phase 2 |
| `step` | `10` | 1 frame annotée sur 10 à 5fps = ~1 frame toutes les 2 secondes |

---

## Historique des itérations

| Essai | conf | iou | Résultat | Décision |
|-------|------|-----|----------|----------|
| 1 | 0.35 | 0.70 (défaut) | Trop de manqués, joueurs loin non détectés | ❌ Trop haut |
| 2 | 0.10 | 0.70 (défaut) | Beaucoup de détections, triples boîtes sur même joueur | ❌ NMS insuffisant |
| 3 | 0.10 | 0.40 | Mieux mais encore des doublons en jeu courant | ❌ IOU encore trop haut |
| 4 | 0.15 | 0.25 | Amélioration, quelques superpositions restantes | 🔄 Pas encore optimal |
| 5 | 0.15 | 0.15 | Bonne réduction des doublons, peu de manqués | 🔄 Proche |
| 6 | 0.25 | 0.10 | Trop de manqués (conf trop haute) | ❌ Trop haut |
| 7 | 0.20 | 0.10 | Bon mais manque encore des joueurs | 🔄 |
| 8 | 0.15 | 0.15 + agnostic_nms + max_det=35 | Nette amélioration des sous-détections | 🔄 |
| 9 | 0.15 | 0.20 + agnostic_nms + max_det=35 | Bon compromis détection/superposition | ✅ Proche |
| **10** | **0.10** | **0.20 + agnostic_nms + max_det=35** | **Maximum de détections, superpositions acceptables** | **✅ Validé** |

---

## Problèmes connus et leur traitement

### Superpositions dans les rucks / mêlées
**Cause :** joueurs physiquement collés — inévitable avec un modèle générique.  
**Traitement :** accepté. Corriger manuellement dans CVAT les boîtes les plus aberrantes.  
**Solution long terme :** le modèle entraîné sur rugby Phase 2 gérera mieux les contacts.

### Sous-détections (corps + torse + jambes séparés)
**Cause :** YOLO générique détecte les parties du corps indépendamment à conf basse.  
**Traitement :** `agnostic_nms=True` + `iou=0.20` supprime la majorité.  
**Résiduel :** quelques doublons dans les zones denses — suppression manuelle dans CVAT.

### Spectateurs détectés comme joueurs
**Cause :** YOLO ne distingue pas joueur / spectateur.  
**Traitement :** suppression manuelle dans CVAT (tribune bien visible = facile à identifier).  
**Solution long terme :** modèle rugby entraîné Phase 2 — spécialisé terrain uniquement.

### Joueurs très loin (fond de terrain)
**Cause :** petite taille dans l'image → conf naturellement basse.  
**Traitement :** `conf=0.10` permet de les capturer. Quelques manqués résiduels ajoutés manuellement.

---

## Ce que la pré-annotation NE résout PAS (prévu Phase 4+)

| Problème | Phase de résolution | Technique |
|----------|--------------------|-----------| 
| ID cohérent entre frames | Phase 4 | StrongSORT / DeepSORT |
| Joueur qui sort du cadre et revient | Phase 4 | Re-identification StrongSORT |
| Distinction équipe 1 / équipe 2 | Manuel Phase 1 + Phase 2 modèle | Couleur maillot → classification |
| Numéro de maillot → joueur réel | Phase 5 | OCR EasyOCR sur crops |
| Détection ballon précise | Phase 3 | Modèle entraîné sur 100 frames ballon |

---

## Pipeline qualité vidéo (avant YOLO)

Le script `scripts/deblur.py` améliore automatiquement la vidéo avant la détection.
Il tourne dans le container pipeline — aucune dépendance à installer.

| Étape | Technique | Paramètre | Effet |
|-------|-----------|-----------|-------|
| 1 | White balance (gray world) | automatique | Couleurs cohérentes quelle que soit la lumière outdoor |
| 2 | Saturation boost | `--saturation` (défaut 1.3) | Maillots plus distincts → team1/team2 mieux séparés |
| 3 | Bilateral filter | automatique | Débruite sans flouter les contours des joueurs |
| 4 | Unsharp masking | `--strength` (défaut 1.5) | Accentue les détails et numéros de maillot |
| 5 | CLAHE | automatique | Corrige les zones soleil/ombre sur le terrain |
| 6 | Gamma correction | `--gamma` (défaut 1.1) | Légère clarification pour le contre-jour |

### Paramètres workflow

| Paramètre | Défaut | Quand changer |
|-----------|--------|---------------|
| `deblur` | `true` | Mettre `false` si vidéo déjà nette |
| `deblur_strength` | `1.5` | Monter à `2.0-2.5` si vidéo très floue |
| `deblur_gamma` | `1.1` | Monter à `1.3-1.5` si vidéo sombre / contre-jour |
| `deblur_saturation` | `1.3` | Monter à `1.5-1.8` si maillots très similaires |

### Relancer le traitement sur une vidéo existante

Si tu changes les paramètres, supprime le cache pour forcer le recalcul :
```bash
ssh antoine@78.46.241.245 "rm ~/rugby-videos/<VIDEO>_5fps_net.mp4"
```
Puis relance le workflow normalement.

---

## Procédure complète pré-annotation

```
1. Uploader la vidéo sur le VPS
   scp "video.mp4" antoine@78.46.241.245:~/rugby-videos/

2. Lancer le workflow GitHub Actions
   → "Pré-annoter une vidéo (CVAT)"
   → video: video.mp4 | confidence: 0.10 | step: 10

3. Attendre le ✅ (10-15 min sur CPU)

4. Télécharger le JSON généré
   scp antoine@78.46.241.245:"/home/antoine/rugby-ai/data/outputs/video_5fps_cvat.json" "C:\Users\Antoine\Downloads\"

5. Importer dans CVAT
   → Task → Actions → Import annotations → COCO 1.0 → fichier JSON → OK

6. Corriger dans CVAT
   - player_team1 → player_team2 (équipe adverse)
   - player_team1 → referee (arbitres)
   - Supprimer boîtes parasites (spectateurs, doublons évidents)
   - Ajouter manuellement les joueurs manquants
```

---

## Objectif Phase 1

- **300 frames annotées** proprement (joueurs, équipes, arbitres)
- Tolérance : quelques superpositions dans les contacts — acceptable
- Priorité : représentativité (toutes les situations de jeu) > perfection frame par frame
