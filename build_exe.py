"""Compilation de CalcuDoc en application Windows (PyInstaller).

À lancer depuis ce dossier, avec le Python où les dépendances sont installées :

    python -m pip install -r requirements.txt pyinstaller
    python build_exe.py                 compile les trois versions
    python build_exe.py pyside          une seule version (pyside, qt5 ou tkinter)

Résultat dans dist/ :
    CalcuDoc/CalcuDoc.exe           PySide6 (Qt 6), pour Windows 10 version 1809 et plus récent, Windows 11
    CalcuDoc_Qt5/CalcuDoc_Qt5.exe   même application avec PyQt5 (Qt 5), pour les Windows plus anciens
    CalcuDoc_Tkinter.exe            version Tkinter, un seul fichier

Les versions Qt sont livrées en dossier, comme MecaSim : démarrage rapide, et bibliothèques à côté du programme.
Chaque exécutable est contrôlé aussitôt (option --autotest).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

# console Windows (cp850 / cp1252) : ne jamais planter sur un caractère non affichable
for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(errors='replace')
    except Exception:
        pass

ICI = Path(__file__).resolve().parent
DIST = ICI / 'dist'
QT = ['PySide6', 'shiboken6', 'PyQt5', 'PyQt6', 'PySide2']
# nom, script, bibliothèques graphiques à garder, un seul fichier ?
VERSIONS = {
    'pyside': ('CalcuDoc', 'calcudoc_pyside.py', ['PySide6', 'shiboken6'], False),
    'qt5': ('CalcuDoc_Qt5', 'calcudoc_pyside.py', ['PyQt5'], False),
    'tkinter': ('CalcuDoc_Tkinter', 'calcudoc_tkinter.py', ['tkinter'], True)}
# bibliothèques Visual C++ : absentes ou trop anciennes sur certains postes, Qt refuse alors de se charger
VCRUNTIME = ['msvcp140.dll', 'msvcp140_1.dll', 'msvcp140_2.dll', 'msvcp140_atomic_wait.dll', 'vcruntime140.dll', 'vcruntime140_1.dll',
             'concrt140.dll']


def compiler(cle):
    nom, script, garder, unique = VERSIONS[cle]
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--onefile' if unique else '--onedir',
           '--name', nom, '--icon', str(ICI / 'calcudoc.ico'),
           # matplotlib charge ce module à la demande (exports HTML)
           '--hidden-import', 'matplotlib.backends.backend_svg']
    if cle == 'tkinter':
        cmd += ['--hidden-import', 'PIL._tkinter_finder']
    if cle == 'qt5':
        cmd += ['--hidden-import', 'PyQt5.sip']
    if os.name == 'nt':
        systeme = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32'
        for dll in VCRUNTIME:
            if (systeme / dll).exists():
                cmd += ['--add-binary', '%s%s.' % (systeme / dll, os.pathsep)]
    for m in [q for q in QT + ['tkinter'] if q not in garder] + ['IPython', 'jupyter', 'pytest', 'scipy', 'pandas']:
        cmd += ['--exclude-module', m]
    print('\n=== Compilation de', nom, '===', flush=True)
    subprocess.run(cmd + [str(ICI / script)], cwd=ICI, check=True)
    return (DIST if unique else DIST / nom) / (nom + ('.exe' if os.name == 'nt' else ''))


def controler(exe):
    """Lance l'exécutable avec --autotest et affiche son compte rendu."""
    rapport = exe.parent / 'calcudoc_autotest.txt'
    rapport.unlink(missing_ok=True)
    print('\n=== Contrôle de', exe.name, '===', flush=True)
    p = subprocess.Popen([str(exe), '--autotest'], cwd=exe.parent)
    try:
        code = p.wait(timeout=400)
    except subprocess.TimeoutExpired:
        p.kill()
        code = 'délai dépassé (400 s)'
    print(rapport.read_text(encoding='utf-8') if rapport.exists() else 'Aucun compte rendu : l\'application n\'a pas démarré.', flush=True)
    rapport.unlink(missing_ok=True)
    if code != 0:
        erreur = exe.parent / 'calcudoc_erreur.txt'
        if erreur.exists():
            print(erreur.read_text(encoding='utf-8'), flush=True)
        sys.exit('ÉCHEC du contrôle de %s (code %s)' % (exe.name, code))


def main():
    choix = [a for a in sys.argv[1:] if not a.startswith('-')] or list(VERSIONS)
    if any(c not in VERSIONS for c in choix):
        sys.exit('Version inconnue. Choix possibles : ' + ', '.join(VERSIONS))
    shutil.rmtree(DIST, ignore_errors=True)
    for c in choix:
        controler(compiler(c))
    shutil.copytree(ICI / 'exemples', DIST / 'exemples', dirs_exist_ok=True)
    for f in ('Manuel_CalcuDoc.pdf', 'Manuel_CalcuDoc.html'):
        if (ICI / f).exists():
            shutil.copy2(ICI / f, DIST / f)
    print('\nTerminé. Contenu de dist :', ', '.join(sorted(p.name for p in DIST.iterdir())))


if __name__ == '__main__':
    main()
