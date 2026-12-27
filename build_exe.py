"""Compilation de CalcuDoc en application Windows (PyInstaller).

À lancer depuis ce dossier, avec le Python où les dépendances sont installées :

    python -m pip install -r requirements.txt pyinstaller
    python build_exe.py                 compile CalcuDoc.exe (PySide6) et CalcuDoc_Tkinter.exe
    python build_exe.py pyside          seulement la version PySide6   (ou : tkinter)
    python build_exe.py --onedir        un dossier par version : démarrage plus rapide

Chaque exécutable est contrôlé aussitôt (option --autotest) ; le résultat est dans dist/.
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
AUTRES_QT = ['PyQt5', 'PyQt6', 'PySide2']
VERSIONS = {
    'pyside': ('CalcuDoc', 'calcudoc_pyside.py', ['tkinter'] + AUTRES_QT),
    'tkinter': ('CalcuDoc_Tkinter', 'calcudoc_tkinter.py', ['PySide6', 'shiboken6'] + AUTRES_QT)}


def compiler(cle, onedir):
    nom, script, exclus = VERSIONS[cle]
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--onedir' if onedir else '--onefile',
           '--name', nom, '--icon', str(ICI / 'calcudoc.ico'),
           # matplotlib charge ce module à la demande (exports HTML)
           '--hidden-import', 'matplotlib.backends.backend_svg']
    if cle == 'tkinter':
        cmd += ['--hidden-import', 'PIL._tkinter_finder']
    for m in exclus + ['IPython', 'jupyter', 'pytest', 'scipy', 'pandas']:
        cmd += ['--exclude-module', m]
    print('\n=== Compilation de', nom, '===', flush=True)
    subprocess.run(cmd + [str(ICI / script)], cwd=ICI, check=True)
    dossier = DIST / nom if onedir else DIST
    return dossier / (nom + ('.exe' if os.name == 'nt' else ''))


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
        sys.exit('ÉCHEC du contrôle de %s (code %s)' % (exe.name, code))
    print('%s : %.0f Mo' % (exe.name, exe.stat().st_size / 1e6))


def main():
    choix = [a for a in sys.argv[1:] if not a.startswith('-')] or list(VERSIONS)
    if any(c not in VERSIONS for c in choix):
        sys.exit('Version inconnue. Choix possibles : ' + ', '.join(VERSIONS))
    shutil.rmtree(DIST, ignore_errors=True)
    for c in choix:
        controler(compiler(c, '--onedir' in sys.argv))
    shutil.copytree(ICI / 'exemples', DIST / 'exemples', dirs_exist_ok=True)
    for f in ('Manuel_CalcuDoc.pdf', 'Manuel_CalcuDoc.html'):
        if (ICI / f).exists():
            shutil.copy2(ICI / f, DIST / f)
    print('\nTerminé. Contenu de dist :', ', '.join(sorted(p.name for p in DIST.iterdir())))


if __name__ == '__main__':
    main()
