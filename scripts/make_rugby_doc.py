from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# Marges
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(2.5)
    section.right_margin  = Cm(2.5)

def set_run(run, bold=False, size=11, color=None, font="Arial"):
    run.bold = bold
    run.font.name = font
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor(*color)

def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after  = Pt(6)
    run = p.add_run(text)
    set_run(run, bold=True, size=15, color=(30, 100, 180))
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '4')
    bottom.set(qn('w:color'), '1E64B4')
    pBdr.append(bottom)
    pPr.append(pBdr)

def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text)
    set_run(run, bold=True, size=12, color=(50, 50, 50))

def body(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    run = p.add_run(text)
    set_run(run, size=11)

def bullet(doc, prefix, text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(prefix + " ")
    set_run(r1, bold=True, size=11)
    r2 = p.add_run(text)
    set_run(r2, size=11)

def code_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(6)
    p.paragraph_format.left_indent  = Cm(0.8)
    run = p.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(30, 120, 30)
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), 'F2F2F2')
    p._p.get_or_add_pPr().append(shd)

def add_table(doc, headers, rows, col_widths):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Inches(col_widths[i])
        p = cell.paragraphs[0]
        run = p.add_run(h)
        set_run(run, bold=True, size=10, color=(255, 255, 255))
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear')
        shd.set(qn('w:fill'), '1E64B4')
        cell._tc.get_or_add_tcPr().append(shd)
    for ri, row_data in enumerate(rows):
        row = table.rows[ri + 1]
        fill = 'F0F5FF' if ri % 2 == 0 else 'FFFFFF'
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            cell.width = Inches(col_widths[ci])
            p = cell.paragraphs[0]
            run = p.add_run(val)
            set_run(run, size=10)
            shd = OxmlElement('w:shd')
            shd.set(qn('w:val'), 'clear')
            shd.set(qn('w:fill'), fill)
            cell._tc.get_or_add_tcPr().append(shd)
    doc.add_paragraph()

# ── TITRE ────────────────────────────────────────────────────────────────────
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(30)
p.paragraph_format.space_after  = Pt(6)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Rugby AI")
set_run(r, bold=True, size=28, color=(30, 100, 180))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4)
r = p.add_run("Analyse des donnees joueurs")
set_run(r, bold=True, size=17, color=(60, 60, 60))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(40)
r = p.add_run("Du JSON de tracking au dashboard d'analyse tactique")
set_run(r, size=12, color=(120, 120, 120))

doc.add_page_break()

# ── 1. CONTEXTE ──────────────────────────────────────────────────────────────
h1(doc, "1. Contexte")
body(doc,
    "L'objectif de cette phase du projet est d'exploiter les donnees de tracking "
    "des joueurs produites par le pipeline de vision par ordinateur (CVAT + YOLO + DeepSORT) "
    "pour en extraire des informations tactiques et statistiques utiles au staff sportif.")
body(doc,
    "Une fois les videos annotees et le modele de detection entraine, chaque match "
    "produit un fichier JSON structuree contenant la position et l'identite de chaque "
    "joueur a chaque frame. C'est ce fichier qui constitue la matiere premiere de "
    "toute l'analyse.")

# ── 2. FORMAT JSON ───────────────────────────────────────────────────────────
h1(doc, "2. Format du JSON de tracking")
body(doc, "Chaque frame du match produit une entree avec les informations suivantes :")
code_block(doc,
'{\n'
'  "frame": 142,\n'
'  "timestamp_sec": 5.68,\n'
'  "joueurs": [\n'
'    { "id": 3, "equipe": "A", "x": 245, "y": 312,\n'
'      "width": 40, "height": 90, "vitesse_px_frame": 4.2 },\n'
'    { "id": 7, "equipe": "B", "x": 189, "y": 298,\n'
'      "width": 38, "height": 88, "vitesse_px_frame": 2.1 }\n'
'  ]\n'
'}')
body(doc,
    "L'id est stable entre les frames grace a DeepSORT. "
    "Les coordonnees x, y, width, height correspondent a la bounding box du joueur dans l'image.")

# ── 3. ANALYSES ──────────────────────────────────────────────────────────────
h1(doc, "3. Analyses realisables")

h2(doc, "3.1  Statistiques individuelles")
body(doc, "A partir des positions brutes, on calcule pour chaque joueur :")
bullet(doc, "Distance :", "distance totale parcourue sur le match")
bullet(doc, "Vitesse :", "vitesse maximale et vitesse moyenne")
bullet(doc, "Heatmap :", "zones du terrain les plus frequentees")
bullet(doc, "Zones :", "temps passe dans chaque tiers du terrain")

