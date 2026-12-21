import os
import sys
import yaml
from jinja2 import Template

# lit le yaml et genere les fichiers dans build avec jinja2
def generer():
    fichier = open("inventaire/reseau.yml")
    donnees = yaml.safe_load(fichier)
    fichier.close()

    # evite une erreur si templates existe pas encore apres un clone
    if not os.path.exists("templates"):
        print("dossier templates absent")
        return

    if not os.path.exists("build"):
        os.mkdir("build")

    fichiers = os.listdir("templates")
    nb = 0

    for nom in fichiers:
        if nom.endswith(".j2"):
            f = open("templates/" + nom)
            contenu = f.read()
            f.close()

            modele = Template(contenu)
            resultat = modele.render(donnees)

            nom_sortie = nom.replace(".j2", "")
            f_out = open("build/" + nom_sortie, "w")
            f_out.write(resultat)
            f_out.close()

            print("genere :", nom_sortie)
            nb = nb + 1

    if nb == 0:
        print("aucun template .j2 dans templates/")

# verifie qu'une commande est passee en argument
if len(sys.argv) < 2:
    print("Usage : python3 outil/main.py generer")
    sys.exit(1)

if sys.argv[1] == "generer":
    generer()
else:
    print("Commande inconnue")
    sys.exit(1)
