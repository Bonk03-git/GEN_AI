"""Spójność eksportu workflow n8n z plikami źródłowymi (bez modyfikacji repo)."""
import difflib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]  # katalog pl-preview-bot
WORKFLOW_JSON = ROOT / "n8n" / "premier_league_preview_bot.json"
NODES_DIR = ROOT / "n8n" / "nodes"
REF_RE = re.compile(r"""\$\(\s*(['"])(.+?)\1\s*\)""")


@pytest.fixture(scope="module")
def make_workflow():
    spec = importlib.util.spec_from_file_location("make_workflow", ROOT / "build" / "make_workflow.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # import nie zapisuje plików (zapis tylko w main())
    return mod


@pytest.fixture(scope="module")
def workflow():
    return json.loads(WORKFLOW_JSON.read_text(encoding="utf-8"))


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def test_generated_json_identical_to_repo(make_workflow, tmp_path):
    out = make_workflow.main(tmp_path / "wf.json")
    generated, committed = out.read_bytes(), WORKFLOW_JSON.read_bytes()
    if generated != committed:
        diff = "".join(list(difflib.unified_diff(
            committed.decode("utf-8", "replace").splitlines(True),
            generated.decode("utf-8", "replace").splitlines(True),
            "repo: n8n/premier_league_preview_bot.json", "wygenerowany (make_workflow.py)"))[:40])
        pytest.fail("eksport workflow różni się od wygenerowanego - uruchom python build/make_workflow.py\n"
                    f"(rozmiar repo={len(committed)} B, wygenerowany={len(generated)} B)\n{diff}")


def test_node_code_identical_to_source_files(make_workflow, workflow):
    mapping = make_workflow.NODE_FILES
    by_name = {n["name"]: n for n in workflow["nodes"]}
    code_nodes = {n["name"] for n in workflow["nodes"]
                  if n["type"] in ("n8n-nodes-base.code", "n8n-nodes-base.postgres")
                  and ("jsCode" in n["parameters"] or "query" in n["parameters"])}
    # zapis zapowiedzi ma zapytanie inline w make_workflow.py (bez pliku w n8n/nodes/)
    assert code_nodes - set(mapping) <= {"Zapisz zapowiedź w bazie"}, code_nodes - set(mapping)

    mismatched = []
    for name, fname in mapping.items():
        assert name in by_name, f"brak węzła {name!r} w JSON"
        params = by_name[name]["parameters"]
        code = params.get("jsCode", params.get("query"))
        if code != (NODES_DIR / fname).read_text(encoding="utf-8"):
            mismatched.append(f"{name} != n8n/nodes/{fname}")
    assert not mismatched, f"kod węzłów różni się od plików źródłowych: {mismatched}"


def test_telegram_nodes_use_escaped_html(workflow):
    # domyślny Markdown odrzuca tekst z niesparowanym "_" (np. "predicted_result") i alert by nie doszedł
    nodes = [n for n in workflow["nodes"] if n["type"] == "n8n-nodes-base.telegram"]
    assert len(nodes) == 4
    for n in nodes:
        assert n["parameters"]["additionalFields"]["parse_mode"] == "HTML", n["name"]
        assert "'&lt;'" in n["parameters"]["text"] and "'&amp;'" in n["parameters"]["text"], n["name"]


def test_node_references_exist(workflow):
    names = {n["name"] for n in workflow["nodes"]}
    refs = set()
    for n in workflow["nodes"]:
        for s in _strings(n["parameters"]):
            refs.update(m.group(2) for m in REF_RE.finditer(s))
    assert refs, "nie znaleziono żadnej referencji $('...') - test byłby pusty"
    missing = sorted(refs - names)
    assert missing == [], f"referencje do nieistniejących węzłów: {missing}"
