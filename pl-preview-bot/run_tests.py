"""Uruchamia wszystkie testy projektu: JS (node --test) i Python (pytest).

Użycie (z dowolnego katalogu):
    python run_tests.py

Kod wyjścia 0 tylko gdy oba zestawy przeszły.
"""
import glob
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PYTEST_NO_TESTS = 5  # pytest: "no tests collected"


def run_js():
    print("=== Testy JS (node --test) ===", flush=True)
    files = sorted(glob.glob(os.path.join("tests", "js", "*.test.js")))
    if not files:
        print("Brak plików tests/js/*.test.js")
        return False
    try:
        rc = subprocess.call(["node", "--test", *files], cwd=HERE)
    except FileNotFoundError:
        print("Nie znaleziono 'node' w PATH - zainstaluj Node.js (>= 18).")
        return False
    return rc == 0


def run_py():
    print("\n=== Testy Python (pytest) ===", flush=True)
    if importlib.util.find_spec("pytest") is None:
        print("pytest nie jest zainstalowany - zainstaluj: pip install -r requirements-dev.txt")
        return False
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    rc = subprocess.call(
        [sys.executable, "-m", "pytest", os.path.join("tests", "py")], cwd=HERE, env=env
    )
    if rc == PYTEST_NO_TESTS:
        print("brak testów Python (pytest: no tests collected) - traktowane jako sukces")
        return True
    return rc == 0


def main():
    # Nie przerywaj na konsolach bez obsługi polskich znaków.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except AttributeError:
            pass
    os.chdir(HERE)
    js_ok = run_js()
    py_ok = run_py()
    print("\n=== Podsumowanie ===")
    print("JS:     " + ("OK" if js_ok else "FAIL"))
    print("Python: " + ("OK" if py_ok else "FAIL"))
    return 0 if (js_ok and py_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
