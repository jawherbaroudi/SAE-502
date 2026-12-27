import os
import sys
import yaml
from datetime import datetime
from jinja2 import Template

# lit le yaml et genere les fichiers dans build avec jinja2
def generer():
    fichier = open("inventaire/reseau.yml")
    donnees = yaml.safe_load(fichier)
    fichier.close()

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

# lance le playbook ansible
def deployer():
    if not os.path.exists("playbooks/deployer.yml"):
        print("playbook absent")
        return

    code = os.system("ansible-playbook playbooks/deployer.yml")
    if code != 0:
        sys.exit(1)

# copie les fichiers de build dans un dossier date dans sauvegardes
def sauvegarder():
    if not os.path.exists("build"):
        print("dossier build absent")
        return

    fichiers = os.listdir("build")
    if len(fichiers) == 0:
        print("rien a sauvegarder dans build/")
        return

    if not os.path.exists("sauvegardes"):
        os.mkdir("sauvegardes")

    date = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dossier = "sauvegardes/" + date
    os.mkdir(dossier)

    for nom in fichiers:
        if os.path.isfile("build/" + nom):
            f = open("build/" + nom)
            contenu = f.read()
            f.close()

            f_out = open(dossier + "/" + nom, "w")
            f_out.write(contenu)
            f_out.close()

            print("sauvegarde :", nom)

    print("dossier cree :", dossier)

# verifie qu'une commande est passee en argument
if len(sys.argv) < 2:
    print("Usage : python3 outil/main.py generer | deployer | sauvegarder")
    sys.exit(1)

if sys.argv[1] == "generer":
    generer()
elif sys.argv[1] == "deployer":
    deployer()
elif sys.argv[1] == "sauvegarder":
    sauvegarder()
else:
    print("Commande inconnue")
    sys.exit(1)
