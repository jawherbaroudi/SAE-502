import yaml

# on lit le fichier yaml
fichier = open("inventaire/reseau.yml")
donnees = yaml.safe_load(fichier)
fichier.close()

# on affiche le nom de chaque test
for test in donnees["tests"]:
    print(test["nom"])
