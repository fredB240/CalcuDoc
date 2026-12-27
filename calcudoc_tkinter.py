#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CalcuDoc — rédaction d'articles scientifiques et calcul mathématique (version Tkinter)

Application développée par Frédéric BOUDIE

Installation :   pip install numpy sympy matplotlib pillow
Lancement    :   python calcudoc_tkinter.py [document.calcudoc]
"""
import base64
import collections
import copy
import csv
import ctypes
import datetime
import decimal
import hashlib
import html
import io
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unicodedata
import uuid

def startup_error(text):
    """Signale une erreur de démarrage : fichier calcudoc_erreur.txt, et fenêtre de message sous Windows."""
    text = "%s\n\nSystème : %s\nPython : %s" % (text, platform.platform(), sys.version.split()[0])
    where = ''
    base = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(sys.argv[0]))
    for folder in (base, tempfile.gettempdir()):
        try:
            where = os.path.join(folder, 'calcudoc_erreur.txt')
            with open(where, 'w', encoding='utf-8') as f:
                f.write(text + '\n')
            break
        except OSError:
            where = ''
    if sys.stderr:
        print(text, file=sys.stderr)
    if sys.platform.startswith('win') and '--autotest' not in sys.argv:
        try:
            ctypes.windll.user32.MessageBoxW(None, text[-1500:] + ('\n\nMessage copié dans ' + where if where else ''), 'CalcuDoc', 0x10)
        except (AttributeError, OSError):
            pass


def missing_module(e):
    if getattr(sys, 'frozen', False):
        startup_error("CalcuDoc ne peut pas démarrer sur ce poste.\n\n" + traceback.format_exc())
    else:
        startup_error("%s\n\nInstallez les dépendances avec :\n    pip install numpy sympy matplotlib pillow" % e)
    sys.exit(1)


try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.colors
    import matplotlib.ticker
    import numpy as np
    import sympy as sp
    from matplotlib import font_manager as mfm
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure
    try:
        from matplotlib.ft2font import LoadFlags
        NO_HINTING = LoadFlags.NO_HINTING
    except ImportError:                                  # matplotlib < 3.10
        from matplotlib.ft2font import LOAD_NO_HINTING as NO_HINTING
    from matplotlib.lines import Line2D
    from matplotlib.mathtext import MathTextParser
    from matplotlib.patches import Ellipse, FancyArrowPatch, PathPatch, Rectangle
    from matplotlib.path import Path as MplPath
    from matplotlib.transforms import Affine2D
    from PIL import Image
    from sympy.printing.latex import LatexPrinter

    # pas d'ajustement des glyphes à la grille de pixels : l'écran garde l'espacement exact du PDF
    matplotlib.rcParams['text.hinting'] = 'none'
    import tkinter as tk
    from tkinter import colorchooser, filedialog, messagebox, ttk
    from tkinter import font as tkfont
    from PIL import ImageTk
except ImportError as e:
    missing_module(e)

# Icône de l'application (PNG 128 × 128 encodé en base64)
ICON_B64 = (
    'iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAMAAAD04JH5AAACWFBMVEX+/v4ZR4glZrQAAAAdU5kgW6QVPHjucyEXQH691/MocMGMnrOntsZWd6'
    'Yob8AiV5urxeT75df2tovxi0f0qHUcU5lsiLEVOHTwgjn4yKjylVYUOXQdVJkoccJDZ5vN1uTw7e350rj73McUOXQiTIopccORpsUAAP8dUZW4'
    'xdfb4uwhWqMgWqEpccR8lrrBzd4VOXQhWqMpcsMUOnQUO3ccTpMcUZcdUJQcUJIfWqIgWZ4gVZwgVp4gWJ8iW6EgXKMhWqQgYJ87YZcnb8Qpb8'
    'Emc78qccJMb6DPkGrznWQcOXEcTpUdT5QcVY4eWqAcccYkSW0kSZIob8EocMEggL+Jn8CTpLefssz1r4D4wp0AAAAAAAAAAAAAAAAAAAAAAAAA'
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABNmYNNAAAAyHRSTlP//v8A/v7+'
    '/////v////7///////8u/yz////Mys///////4//NP8Bj///kdGQ//9HKUxlu9xJZbvjM0iRyUxnvQj/J5coaP///wkklAkzCQcHvr0I//////'
    '8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA'
    'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAJZs5akAAAZ0SURBVHhe7ZtpV1s3EIblItuQkBibkIIhKYFQSKFL9n1rljbpvrf//4/0XGkkja'
    'QZXUm+1+mHvt84B9/30cxoJPnKYuUDS3xg//8swJu3r3+7cu7ixY9qNfR09uL0+U061lQKjj4/p9SZv9bDU4ohAji+dUXbd+3f6OzZcRiHEODI'
    '2PfhPxwOn24FBD7ATxD8fsY/HA4nUj556SF4AK/s8Hsa/0RKKfe8IGCAI0h+n+NXwgQI4Nay/KV87LLgAJY2fj8GFuDV8sbvERiA35dSf057P0'
    'AWDMAS5p+vEx/AFUDH/Rek5p8vmAo6Asc99z/CX+7prqwB7Axc2villPcQQI/rj+6/lPYcgKmAYPyiRhv+ToD3h4aoUsCs/zX+Yi0kYMYvpZ4I'
    'CoBZ/+sAAgLeX0oD8IbZf1QCeAQpf/kdROAts/7VAiCCpL+8DwCvmfW3GsASpP3l9wDwK7P/qAcAghZ/+QAAuP33AgCKoM1f3gUArv8tArC20e'
    '4/GAAA138B4PKFTKn/XzPaoPuf08ABMMcfANj/epAnH6CNoHkmRIA7fpkU7F+tAkgTqEdmAgiRRxBEIEmgh5QNkEcQAfAxgJDmA4hvMrIQA3AE'
    '5mEFAOJCOwEBQBPYR5UAYIKr9LykACgCN5QiAEQw+YzvUbYPsP0AhbIMQFy2H00QRABhDHAqCwEwwSdcDGIAn8ArpVKAHAICABP4pVwMkENAyS'
    '4AwVQqBxBf2EdcZ7MQywCEU7kCABN8mb1eA0DUSmoAxKcuBtkEGiBuZVUAiGBwIzMGjH8lQAUBPf5qAPGXC+Z6VgzI+C8AINYLCaj8LwSA+sEg'
    'sS5YEfW3GEBpBLilvG4WeFWYVwMdA7hOkDsPuwUo9+8W4I/cTjgbj2dQhl1GAK1G6U58aTy2BB0CZK+Gs8Z/PNYh6A4A7crSq/E17d81QLb/FP'
    'yhCLqKQLa/2NQAm90WYdauWEkV4Hi8vd8pgDsbpc4FjXYgAQdmMegkBehsljoZCSH2wX/HLkZdAOSeDYUQcw1wya2GHQBkn46F6QCmAOv7wBBt'
    'drK+odD/b2bgFH28KgJDB5D5HY12hBnoCqCyEw4dQKa/BoAZOPf2ihURaL7oh2cUfUt24LXg+mmo3jrAx4u+J9zWAF4CKhYj/dbDi2Ke/o5mYN'
    'UsgLcueZ5YkIDt8JOFNWDe+pQDwAy4thiAfetUDACbENQCQUURcG+9SgFMC4o/VwKA3rqVAnAJKJoF+K2fAVg/fz7n/AEJeEdw50fAe+tYBkC3'
    'oMJp6L/1bAOYTvGCAy0omgEla0Hw1jUJsKNX/fk/8F9QAPEMSACsBofT8K1vAmAKmw618ZgKsQ/+UQtKpWA1AIjeOvMAJt+gTYtjd4G+yCJcDQ'
    'Aifx7ATPhI5iyY0wlXA4DYnweAeotEFwDdBxp/nALCnwWAfI+35z4J60+kQPkjAMqfA4A9j1rzp+aPeA+AFdWA9ncApD8DYE4dZsLPdED44RMp'
    'AP+RmYa0Pw0QHDuVpge4I7W3YuNvABh/GgDSnhxwyyyw/jUAwbE3U14NOP9ygKmZAC0hT/UB5F8MYOqPXnESQhHA/i0AE78VT2d21nMNj5UD8P'
    'zTABOJAWC3oVTs7wB8/yTARGKAb1HbLfe3AIF/CqC5/4EigPyDQ0+WIAWhfwJA3T+hAOaF9Y/3A5E/D6DvvyAASMGc3HC1S0Ug9mcB4P5NUITv'
    'ZlWjN2sB4c8BmPs/CODP9SqZJ9Dj5wDs/SMEUCkHQI2fAXD3nzoEoP1NCs7wcojuXxmAG1Xhb2SewPjvwn7gBQLA97/aqztXGmAU6g4AnDoA7/'
    '5Z7uPbRfuPDgHguQXw77+1PzhX5PhHo9sAcNMABPfvch/fLir+o9HoY3Op9aEmCO//tT84V0T+G9lbtboIovuHuY9vV1x/jZoS0Nd6H5H+HQJE'
    '9a/UZADulp9l3L/kvuVIiZn/Wk0XMADPcu5flivpP/oKARw/zbh/Way0vw6A+YXFjy0Axebc+uekKsD93O9JkqAHfzUFEMAvewmCHvx33wcAK1'
    's8QA/+JgH4F5ePOIJe/fFPvR7TBH346xno1UAjMgt9+MMEiABWtuJK7MF/F/sHP3h8eRKkoQf/w59d/L0i1PKD0L2/P3wCYGXlnstD5/67qPqI'
    'IjTagkR07X/oJT8B0GTi/smDuxUA3P77zuFtyp1MwZL1/4/f/wU1XNbbnZ7rowAAAABJRU5ErkJggg==')


# =============================================================================
#  1. MOTEUR DE CALCUL  (analyse syntaxique, unités, calcul exact et numérique)
# =============================================================================

class CalcError(Exception):
    """Erreur de calcul présentée telle quelle à l'utilisateur."""


class CalcInterrupt(BaseException):
    """Levée dans le fil de calcul pour interrompre un calcul trop long."""


GREEK = {
    'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon', 'ζ': 'zeta', 'η': 'eta',
    'θ': 'theta', 'ι': 'iota', 'κ': 'kappa', 'λ': 'lambda', 'μ': 'mu', 'ν': 'nu', 'ξ': 'xi', 'π': 'pi',
    'ρ': 'rho', 'σ': 'sigma', 'τ': 'tau', 'υ': 'upsilon', 'φ': 'phi', 'χ': 'chi', 'ψ': 'psi', 'ω': 'omega',
    'Γ': 'Gamma', 'Δ': 'Delta', 'Θ': 'Theta', 'Λ': 'Lambda', 'Ξ': 'Xi', 'Π': 'Pi', 'Σ': 'Sigma',
    'Φ': 'Phi', 'Ψ': 'Psi', 'Ω': 'Omega'}
GREEK_NAMES = set(GREEK.values())


def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))


# ---------------------------------------------------------------- Unités ------
BASE_UNITS = ['kg', 'm', 's', 'A', 'K', 'mol', 'cd']
U = {b: sp.Symbol('\u2063' + b, positive=True) for b in BASE_UNITS}
UNIT_SYMS = {v: k for k, v in U.items()}


def _build_units():
    R = sp.Rational
    kg, m, s, A, K, mol, cd = (U[b] for b in BASE_UNITS)
    N = kg * m / s**2
    J = N * m
    W = J / s
    V = W / A
    units = {}
    prefixed = {'m': m, 'g': kg / 1000, 's': s, 'A': A, 'K': K, 'mol': mol, 'N': N, 'J': J, 'W': W,
                'Pa': N / m**2, 'V': V, 'Ω': V / A, 'ohm': V / A, 'F': A * s / V, 'H': V * s / A,
                'T': V * s / m**2, 'Wb': V * s, 'Hz': 1 / s, 'C': A * s, 'L': m**3 / 1000,
                'l': m**3 / 1000, 'bar': 10**5 * N / m**2, 'S': A / V, 'Wh': 3600 * J,
                'eV': R('1.602176634e-19') * J, 'cal': R('4.184') * J, 'VA': W, 'rad': sp.Integer(1),
                'var': W, 'Ah': 3600 * A * s, 'lm': cd, 'lx': cd / m**2, 'Bq': 1 / s, 'Gy': J / kg, 'Sv': J / kg}
    prefixes = {'p': R(1, 10**12), 'n': R(1, 10**9), 'µ': R(1, 10**6), 'μ': R(1, 10**6), 'u': R(1, 10**6),
                'm': R(1, 1000), 'c': R(1, 100), 'd': R(1, 10), 'da': 10, 'h': 100, 'k': 1000,
                'M': 10**6, 'G': 10**9, 'T': 10**12}
    for u, val in prefixed.items():
        for p, f in prefixes.items():
            if p in ('c', 'd', 'da', 'h') and u not in ('m', 'L', 'l', 'g', 'N', 'Pa'):
                continue
            units[p + u] = f * val
    units.update(prefixed)
    units.update({
        'g0': R('9.80665') * m / s**2, 'rpm': 2 * sp.pi / (60 * s), 'Nm': N * m, 'kgf': R('9.80665') * N, 'lbf': R('4.4482216152605') * N,
        'mCE': R('9806.65') * N / m**2, 'Torr': 101325 * N / m**2 / 760, 'yd': R('0.9144') * m, 'nmi': 1852 * m, 'ua': 149597870700 * m,
        'Å': R(1, 10**10) * m, 'gal': R('3.785411784') * m**3 / 1000, 'hp': R('745.6998715822702') * W, 'Btu': R('1055.05585262') * J,
        'cP': R(1, 1000) * N * s / m**2, 'cSt': R(1, 10**6) * m**2 / s, 'grade': sp.pi / 200, 'arcmin': sp.pi / 10800,
        'arcsec': sp.pi / 648000, 'ppm': R(1, 10**6), 'semaine': 604800 * s, 'ms': s / 1000,
        'min': 60 * s, 'h': 3600 * s, 'j': 86400 * s, 'jour': 86400 * s, 'an': R('31557600') * s,
        't': 1000 * kg, 'ha': 10**4 * m**2, 'cd': cd, 'deg': sp.pi / 180, 'tr': 2 * sp.pi,
        'atm': 101325 * N / m**2, 'mmHg': R('133.322387415') * N / m**2, 'ch': R('735.49875') * W,
        'in': R('0.0254') * m, 'ft': R('0.3048') * m, 'mi': R('1609.344') * m, 'lb': R('0.45359237') * kg,
        'psi': R('6894.757293168') * N / m**2, 'mrad': R(1, 1000), 'kn': R(1852, 3600) * m / s})
    return units


BUILTIN_UNITS = _build_units()
UNITS = dict(BUILTIN_UNITS)
_custom_units = ('', [])


def custom_units(text):
    """Lit des définitions « nom = valeur unité » ; renvoie (toutes les unités, noms ajoutés, erreurs)."""
    table, names, errors = dict(BUILTIN_UNITS), [], []
    for line in (text or '').split('\n'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        name, eq, src = (q.strip() for q in line.partition('='))
        name = name.rstrip(':').strip()
        try:
            if not eq or not src:
                raise CalcError("écrivez nom = valeur unité, ex. coude = 45 cm")
            if not re.fullmatch(r'[^\W\d_][^\W_]*', name):
                raise CalcError("un nom d'unité ne contient que des lettres et des chiffres, et commence par une lettre")
            if name in BUILTIN_UNITS:
                raise CalcError("cette unité existe déjà dans CalcuDoc")
            if name in names:
                raise CalcError("cette unité est définie deux fois")
            if name in GREEK or name in GREEK_NAMES or name in ('et', 'ou', 'non', 'and', 'or', 'not'):
                raise CalcError("ce nom est réservé")
            v = Evaluator({}, True, {**table, 'Omega': table['Ω']}).ev(parse_expr(src.replace('[', '(').replace(']', ')')))
            if not isinstance(v, sp.Expr):
                raise CalcError("une valeur est attendue")
            unknown = v.free_symbols - set(UNIT_SYMS)
            if unknown:
                raise CalcError("unité inconnue : " + ', '.join(sorted(q.name for q in unknown)))
            dims_of(v)
            if not strip_units(v).is_positive:
                raise CalcError("la valeur doit être un nombre positif")
            table[name] = v
            names.append(name)
        except Exception as e:
            errors.append("%s : %s" % (name or line, error_text(e)))
    return table, names, errors


def apply_units(text):
    """Active les unités personnalisées du document ; renvoie leurs noms."""
    global UNITS, _custom_units
    if text != _custom_units[0]:
        UNITS, names, _ = custom_units(text)
        _custom_units = (text, names)
    return _custom_units[1]


def _dim(**k):
    return tuple(sp.Integer(k.get(b, 0)) for b in BASE_UNITS)


DERIVED = {
    _dim(kg=1, m=1, s=-2): 'N', _dim(kg=1, m=2, s=-2): 'J', _dim(kg=1, m=2, s=-3): 'W',
    _dim(kg=1, m=-1, s=-2): 'Pa', _dim(kg=1, m=2, s=-3, A=-1): 'V', _dim(kg=1, m=2, s=-3, A=-2): r'\Omega',
    _dim(A=1, s=1): 'C', _dim(kg=-1, m=-2, s=4, A=2): 'F', _dim(kg=1, m=2, s=-2, A=-2): 'H',
    _dim(kg=1, s=-2, A=-1): 'T', _dim(kg=1, m=2, s=-2, A=-1): 'Wb', _dim(kg=-1, m=-2, s=3, A=2): 'S'}
ZERO_DIM = _dim()
TORQUE_DIM = _dim(kg=1, m=2, s=-2)                      # commune aux joules et aux newtons-mètres
TORQUE_UNIT = ('bin', '*', ('name', 'N'), ('name', 'm'))


def dims_of(e):
    """Dimensions physiques d'une expression ; signale les incohérences."""
    if not getattr(e, 'free_symbols', None) or not (e.free_symbols & set(UNIT_SYMS)):
        return ZERO_DIM
    if e.is_Symbol:
        return _dim(**{UNIT_SYMS[e]: 1})
    if e.is_Mul:
        tot = list(ZERO_DIM)
        for a in e.args:
            tot = [x + y for x, y in zip(tot, dims_of(a))]
        return tuple(tot)
    if e.is_Pow:
        if dims_of(e.exp) != ZERO_DIM:
            raise CalcError("Unités incohérentes : un exposant doit être sans dimension")
        p = sp.Rational(round(float(e.exp), 9)).limit_denominator(1000) if e.exp.has(sp.Float) else e.exp
        return tuple(x * p for x in dims_of(e.base))
    if e.is_Add or isinstance(e, (sp.Max, sp.Min)):
        # un terme contenant une lettre non définie a une dimension inconnue : il s'accorde avec les autres
        known = [a for a in e.args if not a.free_symbols - set(UNIT_SYMS)]
        ds = {dims_of(a) for a in known if a != 0}
        if not ds:
            return max((dims_of(a) for a in e.args), key=lambda d: sum(abs(q) for q in d))
        if len(ds) > 1:
            raise CalcError("Unités incohérentes : addition de grandeurs de natures différentes")
        return ds.pop()
    if isinstance(e, (sp.Abs, sp.re)):
        return dims_of(e.args[0])
    if isinstance(e, sp.Piecewise):
        ds = {dims_of(a) for a, _ in e.args if a != 0}
        if len(ds) > 1:
            raise CalcError("Unités incohérentes entre les branches de la condition")
        return ds.pop() if ds else ZERO_DIM
    raise CalcError("Unités incohérentes : cette fonction attend une valeur sans dimension")


def strip_units(e):
    return e.subs({u: 1 for u in UNIT_SYMS}) if hasattr(e, 'subs') else e


def unit_tex(dims, st=None):
    if st and dims == TORQUE_DIM and str(st.get('torque', '')).startswith('N'):
        return r'\mathrm{N}\!\cdot\!\mathrm{m}'
    if dims in DERIVED:
        return r'\mathrm{%s}' % DERIVED[dims]
    neg = [(b, d) for b, d in zip(BASE_UNITS, dims) if d < 0]
    if len(neg) == 1 and any(d > 0 for d in dims):            # m/s^2 plutôt que m·s^-2
        b, d = neg[0]
        top = unit_tex(tuple(q if q > 0 else sp.S.Zero for q in dims))
        return top + r'/\mathrm{%s}' % b + ('' if d == -1 else '^{%s}' % -d)
    parts = []
    for b, d in zip(BASE_UNITS, dims):
        if d != 0:
            parts.append(r'\mathrm{%s}' % b + ('' if d == 1 else '^{%s}' % (d if d.is_Integer else str(d))))
    parts.sort(key=lambda p: '^{-' in p)
    return r'\!\cdot\!'.join(parts)


# ---------------------------------------------------- Analyse syntaxique -----
TOKEN_RE = re.compile(r'''(?P<ws>\s+)
 |(?P<num>\d+(?:\.(?!\.)\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)
 |(?P<name>[^\W\d]\w*'*)
 |(?P<str>"[^"]*")
 |(?P<op>:=|->|\.\.|<=|>=|!=|==|[-+*/^()\[\],=<>!:%|])''', re.X)

REPLACEMENTS = [('²', '^2'), ('³', '^3'), ('−', '-'), ('×', '*'), ('·', '*'), ('⋅', '*'), ('÷', '/'),
                ('**', '^'), ('∞', ' oo '), ('√', ' sqrt '), ('→', '->'), ('≤', '<='), ('≥', '>='),
                ('≠', '!='), ('°', ' [deg] '), ('’', "'"), ('\u00a0', ' '), ('\u202f', ' ')]

Tok = collections.namedtuple('Tok', 'kind text space')


def fix_commas(src):
    """Accepte la virgule décimale : 3,5   f(1,5 ; 2)   [1,5 ; 2,25]"""
    if ';' in src:
        return re.sub(r'(?<=\d),(?=\d)', '.', src).replace(';', ',')
    out, stack = [], [True]                 # True : ici, « 0,5 » est un nombre décimal
    for i, c in enumerate(src):
        if c == '(':
            m = re.search(r"([^\W\d]\w*'*)$", src[:i])
            # parenthèse de regroupement, ou fonction à un seul argument comme ln(0,5)
            stack.append(not m or canon(m.group(1)) in ELEMENTWISE)
        elif c == '[':
            stack.append(False)
        elif c in ')]' and len(stack) > 1:
            stack.pop()
        if c == ',' and stack[-1] and 0 < i < len(src) - 1 and src[i - 1].isdigit() and src[i + 1].isdigit():
            c = '.'
        out.append(c)
    return ''.join(out)


def tokenize(src):
    src = fix_commas(src)
    for a, b in REPLACEMENTS:
        src = src.replace(a, b)
    toks, i, space = [], 0, False
    while i < len(src):
        m = TOKEN_RE.match(src, i)
        if not m:
            raise CalcError("Caractère inattendu : « %s »" % src[i])
        i = m.end()
        if m.lastgroup == 'ws':
            space = True
            continue
        t = m.group()
        if m.lastgroup == 'name':
            base = t.rstrip("'")
            head, sep, tail = base.partition('_')
            head = GREEK.get(head, head)
            t = head + sep + tail + "'" * (len(t) - len(base))
        toks.append(Tok(m.lastgroup, t, space))
        space = False
    return toks


class Parser:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else Tok('end', '', False)

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def isop(self, *ops):
        p = self.peek()
        return p.kind == 'op' and p.text in ops

    def isname(self, *names):
        p = self.peek()
        return p.kind == 'name' and p.text in names

    def expect(self, op):
        if not self.isop(op):
            raise CalcError("« %s » attendu%s" % (op, " avant « %s »" % self.peek().text if self.peek().text else ""))
        self.i += 1

    def parse_all(self):
        e = self.expr()
        if self.peek().kind != 'end':
            raise CalcError("Syntaxe : « %s » inattendu" % self.peek().text)
        return e

    def expr(self):
        a = self.conj()
        while self.isname('ou', 'or'):
            self.next()
            a = ('or', a, self.conj())
        return a

    def conj(self):
        a = self.neg_()
        while self.isname('et', 'and'):
            self.next()
            a = ('and', a, self.neg_())
        return a

    def neg_(self):
        if self.isname('non', 'not'):
            self.next()
            return ('not', self.neg_())
        return self.cmp()

    def cmp(self):
        a = self.range_()
        out = None
        while self.isop('=', '==', '<', '>', '<=', '>=', '!='):
            op = self.next().text
            b = self.range_()
            c = ('cmp', '=' if op == '==' else op, a, b)
            out = c if out is None else ('and', out, c)
            a = b
        return out or a

    def range_(self):
        a = self.add()
        if self.isop('..'):
            self.next()
            b = self.add()
            step = None
            if self.isop(':'):
                self.next()
                step = self.add()
            return ('range', a, b, step)
        return a

    def add(self):
        if self.isop('-'):
            self.next()
            a = ('neg', self.mul())
        else:
            a = self.mul()
        while self.isop('+', '-'):
            op = self.next().text
            a = ('bin', op, a, self.mul())
        return a

    def _starts_operand(self):
        p = self.peek()
        if p.kind in ('num', 'name'):
            return p.text not in ('ou', 'or', 'et', 'and', 'non', 'not')
        return p.kind == 'op' and p.text == '('

    def mul(self):
        a = self.unary()
        while True:
            if self.isop('*', '/'):
                op = self.next().text
                a = ('bin', op, a, self.unary())
            elif self._starts_operand():
                a = ('bin', 'imp', a, self.power())
            else:
                return a

    def unary(self):
        if self.isop('-'):
            self.next()
            return ('neg', self.unary())
        if self.isop('+'):
            self.next()
            return self.unary()
        return self.power()

    def power(self, allow_unit=True):
        a = self.postfix()
        if self.isop('^'):
            self.next()
            if self.isop('-'):
                self.next()
                a = ('bin', '^', a, ('neg', self.power(False)))
            else:
                a = ('bin', '^', a, self.power(False))
        if allow_unit:
            while self.is_unit():
                a = ('quant', a, self.unit())
        return a

    def is_unit(self):
        if not self.isop('['):
            return False
        prev = self.t[self.i - 1] if self.i else None
        if prev is None:
            return False
        if prev.kind == 'name' and not self.peek().space:
            return False
        j, seen = self.i + 1, False
        while j < len(self.t) and self.t[j].text != ']':
            tok = self.t[j]
            if tok.kind == 'name':
                if tok.text not in UNITS and tok.text not in ('Omega', 'kOmega', 'MOmega', 'mu'):
                    return False
                seen = True
            elif tok.kind == 'op' and tok.text not in '*/^()-':
                return False
            j += 1
        return seen and j < len(self.t)

    def bracket_text(self):
        out = ''
        for tok in self.t[self.i + 1:]:
            if tok.text == ']':
                break
            out += tok.text
        return out

    def unit(self):
        self.expect('[')
        u = self.mul()
        self.expect(']')
        return u

    def postfix(self):
        a = self.primary()
        while True:
            if self.isop('!'):
                self.next()
                a = ('post', '!', a)
            elif self.isop('%'):
                self.next()
                a = ('post', '%', a)
            elif self.isop('[') and not self.is_unit():
                if a[0] == 'num':
                    raise CalcError("Unité inconnue : %s (menu Calcul > Unités personnalisées)" % self.bracket_text())
                self.next()
                idx = [self.expr()]
                while self.isop(','):
                    self.next()
                    idx.append(self.expr())
                self.expect(']')
                a = ('index', a, idx)
            else:
                return a

    def args(self, close):
        out = []
        if self.isop(close):
            self.next()
            return out
        while True:
            out.append(self.expr())
            if self.isop(','):
                self.next()
                continue
            self.expect(close)
            return out

    def primary(self):
        tok = self.next()
        if tok.kind == 'num':
            return ('num', tok.text)
        if tok.kind == 'str':
            return ('str', tok.text[1:-1])
        if tok.kind == 'name':
            if self.isop('('):
                self.next()
                return ('call', tok.text, self.args(')'))
            if tok.text in ('sqrt', 'racine_carree') and self._starts_operand():
                return ('call', 'sqrt', [self.postfix()])
            return ('name', tok.text)
        if tok.text == '(':
            e = self.expr()
            if self.isop(','):                                 # (début; pas; fin) : suite de valeurs
                self.next()
                step = self.expr()
                if not self.isop(','):
                    raise CalcError("Pour une suite de valeurs, écrivez (début; pas; fin)")
                self.next()
                end = self.expr()
                self.expect(')')
                return ('range', e, end, step, 'liste')
            self.expect(')')
            return ('paren', e)
        if tok.text == '[':
            return ('list', self.args(']'))
        if tok.text == '|':
            e = self.expr()
            self.expect('|')
            return ('call', 'abs', [e])
        raise CalcError("Expression incomplète" if tok.kind == 'end' else "Syntaxe : « %s » inattendu" % tok.text)


def parse_expr(src):
    return Parser(tokenize(src)).parse_all()


Statement = collections.namedtuple('Statement', 'kind name params expr show target')
# kind : 'def' (affectation), 'eval', 'show' (affichage seul) ; show : None, '=' ou '->'


def parse_statement(src):
    toks = tokenize(src)
    if not toks:
        return None
    name = params = None
    for k, tok in enumerate(toks):
        if tok.text == ':=':
            lhs = Parser(toks[:k]).parse_all()
            if lhs[0] == 'name':
                name = lhs[1]
            elif lhs[0] == 'call' and all(a[0] == 'name' for a in lhs[2]) and lhs[2]:
                name, params = lhs[1], [a[1] for a in lhs[2]]
            else:
                raise CalcError("À gauche de « := » il faut un nom ou une fonction, ex. a := 2 ou f(x) := x^2")
            if "'" in name:
                raise CalcError("Un nom ne peut pas contenir d'apostrophe")
            toks = toks[k + 1:]
            break
    show = target = None
    if toks and toks[-1].text == '->':
        show, toks = '->', toks[:-1]
    elif toks and toks[-1].text in ('=', '=='):
        show, toks = '=', toks[:-1]
    elif toks and toks[-1].text == ']':
        depth = 0
        for k in range(len(toks) - 1, 0, -1):
            depth += {']': 1, '[': -1}.get(toks[k].text, 0)
            if depth == 0:
                p = Parser(toks)
                p.i = k
                if toks[k - 1].text == '=' and p.is_unit():
                    target = p.unit()
                    show, toks = '=', toks[:k - 1]
                elif toks[k - 1].text == '=' and re.fullmatch(r"[^,\[]*[^\W\d][^,\[]*", p.bracket_text()):
                    raise CalcError("Unité inconnue : %s (menu Calcul > Unités personnalisées)" % p.bracket_text())
                break
    if not toks:
        raise CalcError("Expression incomplète")
    e = Parser(toks).parse_all()
    return Statement('def' if name else ('eval' if show else 'show'), name, params, e, show, target)


# ------------------------------------------------------ Mise en forme TeX ----
FUNC_TEX = {'sin', 'cos', 'tan', 'sinh', 'cosh', 'tanh', 'ln', 'log', 'exp', 'det', 'min', 'max', 'arg',
            'arcsin', 'arccos', 'arctan', 'cot'}
FUNC_SHOW = {'asin': 'arcsin', 'acos': 'arccos', 'atan': 'arctan', 'sh': 'sinh', 'ch': 'cosh', 'th': 'tanh'}

ALIASES = {
    'derivee': 'diff', 'deriver': 'diff', 'integrale': 'integrate', 'integrer': 'integrate', 'int': 'integrate',
    'limite': 'limit', 'lim': 'limit', 'somme': 'sum', 'produit': 'product', 'resoudre': 'solve',
    'racine': 'nsolve', 'simplifier': 'simplify', 'developper': 'expand', 'factoriser': 'factor',
    'serie': 'series', 'taylor': 'series', 'equadiff': 'dsolve', 'decomposer': 'apart', 'transposee': 'transp',
    'transpose': 'transp', 'inverse': 'inv', 'rang': 'rank', 'norme': 'norm', 'trace': 'tr',
    'valpropres': 'eigenvals', 'vecpropres': 'eigenvects', 'identite': 'identity', 'scal': 'dot',
    'vect': 'cross', 'moyenne': 'mean', 'mediane': 'median', 'ecarttype': 'stdev', 'variance': 'var',
    'longueur': 'len', 'si': 'if', 'arrondi': 'round', 'plancher': 'floor', 'plafond': 'ceil',
    'pgcd': 'gcd', 'ppcm': 'lcm', 'premier': 'isprime', 'facteurs': 'factorint', 'binome': 'binomial',
    'conjugue': 'conj', 'colonne': 'col', 'ligne': 'row', 'regression': 'polyfit', 'reglin': 'linfit',
    'interpolation': 'interp', 'correlation': 'corr', 'racinecubique': 'cbrt', 'racine_n': 'root',
    'cumul': 'cumsum', 'juxtaposer': 'hcat', 'augment': 'hcat', 'trier': 'sort', 'numerique': 'float', 'remplacer': 'subs', 'sqr': 'sqrt',
    'asin': 'arcsin', 'acos': 'arccos', 'atan': 'arctan', 'sh': 'sinh', 'ch': 'cosh', 'th': 'tanh',
    'loi_normale': 'pnorm', 'densite_normale': 'dnorm', 'reste': 'mod', 'heaviside': 'step', 'echelon': 'step',
    'coefficient_r2': 'r2', 'quotient': 'quo', 'gradient': 'grad', 'racines': 'solve', 'prodel': 'emul',
    'equadiffnum': 'odenum', 'odesolve': 'odenum', 'unitaire': 'unitvec', 'projection': 'proj', 'mixte': 'mixed',
    'divergence': 'div', 'rotationnel': 'curl', 'rot': 'curl'}


def canon(name):
    n = strip_accents(name)
    return ALIASES.get(n, ALIASES.get(n.lower(), n))


def esc_tex(s):
    for a in '\\{}':
        s = s.replace(a, '')
    for a in '_%$#&':
        s = s.replace(a, '\\' + a)
    return s.replace('^', r'\hat{}').replace('~', r'\sim ').replace(' ', r'\ ')


def name_tex(n):
    primes = len(n) - len(n.rstrip("'"))
    n = n.rstrip("'")
    if n.startswith('vec_') and len(n) > 4:              # vec_F : lettre surmontée d'une flèche
        head, _, sub = n[4:].partition('_')
        return r'\vec{%s}' % name_tex(head) + ('_{%s}' % name_tex('_' + sub) if sub else '') + "'" * primes
    head, _, sub = n.partition('_')

    def one(s, rm=False):
        if s in GREEK_NAMES:
            return '\\' + s if s != 'omicron' else 'o'
        s = ''.join('\\%s ' % GREEK[c] if c in GREEK else c for c in s)
        if len(s) == 1:
            return s
        return (r'\mathrm{%s}' if rm else r'\mathit{%s}') % s.replace('_', ',')
    t = one(head or sub)
    if sub and head:
        t += '_{%s}' % one(sub, True)
    return t + "'" * primes


def fmt_number(v, st):
    """Nombre réel -> TeX selon les réglages (chiffres significatifs, notation, séparateur)."""
    digits = int(st.get('digits', 5))
    mode = st.get('nummode', 'Automatique')
    v = sp.Float(v, 17) if not isinstance(v, sp.Float) else v
    if v == 0:
        return '0'
    if not v.is_finite:
        return r'\infty' if v > 0 else r'-\infty'
    d = decimal.Decimal(str(v))
    exp = d.adjusted()
    sci = mode in ('Scientifique', 'Ingénieur') or (mode == 'Automatique' and (exp >= max(6, digits) or exp < -3))
    if not sci:
        nd = max(0, digits - 1 - exp) if mode != 'Fixe' else digits
        s = format(d.quantize(decimal.Decimal(1).scaleb(-nd), context=decimal.Context(prec=60)), 'f')
        e = None
    else:
        e = exp - exp % 3 if mode == 'Ingénieur' else exp
        m = d.scaleb(-e)
        nd = max(0, digits - 1 - (exp - e))
        m = m.quantize(decimal.Decimal(1).scaleb(-nd), context=decimal.Context(prec=60))
        if abs(m) >= (1000 if mode == 'Ingénieur' else 10):
            step = 3 if mode == 'Ingénieur' else 1
            m, e = m.scaleb(-step), e + step
        s = format(m, 'f')
    if '.' in s and mode != 'Fixe':
        s = s.rstrip('0').rstrip('.')
    if s in ('-0', ''):
        s = '0'
    if st.get('decsep', 'Virgule') == 'Virgule':
        s = s.replace('.', '{,}')
    if e:
        s = (s + r'\cdot ' if s != '1' else '') + '10^{%d}' % e
    return s


class TexPrinter(LatexPrinter):
    def __init__(self, st):
        super().__init__({'ln_notation': True, 'inv_trig_style': 'full'})
        self.st = st

    def _print_Symbol(self, e, **k):
        return r'\mathrm{%s}' % UNIT_SYMS[e] if e in UNIT_SYMS else name_tex(e.name)

    def _print_Float(self, e):
        return fmt_number(e, self.st)

    def _print_BooleanTrue(self, e):
        return r'\mathrm{vrai}'

    def _print_BooleanFalse(self, e):
        return r'\mathrm{faux}'


def sym_tex(v, st):
    s = TexPrinter(st).doprint(v)
    return re.sub(r'\\operatorname\{', r'\\mathrm{', s).replace(r'\limits', '')


class TeX:
    """Convertit l'arbre syntaxique en TeX, tel que l'utilisateur l'a écrit."""
    PREC = {'or': 1, 'and': 2, 'not': 3, 'cmp': 4, 'range': 5, 'add': 6, 'mul': 7, 'neg': 7, 'pow': 9}

    def __init__(self, st):
        self.st = st

    def prec(self, n):
        k = n[0]
        if k == 'bin':
            return {'+': 6, '-': 6, '*': 7, 'imp': 7, '/': 8, '^': 9}[n[1]]
        if k == 'neg':
            return 6
        if k == 'range' and len(n) == 5:
            return 10
        if k in self.PREC:
            return self.PREC[k]
        if k == 'quant':
            return 7
        return 10

    def wrap(self, n, p):
        s = self.go(n)
        return r'\left(%s\right)' % s if self.prec(n) < p else s

    def bare(self, n):
        return self.go(n[1]) if n[0] == 'paren' else self.go(n)

    def num(self, s):
        m, _, e = s.lower().partition('e')
        if self.st.get('decsep', 'Virgule') == 'Virgule':
            m = m.replace('.', '{,}')
        return m + (r'\cdot 10^{%d}' % int(e) if e else '')

    def unit(self, n):
        k = n[0]
        if k == 'num':
            return n[1]
        if k == 'name':
            if n[1] == 'deg':
                return r'^{\circ}'
            s = n[1].replace('Omega', r'\Omega ').replace('Ω', r'\Omega ').replace('ohm', r'\Omega ')
            return r'\mathrm{%s}' % s.replace('µ', r'\mu ').replace('μ', r'\mu ')
        if k == 'paren':
            return '(%s)' % self.unit(n[1])
        if k == 'neg':
            return '-' + self.unit(n[1])
        if k == 'bin':
            a, b = self.unit(n[2]), self.unit(n[3])
            return {'*': a + r'\!\cdot\!' + b, 'imp': a + r'\!\cdot\!' + b, '/': a + '/' + b,
                    '^': '%s^{%s}' % (a, b)}.get(n[1], a + b)
        return ''

    def go(self, n):
        k = n[0]
        if k == 'num':
            return self.num(n[1])
        if k == 'str':
            return r'\mathrm{%s}' % esc_tex(n[1])
        if k == 'name':
            if n[1] in ('oo', 'infini'):
                return r'\infty'
            return name_tex(n[1])
        if k == 'paren':
            return r'\left(%s\right)' % self.go(n[1])
        if k == 'neg':
            return '-' + self.wrap(n[1], 7)
        if k == 'post':
            return self.wrap(n[2], 10) + ('!' if n[1] == '!' else r'\,\%')
        if k == 'quant':
            u = self.unit(n[2])
            return self.wrap(n[1], 7) + ('' if u.startswith('^') else r'\,') + u
        if k == 'index':
            base = self.go(n[1])
            if n[1][0] == 'name' and '_{' in base and base.endswith('}'):       # M_A[3] -> M_{A,3}
                return '%s,\\,%s}' % (base[:-1], ','.join(self.go(i) for i in n[2]))
            return '%s_{%s}' % (self.wrap(n[1], 10), ','.join(self.go(i) for i in n[2]))
        if k == 'list':
            return r'\left[%s\right]' % r';\,'.join(self.go(i) for i in n[1])
        if k == 'range' and len(n) == 5:
            return r'\left(%s;\,%s;\,%s\right)' % (self.go(n[1]), self.go(n[3]), self.go(n[2]))
        if k == 'range':
            s = '%s\\,..\\,%s' % (self.go(n[1]), self.go(n[2]))
            return s + (r'\;(\mathrm{pas}\ %s)' % self.go(n[3]) if n[3] else '')
        if k == 'cmp':
            op = {'<=': r'\leq ', '>=': r'\geq ', '!=': r'\neq '}.get(n[1], n[1])
            return self.wrap(n[2], 5) + op + self.wrap(n[3], 5)
        if k in ('and', 'or'):
            return self.wrap(n[1], self.PREC[k]) + r'\ \mathrm{%s}\ ' % ('et' if k == 'and' else 'ou') + \
                self.wrap(n[2], self.PREC[k])
        if k == 'not':
            return r'\mathrm{non}\ ' + self.wrap(n[1], 3)
        if k == 'bin':
            op, a, b = n[1:]
            if op == '+':
                return self.go(a) + '+' + self.wrap(b, 6)
            if op == '-':
                return self.go(a) + '-' + self.wrap(b, 7)
            if op == '*':
                return self.wrap(a, 7) + r'\cdot ' + self.wrap(b, 7)
            if op == 'imp':
                right = self.wrap(b, 8)
                return self.wrap(a, 7) + (r'\cdot ' if right[:1].isdigit() else r'\,') + right
            if op == '/':
                return r'\frac{%s}{%s}' % (self.bare(a), self.bare(b))
            if op == '^':
                if a[0] == 'call' and FUNC_SHOW.get(a[1], a[1]) in FUNC_TEX - {'exp'} and b[0] == 'num':
                    f = self.go(a)
                    k = f.index(r'\left(')
                    return '%s^{%s}%s' % (f[:k], b[1], f[k:])
                base = self.go(a) if a[0] in ('num', 'name', 'paren', 'index') else r'\left(%s\right)' % self.go(a)
                ex = b[1] if b[0] == 'paren' else b
                if ex[0] == 'bin' and ex[1] == '/' and all(x[0] in ('num', 'name') for x in ex[2:]):
                    return '%s^{%s/%s}' % (base, self.go(ex[2]), self.go(ex[3]))
                if a[0] == 'name' and '_' in name_tex(a[1]):
                    return '{%s}^{%s}' % (base, self.go(ex))
                return '%s^{%s}' % (base, self.go(ex))
        if k == 'call':
            return self.call(n[1], n[2])
        return '?'

    def call(self, name, a):
        base = name.rstrip("'")
        g = self.go
        if base in self.st.get('_user', ()):                 # fonction de l'utilisateur : son nom reste tel quel
            t = name_tex(name) if len(base.split('_')[0]) == 1 or base.split('_')[0] in GREEK_NAMES or base.startswith('vec_') \
                else r'\mathrm{%s}' % base.replace('_', r'\_') + "'" * (len(name) - len(base))
            return t + r'\left(%s\right)' % r';\,'.join(g(x) for x in a)
        c = canon(name)
        n = len(a)
        try:
            if c == 'sqrt' and n == 1:
                return r'\sqrt{%s}' % self.bare(a[0])
            if c == 'cbrt' and n == 1:
                return r'\sqrt[3]{%s}' % self.bare(a[0])
            if c == 'root' and n == 2 and a[1][0] in ('num', 'name'):
                return r'\sqrt[%s]{%s}' % (g(a[1]), self.bare(a[0]))
            if c == 'abs' and n == 1:
                return r'\left|%s\right|' % g(a[0])
            if c == 'exp' and n == 1:
                return r'e^{%s}' % self.bare(a[0])
            if c == 'integrate' and n in (2, 4):
                lim = '_{%s}^{%s}' % (g(a[2]), g(a[3])) if n == 4 else ''
                return r'\int%s %s\,\mathrm{d}%s' % (lim, self.wrap(a[0], 7), g(a[1]))
            if c == 'diff' and n in (2, 3):
                body = g(a[0]) if a[0][0] in ('call', 'name') and not canon(a[0][1]) in ('integrate', 'sum') \
                    else r'\left(%s\right)' % self.bare(a[0])
                p = '' if n == 2 else '^{%s}' % g(a[2])
                return r'\frac{\mathrm{d}%s}{\mathrm{d}%s%s}%s' % (p, g(a[1]), p, body)
            if c in ('sum', 'product') and n == 4:
                return r'\%s_{%s=%s}^{%s} %s' % ('sum' if c == 'sum' else 'prod', g(a[1]), g(a[2]), g(a[3]),
                                                 self.wrap(a[0], 7))
            if c == 'limit' and n in (3, 4):
                d = '^{%s}' % a[3][1] if n == 4 and a[3][0] == 'str' else ''
                return r'\lim_{%s \to %s%s} %s' % (g(a[1]), g(a[2]), d, self.wrap(a[0], 7))
            if c == 'conj' and n == 1:
                return r'\overline{%s}' % g(a[0])
            if c == 'binomial' and n == 2:
                return r'\binom{%s}{%s}' % (g(a[0]), g(a[1]))
            if c == 'transp' and n == 1:
                return '%s^{T}' % self.wrap(a[0], 10)
            if c == 'inv' and n == 1:
                return '%s^{-1}' % self.wrap(a[0], 10)
            if c == 'dot' and n == 2:
                return r'%s\cdot %s' % (self.wrap(a[0], 7), self.wrap(a[1], 7))
            if c == 'cross' and n == 2:
                return r'%s\wedge %s' % (self.wrap(a[0], 7), self.wrap(a[1], 7))
            if c == 'norm' and n == 1:
                return r'\left\Vert %s\right\Vert' % g(a[0])
        except IndexError:
            pass
        shown = FUNC_SHOW.get(name, name)
        if shown in FUNC_TEX:
            t = '\\' + shown
        elif len(name.rstrip("'").split('_')[0]) == 1 or name.rstrip("'").split('_')[0] in GREEK_NAMES:
            t = name_tex(name)
        else:
            t = r'\mathrm{%s}' % shown.replace('_', r'\_')
        return t + r'\left(%s\right)' % r';\,'.join(g(x) for x in a)

    # Boîtes : liste de ('tex', s), ('mat', lignes, délimiteurs), ('par', boîtes)
    def boxes(self, n):
        k = n[0]
        if not has_list(n):
            return [('tex', self.go(n))]
        if k == 'list':
            rows = n[1]
            if all(r[0] == 'list' for r in rows):
                return [('mat', [[self.boxes(c) for c in r[1]] for r in rows], '[]')]
            if len(rows) > 6:
                return [('mat', [[self.boxes(c) for c in rows[:12]] + ([[('tex', r'\ldots')]] if len(rows) > 12
                                                                       else [])], '[]'), ('sup', 'T')]
            return [('mat', [[self.boxes(c)] for c in rows], '[]')]
        if k == 'paren':
            return [('par', self.boxes(n[1]))]
        if k == 'neg':
            return [('tex', '-')] + self.boxes(n[1])
        if k == 'quant':
            return self.boxes(n[1]) + [('tex', r'\,' + self.unit(n[2]))]
        if k == 'bin' and n[1] in ('+', '-', '*', 'imp'):
            op = {'*': r'\cdot ', 'imp': r'\,'}.get(n[1], n[1])
            return self.boxes(n[2]) + [('tex', op)] + self.boxes(n[3])
        if k == 'bin' and n[1] == '^':
            return self.boxes(n[2]) + [('sup', self.go(n[3]))]
        if k == 'cmp':
            return self.boxes(n[2]) + [('tex', n[1])] + self.boxes(n[3])
        if k == 'call':
            c = canon(n[1])
            if c in ('inv', 'transp') and len(n[2]) == 1:
                return self.boxes(n[2][0]) + [('sup', '-1' if c == 'inv' else 'T')]
            inner = []
            for i, a in enumerate(n[2]):
                inner += ([('tex', r';\,')] if i else []) + self.boxes(a)
            t = name_tex(n[1]) if len(n[1]) == 1 else r'\mathrm{%s}' % n[1].replace('_', r'\_')
            return [('tex', t), ('par', inner)]
        return [('tex', self.go(n))]


def has_list(n):
    if isinstance(n, tuple):
        return n[0] == 'list' or any(has_list(c) for c in n[1:])
    return isinstance(n, list) and any(has_list(c) for c in n)


def value_boxes(v, st, numeric=True, target=None, target_ast=None, cols=None):
    """Résultat -> boîtes à afficher (avec unité éventuelle) ; cols : unité souhaitée pour chaque colonne."""
    if isinstance(v, FuncDef):
        return [('tex', r'\mathrm{fonction}')]
    if isinstance(v, str):
        return [('tex', r'\mathrm{%s}' % esc_tex(v))]
    if numeric:
        v = to_numeric(v)
    if isinstance(v, sp.MatrixBase):
        dims = {dims_of(e) for e in v if e != 0}
        utex = ''
        cols = cols if cols and len(cols) == v.cols else [None] * v.cols
        if target is None and len(dims) == 1 and cols[0] and all(q == cols[0] for q in cols):
            target, target_ast = cols[0]
        if target is not None or len(dims) == 1 and dims != {ZERO_DIM}:
            if target is not None and dims and dims != {dims_of(target)}:
                raise CalcError("Unité demandée incompatible avec le résultat")
            v = v.applyfunc(lambda e: strip_units(e) / (strip_units(target) if target is not None else 1))
            if numeric:
                v = to_numeric(v)
            utex = TeX(st).unit(target_ast) if target is not None else unit_tex(dims.pop(), st)
            cols = [None] * v.cols

        def cell(e, j=0):
            if cols[j] and (e == 0 or dims_of(e) == dims_of(cols[j][0])):
                return value_boxes(e, st, numeric, *cols[j])
            return value_boxes(e, st, numeric)
        r, c = v.shape
        dots = [('tex', r'\ldots')]
        if r * c == 0:
            return [('tex', r'\mathrm{(vide)}')]
        if c == 1 and r > 8:
            rows = [[cell(v[i, 0]) for i in range(min(r, 10))] + ([dots] if r > 10 else [])]
            out = [('mat', rows, '[]'), ('sup', 'T')]
        else:
            rows = [[cell(v[i, j], j) for j in range(min(c, 12))] + ([dots] if c > 12 else []) for i in range(min(r, 15))]
            if r > 15:
                rows.append([[('tex', r'\vdots')] for _ in rows[0]])
            out = [('mat', rows, '[]')]
        return out + ([('tex', r'\,' + utex)] if utex else [])
    if isinstance(v, sp.Basic) and v.free_symbols & set(UNIT_SYMS) or target is not None:
        d = dims_of(v)
        if target is not None:
            if v != 0 and d != dims_of(target):
                raise CalcError("Unité demandée incompatible avec le résultat")
            c = strip_units(v) / strip_units(target)
            u = TeX(st).unit(target_ast)
        else:
            c, u = strip_units(v), unit_tex(d, st)
        if numeric:
            c = to_numeric(c)
        t = sym_tex(c, st)
        if c.is_Add:
            t = r'\left(%s\right)' % t
        return [('tex', t + ('' if u.startswith('^') else r'\,') + u)]
    if isinstance(v, sp.Piecewise):
        rows = [[[('tex', sym_tex(e, st))],
                 [('tex', r'\mathrm{si}\ ' + sym_tex(c, st) if c != True else r'\mathrm{sinon}')]]  # noqa: E712
                for e, c in v.args]
        return [('mat', rows, '{')]
    if v is None:
        return [('tex', r'\mathrm{aucun}')]
    if numeric and isinstance(v, sp.Integer) and abs(v) >= 10**15:
        v = sp.Float(v, 17)
    return [('tex', sym_tex(v, st))]


def to_numeric(v):
    if isinstance(v, sp.MatrixBase):
        return v.applyfunc(to_numeric)
    if not isinstance(v, sp.Expr) or v.is_Integer:
        return v
    r = v.evalf(17)
    if r.has(sp.Integral, sp.Sum, sp.Limit, sp.Derivative) and not v.free_symbols:
        r = v.doit().evalf(17)
    if r.is_number and r.has(sp.I):
        re_, im_ = (x.evalf(17) for x in r.as_real_imag())
        tol = sp.Float('1e-12')
        if abs(im_) <= tol * abs(re_):
            return re_
        if abs(re_) <= tol * abs(im_):
            return im_ * sp.I
    return r


# ------------------------------------------------------------ Évaluation -----
class FuncDef:
    def __init__(self, name, params, body, env):
        self.name, self.params, self.body, self.env = name, params, body, env


CONSTS = {'pi': sp.pi, 'e': sp.E, 'i': sp.I, 'oo': sp.oo, 'infini': sp.oo, 'vrai': sp.true, 'faux': sp.false}


def is_mat(v):
    return isinstance(v, sp.MatrixBase)


def is_col(v):
    return is_mat(v) and v.cols == 1 and v.rows > 1


def flat(args):
    out = []
    for a in args:
        out.extend(list(a)) if is_mat(a) else out.append(a)
    return out


def mat_floats(m):
    try:
        return np.array([[complex(strip_units(e)) for e in m.row(i)] for i in range(m.rows)])
    except (TypeError, ValueError):
        raise CalcError("Cette opération demande des valeurs numériques")


def vec_floats(v):
    if not is_mat(v):
        raise CalcError("Un vecteur est attendu, ex. [1, 2, 3]")
    a = mat_floats(v).ravel()
    return a.real


def from_np(a):
    a = np.atleast_1d(a)
    if a.ndim == 1:
        a = a.reshape(-1, 1)

    def one(z):
        z = complex(z)
        if abs(z.imag) <= 1e-12 * max(abs(z.real), 1e-300) or z.imag == 0:
            return sp.Float(z.real, 17)
        return sp.Float(z.real, 17) + sp.I * sp.Float(z.imag, 17)
    return sp.Matrix(a.shape[0], a.shape[1], [one(z) for z in a.ravel()])


def heavy(m):
    return m.rows > 3 and all(e.is_number for e in m) and not all(e.is_Rational for e in m) or \
        any(e.has(sp.Float) for e in m)


def safe_pow(a, b):
    if is_mat(a):
        if a.rows == a.cols and a.rows > 1:
            if b == -1:
                return fn_inv(a)
            return a**b
        if is_mat(b):
            raise CalcError("Exposant matriciel non pris en charge")
        return a.applyfunc(lambda e: safe_pow(e, b))
    if is_mat(b):
        return b.applyfunc(lambda e: safe_pow(a, e))
    if getattr(b, 'is_Rational', False) and getattr(a, 'is_Rational', False) and abs(b) > 1:
        bits = max(int(a.p).bit_length(), int(a.q).bit_length())
        if a not in (0, 1, -1) and bits * abs(float(b)) > 200000:
            raise CalcError("Résultat trop grand")
    return a**b


def mul(a, b):
    if is_mat(a) and is_mat(b):
        if a.shape == b.shape and a.cols == 1 and a.rows > 1:
            raise CalcError("Produit de deux vecteurs : utilisez scal(a;b), vect(a;b) ou prodel(a;b)")
        if a.cols != b.rows:
            raise CalcError("Dimensions incompatibles : (%d×%d)·(%d×%d)" % (a.rows, a.cols, b.rows, b.cols))
    return a * b


def add(a, b, s=1):
    if is_mat(a) and is_mat(b):
        if a.shape != b.shape:
            raise CalcError("Dimensions incompatibles pour l'addition")
        return a + s * b
    if is_mat(a):
        return a.applyfunc(lambda e: e + s * b)
    if is_mat(b):
        return b.applyfunc(lambda e: a + s * e)
    return a + s * b


def div(a, b):
    if is_mat(b):
        if is_mat(a) and a.shape == b.shape:
            return sp.Matrix(a.rows, a.cols, [div(x, y) for x, y in zip(a, b)])
        if not is_mat(a) and b.rows != b.cols:
            return b.applyfunc(lambda e: div(a, e))
        return mul(a, fn_inv(b))
    if b == 0:
        raise CalcError("Division par zéro")
    return a / b


def square(m):
    if not is_mat(m) or m.rows != m.cols:
        raise CalcError("Une matrice carrée est attendue")
    return m


def fn_inv(m):
    if not is_mat(m):
        return 1 / m
    square(m)
    if heavy(m) and not any(e.free_symbols for e in m):
        try:
            return from_np(np.linalg.inv(mat_floats(m)))
        except np.linalg.LinAlgError:
            raise CalcError("Matrice non inversible")
    if m.det() == 0:
        raise CalcError("Matrice non inversible")
    return m.inv()


def fn_det(m):
    square(m)
    return from_np(np.linalg.det(mat_floats(m)))[0] if heavy(m) and not any(e.free_symbols for e in m) \
        else sp.simplify(m.det())


def fn_eigenvals(m):
    square(m)
    if m.rows > 3 or heavy(m):
        w = np.linalg.eigvals(mat_floats(m))
        return from_np(np.array(sorted(w, key=lambda z: (round(z.real, 12), z.imag))))
    out = []
    for v, k in m.eigenvals().items():
        out += [sp.simplify(v)] * k
    return sp.Matrix(sorted(out, key=sp.default_sort_key))


def fn_eigenvects(m):
    square(m)
    if m.rows > 3 or heavy(m):
        w, v = np.linalg.eig(mat_floats(m))
        o = sorted(range(len(w)), key=lambda i: (round(w[i].real, 12), w[i].imag))
        return from_np(v[:, o])
    cols = []
    for v, _, vs in sorted(m.eigenvects(), key=lambda t: sp.default_sort_key(t[0])):
        cols += [x.applyfunc(sp.simplify) for x in vs]
    return sp.Matrix.hstack(*cols)


def fn_mean(*a):
    f = flat(a)
    if not f:
        raise CalcError("Liste vide")
    return sum(f, sp.S.Zero) / len(f)


def fn_var(*a):
    f = flat(a)
    if len(f) < 2:
        raise CalcError("Au moins deux valeurs sont nécessaires")
    m = fn_mean(*a)
    return sum(((x - m)**2 for x in f), sp.S.Zero) / (len(f) - 1)


def sort_num(vals):
    try:
        return sorted(vals, key=lambda e: float(strip_units(e)))
    except TypeError:
        raise CalcError("Cette opération demande des valeurs numériques")


def fn_median(*a):
    f = sort_num(flat(a))
    n = len(f)
    if not n:
        raise CalcError("Liste vide")
    return f[n // 2] if n % 2 else (f[n // 2 - 1] + f[n // 2]) / 2


def extremum(cls, sign):
    def f(*a):
        v = flat(a)
        if not v:
            raise CalcError("Liste vide")
        if all(strip_units(e).is_number for e in v):
            return sort_num(v)[-1 if sign > 0 else 0]
        return cls(*v)
    return f


def fn_round(x, n=sp.S.Zero):
    q = sp.Integer(10)**int(n)
    x = strip_units(x) if not x.free_symbols else x
    y = sp.nsimplify(x) * q if x.is_Rational else x.evalf(30) * q
    r = sp.floor(abs(y) + sp.Rational(1, 2)) * (1 if y >= 0 else -1)
    return r / q


def fn_factorial(n):
    if getattr(n, 'is_number', False) and n > 20000:
        raise CalcError("Factorielle trop grande")
    return sp.factorial(n) if not (n.is_number and not n.is_Integer) else sp.gamma(n + 1)


def pair(x, y):
    a, b = vec_floats(x), vec_floats(y)
    if len(a) != len(b):
        raise CalcError("Les deux vecteurs doivent avoir la même longueur")
    return a, b


def fn_polyfit(x, y, n=sp.S.One):
    a, b = pair(x, y)
    if len(a) <= int(n):
        raise CalcError("Pas assez de points pour ce degré")
    return from_np(np.polyfit(a, b, int(n)))


def fn_interp(x, y, x0):
    a, b = pair(x, y)
    o = np.argsort(a)
    if is_mat(x0):
        return from_np(np.interp(vec_floats(x0), a[o], b[o]))
    return sp.Float(float(np.interp(float(x0), a[o], b[o])), 17)


def fn_dot(a, b):
    if not (is_mat(a) and is_mat(b)) or len(a) != len(b):
        raise CalcError("scal attend deux vecteurs de même longueur")
    return sum((x * y for x, y in zip(a, b)), sp.S.Zero)


def fn_cross(a, b):
    if not (is_mat(a) and is_mat(b)) or len(a) != 3 or len(b) != 3:
        raise CalcError("vect attend deux vecteurs à 3 composantes")
    return sp.Matrix(list(a)).cross(sp.Matrix(list(b)))


def fn_emul(a, b):
    if not (is_mat(a) and is_mat(b)) or a.shape != b.shape:
        raise CalcError("prodel attend deux tableaux de mêmes dimensions")
    return sp.Matrix(a.rows, a.cols, [x * y for x, y in zip(a, b)])


def fn_index(m, i, axis):
    k = int(i) - 1
    if not 0 <= k < (m.cols if axis else m.rows):
        raise CalcError("Indice hors limites (les indices commencent à 1)")
    return m[:, k] if axis else m[k, :]


def fn_norm(v):
    return sp.sqrt(sum((sp.Abs(x)**2 if x.has(sp.I) else x**2 for x in v), sp.S.Zero)) if is_mat(v) else sp.Abs(v)


def cumsum(v):
    out, s = [], sp.S.Zero
    for x in v:
        s += x
        out.append(s)
    return sp.Matrix(out)


def fn_factorint(n):
    n = sp.Integer(n)
    if n > 10**40:
        raise CalcError("Nombre trop grand à factoriser")
    return sp.Matrix([[sp.Integer(p), sp.Integer(k)] for p, k in sorted(sp.factorint(n).items())])


# Fonctions appliquées élément par élément sur les vecteurs
ELEMENTWISE = {
    'sin': sp.sin, 'cos': sp.cos, 'tan': sp.tan, 'cot': sp.cot, 'arcsin': sp.asin, 'arccos': sp.acos,
    'arctan': sp.atan, 'sinh': sp.sinh, 'cosh': sp.cosh, 'tanh': sp.tanh, 'asinh': sp.asinh, 'acosh': sp.acosh,
    'atanh': sp.atanh, 'exp': sp.exp, 'ln': sp.log, 'log': lambda x: sp.log(x, 10), 'log10': lambda x: sp.log(x, 10),
    'log2': lambda x: sp.log(x, 2), 'sqrt': sp.sqrt, 'cbrt': sp.cbrt, 'abs': sp.Abs, 'sign': sp.sign,
    'floor': sp.floor, 'ceil': sp.ceiling, 're': sp.re, 'im': sp.im, 'conj': sp.conjugate, 'arg': sp.arg,
    'gamma': sp.gamma, 'erf': sp.erf, 'erfc': sp.erfc, 'step': lambda x: sp.Heaviside(x, 1),
    'factorial': fn_factorial, 'simplify': sp.simplify, 'expand': sp.expand, 'factor': sp.factor,
    'apart': sp.apart, 'float': to_numeric, 'dirac': sp.DiracDelta}
PLAIN = {
    'root': sp.root, 'atan2': sp.atan2, 'max': extremum(sp.Max, 1), 'min': extremum(sp.Min, -1), 'round': fn_round,
    'gcd': sp.gcd, 'lcm': sp.lcm, 'mod': sp.Mod, 'quo': lambda a, b: sp.floor(a / b),
    'isprime': lambda n: sp.true if sp.isprime(int(n)) else sp.false, 'factorint': fn_factorint,
    'binomial': sp.binomial, 'det': fn_det, 'inv': fn_inv, 'transp': lambda m: m.T, 'tr': lambda m: square(m).trace(),
    'rank': lambda m: sp.Integer(m.rank()), 'norm': fn_norm, 'eigenvals': fn_eigenvals, 'eigenvects': fn_eigenvects,
    'identity': lambda n: sp.eye(min(int(n), 60)), 'dot': fn_dot, 'cross': fn_cross, 'emul': fn_emul,
    'rref': lambda m: m.rref()[0], 'mean': fn_mean, 'median': fn_median, 'var': fn_var,
    'stdev': lambda *a: sp.sqrt(fn_var(*a)), 'len': lambda v: sp.Integer(len(v)), 'col': lambda m, i: fn_index(m, i, 1),
    'row': lambda m, i: fn_index(m, i, 0), 'polyfit': fn_polyfit, 'linfit': lambda x, y: fn_polyfit(x, y, 1),
    'interp': fn_interp, 'corr': lambda x, y: sp.Float(float(np.corrcoef(*pair(x, y))[0, 1]), 17),
    'r2': lambda x, y: sp.Float(float(np.corrcoef(*pair(x, y))[0, 1])**2, 17), 'cumsum': cumsum,
    'sort': lambda v: sp.Matrix(sort_num(list(v))), 'besselj': sp.besselj, 'bessely': sp.bessely,
    'pnorm': lambda x, m=sp.S.Zero, s=sp.S.One: (1 + sp.erf((x - m) / (s * sp.sqrt(2)))) / 2,
    'dnorm': lambda x, m=sp.S.Zero, s=sp.S.One: sp.exp(-((x - m) / s)**2 / 2) / (s * sp.sqrt(2 * sp.pi))}
SPECIAL = {'diff', 'integrate', 'limit', 'sum', 'product', 'solve', 'nsolve', 'series', 'dsolve', 'if',
           'subs', 'PLAGE', 'laplace', 'invlaplace', 'fourier', 'grad', 'odenum', 'div', 'curl'}


# ------------------------------- Équations différentielles : résolution numérique ---
class NumSolution:
    """Solution numérique d'un système différentiel (Dormand-Prince 5(4) à pas adaptatif)."""
    C = (0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1)
    A = ((), (1 / 5,), (3 / 40, 9 / 40), (44 / 45, -56 / 15, 32 / 9),
         (19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729),
         (9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656),
         (35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84))
    E = (71 / 57600, 0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40)

    def __init__(self, f, t0, y0, t1, names, orders):
        self.names, self.orders = names, orders
        self.first = [sum(orders[:i]) for i in range(len(orders))]
        self.funcs = {}
        t, y = float(t0), np.array(y0, float)
        d = 1.0 if t1 > t0 else -1.0
        span = abs(t1 - t0)
        hmax = span / 1000
        k0 = f(t, y)
        T, Y, D = [t], [y], [k0]
        h, steps = hmax / 100, 0
        self.stopped = None
        if not np.all(np.isfinite(k0)):
            raise CalcError("L'équation n'est pas définie au point de départ")
        while (t1 - t) * d > 1e-13 * span:
            steps += 1
            if steps > 400000:
                raise CalcError("Résolution numérique trop longue : réduisez l'intervalle")
            h = min(h, abs(t1 - t))
            k = [k0]
            for i in range(1, 7):
                k.append(f(t + self.C[i] * h * d, y + h * d * sum(a * q for a, q in zip(self.A[i], k) if a)))
            y1 = y + h * d * sum(a * q for a, q in zip(self.A[6], k) if a)
            err = h * sum(e * q for e, q in zip(self.E, k) if e)
            with np.errstate(all='ignore'):
                r = float(np.max(np.abs(err) / (1e-11 + 1e-9 * np.maximum(np.abs(y), np.abs(y1)))))
            if not math.isfinite(r) or not np.all(np.isfinite(k[6])):
                r = 1e6
            if r <= 1:
                t, y, k0 = t + h * d, y1, k[6]
                T.append(t)
                Y.append(y)
                D.append(k0)
            h = min(hmax, h * min(5.0, max(.1, .9 * max(r, 1e-10)**-.2)))
            if h < 1e-13 * max(span, abs(t)):
                self.stopped = t                        # la solution tend vers l'infini : on garde ce qui est valable
                break
        o = slice(None, None, 1 if d > 0 else -1)
        self.T, self.Y, self.D = np.array(T)[o], np.array(Y)[o], np.array(D)[o]
        if len(self.T) < 2:
            raise CalcError("Résolution impossible à partir de ce point de départ")

    def value(self, i, j, x):
        """Inconnue i, dérivée d'ordre j (interpolation d'Hermite) ; nan hors de l'intervalle."""
        if type(x).__module__.startswith('mpmath') or isinstance(x, sp.Basic):
            x = complex(x)
        x = np.real(np.asarray(x)).astype(float)
        c, der = self.first[i] + j, j == self.orders[i]
        c -= der
        T, y, d = self.T, self.Y[:, c], self.D[:, c]
        n = np.clip(np.searchsorted(T, x, 'right') - 1, 0, len(T) - 2)
        h = T[n + 1] - T[n]
        s = (x - T[n]) / h
        a, b, p, q = y[n], y[n + 1], h * d[n], h * d[n + 1]
        if der:
            r = ((6 * s**2 - 6 * s) * (a - b) + (3 * s**2 - 4 * s + 1) * p + (3 * s**2 - 2 * s) * q) / h
        else:
            r = (2 * s**3 - 3 * s**2 + 1) * a + (s**3 - 2 * s**2 + s) * p + (3 * s**2 - 2 * s**3) * b + (s**3 - s**2) * q
        eps = 1e-9 * (T[-1] - T[0])
        r = np.where((x >= T[0] - eps) & (x <= T[-1] + eps), r, np.nan)
        return r if r.ndim else float(r)

    def func(self, i, j=0):
        """Fonction SymPy associée : utilisable dans tous les calculs, dérivable et traçable."""
        if (i, j) not in self.funcs:
            sol = self
            name = self.names[i]

            def ev(cls, x):
                if x.is_number and x.is_extended_real and x.is_finite:
                    v = sol.value(i, j, float(x))
                    if v != v:
                        lo, hi = (('%.4g' % z).replace('.', ',') for z in (sol.T[0], sol.T[-1]))
                        raise CalcError("Valeur hors de l'intervalle résolu [%s ; %s]" % (lo, hi) + (
                            " (la solution diverge)" if sol.stopped is not None else ""))
                    return sp.Float(v, 17)

            def fdiff(self_, argindex=1):
                if j >= sol.orders[i]:
                    raise CalcError("Dérivée d'ordre trop élevé pour une solution numérique")
                return sol.func(i, j + 1)(self_.args[0])
            self.funcs[i, j] = type(name + '_num' * 1 + "_d%d" % j, (sp.Function,), {
                'eval': classmethod(ev), 'fdiff': fdiff, 'nargs': 1,
                '_imp_': staticmethod(lambda x: sol.value(i, j, x)),
                '_latex': lambda self_, pr, *a, **k: '%s%s\\left(%s\\right)' % (name_tex(name), "'" * j, pr._print(self_.args[0]))})
        return self.funcs[i, j]


_SOLUTIONS = {}


def solve_numeric(ev, a):
    """equadiffnum(équation(s); inconnue(s); fin; conditions initiales…)"""
    usage = "Syntaxe : equadiffnum(y'' + sin(y) = 0; y(t); 20; y(0)=1; y'(0)=0)"
    if len(a) < 4:
        raise CalcError(usage)
    unk = a[1][1] if a[1][0] == 'list' else [a[1]]
    if any(u[0] != 'call' or len(u[2]) != 1 or u[2][0][0] != 'name' for u in unk) or len({u[2][0][1] for u in unk}) != 1:
        raise CalcError(usage)
    tn = unk[0][2][0][1]
    t = sp.Symbol(tn)
    names = [u[1] for u in unk]
    ys = [sp.Function(n)(t) for n in names]
    ch = ev.child({tn: t, **dict(zip(names, ys))})
    eqs = [ch.ev(e) for e in (a[0][1] if a[0][0] == 'list' else [a[0]])]
    if any(not isinstance(e, (sp.Eq, sp.Expr)) for e in eqs):
        raise CalcError(usage)
    eqs = [strip_units(e.lhs - e.rhs if isinstance(e, sp.Eq) else e) for e in eqs]
    if len(eqs) != len(ys):
        raise CalcError("Il faut autant d'équations que de fonctions inconnues")

    def order(y):
        return max([d.derivative_count for e in eqs for d in e.atoms(sp.Derivative) if d.expr == y] + [0])
    orders = [order(y) for y in ys]
    if 0 in orders:
        raise CalcError("Aucune dérivée de %s dans les équations" % names[orders.index(0)])

    def number(n):
        v = strip_units(ev.ev(n))
        try:
            return float(v)
        except TypeError:
            raise CalcError("Une valeur numérique est attendue dans les conditions")
    if a[2][0] == 'cmp':
        raise CalcError("Indiquez la fin de l'intervalle avant les conditions. " + usage)
    t1 = number(a[2])
    ics, starts = {}, set()
    for c in a[3:]:
        if c[0] != 'cmp' or c[1] != '=' or c[2][0] != 'call' or c[2][1].rstrip("'") not in names or len(c[2][2]) != 1:
            raise CalcError("Condition initiale attendue, ex. y(0)=1 ou y'(0)=0")
        base = c[2][1].rstrip("'")
        starts.add(number(c[2][2][0]))
        ics[names.index(base), len(c[2][1]) - len(base)] = number(c[3])
    if len(starts) != 1:
        raise CalcError("Toutes les conditions doivent porter sur le même point de départ")
    t0 = starts.pop()
    if t0 == t1:
        raise CalcError("L'intervalle de résolution est vide")
    need = [(i, j) for i, o in enumerate(orders) for j in range(o)]
    for i, j in need:
        if (i, j) not in ics:
            raise CalcError("Condition initiale manquante : %s%s(%g)" % (names[i], "'" * j, t0))
    if len(ics) > len(need):
        raise CalcError("Trop de conditions initiales pour l'ordre de l'équation")
    key = repr((eqs, names, t0, t1, sorted(ics.items())))
    if key not in _SOLUTIONS:
        state = {(i, j): sp.Dummy('s') for i, j in need}
        top = [sp.Dummy('h') for _ in ys]
        rep = {}
        for i, y in enumerate(ys):
            for j in range(orders[i], 0, -1):
                rep[sp.Derivative(y, (t, j))] = top[i] if j == orders[i] else state[i, j]
        flat_ = [e.doit().xreplace(rep).xreplace({y: state[i, 0] for i, y in enumerate(ys)}) for e in eqs]
        left = set().union(*(e.free_symbols for e in flat_)) - {t} - set(top) - set(state.values())
        if left:
            raise CalcError("Valeur numérique non définie : " + ', '.join(sorted(s.name for s in left)))
        try:
            s = sp.solve(flat_, top, dict=True)
        except NotImplementedError:
            s = []
        if len(s) != 1 or any(h not in s[0] for h in top):
            raise CalcError("Impossible d'isoler la dérivée d'ordre le plus élevé")
        rhs = sp.lambdify([t] + [state[q] for q in need], [s[0][h] for h in top], modules=['numpy'], cse=True)
        pos = {q: k for k, q in enumerate(need)}

        def f(x, y):
            with np.errstate(all='ignore'):
                try:
                    h = rhs(x, *y)
                except (OverflowError, ZeroDivisionError):
                    return np.full(len(y), np.nan)
            return np.array([y[pos[i, j + 1]] if j + 1 < orders[i] else (h[i] if not np.iscomplexobj(h[i]) else np.nan)
                             for i, j in need], float)
        if len(_SOLUTIONS) > 60:
            _SOLUTIONS.clear()
        _SOLUTIONS[key] = NumSolution(f, t0, [ics[q] for q in need], t1, names, orders)
    sol = _SOLUTIONS[key]
    r = [sol.func(i)(t) for i in range(len(ys))]
    return ev.back(r[0] if len(r) == 1 else sp.Matrix(r), tn, t)


# ----------------------------------------------------------- Calcul vectoriel ---
def as_vec(v, what, sizes=(2, 3)):
    if not is_mat(v) or min(v.shape) != 1 or len(v) not in sizes:
        raise CalcError("%s attend des vecteurs à %s composantes" % (what, ' ou '.join(map(str, sizes))))
    return sp.Matrix(list(v))


def fn_unit(v):
    n = fn_norm(v)
    if n == 0:
        raise CalcError("Le vecteur nul n'a pas de direction")
    return v / n


def fn_angle(a, b):
    a, b = strip_units(a), strip_units(b)
    d = fn_dot(a, b)
    n = fn_norm(a) * fn_norm(b)
    if n == 0:
        raise CalcError("L'angle avec le vecteur nul n'est pas défini")
    c = sp.simplify(d / n)
    if c.is_number and abs(c.evalf()) > 1:                 # arrondi flottant : 1,0000000001
        c = sp.sign(c)
    return sp.acos(c)


def fn_proj(a, b):
    n = fn_dot(b, b)
    if n == 0:
        raise CalcError("Projection sur le vecteur nul")
    return b * (fn_dot(a, b) / n)


def fn_mixed(a, b, c):
    return fn_dot(as_vec(a, 'mixte', (3,)), fn_cross(b, c))


def fn_hcat(*a):
    """Place des vecteurs ou matrices côte à côte, en colonnes."""
    if not a or not all(is_mat(x) for x in a) or len({x.rows for x in a}) != 1:
        raise CalcError("juxtaposer attend des vecteurs ayant le même nombre de valeurs")
    return sp.Matrix.hstack(*[sp.Matrix(x) for x in a])


PLAIN.update({'hcat': fn_hcat, 'unitvec': fn_unit, 'angle': fn_angle, 'proj': fn_proj, 'mixed': fn_mixed})


class Evaluator:
    def __init__(self, env, numeric=True, local=None, cells=None, depth=0):
        self.env, self.numeric, self.local = env, numeric, local or {}
        self.cells, self.depth = cells, depth

    def child(self, local):
        return Evaluator(self.env, self.numeric, {**self.local, **local}, self.cells, self.depth)

    def lookup(self, n):
        if n in self.local:
            return self.local[n]
        if self.cells:
            v = self.cells(n)
            if v is not None:
                return v
        if n in self.env:
            return self.env[n][0]
        return CONSTS.get(n)

    def ev(self, n):
        k = n[0]
        if k == 'num':
            return sp.Integer(n[1]) if n[1].isdigit() else sp.Rational(n[1])
        if k == 'str':
            return n[1]
        if k == 'name':
            v = self.lookup(n[1])
            if v is None:
                if "'" in n[1]:
                    return self.ev_prime(n[1], None)
                v = sp.Symbol(n[1])
            if isinstance(v, sp.core.function.AppliedUndef):
                return v
            return v
        if k == 'paren':
            return self.ev(n[1])
        if k == 'neg':
            return -self.ev(n[1])
        if k == 'post':
            v = self.ev(n[2])
            if n[1] == '%':
                return v / 100
            return v.applyfunc(fn_factorial) if is_mat(v) else fn_factorial(v)
        if k == 'quant':
            return self.ev(n[1]) * self.unit(n[2])
        if k == 'bin':
            a, b = self.ev(n[2]), self.ev(n[3])
            for x in (a, b):
                if isinstance(x, FuncDef):
                    raise CalcError("« %s » est une fonction : écrivez %s(…)" % (x.name, x.name))
                if isinstance(x, str):
                    raise CalcError("Un texte ne peut pas être utilisé dans un calcul")
            return {'+': add, '-': lambda p, q: add(p, q, -1), '*': mul, 'imp': mul, '/': div,
                    '^': safe_pow}[n[1]](a, b)
        if k == 'list':
            items = [self.ev(x) for x in n[1]]
            if not items:
                raise CalcError("Liste vide")
            if any(is_mat(x) for x in items):
                if all(x[0] == 'list' for x in n[1]) and all(is_mat(x) for x in items):
                    if len({len(x) for x in items}) > 1:
                        raise CalcError("Toutes les lignes de la matrice doivent avoir la même longueur")
                    return sp.Matrix([list(x) for x in items])
                return sp.Matrix(flat(items))
            return sp.Matrix(items)
        if k == 'range':
            a, b = self.ev(n[1]), self.ev(n[2])
            s = self.ev(n[3]) if n[3] else (sp.S.One if b >= a else -sp.S.One)
            if s == 0:
                raise CalcError("Pas nul")
            cnt = int(sp.floor((b - a) / s + sp.Rational(1, 10**9))) + 1
            if cnt > 20000:
                raise CalcError("Plage trop grande (20 000 valeurs au maximum)")
            if cnt < 1:
                raise CalcError("Plage vide : vérifiez les bornes et le pas")
            return sp.Matrix([a + i * s for i in range(cnt)])
        if k == 'index':
            m, idx = self.ev(n[1]), [self.ev(i) for i in n[2]]
            if not is_mat(m):
                if isinstance(m, sp.Symbol) and m not in UNIT_SYMS and n[1][0] == 'name' and self.lookup(n[1][1]) is None:
                    raise CalcError("« %s » n'est pas défini au-dessus de cette ligne%s" % (m.name, self.hint(m.name)))
                raise CalcError("Seuls les vecteurs et matrices peuvent être indicés (ou unité inconnue entre crochets)")
            idx = [int(i) - 1 for i in idx]
            if len(idx) == 1:
                if min(m.shape) > 1:
                    raise CalcError("Matrice : deux indices sont attendus, ex. A[1;2]")
                if not 0 <= idx[0] < len(m):
                    raise CalcError("Indice hors limites (les indices commencent à 1)")
                return m[idx[0]]
            if not (0 <= idx[0] < m.rows and 0 <= idx[1] < m.cols):
                raise CalcError("Indice hors limites (les indices commencent à 1)")
            return m[idx[0], idx[1]]
        if k == 'cmp':
            a, b = self.ev(n[2]), self.ev(n[3])
            if n[1] in ('=', '!='):
                r = sp.Eq(a, b)
                return r if n[1] == '=' else sp.Not(r)
            return {'<': sp.Lt, '>': sp.Gt, '<=': sp.Le, '>=': sp.Ge}[n[1]](a, b)
        if k in ('and', 'or'):
            return (sp.And if k == 'and' else sp.Or)(self.ev(n[1]), self.ev(n[2]))
        if k == 'not':
            return sp.Not(self.ev(n[1]))
        if k == 'call':
            return self.call(n[1], n[2])
        raise CalcError("Expression non reconnue")

    def hint(self, name):
        """Suggère la variable voisine : avec ou sans flèche, ou en changeant majuscules et minuscules."""
        def key(s):
            return s.lower()[4:] if s.lower().startswith('vec_') else s.lower()
        near = [k for k in self.env if k != name and key(k) == key(name)]
        return ". Vouliez-vous écrire %s ?" % near[0] if near else ''

    def unit(self, n):
        ev = Evaluator({}, True, {**UNITS, 'Omega': UNITS['Ω'], 'kOmega': UNITS['kΩ'], 'MOmega': UNITS['MΩ']})
        return ev.ev(n)

    def ev_prime(self, name, args):
        base = name.rstrip("'")
        order = len(name) - len(base)
        f = self.lookup(base)
        if isinstance(f, sp.core.function.AppliedUndef):
            t = f.args[0]
            d = sp.Derivative(f, (t, order))
            return d if not args else d.subs(t, args[0])
        if isinstance(f, FuncDef) and args and len(f.params) == 1:
            t = sp.Dummy('t')
            return sp.diff(self.apply(f, [t]), t, order).subs(t, args[0])
        raise CalcError("Dérivée %s : la fonction %s n'est pas définie" % (name, base))

    def apply(self, f, args):
        if len(args) != len(f.params):
            raise CalcError("%s attend %d argument%s" % (f.name, len(f.params), 's' * (len(f.params) > 1)) + (
                " (nombre décimal : écrivez %s(0.5) avec un point)" % f.name if len(args) == len(f.params) + 1 else ""))
        if self.depth > 120:
            raise CalcError("Récursion trop profonde dans %s" % f.name)
        return Evaluator(f.env, self.numeric, dict(zip(f.params, args)), None, self.depth + 1).ev(f.body)

    def call(self, name, a):
        f = self.lookup(name) if name not in CONSTS or name in self.local or name in self.env else None
        if "'" in name:
            return self.ev_prime(name, [self.ev(x) for x in a])
        if isinstance(f, FuncDef):
            args = [self.ev(x) for x in a]
            if len(f.params) == 1 and len(args) == 1 and is_col(args[0]) and len(args[0]) > 1:
                try:
                    return self.apply(f, args)
                except CalcError:
                    return sp.Matrix([self.apply(f, [x]) for x in args[0]])
            return self.apply(f, args)
        if isinstance(f, sp.core.function.AppliedUndef):
            return f.func(self.ev(a[0]))
        c = canon(name)
        known = c in SPECIAL or c in ELEMENTWISE or c in PLAIN
        if f is not None or (name in CONSTS and not known):
            f = CONSTS[name] if f is None else f
            if len(a) == 1:
                return mul(f, self.ev(a[0]))
            raise CalcError("« %s » n'est pas une fonction" % name)
        if c in SPECIAL:
            return getattr(self, 'do_' + c.lower())(a)
        if not known:
            raise CalcError("Fonction inconnue : %s" % name)
        args = [self.ev(x) for x in a]
        if any(isinstance(x, (FuncDef, str)) for x in args):
            raise CalcError("Argument non valide pour %s" % name)
        try:
            if c in ELEMENTWISE:
                g = ELEMENTWISE[c]
                if c == 'log' and len(args) == 2:
                    return sp.log(args[0], args[1])
                if len(args) != 1:
                    raise CalcError("%s attend un seul argument" % name)
                if c in ('sqrt', 'abs') and not is_mat(args[0]) and args[0].is_Rational and args[0].q > 10**40:
                    args[0] = args[0].evalf(30)
                return args[0].applyfunc(g) if is_mat(args[0]) else g(args[0])
            return PLAIN[c](*args)
        except (TypeError, AttributeError) as e:
            if isinstance(e, TypeError) and 'argument' in str(e):
                raise CalcError("Nombre d'arguments incorrect pour %s" % name)
            raise CalcError("Arguments non valides pour %s" % name)

    # -- Fonctions qui lient une variable ------------------------------------
    def var(self, n):
        if n[0] != 'name':
            raise CalcError("Un nom de variable est attendu")
        return n[1], sp.Symbol(n[1])

    def need(self, a, lo, hi, usage):
        if not lo <= len(a) <= hi:
            raise CalcError("Syntaxe : " + usage)

    def back(self, r, name, s):
        """Remplace la variable par sa valeur si elle est connue (calcul numérique)."""
        v = self.local.get(name)
        if v is None and self.numeric and name in self.env:
            v = self.env[name][0]
        if v is None or isinstance(v, (FuncDef, str)) or is_mat(v) or v == s:
            return r
        return r.subs(s, v)

    def body(self, n, name, s):
        e = self.child({name: s}).ev(n)
        if isinstance(e, FuncDef):
            if len(e.params) != 1:
                raise CalcError("Précisez les arguments de %s" % e.name)
            e = self.apply(e, [s])
        return e

    def do_diff(self, a):
        self.need(a, 2, 3, "derivee(f(x); x) ou derivee(f(x); x; ordre)")
        n, s = self.var(a[1])
        e = self.body(a[0], n, s)
        k = int(self.ev(a[2])) if len(a) == 3 else 1
        return self.back(sp.diff(e, s, k), n, s)

    def do_grad(self, a):
        self.need(a, 2, 2, "gradient(f; [x; y])")
        names = [self.var(x) for x in (a[1][1] if a[1][0] == 'list' else [a[1]])]
        e = self.child(dict(names)).ev(a[0])
        return sp.Matrix([sp.diff(e, s) for _, s in names])

    def do_odenum(self, a):
        return solve_numeric(self, a)

    def _field(self, a, usage):
        self.need(a, 2, 2, usage)
        if a[1][0] != 'list':
            raise CalcError("Syntaxe : " + usage)
        names = [self.var(x) for x in a[1][1]]
        e = self.child(dict(names)).ev(a[0])
        if not is_mat(e) or len(e) != len(names):
            raise CalcError("Il faut autant de composantes que de variables")
        return list(e), [s for _, s in names]

    def do_div(self, a):
        f, v = self._field(a, "divergence([P; Q; R]; [x; y; z])")
        return sum((sp.diff(p, s) for p, s in zip(f, v)), sp.S.Zero)

    def do_curl(self, a):
        f, v = self._field(a, "rotationnel([P; Q; R]; [x; y; z])")
        if len(f) == 2:
            return sp.diff(f[1], v[0]) - sp.diff(f[0], v[1])
        if len(f) != 3:
            raise CalcError("rotationnel attend 2 ou 3 composantes")
        D = sp.diff
        return sp.Matrix([D(f[2], v[1]) - D(f[1], v[2]), D(f[0], v[2]) - D(f[2], v[0]), D(f[1], v[0]) - D(f[0], v[1])])

    def do_integrate(self, a):
        if len(a) not in (2, 4):
            raise CalcError("Syntaxe : integrale(f(x); x) ou integrale(f(x); x; a; b)")
        n, s = self.var(a[1])
        e = self.body(a[0], n, s)
        if is_mat(e):                                    # vecteur : intégration composante par composante
            lim = [self.ev(q) for q in a[2:]]
            if lim and self.numeric and not (e.free_symbols | lim[0].free_symbols | lim[1].free_symbols) - {s}:
                return e.applyfunc(lambda c: sp.Integral(c, (s, *lim)).evalf(17))
            r = e.applyfunc(lambda c: sp.integrate(c, (s, *lim) if lim else s))
            return r if lim else self.back(r, n, s)
        if len(a) == 2:
            r = sp.integrate(e, s)
            if r.has(sp.Integral):
                raise CalcError("Primitive introuvable sous forme explicite")
            return self.back(r, n, s)
        lo, hi = self.ev(a[2]), self.ev(a[3])
        free = (e.free_symbols | lo.free_symbols | hi.free_symbols) - {s}
        integ = sp.Integral(e, (s, lo, hi))
        if self.numeric and not free:
            r = integ.evalf(17)
            if r.is_number and not r.has(sp.Integral) and r.is_finite:
                return r
        return integ.doit(conds='none')

    def _series(self, a, plain, cls, what):
        if len(a) == 1:
            r = sp.S.Zero if cls is sp.Sum else sp.S.One
            for x in flat([self.ev(a[0])]):
                r = r + x if cls is sp.Sum else r * x
            return r
        if len(a) != 4:
            r = flat([self.ev(x) for x in a])
            return sum(r, sp.S.Zero) if cls is sp.Sum else sp.prod(r)
        n, s = self.var(a[1])
        lo, hi = self.ev(a[2]), self.ev(a[3])
        if lo.is_Integer and hi.is_Integer and 0 <= hi - lo <= 2000:
            r = sp.S.Zero if cls is sp.Sum else sp.S.One
            for i in range(int(lo), int(hi) + 1):
                t = self.child({n: sp.Integer(i)}).ev(a[0])
                if self.numeric and hi - lo > 60 and not is_mat(t):
                    t = to_numeric(t)
                r = r + t if cls is sp.Sum and not is_mat(t) else (add(r, t) if cls is sp.Sum else r * t)
            return r
        e = self.body(a[0], n, s)
        S = cls(e, (s, lo, hi))
        return S.doit()

    def do_sum(self, a):
        return self._series(a, sum, sp.Sum, 'somme')

    def do_product(self, a):
        return self._series(a, None, sp.Product, 'produit')

    def do_limit(self, a):
        self.need(a, 3, 4, 'limite(f(x); x; a) ou limite(f(x); x; a; "+")')
        n, s = self.var(a[1])
        side = self.ev(a[3]) if len(a) == 4 else '+-'
        p = self.ev(a[2])
        try:
            r = sp.limit(self.body(a[0], n, s), s, p, side if p.is_finite is not False else '+')
        except ValueError:
            r = sp.zoo
        if r.has(sp.zoo):
            raise CalcError("La limite n'existe pas (limites à gauche et à droite différentes)")
        return r

    def do_series(self, a):
        self.need(a, 2, 4, "taylor(f(x); x; x0; ordre)")
        n, s = self.var(a[1])
        x0 = self.ev(a[2]) if len(a) > 2 else sp.S.Zero
        k = int(self.ev(a[3])) if len(a) > 3 else 5
        return self.back(self.body(a[0], n, s).series(s, x0, k + 1).removeO(), n, s)

    def equations(self, ch, node, names):
        """Équations à résoudre ; une égalité entre vecteurs donne une équation par composante."""
        eqs = []
        for x in (node[1] if node[0] == 'list' else [node]):
            if x[0] == 'cmp' and x[1] == '=':
                p, q = ch.ev(x[2]), ch.ev(x[3])
            else:
                p, q = ch.ev(x), None
            if not is_mat(p) and not is_mat(q):
                eqs.append(p if q is None else sp.Eq(p, q))
                continue
            size = len(p) if is_mat(p) else len(q)
            p, q = (list(z) if is_mat(z) else [z if z is not None else sp.S.Zero] * size for z in (p, q))
            if len(p) != len(q):
                raise CalcError("Les deux vecteurs de l'équation n'ont pas la même dimension")
            for u, v in zip(p, q):
                d = sp.simplify(u - v)
                if d == 0:
                    continue                                  # composante toujours vérifiée
                if d.is_number:
                    raise CalcError("Équation vectorielle impossible : une composante ne dépend pas de l'inconnue")
                eqs.append(sp.Eq(d, 0))
            if not eqs:
                raise CalcError("L'équation est toujours vraie")
        present = set().union(*(e.free_symbols for e in eqs)) - set(UNIT_SYMS)
        if present and not present & {s for _, s in names}:
            raise CalcError("L'inconnue %s n'apparaît pas dans l'équation. Elle contient : %s%s" % (
                ', '.join(n for n, _ in names), ', '.join(sorted(s.name for s in present)),
                next((h for h in (self.hint(s.name) for s in present) if h), '')))
        return eqs

    def do_solve(self, a):
        self.need(a, 1, 2, "resoudre(équation; x) ou resoudre([éq1; éq2]; [x; y])")
        if len(a) == 1:
            raise CalcError("Précisez l'inconnue : resoudre(équation; x)")
        multi = a[1][0] == 'list'
        names = [self.var(x) for x in (a[1][1] if multi else [a[1]])]
        ch = self.child(dict(names))
        eqs = self.equations(ch, a[0], names)
        syms = [s for _, s in names]
        for e in eqs:
            if e in (sp.true, sp.false):
                raise CalcError("L'équation est toujours %s" % ("vraie" if e == sp.true else "fausse"))
        try:
            if not multi and len(eqs) == 1:
                if isinstance(eqs[0], sp.core.relational.Relational) and not isinstance(eqs[0], sp.Eq):
                    return sp.solve_univariate_inequality(eqs[0].subs(syms[0], sp.Symbol(syms[0].name, real=True)),
                                                          sp.Symbol(syms[0].name, real=True))
                sol = sp.solve(eqs[0], syms[0])
            else:
                sol = sp.solve(eqs, syms, dict=True)
                sol = [[d.get(s, s) for s in syms] for d in sol]
        except NotImplementedError:
            raise CalcError("Pas de solution exacte trouvée : essayez racine(f(x); x; valeur_de_départ)")
        if not sol:
            raise CalcError("Aucune solution trouvée")
        if not multi:
            sol = [z[0] if isinstance(z, list) else z for z in sol]
            return sol[0] if len(sol) == 1 else sp.Matrix(sol)
        return sp.Matrix(sol).T

    def do_nsolve(self, a):
        self.need(a, 2, 3, "racine(f(x); x; valeur_de_départ)")
        multi = a[1][0] == 'list'
        names = [self.var(x) for x in (a[1][1] if multi else [a[1]])]
        ch = self.child(dict(names))
        eqs = self.equations(ch, a[0], names)
        eqs = [e.lhs - e.rhs if isinstance(e, sp.Eq) else e for e in eqs]
        if not multi and len(eqs) > 1:
            raise CalcError("Équation vectorielle à plusieurs composantes : résolvez une composante, ex. racine(V[1] = 0; x; 1)")
        x0 = self.ev(a[2]) if len(a) == 3 else (sp.ones(len(names), 1) if multi else sp.S.One)
        try:
            if multi:
                return sp.nsolve(eqs, [s for _, s in names], [float(x) for x in x0])
            return sp.nsolve(eqs[0], names[0][1], float(x0))
        except (ValueError, ZeroDivisionError, TypeError):
            if not multi:
                r = bracket_root(eqs[0], names[0][1], float(x0))
                if r is not None:
                    return sp.Float(r, 17)
            raise CalcError("Pas de convergence : essayez une autre valeur de départ")

    def do_dsolve(self, a):
        usage = "equadiff(y'' + y = 0; y(x); y(0)=1; y'(0)=0)"
        if len(a) < 2 or a[1][0] != 'call' or len(a[1][2]) != 1 or a[1][2][0][0] != 'name':
            raise CalcError("Syntaxe : " + usage)
        yn, xn = a[1][1], a[1][2][0][1]
        x = sp.Symbol(xn)
        y = sp.Function(yn)(x)
        ch = self.child({yn: y, xn: x})
        eq = ch.ev(a[0])
        ics = {}
        for c in a[2:]:
            e = ch.ev(c)
            if not isinstance(e, sp.Eq):
                raise CalcError("Condition initiale attendue, ex. y(0)=1")
            ics[e.lhs] = e.rhs
        try:
            sol = sp.dsolve(eq, y, ics=ics or None)
        except (NotImplementedError, ValueError):
            raise CalcError("Pas de solution exacte trouvée : essayez equadiffnum (résolution numérique)")
        sol = sol if isinstance(sol, list) else [sol]
        r = [s.rhs if s.lhs == y else s for s in sol]
        r = r[0] if len(r) == 1 else sp.Matrix(r)
        return self.back(r, xn, x)

    def do_if(self, a):
        self.need(a, 3, 3, "si(condition; valeur_si_vrai; valeur_si_faux)")
        c = self.ev(a[0])
        if c == True:  # noqa: E712
            return self.ev(a[1])
        if c == False:  # noqa: E712
            return self.ev(a[2])
        return sp.Piecewise((self.ev(a[1]), c), (self.ev(a[2]), True))

    def do_subs(self, a):
        self.need(a, 3, 3, "remplacer(expression; x; valeur)")
        n, s = self.var(a[1])
        return self.body(a[0], n, s).subs(s, self.ev(a[2]))

    def do_laplace(self, a):
        self.need(a, 3, 3, "laplace(f(t); t; s)")
        n, t = self.var(a[1])
        m, s = self.var(a[2])
        tp = sp.Symbol(n, positive=True)
        r = sp.laplace_transform(self.body(a[0], n, tp), tp, s, noconds=True)
        return self.back(sp.simplify(r), m, s)

    def do_invlaplace(self, a):
        self.need(a, 3, 3, "invlaplace(F(s); s; t)")
        n, s = self.var(a[1])
        m, _ = self.var(a[2])
        tp = sp.Symbol(m, positive=True)
        r = sp.inverse_laplace_transform(self.body(a[0], n, s), s, tp)
        return self.back(sp.simplify(r).subs(tp, sp.Symbol(m)), m, sp.Symbol(m))

    def do_fourier(self, a):
        self.need(a, 4, 4, "fourier(f(t); t; T; n)")
        n, s = self.var(a[1])
        T, k = self.ev(a[2]), int(self.ev(a[3]))
        f = self.body(a[0], n, s)
        w = 2 * sp.pi / T
        r = sp.integrate(f, (s, 0, T)) / T
        for i in range(1, min(k, 50) + 1):
            for g in (sp.cos, sp.sin):
                r += 2 / T * sp.integrate(f * g(i * w * s), (s, 0, T)) * g(i * w * s)
        return self.back(r, n, s)

    def do_plage(self, a):
        return self.cells(('PLAGE', a[0][1], a[1][1]))


def lambdify_expr(e, syms):
    e = strip_units(e)
    left = e.free_symbols - set(syms)
    if left:
        raise CalcError("Variable non définie : " + ', '.join(sorted(s.name for s in left)))
    f = sp.lambdify(syms, e, modules=['numpy', {'erf': np.vectorize(math.erf), 'erfc': np.vectorize(math.erfc),
                                               'gamma': np.vectorize(_safe_gamma),
                                               'DiracDelta': lambda x: np.zeros_like(x)}, 'mpmath'])

    def g(*xs):
        with np.errstate(all='ignore'):
            shape = np.broadcast(*xs).shape
            try:
                y = np.asarray(f(*[x.astype(complex) if e.has(sp.log, sp.Pow, sp.asin, sp.acos, sp.acosh)
                                   and not e.has(sp.Piecewise, sp.Heaviside, sp.floor, sp.ceiling, sp.Mod, sp.erf,
                                                 sp.erfc, sp.gamma, sp.Max, sp.Min)
                                   else x for x in xs]))
                y = np.broadcast_to(y.astype(complex), shape)
            except Exception:
                y = np.empty(shape, complex)
                for i in np.ndindex(shape):
                    try:
                        y[i] = complex(e.subs(dict(zip(syms, [float(x[i]) for x in xs]))).evalf())
                    except Exception:
                        y[i] = np.nan
            return np.where(np.abs(y.imag) <= 1e-9 * (np.abs(y.real) + 1e-9), y.real, np.nan).astype(float)
    return g


def bracket_root(e, s, x0):
    """Secours de racine() : cherche un changement de signe autour de x0, puis procède par dichotomie."""
    f = lambdify_expr(e, [s])

    def one(x):
        return float(f(np.array([x]))[0])
    w = abs(x0) or 1.0
    d = w * np.concatenate([np.linspace(0, 1, 201), np.geomspace(1.01, 1000, 200)])
    best = None
    for side in (1, -1):
        xs = x0 + side * d
        ys = f(xs)
        ok = np.isfinite(ys[:-1]) & np.isfinite(ys[1:]) & (np.sign(ys[:-1]) != np.sign(ys[1:]))
        for k in np.where(ok)[0][:5]:
            a, b, fa = xs[k], xs[k + 1], ys[k]
            for _ in range(200):
                c = (a + b) / 2
                fc = one(c)
                if fc == 0 or c in (a, b):
                    break
                if np.sign(fc) == np.sign(fa):
                    a, fa = c, fc
                else:
                    b = c
            # à une asymptote (1/x, tan x) la fonction explose au lieu de s'annuler
            if abs(one(c)) <= 1e-6 * (abs(ys[k]) + abs(ys[k + 1])) and (best is None or abs(c - x0) < abs(best - x0)):
                best = c
                break
    return best


def _safe_gamma(x):
    try:
        return math.gamma(x)
    except (ValueError, OverflowError):
        return float('nan')


def error_text(e):
    if isinstance(e, CalcError):
        return str(e)
    if isinstance(e, RecursionError):
        return "Récursion ou expression trop profonde"
    if isinstance(e, ZeroDivisionError):
        return "Division par zéro"
    if isinstance(e, (OverflowError, MemoryError)):
        return "Résultat trop grand"
    if isinstance(e, NotImplementedError):
        return "Calcul non pris en charge"
    msg = str(e).splitlines()[0] if str(e) else type(e).__name__
    return "Calcul impossible (%s)" % msg[:90]


# --------------------------------------------------------- Moteur document ---
IDENT_RE = re.compile(r"[^\W\d]\w*")
OPEN_TEX, CLOSE_TEX = '\ue000', '\ue001'


def boxes_plain_tex(boxes):
    """Boîtes -> TeX sur une seule ligne (pour le texte et les cellules)."""
    out = ''
    for b in boxes:
        if b[0] == 'tex':
            out += b[1]
        elif b[0] == 'sup':
            out += '^{%s}' % b[1]
        elif b[0] == 'par':
            out += r'\left(%s\right)' % boxes_plain_tex(b[1])
        elif b[0] == 'mat':
            out += r'\left[%s\right]' % r';\ '.join(r'\ '.join(boxes_plain_tex(c) for c in r) for r in b[1])
    return out


def col_name(c):
    s = ''
    c += 1
    while c:
        c, r = divmod(c - 1, 26)
        s = chr(65 + r) + s
    return s


CELL_RE = re.compile(r'^([A-Z]{1,2})([1-9]\d{0,3})$')


def cell_pos(ref):
    m = CELL_RE.match(ref)
    if not m:
        return None
    c = 0
    for ch in m.group(1):
        c = c * 26 + ord(ch) - 64
    return int(m.group(2)) - 1, c - 1


def parse_number(s):
    s = s.strip().replace('\u00a0', '').replace('\u202f', '').replace(' ', '').replace(',', '.').replace('−', '-')
    return sp.Rational(s) if re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?', s) else None


class Engine:
    """Évalue un document de haut en bas, avec mise en cache incrémentale."""

    def __init__(self):
        self.cache = {}
        self.current = None      # (identifiant du bloc, heure de début) pour la surveillance

    def run(self, regions, st, progress=None):
        self.st = st = {**st, '_user': set()}
        env, out = {}, {}
        self.stkey = repr([st.get(k) for k in ('digits', 'nummode', 'decsep', 'units', 'torque')])
        self.prefs = {}              # unité d'affichage préférée de chaque variable
        apply_units(st.get('units', ''))
        for r in regions:
            if len(self.cache) > 6000:
                self.cache.clear()
            f = {'math': self.math, 'table': self.table, 'plot': self.plot, 'text': self.text}.get(r['kind'])
            if f:
                if progress:
                    progress(r['id'])
                out[r['id']] = f(r, env)
        self.current = None
        return out, env

    def cached(self, tag, src, env, fn):
        names = set(IDENT_RE.findall(src))
        names |= {GREEK.get(n.split('_')[0], '') + ('_' + n.split('_', 1)[1] if '_' in n else '') for n in names}
        deps = tuple(sorted((n, env[n][1]) for n in names if n in env))
        key = hashlib.md5(repr((tag, src, self.stkey, deps)).encode()).hexdigest()
        if key not in self.cache:
            self.current = time.time()
            try:
                res = fn()
            except CalcInterrupt:
                self.current = None
                return ('err', "Calcul interrompu (trop long)"), key + 'x'
            except Exception as e:
                res = ('err', error_text(e))
            self.current = None
            self.cache[key] = res
        return self.cache[key], key

    # Blocs de calcul
    def math(self, r, env):
        lines, keys = [], []
        for src in r.get('src', '').split('\n'):
            if not src.strip():
                continue
            res, key = self.cached('m', src.strip(), env, lambda: self.statement(src.strip(), env))
            keys.append(key)
            if res[0] == 'err':
                lines.append({'boxes': self.echo(src), 'err': res[1]})
            else:
                lines.append({'boxes': res[1], 'err': None})
                if res[2]:
                    env[res[2]] = (res[3], key)
                    self.prefs[res[2]] = res[4]
                    (self.st['_user'].add if isinstance(res[3], FuncDef) else self.st['_user'].discard)(res[2])
        return {'lines': lines, 'key': tuple(keys)}

    def echo(self, src):
        if '\\' in src:
            return [('tex', src.strip().strip('$'))]
        try:
            s = parse_statement(src)
            return self.lhs(s) + TeX(self.st).boxes(s.expr) + ([('tex', '=' if s.show == '=' else r'\ \to\ ')] if s.show else [])
        except Exception:
            return [('raw', src)]

    def lhs(self, s):
        if not s.name:
            return []
        t = TeX(self.st)
        return [('tex', (t.call(s.name, [('name', p) for p in s.params]) if s.params and canon(s.name) not in
                         ('sqrt', 'exp', 'abs') else name_tex(s.name)) + ' := ')]

    def pref_name(self, n):
        n = n.rstrip("'")
        if self.prefs.get(n):
            return self.prefs[n]
        return TORQUE_UNIT if re.match(r'(vec_)?(moment|couple|torque)', strip_accents(n).lower()) else None

    def pref(self, n):
        """Unité d'affichage souhaitable pour une expression, d'après les variables qu'elle contient."""
        k = n[0]
        if k == 'name':
            return self.pref_name(n[1])
        if k in ('paren', 'neg', 'index'):
            return self.pref(n[1])
        if k == 'bin' and n[1] in '+-':
            return self.pref(n[2]) or self.pref(n[3])
        if k == 'bin' and n[1] in ('*', 'imp', '/'):
            if n[3][0] == 'num':
                return self.pref(n[2])
            return self.pref(n[3]) if n[2][0] == 'num' and n[1] != '/' else None
        if k == 'call':
            c = canon(n[1])
            if n[1].rstrip("'") in self.st['_user']:
                return self.pref_name(n[1])
            if c == 'cross':
                return TORQUE_UNIT
            if c in ('max', 'min', 'mean', 'median', 'stdev', 'norm', 'abs', 'sum', 'cumsum', 'sort', 'transp', 'col', 'round') and n[2]:
                return self.pref(n[2][0])
        return None

    def display_unit(self, ast_, val):
        """(valeur, arbre) de l'unité si elle convient à la grandeur, sinon None."""
        if not ast_ or not isinstance(val, (sp.Basic, sp.MatrixBase)):
            return None
        try:
            u = Evaluator({}).unit(ast_)
            dims = {dims_of(e) for e in (val if is_mat(val) else [val]) if e != 0}
            return (u, ast_) if dims == {dims_of(u)} and dims != {ZERO_DIM} else None
        except CalcError:
            return None

    def shown(self, s, val):
        """Boîtes du résultat d'une instruction, avec l'unité demandée ou l'unité habituelle de la variable."""
        numeric = s.show == '='
        if s.target:
            return value_boxes(val, self.st, numeric, Evaluator({}).unit(s.target), s.target)
        if s.expr[0] == 'call' and canon(s.expr[1]) == 'hcat' and is_mat(val) and len(s.expr[2]) == val.cols:
            return value_boxes(val, self.st, numeric, None, None,
                               [self.display_unit(self.pref(a), val[:, j]) for j, a in enumerate(s.expr[2])])
        ast_ = (self.pref_name(s.name) if s.name and not self.prefs.get(s.name) else None) or self.pref(s.expr)
        return value_boxes(val, self.st, numeric, *(self.display_unit(ast_, val) or (None, None)))

    def statement(self, src, env):
        if '\\' in src:
            return ('ok', [('tex', src.strip().strip('$'))], None, None)
        s = parse_statement(src)
        if s.params:
            self.st['_user'].add(s.name)
        boxes = self.lhs(s) + TeX(self.st).boxes(s.expr)
        if s.kind == 'show':
            return ('ok', boxes, None, None)
        if s.params:
            f = FuncDef(s.name, s.params, s.expr, dict(env))
            f.env[s.name] = (f, None)
            val = f
            if s.show:
                e = Evaluator(env, s.show == '=', {p: sp.Symbol(p) for p in s.params})
                res = e.ev(s.expr)
                boxes += [('tex', '=' if s.show == '=' else r'\ \to\ ')] + value_boxes(res, self.st, s.show == '=')
            return ('ok', boxes, s.name, val, s.target)
        ev = Evaluator(env, s.show != '->')
        val = ev.ev(s.expr)
        if s.name and is_mat(val):
            val = sp.ImmutableMatrix(val)
        for e in (val if is_mat(val) else [val]):
            if isinstance(e, sp.Basic):
                if e.has(sp.zoo) or e.has(sp.nan):
                    raise CalcError("Résultat non défini (division par zéro ?)")
                if e.free_symbols & set(UNIT_SYMS):
                    dims_of(e)
        if s.show:
            boxes += [('tex', '=' if s.show == '=' else r'\ \to\ ')] + self.shown(s, val)
        if s.name and isinstance(val, sp.Expr) and val.is_number and len(str(val)) > 400:
            val = val.evalf(30)
        return ('ok', boxes, s.name, val, (s.target or self.pref(s.expr)) if s.name else None)

    # Valeurs insérées dans le texte : {{expression}} et formules $...$
    def text(self, r, env):
        keys = []

        def rep(m):
            src = m.group(1).strip()

            def go():
                s = parse_statement(src if src.endswith(('=', '->', ']')) and '=' in src or src.endswith('->')
                                    else src + ' =')
                ev = Evaluator(env, s.show != '->')
                return ('ok', boxes_plain_tex(self.shown(s, ev.ev(s.expr))))
            res, key = self.cached('t', src, env, go)
            keys.append(key)
            if res[0] == 'err':
                return '⚠ ' + res[1]
            return OPEN_TEX + res[1] + CLOSE_TEX
        txt = re.sub(r'\{\{(.+?)\}\}', rep, r.get('text', ''))
        return {'text': txt, 'key': tuple(keys)}

    # Tableaux avec formules
    def table(self, r, env):
        cells = r.get('cells') or [['']]
        src = json.dumps([cells, r.get('header')], ensure_ascii=False)
        res, key = self.cached('tab', src, env, lambda: self.table_eval(r, cells, env))
        if res[0] == 'err':
            return {'cells': cells, 'err': res[1], 'key': key}
        name = r.get('name', '').strip()
        if name and res[2] is not None:
            env[name] = (res[2], key)
        return {'cells': res[1], 'key': key}

    def table_eval(self, r, cells, env):
        memo, busy = {}, set()
        nr, nc = len(cells), max(len(x) for x in cells)

        def value(i, j):
            if (i, j) in memo:
                return memo[i, j]
            if (i, j) in busy:
                raise CalcError("Référence circulaire")
            s = cells[i][j].strip() if j < len(cells[i]) else ''
            if s.startswith('='):
                busy.add((i, j))
                body = re.sub(r'\b([A-Z]{1,2}\d+)\s*:\s*([A-Z]{1,2}\d+)\b', r'PLAGE("\1"|"\2")', s[1:])
                # la barre évite toute confusion avec la virgule décimale
                body = body.replace('"|"', '";"' if ';' in body else '","')
                st = parse_statement(body if re.search(r'=\s*\[[^\]]*\]\s*$', body) else body + ' =')
                ev = Evaluator(env, True, None, lookup)
                v = ev.ev(st.expr)
                busy.discard((i, j))
                memo[i, j] = v
                targets[i, j] = (ev.unit(st.target), st.target) if st.target else (None, None)
            else:
                memo[i, j] = parse_number(s) if s else None
            return memo[i, j]

        def lookup(n):
            if isinstance(n, tuple):
                (r0, c0), (r1, c1) = cell_pos(n[1]), cell_pos(n[2])
                if max(r0, r1) >= nr or max(c0, c1) >= nc:
                    raise CalcError("Plage hors du tableau : %s:%s" % n[1:])
                vals = [value(i, j) for i in range(min(r0, r1), max(r0, r1) + 1)
                        for j in range(min(c0, c1), max(c0, c1) + 1)]
                return sp.Matrix([v for v in vals if v is not None] or [0])
            p = cell_pos(n)
            if p and p[0] < nr and p[1] < nc:
                v = value(*p)
                if v is None:
                    raise CalcError("La cellule %s n'est pas un nombre" % n)
                return v
            return None
        targets, shown = {}, []
        for i in range(nr):
            row = []
            for j in range(nc):
                s = cells[i][j] if j < len(cells[i]) else ''
                if s.strip().startswith('='):
                    try:
                        v = value(i, j)
                        t = targets.get((i, j), (None, None))
                        s = OPEN_TEX + boxes_plain_tex(value_boxes(v, self.st, True, *t)) + CLOSE_TEX
                    except Exception as e:
                        busy.discard((i, j))
                        s = '⚠ ' + error_text(e)
                row.append(s[1:] if s.startswith("'=") else s)     # '=… : texte et non formule
            shown.append(row)
        rows = []
        for i in range(1 if r.get('header', True) else 0, nr):
            row = []
            for j in range(nc):
                try:
                    v = value(i, j)
                except Exception:
                    v = None
                row.append(v if isinstance(v, sp.Expr) else None)
            rows.append(row)
        cols = [j for j in range(nc) if all(x[j] is not None for x in rows)]
        # les colonnes de texte valent 0 afin de conserver la numérotation des colonnes
        mat = sp.ImmutableMatrix([[x if x is not None else 0 for x in row] for row in rows]) if rows and cols else None
        return ('ok', shown, mat)

    # Graphiques
    def plot(self, r, env):
        spec = {k: r.get(k) for k in ('ptype', 'curves', 'var', 'vmin', 'vmax', 'var2', 'v2min', 'v2max', 'bins')}
        res, key = self.cached('p', '\n'.join(str(v) for v in spec.values()), env, lambda: self.plot_eval(spec, env))
        if res[0] == 'err':
            return {'series': [], 'err': res[1], 'key': key}
        return {'series': res[1], 'err': res[2], 'key': key}

    def plot_eval(self, sp_, env):
        ptype = sp_['ptype'] or PLOT_TYPES[0]
        ev = Evaluator(env, True)

        def num(s, default):
            s = str(s or '').strip()
            if not s:
                return default
            v = strip_units(to_numeric(ev.ev(parse_expr(s))))
            try:
                return float(v)
            except TypeError:
                raise CalcError("Borne non numérique : %s" % s)
        x0, x1 = num(sp_['vmin'], -10), num(sp_['vmax'], 10)
        if x1 <= x0 and ptype not in ('Nuage de points', 'Barres', 'Histogramme', 'Secteurs', 'Vecteurs'):
            raise CalcError("La borne maximale doit dépasser la borne minimale")
        vn = tokenize(sp_['var'] or 'x')[0].text
        x = sp.Symbol(vn)
        series, errs = [], []

        def fun(src, syms):
            f = funs(src, syms)
            if len(f) != 1:
                raise CalcError("Une expression simple est attendue (pas un vecteur)")
            return f[0]

        def funs(src, syms):
            ch = ev.child({s.name: s for s in syms})
            e = ch.ev(parse_expr(src))
            if isinstance(e, FuncDef):
                e = ch.apply(e, syms[:len(e.params)])
            return [lambdify_expr(to_numeric(c) if not c.has(sp.Piecewise) else c, syms) for c in (e if is_mat(e) else [e])]

        def vec(src):
            v = ev.ev(parse_expr(src))
            if isinstance(v, sp.Expr) and strip_units(v).is_number:       # une seule valeur : un seul point
                v = sp.Matrix([v])
            if not is_mat(v):
                raise CalcError("Vecteur attendu dans « %s »" % src)
            return vec_floats(to_numeric(v))
        for line in (sp_['curves'] or '').split('\n'):
            if not line.strip():
                continue
            # le séparateur | délimite expression, légende, couleur, style
            parts = [p.strip() for p in line.split('|')]
            parts += [''] * (4 - len(parts))
            src, label, color, style = parts[:4]
            item = {'label': label, 'color': color, 'style': style, 'auto': '-'}
            try:
                if ptype in ('Nuage de points', 'Barres', 'Secteurs', 'Paramétrique', 'Champ de vecteurs', 'Vecteurs'):
                    sub = split_top(src, ';')
                if ptype == 'Courbe y = f(x)':
                    if len(split_top(src, ';')) == 2:       # données mêlées à une courbe : X ; Y
                        a, b = split_top(src, ';')
                        item.update(x=vec(a), y=vec(b), auto='o')
                    else:
                        xs = np.linspace(x0, x1, 1200)
                        fs = funs(src, [x])
                        for q, f in enumerate(fs[:-1]):       # fonction vectorielle : une courbe par composante
                            series.append({**item, 'x': xs, 'y': break_jumps(f(xs)), 'src': '%s [%d]' % (src, q + 1),
                                           'label': '%s [%d]' % (label or src, q + 1), 'color': ''})
                        if len(fs) > 1:
                            item.update(label='%s [%d]' % (label or src, len(fs)), color='')
                        item.update(x=xs, y=break_jumps(fs[-1](xs)))
                elif ptype == 'Nuage de points':
                    if len(sub) == 1:
                        y = vec(sub[0])
                        item.update(x=np.arange(1, len(y) + 1), y=y)
                    else:
                        item.update(x=vec(sub[0]), y=vec(sub[1]))
                    item['auto'] = 'o'
                elif ptype == 'Paramétrique':
                    fs = [f for q in sub for f in funs(q, [x])]
                    if len(fs) not in (2, 3):
                        raise CalcError("Écrivez x(t) ; y(t) — ou x(t) ; y(t) ; z(t) pour une courbe 3D")
                    ts = np.linspace(x0, x1, 1500 if len(fs) == 2 else 3000)
                    item.update(zip('xyz', [f(ts) for f in fs]))
                elif ptype == 'Vecteurs':
                    vs = [vec(q) for q in sub]
                    if len(vs) == 1:
                        vs.insert(0, np.zeros(len(vs[0])))
                    if len(vs) != 2 or len(vs[0]) != len(vs[1]) or len(vs[1]) not in (2, 3):
                        raise CalcError("Écrivez « u » ou « origine ; u », avec 2 ou 3 composantes")
                    item.update(p=vs[0], v=vs[1])
                elif ptype == 'Polaire':
                    ts = np.linspace(x0, x1, 1500)
                    item.update(x=ts, y=fun(src, [x])(ts))
                elif ptype in ('Barres', 'Secteurs'):
                    if len(sub) == 2:
                        try:
                            xs = ['%g' % v for v in vec(sub[0])]
                        except Exception:
                            xs = [s.strip().strip('"') for s in re.split('[,;]', sub[0].strip('[] '))]
                        item.update(x=xs, y=vec(sub[1]))
                    else:
                        y = vec(sub[0])
                        item.update(x=[str(i + 1) for i in range(len(y))], y=y)
                    if len(item['x']) != len(item['y']):
                        raise CalcError("Il faut autant d'étiquettes que de valeurs")
                elif ptype == 'Histogramme':
                    item.update(y=vec(src))
                else:                                       # surface, contours, champ de vecteurs
                    yn = tokenize(sp_['var2'] or 'y')[0].text
                    y = sp.Symbol(yn)
                    y0, y1 = num(sp_['v2min'], x0), num(sp_['v2max'], x1)
                    if y1 <= y0:
                        raise CalcError("Bornes de la seconde variable non valides")
                    k = 19 if ptype == 'Champ de vecteurs' else (60 if ptype == 'Surface 3D' else 160)
                    X, Y = np.meshgrid(np.linspace(x0, x1, k), np.linspace(y0, y1, k))
                    if ptype == 'Champ de vecteurs':
                        if len(sub) != 2:
                            raise CalcError("Écrivez les deux composantes : u(x,y) ; v(x,y)")
                        item.update(X=X, Y=Y, U=fun(sub[0], [x, y])(X, Y), V=fun(sub[1], [x, y])(X, Y))
                    else:
                        item.update(X=X, Y=Y, Z=fun(src, [x, y])(X, Y))
                if 'y' in item and 'x' in item and len(item['x']) != len(item['y']):
                    raise CalcError("X et Y n'ont pas la même longueur")
                item['src'] = src
                if any(('z' in q or len(q.get('p', ())) == 3) != ('z' in item or len(item.get('p', ())) == 3) for q in series):
                    raise CalcError("Ne mélangez pas la 2D et la 3D dans un même graphique")
                series.append(item)
            except Exception as e:
                errs.append("%s : %s" % (src, error_text(e)))
        return ('ok', series, ' — '.join(errs) or None)


def split_top(s, sep):
    out, depth, cur, quoted = [], 0, '', False
    for c in s:
        if c == '"':
            quoted = not quoted
        if c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        if c == sep and depth == 0 and not quoted:
            out.append(cur)
            cur = ''
        else:
            cur += c
    return out + [cur]


def break_jumps(y):
    """Coupe la courbe aux asymptotes verticales (tan x, 1/x…)."""
    y = np.array(y, float)
    y[~np.isfinite(y)] = np.nan
    ok = y[np.isfinite(y)]
    if len(ok) < 10:
        return y
    lo, hi = np.percentile(ok, [5, 95])
    span = max(hi - lo, 1e-12)
    d = np.abs(np.diff(y))
    j = np.where((d > 10 * span) & (np.sign(y[:-1]) != np.sign(y[1:])))[0]
    y[j] = np.nan
    return y


PLOT_TYPES = ['Courbe y = f(x)', 'Nuage de points', 'Paramétrique', 'Polaire', 'Barres', 'Histogramme', 'Secteurs',
              'Surface 3D', 'Contours', 'Champ de vecteurs', 'Vecteurs']


# =============================================================================
#  2. DOCUMENT, MISE EN PAGE ET RENDU  (identique à l'écran, à l'impression, en PDF)
# =============================================================================
# Toutes les mesures sont en points typographiques (1 pt = 1/72 pouce).
# L'axe y descend ; les pages se suivent sans intervalle.
MM = 72 / 25.4
PAGE_FORMATS = {'A4': (210, 297), 'A3': (297, 420), 'A5': (148, 210), 'Letter': (215.9, 279.4), 'Legal': (215.9, 355.6)}
FILE_EXT = '.calcudoc'

DEFAULT_SETTINGS = {
    'title': '', 'author': '', 'format': 'A4', 'orient': 'Portrait', 'ml': 20, 'mr': 20, 'mt': 20, 'mb': 20,
    'header': '', 'footer': '{page} / {pages}', 'font': 'STIXGeneral', 'size': 11, 'mathfont': 'stix',
    'linesp': 1.25, 'numheads': True, 'digits': 5, 'nummode': 'Automatique', 'decsep': 'Virgule',
    'grid': False, 'snap': True, 'push': True, 'units': '', 'torque': 'J (énergie)'}

BUILTIN_FONTS = ['STIXGeneral', 'DejaVu Serif', 'DejaVu Sans', 'DejaVu Sans Mono']
MATH_FONTS = ['stix', 'cm', 'stixsans', 'dejavuserif', 'dejavusans']

# taille relative, gras, italique, alignement, espace avant, espace après, couleur, niveau de titre
STYLES = {
    'Corps': (1.0, 0, 0, None, 0, 4, None, 0),
    'Titre': (2.0, 1, 0, 'Centre', 4, 6, None, 0),
    'Auteur': (1.1, 0, 1, 'Centre', 0, 6, None, 0),
    'Titre 1': (1.5, 1, 0, 'Gauche', 6, 4, '#1f3f6e', 1),
    'Titre 2': (1.25, 1, 0, 'Gauche', 4, 3, '#1f3f6e', 2),
    'Titre 3': (1.08, 1, 1, 'Gauche', 3, 2, '#1f3f6e', 3),
    'Résumé': (0.92, 0, 1, 'Justifié', 0, 4, None, 0),
    'Citation': (1.0, 0, 1, 'Justifié', 0, 4, '#444444', 0),
    'Note': (0.85, 0, 0, None, 0, 2, '#444444', 0),
    'Code': (0.88, 0, 0, 'Gauche', 0, 0, None, 0)}
ALIGNS = ['Gauche', 'Centre', 'Droite', 'Justifié']
PALETTE = ['#2a6fbb', '#d1495b', '#2e8b57', '#e08e0b', '#7a5cc0', '#2b9eb3', '#8c564b', '#555555']
COLOR_FR = {'rouge': '#c62828', 'bleu': '#2a6fbb', 'vert': '#2e8b57', 'noir': '#000000', 'orange': '#e08e0b',
            'violet': '#7a5cc0', 'gris': '#777777', 'jaune': '#e6b800', 'rose': '#d6609a', 'cyan': '#2b9eb3',
            'marron': '#8c564b', 'blanc': '#ffffff'}
KIND_NAMES = {'text': 'Texte', 'math': 'Calcul', 'plot': 'Graphique', 'table': 'Tableau', 'image': 'Image',
              'shape': 'Forme', 'toc': 'Table des matières', 'biblio': 'Bibliographie'}


def color(c, default='#000000'):
    c = str(c or '').strip().lower()
    c = COLOR_FR.get(c, c)
    return c if c and matplotlib.colors.is_color_like(c) else default


# --------------------------------------------------------------- Polices -----
_fonts, _adv, _math = {}, {}, {}
_mparser = MathTextParser('path')
FALLBACK = 'DejaVu Sans'


def font_obj(family, bold, italic):
    k = (family, bool(bold), bool(italic))
    if k not in _fonts:
        p = mfm.FontProperties(family=[family, FALLBACK], weight='bold' if bold else 'normal',
                               style='italic' if italic else 'normal')
        f = mfm.get_font(mfm.findfont(p))
        _fonts[k] = f
    return _fonts[k]


def text_width(s, family, size, bold=False, italic=False):
    w, k = 0.0, (family, bool(bold), bool(italic))
    for ch in s:
        kk = (k, ch)
        if kk not in _adv:
            f = font_obj(*k)
            if f.get_char_index(ord(ch)) == 0:
                f = font_obj(FALLBACK, bold, italic)
            f.set_size(100, 72)
            _adv[kk] = f.load_char(ord(ch), flags=NO_HINTING).linearHoriAdvance / 65536 / 100
        w += _adv[kk]
    return w * size


def math_metrics(tex, size, fam):
    """(largeur, hauteur au-dessus, profondeur) ou None si la formule n'est pas représentable."""
    k = (tex, round(size, 2), fam)
    if k not in _math:
        if len(_math) > 20000:
            _math.clear()
        try:
            r = _mparser.parse('$%s$' % tex, 720, mfm.FontProperties(size=size, math_fontfamily=fam))
            _math[k] = (r[0] / 10, (r[1] - r[2]) / 10, r[2] / 10)
        except Exception:
            _math[k] = None
    return _math[k]


# ----------------------------------------------------------- Texte enrichi ---
INLINE_RE = re.compile(
    '(?P<tex>\ue000(?P<tex1>[^\ue001]*)\ue001)'
    r'|(?P<math>\$(?P<math1>[^$\n]+)\$)'
    r'|(?P<code>`(?P<code1>[^`\n]+)`)'
    r'|(?P<bold>\*\*(?P<bold1>.+?)\*\*)'
    r'|(?P<under>__(?P<under1>.+?)__)'
    r'|(?P<strike>~~(?P<strike1>.+?)~~)'
    r'|(?P<ital>\*(?P<ital1>[^*\s][^*]*?)\*)'
    r'|(?P<sup>\^\{(?P<sup1>[^}]*)\})'
    r'|(?P<sub>_\{(?P<sub1>[^}]*)\})'
    r'|(?P<ref>\{(?:ref|cite):(?P<ref1>[^}]*)\})'
    r'|(?P<col>\[\[(?P<col0>[#\w]+)\|(?P<col1>.*?)\]\])')

TS = collections.namedtuple('TS', 'family size bold italic color under strike rise')


def parse_inline(text, ts, st, refs):
    """Texte balisé -> liste de morceaux ('text'|'math', contenu, style)."""
    out, i = [], 0
    while True:
        m = INLINE_RE.search(text, i)
        if not m:
            break
        if m.start() > i:
            out.append(('text', text[i:m.start()], ts))
        i = m.end()
        k = m.lastgroup if m.lastgroup in ('tex', 'math') else next(g for g in (
            'tex', 'math', 'code', 'bold', 'under', 'strike', 'ital', 'sup', 'sub', 'ref', 'col') if m.group(g))
        if k == 'tex':
            out.append(('math', m.group('tex1'), ts))
        elif k == 'math':
            src = m.group('math1').strip()
            if '\\' in src or '{' in src:
                tex = src
            else:
                try:
                    s = parse_statement(src)
                    t = TeX(st)
                    tex = ''
                    if s.name:
                        tex = (t.call(s.name, [('name', p) for p in s.params]) if s.params else name_tex(s.name)) + ' := '
                    tex += t.go(s.expr) + ('=' if s.show == '=' else '')
                except Exception:
                    tex = src
            out.append(('math', tex, ts))
        elif k == 'code':
            out.append(('text', m.group('code1'), ts._replace(family='DejaVu Sans Mono', size=ts.size * 0.88)))
        elif k == 'ref':
            key = m.group('ref1').strip()
            tag = 'cite:' if m.group('ref').startswith('{cite') else ''
            out.append(('text', refs.get(tag + key, '[?%s]' % key if tag else '??'), ts))
        else:
            new = {'bold': dict(bold=True), 'ital': dict(italic=not ts.italic), 'under': dict(under=True),
                   'strike': dict(strike=True), 'sup': dict(size=ts.size * 0.7, rise=ts.rise + ts.size * 0.36),
                   'sub': dict(size=ts.size * 0.7, rise=ts.rise - ts.size * 0.14),
                   'col': dict(color=color(m.group('col0') if m.group('col') else ''))}[k]
            out.extend(parse_inline(m.group(k + '1'), ts._replace(**new), st, refs))
    if i < len(text):
        out.append(('text', text[i:], ts))
    return out


def measure(piece, st):
    kind, s, ts = piece
    if kind == 'math':
        mm = math_metrics(s, ts.size, st['mathfont'])
        if mm:
            return mm
        return measure(('text', s, ts), st)
    return text_width(s, ts.family, ts.size, ts.bold, ts.italic), ts.size * 0.78 + ts.rise, ts.size * 0.24 - ts.rise


def wrap_text(text, width, ts, align, st, refs, linesp, first_prefix=None, indent=0):
    """Met en lignes un paragraphe ; renvoie une liste de rangées {'h', 'ops'}."""
    words, cur = [], []
    for kind, s, sty in parse_inline(text, ts, st, refs):
        if kind == 'math':
            cur.append((kind, s, sty))
            continue
        for k, part in enumerate(re.split(r'[ \t]+', s)):
            if k:
                words.append(cur)
                cur = []
            if part:
                cur.append(('text', part, sty))
    words.append(cur)
    words = [w for w in words if w] or [[]]
    avail = max(20, width - indent)
    space = text_width(' ', ts.family, ts.size, ts.bold, ts.italic)
    lines, line, lw = [], [], 0
    for w in words:
        ms = [measure(p, st) for p in w]
        ww = sum(m[0] for m in ms)
        if ww > avail and len(w) == 1 and w[0][0] == 'text':          # mot plus large que la ligne
            s = w[0][1]
            if line:
                lines.append((line, lw))
                line, lw = [], 0
            while len(s) > 1 and text_width(s, ts.family, w[0][2].size, w[0][2].bold, w[0][2].italic) > avail:
                n = len(s) - 1
                while n > 1 and text_width(s[:n], ts.family, w[0][2].size, w[0][2].bold, w[0][2].italic) > avail:
                    n -= max(1, n // 12)
                p = ('text', s[:n], w[0][2])
                m = measure(p, st)
                lines.append(([([p], [m], m[0])], m[0]))
                s = s[n:]
            w = [('text', s, w[0][2])]
            ms = [measure(w[0], st)]
            ww = ms[0][0]
        if line and lw + space + ww > avail + 0.01:
            lines.append((line, lw))
            line, lw = [], 0
        lw += (space if line else 0) + ww
        line.append((w, ms, ww))
    lines.append((line, lw))
    rows = []
    for li, (line, lw) in enumerate(lines):
        asc = max([m[1] for _, ms, _ in line for m in ms] + [ts.size * 0.78])
        desc = max([m[2] for _, ms, _ in line for m in ms] + [ts.size * 0.24])
        extra = ts.size * (linesp - 1.02)
        base = asc + extra / 2
        gap = space
        x = indent
        if align == 'Centre':
            x += (avail - lw) / 2
        elif align == 'Droite':
            x += avail - lw
        elif align == 'Justifié' and li < len(lines) - 1 and len(line) > 1:
            gap = space + (avail - lw) / (len(line) - 1)
        ops = []
        if li == 0 and first_prefix:
            ops.append(('text', max(0, indent - first_prefix[1]), base, first_prefix[0], ts.size, ts.color, ts.bold,
                        ts.italic, ts.family))
        run = None                                   # fusion des mots consécutifs de même style
        for wi, (w, ms, _) in enumerate(line):
            if wi:
                x += gap
            for pi, (p, m) in enumerate(zip(w, ms)):
                kind, s, sty = p
                if kind == 'math' and math_metrics(s, sty.size, st['mathfont']):
                    ops.append(('math', x, base - sty.rise, s, sty.size, sty.color))
                    run = None
                else:
                    if run and run[0] == sty and gap == space and pi == 0:
                        run[1] += ' ' + s
                        o = ops[run[2]]
                        ops[run[2]] = o[:3] + (run[1],) + o[4:]
                    else:
                        run = [sty, s, len(ops)]
                        ops.append(('text', x, base - sty.rise, s, sty.size, sty.color, sty.bold, sty.italic, sty.family))
                    x0 = x - (gap if wi and pi == 0 and line[wi - 1][0][-1][2].under else 0)
                    if sty.under:
                        ops.append(('line', x0, base + sty.size * .14, x + m[0], base + sty.size * .14, .6, sty.color, '-'))
                    if sty.strike:
                        ops.append(('line', x, base - sty.size * .25, x + m[0], base - sty.size * .25, .6, sty.color, '-'))
                x += m[0]
        rows.append({'h': asc + desc + extra, 'ops': ops, 'w': indent + lw})
    return rows


def shift(ops, dx, dy):
    out = []
    for o in ops:
        if o[0] == 'line':
            out.append((o[0], o[1] + dx, o[2] + dy, o[3] + dx, o[4] + dy) + tuple(o[5:]))
        else:
            out.append((o[0], o[1] + dx, o[2] + dy) + tuple(o[3:]))
    return out


# ------------------------------------------------- Mise en page des calculs --
def display_tex(t):
    """Agrandit les fractions principales et resserre le signe « := »."""
    out, depth, i = '', 0, 0
    while i < len(t):
        if t.startswith(r'\frac', i) and depth == 0:
            out += r'\dfrac'
            i += 5
            continue
        depth += {'{': 1, '}': -1}.get(t[i], 0)
        out += t[i]
        i += 1
    return out.replace(' := ', r'\ :\!\!= ')


def layout_boxes(boxes, size, col, st):
    """Place une suite de boîtes mathématiques ; (largeur, haut, bas, tracés) relatifs à la ligne de base."""
    x, asc, desc, ops = 0.0, size * 0.5, size * 0.1, []
    axis = size * 0.25
    for b in boxes:
        if b[0] == 'tex':
            b = ('tex', display_tex(b[1]))
            m = math_metrics(b[1], size, st['mathfont'])
            if m is None:
                s = re.sub(r'\\[a-zA-Z]+|[{}\\]', ' ', b[1])
                w, a, d = text_width(s, FALLBACK, size * .9), size * .8, size * .25
                ops.append(('text', x, 0, s, size * .9, col, 0, 0, FALLBACK))
            else:
                w, a, d = m
                ops.append(('math', x, 0, b[1], size, col))
            pad = size * 0.12
        elif b[0] == 'raw':
            w, a, d = text_width(b[1], 'DejaVu Sans Mono', size * .85), size * .8, size * .25
            ops.append(('text', x, 0, b[1], size * .85, col, 0, 0, 'DejaVu Sans Mono'))
            pad = 0
        elif b[0] == 'sup':
            m = math_metrics(b[1], size * .7, st['mathfont']) or (0, 0, 0)
            up = max(asc - m[1] * .6, size * .45)
            ops.append(('math', x - size * .05, -up, b[1], size * .7, col))
            w, a, d, pad = m[0], up + m[1], 0, size * .1
        else:
            if b[0] == 'par':
                iw, ia, id_, iops = layout_boxes(b[1], size, col, st)
                delim = '()'
            else:
                cells = [[layout_boxes(c, size, col, st) for c in r] for r in b[1]]
                nc = max(len(r) for r in cells)
                cw = [max([r[j][0] for r in cells if j < len(r)] or [0]) for j in range(nc)]
                gapx, gapy = size * .9, size * .35
                hs = [(max(c[1] for c in r), max(c[2] for c in r)) for r in cells]
                H = sum(a_ + d_ for a_, d_ in hs) + gapy * (len(hs) - 1)
                iw = sum(cw) + gapx * (nc - 1)
                top = -axis - H / 2
                iops, y = [], top
                for r, (a_, d_) in zip(cells, hs):
                    xx = 0
                    for j, c in enumerate(r):
                        dx = 0 if b[2] == '{' else (cw[j] - c[0]) / 2
                        iops += shift(c[3], xx + dx, y + a_)
                        xx += cw[j] + gapx
                    y += a_ + d_ + gapy
                ia, id_ = -top, H + top
                delim = b[2]
            ia, id_ = ia + size * .15, id_ + size * .15
            dw = size * (.32 if delim in ('()', '{') else .25)
            lw = size * .06
            t, bt = -ia, id_
            x0 = x + dw * .3
            if delim == '[]':
                for xa, xb in ((x0, x0 + dw * .7), (x + dw * 2 + iw + size * .1, x + dw * 1.3 + iw + size * .1)):
                    ops += [('line', xa, t, xa, bt, lw, col, '-'), ('line', xa, t, xb, t, lw, col, '-'),
                            ('line', xa, bt, xb, bt, lw, col, '-')]
            elif delim == '()':
                ops += [('curve', x0, t, dw * .6, bt - t, '(', lw * 1.2, col),
                        ('curve', x + dw * 1.2 + iw + size * .1, t, dw * .6, bt - t, ')', lw * 1.2, col)]
            else:
                ops.append(('curve', x0, t, dw * .7, bt - t, '{', lw * 1.2, col))
            ops += shift(iops, x + dw + size * .05 + (size * .08 if delim == '[]' else 0), 0)
            w = iw + dw + size * .1 + (dw if delim != '{' else 0) + (size * .05)
            a, d, pad = ia, id_, size * .12
        x += w + pad
        asc, desc = max(asc, a), max(desc, d)
    return x, asc, desc, ops


# ------------------------------------------------------------- Document ------
def new_region(kind, x, y, **kw):
    base = {'id': uuid.uuid4().hex[:10], 'kind': kind, 'x': float(x), 'y': float(y), 'w': 0.0}
    base.update({
        'text': {'text': '', 'style': 'Corps', 'align': '(style)', 'font': '', 'size': 0, 'color': ''},
        'math': {'src': '', 'size': 0, 'color': '', 'align': 'Gauche', 'numbered': False, 'label': '', 'hide': False},
        'plot': {'ptype': PLOT_TYPES[0], 'curves': 'sin(x) | sin(x)', 'var': 'x', 'vmin': '-10', 'vmax': '10',
                 'var2': 'y', 'v2min': '-5', 'v2max': '5', 'title': '', 'xlabel': '', 'ylabel': '', 'grid': True,
                 'legend': 'Automatique', 'logx': False, 'logy': False, 'ymin': '', 'ymax': '', 'bins': '10',
                 'equal': False, 'fill': False, 'lcolor': '', 'lstyle': 'Automatique', 'marker': 'Automatique', 'lwidth': 1.4, 'msize': 4,
                 'caption': '', 'label': '', 'w': 320.0, 'h': 220.0},
        'table': {'cells': [['', '', ''], ['', '', ''], ['', '', '']], 'header': True, 'name': '', 'caption': '',
                  'label': '', 'tstyle': 'Quadrillage', 'headcolor': '#dfe8f4', 'align': 'Centre', 'size': 0,
                  'colw': '', 'showrefs': False, 'w': 300.0},
        'image': {'asset': '', 'w': 200.0, 'h': 150.0, 'caption': '', 'label': ''},
        'shape': {'shape': 'Ligne', 'w': 200.0, 'h': 0.0, 'color': '#333333', 'lw': 1.0, 'fill': '', 'dash': 'Continu'},
        'toc': {'title': 'Table des matières', 'depth': 3},
        'biblio': {'title': 'Références', 'text': ''}}[kind])
    base.update({'bg': '', 'border': '', 'pad': 0})
    base.update(kw)
    return base


class Document:
    def __init__(self):
        self.st = dict(DEFAULT_SETTINGS)
        self.regions = []
        self.assets = {}
        self.results = {}
        self.lay = {}
        self.refs = {}
        self.heads = []
        self._cache = {}
        self._imgs = {}

    # ---- fichier
    def to_json(self):
        used = {r.get('asset') for r in self.regions}
        return json.dumps({'app': 'CalcuDoc', 'version': 1, 'settings': self.st, 'regions': self.regions,
                           'assets': {k: base64.b64encode(v).decode() for k, v in self.assets.items() if k in used}},
                          ensure_ascii=False, indent=1)

    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        if not isinstance(d, dict) or d.get('app') != 'CalcuDoc':
            raise ValueError("Ce fichier n'est pas un document CalcuDoc.")
        doc = cls()
        doc.st.update({k: v for k, v in d.get('settings', {}).items() if k in DEFAULT_SETTINGS})
        for r in d.get('regions', []):
            if r.get('kind') in KIND_NAMES:
                doc.regions.append(new_region(r['kind'], r.get('x', 0), r.get('y', 0),
                                              **{k: v for k, v in r.items() if k not in ('kind', 'x', 'y')}))
        doc.assets = {k: base64.b64decode(v) for k, v in d.get('assets', {}).items()}
        return doc

    # ---- géométrie
    def page_size(self):
        w, h = PAGE_FORMATS.get(self.st['format'], (210, 297))
        if self.st['orient'] == 'Paysage':
            w, h = h, w
        return w * MM, h * MM

    def margins(self):
        return tuple(float(self.st[k]) * MM for k in ('ml', 'mt', 'mr', 'mb'))

    def ordered(self):
        return sorted(self.regions, key=lambda r: (round(r['y'] / 4), r['x']))

    def page_count(self):
        H = self.page_size()[1]
        b = max([l['y'] + l['h'] for l in self.lay.values()] + [1])
        return max(1, int(math.ceil((b - 1) / H)))

    def get(self, rid):
        return next((r for r in self.regions if r['id'] == rid), None)

    def add_asset(self, data):
        k = hashlib.md5(data).hexdigest()
        self.assets[k] = data
        return k

    def image_array(self, asset):
        if asset not in self._imgs:
            try:
                im = Image.open(io.BytesIO(self.assets[asset]))
                self._imgs[asset] = np.asarray(im.convert('RGBA'))
            except Exception:
                self._imgs[asset] = None
        return self._imgs[asset]

    # ---- numérotation et références croisées
    def collect(self):
        refs, heads, cnt = {}, [], {'plot': 0, 'image': 0, 'table': 0, 'eq': 0}
        nums = [0, 0, 0]
        self.numbers = {}
        for r in self.ordered():
            k = r['kind']
            if k in ('plot', 'image') and (r.get('caption') or r.get('label')):
                cnt['plot'] += 1
                self.numbers[r['id']] = cnt['plot']
            elif k == 'table' and (r.get('caption') or r.get('label')):
                cnt['table'] += 1
                self.numbers[r['id']] = cnt['table']
            elif k == 'math' and r.get('numbered'):
                cnt['eq'] += 1
                self.numbers[r['id']] = cnt['eq']
            elif k == 'text':
                self.numbers[r['id']] = []
                lvl0 = STYLES.get(r['style'], STYLES['Corps'])[7]
                for i, ln in enumerate(r['text'].split('\n')):
                    m = re.match(r'(#{1,3})\s+(.*)', ln)
                    lvl = len(m.group(1)) if m else (lvl0 if ln.strip() else 0)
                    if lvl:
                        t = (m.group(2) if m else ln).strip()
                        nums[lvl - 1] += 1
                        for q in range(lvl, 3):
                            nums[q] = 0
                        n = '.'.join(str(max(q, 0)) for q in nums[:lvl]) if self.st['numheads'] else ''
                        if t.endswith('{-}'):
                            t, n = t[:-3].strip(), ''
                            nums[lvl - 1] -= 1
                        self.numbers[r['id']].append((i, n))
                        heads.append({'id': r['id'], 'line': i, 'level': lvl, 'num': n, 'text': t})
            elif k == 'biblio':
                for i, ln in enumerate([x for x in r['text'].split('\n') if x.strip()]):
                    if '|' in ln:
                        refs['cite:' + ln.split('|')[0].strip()] = '[%d]' % (i + 1)
            if r.get('label') and isinstance(self.numbers.get(r['id']), int):
                n = str(self.numbers[r['id']])
                refs[r['label'].strip()] = '(%s)' % n if k == 'math' else n
        self.refs, self.heads = refs, heads

    # ---- rangées d'un bloc
    def ts(self, r=None, scale=1.0, **kw):
        r = r or {}
        d = dict(family=r.get('font') or self.st['font'], size=float(r.get('size') or self.st['size']) * scale,
                 bold=False, italic=False, color=color(r.get('color')), under=False, strike=False, rise=0)
        d.update(kw)
        return TS(**d)

    def rows(self, r):
        res = self.results.get(r['id'], {})
        k = r['kind']
        W = self.page_size()[0]
        ml, _, mr, _ = self.margins()
        pad = float(r.get('pad') or 0)
        full = max(40.0, W - mr - r['x']) if r['x'] < W - mr - 40 else 200.0
        width = float(r.get('w') or 0) or full
        width -= 2 * pad
        st, rows = self.st, []
        if k == 'text':
            sc, b, i, al, before, after, col, lvl0 = STYLES.get(r['style'], STYLES['Corps'])
            nums = dict(self.numbers.get(r['id'], []))
            txt = res.get('text', r['text'])
            for li, ln in enumerate((txt or ' ').split('\n')):
                s2, lvl, align = (sc, b, i, al, before, after, col), lvl0, al
                m = re.match(r'(#{1,3})\s+(.*)', ln)
                if m:
                    lvl, ln = len(m.group(1)), m.group(2)
                    s2 = STYLES['Titre %d' % lvl][:7]
                align = s2[3] if r['align'] == '(style)' else r['align']
                ts = self.ts(r, s2[0], bold=bool(s2[1]), italic=bool(s2[2]))
                if not r.get('color') and s2[6]:
                    ts = ts._replace(color=s2[6])
                pre, indent = None, 0
                if r['style'] == 'Code':
                    ts = ts._replace(family='DejaVu Sans Mono')
                    rows.append({'h': ts.size * 1.35, 'w': text_width(ln, ts.family, ts.size),
                                 'ops': [('text', 0, ts.size, ln, ts.size, ts.color, 0, 0, ts.family)]})
                    continue
                if r['style'] in ('Résumé', 'Citation'):
                    indent = ts.size * 2
                if lvl and li in nums:
                    ln = re.sub(r'\s*\{-\}\s*$', '', ln)
                    ln = (nums[li] + '\u2002' if nums[li] else '') + ln
                m = re.match(r'(\s*)([-•]|\d+[.)])\s+(.*)', ln) if not lvl else None
                if m:
                    mark = '•' if m.group(2) in '-•' else m.group(2)
                    step = max(ts.size * 1.1, text_width(mark + ' ', ts.family, ts.size))
                    indent += ts.size * .6 + len(m.group(1)) * ts.size * .6 + step
                    pre, ln = (mark, step), m.group(3)
                w_ = width - (ts.size * 2 if r['style'] in ('Résumé', 'Citation') else 0)
                if not ln.strip():
                    rows.append({'h': ts.size * .7, 'ops': [], 'w': 0})
                    continue
                pr = wrap_text(ln, w_, ts, align or 'Justifié', st, self.refs, float(st['linesp']), pre, indent)
                if s2[4] and rows:
                    pr[0] = {**pr[0], 'h': pr[0]['h'] + s2[4], 'ops': shift(pr[0]['ops'], 0, s2[4])}
                pr[-1]['h'] += s2[5] if not m else s2[5] * .3
                if lvl:
                    pr[0]['head'] = li
                rows += pr
            return width, rows
        if k == 'math':
            size = float(r.get('size') or 0) or float(st['size']) * 1.08
            col = color(r.get('color'))
            num = '(%d)' % self.numbers[r['id']] if r.get('numbered') and r['id'] in self.numbers else ''
            placed, natural = [], 0
            lines = res.get('lines')
            if lines is None:
                lines = [{'boxes': [('raw', s)], 'err': None} for s in (r['src'] or ' ').split('\n')]
            limit = (float(r.get('w') or 0) or full) - 2 * pad - (30 if num else 0)
            for ln in lines:
                w, a, d, ops = layout_boxes(ln['boxes'], size, col, st)
                sc = 1.0
                while w * 1.0 > limit and sc > .5:                    # formule trop large : réduction progressive
                    sc *= max(.5, min(.97, limit / w))
                    w, a, d, ops = layout_boxes(ln['boxes'], size * max(sc, .5), col, st)
                placed.append((w, a, d, ops, ln['err']))
                natural = max(natural, w)
            fixed = r.get('w') or r.get('align', 'Gauche') != 'Gauche' or num
            if not fixed:
                width = max(natural, 12)
            for i, (w, a, d, ops, err) in enumerate(placed):
                off = {'Centre': (width - w) / 2, 'Droite': width - w}.get(r.get('align'), 0)
                ops = shift(ops, off, a + 3)
                if num and i == len(placed) - 1:
                    ops.append(('text', width - text_width(num, st['font'], size), a + 3, num, size, col, 0, 0, st['font']))
                h = a + d + 8
                if err:
                    ts = self.ts(None, .8, color='#c62828', family='DejaVu Sans')
                    er = wrap_text('⚠ ' + err.replace('*', '∗').replace('$', '').replace('_', '\u2009_'), max(width, 220), ts,
                                   'Gauche', st, {}, 1.15)
                    for e in er:
                        ops += shift(e['ops'], 0, h - 2)
                        h += e['h']
                    width = max(width, max(e['w'] for e in er) if not fixed else width)
                rows.append({'h': h, 'ops': ops, 'w': w})
            return width, rows or [{'h': size * 1.4, 'ops': [], 'w': 12}]
        if k in ('plot', 'image', 'shape'):
            h = float(r['h'])
            if k == 'plot':
                ops = [('plot', 0, 0, width, h, r['id'])]
                if res.get('err'):
                    ts = self.ts(None, .75, color='#c62828', family='DejaVu Sans')
                    y = h
                    for e in wrap_text('⚠ ' + res['err'].replace('*', '∗').replace('$', ''), width, ts, 'Gauche', st, {}, 1.1):
                        ops += shift(e['ops'], 0, y)
                        y += e['h']
                    h = y
            elif k == 'image':
                ops = [('image', 0, 0, width, h, r['asset'])]
            else:
                col, lw = color(r['color']), float(r['lw'])
                dash = {'Continu': '-', 'Tirets': '--', 'Pointillés': ':'}.get(r['dash'], '-')
                fill = color(r['fill'], None)
                if r['shape'] in ('Ligne', 'Flèche'):
                    y0 = 3.0 if h >= 0 else 3.0 - h
                    ops = [('line' if r['shape'] == 'Ligne' else 'arrow', 0, y0, width, y0 + h, lw, col, dash)]
                    if r['shape'] == 'Flèche':
                        ops = [('arrow', 0, y0, width, h, lw, col, dash)]
                    h = abs(h) + 6
                else:
                    ops = [('ellipse' if r['shape'] == 'Ellipse' else 'rect', 0, 0, width, h, fill, col, lw, dash)]
            cap = self.caption(r, width)
            if cap:
                h += 4
                for c in cap:
                    ops = ops + shift(c['ops'], 0, h)
                    h += c['h']
            return width, [{'h': h, 'ops': ops, 'w': width}]
        if k == 'table':
            return width, self.table_rows(r, res, width)
        if k == 'toc':
            ts = self.ts(None, 1.0)
            if r['title']:
                rows += wrap_text(r['title'], width, ts._replace(size=ts.size * 1.35, bold=True, color='#1f3f6e'), 'Gauche',
                                  st, {}, 1.4)
            for h in self.heads:
                if h['level'] > int(r.get('depth') or 3):
                    continue
                ind = (h['level'] - 1) * 14
                pg = str(h.get('page', '?'))
                t2 = ts._replace(bold=h['level'] == 1)
                pw = text_width(pg, ts.family, ts.size, t2.bold)
                rr = wrap_text((h['num'] + '\u2002' if h['num'] else '') + h['text'], width - 30, t2, 'Gauche', st, self.refs, 1.25,
                               None, ind)
                last = rr[-1]
                x = last['w'] + 6
                dot = text_width('.', ts.family, ts.size) * 1.8
                y = next((o[2] for o in last['ops']), ts.size)
                n = int((width - pw - 6 - x) / dot)
                for q in range(max(0, n)):
                    last['ops'].append(('text', width - pw - 6 - (q + 1) * dot, y, '.', ts.size, '#777777', 0, 0, ts.family))
                last['ops'].append(('text', width - pw, y, pg, ts.size, ts.color, t2.bold, 0, ts.family))
                rows += rr
            return width, rows or [{'h': 20, 'ops': [], 'w': width}]
        if k == 'biblio':
            ts = self.ts(None, 1.0)
            if r['title']:
                rows += wrap_text(r['title'], width, ts._replace(size=ts.size * 1.35, bold=True, color='#1f3f6e'), 'Gauche',
                                  st, {}, 1.4)
            t2 = ts._replace(size=ts.size * .93)
            for i, ln in enumerate([x for x in r['text'].split('\n') if x.strip()]):
                rows += wrap_text(ln.split('|', 1)[-1].strip(), width, t2, 'Justifié', st, self.refs, 1.2,
                                  ('[%d]' % (i + 1), ts.size * 2.2), ts.size * 2.2)
                rows[-1]['h'] += 3
            return width, rows or [{'h': 20, 'ops': [], 'w': width}]

    def caption(self, r, width):
        if not (r.get('caption') or r.get('label')) or r['id'] not in self.numbers:
            return []
        word = 'Tableau' if r['kind'] == 'table' else 'Figure'
        t = '**%s %d**' % (word, self.numbers[r['id']]) + (' — ' + r['caption'] if r.get('caption') else '')
        return wrap_text(t, width, self.ts(None, .9), 'Centre', self.st, self.refs, 1.15)

    def table_rows(self, r, res, width):
        st = self.st
        cells = res.get('cells') or r['cells']
        nc = max(len(x) for x in cells)
        ts = self.ts({'size': r.get('size')}, .95 if not r.get('size') else 1)
        px, py = 5, 3
        letters = bool(r.get('showrefs'))
        x0 = 16 if letters else 0
        avail = width - x0
        try:
            cw = [float(x.replace(',', '.')) for x in re.split(r'[;\s]+', str(r.get('colw') or '').strip()) if x]
        except ValueError:
            cw = []
        if len(cw) != nc or min(cw) <= 0:
            cw = []
            for j in range(nc):
                m = 24
                for row in cells:
                    if j < len(row) and row[j]:
                        ws = [sum(measure(p, st)[0] for p in parse_inline(q, ts._replace(bold=True), st, self.refs))
                              for q in row[j].split('\n')]
                        m = max(m, max(ws) + 2 * px)
                cw.append(min(m, avail * .7))
        s = sum(cw)
        cw = [c * avail / s for c in cw]
        rows = []
        cap = self.caption(r, width)
        if cap:
            cap[-1]['h'] += 3
            rows += cap
        style = r.get('tstyle', 'Quadrillage')
        line = '#555555'
        if letters:
            ops, x = [], x0
            for j in range(nc):
                c = col_name(j)
                ops.append(('text', x + cw[j] / 2 - text_width(c, FALLBACK, 7) / 2, 8, c, 7, '#888888', 0, 0, FALLBACK))
                x += cw[j]
            rows.append({'h': 11, 'ops': ops, 'w': width})
        n = len(cells)
        for i, row in enumerate(cells):
            head = i == 0 and r.get('header', True)
            laid, H = [], 0
            for j in range(nc):
                txt = row[j] if j < len(row) else ''
                err = txt.startswith('⚠')
                t2 = ts._replace(bold=head, color='#c62828' if err else ts.color, size=ts.size * (.8 if err else 1))
                rr = []
                for q in txt.split('\n'):
                    rr += wrap_text(q, cw[j] - 2 * px, t2, 'Gauche' if r['align'] == 'Justifié' else r['align'], st, self.refs, 1.1)
                laid.append(rr)
                H = max(H, sum(q['h'] for q in rr))
            H += 2 * py
            ops, x = [], x0
            if head and r.get('headcolor'):
                ops.append(('rect', x0, 0, avail, H, color(r['headcolor'], None), None, 0, '-'))
            elif style == 'Lignes alternées' and (i - bool(r.get('header'))) % 2:
                ops.append(('rect', x0, 0, avail, H, '#f3f5f8', None, 0, '-'))
            for j, rr in enumerate(laid):
                y = (H - sum(q['h'] for q in rr)) / 2
                for q in rr:
                    ops += shift(q['ops'], x + px, y)
                    y += q['h']
                if style == 'Quadrillage':
                    ops.append(('line', x, 0, x, H, .5, line, '-'))
                x += cw[j]
            if letters:
                ops.append(('text', 2, H / 2 + 3, str(i + 1), 7, '#888888', 0, 0, FALLBACK))
            if style == 'Quadrillage':
                ops += [('line', x, 0, x, H, .5, line, '-'), ('line', x0, 0, x, 0, .5, line, '-'),
                        ('line', x0, H, x, H, .5, line, '-')]
            elif style != 'Sans bordure':                             # style « article » : filets horizontaux
                if i == 0:
                    ops.append(('line', x0, 0, x, 0, 1.1, line, '-'))
                if head:
                    ops.append(('line', x0, H, x, H, .6, line, '-'))
                if i == n - 1:
                    ops.append(('line', x0, H, x, H, 1.1, line, '-'))
            rows.append({'h': H, 'ops': ops, 'w': width, 'head_row': head})
        if res.get('err'):
            rows += wrap_text('⚠ ' + res['err'], width, self.ts(None, .8, color='#c62828'), 'Gauche', st, {}, 1.1)
        return rows

    # ---- mise en page globale
    def layout(self, only=None):
        """Calcule la position de chaque bloc et la coupure entre les pages."""
        apply_units(self.st.get('units', ''))
        self.collect()
        W, H = self.page_size()
        ml, mt, mr, mb = self.margins()
        stk = json.dumps(self.st, sort_keys=True)
        refk = repr(sorted(self.refs.items()))
        lay, headpos = {}, {}
        order = sorted(self.regions, key=lambda r: r['kind'] == 'toc')
        for r in order:
            if r['kind'] == 'toc':
                for h in self.heads:
                    h['page'] = int(headpos.get((h['id'], h['line']), 0) // H) + 1
            res = self.results.get(r['id'], {})
            auto = not r.get('w')
            key = hashlib.md5(repr((
                {k: v for k, v in r.items() if k != 'y' and (k != 'x' or auto)}, res.get('key'), stk,
                self.numbers.get(r['id']), refk if r['kind'] in ('text', 'table', 'biblio', 'toc', 'plot', 'image') else '',
                self.heads if r['kind'] == 'toc' else '')).encode()).hexdigest()
            if key not in self._cache:
                if len(self._cache) > 3000:
                    self._cache.clear()
                self._cache[key] = self.rows(r)
            w, rows = self._cache[key]
            pad = float(r.get('pad') or 0)
            y = max(0.0, r['y']) + pad
            limit = mb if (r['y'] % H) < H - mb - 2 else 0
            ops, first = [], None
            for i, row in enumerate(rows):
                p = y // H
                need = row['h'] + (rows[i + 1]['h'] if 'head' in row and i + 1 < len(rows) else 0)
                if y + need > (p + 1) * H - limit + .5 and row['h'] <= H - mt - mb and y - p * H > mt + 1:
                    y = (p + 1) * H + mt
                    # répétition de l'en-tête d'un tableau coupé
                    hr = next((q for q in rows if q.get('head_row')), None)
                    if hr and i and hr is not row and any(q is hr for q in rows[:i]):
                        ops += shift(hr['ops'], pad, y - r['y'])
                        y += hr['h']
                if first is None:
                    first = y - pad
                    if first > r['y'] + .01:
                        r['y'] = first
                if 'head' in row:
                    headpos[r['id'], row['head']] = y
                ops += shift(row['ops'], pad, y - r['y'])
                y += row['h']
            h = y + pad - r['y']
            tw = w + 2 * pad
            deco = []
            if color(r.get('bg'), None) or color(r.get('border'), None):
                deco = [('rect', 0, 0, tw, h, color(r.get('bg'), None), color(r.get('border'), None), .8, '-')]
            lay[r['id']] = {'x': r['x'], 'y': r['y'], 'w': tw, 'h': h, 'ops': deco + ops,
                            'key': key + str(int(sum(o[2] for o in ops[-3:])))}
        self.lay = lay
        return lay

    def push(self, old):
        """Repousse vers le bas les blocs recouverts par un bloc qui a grandi."""
        moved = False
        order = sorted((r for r in self.regions if r['id'] in self.lay), key=lambda r: r['y'])
        for i, a in enumerate(order):
            la, oa = self.lay[a['id']], old.get(a['id'])
            if not oa or a['kind'] == 'shape':
                continue
            for b in order[i + 1:]:
                lb, ob = self.lay[b['id']], old.get(b['id'])
                if not ob or b['kind'] == 'shape':
                    continue
                if la['x'] >= lb['x'] + lb['w'] or lb['x'] >= la['x'] + la['w']:
                    continue
                gap = ob['y'] - (oa['y'] + oa['h'])
                if gap < -1.5:                       # se recouvraient déjà volontairement
                    continue
                want = a['y'] + la['h'] + min(max(gap, 0), 10)
                if b['y'] < want - .1 and b['y'] + .1 >= a['y']:
                    b['y'] = lb['y'] = self.flow_y(want)
                    moved = True
        if moved:
            self.layout()
        return moved

    def flow_y(self, y):
        """Position suivante dans le corps de la page : jamais dans la marge du bas."""
        H = self.page_size()[1]
        _, mt, _, mb = self.margins()
        return (y // H + 1) * H + mt if y % H > H - mb - 10 else y

    def arrange(self, columns=1, ids=None):
        """Empile les blocs proprement, en une ou deux colonnes, en respectant les marges."""
        W, H = self.page_size()
        ml, mt, mr, mb = self.margins()
        gap = 18
        cw = (W - ml - mr - gap * (columns - 1)) / columns
        items = [r for r in self.ordered() if (ids is None or r['id'] in ids) and r['kind'] != 'shape']
        if not items:
            return
        if columns == 2:
            y0 = items[0]['y'] if ids else mt
            col, y, page_top = 0, y0, y0
            for r in items:
                wide = r['kind'] == 'text' and r['style'] in ('Titre', 'Auteur', 'Résumé')
                if wide and col == 0 and y == page_top:
                    r['x'], r['y'], r['w'] = ml, y, 0.0
                    self.layout()
                    y = page_top = r['y'] + self.lay[r['id']]['h'] + 6
                    continue
                r['x'] = ml + col * (cw + gap)
                if r['kind'] in ('plot', 'image') and r['w'] > cw:
                    r['h'] *= cw / r['w']
                    r['w'] = cw
                elif r['kind'] != 'math' or r.get('numbered') or r.get('align') != 'Gauche':
                    r['w'] = min(r['w'], cw) if r['kind'] in ('plot', 'image') else cw
                r['y'] = y
                self.layout()
                h = self.lay[r['id']]['h']
                p = page_top // H
                if y > page_top and (r['y'] // H > p or y + h > (p + 1) * H - mb):
                    if col == 0:
                        col, y = 1, page_top
                    else:
                        col, page_top = 0, (p + 1) * H + mt
                        y = page_top
                    r['x'], r['y'] = ml + col * (cw + gap), y
                    self.layout()
                    h = self.lay[r['id']]['h']
                y = r['y'] + h + 6
            return
        rows = []                                    # les blocs côte à côte restent côte à côte
        for r in items:
            l = self.lay.get(r['id'], {'w': 10, 'h': 10})
            if rows:
                p = rows[-1][-1]
                lp = self.lay.get(p['id'], {'w': 10, 'h': 10})
                over = min(p['y'] + lp['h'], r['y'] + l['h']) - max(p['y'], r['y'])
                if over > .5 * min(lp['h'], l['h']) and r['x'] >= p['x'] + lp['w'] - 2:
                    rows[-1].append(r)
                    continue
            rows.append([r])
        y = items[0]['y'] if ids else mt
        for g in rows:
            if len(g) == 1:
                r = g[0]
                big = r['kind'] in ('plot', 'image', 'table') and r['w']
                r['x'] = ml + (W - ml - mr - min(r['w'], W - ml - mr)) / 2 if big else (
                    ml if r['kind'] != 'math' or r['x'] < ml + 2 else r['x'])
            y = self.flow_y(y)
            top = min(r['y'] for r in g)
            for r in g:
                r['y'] = y if len(g) > 1 else y + (r['y'] - top)
            self.layout()
            y = max(r['y'] + self.lay[r['id']]['h'] for r in g)
            y += 10 if g[0]['kind'] in ('plot', 'image', 'table') else 5

    def header_ops(self, page, pages):
        W, H = self.page_size()
        ml, mt, mr, mb = self.margins()
        ops = []
        for txt, y in ((self.st['header'], mt * .55), (self.st['footer'], H - mb * .45)):
            if not txt:
                continue
            for a, b in (('page', page), ('pages', pages), ('titre', self.st['title']), ('auteur', self.st['author']),
                         ('date', datetime.date.today().strftime('%d/%m/%Y'))):
                txt = txt.replace('{%s}' % a, str(b))
            parts = txt.split('|')
            al = {1: ['Centre'], 2: ['Gauche', 'Droite']}.get(len(parts), ['Gauche', 'Centre', 'Droite'])
            for p, a in zip(parts, al):
                for r in wrap_text(p.strip(), W - ml - mr, self.ts(None, .85, color='#555555'), a, self.st, {}, 1)[:1]:
                    ops += shift(r['ops'], ml, y - 6)
        return ops

    # ---- dessin
    def paint(self, fig, ops, ox, oy, vector=False):
        """Dessine des tracés dans une figure matplotlib (même code pour l'écran et le PDF)."""
        fw, fh = fig.get_figwidth() * 72, fig.get_figheight() * 72
        tr = Affine2D().scale(1 / 72) + fig.dpi_scale_trans
        fam = self.st['mathfont']
        for z, o in enumerate(ops):
            k, x, y = o[0], o[1] + ox, fh - (o[2] + oy)
            if k == 'text':
                fig.text(x, y, o[3], transform=tr, fontsize=o[4], color=o[5], weight='bold' if o[6] else 'normal',
                         style='italic' if o[7] else 'normal', family=[o[8], FALLBACK], va='baseline', ha='left',
                         parse_math=False, zorder=z)
            elif k == 'math':
                fig.text(x, y, '$%s$' % o[3], transform=tr, fontsize=o[4], color=o[5], math_fontfamily=fam,
                         va='baseline', ha='left', zorder=z)
            elif k == 'line':
                fig.add_artist(Line2D([x, o[3] + ox], [y, fh - o[4] - oy], lw=o[5], color=o[6], ls=o[7], transform=tr,
                                      zorder=z, solid_capstyle='projecting'))
            elif k in ('rect', 'ellipse'):
                w, h, fill, edge, lw, ls = o[3:9]
                kw = dict(facecolor=fill or 'none', edgecolor=edge or 'none', lw=lw, ls=ls, transform=tr, zorder=z)
                fig.add_artist(Rectangle((x, y - h), w, h, **kw) if k == 'rect' else
                               Ellipse((x + w / 2, y - h / 2), w, h, **kw))
            elif k == 'arrow':
                w, h, lw, col, ls = o[3:8]
                fig.add_artist(FancyArrowPatch((x, y), (x + w, y - h), arrowstyle='-|>', mutation_scale=7 + 4 * lw,
                                               lw=lw, color=col, ls=ls, transform=tr, zorder=z, shrinkA=0, shrinkB=0))
            elif k == 'curve':
                w, h, ch, lw, col = o[3:8]
                t = np.linspace(0, 1, 40)
                if ch == '{':
                    q, m = min(h * .12, w * 1.4), h / 2
                    P = [(w, 0), (w / 2, 0), (w / 2, q), (w / 2, m - q), (w / 2, m), (0, m), (w / 2, m), (w / 2, m + q),
                         (w / 2, h - q), (w / 2, h), (w, h)]
                    path = MplPath([(x + a, y - b) for a, b in P], [1, 3, 3, 2, 3, 3, 3, 3, 2, 3, 3])
                    fig.add_artist(PathPatch(path, fill=False, lw=lw, edgecolor=col, transform=tr, zorder=z))
                    continue
                cx = np.sin(np.pi * t)**.7
                cx = w * (1 - cx) if ch == '(' else w * cx
                fig.add_artist(Line2D(x + cx, y - h * t, lw=lw, color=col, transform=tr, zorder=z))
            elif k == 'image':
                arr = self.image_array(o[5])
                ax = fig.add_axes([x / fw, (y - o[4]) / fh, o[3] / fw, max(o[4], 1) / fh], zorder=z)
                ax.axis('off')
                if arr is not None:
                    ax.imshow(arr, aspect='auto', interpolation='none' if vector else 'antialiased')
                else:
                    ax.text(.5, .5, "Image introuvable", ha='center', va='center', color='#c62828')
            elif k == 'plot':
                draw_plot(fig, [x / fw, (y - o[4]) / fh, o[3] / fw, o[4] / fh], self.get(o[5]) or {},
                          self.results.get(o[5], {}), self.st, z)

    def region_image(self, rid, scale):
        """Image RGBA d'un bloc ; scale = pixels par point."""
        l = self.lay[rid]
        return self.ops_image(l['ops'], l['w'], l['h'], scale)

    def ops_image(self, ops, w, h, scale, margin=3, bg='none'):
        fig = Figure(figsize=((w + 2 * margin) / 72, (h + 2 * margin) / 72), dpi=72 * scale, facecolor=bg)
        cv = FigureCanvasAgg(fig)
        try:
            self.paint(fig, ops, margin, margin)
            cv.draw()
        except Exception:
            fig.clear()
            fig.text(.02, .5, "Affichage impossible", color='#c62828', fontsize=9)
            cv.draw()
        return np.asarray(cv.buffer_rgba()).copy()

    def page_figure(self, p, pages, dpi=72, vector=False):
        W, H = self.page_size()
        fig = Figure(figsize=(W / 72, H / 72), dpi=dpi, facecolor='white')
        FigureCanvasAgg(fig)
        ops = []
        shapes_first = sorted(self.regions, key=lambda r: r['kind'] != 'shape')
        for r in shapes_first:
            l = self.lay.get(r['id'])
            if not l or l['y'] + l['h'] < p * H or l['y'] > (p + 1) * H:
                continue
            for o in shift(l['ops'], l['x'], l['y'] - p * H):
                y0 = min(o[2], o[4]) if o[0] in ('line',) else o[2]
                y1 = max(o[2], o[4]) if o[0] in ('line',) else (
                    o[2] + abs(o[4]) if o[0] in ('rect', 'ellipse', 'image', 'plot', 'curve', 'arrow') else o[2])
                if y1 >= 0 and y0 <= H:
                    ops.append(o)
        self.paint(fig, ops + self.header_ops(p + 1, pages), 0, 0, vector)
        return fig

    def page_image(self, p, pages, dpi):
        fig = self.page_figure(p, pages, dpi)
        fig.canvas.draw()
        return np.asarray(fig.canvas.buffer_rgba()).copy()

    # ---- exports
    def export_pdf(self, path):
        self.layout()
        n = self.page_count()
        with matplotlib.rc_context({'pdf.fonttype': 42, 'pdf.compression': 6}):
            with PdfPages(path, metadata={'Title': self.st['title'] or 'Document', 'Author': self.st['author'],
                                          'Creator': 'CalcuDoc'}) as pdf:
                for p in range(n):
                    pdf.savefig(self.page_figure(p, n, vector=True))
        return n

    def export_png(self, path, dpi=200):
        n = self.page_count()
        base, ext = os.path.splitext(path)
        out = []
        for p in range(n):
            f = path if n == 1 else '%s-%d%s' % (base, p + 1, ext)
            Image.fromarray(self.page_image(p, n, dpi)).convert('RGB').save(f, dpi=(dpi, dpi))
            out.append(f)
        return out

    def export_html(self, path):
        n = self.page_count()
        parts = []
        for p in range(n):
            b = io.StringIO()
            with matplotlib.rc_context({'svg.fonttype': 'path', 'svg.hashsalt': str(p)}):
                self.page_figure(p, n, vector=True).savefig(b, format='svg')
            s = b.getvalue()
            s = s[s.index('<svg'):]
            # identifiants propres à chaque page, pour éviter les collisions entre figures SVG
            s = re.sub(r'(id="|href="#|url\(#)', lambda m: m.group(1) + 'p%d_' % p, s)
            parts.append('<section>%s</section>' % s)
        with open(path, 'w', encoding='utf-8') as f:
            f.write('<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>%s</title><style>body{background:#e8eaee;'
                    'margin:0;padding:24px;text-align:center}section{display:inline-block;background:#fff;margin:0 auto 24px;'
                    'box-shadow:0 1px 6px #0003;max-width:100%%}section svg{max-width:100%%;height:auto;display:block}'
                    '@media print{body{padding:0;background:#fff}section{margin:0;box-shadow:none;page-break-after:always}}'
                    '</style></head><body>%s</body></html>'
                    % (html.escape(self.st['title'] or 'Document'), '\n'.join(parts)))

    def export_latex(self, path):
        """Exporte le contenu (dans l'ordre de lecture) en LaTeX, avec les figures à côté du fichier."""
        base = os.path.splitext(path)[0]
        figdir = base + '_figures'
        rel = os.path.basename(figdir)

        def math_fix(t):
            t = re.sub(r'\\mathrm\{([^{}]*[^\x00-\x7f][^{}]*)\}', r'\\text{\1}', t).replace(r'\!\cdot\!', r'{\cdot}')
            return t.replace('Ω', r'\Omega ')

        def esc(s):
            s = s.replace('\\', '\x00')
            for c in '&%$#_{}':
                s = s.replace(c, '\\' + c)
            s = s.replace('~', r'\textasciitilde{}').replace('^', r'\textasciicircum{}').replace('\x00', r'\textbackslash{}')
            for g, n in GREEK.items():
                s = s.replace(g, '$\\%s$' % n)
            for g, n in (('≤', r'\leq'), ('≥', r'\geq'), ('≠', r'\neq'), ('≈', r'\approx'), ('→', r'\to'), ('∞', r'\infty'),
                         ('×', r'\times'), ('⚠', '!'), ('²', '^2'), ('³', '^3'), ('·', r'\cdot'), ('±', r'\pm'), ('−', '-')):
                s = s.replace(g, '$%s$' % n)
            return s.replace('\u2009', r'\,').replace('\u202f', '~').replace('\u00a0', '~').replace('\u2002', r'\enspace{}')

        def inline(s, ts=None):
            out = ''
            t0 = self.ts()
            for kind, c, t in parse_inline(s, t0, self.st, self.refs):
                if kind == 'math':
                    out += '$%s$' % math_fix(c)
                    continue
                c = esc(c)
                if t.family == 'DejaVu Sans Mono' and t0.family != t.family:
                    c = r'\texttt{%s}' % c
                for on, cmd in ((t.bold, 'textbf'), (t.italic, 'textit'), (t.under, 'underline')):
                    if on:
                        c = r'\%s{%s}' % (cmd, c)
                if t.rise > 0:
                    c = r'\textsuperscript{%s}' % c
                elif t.rise < 0:
                    c = r'\textsubscript{%s}' % c
                if t.color != t0.color:
                    c = r'\textcolor[HTML]{%s}{%s}' % (matplotlib.colors.to_hex(t.color)[1:].upper(), c)
                out += c
            return out

        def boxes(bs):
            out = ''
            for b in bs:
                if b[0] == 'tex':
                    out += math_fix(b[1])
                elif b[0] == 'raw':
                    out += r'\text{%s}' % esc(b[1])
                elif b[0] == 'sup':
                    out += '^{%s}' % b[1]
                elif b[0] == 'par':
                    out += r'\left(%s\right)' % boxes(b[1])
                else:
                    body = r' \\ '.join(' & '.join(boxes(c) for c in r) for r in b[1])
                    n = max(len(r) for r in b[1])
                    out += (r'\left[\begin{array}{%s}%s\end{array}\right]' if b[2] == '[]' else
                            r'\left\{\begin{array}{%s}%s\end{array}\right.') % (('c' if b[2] == '[]' else 'l') * n, body)
            return out
        out, nfig = [], 0
        lang = [r'\documentclass[11pt,a4paper]{article}', r'\usepackage[T1]{fontenc}', r'\usepackage[utf8]{inputenc}',
                r'\usepackage{amsmath,amssymb,graphicx,xcolor,array,geometry}', r'\IfFileExists{french.ldf}{\usepackage[french]{babel}}{}',
                r'\geometry{margin=2cm}', r'\setlength{\parindent}{0pt}\setlength{\parskip}{4pt}', r'\begin{document}']

        def figure(ops, w, h, r):
            nonlocal nfig
            nfig += 1
            os.makedirs(figdir, exist_ok=True)
            fig = Figure(figsize=(w / 72, h / 72))
            FigureCanvasAgg(fig)
            self.paint(fig, ops, 0, 0, True)
            with matplotlib.rc_context({'pdf.fonttype': 42}):
                fig.savefig(os.path.join(figdir, 'fig%d.pdf' % nfig))
            cap = r'\caption*{\textbf{Figure %s} --- %s}' % (self.numbers.get(r['id']), inline(r.get('caption', '')))
            cap = cap.replace(r'\caption*', r'\par\small ') if r['id'] in self.numbers else ''
            out.append('\\begin{center}\n\\includegraphics[width=%.3f\\textwidth]{%s/fig%d.pdf}\n%s\n\\end{center}' % (
                min(1, w / (self.page_size()[0] - self.margins()[0] - self.margins()[2])), rel, nfig, cap))
        for r in self.ordered():
            res = self.results.get(r['id'], {})
            k = r['kind']
            if k == 'text':
                nums = dict(self.numbers.get(r['id'], []))
                lst = None

                def close():
                    nonlocal lst
                    if lst:
                        out.append(r'\end{%s}' % lst)
                    lst = None
                for li, ln in enumerate(res.get('text', r['text']).split('\n')):
                    m = re.match(r'(#{1,3})\s+(.*)', ln)
                    lvl = len(m.group(1)) if m else STYLES.get(r['style'], STYLES['Corps'])[7]
                    ln = m.group(2) if m else ln
                    b = re.match(r'\s*([-•]|\d+[.)])\s+(.*)', ln) if not lvl else None
                    if b:
                        env = 'itemize' if b.group(1) in '-•' else 'enumerate'
                        if lst != env:
                            close()
                            lst = env
                            out.append(r'\begin{%s}' % env)
                        out.append(r'\item ' + inline(b.group(2)))
                        continue
                    close()
                    ln = re.sub(r'\s*\{-\}\s*$', '', ln)
                    if not ln.strip():
                        out.append('')
                    elif lvl:
                        t = (nums.get(li) + r'\enspace{}' if nums.get(li) else '') + inline(ln)
                        cmd = ['section', 'subsection', 'subsubsection'][lvl - 1]
                        out.append(r'\%s*{%s}\addcontentsline{toc}{%s}{%s}' % (cmd, t, cmd, t))
                    elif r['style'] == 'Titre':
                        out.append(r'\begin{center}{\LARGE\bfseries %s}\end{center}' % inline(ln))
                    elif r['style'] == 'Auteur':
                        out.append(r'\begin{center}\textit{%s}\end{center}' % inline(ln))
                    elif r['style'] in ('Résumé', 'Citation'):
                        out.append('\\begin{quote}\\small\\itshape %s\\end{quote}' % inline(ln))
                    elif r['style'] == 'Code':
                        out.append(r'\texttt{%s}\\' % esc(ln).replace('  ', '~~'))
                    else:
                        out.append(inline(ln) + '\n')
                close()
            elif k == 'math':
                for i, ln in enumerate(res.get('lines', [])):
                    tag = r'\tag{%d}' % self.numbers[r['id']] if r.get('numbered') and i == len(res['lines']) - 1 else ''
                    out.append(r'\[ %s %s \]' % (boxes(ln['boxes']), tag))
                    if ln['err']:
                        out.append(r'\textcolor{red}{\small %s}' % esc(ln['err']))
            elif k == 'table':
                cells = res.get('cells') or r['cells']
                nc = max(len(c) for c in cells)
                cap = r'{\small \textbf{Tableau %s} --- %s}\\[3pt]' % (self.numbers[r['id']], inline(r['caption'])) \
                    if r['id'] in self.numbers else ''
                rows = [' & '.join(inline(c.replace('\n', ' ')) for c in list(row) + [''] * (nc - len(row))) + r' \\ \hline'
                        for row in cells]
                out.append('\\begin{center}\n%s\n\\begin{tabular}{|%s}\\hline\n%s\n\\end{tabular}\n\\end{center}' % (
                    cap, 'c|' * nc, '\n'.join(rows)))
            elif k in ('plot', 'image') and r['id'] in self.lay:
                figure(self.lay[r['id']]['ops'][:1] if not r.get('bg') and not r.get('border') else
                       self.lay[r['id']]['ops'][:2], r['w'] or self.lay[r['id']]['w'], r['h'], r)
            elif k == 'toc':
                out.append(r'\tableofcontents')
            elif k == 'biblio':
                out.append(r'\section*{%s}' % inline(r['title']))
                items = [x for x in r['text'].split('\n') if x.strip()]
                if items:
                    out.append(r'\begin{enumerate}\renewcommand{\labelenumi}{[\arabic{enumi}]}')
                    out += [r'\item ' + inline(x.split('|', 1)[-1].strip()) for x in items]
                    out.append(r'\end{enumerate}')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lang + out + [r'\end{document}', '']))


# ---------------------------------------------------------- Tracé des courbes
class CommaFormatter(matplotlib.ticker.ScalarFormatter):
    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace('.', '{,}' if '$' in super().__call__(x, pos) else ',')


LINE_STYLES = {'Continu': '-', 'Tirets': '--', 'Pointillés': ':', 'Mixte': '-.', 'Aucun': ''}
MARKERS = {'Aucun': '', 'Ronds': 'o', 'Carrés': 's', 'Triangles': '^', 'Losanges': 'D', 'Croix': 'x', 'Plus': '+', 'Étoiles': '*', 'Petits points': '.'}


def parse_style(s):
    """« o- », « tirets », « continu carrés »… -> (trait, marqueur), ou None si le style est vide ou incompris."""
    s = (s or '').strip()
    m = re.fullmatch(r"(--|-\.|-|:)?([ov^s*x+Dd.])?(--|-\.|-|:)?", s)
    if s and m and not (m.group(1) and m.group(3)):
        return m.group(1) or m.group(3) or '', m.group(2) or ''
    words = {strip_accents(k.lower()): ('ls', v) for k, v in LINE_STYLES.items() if v}
    words.update({'ligne': ('ls', '-'), 'trait': ('ls', '-'), 'points': ('mk', 'o')})
    words.update({strip_accents(k.lower()): ('mk', v) for k, v in MARKERS.items() if v and ' ' not in k})
    out = {'ls': '', 'mk': ''}
    for w in re.split(r'[\s,]+', strip_accents(s.lower())):
        hit = words.get(w) or words.get(w + 's')
        if not hit:
            return None
        out[hit[0]] = hit[1]
    return out['ls'], out['mk']


def draw_plot(fig, rect, r, res, st, z=1):
    t = r.get('ptype', PLOT_TYPES[0])
    rc = {'font.family': [st['font'], FALLBACK], 'font.size': max(6.5, float(st['size']) * .8), 'mathtext.fontset': st['mathfont'],
          'axes.linewidth': .7, 'legend.framealpha': .85, 'axes.unicode_minus': True}

    def lab(s):
        """Neutralise les $ qui ne forment pas une formule valide."""
        if '$' not in s:
            return s
        try:
            _mparser.parse(s, 72, mfm.FontProperties(size=10, math_fontfamily=st['mathfont']))
            return s
        except Exception:
            return s.replace('$', r'\$')
    with matplotlib.rc_context(rc):
        solid = any('z' in s or len(s.get('p', ())) == 3 for s in res.get('series', []))
        proj = '3d' if solid else {'Surface 3D': '3d', 'Polaire': 'polar'}.get(t)
        ax = fig.add_axes([rect[0] + .1 * rect[2], rect[1] + .1 * rect[3], .8 * rect[2], .8 * rect[3]], projection=proj, zorder=z)
        series = res.get('series', [])
        named = any(s['label'] for s in series)
        for i, s in enumerate(series):
            c = color(s['color'], PALETTE[i % len(PALETTE)])
            lbl = lab(s['label'] or (s['src'] if len(series) > 1 and not named else ''))
            ls, mk = parse_style(s['style']) or parse_style(s.get('auto', '-'))
            if not s['style']:                                 # réglages communs, sauf style écrit sur la ligne
                ls = LINE_STYLES.get(r.get('lstyle'), ls)
                mk = MARKERS.get(r.get('marker'), mk)
            if not s['color'] and i == next(q for q, o in enumerate(series) if not o['color']):
                c = color(r.get('lcolor'), c)
            if not ls and not mk:
                ls = '-'
            width_, msize = float(r.get('lwidth') or 1.4), float(r.get('msize') or 4)
            many = max(1, len(s.get('x', ())) // 25) if len(s.get('x', ())) > 300 else None
            try:
                if t in ('Courbe y = f(x)', 'Nuage de points', 'Paramétrique', 'Polaire'):
                    ax.plot(*[s[k] for k in 'xyz' if k in s], ls=ls or 'none', marker=mk or 'none', color=c, lw=width_, ms=msize,
                            markevery=many, label=lbl or None)
                    if r.get('fill') and t in ('Courbe y = f(x)', 'Polaire'):
                        ax.fill_between(s['x'], s['y'], color=c, alpha=.15, lw=0)
                elif t == 'Barres':
                    n = len(series)
                    pos = np.arange(len(s['y'])) + (i - (n - 1) / 2) * .8 / n
                    ax.bar(pos, s['y'], .8 / n * .94, color=c, label=lbl or None)
                    ax.set_xticks(np.arange(len(s['x'])), [lab(v) for v in s['x']])
                elif t == 'Histogramme':
                    b = re.sub(r'\D', '', str(r.get('bins') or '')) or '10'
                    ax.hist(s['y'], bins=max(1, min(500, int(b))), color=c, alpha=.75 if len(series) > 1 else 1,
                            edgecolor='white', lw=.6, label=lbl or None)
                elif t == 'Secteurs' and i == 0:
                    ax.pie(np.abs(s['y']), labels=[lab(v) for v in s['x']], colors=PALETTE, startangle=90, counterclock=False,
                           autopct=lambda p: ('%.1f' % p).replace('.', ',' if st['decsep'] == 'Virgule' else '.') + ' %',
                           wedgeprops={'edgecolor': 'white', 'lw': 1}, pctdistance=.65, textprops={'fontsize': rc['font.size']})
                elif t == 'Surface 3D':
                    ax.plot_surface(s['X'], s['Y'], s['Z'], cmap=['viridis', 'plasma', 'cividis'][i % 3], lw=0, antialiased=True,
                                    rcount=60, ccount=60)
                elif t == 'Contours':
                    if i == 0:
                        m = ax.contourf(s['X'], s['Y'], s['Z'], 14, cmap='viridis')
                    ax.contour(s['X'], s['Y'], s['Z'], 14 if i == 0 else [0], colors='white' if i == 0 else c, linewidths=.4 if i == 0 else 1.4)
                elif t == 'Vecteurs':
                    p, v = s['p'], s['v']
                    if solid:
                        ax.quiver(*p, *v, color=c, lw=1.6, arrow_length_ratio=.12, label=lbl or None)
                        ax.plot(*[[a, a + b] for a, b in zip(p, v)], alpha=0)      # inclut les extrémités dans le cadre
                    else:
                        ax.plot([p[0], p[0] + v[0]], [p[1], p[1] + v[1]], alpha=0)
                        ax.annotate('', p + v, p, arrowprops=dict(arrowstyle='-|>', color=c, lw=1.6, shrinkA=0, shrinkB=0,
                                                                  mutation_scale=12))
                        ax.plot([], [], color=c, lw=1.6, label=lbl or None)
                    if s['label']:
                        fs = rc['font.size'] * 1.15
                        if solid:                              # nom à la pointe de la flèche
                            ax.text(*(p + v * 1.04), ' ' + lbl, color=c, fontsize=fs)
                        else:                                  # nom à côté du milieu, perpendiculairement
                            w = np.array([v[1], -v[0]]) / (np.hypot(*v) or 1) * (7 + 2.2 * len(re.sub(r'\\\w+|\W', '', lbl)))
                            ax.annotate(lbl, p + v * .5, xytext=tuple(w), textcoords='offset points', color=c, fontsize=fs,
                                        ha='center', va='center')
                elif t == 'Champ de vecteurs':
                    ax.quiver(s['X'], s['Y'], s['U'], s['V'], color=c, width=.0035)
            except Exception as e:
                ax.text2D(.5, .5, str(e)[:60], transform=ax.transAxes, color='#c62828', ha='center') if proj == '3d' else \
                    ax.text(.5, .5, str(e)[:60], transform=ax.transAxes, color='#c62828', ha='center')
        if t == 'Contours' and series:
            cax = ax.inset_axes([1.03, 0, .035, 1])
            fig.colorbar(m, cax=cax, format=CommaFormatter() if st['decsep'] == 'Virgule' else None)
        if not series:
            (ax.text2D if proj == '3d' else ax.text)(.5, .5, "Graphique vide", transform=ax.transAxes, ha='center', color='#999999')

        def lim(k):
            try:
                v = r.get(k)
                return float(sp.N(Evaluator({}).ev(parse_expr(str(v))))) if str(v or '').strip() else None
            except Exception:
                return None
        try:
            if r.get('logx') and not proj and t != 'Secteurs':
                ax.set_xscale('log')
            if r.get('logy') and not proj and t != 'Secteurs':
                ax.set_yscale('log')
            if t != 'Secteurs':
                if lim('ymin') is not None or lim('ymax') is not None:
                    (ax.set_zlim if proj == '3d' else ax.set_ylim)(lim('ymin'), lim('ymax'))
        except Exception:
            pass
        if st['decsep'] == 'Virgule' and t != 'Secteurs':
            for a, log in ((ax.xaxis, r.get('logx') or t == 'Barres' or proj == 'polar'), (ax.yaxis, r.get('logy'))) + \
                    (((ax.zaxis, False),) if proj == '3d' else ()):
                if not log:
                    a.set_major_formatter(CommaFormatter())
        if t == 'Surface 3D':
            ax.grid(bool(r.get('grid')))
        if t not in ('Secteurs', 'Surface 3D', 'Contours'):
            if r.get('grid'):
                ax.grid(True, lw=.4, color='#c8ccd2')
            else:                                              # sans autre argument : sinon matplotlib réactive la grille
                ax.grid(False)
            ax.set_axisbelow(True)
        if t in ('Courbe y = f(x)', 'Paramétrique', 'Champ de vecteurs', 'Vecteurs') and not solid and not (r.get('logx') or r.get('logy')) and r.get('grid'):
            ax.axhline(0, lw=.6, color='#888888', zorder=1)
            ax.axvline(0, lw=.6, color='#888888', zorder=1) if t != 'Courbe y = f(x)' or (
                series and ax.get_xlim()[0] <= 0 <= ax.get_xlim()[1]) else None
        if t == 'Vecteurs' and series and not solid:            # angles et longueurs respectés
            ax.margins(.12)
            ax.set_aspect('equal', 'datalim')
        elif solid and (t == 'Vecteurs' or r.get('equal')):
            ax.set_aspect('equal')
        elif r.get('equal') and not proj:
            ax.set_aspect('equal', 'box')
        if r.get('title'):
            ax.set_title(lab(r['title']), fontsize=rc['font.size'] * 1.15, weight='bold')
        if t != 'Secteurs':
            ax.set_xlabel(lab(r.get('xlabel') or (r.get('var2') and '' if proj != '3d' else 'x') or ''))
            if t != 'Polaire':
                ax.set_ylabel(lab(r.get('ylabel') or ('y' if proj == '3d' else '')))
        if solid:
            ax.set_zlabel('z')
        lg = r.get('legend', 'Automatique')
        if t == 'Vecteurs' and lg == 'Automatique' and all(s['label'] for s in series):
            lg = 'Aucune'                                       # les noms figurent déjà sur les flèches
        if lg != 'Aucune' and t != 'Secteurs' and ax.get_legend_handles_labels()[1]:
            loc = {'Haut gauche': 'upper left', 'Haut droite': 'upper right', 'Bas gauche': 'lower left',
                   'Bas droite': 'lower right'}.get(lg, 'best')
            ax.legend(loc=loc, fontsize=rc['font.size'] * .92)
        ax.tick_params(width=.6, length=3)
        # ajuste les axes pour que titres et graduations tiennent dans le cadre du bloc
        try:
            fw, fh = fig.bbox.width, fig.bbox.height
            pad = .008
            for _ in range(3):
                bb = ax.get_tightbbox(fig.canvas.get_renderer())
                p = ax.get_position(original=True)
                l = p.x0 + rect[0] - bb.x0 / fw + pad
                b = p.y0 + rect[1] - bb.y0 / fh + pad
                rr = p.x1 + rect[0] + rect[2] - bb.x1 / fw - pad
                tt = p.y1 + rect[1] + rect[3] - bb.y1 / fh - pad
                if rr - l > .1 * rect[2] and tt - b > .1 * rect[3]:
                    ax.set_position([l, b, rr - l, tt - b])
        except Exception:
            pass


# =============================================================================
#  3. MODÈLES DE DOCUMENTS
# =============================================================================
def template(name):
    d = Document()
    ml, mt, mr, mb = d.margins()
    W = d.page_size()[0] - ml - mr
    y = [mt]

    def add(kind, dy=30, **kw):
        x = kw.pop('x', ml)
        r = new_region(kind, x, y[0], **kw)
        d.regions.append(r)
        y[0] += dy
        return r

    def text(s, style='Corps', **kw):
        return add('text', text=s, style=style, **kw)

    def math_(s, x=ml + 20, **kw):
        return add('math', src=s, x=x, **kw)
    if name == 'Article scientifique':
        d.st.update(title="Titre de l'article", header='{titre} | {date}')
        text("Titre de l'article", 'Titre')
        text("Prénom Nom — Laboratoire, Ville", 'Auteur')
        text("**Résumé.** Présentez en quelques lignes le contexte, la méthode, les résultats et la conclusion.", 'Résumé')
        text("# Introduction\nContexte et état de l'art {cite:ref1}. La relation étudiée est donnée par l'équation {ref:eq1}.")
        add('math', src='E = m*c^2', align='Centre', numbered=True, label='eq1')
        text("# Méthode\nDécrivez le protocole.\n# Résultats\nLes résultats figurent dans le tableau {ref:tab1} "
             "et sur la figure {ref:fig1}.")
        add('table', cells=[['Essai', 'Mesure 1', 'Mesure 2', 'Moyenne'], ['A', '1,02', '1,05', '=(B2+C2)/2'],
                            ['B', '2,11', '2,08', '=(B3+C3)/2']], caption='Résultats des essais', label='tab1', w=W * .75,
            tstyle='Filets horizontaux', headcolor='')
        add('plot', curves='exp(-x/3)*cos(2x)', vmin='0', vmax='10', xlabel='temps (s)', ylabel='amplitude',
            caption='Réponse du système', label='fig1', w=W * .75, h=200)
        text("# Conclusion\nSynthèse et perspectives.")
        add('biblio', text="ref1 | A. Auteur, *Titre de l'article*, Revue, vol. 1, p. 1-10, 2024.")
    elif name == 'Rapport technique':
        d.st.update(title='Rapport technique', header='{titre} | {auteur}', footer='{date} | {page} / {pages}')
        text('Rapport technique', 'Titre')
        text("Objet du rapport — Référence — Version", 'Auteur')
        add('toc')
        text("# Objet\nBut de l'étude.\n# Données d'entrée")
        math_("F := 12 [kN]\nS := 150 [mm^2]")
        text("# Calculs")
        math_("sigma := F/S = [MPa]")
        text("# Vérification\nContrainte calculée : {{sigma = [MPa]}}.\n# Conclusion")
    elif name == 'Feuille de calcul':
        text('Feuille de calcul', 'Titre 1')
        math_("a := 3\nb := 4\nc := sqrt(a^2 + b^2) =")
    elif name == 'Démonstration':
        d.st.update(title='Découverte de CalcuDoc', author='', header='{titre} | {date}')
        text("Étude d'une poutre et d'un oscillateur", 'Titre')
        text("Document de démonstration — modifiez une valeur : tout se recalcule", 'Auteur')
        text("**Résumé.** Ce document mêle texte, calculs avec unités, calcul formel, tableaux à formules et graphiques. "
             "Double-cliquez sur un bloc pour le modifier, faites-le glisser pour le déplacer.", 'Résumé')
        text("# Flèche d'une poutre\nUne poutre de longueur $L$ sur deux appuis porte une charge répartie $q$. Sa flèche "
             "maximale, au milieu, est donnée par l'équation {ref:fleche} {cite:timo}.")
        add('math', src='f_max = 5*q*L^4/(384*E*I_z)', align='Centre', numbered=True, label='fleche')
        math_("q := 4 [kN/m]\nL := 5 [m]\nE_a := 210 [GPa]\nb := 100 [mm]\nh := 200 [mm]")
        y[0] -= 30
        math_("I_z := b*h^3/12 = [cm^4]\nM_max := q*L^2/8 = [kN*m]\nsigma := M_max/(b*h^2/6) = [MPa]\n"
              "f_max := 5*q*L^4/(384*E_a*I_z) = [mm]", x=ml + 200)
        text("La contrainte vaut {{sigma = [MPa]}} et la flèche {{f_max = [mm]}}, soit **{{f_max/L*1000}} ‰** de la portée.")
        text("# Oscillateur amorti\n## Solution exacte\nLe mouvement obéit à une équation différentielle du second ordre :")
        math_("u(t) := equadiff(y'' + 2/5*y' + 4y = 0; y(t); y(0)=1; y'(0)=0) ->\nu(1) =\nracine(u(t); t; 1) =")
        text("## Tracé\nLa figure {ref:osc} compare la solution à son enveloppe.")
        add('plot', curves="u(t) | $u(t)$\nexp(-t/5) | enveloppe | gris | --\n-exp(-t/5) | | gris | --", var='t', vmin='0', vmax='15',
            xlabel='$t$ (s)', ylabel='$u$', caption='Oscillations amorties', label='osc', w=W * .8, h=210)
        text("# Mesures et régression\nLe tableau {ref:mes} contient des formules : la dernière colonne est calculée. "
             "Ses valeurs sont accessibles dans les calculs sous le nom $T$.")
        add('table', cells=[['Essai', 'x', 'y', 'y / x'], ['1', '1', '2,1', '=C2/B2'], ['2', '2', '3,9', '=C3/B3'],
                            ['3', '3', '6,2', '=C4/B4'], ['4', '4', '7,8', '=C5/B5'], ['**Moyenne**', '', '=moyenne(C2:C5)', '=moyenne(D2:D5)']],
            name='T', caption='Mesures', label='mes', w=W * .7)
        math_("X := [1; 2; 3; 4]\nY := [2,1; 3,9; 6,2; 7,8]\nk := reglin(X; Y) =\nr2(X; Y) =")
        y[0] -= 30
        add('plot', x=ml + 220, curves="k[1]*x + k[2] | droite de régression\nX ; Y | mesures | rouge | o", vmin='0', vmax='5', w=W - 220,
            h=165, xlabel='x', ylabel='y')
        text("# Calcul formel et matrices")
        math_("integrale(x^2*exp(-x); x; 0; oo) ->\nderivee(ln(x)/x; x) ->\nsomme(1/n^2; n; 1; oo) ->\nlimite((1+1/n)^n; n; oo) ->\n"
              "resoudre(x^2 - 5x + 6 = 0; x) ->\ntaylor(sin(x); x; 0; 7) ->")
        y[0] -= 30
        math_("A := [[2; 1]; [1; 3]]\ndet(A) =\ninv(A) ->\nvalpropres(A) =\nA*[1; 2] =\ng(x) := si(x<0; 0; x^2) ->", x=ml + 270)
        add('plot', ptype='Surface 3D', curves='sin(sqrt(x^2+y^2))', vmin='-6', vmax='6', v2min='-6', v2max='6', w=W / 2 - 8, h=190,
            title='Surface', legend='Aucune')
        y[0] -= 30
        add('plot', ptype='Champ de vecteurs', x=ml + W / 2 + 8, curves='-y ; x', vmin='-3', vmax='3', v2min='-3', v2max='3',
            w=W / 2 - 8, h=190, title='Champ de vecteurs')
        add('biblio', text="timo | S. Timoshenko, *Résistance des matériaux*, Dunod.")
    elif name == 'Vecteurs et équations différentielles':
        d.st.update(title=name)
        text(name, 'Titre')
        text("# Vecteurs du plan\nSomme de deux vecteurs (relation de Chasles) et angle entre eux.")
        math_("vec_u := [3; 1]\nvec_v := [1; 2]\nvec_u + vec_v =\nscal(vec_u; vec_v) =\nnorme(vec_u) =\nangle(vec_u; vec_v) = [deg]")
        y[0] -= 30
        add('plot', ptype='Vecteurs', curves="vec_u | $\\vec{u}$\nvec_u ; vec_v | $\\vec{v}$\nvec_u + vec_v | $\\vec{w}$ | rouge", x=ml + 220,
            w=W - 220, h=190)
        text("# Vecteurs de l'espace\nMoment d'une force $vec_F$ appliquée en A, par rapport à O.")
        math_("vec_OA := [2; 0; 0] [m]\nvec_F := [0; 1; 2] [N]\nvec_M := vect(vec_OA; vec_F) = [N*m]\nnorme(vec_M) = [N*m]")
        y[0] -= 30
        add('plot', ptype='Vecteurs', curves="vec_OA | OA\nvec_OA ; vec_F | F | vert\nvec_M | M | rouge", x=ml + 220, w=W - 220, h=210)
        text("# Pendule simple (résolution numérique)\nL'équation $y'' + sin(y) = 0$ n'a pas de solution exacte simple.")
        math_("θ(t) := equadiffnum(y'' + sin(y) = 0; y(t); 20; y(0)=2; y'(0)=0)\nθ(5) =\nt_1 := racine(θ(t); t; 2) =\nT_0 := 4*t_1 =")
        add('plot', curves="θ(t) | $\\theta$\nθ'(t) | $\\theta'$", var='t', vmin='0', vmax='20', w=W * .8, h=170, xlabel='$t$ (s)')
        text("# Système couplé : proies et prédateurs")
        math_("S(t) := equadiffnum([x' = x - x*y; y' = x*y - y]; [x(t); y(t)]; 20; x(0)=2; y(0)=1)\nS(5) =")
        add('plot', curves='S(t)[1] | proies\nS(t)[2] | prédateurs', var='t', vmin='0', vmax='20', w=W / 2 - 8, h=165)
        y[0] -= 30
        add('plot', ptype='Paramétrique', curves='S(t)', var='t', vmin='0', vmax='7', x=ml + W / 2 + 8, w=W / 2 - 8, h=165, xlabel='proies',
            ylabel='prédateurs')
        text("# Mouvement hélicoïdal")
        math_("r(t) := [cos(t); sin(t); t/5]\nv(t) := derivee(r(t); t)\nv(t) ->\nnorme(v(0)) =")
        y[0] -= 30
        add('plot', ptype='Paramétrique', curves='r(t)', var='t', vmin='0', vmax='20', x=ml + 220, w=W - 220, h=190)
    return d


TEMPLATES = ['Article scientifique', 'Rapport technique', 'Feuille de calcul', 'Démonstration', 'Vecteurs et équations différentielles']


# =============================================================================
#  4. LOGIQUE DE L'APPLICATION  (indépendante de la bibliothèque graphique)
# =============================================================================
APP_NAME = 'CalcuDoc'
APP_VERSION = '1.7.3'
ABOUT_LINE = "Application développée par Frédéric BOUDIE"
CONFIG_DIR = os.path.join(os.path.expanduser('~'), '.calcudoc')
CALC_TIMEOUT = 25            # secondes accordées à un même calcul avant interruption
IMG_TYPES = [("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.tif *.tiff *.webp"), ("Tous les fichiers", "*.*")]
DOC_TYPES = [("Document CalcuDoc", "*" + FILE_EXT), ("Tous les fichiers", "*.*")]
CLIP_TAG = 'CalcuDoc-blocs:'

F_COMMON = [('x', 'Position X (pt)', 'num'), ('y', 'Position Y (pt)', 'num'), ('bg', 'Fond', 'color'),
            ('border', 'Bordure', 'color'), ('pad', 'Marge interne (pt)', 'num')]
F_W = [('w', 'Largeur (pt, 0 = auto)', 'num')]
F_WH = [('w', 'Largeur (pt)', 'num'), ('h', 'Hauteur (pt)', 'num')]
F_CAP = [('caption', 'Légende', 'text'), ('label', 'Étiquette (pour {ref:…})', 'text')]
F_PLOT = [('ptype', 'Type', 'choice', PLOT_TYPES), ('curves', 'Courbes (une par ligne)', 'multi'),
          ('lcolor', 'Couleur (1re courbe)', 'color'), ('lstyle', 'Trait', 'choice', ['Automatique'] + list(LINE_STYLES)),
          ('marker', 'Points', 'choice', ['Automatique'] + list(MARKERS)), ('lwidth', 'Épaisseur du trait', 'num'),
          ('msize', 'Taille des points', 'num'),
          ('var', 'Variable', 'text'), ('vmin', 'Minimum', 'text'), ('vmax', 'Maximum', 'text'),
          ('var2', '2e variable (3D)', 'text'), ('v2min', '2e minimum', 'text'), ('v2max', '2e maximum', 'text'),
          ('title', 'Titre', 'text'), ('xlabel', 'Axe X', 'text'), ('ylabel', 'Axe Y', 'text'),
          ('ymin', 'Y minimum', 'text'), ('ymax', 'Y maximum', 'text'), ('grid', 'Quadrillage', 'bool'),
          ('logx', 'X logarithmique', 'bool'), ('logy', 'Y logarithmique', 'bool'),
          ('equal', 'Repère orthonormé', 'bool'), ('fill', 'Remplir sous la courbe', 'bool'),
          ('legend', 'Légende des courbes', 'choice',
           ['Automatique', 'Haut gauche', 'Haut droite', 'Bas gauche', 'Bas droite', 'Aucune']),
          ('bins', 'Classes (histogramme)', 'text')]
PROPS = {
    'text': [('style', 'Style', 'choice', list(STYLES)), ('align', 'Alignement', 'choice', ['(style)'] + ALIGNS),
             ('font', 'Police', 'font'), ('size', 'Taille (0 = document)', 'num'), ('color', 'Couleur', 'color')] + F_W,
    'math': [('align', 'Alignement', 'choice', ALIGNS[:3]), ('numbered', "Numéroter l'équation", 'bool'),
             ('label', 'Étiquette (pour {ref:…})', 'text'), ('hide', 'Masquer à l’impression', 'bool'),
             ('size', 'Taille (0 = document)', 'num'), ('color', 'Couleur', 'color')] + F_W,
    'plot': F_PLOT + F_CAP + F_WH,
    'table': [('name', 'Nom (pour les calculs)', 'text'), ('header', "Ligne d'en-tête", 'bool'),
              ('tstyle', 'Présentation', 'choice', ['Quadrillage', 'Filets horizontaux', 'Lignes alternées', 'Sans bordure']),
              ('headcolor', "Couleur d'en-tête", 'color'), ('align', 'Alignement', 'choice', ALIGNS[:3]),
              ('colw', 'Largeurs relatives (ex. 2 1 1)', 'text'), ('showrefs', 'Afficher A, B, C / 1, 2, 3', 'bool'),
              ('size', 'Taille (0 = document)', 'num')] + F_CAP + F_W,
    'image': F_CAP + F_WH,
    'shape': [('shape', 'Forme', 'choice', ['Ligne', 'Flèche', 'Rectangle', 'Ellipse']), ('color', 'Couleur du trait', 'color'),
              ('lw', 'Épaisseur', 'num'), ('dash', 'Trait', 'choice', ['Continu', 'Tirets', 'Pointillés']),
              ('fill', 'Remplissage', 'color')] + F_WH,
    'toc': [('title', 'Titre', 'text'), ('depth', 'Niveaux', 'num')] + F_W,
    'biblio': [('title', 'Titre', 'text')] + F_W}
DOC_FIELDS = [
    ('title', 'Titre du document', 'text'), ('author', 'Auteur', 'text'), ('format', 'Format', 'choice', list(PAGE_FORMATS)),
    ('orient', 'Orientation', 'choice', ['Portrait', 'Paysage']), ('ml', 'Marge gauche (mm)', 'num'),
    ('mr', 'Marge droite (mm)', 'num'), ('mt', 'Marge haute (mm)', 'num'), ('mb', 'Marge basse (mm)', 'num'),
    ('header', 'En-tête (gauche | centre | droite)', 'text'), ('footer', 'Pied de page', 'text'), ('font', 'Police', 'font'),
    ('size', 'Taille du texte (pt)', 'num'), ('mathfont', 'Police des formules', 'choice', MATH_FONTS),
    ('linesp', 'Interligne', 'num'), ('numheads', 'Numéroter les titres', 'bool')]
CALC_FIELDS = [
    ('digits', 'Chiffres significatifs', 'num'),
    ('nummode', 'Notation', 'choice', ['Automatique', 'Fixe', 'Scientifique', 'Ingénieur']),
    ('decsep', 'Séparateur décimal affiché', 'choice', ['Virgule', 'Point']),
    ('torque', 'Produit force × longueur', 'choice', ['J (énergie)', 'N·m (couple)'])]

UNITS_HELP = ("Une unité par ligne :  nom = valeur unité\n"
              "     coude = 45 cm          palette = 800 kg          tour = 2*pi rad\n"
              "     Gal = 0,01 m/s^2       kgcm2 = 98066,5 Pa        kcalh = 4184 J/h\n"
              "Utilisez ensuite ce nom entre crochets :  a := 12 [Gal]\n"
              "Inutile de définir les unités composées :\n[m/s^2] ou [kg/m^3] s'écrivent directement.")
PLOT_HELP = ("Une courbe par ligne :  expression | légende | couleur | style\n"
             "Styles : -  --  :  -.  o  o-  s  ^   ou en toutes lettres : tirets, continu ronds…     Couleurs : rouge, bleu, #1f77b4…\n"
             "Nuage, barres : X ; Y     Paramétrique : cos(t) ; sin(t)  (3 composantes : courbe 3D)     Champ : -y ; x\n"
             "Vecteurs : u (depuis l'origine) ou A ; u (depuis le point A), en 2D ou en 3D\n"
             "Dans une courbe y = f(x), une ligne « X ; Y » ajoute des points de mesure.")

# (libellé affiché, texte inséré) ; ¦ marque la position du curseur
PALETTES = [
    ('Opérateurs', [(':=', ' := '), ('=', ' ='), ('→', ' ->'), ('x²', '^2'), ('xⁿ', '^(¦)'), ('√', 'sqrt(¦)'), ('|x|', '|¦|'),
                    ('a/b', '(¦)/()'), ('·', '*'), ('π', 'pi'), ('e', 'e'), ('∞', 'oo'), ('i', 'i'), ('≤', ' <= '), ('≥', ' >= '),
                    ('≠', ' != '), ('( )', '(¦)'), ('n!', '!'), ('%', '%'), ('°', '°'), ('a..b', '1..10'), ('(;;)', '(¦; pas; fin)'), ('xᵢ', '[¦]')]),
    ('Analyse', [('d/dx', 'derivee(¦; x)'), ('d²/dx²', 'derivee(¦; x; 2)'), ('∫', 'integrale(¦; x)'), ('∫ab', 'integrale(¦; x; a; b)'),
                 ('Σ', 'somme(¦; k; 1; n)'), ('Π', 'produit(¦; k; 1; n)'), ('lim', 'limite(¦; x; 0)'), ('Taylor', 'taylor(¦; x; 0; 5)'),
                 ('∇', 'gradient(¦; [x; y])'), ('y′', "equadiff(y' + y = 0; y(x); y(0)=1) ->"), ('y′ num.', "y(t) := equadiffnum(y'' + sin(y) = 0; y(t); 20; y(0)=1; y'(0)=0)"),
                 ('Laplace', 'laplace(¦; t; s) ->'),
                 ('Laplace⁻¹', 'invlaplace(¦; s; t) ->'), ('Fourier', 'fourier(¦; t; 2*pi; 3) ->'), ('si', 'si(¦; 1; 0)')]),
    ('Algèbre', [('Résoudre', 'resoudre(¦ = 0; x) ->'), ('Système', 'resoudre([x + y = 3; x - y = 1]; [x; y]) ->'),
                 ('Racine num.', 'racine(¦; x; 1) ='), ('Simplifier', 'simplifier(¦) ->'), ('Développer', 'developper(¦) ->'),
                 ('Factoriser', 'factoriser(¦) ->'), ('Décomposer', 'decomposer(¦) ->'), ('Remplacer', 'remplacer(¦; x; 1) ->'),
                 ('PGCD', 'pgcd(¦; )'), ('PPCM', 'ppcm(¦; )'), ('Facteurs', 'facteurs(¦) ='), ('Arrondi', 'arrondi(¦; 2)')]),
    ('Matrices', [('Vecteur', '[¦; ; ]'), ('2×2', '[[¦; ]; [; ]]'), ('3×3', '[[¦; ; ]; [; ; ]; [; ; ]]'), ('M⁻¹', 'inv(¦)'), ('Mᵀ', 'transp(¦)'),
                  ('det', 'det(¦)'), ('Trace', 'trace(¦)'), ('Rang', 'rang(¦)'), ('Val. propres', 'valpropres(¦)'),
                  ('Vect. propres', 'vecpropres(¦)'), ('u·v', 'scal(¦; )'), ('u∧v', 'vect(¦; )'), ('‖v‖', 'norme(¦)'),
                  ('Identité', 'identite(3)'), ('Mᵢⱼ', '[¦; ]')]),
    ('Vecteurs', [('u (2D)', '[¦; ]'), ('u (3D)', '[¦; ; ]'), ('Flèche F', 'vec_¦'), ('u·v', 'scal(¦; )'), ('u∧v', 'vect(¦; )'),
                  ('‖u‖', 'norme(¦)'), ('Unitaire', 'unitaire(¦)'), ('Angle', 'angle(¦; ) = [deg]'), ('Projection', 'projection(¦; )'),
                  ('Mixte', 'mixte(¦; ; )'), ('grad', 'gradient(¦; [x; y; z]) ->'), ('div', 'divergence([¦; ; ]; [x; y; z]) ->'),
                  ('rot', 'rotationnel([¦; ; ]; [x; y; z]) ->'), ('Composante', '[¦]')]),
    ('Statistiques', [('Moyenne', 'moyenne(¦)'), ('Médiane', 'mediane(¦)'), ('Écart type', 'ecarttype(¦)'), ('Variance', 'variance(¦)'),
                      ('Somme', 'somme(¦)'), ('Min', 'min(¦)'), ('Max', 'max(¦)'), ('Régr. linéaire', 'reglin(¦; Y)'),
                      ('Régr. poly.', 'regression(¦; Y; 2)'), ('R²', 'r2(¦; Y)'), ('Interpolation', 'interpolation(¦; Y; 1)'),
                      ('Colonne', 'colonne(¦; 1)'), ('Loi normale', 'loi_normale(¦; 0; 1)'), ('Combinaisons', 'binome(¦; )')]),
    ('Grec', [(k, k) for k in 'αβγδεζηθκλμνξρστφχψωΓΔΘΛΣΦΨΩ']),
    ('Unités', [(u, ' [%s]' % u) for u in ('m', 'mm', 'cm', 'km', 'm^2', 'm^3', 'L', 'kg', 'g', 't', 's', 'min', 'h', 'm/s', 'km/h', 'm/s^2', 'g0', 'rad/s',
                                          'tr/min', 'm^3/h', 'kg/m^3', 'N', 'kN',
                                          'kN*m', 'Pa', 'MPa', 'GPa', 'bar', 'J', 'kJ', 'kWh', 'W', 'kW', 'V', 'A', 'mA', 'Ω', 'kΩ', 'F', 'µF',
                                          'H', 'T', 'Hz', 'K', 'mol', 'deg', 'rad', 'N/m', 'W/m/K', 'W/m^2/K', 'J/kg/K', 'Pa*s', 'lx', 'lm')]),
    ('Constantes', [('c (lumière)', 'c := 299792458 [m/s]'), ('g (pesanteur)', 'g := 9.80665 [m/s^2]'), ('h (Planck)', 'h := 6.62607015e-34 [J*s]'),
                    ('k (Boltzmann)', 'k_B := 1.380649e-23 [J/K]'), ('N (Avogadro)', 'N_A := 6.02214076e23 [1/mol]'),
                    ('R (gaz)', 'R_g := 8.314462618 [J/mol/K]'), ('G (gravitation)', 'G := 6.6743e-11 [m^3/kg/s^2]'),
                    ('q (élémentaire)', 'q_e := 1.602176634e-19 [C]'), ('ε₀', 'ε_0 := 8.8541878128e-12 [F/m]'),
                    ('μ₀', 'μ_0 := 1.25663706212e-6 [N/A^2]'), ('σ (Stefan)', 'σ_S := 5.670374419e-8 [W/m^2/K^4]')])]

HELP = [
    ("Premiers pas", """Cliquez n'importe où sur la page : une croix rouge marque le point d'insertion.
• Tapez directement une formule : un bloc de calcul se crée. Entrée valide, Maj+Entrée ajoute une ligne.
• Ctrl+T insère un bloc de texte. Ctrl+Entrée (ou un clic ailleurs) valide, Échap annule.
• Double-cliquez sur un bloc pour le modifier, faites-le glisser pour le déplacer.
• Les poignées bleues redimensionnent le bloc sélectionné.
• Les calculs se lisent de haut en bas puis de gauche à droite : une variable doit être définie avant (au-dessus) son emploi."""),
    ("Écrire un calcul", """a := 5                     définir une variable
f(x) := x^2 + 3x           définir une fonction
f(2) =                     résultat numérique
f(x)/2 ->                  résultat exact (calcul formel)
F*L = [kN*m]               résultat dans l'unité voulue
E = m*c^2                  afficher une formule sans la calculer
c := sqrt(a^2 + 1) =       définir et afficher

Virgule ou point décimal : 3,5 et 3.5 conviennent. Avec une virgule décimale, séparez les arguments par un
point-virgule : f(1,5; 2).
Indice : x_1, F_max.   Lettres grecques : alpha ou α.   Imaginaire : i.   Infini : oo.
Une ligne contenant une commande LaTeX (\\frac, \\sum…) est affichée telle quelle."""),
    ("Fonctions", """Analyse : derivee(f; x), derivee(f; x; 2), f'(x), integrale(f; x), integrale(f; x; a; b), limite(f; x; a),
   limite(f; x; a; "+"), somme(f; k; 1; n), produit(…), taylor(f; x; 0; 5), gradient(f; [x; y])
Équations : resoudre(x^2 = 4; x), resoudre([éq1; éq2]; [x; y]), racine(f; x; départ),
   equadiff(y'' + y = 0; y(x); y(0)=1; y'(0)=0)
Algèbre : simplifier, developper, factoriser, decomposer, remplacer(f; x; valeur)
Transformées : laplace(f; t; s), invlaplace(F; s; t), fourier(f; t; période; n)
Matrices : [[1; 2]; [3; 4]], det, inv, transp, trace, rang, valpropres, vecpropres, scal, vect, norme, A[1; 2]
Statistiques : moyenne, mediane, ecarttype, variance (échantillon, n−1), min, max, somme, cumul, trier
   reglin(X; Y) → [pente; ordonnée], regression(X; Y; degré), r2, correlation, interpolation(X; Y; x)
Usuelles : sin cos tan arcsin arccos arctan sinh cosh tanh exp ln log sqrt abs arrondi plancher plafond
   pgcd ppcm facteurs premier binome gamma erf loi_normale(x; m; s)   n!   20%
Conditions : si(x > 0; x; -x), avec et, ou, non.    Suites : (0; pi/100; pi/2) = (début; pas; fin)   ou   1..10   ou   0..1 : 0,1
Colonnes : juxtaposer(X; sin(X)) place des suites côte à côte
Données : X^2 et sin(X) s'appliquent à chaque valeur ; prodel(X; Y) multiplie terme à terme."""),
    ("Vecteurs", """u := [3; 4]   ou   vec_F := [10; 0; 5] [kN]     (vec_F s'affiche avec une flèche)
u + v, 2*u, u[1] (première composante), norme(u), unitaire(u)
scal(u; v) produit scalaire     vect(u; v) produit vectoriel     mixte(u; v; w)
angle(u; v) = [deg]             projection(u; v) : projection de u sur v
Analyse : gradient(f; [x; y; z]), divergence([P; Q; R]; [x; y; z]), rotationnel([P; Q; R]; [x; y; z])
Un vecteur peut dépendre d'une variable :  r(t) := [cos(t); sin(t); t/5]    v(t) := derivee(r(t); t)

Tracé (Insertion > Graphique) :
• type « Vecteurs » : une ligne par vecteur.  u | u | bleu     ou  A ; u  pour partir du point A.
  Relation de Chasles :  u | u      u ; v | v      u+v | u+v | rouge
• type « Paramétrique » :  r(t)  trace la trajectoire, en 2D ou en 3D
• type « Champ de vecteurs » :  -y ; x
Les vecteurs munis d'unités sont tracés en unités SI (kN → N)."""),
    ("Équations différentielles", """Solution exacte :
   equadiff(y'' + 4y = 0; y(x); y(0)=1; y'(0)=0) ->

Résolution numérique, quand il n'existe pas de solution exacte :
   equadiffnum(équation; fonction; fin de l'intervalle; conditions initiales)
   y(t) := equadiffnum(y'' + sin(y) = 0; y(t); 20; y(0)=1; y'(0)=0)
   y(3) =     y'(3) =     racine(y(t); t; 1,5) =     puis tracez y(t) dans un graphique placé dessous.

Système couplé : la solution est un vecteur.
   S(t) := equadiffnum([x' = x - x*y; y' = x*y - y]; [x(t); y(t)]; 20; x(0)=2; y(0)=1)
   S(5) =     S(5)[1] =
   Graphique « Courbe » : S(t) trace toutes les composantes ;  « Paramétrique » : S(t) trace l'une contre l'autre.

Le calcul part du point des conditions initiales et va jusqu'à la fin indiquée.
Les unités sont converties en SI."""),
    ("Unités", """Mettez l'unité entre crochets après la valeur :  F := 12 [kN]   v := 90 [km/h]   T := 293 [K]   30°
Les unités se simplifient toutes seules ; une addition incohérente (kN + m) est signalée.
Demandez une unité de sortie :  F*L = [kN*m]   (elle est ensuite reprise chaque fois que la variable est affichée)
Couples : une variable nommée Moment… ou Couple… s'affiche en N·m ; pour les autres noms, demandez = [N*m],
   ou choisissez N·m pour tout le document dans Calcul > Format des nombres.
Disponibles : m g s A K mol cd N J W Pa V Ω F H T Wb Hz C L bar eV Wh cal, avec préfixes (µ, m, c, k, M, G…),
   ainsi que min h j t ha deg tr rpm g0 (9,80665 m/s²) atm mmHg mCE in ft yd mi lb psi kgf Nm ch hp kn gal lm lx var Ah cP cSt ppm
Unités composées : écrivez-les directement, ex. [m/s^2], [kg/m^3], [W/m^2/K]
Vos propres unités : menu Calcul > Unités personnalisées, une par ligne, ex.  kgcm2 = 98066,5 Pa
Les températures s'expriment en kelvins. Dans un graphique, les valeurs sont en unités SI."""),
    ("Texte et références", """**gras**   *italique*   __souligné__   ~~barré~~   `code`   ^{exposant}   _{indice}   [[rouge|texte en couleur]]
# Titre 1    ## Titre 2    ### Titre 3    (ajoutez {-} à la fin pour un titre non numéroté)
- puce       1. liste numérotée
$x^2/2$      formule dans le texte (syntaxe CalcuDoc ou LaTeX)
{{F*L = [kN*m]}}   valeur calculée, mise à jour automatiquement
{ref:nom}    numéro d'une équation, d'une figure ou d'un tableau portant cette étiquette
{cite:cle}   renvoi à la bibliographie (une ligne « cle | référence » par entrée)
En-tête et pied de page : {page} {pages} {titre} {auteur} {date}, le signe | sépare gauche, centre et droite."""),
    ("Graphiques", PLOT_HELP + "\n\nTypes : " + ', '.join(PLOT_TYPES) + "\nLes bornes acceptent des expressions : -2*pi, a+1…"),
    ("Tableaux", """Double-cliquez pour ouvrir l'éditeur. Une cellule qui commence par = est une formule :
=A2*B2     =somme(B2:B9)     =moyenne(C2:C5)     =A2*k   (k : variable définie plus haut)
Donnez un nom au tableau (ex. T) pour utiliser ses valeurs dans les calculs : colonne(T; 2), T[1; 3].
La ligne d'en-tête ne compte pas : T[1; 1] est la première ligne de données.
Collez un tableau depuis Excel ou LibreOffice, ou importez un fichier CSV (menu Insertion)."""),
    ("Raccourcis", """Ctrl+M calcul    Ctrl+T texte    Ctrl+G graphique    Ctrl+B tableau    Ctrl+I image
Ctrl+N, Ctrl+O, Ctrl+S    Ctrl+E PDF    Ctrl+P imprimer    Ctrl+Z / Ctrl+Y    Ctrl+C / Ctrl+X / Ctrl+V    Ctrl+D dupliquer
Ctrl+F rechercher et remplacer    F9 recalculer    F1 aide    Ctrl + et Ctrl - (ou Ctrl+molette) zoom
Flèches : déplacer la sélection (Maj : pas de 10)    Suppr : effacer    Entrée : modifier    Tab : bloc suivant
Pendant la saisie d'un texte : Ctrl+B gras, Ctrl+I italique""")]

SEP = None
MENUS = [
    ('Fichier', [('Nouveau', 'Ctrl+N', 'new'), ('Nouveau à partir d’un modèle', '', '@templates'), ('Ouvrir…', 'Ctrl+O', 'open'),
                 ('Documents récents', '', '@recent'), SEP, ('Enregistrer', 'Ctrl+S', 'save'), ('Enregistrer sous…', 'Ctrl+Shift+S', 'save_as'),
                 SEP, ('Exporter en PDF…', 'Ctrl+E', 'export_pdf'), ('Exporter en LaTeX…', '', 'export_latex'),
                 ('Exporter en HTML…', '', 'export_html'), ('Exporter en images PNG…', '', 'export_png'), SEP,
                 ('Imprimer…', 'Ctrl+P', 'print'), ('Mise en page du document…', '', 'doc_settings'), SEP, ('Quitter', 'Ctrl+Q', 'quit')]),
    ('Édition', [('Annuler', 'Ctrl+Z', 'undo'), ('Rétablir', 'Ctrl+Y', 'redo'), SEP, ('Couper', 'Ctrl+X', 'cut'), ('Copier', 'Ctrl+C', 'copy'),
                 ('Coller', 'Ctrl+V', 'paste'), ('Dupliquer', 'Ctrl+D', 'duplicate'), ('Supprimer', 'Delete', 'delete'), SEP,
                 ('Tout sélectionner', 'Ctrl+A', 'select_all'), ('Rechercher et remplacer…', 'Ctrl+F', 'find')]),
    ('Insertion', [('Calcul', 'Ctrl+M', 'ins_math'), ('Texte', 'Ctrl+T', 'ins_text'), ('Titre', '', 'ins_h1'), ('Sous-titre', '', 'ins_h2'), SEP,
                   ('Graphique…', 'Ctrl+G', 'ins_plot'), ('Tableau…', 'Ctrl+B', 'ins_table'), ('Tableau depuis un fichier CSV…', '', 'ins_csv'),
                   ('Image…', 'Ctrl+I', 'ins_image'), ('Matrice…', '', 'ins_matrix'), SEP, ('Ligne', '', 'ins_line'), ('Flèche', '', 'ins_arrow'),
                   ('Rectangle', '', 'ins_rect'), ('Ellipse', '', 'ins_ellipse'), SEP, ('Table des matières', '', 'ins_toc'),
                   ('Bibliographie', '', 'ins_biblio'), ('Saut de page', 'Ctrl+Return', 'page_break')]),
    ('Disposition', [('Aligner sur la marge gauche', '', 'al_left'), ('Centrer dans la page', '', 'al_center'),
                     ('Aligner sur la marge droite', '', 'al_right'), ('Aligner les hauts', '', 'al_top'), ('Répartir verticalement', '', 'al_dist'),
                     ('Même largeur', '', 'al_width'), SEP, ('Ranger en une colonne', '', 'arr1'), ('Ranger en deux colonnes', '', 'arr2'), SEP,
                     ('Mettre au premier plan', '', 'front'), ('Mettre à l’arrière-plan', '', 'back'), SEP,
                     ('Aligner sur la grille', '', '?snap'), ('Repousser les blocs suivants', '', '?push')]),
    ('Calcul', [('Tout recalculer', 'F9', 'recalc'), ('Interrompre le calcul', '', 'stop'), SEP, ('Format des nombres…', '', 'calc_settings'),
                ('Unités personnalisées…', '', 'units')]),
    ('Affichage', [('Agrandir', 'Ctrl++', 'zoom_in'), ('Réduire', 'Ctrl+-', 'zoom_out'), ('Taille réelle', 'Ctrl+0', 'zoom_100'),
                   ('Largeur de page', '', 'zoom_fit'), SEP, ('Grille', '', '?grid')]),
    ('Aide', [('Aide et syntaxe', 'F1', 'help'), ('Ouvrir la démonstration', '', 'demo')]),
    ('À propos', [('À propos de CalcuDoc…', '', 'about')])]
TOOLBAR = [('Nouveau', 'new'), ('Ouvrir', 'open'), ('Enregistrer', 'save'), ('PDF', 'export_pdf'), ('Imprimer', 'print'), SEP, ('↶', 'undo'), ('↷', 'redo'),
           SEP, ('Calcul', 'ins_math'), ('Texte', 'ins_text'), ('Titre', 'ins_h1'), ('Graphique', 'ins_plot'), ('Tableau', 'ins_table'), ('Image', 'ins_image'),
           SEP, ('G', 'fmt_b'), ('I', 'fmt_i'), ('S', 'fmt_u'), ('x²', 'fmt_sup'), ('x₂', 'fmt_sub'), ('$x$', 'fmt_math'), ('Couleur', 'fmt_color'),
           SEP, ('−', 'zoom_out'), ('+', 'zoom_in')]
TIPS = {'undo': 'Annuler', 'redo': 'Rétablir', 'fmt_b': 'Gras', 'fmt_i': 'Italique', 'fmt_u': 'Souligné', 'fmt_sup': 'Exposant', 'fmt_sub': 'Indice',
        'fmt_math': 'Formule dans le texte', 'fmt_color': 'Couleur du texte sélectionné', 'zoom_in': 'Agrandir', 'zoom_out': 'Réduire'}


def untex(s):
    """TeX simple -> texte lisible (panneau des variables)."""
    s = s.replace('{,}', ',').replace(r'^{\circ}', '°').replace(r'\!\cdot\!', '·').replace(r'\cdot', '·').replace(r'\,', ' ').replace(r'\Omega', 'Ω')
    s = re.sub(r'\^\{([^{}]*)\}', lambda m: ''.join(dict(zip('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')).get(c, c) for c in m.group(1)), s)
    for _ in range(4):
        s = re.sub(r'\\d?frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', s)
        s = re.sub(r'\\(?:mathrm|mathit|text)\{([^{}]*)\}', r'\1', s)
    for g, n in GREEK.items():
        s = re.sub(r'\\%s(?![a-zA-Z])' % n, g, s)
    s = s.replace(r'\infty', '∞').replace(r'\sqrt', '√').replace(r'\left', '').replace(r'\right', '').replace(r'\ ', ' ')
    return re.sub(r'\s+', ' ', re.sub(r'\\([a-z]+)', r'\1', s).replace('{', '').replace('}', '')).strip()


def show_name(n):
    head, sep, tail = n.partition('_')
    return {v: k for k, v in GREEK.items()}.get(head, head) + sep + tail


def describe(v, st, unit=None):
    if isinstance(v, FuncDef):
        return 'fonction(%s)' % ', '.join(v.params)
    if is_mat(v):
        return ('vecteur, %d valeurs' % len(v)) if min(v.shape) == 1 else 'matrice %d × %d' % v.shape
    try:
        s = untex(boxes_plain_tex(value_boxes(v, st, True, *(unit or (None, None)))))
        return s if len(s) < 60 else s[:57] + '…'
    except Exception:
        return str(v)[:60]


class AppLogic:
    """Actions communes aux deux interfaces. Les méthodes ui_* sont fournies par chaque interface."""

    def init_logic(self):
        self.doc = Document()
        self.engine = Engine()
        self.sel, self.path, self.dirty = [], None, False
        self.undo_stack, self.redo_stack = [], []
        self.undo_tag = (None, 0)
        ml, mt = self.doc.margins()[:2]
        self.cursor = (ml, mt)
        self.zoom = 1.0
        self.thread = None
        self.pending = False
        self.calc_out = None
        self.arrange_after = 0
        self.editing = None            # identifiant du bloc en cours de saisie
        self.edit_new = False
        self.drag = None
        self.variables = []
        self.config = {'recent': []}
        try:
            with open(os.path.join(CONFIG_DIR, 'config.json'), encoding='utf-8') as f:
                self.config.update(json.load(f))
        except (OSError, ValueError):
            pass
        self.recovery = os.path.join(CONFIG_DIR, 'recuperation-%d%s' % (os.getpid(), FILE_EXT))
        self.last_auto = time.time()

    # ------------------------------------------------------------ calcul ---
    def start_calc(self):
        if self.thread:
            self.pending = True
            return
        regs, st = copy.deepcopy(self.doc.ordered()), dict(self.doc.st)
        self.pending = False
        self.calc_out = None

        def work():
            for _ in range(5):
                try:
                    out, env = self.engine.run(regs, st)
                    names = [(show_name(k), describe(v[0], st, self.engine.display_unit(self.engine.pref_name(k), v[0]))) for k, v in env.items()]
                    self.calc_out = (out, names)
                    return
                except CalcInterrupt:
                    continue
                except Exception:
                    traceback.print_exc()
                    self.calc_out = ({}, [])
                    return
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()
        self.thread.join(.05)          # les petits calculs s'affichent sans attendre
        self.poll_calc()

    def poll_calc(self):
        """Appelée régulièrement par l'interface."""
        t = self.thread
        if t:
            cur = self.engine.current
            if t.is_alive():
                if cur and time.time() - cur > .4:
                    self.ui_status("Calcul en cours… (menu Calcul > Interrompre)")
                if cur and time.time() - cur > CALC_TIMEOUT:
                    self.interrupt()
                return
            self.thread = None
            if self.calc_out:
                out, self.variables = self.calc_out
                old = {k: dict(x=v['x'], y=v['y'], w=v['w'], h=v['h']) for k, v in self.doc.lay.items()}
                self.doc.results = out
                self.doc.layout()
                if self.arrange_after:
                    self.doc.arrange(self.arrange_after)
                    self.arrange_after = 0
                elif self.doc.st['push'] and not self.drag:
                    self.doc.push(old)
                errs = sum(1 for o in out.values() for l in o.get('lines', []) if l['err'])
                self.ui_status("Prêt" if not errs else "%d erreur%s de calcul" % (errs, 's' if errs > 1 else ''))
                self.ui_redraw()
                self.ui_panels()
            if self.pending:
                self.start_calc()
        elif time.time() - self.last_auto > 60:
            self.last_auto = time.time()
            self.autosave()

    def interrupt(self):
        t = self.thread
        if t and t.is_alive() and self.engine.current:
            ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(t.ident), ctypes.py_object(CalcInterrupt))

    def changed(self, calc=True):
        self.dirty = True
        old = {k: dict(x=v['x'], y=v['y'], w=v['w'], h=v['h']) for k, v in self.doc.lay.items()}
        self.doc.layout()
        if self.doc.st['push'] and not self.drag and calc:
            self.doc.push(old)
        self.ui_redraw()
        self.ui_title()
        if calc:
            self.start_calc()

    # -------------------------------------------------------- historique ---
    def snap(self):
        return json.dumps([self.doc.regions, self.doc.st])

    def checkpoint(self, tag=None, state=None):
        """Mémorise l'état avant modification ; tag regroupe les changements répétés d'un même réglage."""
        now = time.time()
        if tag and tag == self.undo_tag[0] and now - self.undo_tag[1] < 2:
            self.undo_tag = (tag, now)
            return
        self.undo_tag = (tag, now)
        self.undo_stack.append(state or self.snap())
        del self.undo_stack[:-200]
        self.redo_stack.clear()

    def restore(self, s):
        self.doc.regions, self.doc.st = json.loads(s)
        self.sel = [i for i in self.sel if self.doc.get(i)]
        self.undo_tag = (None, 0)
        self.doc.lay = {}
        self.doc.st.setdefault('units', '')
        self.refresh_palette()
        self.changed()
        self.ui_panels()

    def do_undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.snap())
            self.restore(self.undo_stack.pop())

    def do_redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.snap())
            self.restore(self.redo_stack.pop())

    # ---------------------------------------------------------- fichiers ---
    def set_doc(self, doc, path=None, arrange=0):
        self.doc, self.path = doc, path
        if path is None and not doc.st['units']:
            doc.st['units'] = self.config.get('units', '')
        self.refresh_palette()
        self.sel, self.dirty = [], False
        self.undo_stack, self.redo_stack = [], []
        ml, mt = doc.margins()[:2]
        self.cursor = (ml, mt)
        self.arrange_after = arrange
        doc.layout()
        self.ui_redraw()
        self.ui_title()
        self.ui_panels()
        self.ui_show(0, 0)
        self.start_calc()

    def confirm_close(self):
        self.ui_commit()
        if not self.dirty:
            return True
        a = self.ui_ask("Enregistrer les modifications de « %s » ?" % self.doc_name())
        return self.do_save() if a else a is False

    def doc_name(self):
        return os.path.basename(self.path) if self.path else 'Sans titre'

    def do_new(self):
        if self.confirm_close():
            self.set_doc(Document())

    def new_from(self, name):
        if self.confirm_close():
            self.set_doc(template(name), None, 1)

    def do_demo(self):
        self.new_from('Démonstration')

    def do_open(self):
        if self.confirm_close():
            p = self.ui_open("Ouvrir un document", DOC_TYPES)
            if p:
                self.load(p)

    def load(self, p):
        try:
            with open(p, encoding='utf-8') as f:
                d = Document.from_json(f.read())
        except Exception as e:
            self.ui_error("Impossible d'ouvrir ce fichier.\n%s" % e)
            return False
        self.set_doc(d, p)
        self.add_recent(p)
        return True

    def add_recent(self, p):
        p = os.path.abspath(p)
        self.config['recent'] = [p] + [x for x in self.config['recent'] if x != p][:9]
        self.save_config()
        self.ui_recent()

    def save_config(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            with open(os.path.join(CONFIG_DIR, 'config.json'), 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=1)
        except OSError:
            pass

    @staticmethod
    def write(p, s):
        """Écriture sûre : l'ancien fichier n'est remplacé qu'une fois le nouveau complet."""
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(s)
        os.replace(tmp, p)

    def do_save(self):
        self.ui_commit()
        if not self.path:
            return self.do_save_as()
        try:
            self.write(self.path, self.doc.to_json())
        except OSError as e:
            self.ui_error("Enregistrement impossible.\n%s" % e)
            return False
        self.dirty = False
        self.drop_recovery()
        self.ui_title()
        self.ui_status("Document enregistré")
        self.add_recent(self.path)
        return True

    def do_save_as(self):
        self.ui_commit()
        p = self.ui_save("Enregistrer sous", DOC_TYPES, FILE_EXT, self.default_name(FILE_EXT))
        if not p:
            return False
        self.path = p
        return self.do_save()

    def default_name(self, ext):
        base = os.path.splitext(os.path.basename(self.path))[0] if self.path else \
            re.sub(r'[^\w -]', '', self.doc.st['title']) or 'document'
        return base + ext

    def autosave(self):
        if self.dirty:
            try:
                os.makedirs(CONFIG_DIR, exist_ok=True)
                self.write(self.recovery, self.doc.to_json())
            except OSError:
                pass

    def drop_recovery(self):
        try:
            os.remove(self.recovery)
        except OSError:
            pass

    def offer_recovery(self):
        """Propose de reprendre un travail non enregistré après un arrêt brutal."""
        try:
            files = [os.path.join(CONFIG_DIR, f) for f in os.listdir(CONFIG_DIR) if f.startswith('recuperation-')]
        except OSError:
            return
        for p in files:
            if time.time() - os.path.getmtime(p) < 180:           # sans doute une autre fenêtre encore ouverte
                continue
            if self.ui_ask("Un travail non enregistré a été retrouvé. Le récupérer ?"):
                if self.load(p):
                    self.path, self.dirty = None, True
                    self.config['recent'] = [x for x in self.config['recent'] if x != os.path.abspath(p)]
                    self.save_config()
                    self.ui_recent()
                    self.ui_title()
                    self.autosave()
                else:
                    continue
            try:
                os.remove(p)
            except OSError:
                pass
            return

    def wait_calc(self):
        """Attend la fin du calcul avant un export."""
        self.ui_commit()
        t0 = time.time()
        while self.thread and time.time() - t0 < CALC_TIMEOUT * 4:
            self.poll_calc()
            time.sleep(.02)

    def printable(self):
        """Document débarrassé des blocs masqués à l'impression."""
        self.wait_calc()
        d = copy.copy(self.doc)
        if any(r.get('hide') for r in d.regions):
            d.regions = [r for r in copy.deepcopy(d.regions) if not r.get('hide')]
            d.layout()
        return d

    def export(self, what, types, ext, fn):
        self.ui_commit()
        p = self.ui_save(what, types, ext, self.default_name(ext))
        if not p:
            return
        self.ui_status("Export en cours…")
        try:
            fn(self.printable(), p)
        except Exception as e:
            traceback.print_exc()
            self.ui_error("Export impossible.\n%s" % e)
            return
        self.ui_status("Exporté : " + os.path.basename(p))
        return p

    def do_export_pdf(self):
        p = self.export("Exporter en PDF", [("PDF", "*.pdf")], '.pdf', lambda d, p: d.export_pdf(p))
        if p and self.ui_ask("PDF créé. L'ouvrir maintenant ?"):
            open_file(p)

    def do_export_html(self):
        self.export("Exporter en HTML", [("Page web", "*.html")], '.html', lambda d, p: d.export_html(p))

    def do_export_latex(self):
        self.export("Exporter en LaTeX", [("LaTeX", "*.tex")], '.tex', lambda d, p: d.export_latex(p))

    def do_export_png(self):
        self.export("Exporter en images", [("Image PNG", "*.png")], '.png', lambda d, p: d.export_png(p))

    def do_doc_settings(self):
        self.edit_settings("Mise en page du document", DOC_FIELDS)

    def do_calc_settings(self):
        self.edit_settings("Format des nombres", CALC_FIELDS)

    def do_units(self):
        """Unités propres au document, proposées aussi aux nouveaux documents si on le souhaite."""
        self.ui_commit()
        v = {'units': self.doc.st['units'], 'keep': True}
        while True:
            v = self.ui_form("Unités personnalisées", [('units', 'Une unité par ligne', 'multi'),
                                                       ('keep', 'Proposer aussi ces unités dans les nouveaux documents', 'bool')], v, UNITS_HELP)
            if not v:
                return
            errors = custom_units(v['units'])[2]
            if not errors:
                break
            self.ui_error("À corriger :\n" + '\n'.join('• ' + e for e in errors))
        if v['keep']:
            self.config['units'] = v['units']
            self.save_config()
        if v['units'] != self.doc.st['units']:
            self.checkpoint()
            self.doc.st['units'] = v['units']
            self.doc._cache.clear()
            self.changed()
            self.refresh_palette()
        self.ui_status("Unités enregistrées : elles s'utilisent entre crochets, comme les autres")

    def palette_items(self, name):
        items = dict(PALETTES)[name]
        if name == 'Unités':
            items = [(u, ' [%s]' % u) for u in apply_units(self.doc.st['units'])] + items
        return items

    def refresh_palette(self):
        if self.doc.st['units'] != getattr(self, '_pal_units', ''):
            self._pal_units = self.doc.st['units']
            self.ui_palette()

    def edit_settings(self, title, fields):
        self.ui_commit()
        v = self.ui_form(title, fields, self.doc.st)
        if not v:
            return
        v = {**self.doc.st, **v}
        W, H = PAGE_FORMATS[v['format']]
        if v['orient'] == 'Paysage':
            W, H = H, W
        if min(v[k] for k in ('ml', 'mr', 'mt', 'mb')) < 0 or v['ml'] + v['mr'] > W - 40 or v['mt'] + v['mb'] > H - 40:
            self.ui_error("Marges trop grandes pour ce format de page.")
            return
        v['size'] = min(72, max(4, v['size']))
        v['digits'] = min(15, max(1, int(v['digits'])))
        v['linesp'] = min(4, max(.8, v['linesp']))
        self.checkpoint()
        self.doc.st = v
        self.changed()
        self.ui_panels()

    # --------------------------------------------------------- insertion ---
    def insert(self, kind, edit=True, **kw):
        self.ui_commit()
        st = self.snap()
        x, y = self.cursor
        if self.doc.st['snap']:
            ml = self.doc.margins()[0]
            x = ml if abs(x - ml) < 8 else round(x / 5) * 5
        r = new_region(kind, x, y, **kw)
        W = self.doc.page_size()[0]
        if kind in ('plot', 'table', 'image') and r['x'] + r['w'] > W - 10:
            r['x'] = max(0.0, W - self.doc.margins()[2] - r['w'])
        self.doc.regions.append(r)
        self.sel = [r['id']]
        self.pre_insert = st
        if edit and kind in ('text', 'math', 'biblio'):
            self.edit_new = True
            self.doc.layout()
            self.ui_redraw()
            self.begin_edit(r['id'])
        else:
            self.checkpoint(state=st)
            self.changed()
            self.after_block(r['id'])
            self.ui_panels()
        return r

    def after_block(self, rid):
        l = self.doc.lay.get(rid)
        if l:
            self.cursor = (l['x'], self.doc.flow_y(l['y'] + l['h'] + 6))

    def begin_edit(self, rid):
        r = self.doc.get(rid)
        if not r:
            return
        self.sel = [rid]
        if r['kind'] in ('text', 'math', 'biblio'):
            self.editing = rid
            self.ui_edit(r, r['src'] if r['kind'] == 'math' else r['text'])
        elif r['kind'] == 'table':
            v = self.ui_table(copy.deepcopy(r['cells']))
            if v is not None and v != r['cells']:
                self.checkpoint()
                r['cells'] = v
                self.changed()
        elif r['kind'] in PROPS:
            v = self.ui_form(KIND_NAMES[r['kind']], PROPS[r['kind']] + [f for f in F_COMMON if f[0] not in 'xy'], r,
                             PLOT_HELP if r['kind'] == 'plot' else '')
            if v:
                self.checkpoint()
                r.update(v)
                self.sane(r)
                self.changed()
                self.ui_panels()

    def finish_edit(self, text):
        """Fin de saisie ; text = None pour annuler."""
        rid, new = self.editing, self.edit_new
        self.editing, self.edit_new = None, False
        r = self.doc.get(rid)
        if not r:
            return
        key = 'src' if r['kind'] == 'math' else 'text'
        text = None if text is None else text.rstrip()
        if (text is None and new) or text == '':
            if not new:
                self.checkpoint()
            self.doc.regions.remove(r)
            self.sel = []
            self.changed()
        elif text is not None and text != r[key]:
            self.checkpoint(state=self.pre_insert if new else None)
            r[key] = text
            self.changed()
        else:
            self.ui_redraw()
        if new and self.doc.get(rid):
            self.sel = []
            self.after_block(rid)
            self.ui_redraw()
        self.ui_panels()

    @staticmethod
    def sane(r):
        for k, lo, hi in (('w', 0, 3000), ('h', 0 if r['kind'] != 'shape' else -3000, 3000), ('size', 0, 200), ('pad', 0, 100), ('lw', .1, 40), ('lwidth', .1, 20), ('msize', .5, 40),
                          ('x', -50, 3000), ('y', 0, 1e7), ('depth', 1, 3)):
            if k in r:
                r[k] = min(hi, max(lo, r[k]))
        if r['kind'] in ('plot', 'image'):
            r['w'], r['h'] = max(30, r['w']), max(20, r['h'])

    def set_prop(self, key, value):
        """Modification depuis le panneau des propriétés (toute la sélection du même type)."""
        rs = [self.doc.get(i) for i in self.sel]
        rs = [r for r in rs if r and key in r and r[key] != value]
        if rs:
            self.checkpoint('prop-' + key)
            for r in rs:
                r[key] = value
                self.sane(r)
            self.changed()

    def do_ins_math(self):
        self.insert('math')

    def do_ins_text(self):
        self.insert('text')

    def do_ins_h1(self):
        self.insert('text', style='Titre 1')

    def do_ins_h2(self):
        self.insert('text', style='Titre 2')

    def do_ins_plot(self):
        self.ui_commit()
        v = self.ui_form("Nouveau graphique", F_PLOT + F_CAP + F_WH, new_region('plot', 0, 0), PLOT_HELP)
        if v:
            r = self.insert('plot', **v)
            self.sane(r)

    def do_ins_table(self):
        self.ui_commit()
        v = self.ui_form("Nouveau tableau", [('r', 'Lignes', 'num'), ('c', 'Colonnes', 'num'), ('header', "Ligne d'en-tête", 'bool')],
                         {'r': 4, 'c': 3, 'header': True})
        if not v:
            return
        nr, nc = min(200, max(1, int(v['r']))), min(26, max(1, int(v['c'])))
        cells = self.ui_table([[''] * nc for _ in range(nr)])
        if cells is not None:
            self.insert('table', cells=cells, header=v['header'], w=min(self.content_width(), 90.0 * len(cells[0])))

    def content_width(self):
        ml, _, mr, _ = self.doc.margins()
        return self.doc.page_size()[0] - ml - mr

    def do_ins_csv(self):
        p = self.ui_open("Importer un fichier CSV", [("Fichiers texte", "*.csv *.tsv *.txt"), ("Tous les fichiers", "*.*")])
        if not p:
            return
        try:
            raw = open(p, 'rb').read()
            try:
                s = raw.decode('utf-8-sig')
            except UnicodeDecodeError:
                s = raw.decode('cp1252', 'replace')
            first = s.split('\n', 1)[0]
            delim = max(';\t,', key=first.count)
            cells = [row for row in csv.reader(io.StringIO(s), delimiter=delim) if any(c.strip() for c in row)][:1000]
            nc = min(26, max(len(r) for r in cells))
        except Exception as e:
            self.ui_error("Import impossible : fichier vide ou illisible.\n%s" % e)
            return
        # les textes importés ne doivent pas être pris pour des formules
        cells = [[("'" + c if c.startswith('=') else c) for c in (r + [''] * nc)[:nc]] for r in cells]
        self.insert('table', cells=cells, w=min(self.content_width(), 80.0 * nc),
                    header=any(c.strip() and parse_number(c) is None for c in cells[0]))

    def do_ins_image(self):
        p = self.ui_open("Insérer une image", IMG_TYPES)
        if p:
            try:
                with open(p, 'rb') as f:
                    self.insert_image(f.read())
            except Exception:
                self.ui_error("Cette image ne peut pas être lue.")

    def insert_image(self, data):
        from PIL import ImageOps
        im = Image.open(io.BytesIO(data))
        fmt, orient = im.format, im.getexif().get(274, 1)
        w, h = im.size
        if fmt not in ('PNG', 'JPEG') or max(w, h) > 3000 or orient != 1 or im.mode == 'CMYK':
            im = ImageOps.exif_transpose(im)
            im.thumbnail((3000, 3000))
            w, h = im.size
            b = io.BytesIO()
            photo = fmt == 'JPEG'
            im.convert('RGB' if photo else 'RGBA').save(b, 'JPEG' if photo else 'PNG', **({'quality': 92} if photo else {}))
            data = b.getvalue()
        k = min(.75, self.content_width() / w, 380 / h)
        self.insert('image', asset=self.doc.add_asset(data), w=round(w * k, 1), h=round(h * k, 1))

    def do_ins_matrix(self):
        v = self.ui_form("Matrice", [('r', 'Lignes', 'num'), ('c', 'Colonnes', 'num'), ('v', 'Valeur initiale', 'text')], {'r': 3, 'c': 3, 'v': '0'})
        if v:
            nr, nc = min(30, max(1, int(v['r']))), min(30, max(1, int(v['c'])))
            self.do_insert_text('[%s]' % '; '.join('[%s]' % '; '.join([v['v'] or '0'] * nc) for _ in range(nr)))

    def do_insert_text(self, s):
        """Insertion depuis la palette : dans la saisie en cours, sinon dans un nouveau calcul."""
        if not self.editing:
            r = self.doc.get(self.sel[0]) if len(self.sel) == 1 else None
            if r and r['kind'] == 'math':
                self.begin_edit(r['id'])
            else:
                self.insert('math')
        self.ui_insert(s)

    def _shape(self, shape, w, h):
        self.insert('shape', shape=shape, w=w, h=h)

    def do_ins_line(self):
        self._shape('Ligne', 200.0, 0.0)

    def do_ins_arrow(self):
        self._shape('Flèche', 120.0, 0.0)

    def do_ins_rect(self):
        self._shape('Rectangle', 160.0, 80.0)

    def do_ins_ellipse(self):
        self._shape('Ellipse', 140.0, 80.0)

    def do_ins_toc(self):
        self.insert('toc')

    def do_ins_biblio(self):
        self.insert('biblio', edit=False, text="cle1 | Auteur, *Titre*, Éditeur, année.")

    def do_page_break(self):
        self.ui_commit()
        H = self.doc.page_size()[1]
        y = self.cursor[1]
        below = [r for r in self.doc.regions if r['y'] >= y - 2]
        top = (y // H + 1) * H + self.doc.margins()[1]
        if below:
            self.checkpoint()
            d = top - min(r['y'] for r in below)
            for r in below:
                r['y'] += d
            self.changed()
        self.cursor = (self.doc.margins()[0], top)
        self.ui_redraw()
        self.ui_show(*self.cursor)

    # ----------------------------------------------------------- édition ---
    def selected(self):
        return [r for r in self.doc.regions if r['id'] in self.sel]

    def do_copy(self):
        rs = self.selected()
        if rs:
            ass = {r['asset']: base64.b64encode(self.doc.assets[r['asset']]).decode() for r in rs if r.get('asset') in self.doc.assets}
            self.ui_set_clip(CLIP_TAG + json.dumps({'regions': rs, 'assets': ass}, ensure_ascii=False))

    def do_cut(self):
        self.do_copy()
        self.do_delete()

    def do_delete(self):
        if self.sel:
            self.checkpoint()
            self.doc.regions = [r for r in self.doc.regions if r['id'] not in self.sel]
            self.sel = []
            self.changed()
            self.ui_panels()

    def do_paste(self):
        s = self.ui_get_clip()
        if s and s.startswith(CLIP_TAG):
            try:
                d = json.loads(s[len(CLIP_TAG):])
                self.add_copies(d['regions'], {k: base64.b64decode(v) for k, v in d['assets'].items()}, *self.cursor)
            except (ValueError, KeyError, TypeError):
                self.ui_error("Le contenu du presse-papiers n'est pas lisible.")
            return
        img = None if s else self.ui_clip_image()
        if img:
            self.insert_image(img)
        elif s and '\t' in s:
            cells = [ln.split('\t') for ln in s.rstrip('\r\n').replace('\r', '').split('\n')]
            nc = min(26, max(len(r) for r in cells))
            self.insert('table', cells=[(r + [''] * nc)[:nc] for r in cells], w=min(self.content_width(), 80.0 * nc))
        elif s and s.strip():
            self.insert('text', edit=False, text=s.replace('\r', '').strip('\n'))

    def add_copies(self, regs, assets, x, y):
        if not regs:
            return
        self.checkpoint()
        self.doc.assets.update(assets)
        x0, y0 = min(r['x'] for r in regs), min(r['y'] for r in regs)
        self.sel = []
        for r in regs:
            if r.get('kind') in KIND_NAMES:
                n = new_region(r['kind'], x + r['x'] - x0, y + r['y'] - y0, **{k: v for k, v in r.items() if k not in ('kind', 'id', 'x', 'y')})
                self.doc.regions.append(n)
                self.sel.append(n['id'])
        self.changed()
        b = [self.doc.lay[i] for i in self.sel]
        self.cursor = (x, max(l['y'] + l['h'] for l in b) + 6)
        self.ui_panels()

    def do_duplicate(self):
        rs = copy.deepcopy(self.selected())
        if rs:
            b = max(self.doc.lay[r['id']]['y'] + self.doc.lay[r['id']]['h'] for r in rs)
            self.add_copies(rs, {}, min(r['x'] for r in rs), b + 8)

    def do_select_all(self):
        self.sel = [r['id'] for r in self.doc.regions]
        self.ui_redraw()
        self.ui_panels()

    def do_find(self):
        self.ui_commit()
        v = self.ui_form("Rechercher et remplacer", [('find', 'Rechercher', 'text'), ('repl', 'Remplacer par', 'text'),
                                                     ('case', 'Respecter la casse', 'bool'), ('all', 'Tout remplacer', 'bool')],
                         getattr(self, 'last_find', {'find': '', 'repl': '', 'case': False, 'all': False}))
        if not v or not v['find']:
            return
        self.last_find = v
        rx = re.compile(re.escape(v['find']), 0 if v['case'] else re.I)
        keys = ('src', 'text', 'caption', 'title', 'curves', 'xlabel', 'ylabel')

        def texts(r):
            return [r[k] for k in keys if isinstance(r.get(k), str)] + [c for row in r.get('cells', []) for c in row]
        hits = [r for r in self.doc.ordered() if any(rx.search(t) for t in texts(r))]
        if not hits:
            self.ui_info("« %s » est introuvable." % v['find'])
            return
        if v['all']:
            self.checkpoint()
            n = 0
            for r in hits:
                for k in keys:
                    if isinstance(r.get(k), str):
                        r[k], c = rx.subn(lambda m: v['repl'], r[k])
                        n += c
                if 'cells' in r:
                    for row in r['cells']:
                        for j, cell in enumerate(row):
                            row[j], c = rx.subn(lambda m: v['repl'], cell)
                            n += c
            self.changed()
            self.ui_info("%d remplacement%s." % (n, 's' if n > 1 else ''))
            return
        cur = self.sel[0] if self.sel else None
        ids = [r['id'] for r in hits]
        nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0]
        self.goto(nxt)
        self.ui_status("%d bloc%s contien%s « %s »" % (len(ids), 's' * (len(ids) > 1), 'nen' * (len(ids) > 1) + 't', v['find']))

    def goto(self, rid):
        self.ui_commit()
        l = self.doc.lay.get(rid)
        if l:
            self.sel = [rid]
            self.ui_redraw()
            self.ui_show(l['x'], l['y'])
            self.ui_panels()

    # ------------------------------------------------------- disposition ---
    def _align(self, fn):
        rs = [r for r in self.selected() if r['id'] in self.doc.lay]
        if not rs:
            self.ui_status("Sélectionnez d'abord un ou plusieurs blocs")
            return
        self.checkpoint()
        fn(rs, self.doc.lay)
        self.changed()

    def do_al_left(self):
        self._align(lambda rs, L: [r.update(x=self.doc.margins()[0]) for r in rs])

    def do_al_center(self):
        ml = self.doc.margins()[0]
        self._align(lambda rs, L: [r.update(x=ml + (self.content_width() - L[r['id']]['w']) / 2) for r in rs])

    def do_al_right(self):
        ml = self.doc.margins()[0]
        self._align(lambda rs, L: [r.update(x=ml + self.content_width() - L[r['id']]['w']) for r in rs])

    def do_al_top(self):
        self._align(lambda rs, L: [r.update(y=y) for y in [min(q['y'] for q in rs)] for r in rs])

    def do_al_width(self):
        self._align(lambda rs, L: [r.update(w=w) for w in [max(L[q['id']]['w'] for q in rs)] for r in rs])

    def do_al_dist(self):
        def f(rs, L):
            rs = sorted(rs, key=lambda r: r['y'])
            if len(rs) < 3:
                return
            free = L[rs[-1]['id']]['y'] - rs[0]['y'] - sum(L[r['id']]['h'] for r in rs[:-1])
            y = rs[0]['y']
            for r in rs[:-1]:
                r['y'] = y
                y += L[r['id']]['h'] + free / (len(rs) - 1)
        self._align(f)

    def _arrange(self, n):
        self.ui_commit()
        self.checkpoint()
        self.doc.arrange(n, self.sel if len(self.sel) > 1 else None)
        self.doc.lay = {}
        self.changed()

    def do_arr1(self):
        self._arrange(1)

    def do_arr2(self):
        self._arrange(2)

    def _order(self, front):
        if self.sel:
            self.checkpoint()
            s = self.selected()
            o = [r for r in self.doc.regions if r['id'] not in self.sel]
            self.doc.regions = o + s if front else s + o
            self.changed()

    def do_front(self):
        self._order(True)

    def do_back(self):
        self._order(False)

    def toggle(self, key):
        self.doc.st[key] = not self.doc.st[key]
        self.dirty = True
        self.ui_redraw()

    def do_recalc(self):
        self.ui_commit()
        if not self.thread:
            self.engine.cache.clear()
        self.start_calc()

    def do_stop(self):
        self.interrupt()

    def nudge(self, dx, dy):
        rs = self.selected()
        if rs:
            self.checkpoint('nudge')
            for r in rs:
                r['x'] += dx
                r['y'] = max(0, r['y'] + dy)
            self.drag = True                 # pas de repoussement automatique pendant un déplacement manuel
            self.changed(False)
            self.drag = None
            self.start_calc()

    def select_next(self):
        o = [r['id'] for r in self.doc.ordered()]
        if o:
            self.goto(o[(o.index(self.sel[0]) + 1) % len(o)] if self.sel and self.sel[0] in o else o[0])

    # ------------------------------------------------------ zoom et texte ---
    def set_zoom(self, z):
        self.zoom = min(4.0, max(.3, z))
        self.ui_commit()
        self.ui_redraw()

    def do_zoom_in(self):
        self.set_zoom(self.zoom * 1.15)

    def do_zoom_out(self):
        self.set_zoom(self.zoom / 1.15)

    def do_zoom_100(self):
        self.set_zoom(1.0)

    def do_zoom_fit(self):
        self.set_zoom((self.ui_view_width() - 40) / (self.doc.page_size()[0] * self.ui_base()))

    def _fmt(self, a, b):
        if not self.editing and len(self.sel) == 1 and self.doc.get(self.sel[0])['kind'] == 'text':
            self.begin_edit(self.sel[0])
        if self.editing:
            self.ui_wrap(a, b)
        else:
            self.ui_status("Ouvrez d'abord un bloc de texte (double-clic), puis sélectionnez les mots à mettre en forme")

    def do_fmt_b(self):
        self._fmt('**', '**')

    def do_fmt_i(self):
        self._fmt('*', '*')

    def do_fmt_u(self):
        self._fmt('__', '__')

    def do_fmt_sup(self):
        self._fmt('^{', '}')

    def do_fmt_sub(self):
        self._fmt('_{', '}')

    def do_fmt_math(self):
        self._fmt('$', '$')

    def do_fmt_color(self):
        if self.editing:
            c = self.ui_color('#c62828')
            if c:
                self._fmt('[[%s|' % c, ']]')
        else:
            self._fmt('', '')

    def run(self, action):
        """Exécute une action de menu ou de barre d'outils."""
        if action not in ('fmt_b', 'fmt_i', 'fmt_u', 'fmt_sup', 'fmt_sub', 'fmt_math', 'fmt_color', 'ins_matrix') and self.editing:
            self.ui_commit()
        getattr(self, 'do_' + action)()

    # ------------------------------------------------- souris (en points) ---
    def hit(self, x, y):
        tol = 3 / self.zoom
        for shapes in (False, True):
            for r in reversed(self.doc.regions):
                l = self.doc.lay.get(r['id'])
                if l and (r['kind'] == 'shape') == shapes and l['x'] - tol <= x <= l['x'] + l['w'] + tol and \
                        l['y'] - tol <= y <= l['y'] + l['h'] + tol:
                    if shapes and r['shape'] in ('Rectangle', 'Ellipse') and not r['fill'] and \
                            l['x'] + 6 < x < l['x'] + l['w'] - 6 and l['y'] + 6 < y < l['y'] + l['h'] - 6:
                        continue              # l'intérieur d'une forme vide reste cliquable
                    return r
        return None

    def handles(self):
        """Poignées du bloc sélectionné : [(nom, x, y)]"""
        if len(self.sel) != 1 or self.sel[0] not in self.doc.lay:
            return []
        l, r = self.doc.lay[self.sel[0]], self.doc.get(self.sel[0])
        x1, y1 = l['x'] + l['w'], l['y'] + l['h']
        out = [('e', x1, l['y'] + l['h'] / 2)]
        if r['kind'] in ('plot', 'image', 'shape'):
            out += [('s', l['x'] + l['w'] / 2, y1), ('se', x1, y1)]
        return out

    def press(self, x, y, add=False):
        self.ui_commit()
        t = 6 / self.zoom
        for name, hx, hy in self.handles():
            if abs(x - hx) <= t and abs(y - hy) <= t:
                r = self.doc.get(self.sel[0])
                self.drag = {'mode': name, 'x': x, 'y': y, 'state': self.snap(), 'moved': False,
                             'orig': {r['id']: (r['x'], r['y'], r.get('w') or self.doc.lay[r['id']]['w'], r.get('h', 0))}}
                return
        r = self.hit(x, y)
        if r:
            if add:
                self.sel = [i for i in self.sel if i != r['id']] if r['id'] in self.sel else self.sel + [r['id']]
            elif r['id'] not in self.sel:
                self.sel = [r['id']]
            self.drag = {'mode': 'move', 'x': x, 'y': y, 'state': self.snap(), 'moved': False,
                         'orig': {q['id']: (q['x'], q['y'], 0, 0) for q in self.selected()}}
        else:
            if not add:
                self.sel = []
            self.cursor = (max(0, x), max(0, y))
            self.drag = {'mode': 'band', 'x': x, 'y': y, 'x1': x, 'y1': y, 'moved': False, 'base': list(self.sel)}
        self.ui_redraw(False)
        self.ui_panels()

    def motion(self, x, y, keep=False):
        d = self.drag
        if not isinstance(d, dict):
            return
        dx, dy = x - d['x'], y - d['y']
        if not d['moved'] and abs(dx) + abs(dy) < 3 / self.zoom:
            return
        d['moved'] = True
        if d['mode'] == 'band':
            d['x1'], d['y1'] = x, y
            a, b, c, e = min(x, d['x']), min(y, d['y']), max(x, d['x']), max(y, d['y'])
            self.sel = d['base'] + [k for k, l in self.doc.lay.items() if k not in d['base'] and l['x'] < c and l['x'] + l['w'] > a and
                                    l['y'] < e and l['y'] + l['h'] > b]
            self.ui_redraw(False)
            return
        snap = self.doc.st['snap']
        ml = self.doc.margins()[0]
        if d['mode'] == 'move':
            first = next(iter(d['orig'].values()))
            if snap:
                nx, ny = round((first[0] + dx) / 5) * 5, round((first[1] + dy) / 5) * 5
                if abs(first[0] + dx - ml) < 6:
                    nx = ml
                dx, dy = nx - first[0], ny - first[1]
            for k, (ox, oy, _, _) in d['orig'].items():
                r = self.doc.get(k)
                r['x'], r['y'] = ox + dx, max(0.0, oy + dy)
        else:
            (k, (ox, oy, ow, oh)), = d['orig'].items()
            r = self.doc.get(k)
            w, h = ow + dx, oh + dy
            if snap:
                w, h = round(w / 5) * 5, round(h / 5) * 5
            line = r['kind'] == 'shape' and r['shape'] in ('Ligne', 'Flèche')
            if 'e' in d['mode']:
                r['w'] = float(max(5 if r['kind'] == 'shape' else 30, w))
            if 's' in d['mode']:
                r['h'] = float(h if line else max(10, h))
            if d['mode'] == 'se' and r['kind'] == 'image' and not keep and ow and oh:
                r['h'] = r['w'] * oh / ow
        self.doc.layout()
        self.ui_redraw()

    def release(self, x, y):
        d, self.drag = self.drag, None
        if not isinstance(d, dict):
            return
        if d['mode'] != 'band' and d['moved']:
            self.checkpoint(state=d['state'])
            self.drag = True
            self.changed(False)
            self.drag = None
            self.start_calc()
        self.ui_redraw(False)
        self.ui_panels()

    def double(self, x, y):
        self.drag = None
        r = self.hit(x, y)
        if r:
            self.begin_edit(r['id'])

    def typed(self, ch):
        """Frappe directe sur la page : crée un calcul au point d'insertion."""
        if self.editing or not ch or not ch.isprintable() or ch == ' ':
            return
        self.sel = []
        self.insert('math')
        self.ui_insert(ch)

    # ------------------------------------------------- images des blocs ---
    def block_image(self, rid, scale):
        """Image d'un bloc, avec cache ; renvoie (clé, tableau RGBA)."""
        if not hasattr(self, '_blk'):
            self._blk = collections.OrderedDict()
        k = (self.doc.lay[rid]['key'], round(scale, 4), rid if self.doc.get(rid)['kind'] == 'plot' else '')
        if k not in self._blk:
            self._blk[k] = self.doc.region_image(rid, scale)
            while len(self._blk) > 250:
                self._blk.popitem(last=False)
        self._blk.move_to_end(k)
        return k, self._blk[k]

    def about_text(self):
        return ("%s %s\n\n%s\n\nRédaction d'articles scientifiques et techniques, calcul numérique et formel.\n"
                "Python %s · SymPy %s · Matplotlib %s" % (APP_NAME, APP_VERSION, ABOUT_LINE, platform.python_version(), sp.__version__,
                                                          matplotlib.__version__))


def autotest(make_app, pump):
    """Contrôle de l'application (option --autotest) : calculs, exports, interface. Renvoie 0 si tout va bien.

    Le compte rendu est écrit dans calcudoc_autotest.txt, à côté du programme."""
    report, ok = ["%s %s, interface %s (%s, Python %s)" % (APP_NAME, APP_VERSION, globals().get('QT_NAME', 'Tkinter'), platform.platform(),
                                                           platform.python_version())], True

    def check(name, fn):
        nonlocal ok
        t = time.time()
        try:
            r = fn()
            report.append("OK      %-34s %5.1f s   %s" % (name, time.time() - t, r or ''))
        except BaseException:
            ok = False
            report.append("ECHEC   %s\n%s" % (name, traceback.format_exc()))

    def calculs():
        cases = [("integrale(x^2; x; 0; 3) =", '9'), ("resoudre(x^2 - 5x + 6 = 0; x) ->", '[2; 3]'), ("12 [kN]*(2 [m]) = [kN*m]", '24 kN·m'),
                 ("laplace(exp(-2t); t; p) ->", '(1)/(p + 2)'), ("det([[1; 2]; [3; 4]]) =", '-2'), ("sin(30°) =", '0,5'),
                 ("equadiffnum(y'' + y = 0; y(t); 5; y(0)=1; y'(0)=0) =", None)]
        out, _ = Engine().run([{'id': i, 'kind': 'math', 'src': c[0]} for i, c in enumerate(cases)], DEFAULT_SETTINGS)
        for i, (src, want) in enumerate(cases):
            ln = out[i]['lines'][0]
            got = untex(boxes_plain_tex(ln['boxes']))
            if ln['err'] or want and not got.replace(' ', '').endswith(want.replace(' ', '')):
                raise CalcError("%s : %s au lieu de %s" % (src, ln['err'] or got, want))
        return "%d calculs exacts" % len(cases)
    docs = {}

    def documents():
        for name in TEMPLATES:
            d = template(name)
            d.results, _ = Engine().run(d.ordered(), d.st)
            d.layout()
            d.arrange()
            errs = [ln['err'] for o in d.results.values() for ln in o.get('lines', []) if ln['err']] + [
                o['err'] for o in d.results.values() if o.get('err')]
            if errs:
                raise CalcError("%s : %s" % (name, errs))
            docs[name] = d
        return "%d modèles" % len(docs)

    def exports():
        d = docs['Démonstration']
        with tempfile.TemporaryDirectory() as tmp:
            sizes = []
            for ext, fn in (('pdf', d.export_pdf), ('html', d.export_html), ('tex', d.export_latex), ('png', d.export_png)):
                fn(os.path.join(tmp, 'essai.' + ext))
            for f in sorted(os.listdir(tmp)):
                p = os.path.join(tmp, f)
                if os.path.isfile(p):
                    if os.path.getsize(p) < 500:
                        raise CalcError("Fichier vide : " + f)
                    sizes.append(os.path.splitext(f)[1][1:])
        return ', '.join(sorted(set(sizes)))

    def interface():
        app = make_app()
        app.offer_recovery = lambda: None                      # aucune question pendant le contrôle
        app.set_doc(template('Démonstration'), None, 1)
        end = time.time() + 60
        while (app.thread or app.arrange_after) and time.time() < end:
            app.poll_calc()
            pump(app)
            time.sleep(.02)
        if app.thread or not app.doc.results:
            raise CalcError("Le calcul ne s'est pas terminé")
        app.do_zoom_in()
        for _ in range(20):
            pump(app)
            time.sleep(.02)
        app.dirty = False
        app.do_quit()
        return "fenêtre, calcul et affichage"
    for name, fn in (('Moteur de calcul', calculs), ('Modèles de documents', documents), ('Exports', exports), ('Interface graphique', interface)):
        check(name, fn)
    report.append("RESULTAT : " + ("tout fonctionne" if ok else "au moins un contrôle a échoué"))
    here = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(sys.argv[0]))
    for folder in (here, tempfile.gettempdir()):
        try:
            with open(os.path.join(folder, 'calcudoc_autotest.txt'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(report) + '\n')
            break
        except OSError:
            continue
    return 0 if ok else 1


def open_file(p, verb=None):
    """Ouvre (ou imprime) un fichier avec l'application associée du système."""
    try:
        if sys.platform.startswith('win'):
            os.startfile(p, verb) if verb else os.startfile(p)
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', p])
        else:
            subprocess.Popen(['xdg-open', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


# =============================================================================
#  5. INTERFACE TKINTER
# =============================================================================
PAD_PX = 18
MOD = 'Command' if sys.platform == 'darwin' else 'Control'
TEXT_ACTIONS = {'copy', 'cut', 'paste', 'undo', 'redo', 'select_all', 'delete', 'duplicate', 'page_break', 'ins_table', 'ins_image'}


def tk_accel(a):
    """'Ctrl+Shift+S' -> '<Control-Shift-S>'"""
    parts = a.replace('++', '+plus').replace('+-', '+minus').split('+')
    key = parts[-1]
    if len(key) == 1 and key.isalpha():
        key = key.upper() if 'Shift' in parts else key.lower()
    mods = [MOD if p == 'Ctrl' else p for p in parts[:-1]]
    return '<%s>' % '-'.join(mods + (['Key', key] if key.isdigit() else [key]))


def build_form(parent, fields, values, change=None, wide=False):
    """Construit un formulaire ; renvoie une fonction de lecture des valeurs."""
    getters = {}
    fonts = BUILTIN_FONTS + sorted({f.name for f in mfm.fontManager.ttflist if not f.name.startswith(('.', 'cm', 'STIX', 'DejaVu'))})

    def bind(w, key, get):
        getters[key] = get
        if change:
            def go(_=None):
                try:
                    change(key, get())
                except ValueError:
                    pass
            for ev in ('<FocusOut>', '<Return>', '<<ComboboxSelected>>'):
                if not (isinstance(w, tk.Text) and ev == '<Return>'):
                    w.bind(ev, go, add='+')
            return go
    for i, f in enumerate(fields):
        key, label, typ = f[:3]
        v = values.get(key)
        if typ == 'bool':
            var = tk.BooleanVar(parent, bool(v))
            w = ttk.Checkbutton(parent, text=label, variable=var)
            w.var = var
            w.grid(row=i, column=0, columnspan=2, sticky='w', padx=6, pady=2)
            go = bind(w, key, lambda var=var: bool(var.get()))
            if go:
                w.configure(command=go)
            continue
        ttk.Label(parent, text=label, wraplength=125 if not wide else 0).grid(row=i, column=0, sticky='nw' if typ == 'multi' else 'w', padx=6, pady=2)
        if typ == 'multi':
            w = tk.Text(parent, height=5 if wide else 4, width=52 if wide else 22, undo=True, relief='solid', bd=1, font=('TkFixedFont', 10))
            w.insert('1.0', v or '')
            bind(w, key, lambda w=w: w.get('1.0', 'end-1c'))
        elif typ in ('choice', 'font'):
            opts = f[3] if typ == 'choice' else ['(document)'] * (key == 'font' and 'style' in values) + fonts
            var = tk.StringVar(parent, v or (opts[0] if opts else ''))
            w = ttk.Combobox(parent, textvariable=var, values=opts, state='readonly', width=30 if wide else 17)
            w.var = var
            bind(w, key, lambda var=var: '' if var.get() == '(document)' else var.get())
        else:
            if typ == 'num':
                v = ('%.1f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else str(v)
            var = tk.StringVar(parent, v or '')
            box = ttk.Frame(parent)
            w = ttk.Entry(box, textvariable=var, width=33 if wide else 19 if typ != 'color' else 12)
            w.var = var
            w.pack(side='left', fill='x', expand=True)
            if typ == 'num':
                def getnum(var=var, label=label):
                    s = var.get().strip().replace(',', '.') or '0'
                    try:
                        x = float(s)
                    except ValueError:
                        raise ValueError("« %s » : un nombre est attendu." % label)
                    if not math.isfinite(x):
                        raise ValueError("« %s » : un nombre est attendu." % label)
                    return int(x) if x.is_integer() else x
                bind(w, key, getnum)
            else:
                go = bind(w, key, lambda var=var: var.get().strip())
                if typ == 'color':
                    def pick(var=var, go=go):
                        c = colorchooser.askcolor(color(var.get(), '#ffffff'), parent=parent.winfo_toplevel())[1]
                        if c:
                            var.set(c)
                            if go:
                                go()
                    ttk.Button(box, text='…', width=3, command=pick).pack(side='left')
            box.grid(row=i, column=1, sticky='ew', padx=6, pady=2)
            continue
        w.grid(row=i, column=1, sticky='ew', padx=6, pady=2)
    parent.columnconfigure(1, weight=1)
    return lambda: {k: g() for k, g in getters.items()}


class ScrollFrame(ttk.Frame):
    """Cadre à défilement vertical."""

    def __init__(self, parent, width=250):
        super().__init__(parent)
        self.cv = tk.Canvas(self, highlightthickness=0, width=width, bg=ttk.Style().lookup('TFrame', 'background') or '#f0f0f0')
        sb = ttk.Scrollbar(self, orient='vertical', command=self.cv.yview)
        self.inner = ttk.Frame(self.cv)
        win = self.cv.create_window(0, 0, window=self.inner, anchor='nw')
        self.inner.bind('<Configure>', lambda e: self.cv.configure(scrollregion=self.cv.bbox('all')))
        self.cv.bind('<Configure>', lambda e: self.cv.itemconfigure(win, width=e.width))
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        self.cv.pack(side='left', fill='both', expand=True)
        self.bind('<Enter>', lambda e: self.bind_all('<MouseWheel>', self.wheel))
        self.bind('<Leave>', lambda e: self.unbind_all('<MouseWheel>'))

    def wheel(self, e):
        if self.inner.winfo_height() > self.cv.winfo_height():
            self.cv.yview_scroll(-1 if e.delta > 0 else 1, 'units')

    def clear(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.cv.yview_moveto(0)


class TableDialog(tk.Toplevel):
    """Éditeur de tableau : seules les cellules visibles sont dessinées."""
    CW, CH, HW = 120, 25, 40

    def __init__(self, app, cells):
        super().__init__(app.root)
        self.title("Tableau")
        self.transient(app.root)
        self.cells = [list(r) for r in cells]
        n = max(len(r) for r in self.cells)
        for r in self.cells:
            r += [''] * (n - len(r))
        self.result, self.r, self.c = None, 0, 0
        bar = ttk.Frame(self)
        bar.pack(fill='x', padx=8, pady=6)
        for t, f in (('+ Ligne', self.add_row), ('+ Colonne', self.add_col), ('− Ligne', self.del_row), ('− Colonne', self.del_col),
                     ('Coller (Excel…)', self.paste)):
            ttk.Button(bar, text=t, command=f).pack(side='left', padx=2)
        ttk.Label(self, text="Formule : =A2*B2   =somme(B2:B5)   =moyenne(C2:C5)      Tab, Entrée et flèches pour se déplacer",
                  foreground='#555').pack(anchor='w', padx=10)
        box = ttk.Frame(self)
        box.pack(fill='both', expand=True, padx=8, pady=6)
        self.cv = tk.Canvas(box, bg='white', width=min(860, 60 + n * self.CW), height=min(460, 60 + len(cells) * self.CH), highlightthickness=1,
                            highlightbackground='#999')
        sy = ttk.Scrollbar(box, orient='vertical', command=lambda *a: (self.cv.yview(*a), self.draw()))
        sx = ttk.Scrollbar(box, orient='horizontal', command=lambda *a: (self.cv.xview(*a), self.draw()))
        self.cv.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.cv.grid(row=0, column=0, sticky='nsew')
        sy.grid(row=0, column=1, sticky='ns')
        sx.grid(row=1, column=0, sticky='ew')
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.var = tk.StringVar(self)
        self.entry = tk.Entry(self.cv, textvariable=self.var, relief='solid', bd=1, bg='#fffbe6')
        self.entry.bind('<Return>', lambda e: self.move(1, 0))
        self.entry.bind('<Down>', lambda e: self.move(1, 0))
        self.entry.bind('<Up>', lambda e: self.move(-1, 0))
        self.entry.bind('<Tab>', lambda e: self.move(0, 1))
        self.entry.bind('<Shift-Tab>', lambda e: self.move(0, -1))
        self.entry.bind('<<Paste>>', self.on_paste)
        self.cv.bind('<Button-1>', self.click)
        self.cv.bind('<Configure>', lambda e: self.draw())
        for ev, d in (('<Button-4>', -1), ('<Button-5>', 1)):
            self.cv.bind(ev, lambda e, d=d: (self.cv.yview_scroll(d * 2, 'units'), self.draw()))
        self.cv.bind('<MouseWheel>', lambda e: (self.cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'), self.draw()))
        bb = ttk.Frame(self)
        bb.pack(fill='x', padx=8, pady=8)
        ttk.Button(bb, text='Annuler', command=self.destroy).pack(side='right', padx=4)
        ttk.Button(bb, text='Valider', command=self.ok).pack(side='right')
        self.bind('<Escape>', lambda e: self.destroy())
        self.show()
        self.update_idletasks()
        self.geometry('+%d+%d' % (app.root.winfo_rootx() + 60, app.root.winfo_rooty() + 60))
        self.grab_set()
        self.entry.focus_set()

    def store(self):
        self.cells[self.r][self.c] = self.var.get()

    def show(self):
        self.var.set(self.cells[self.r][self.c])
        self.entry.icursor('end')
        self.draw()
        self.entry.focus_set()

    def goto(self, r, c):
        self.store()
        self.r, self.c = min(max(r, 0), len(self.cells) - 1), min(max(c, 0), len(self.cells[0]) - 1)
        W, H = self.HW + len(self.cells[0]) * self.CW, (len(self.cells) + 1) * self.CH
        x, y = self.HW + self.c * self.CW, (self.r + 1) * self.CH
        if x + self.CW > self.cv.canvasx(self.cv.winfo_width()) or x < self.cv.canvasx(0) + self.HW:
            self.cv.xview_moveto(max(0, x - self.HW - self.CW) / W)
        if y + self.CH > self.cv.canvasy(self.cv.winfo_height()) or y < self.cv.canvasy(0) + self.CH:
            self.cv.yview_moveto(max(0, y - 3 * self.CH) / H)
        self.show()

    def move(self, dr, dc):
        r, c, nc = self.r + dr, self.c + dc, len(self.cells[0])
        if c >= nc:
            r, c = r + 1, 0
        elif c < 0:
            r, c = r - 1, nc - 1
        if r >= len(self.cells) and dc == 0:
            self.store()
            self.cells.append([''] * nc)
        self.goto(r, c)
        return 'break'

    def click(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        if x > self.HW and y > self.CH:
            self.goto(int(y // self.CH) - 1, int((x - self.HW) // self.CW))

    def draw(self):
        cv, CW, CH, HW = self.cv, self.CW, self.CH, self.HW
        nr, nc = len(self.cells), len(self.cells[0])
        cv.delete('all')
        cv.configure(scrollregion=(0, 0, HW + nc * CW + 4, (nr + 1) * CH + 4))
        y0, x0 = cv.canvasy(0), cv.canvasx(0)
        r0, r1 = max(0, int(y0 // CH) - 1), min(nr, int((y0 + cv.winfo_height()) // CH) + 1)
        c0, c1 = max(0, int((x0 - HW) // CW)), min(nc, int((x0 + cv.winfo_width() - HW) // CW) + 1)
        for r in range(r0, r1):
            y = (r + 1) * CH
            for c in range(c0, c1):
                x = HW + c * CW
                cv.create_rectangle(x, y, x + CW, y + CH, outline='#c8ccd2')
                s = self.cells[r][c].replace('\n', ' ')
                cv.create_text(x + 5, y + CH / 2, text=s if len(s) < 18 else s[:17] + '…', anchor='w', fill='#1f5fa8' if s.startswith('=') else '#111')
            cv.create_rectangle(0, y, HW, y + CH, fill='#eef1f5', outline='#c8ccd2')
            cv.create_text(HW / 2, y + CH / 2, text=str(r + 1), fill='#555')
        for c in range(nc):
            x = HW + c * CW
            cv.create_rectangle(x, 0, x + CW, CH, fill='#eef1f5', outline='#c8ccd2')
            cv.create_text(x + CW / 2, CH / 2, text=col_name(c), fill='#555')
        cv.create_window(HW + self.c * CW, (self.r + 1) * CH, window=self.entry, anchor='nw', width=CW + 1, height=CH + 1)

    def add_row(self):
        self.store()
        self.cells.insert(self.r + 1, [''] * len(self.cells[0]))
        self.r += 1
        self.show()

    def add_col(self):
        if len(self.cells[0]) < 26:
            self.store()
            for r in self.cells:
                r.insert(self.c + 1, '')
            self.c += 1
            self.show()

    def del_row(self):
        if len(self.cells) > 1:
            del self.cells[self.r]
            self.r = min(self.r, len(self.cells) - 1)
            self.show()

    def del_col(self):
        if len(self.cells[0]) > 1:
            for r in self.cells:
                del r[self.c]
            self.c = min(self.c, len(self.cells[0]) - 1)
            self.show()

    def on_paste(self, e):
        try:
            s = self.clipboard_get()
        except tk.TclError:
            return
        if '\t' in s or '\n' in s.strip('\n'):
            self.paste()
            return 'break'

    def paste(self):
        try:
            s = self.clipboard_get()
        except tk.TclError:
            return
        self.store()
        for i, ln in enumerate(s.replace('\r', '').rstrip('\n').split('\n')[:1000]):
            while self.r + i >= len(self.cells):
                self.cells.append([''] * len(self.cells[0]))
            for j, v in enumerate(ln.split('\t')):
                if self.c + j >= 26:
                    break
                while self.c + j >= len(self.cells[0]):
                    for r in self.cells:
                        r.append('')
                self.cells[self.r + i][self.c + j] = v
        self.show()

    def ok(self):
        self.store()
        self.result = self.cells
        self.destroy()


class TkApp(AppLogic):
    def __init__(self, path=None):
        if sys.platform.startswith('win'):
            try:                                    # affichage net et icône propre dans la barre des tâches
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('CalcuDoc.Tk')
            except (AttributeError, OSError):
                pass
        self.root = tk.Tk(className='CalcuDoc')
        self.root.withdraw()
        self.base = self.root.winfo_fpixels('1i') / 72
        # l'icône remplace la plume de Tk en haut à gauche de toutes les fenêtres
        im = Image.open(io.BytesIO(base64.b64decode(ICON_B64))).convert('RGBA')
        self.icons = [ImageTk.PhotoImage(im.resize((n, n), Image.LANCZOS)) for n in (64, 48, 32, 24, 16)]
        self.root.iconphoto(True, *self.icons)
        self.icon_big = ImageTk.PhotoImage(im.resize((96, 96), Image.LANCZOS))
        if sys.platform.startswith('linux'):
            ttk.Style().theme_use('clam')
        ttk.Style().configure('Toolbutton', padding=(7, 5))
        self.init_logic()
        self.photos = collections.OrderedDict()
        self.editor = None
        self._prop_key = None
        self.build()
        self.set_doc(Document())
        w, h = min(1380, self.root.winfo_screenwidth() - 40), min(900, self.root.winfo_screenheight() - 90)
        self.root.geometry('%dx%d+20+20' % (w, h))
        self.root.deiconify()
        self.root.update()
        self.root.protocol('WM_DELETE_WINDOW', self.do_quit)
        if path:
            self.load(path)
        else:
            self.root.after(300, self.offer_recovery)
        self.tick()

    def tick(self):
        try:
            self.poll_calc()
        finally:
            self.root.after(60, self.tick)

    # ------------------------------------------------------ construction ---
    def build(self):
        root = self.root
        self.toggles = {}
        bar = tk.Menu(root, tearoff=False)
        for name, items in MENUS:
            m = tk.Menu(bar, tearoff=False)
            for it in items:
                if it is SEP:
                    m.add_separator()
                    continue
                label, acc, act = it
                if act == '@templates':
                    sub = tk.Menu(m, tearoff=False)
                    for t in TEMPLATES:
                        sub.add_command(label=t, command=lambda t=t: self.new_from(t))
                    m.add_cascade(label=label, menu=sub)
                elif act == '@recent':
                    self.recent_menu = tk.Menu(m, tearoff=False)
                    m.add_cascade(label=label, menu=self.recent_menu)
                elif act.startswith('?'):
                    var = tk.BooleanVar(root, True)
                    self.toggles[act[1:]] = var
                    m.add_checkbutton(label=label, variable=var, command=lambda k=act[1:]: self.toggle(k))
                else:
                    m.add_command(label=label, accelerator=acc.replace('Return', 'Entrée').replace('Delete', 'Suppr'), command=lambda a=act: self.run(a))
                    if acc:
                        root.bind(tk_accel(acc), lambda e, a=act: self.shortcut(e, a))
            bar.add_cascade(label=name, menu=m)
        root.configure(menu=bar)
        root.bind('<%s-equal>' % MOD, lambda e: self.shortcut(e, 'zoom_in'))
        root.bind('<%s-KP_Add>' % MOD, lambda e: self.shortcut(e, 'zoom_in'))
        root.bind('<%s-KP_Subtract>' % MOD, lambda e: self.shortcut(e, 'zoom_out'))
        self.ui_recent()

        tb = ttk.Frame(root)
        tb.pack(fill='x', padx=4, pady=3)
        for it in TOOLBAR:
            if it is SEP:
                ttk.Separator(tb, orient='vertical').pack(side='left', fill='y', padx=5, pady=2)
                continue
            b = ttk.Button(tb, text=it[0], command=lambda a=it[1]: self.run(a), takefocus=False, style='Toolbutton')
            b.pack(side='left', padx=1)
            if it[1] in TIPS:
                self.tip(b, TIPS[it[1]])
        self.zoom_lbl = ttk.Label(tb, text='100 %', width=7)
        self.zoom_lbl.pack(side='left', padx=4)

        st = ttk.Frame(root)
        st.pack(side='bottom', fill='x')
        self.status = ttk.Label(st, text='Prêt', anchor='w')
        self.status.pack(side='left', padx=8, pady=2)
        self.pages_lbl = ttk.Label(st, anchor='e')
        self.pages_lbl.pack(side='right', padx=8)

        pw = ttk.PanedWindow(root, orient='horizontal')
        pw.pack(fill='both', expand=True)
        left = ttk.Frame(pw)
        self.pal_var = tk.StringVar(root, PALETTES[0][0])
        cb = ttk.Combobox(left, textvariable=self.pal_var, values=[p[0] for p in PALETTES], state='readonly', height=12)
        cb.pack(fill='x', padx=6, pady=6)
        cb.bind('<<ComboboxSelected>>', lambda e: self.fill_palette())
        self.pal = ScrollFrame(left, 190)
        self.pal.pack(fill='both', expand=True)
        self.fill_palette()
        pw.add(left, weight=0)

        mid = ttk.Frame(pw)
        self.cv = tk.Canvas(mid, bg='#dfe3e8', highlightthickness=0, cursor='xterm', takefocus=True)
        self.sy = ttk.Scrollbar(mid, orient='vertical', command=lambda *a: (self.cv.yview(*a), self.lazy()))
        self.sx = ttk.Scrollbar(mid, orient='horizontal', command=self.cv.xview)
        self.cv.configure(yscrollcommand=self.sy.set, xscrollcommand=self.sx.set)
        self.cv.grid(row=0, column=0, sticky='nsew')
        self.sy.grid(row=0, column=1, sticky='ns')
        self.sx.grid(row=1, column=0, sticky='ew')
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)
        pw.add(mid, weight=1)

        self.nb = ttk.Notebook(pw, width=int(255 * max(1, self.base / 1.33)))
        self.props = ScrollFrame(self.nb)
        self.nb.add(self.props, text='Propriétés')
        self.vars_tree = ttk.Treeview(self.nb, columns=('v',), show='tree headings')
        self.vars_tree.heading('#0', text='Nom')
        self.vars_tree.heading('v', text='Valeur')
        self.vars_tree.column('#0', width=80, stretch=False)
        self.vars_tree.column('v', width=150)
        self.nb.add(self.vars_tree, text='Variables')
        self.plan = ttk.Treeview(self.nb, show='tree')
        self.plan.bind('<<TreeviewSelect>>', self.plan_go)
        self.nb.add(self.plan, text='Plan')
        pw.add(self.nb, weight=0)

        cv = self.cv
        cv.bind('<Button-1>', self.on_press)
        cv.bind('<B1-Motion>', lambda e: (self.motion(*self.pt(e), bool(e.state & 1)), self.edge_scroll(e)))
        cv.bind('<ButtonRelease-1>', lambda e: self.release(*self.pt(e)))
        cv.bind('<Double-Button-1>', lambda e: self.double(*self.pt(e)))
        cv.bind('<Button-2>' if sys.platform == 'darwin' else '<Button-3>', self.on_context)
        cv.bind('<Motion>', self.on_hover)
        cv.bind('<Configure>', lambda e: self.ui_redraw())
        for ev, d in (('<Button-4>', -1), ('<Button-5>', 1)):
            cv.bind(ev, lambda e, d=d: self.wheel(e, d))
        cv.bind('<MouseWheel>', lambda e: self.wheel(e, -1 if e.delta > 0 else 1))
        cv.bind('<Key>', self.on_key)
        self.ctx = tk.Menu(root, tearoff=False)
        for it in (('Modifier', '@edit'), SEP, ('Couper', 'cut'), ('Copier', 'copy'), ('Coller ici', 'paste'), ('Dupliquer', 'duplicate'),
                   ('Supprimer', 'delete'), SEP, ('Insérer un calcul', 'ins_math'), ('Insérer un texte', 'ins_text'), SEP,
                   ('Premier plan', 'front'), ('Arrière-plan', 'back')):
            if it is SEP:
                self.ctx.add_separator()
            else:
                self.ctx.add_command(label=it[0], command=(lambda: self.sel and self.begin_edit(self.sel[0])) if it[1] == '@edit' else
                                     lambda a=it[1]: self.run(a))

    def tip(self, w, text):
        box = []

        def show(_):
            t = tk.Toplevel(w)
            t.wm_overrideredirect(True)
            t.geometry('+%d+%d' % (w.winfo_rootx(), w.winfo_rooty() + w.winfo_height() + 4))
            tk.Label(t, text=text, bg='#fffbe0', relief='solid', bd=1, padx=5, pady=2).pack()
            box.append(t)

        def hide(_):
            while box:
                box.pop().destroy()
        w.bind('<Enter>', show)
        w.bind('<Leave>', hide)
        w.bind('<Button-1>', hide, add='+')

    def ui_palette(self):
        self.fill_palette()

    def fill_palette(self):
        self.pal.clear()
        items = self.palette_items(self.pal_var.get())
        n = 4 if max(len(t) for t, _ in items) <= 4 else (2 if max(len(t) for t, _ in items) < 13 else 1)
        for i, (t, s) in enumerate(items):
            b = ttk.Button(self.pal.inner, text=t, width=3 if n == 4 else 8, takefocus=False, command=lambda s=s: self.do_insert_text(s))
            b.grid(row=i // n, column=i % n, sticky='ew', padx=1, pady=1)
        for c in range(4):
            self.pal.inner.columnconfigure(c, weight=1 if c < n else 0)

    # ------------------------------------------------------- coordonnées ---
    @property
    def scale(self):
        return self.zoom * self.base

    def origin(self):
        W = self.doc.page_size()[0] * self.scale
        return max(PAD_PX, (self.cv.winfo_width() - W) / 2), PAD_PX

    def pt(self, e):
        ox, oy = self.origin()
        return (self.cv.canvasx(e.x) - ox) / self.scale, (self.cv.canvasy(e.y) - oy) / self.scale

    def px(self, x, y):
        ox, oy = self.origin()
        return x * self.scale + ox, y * self.scale + oy

    # --------------------------------------------------------- événements ---
    def on_press(self, e):
        self.cv.focus_set()
        self.press(*self.pt(e), add=bool(e.state & 0x0005))

    def on_context(self, e):
        self.cv.focus_set()
        self.ui_commit()
        x, y = self.pt(e)
        r = self.hit(x, y)
        if r and r['id'] not in self.sel:
            self.sel = [r['id']]
        elif not r:
            self.sel = []
        self.cursor = (max(0, x), max(0, y))
        self.ui_redraw(False)
        self.ui_panels()
        self.ctx.entryconfigure(0, state='normal' if r else 'disabled')
        self.ctx.tk_popup(e.x_root, e.y_root)

    def on_hover(self, e):
        x, y = self.pt(e)
        t = 6 / self.zoom
        for n, hx, hy in self.handles():
            if abs(x - hx) <= t and abs(y - hy) <= t:
                cur = {'e': 'sb_h_double_arrow', 's': 'sb_v_double_arrow', 'se': 'bottom_right_corner'}[n]
                break
        else:
            cur = 'fleur' if self.hit(x, y) else 'xterm'
        if self.cv['cursor'] != cur:
            self.cv.configure(cursor=cur)

    def edge_scroll(self, e):
        """Défilement automatique lorsqu'on glisse près du bord."""
        h = self.cv.winfo_height()
        if e.y < 12 or e.y > h - 12:
            self.cv.yview_scroll(-1 if e.y < 12 else 1, 'units')
            self.lazy()

    def wheel(self, e, d):
        if e.state & 0x0004:
            (self.do_zoom_in if d < 0 else self.do_zoom_out)()
        else:
            self.cv.yview_scroll(d * 2, 'units')
            self.lazy()

    def shortcut(self, e, act):
        w = self.root.focus_get()
        if isinstance(w, (tk.Entry, ttk.Entry, tk.Text)) and act in TEXT_ACTIONS:
            return None
        if self.root.grab_current():
            return None
        self.run(act)
        return 'break'

    def on_key(self, e):
        if self.editing:
            return None
        step = 10 if e.state & 1 else 1
        moves = {'Left': (-step, 0), 'Right': (step, 0), 'Up': (0, -step), 'Down': (0, step)}
        if e.keysym in moves and self.sel:
            self.nudge(*moves[e.keysym])
        elif e.keysym in ('Return', 'KP_Enter'):
            self.begin_edit(self.sel[0]) if self.sel else self.do_ins_math()
        elif e.keysym == 'BackSpace' and self.sel:
            self.do_delete()
        elif e.keysym == 'Tab':
            self.select_next()
        elif e.keysym == 'Escape':
            self.sel = []
            self.ui_redraw(False)
            self.ui_panels()
        elif e.keysym in ('Prior', 'Next'):
            self.cv.yview_scroll(-1 if e.keysym == 'Prior' else 1, 'pages')
            self.lazy()
        elif e.char and not (e.state & 0x0004 and not e.state & 0x20080):
            self.typed(e.char)
            return 'break'
        else:
            return None
        return 'break'

    # --------------------------------------------------------- affichage ---
    def lazy(self):
        """Redessine après un défilement (seuls les blocs visibles sont dessinés)."""
        if not getattr(self, '_lazy', None):
            def go():
                self._lazy = None
                self.ui_redraw()
            self._lazy = self.root.after(15, go)

    def photo(self, key, arr):
        if key not in self.photos:
            self.photos[key] = ImageTk.PhotoImage(Image.fromarray(arr))
            while len(self.photos) > 200:
                self.photos.popitem(last=False)
        self.photos.move_to_end(key)
        return self.photos[key]

    def ui_redraw(self, full=True):
        cv, s = self.cv, self.scale
        if cv.winfo_width() < 5:
            return
        W, H = self.doc.page_size()
        n = max(self.doc.page_count(), int(self.cursor[1] // H) + 1)
        ox, oy = self.origin()
        cv.configure(scrollregion=(0, 0, max(cv.winfo_width(), W * s + 2 * PAD_PX), n * H * s + 2 * PAD_PX), yscrollincrement=20, xscrollincrement=20)
        y0, y1 = cv.canvasy(0), cv.canvasy(cv.winfo_height())
        cv.delete('deco')
        for p in range(n):
            a, b = oy + p * H * s, oy + (p + 1) * H * s
            if b < y0 or a > y1:
                continue
            cv.create_rectangle(ox, a, ox + W * s, b, fill='white', outline='', tags='deco')
            ml, mt, mr, mb = self.doc.margins()
            cv.create_rectangle(ox + ml * s, a + mt * s, ox + (W - mr) * s, b - mb * s, outline='#e4e8ee', tags='deco')
            if self.doc.st['grid']:
                g = 10 * MM * s / 2
                k = 1
                while k * g < H * s:
                    if y0 <= a + k * g <= y1:
                        cv.create_line(ox, a + k * g, ox + W * s, a + k * g, fill='#e6eef6', tags='deco')
                    k += 1
                k = 1
                while k * g < W * s:
                    cv.create_line(ox + k * g, a, ox + k * g, b, fill='#e6eef6', tags='deco')
                    k += 1
            ops = self.doc.header_ops(p + 1, n)
            for i, part in enumerate(([o for o in ops if o[2] < H / 2], [o for o in ops if o[2] >= H / 2])):
                if part:
                    top = min(o[2] - o[4] for o in part) - 2
                    key = ('hf', repr(part), s)
                    if key not in self.photos:
                        self.photo(key, self.doc.ops_image(shift(part, 0, -top), W, 24, s))
                    cv.create_image(ox - 3 * s, a + (top - 3) * s, image=self.photo(key, None), anchor='nw', tags='deco')
        order = [r for r in self.doc.regions if r['kind'] == 'shape'] + [r for r in self.doc.regions if r['kind'] != 'shape']
        for r in order:
            l = self.doc.lay.get(r['id'])
            if not l or r['id'] == self.editing:
                continue
            x, y = self.px(l['x'], l['y'])
            if y + l['h'] * s < y0 - 50 or y > y1 + 50:
                continue
            k, arr = self.block_image(r['id'], s)
            cv.create_image(round(x - 3 * s), round(y - 3 * s), image=self.photo(k, arr), anchor='nw', tags='deco')
            if r.get('hide'):
                cv.create_text(x - 4, y + 2, text='⊘', anchor='ne', fill='#999', tags='deco')
        for p in range(1, n):
            b = oy + p * H * s
            cv.create_rectangle(0, b - 5, max(cv.winfo_width(), W * s + 40), b + 5, fill='#dfe3e8', outline='', tags='deco')
        for i in self.sel:
            l = self.doc.lay.get(i)
            if l and i != self.editing:
                a, b = self.px(l['x'], l['y'])
                cv.create_rectangle(a - 3, b - 3, a + l['w'] * s + 3, b + l['h'] * s + 3, outline='#2a6fbb', dash=(4, 2), tags='deco')
        for _, x, y in self.handles():
            a, b = self.px(x, y)
            cv.create_rectangle(a - 4, b - 4, a + 4, b + 4, fill='#2a6fbb', outline='white', tags='deco')
        if not self.sel and not self.editing:
            a, b = self.px(*self.cursor)
            cv.create_line(a - 6, b, a + 7, b, fill='#d1342f', width=2, tags='deco')
            cv.create_line(a, b - 6, a, b + 7, fill='#d1342f', width=2, tags='deco')
        d = self.drag
        if isinstance(d, dict) and d['mode'] == 'band' and d['moved']:
            cv.create_rectangle(*self.px(d['x'], d['y']), *self.px(d['x1'], d['y1']), outline='#2a6fbb', dash=(2, 2), tags='deco')
        self.zoom_lbl.configure(text='%d %%' % round(self.zoom * 100))
        self.pages_lbl.configure(text='%d page%s · %s' % (n, 's' if n > 1 else '', self.doc.st['format']))
        for k, v in self.toggles.items():
            v.set(bool(self.doc.st[k]))

    def ui_show(self, x, y):
        H = float(self.cv.cget('scrollregion').split()[3]) if self.cv.cget('scrollregion') else 1
        a = self.px(x, y)[1]
        top, h = self.cv.canvasy(0), self.cv.winfo_height()
        if a < top + 20 or a > top + h - 80:
            self.cv.yview_moveto(max(0, a - 60) / H)
            self.lazy()

    def ui_view_width(self):
        return self.cv.winfo_width()

    def ui_base(self):
        return self.base

    def ui_title(self):
        self.root.title('%s%s — %s' % ('• ' if self.dirty else '', self.doc_name(), APP_NAME))

    def ui_status(self, s):
        self.status.configure(text=s)

    def ui_recent(self):
        m = self.recent_menu
        m.delete(0, 'end')
        for p in self.config['recent']:
            m.add_command(label=p, command=lambda p=p: self.confirm_close() and self.load(p))
        if not self.config['recent']:
            m.add_command(label='(aucun)', state='disabled')

    def ui_panels(self):
        # ne reconstruit les propriétés que si le bloc choisi ou ses valeurs ont changé
        rs = self.selected()
        kinds = {r['kind'] for r in rs}
        r = rs[0] if len(kinds) == 1 else None
        key = (tuple(self.sel), json.dumps(r, sort_keys=True) if r else '')
        if key != self._prop_key:
            foc = self.root.focus_get()
            inside = foc is not None and str(foc).startswith(str(self.props.inner)) and self._prop_key and self._prop_key[0] == key[0]
            self._prop_key = key
            if not inside:
                self.props.clear()
                f = self.props.inner
                if not r:
                    ttk.Label(f, text="Sélectionnez un bloc pour afficher ses propriétés." if not rs else
                              "%d blocs sélectionnés." % len(rs), wraplength=210).grid(padx=10, pady=12)
                else:
                    ttk.Label(f, text=KIND_NAMES[r['kind']], font=('TkDefaultFont', 11, 'bold')).pack(anchor='w', padx=6, pady=(8, 4))
                    g = ttk.Frame(f)
                    g.pack(fill='x')
                    build_form(g, PROPS[r['kind']] + F_COMMON, r, self.set_prop)
        if getattr(self, '_vars', None) != self.variables:
            self._vars = self.variables
            self.vars_tree.delete(*self.vars_tree.get_children())
            for k, v in self.variables:
                self.vars_tree.insert('', 'end', text=k, values=(v,))
        heads = [(h['id'], h['level'], h['num'], h['text']) for h in self.doc.heads]
        if getattr(self, '_heads', None) != heads:
            self._heads = heads
            self.plan.delete(*self.plan.get_children())
            for i, h in enumerate(heads):
                self.plan.insert('', 'end', iid=str(i), text='   ' * (h[1] - 1) + (h[2] + '  ' if h[2] else '') + h[3])

    def plan_go(self, _):
        s = self.plan.selection()
        if s:
            self.goto(self._heads[int(s[0])][0])

    # ------------------------------------------------------------ saisie ---
    def ui_edit(self, r, text):
        self.ed_done = False
        l = self.doc.lay[r['id']]
        x, y = self.px(l['x'], l['y'])
        fr = tk.Frame(self.cv, bg='#2a6fbb', bd=0)
        math_ = r['kind'] == 'math'
        px = max(9, round(12 * self.zoom * self.base / 1.0))
        t = tk.Text(fr, wrap='none' if math_ else 'word', undo=True, relief='flat', bd=4, bg='#fffef5', insertwidth=2,
                    font=('DejaVu Sans Mono' if math_ else 'TkDefaultFont', -min(px, 30)), height=1, width=20)
        t.insert('1.0', text)
        t.edit_reset()
        t.pack(fill='both', expand=True, padx=2, pady=(2, 0))
        hint = "Entrée : valider · Maj+Entrée : nouvelle ligne · Échap : annuler" if math_ else \
            "Ctrl+Entrée : valider · Échap : annuler · **gras** *italique* $formule$ {{valeur}}"
        if r['kind'] == 'biblio':
            hint = "Une référence par ligne : clé | texte     Ctrl+Entrée : valider"
        tk.Label(fr, text=hint, bg='#2a6fbb', fg='white', font=('TkDefaultFont', 8), anchor='w').pack(fill='x', padx=4)
        self.ed_win = self.cv.create_window(x - 4, y - 4, window=fr, anchor='nw')
        self.editor, self.ed_frame = t, fr
        room = (self.doc.page_size()[0] - l['x']) * self.scale

        def fit(_=None):
            if self.editor is not t:
                return
            f = tkfont.Font(font=t['font'])
            lines = t.get('1.0', 'end-1c').split('\n')
            if math_:
                w = max([f.measure(q) for q in lines] + [420]) + 40
                h = len(lines) * f.metrics('linespace')
            else:
                w = max(l['w'] * self.scale + 20, 480)
                h = sum(max(1, math.ceil(f.measure(q) / max(60, w - 30))) for q in lines) * f.metrics('linespace') + f.metrics('linespace')
            self.cv.itemconfigure(self.ed_win, width=min(max(w, 300), max(room, 480)), height=min(h + 40, self.cv.winfo_height() * .8))
        t.bind('<KeyRelease>', fit)
        t.bind('<Escape>', lambda e: (self.close_editor(None), 'break')[1])
        t.bind('<%s-Return>' % MOD, lambda e: (self.ui_commit(), 'break')[1])
        if math_:
            t.bind('<Return>', lambda e: (self.ui_commit(), 'break')[1])
            t.bind('<KP_Enter>', lambda e: (self.ui_commit(), 'break')[1])
            t.bind('<Shift-Return>', lambda e: (t.insert('insert', '\n'), fit(), 'break')[2])
        else:
            for k, a in (('b', 'fmt_b'), ('i', 'fmt_i'), ('u', 'fmt_u')):
                t.bind('<%s-%s>' % (MOD, k), lambda e, a=a: (self.run(a), 'break')[1])
        for k in 'otdefgn':                       # neutralise les raccourcis Emacs de Tk
            act = {'o': 'open', 't': 'ins_text', 'f': 'find', 'g': 'ins_plot', 'n': 'new', 'e': 'export_pdf'}.get(k)
            t.bind('<%s-%s>' % (MOD, k), lambda e, a=act: (a and self.run(a), 'break')[1])
        t.bind('<%s-a>' % MOD, lambda e: (t.tag_add('sel', '1.0', 'end-1c'), 'break')[1])
        self.ed_fit = fit
        fit()
        t.focus_set()
        t.mark_set('insert', 'end-1c')
        self.ui_redraw()
        self.ui_show(l['x'], l['y'])

    def close_editor(self, text):
        t, self.editor = self.editor, None
        if t is None:
            return
        self.cv.delete(self.ed_win)
        self.ed_frame.destroy()
        self.cv.focus_set()
        self.finish_edit(text)

    def ui_commit(self):
        if self.editor is not None:
            self.close_editor(self.editor.get('1.0', 'end-1c'))
        else:
            f = self.root.focus_get()               # valide un champ de propriété en cours de saisie
            if f is not None and str(f).startswith(str(self.props.inner)):
                self.cv.focus_set()
                self.root.update_idletasks()

    def ui_insert(self, s):
        t = self.editor
        if t is None:
            return
        try:
            chosen = t.get('sel.first', 'sel.last')
            t.mark_set('insert', 'sel.first')
            t.delete('sel.first', 'sel.last')
        except tk.TclError:
            chosen = ''
        a, _, b = s.partition('¦')
        t.insert('insert', a + chosen + b)
        if '¦' in s and b:
            t.mark_set('insert', 'insert - %dc' % (len(b)))
        t.focus_set()
        self.ed_fit()

    def ui_wrap(self, a, b):
        self.ui_insert(a + '¦' + b)

    # --------------------------------------------------------- dialogues ---
    def modal(self, w):
        w.transient(self.root)
        w.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + max(10, (self.root.winfo_height() - w.winfo_reqheight()) // 3)
        w.geometry('+%d+%d' % (max(0, x), max(0, y)))
        w.grab_set()
        self.root.wait_window(w)
        self.cv.focus_set()

    def ui_form(self, title, fields, values, help_=''):
        w = tk.Toplevel(self.root)
        w.title(title)
        out = []
        holder = w
        if len(fields) > 16:
            sf = ScrollFrame(w, 620)
            sf.cv.configure(height=min(560, self.root.winfo_screenheight() - 260))
            sf.pack(fill='both', expand=True, padx=8, pady=8)
            holder = sf.inner
        if help_:
            tk.Label(holder, text=help_, justify='left', fg='#444', font=('TkDefaultFont', 9)).pack(anchor='w', padx=8, pady=(4, 6))
        f = ttk.Frame(holder)
        f.pack(fill='both', expand=True, padx=6, pady=6)
        get = build_form(f, fields, values, wide=True)

        def ok(_=None):
            if isinstance(_, tk.Event) and isinstance(_.widget, tk.Text):
                return
            try:
                out.append(get())
            except ValueError as e:
                messagebox.showwarning(APP_NAME, str(e), parent=w)
                return
            w.destroy()
        bb = ttk.Frame(w)
        bb.pack(fill='x', padx=8, pady=8)
        ttk.Button(bb, text='Annuler', command=w.destroy).pack(side='right', padx=4)
        ttk.Button(bb, text='OK', command=ok).pack(side='right')
        w.bind('<Return>', ok)
        w.bind('<Escape>', lambda e: w.destroy())
        first = next((c for c in f.winfo_children() if not isinstance(c, ttk.Label)), None)
        if first:
            (first.winfo_children() or [first])[0].focus_set()
        self.modal(w)
        return out[0] if out else None

    def ui_table(self, cells):
        d = TableDialog(self, cells)
        self.root.wait_window(d)
        self.cv.focus_set()
        return d.result

    def ui_info(self, s):
        messagebox.showinfo(APP_NAME, s, parent=self.root)

    def ui_error(self, s):
        messagebox.showerror(APP_NAME, s, parent=self.root)

    def ui_ask(self, s):
        return messagebox.askyesnocancel(APP_NAME, s, parent=self.root)

    def ui_open(self, title, types):
        return filedialog.askopenfilename(parent=self.root, title=title, filetypes=[(a, tuple(b.split())) for a, b in types]) or None

    def ui_save(self, title, types, ext, name):
        return filedialog.asksaveasfilename(parent=self.root, title=title, filetypes=[(a, tuple(b.split())) for a, b in types], defaultextension=ext,
                                            initialfile=name) or None

    def ui_color(self, c):
        return colorchooser.askcolor(c, parent=self.root)[1]

    def ui_set_clip(self, s):
        self.root.clipboard_clear()
        self.root.clipboard_append(s)

    def ui_get_clip(self):
        try:
            return self.root.clipboard_get()
        except tk.TclError:
            return None

    def ui_clip_image(self):
        try:
            from PIL import ImageGrab
            im = ImageGrab.grabclipboard()
            if isinstance(im, list) and im:
                with open(im[0], 'rb') as f:
                    return f.read()
            if im is not None:
                b = io.BytesIO()
                im.save(b, 'PNG')
                return b.getvalue()
        except Exception:
            pass
        return None

    def do_print(self):
        """Impression : le PDF est envoyé à l'imprimante choisie."""
        p = os.path.join(tempfile.gettempdir(), 'calcudoc-impression-%d.pdf' % os.getpid())
        try:
            self.printable().export_pdf(p)
        except Exception as e:
            self.ui_error("Préparation de l'impression impossible.\n%s" % e)
            return
        if sys.platform.startswith('win'):
            a = self.ui_ask("Imprimer directement sur l'imprimante par défaut ?\n\nOui : impression directe\n"
                            "Non : ouvrir le PDF pour choisir l'imprimante et les pages")
            if a is None or (a and open_file(p, 'print')):
                return
            open_file(p)
            return
        try:
            names = [x.split()[0] for x in subprocess.run(['lpstat', '-a'], capture_output=True, text=True, timeout=5).stdout.splitlines() if x.strip()]
        except (OSError, subprocess.SubprocessError):
            names = []
        preview = 'Ouvrir le PDF dans la visionneuse'
        v = self.ui_form('Imprimer', [('p', 'Imprimante', 'choice', names + [preview]), ('n', 'Copies', 'num'),
                                      ('pages', 'Pages (ex. 1-3, vide = toutes)', 'text')], {'p': (names + [preview])[0], 'n': 1, 'pages': ''})
        if not v:
            return
        if v['p'] == preview:
            open_file(p)
            return
        cmd = ['lp', '-d', v['p'], '-n', str(max(1, int(v['n'])))]
        if re.fullmatch(r'[\d,\- ]+', v['pages'] or ''):
            cmd += ['-P', v['pages'].replace(' ', '')]
        r = subprocess.run(cmd + [p], capture_output=True, text=True)
        self.ui_status("Document envoyé à l'imprimante") if r.returncode == 0 else self.ui_error("Impression refusée.\n" + r.stderr)

    def do_help(self):
        w = tk.Toplevel(self.root)
        w.title('Aide et syntaxe')
        w.geometry('960x600')
        w.transient(self.root)
        lb = tk.Listbox(w, width=22, exportselection=False, activestyle='none', bd=0, highlightthickness=0, font=('TkDefaultFont', 10))
        lb.pack(side='left', fill='y', padx=8, pady=8)
        t = tk.Text(w, wrap='word', padx=12, pady=10, font=('DejaVu Sans Mono' if not sys.platform.startswith('win') else 'Consolas', 10), bd=0)
        t.pack(side='left', fill='both', expand=True, pady=8, padx=(0, 8))
        for h, _ in HELP:
            lb.insert('end', h)

        def show(_=None):
            t.configure(state='normal')
            t.delete('1.0', 'end')
            t.insert('1.0', HELP[lb.curselection()[0]][1])
            t.configure(state='disabled')
        lb.bind('<<ListboxSelect>>', show)
        lb.selection_set(0)
        show()
        w.bind('<Escape>', lambda e: w.destroy())

    def do_about(self):
        w = tk.Toplevel(self.root)
        w.title('À propos')
        w.resizable(False, False)
        ttk.Label(w, image=self.icon_big).pack(pady=(18, 8))
        ttk.Label(w, text='%s %s' % (APP_NAME, APP_VERSION), font=('TkDefaultFont', 15, 'bold')).pack()
        ttk.Label(w, text=ABOUT_LINE, font=('TkDefaultFont', 11)).pack(padx=40, pady=8)
        ttk.Label(w, text=self.about_text().split('\n\n')[2], justify='center', foreground='#555').pack(padx=30)
        ttk.Button(w, text='Fermer', command=w.destroy).pack(pady=16)
        w.bind('<Escape>', lambda e: w.destroy())
        self.modal(w)

    def do_quit(self):
        if self.confirm_close():
            self.drop_recovery()
            self.root.destroy()


def main():
    if '--autotest' in sys.argv:
        sys.exit(autotest(TkApp, lambda a: a.root.update()))
    app = TkApp(sys.argv[1] if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]) else None)
    app.root.mainloop()


if __name__ == '__main__':
    main()
