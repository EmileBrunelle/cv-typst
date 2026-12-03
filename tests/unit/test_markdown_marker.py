"""A test that reads the repo's own Markdown carries `pytest.mark.markdown`, so docs.yml (which alone runs on a push
that touches only `.md` files, see .github/workflows/ci.yml `paths`) cannot miss it.

Detection is by AST: a string constant ending in `.md` (a file name or a `*.md` glob) or naming SKILL.md, the CHANGELOG,
the GALLERY or the references tree. A module that only handles synthetic `.md` text is listed in TMP_ONLY with its reason.
The marker counts only as a real `pytestmark` assignment or `@pytest.mark.markdown` decorator.
"""
import ast

import pytest
from _paths import ROOT

TESTS = ROOT / "tests"
REPO_MD_NAMES = ("SKILL.md", "CHANGELOG", "GALLERY", "references/")
TMP_ONLY = {   # module -> why it is not a repo-Markdown reader
    "tests/unit/test_reference_format_rules.py": "checks synthetic (path, text) pairs",
    "tests/unit/test_markdown_marker.py": "this file",
    "tests/integration/test_behaviour.py": "tests/language/*-facts.md compiled with typst: ci.yml runs it (tests/**/*.md stay in its paths)",
    "tests/unit/test_gates_facts_query.py": "facts.md written in tmp_path",
    "tests/unit/test_input_limits.py": "facts.md written in tmp_path",
    "tests/unit/test_verify_cv_files.py": "facts.md and review.md written in tmp_path",
    "tests/unit/test_verify_declared.py": "review.md written in tmp_path",
    "tests/unit/test_verify_placeholders.py": "facts.md written in tmp_path",
    "tests/unit/test_verify_review_record.py": "review.md written in tmp_path",
}


def _constants(tree: ast.Module) -> list[str]:
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings]


def _reads_repo_markdown(source: str) -> bool:
    """Any string constant ending in `.md` (a name or a `*.md` glob), or naming SKILL.md, the CHANGELOG, the GALLERY or
    the references tree. Docstrings are prose and do not count."""
    tree = ast.parse(source)
    if any(c.endswith(".md") or any(name in c for name in REPO_MD_NAMES) for c in _constants(tree)):
        return True
    # a bare "references" is a path only as an operand of `/` (a dict key or a field name is not)
    return any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div)
               and any(isinstance(o, ast.Constant) and o.value == "references" for o in (n.left, n.right))
               for n in ast.walk(tree))


def _is_marker(node: ast.expr) -> bool:
    return (isinstance(node, ast.Attribute) and node.attr == "markdown"
            and isinstance(node.value, ast.Attribute) and node.value.attr == "mark"
            and isinstance(node.value.value, ast.Name) and node.value.value.id == "pytest")


def _has_marker(source: str) -> bool:
    """A real `pytestmark = pytest.mark.markdown` (alone or in a list) or an `@pytest.mark.markdown` decorator."""
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in n.targets):
            vals = n.value.elts if isinstance(n.value, (ast.List, ast.Tuple)) else [n.value]
            if any(_is_marker(v) for v in vals):
                return True
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and any(_is_marker(d) for d in n.decorator_list):
            return True
    return False


def _modules():
    return sorted(p for p in TESTS.rglob("*.py") if p.name.startswith("test_") and "mutants" not in p.parts)


@pytest.mark.parametrize("path", _modules(), ids=lambda p: str(p.relative_to(ROOT)))
def test_markdown_readers_carry_the_marker(path):
    rel = str(path.relative_to(ROOT))
    source = path.read_text(encoding="utf-8")
    if rel in TMP_ONLY:
        return
    if _reads_repo_markdown(source):
        assert _has_marker(source), f"{rel} reads repo Markdown: add `pytestmark = pytest.mark.markdown` (docs.yml runs it)"


@pytest.mark.parametrize("source", [
    'x = (ROOT / "references/design/core.md").read_text()\n',
    'R = Path(__file__).parents[2]; y = (R / "SKILL.md")\n',
    'files = sorted(d.glob("**/*.md"))\n',
    'd = ROOT / "references" / "x"\n',
    'p = ROOT / "CHANGELOG.md"\n',
])
def test_detector_flags_readers(source):
    assert _reads_repo_markdown(source)


def test_detector_ignores_a_bare_references_key():
    assert not _reads_repo_markdown('flat = {"references": 0}\n')


def test_detector_ignores_docstrings_and_non_markdown_strings():
    assert not _reads_repo_markdown('"""mentions SKILL.md"""\nf = 1\n')
    assert not _reads_repo_markdown('def f():\n    """reads references/x.md"""\n    return "abc"\n')


def test_a_tmp_markdown_file_is_still_flagged_so_it_must_be_listed():
    assert _reads_repo_markdown('f = tmp_path / "facts.md"\n')


@pytest.mark.parametrize("source", [
    "import pytest\npytestmark = pytest.mark.markdown\n",
    "import pytest\npytestmark = [pytest.mark.slow, pytest.mark.markdown]\n",
    "import pytest\n@pytest.mark.markdown\ndef test_a(): pass\n",
    "import pytest\n@pytest.mark.markdown\nclass TestA: pass\n",
])
def test_marker_found_by_ast(source):
    assert _has_marker(source)


@pytest.mark.parametrize("source", [
    "# pytestmark = pytest.mark.markdown\n",
    'x = "pytestmark = pytest.mark.markdown"\n',
    '"""pytestmark = pytest.mark.markdown"""\n',
    "import pytest\npytestmark = pytest.mark.slow\n",
    "import pytest\nother = pytest.mark.markdown\n",
])
def test_marker_in_comment_string_or_other_name_is_not_accepted(source):
    assert not _has_marker(source)


def test_tmp_only_entries_exist():
    assert all((ROOT / rel).is_file() for rel in TMP_ONLY)