h2(doc, "3.2  Analyse collective")
body(doc, "En croisant les positions de tous les joueurs simultanement :")
bullet(doc, "Formation :", "disposition des 15 joueurs a un instant donne")
bullet(doc, "Espacement :", "distances inter-joueurs, compacite defensive")
bullet(doc, "Phases :", "detection automatique melee / touche / ruck / jeu ouvert")

h2(doc, "3.3  Patterns tactiques (clustering)")
body(doc,
    "En appliquant des algorithmes de clustering (K-Means, DBSCAN) sur les sequences "
    "de positions, on identifie des schemas de jeu recurrents :")
bullet(doc, "Attaque :", "alignements, soutiens, placement des backs")
bullet(doc, "Defense :", "ligne defensive, marquage, fermeture des espaces")
bullet(doc, "Scouting :", "tendances de l'equipe adverse pour preparer les matchs")

# ── 4. STAGE ─────────────────────────────────────────────────────────────────
h1(doc, "4. Lien avec le stage en Inde")
body(doc,
    "Le programme du stage couvre exactement les outils necessaires a cette phase du projet. "
    "Le JSON de tracking servira de dataset de travail concret :")

add_table(doc,
    ["Semaines", "Matiere enseignee", "Application Rugby AI"],
    [
        ["Sem. 1-2",  "Python, NumPy, Pandas",           "Lire le JSON, nettoyer, calculer vitesses et distances"],
        ["Sem. 3",    "Statistiques, probabilites",       "Stats descriptives par joueur, evaluation des modeles"],
        ["Sem. 5-6",  "Machine Learning supervise",       "Classifier automatiquement les phases de jeu"],
        ["Sem. 7",    "Clustering, Feature Engineering",  "Identifier les patterns tactiques recurrents"],
        ["Sem. 8",    "Deep Learning, TensorFlow/Keras",  "Ameliorer la detection, modele de prediction"],
        ["Sem. 10",   "Time Series, Forecasting",         "Analyser les trajectoires et mouvements dans le temps"],
    ],
    [1.0, 2.0, 2.8]
)

body(doc,
    "Le stage arrive au bon moment dans le planning : les donnees annotees seront "
    "disponibles avant le depart, ce qui permettra de travailler sur des donnees "
    "reelles plutot que sur des datasets generiques.")

# ── 5. INFRA (court) ─────────────────────────────────────────────────────────
h1(doc, "5. Infrastructure — vue d'ensemble")
body(doc,
    "L'infrastructure se divise en deux environnements selon la phase :")

h2(doc, "Entrainement du modele (GPU externe)")
body(doc,
    "L'entrainement de YOLO et DeepSORT necessite un GPU. "
    "Le VPS actuel etant CPU-only, on utilise des services cloud a la demande :")
bullet(doc, "Prototypage :", "Google Colab / Kaggle (gratuit, 30h/semaine)")
bullet(doc, "Production :", "RunPod / Vast.ai (~0.30 EUR/h) pour l'entrainement final")
bullet(doc, "Budget :", "estime a 20-50 EUR de GPU sur l'annee")

h2(doc, "Inference et visualisation (VPS existant)")
body(doc,
    "Une fois entraine, le modele est deploye sur le VPS dans un container Podman. "
    "Une API Python recoit les videos, retourne le JSON de tracking, "
    "et les statistiques sont visualisees dans Grafana.")

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after  = Pt(6)
p.paragraph_format.left_indent  = Cm(1.2)
run = p.add_run("Video  ->  Podman (YOLO+DeepSORT)  ->  JSON  ->  Grafana dashboard")
run.font.name = "Courier New"
run.font.size = Pt(10)
run.font.color.rgb = RGBColor(30, 100, 180)
shd = OxmlElement('w:shd')
shd.set(qn('w:val'), 'clear')
shd.set(qn('w:fill'), 'EEF4FF')
p._p.get_or_add_pPr().append(shd)

doc.add_paragraph()

# ── 6. PLANNING ──────────────────────────────────────────────────────────────
h1(doc, "6. Planning synthetique")

add_table(doc,
    ["Periode", "Travaux"],
    [
        ["Mois 1-2",   "Infrastructure VPS, CVAT, Monitoring (termine)"],
        ["Mois 3-4",   "Import videos, annotation ~1000 frames dans CVAT"],
        ["Mois 5",     "Stage Inde : Python, ML, Deep Learning sur donnees reelles"],
        ["Mois 6-7",   "Entrainement YOLO, detection basique fonctionnelle"],
        ["Mois 8-9",   "Integrtion DeepSORT, IDs stables pendant le jeu"],
        ["Mois 10-11", "Analyse tactique, heatmaps, classification des phases"],
        ["Mois 12",    "Pipeline complet + dashboard Grafana avec stats en temps reel"],
    ],
    [1.2, 4.6]
)

out = r"C:\Users\Antoine\Downloads\Rugby_AI_Analyse_Donnees.docx"
doc.save(out)
print("Saved:", out)
