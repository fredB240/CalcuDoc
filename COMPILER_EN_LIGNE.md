# Compiler CalcuDoc en ligne (GitHub, gratuit)

GitHub compile l'application sur un ordinateur Windows propre : il n'y a rien à installer sur votre PC. Il faut seulement un compte GitHub gratuit.

## Première compilation

1. **Décompresser** `CalcuDoc_GitHub.zip` sur votre PC (clic droit ▸ Extraire tout).
2. **Créer un dépôt** sur https://github.com/new. Nom : `CalcuDoc`. Laissez les autres réglages, cochez l’ajout d’un README, puis cliquez sur **Create repository**.
   - **Public** : compilation gratuite et sans limite, mais tout le monde peut voir le code.
   - **Private** : code visible de vous seul ; la compilation est décomptée de votre quota mensuel gratuit.
3. **Déposer les fichiers** : **Add file ▸ Upload files**. Ouvrez le dossier `CalcuDoc` décompressé, sélectionnez **tout son contenu** (Ctrl+A), y compris les dossiers `.github` et `exemples`, et faites-le glisser dans la page. Attendez la fin de l'envoi, puis cliquez sur **Commit changes**.
4. **Vérifier que le dossier `.github` est présent** dans la liste des fichiers du dépôt. S'il manque, voyez « Si .github n'a pas été envoyé » plus bas.
5. **Attendre** : onglet **Actions**, ligne « Compiler CalcuDoc ». La compilation démarre toute seule et dure en général de 5 à 15 minutes.
6. **Télécharger** : quand la pastille est verte ✓, cliquez sur l'exécution. En bas de la page, rubrique **Artifacts**, cliquez sur **CalcuDoc-Windows**.
7. **Décompresser** ce zip dans un dossier, par exemple `C:\CalcuDoc`, puis lancer `CalcuDoc.exe`.

## Ce que contient le résultat

| Fichier | Rôle |
|---|---|
| `CalcuDoc.exe` | version PySide6, la plus complète |
| `CalcuDoc_Tkinter.exe` | version Tkinter, plus légère |
| `exemples` | les 16 études de cas du manuel |
| `Manuel_CalcuDoc.pdf` et `.html` | manuel d'utilisation |

Python n'est pas nécessaire sur les postes où vous copiez ces fichiers. Le zip reste disponible 30 jours sur GitHub.

Avant de fournir le résultat, le serveur lance chaque exécutable et contrôle les calculs, les exports et l'affichage. Une pastille verte signifie que ces contrôles ont réussi.

## Mettre à jour CalcuDoc

Dans le dépôt, **Add file ▸ Upload files**, déposez les nouveaux `calcudoc_pyside.py` et `calcudoc_tkinter.py` : ils remplacent les anciens et la compilation repart. Pour la relancer sans rien changer : **Actions ▸ Compiler CalcuDoc ▸ Run workflow**.

## Si .github n'a pas été envoyé

**Add file ▸ Create new file**. Dans le nom, tapez `.github/workflows/compiler-exe.yml` (les « / » créent les dossiers). Collez le contenu du fichier du même nom, présent dans le dossier décompressé, puis **Commit changes**.

## Au premier lancement sous Windows

- Windows peut afficher « Windows a protégé votre ordinateur », car le programme n'est pas signé. Cliquez sur **Informations complémentaires**, puis **Exécuter quand même**.
- Le démarrage prend quelques secondes : l'exécutable se décompresse à chaque lancement.
- Pour ouvrir un document d'un double-clic : clic droit sur un fichier `.calcudoc` ▸ **Ouvrir avec** ▸ choisir `CalcuDoc.exe`.

## En cas d'échec (pastille rouge ✗)

Cliquez sur l'exécution, puis sur l'étape marquée en rouge, et copiez les dernières lignes du message : elles suffisent pour trouver la correction.
