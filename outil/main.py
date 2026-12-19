import sys
import yaml

# lit le fichier yaml et affiche les vlans
def generer():
    fichier = open("inventaire/reseau.yml")
    donnees = yaml.safe_load(fichier)
    fichier.close()

    print(donnees["entreprise"])
    for vlan in donnees["vlans"]:
        print(vlan["id"], vlan["nom"], vlan["reseau"], vlan["passerelle"])

# verifie qu'une commande est passee en argument
if len(sys.argv) < 2:
    print("Usage : python3 outil/main.py generer")
    sys.exit(1)

if sys.argv[1] == "generer":
    generer()
else:
    print("Commande inconnue")
    sys.exit(1)
