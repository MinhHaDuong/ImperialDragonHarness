"""check-staging: a project names its bibliography; underscore directories.

Pure logic, no Zotero: discovery of a `.bib` supplied by --bib or
`bib_paths`, the filter of `_superseded/`-style directories, and the shape of
what reaches the lookup. The same flows against a live client (the stored
`michaelowa2011.pdf` positive control) are in test_zotero_find_work.py.
"""

import argparse
import json
from pathlib import Path

import pytest

import zotero_live

zi = zotero_live.helper_module()

DEEP_BIB = "deliverables/_shared/bibliography/main.bib"
BIB = """\
@article{michaelowa2011,
  title = {Aid effectiveness for climate change mitigation and adaptation},
  author = {Michaelowa, Axel},
  year = {2011},
  file = {docs/articles/michaelowa2011.pdf}
}
"""


@pytest.fixture(autouse=True)
def no_desktop_database(tmp_path, monkeypatch):
    monkeypatch.setenv("ZOTERO_DATA_DIR", str(tmp_path / "no-database"))


def project(tmp_path: Path) -> Path:
    """A project shaped like the nominating one: a bibliography three
    levels down, files named by key, a superseded directory."""
    bib = tmp_path / DEEP_BIB
    bib.parent.mkdir(parents=True)
    bib.write_text(BIB)
    articles = tmp_path / "docs" / "articles"
    (articles / "_superseded").mkdir(parents=True)
    for name in ("michaelowa2011.pdf", "ghost2020.pdf",
                 "_superseded/old2001.pdf"):
        (articles / name).write_bytes(b"%PDF-1.4")
    return tmp_path


def names(found):
    return sorted(p.name for p in found["orphans"])


def test_a_bib_three_levels_down_is_invisible_by_default(tmp_path):
    """Control for the cases below: the default discovery does not find it."""
    root = project(tmp_path)
    found = zi.discover_directory(root, Path("docs/articles"))
    assert found["linked"] == [] and found["bib_files"] == []
    assert "michaelowa2011.pdf" in names(found)


def test_a_named_bib_links_its_file_under_dir(tmp_path):
    root = project(tmp_path)
    found = zi.discover_directory(root, Path("docs/articles"), [DEEP_BIB])
    (linked,) = found["linked"]
    assert linked["path"].name == "michaelowa2011.pdf"
    assert linked["key"] == "michaelowa2011"
    assert "Aid effectiveness" in linked["entry"]["title"]
    assert "michaelowa2011.pdf" not in names(found)
    assert found["errors"] == []
    assert "ghost2020.pdf" in names(found), "an undescribed file stays an orphan"


def test_a_named_bib_joins_the_default_discovery(tmp_path):
    root = project(tmp_path)
    (root / "refs.bib").write_text("@article{r, title={T}, file={docs/r.pdf}}\n")
    (root / "docs" / "r.pdf").write_bytes(b"%PDF-1.4")
    found = zi.discover_reconcile_files(root, [DEEP_BIB])
    assert {b.name for b in found["bib_files"]} == {"refs.bib", "main.bib"}
    assert {p["path"].name for p in found["linked"]} == {
        "r.pdf", "michaelowa2011.pdf"}


def test_a_named_bib_that_is_missing_or_outside_is_an_error(tmp_path):
    root = project(tmp_path)
    found = zi.discover_directory(root, Path("docs/articles"),
                                  ["nope.bib", "../elsewhere.bib"])
    assert any("not found: nope.bib" in e for e in found["errors"])
    assert any("outside repository: ../elsewhere.bib" in e
               for e in found["errors"])


def test_bib_paths_come_from_the_project_config(tmp_path):
    root = project(tmp_path)
    assert zi.project_bib_paths(root) == []
    (root / ".zotero-reconcile.json").write_text(
        json.dumps({"bib_paths": [DEEP_BIB]}))
    assert zi.project_bib_paths(root) == [DEEP_BIB]
    (root / ".zotero-reconcile.json").write_text('{"bib_paths": "main.bib"}')
    try:
        zi.project_bib_paths(root)
    except ValueError as exc:
        assert "bib_paths" in str(exc)
    else:
        raise AssertionError("a malformed bib_paths must not be ignored")


def test_underscore_directories_are_reported_unless_skipped(tmp_path):
    root = project(tmp_path)
    assert "old2001.pdf" in names(zi.discover_directory(root, Path("docs/articles")))
    skipped = zi.discover_directory(root, Path("docs/articles"), None, True)
    assert "old2001.pdf" not in names(skipped)
    assert "ghost2020.pdf" in names(skipped), "only underscore directories go"
    assert "old2001.pdf" not in names(
        zi.discover_reconcile_files(root, [DEEP_BIB], True))


def _link(root, *files):
    bib = root / "refs.bib"
    bib.write_text("".join(
        "@article{k%d, title={T}, file={%s}}\n" % (i, f)
        for i, f in enumerate(files)))
    return bib


def test_skip_underscore_dirs_also_drops_linked_files(tmp_path):
    root = project(tmp_path)
    _link(root, "docs/articles/_superseded/old2001.pdf",
          "docs/articles/ghost2020.pdf")
    for found in (
            zi.discover_directory(root, Path("docs/articles"), ["refs.bib"], True),
            zi.discover_reconcile_files(root, None, True)):
        assert [p["path"].name for p in found["linked"]] == ["ghost2020.pdf"]
        assert "old2001.pdf" not in names(found)
    kept = zi.discover_reconcile_files(root, None, False)
    assert {p["path"].name for p in kept["linked"]} == {
        "old2001.pdf", "ghost2020.pdf"}


def test_a_linked_markdown_file_is_never_reported(tmp_path):
    root = project(tmp_path)
    (root / "docs" / "articles" / "note.md").write_text("# note")
    _link(root, "docs/articles/note.md", "docs/articles/ghost2020.pdf")
    found = zi.discover_reconcile_files(root)
    assert [p["path"].name for p in found["linked"]] == ["ghost2020.pdf"]
    assert found["errors"] == []


def test_a_symlinked_bib_named_too_is_read_once(tmp_path):
    root = project(tmp_path)
    real = _link(root, "docs/articles/ghost2020.pdf")
    (root / "deliverables" / "link.bib").symlink_to(real)
    found = zi.discover_reconcile_files(root, ["deliverables/link.bib"])
    assert [p["path"].name for p in found["linked"]] == ["ghost2020.pdf"]
    assert found["errors"] == []


def test_the_bib_title_reaches_the_lookup_and_an_undescribed_key_is_unidentified(
        tmp_path, monkeypatch, capsys):
    """Through cmd_check_staging, with the library lookup stubbed at its
    seam (find_work): the title the lookup receives for the keyed file is
    the .bib's, and a keyed file the .bib does not describe is looked up
    by nothing and reported unidentified, never guessed."""
    root = project(tmp_path)
    asked = {}

    def fake_find_work(libs, **kw):
        asked[kw["pdf_path"].name] = kw
        usable = kw["title"] and len(kw["title"].split()) >= 3
        return {"verdict": "none" if usable else "unchecked", "matches": [],
                "candidates": [], "consulted": ["title"] if usable else [],
                "skipped": []}

    monkeypatch.setattr(zi, "find_work", fake_find_work)
    monkeypatch.setattr(zi, "ensure_zotero", lambda: None)
    monkeypatch.setattr(zi, "libraries", lambda library: [])
    monkeypatch.setattr(zi, "zotero_url", lambda: "http://stub")
    args = argparse.Namespace(root=str(root), dir="docs/articles", out=None,
                              apply=False, edit=False, library="user",
                              bib=[DEEP_BIB], skip_underscore_dirs=True)
    assert zi.cmd_check_staging(args) == 0
    report = json.loads(capsys.readouterr().out)
    rows = {r["file"]: r["verdict"] for r in report["rows"]}
    assert "Aid effectiveness" in asked["michaelowa2011.pdf"]["title"]
    assert rows["michaelowa2011.pdf"] == "absent", "negative control shape"
    assert rows["ghost2020.pdf"] == "unidentified"
    assert "old2001.pdf" not in asked


def _audit(tmp_path, monkeypatch, name, embedded, bib_entry=None):
    """audit_one with the library lookup stubbed at its seam: no match,
    only the title consulted."""
    path = tmp_path / name
    path.write_bytes(b"%PDF-1.4\n")
    monkeypatch.setattr(zi, "_pdf_info",
                        lambda p: {"Title": embedded, "Author": ""})
    monkeypatch.setattr(zi, "text_identifiers",
                        lambda p: ({}, "no text"))

    def fake_find_work(libs, **kw):
        return {"verdict": "none", "matches": [], "candidates": [],
                "consulted": ["title"], "skipped": []}

    monkeypatch.setattr(zi, "find_work", fake_find_work)
    return zi.audit_one(path, [], bib_entry)["verdict"]


EMBEDDED = "Carbon pricing and household welfare effects"


def test_an_embedded_title_that_matches_nothing_is_unidentified(
        tmp_path, monkeypatch):
    """A title read from the PDF container is a hint: a miss is never
    absent."""
    assert _audit(tmp_path, monkeypatch, "scan0001.pdf",
                  EMBEDDED) == "unidentified"


def test_a_bib_title_that_matches_nothing_is_still_absent(
        tmp_path, monkeypatch):
    """Control: the same title given by a .bib entry may conclude absent."""
    assert _audit(tmp_path, monkeypatch, "scan0001.pdf", "",
                  {"title": EMBEDDED, "_type": "article"}) == "absent"


def test_an_embedded_title_beside_a_missed_bib_doi_is_absent(
        tmp_path, monkeypatch):
    """Control: a consulted given identifier still lets a miss say absent."""
    path = tmp_path / "scan0001.pdf"
    path.write_bytes(b"%PDF-1.4\n")
    monkeypatch.setattr(zi, "_pdf_info",
                        lambda p: {"Title": EMBEDDED, "Author": ""})
    monkeypatch.setattr(zi, "find_work", lambda libs, **kw: {
        "verdict": "none", "matches": [], "candidates": [],
        "consulted": ["doi", "title"], "skipped": []})
    row = zi.audit_one(path, [], {"doi": "10.1234/x", "_type": "article"})
    assert row["verdict"] == "absent"


def test_project_excludes_bib_links_and_orphans_in_both_modes(tmp_path, monkeypatch, capsys):
    root = project(tmp_path)
    (root / ".zotero-reconcile.json").write_text(json.dumps({
        "bib_paths": [DEEP_BIB],
        "exclude": ["docs/**/michaelowa*.pdf", "docs/articles/_superseded"],
    }))
    monkeypatch.setattr(zi, "ensure_zotero", lambda: None)
    monkeypatch.setattr(zi, "libraries", lambda library: [])
    # Discovery alone is under test. Inspect the discovered files at the audit boundary.
    seen = []

    def audit(root, found, libs):
        seen.append((found["linked"], names(found), found["bib_files"]))
        return [], found["errors"], {"status": "built"}

    monkeypatch.setattr(zi, "audit_sources", audit)
    for directory in (None, "docs/articles"):
        args = argparse.Namespace(root=str(root), dir=directory, out=None)
        assert zi.cmd_check_staging(args) == 0, capsys.readouterr()
        assert seen[-1] == ([], ["ghost2020.pdf"], [root / DEEP_BIB])


def test_malformed_exclude_cannot_silently_widen_discovery(tmp_path, capsys):
    (tmp_path / ".zotero-reconcile.json").write_text('{"exclude": "docs/*.png"}')
    args = argparse.Namespace(root=str(tmp_path), dir=None, out=None)
    assert zi.cmd_check_staging(args) == 1
    assert "exclude" in json.loads(capsys.readouterr().out)["error"]



def test_staging_reuses_lookups_and_preserves_verdicts(tmp_path, monkeypatch):
    title = "Effects from unexpected policy changes"
    match = zi.work_record({"key": "MATCH", "data": {
        "title": title, "DOI": "10.1234/held", "itemType": "journalArticle"}}, "user")
    candidate = {**match, "key": "CANDIDATE", "DOI": ""}
    searches, children = [], []

    def search(z, lib_id, query, limit=None):
        searches.append((query, limit))
        return [match, candidate]

    def attachments(z, lib_id, key):
        children.append(key)
        return [{"linkMode": "imported_file", "md5": "other", "size": None,
                 "contentType": "application/pdf"}]

    monkeypatch.setattr(zi, "search_works", search)
    monkeypatch.setattr(zi, "_file_attachments", attachments)
    index = {"status": "built", "by_md5": {}}
    monkeypatch.setattr(zi, "hash_index", lambda libs: index)
    libs = [("user", object())]
    sources = []
    for n, doi in enumerate(["10.1234/held", "10.1234/held", "10.1234/missing"]):
        path = tmp_path / f"note-{n}.html"
        path.write_text(f"<p>{n}</p>")
        sources.append({"path": path, "bib": tmp_path / "references.bib", "key": str(n),
                        "entry": {"title": title, "doi": doi, "_type": "article"}})
    expected = [zi.audit_one(s["path"], libs, s["entry"], index) for s in sources]
    assert [r["verdict"] for r in expected] == [
        "work_present_with_file", "work_present_with_file", "candidates"]
    found = {"linked": sources, "orphans": [], "errors": []}

    for _ in range(2):
        searches.clear()
        children.clear()
        rows, errors, _ = zi.audit_sources(tmp_path, found, libs)
        assert not errors
        assert [{k: row[k] for k in baseline} for row, baseline in zip(rows, expected,
                                                                     strict=True)] == expected
        assert children == ["MATCH"]
        assert searches == [("10.1234/held", None), (title, zi.CANDIDATES),
                            ("10.1234/missing", None)]


def test_staging_report_includes_time_and_request_counts(tmp_path, monkeypatch, capsys):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "untitled.html").write_text("<p>Test.</p>")
    monkeypatch.setattr(zi, "ensure_zotero", lambda: None)
    def libraries(library):
        # Exercise the request hook using constructed requests, including a
        # pagination request, without making a network connection.
        with zi.http_client() as client:
            base = "http://127.0.0.1/api/users/0/items"
            for path in ("?itemType=attachment", "?itemType=attachment&start=100",
                         "?itemKey=MATCH", "/top?q=10.1234/held&limit=100",
                         f"/top?q=unknown+paper&limit={zi.CANDIDATES}", "/MATCH/children",
                         "/MATCH"):
                request = client.build_request("GET", base + path)
                for hook in client.event_hooks["request"]:
                    hook(request)
        return []

    monkeypatch.setattr(zi, "libraries", libraries)
    args = argparse.Namespace(root=str(tmp_path), dir=None, out=str(tmp_path / "report.json"))
    assert zi.cmd_check_staging(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["wall_seconds"] >= 0
    assert report["requests"] == {
        "md5_index": 2, "works_by_key": 1, "quick_search": 1,
        "title_search": 1, "children": 1, "other": 1,
    }
    artifact = json.loads(Path(args.out).read_text())
    assert artifact["requests"] == report["requests"]
    assert artifact["wall_seconds"] == report["wall_seconds"]
    with zi.http_client() as client:
        assert client.event_hooks["request"] == []


def test_default_discovery_scans_docs_beside_a_bib_without_file_links(tmp_path):
    (tmp_path / "refs.bib").write_text("@article{r, title={T}}\n")
    (tmp_path / "docs" / "sub").mkdir(parents=True)
    (tmp_path / "docs" / "a.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "docs" / "sub" / "_old").mkdir()
    (tmp_path / "docs" / "sub" / "_old" / "b.pdf").write_bytes(b"%PDF-1.4")
    found = zi.discover_reconcile_files(tmp_path)
    assert found["errors"] == []
    assert names(found) == ["a.pdf", "b.pdf"]
    assert names(zi.discover_reconcile_files(tmp_path, None, True)) == ["a.pdf"]
    assert names(zi.discover_reconcile_files(
        tmp_path, None, False, (("docs", "a.pdf"),))) == ["b.pdf"]


def test_default_discovery_adds_docs_to_dirs_inferred_from_links(tmp_path):
    (tmp_path / "refs.bib").write_text(
        "@article{r, title={T}, file={papers/r.pdf}}\n")
    (tmp_path / "papers").mkdir()
    (tmp_path / "papers" / "r.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "loose.pdf").write_bytes(b"%PDF-1.4")
    found = zi.discover_reconcile_files(tmp_path)
    assert names(found) == ["loose.pdf"]
    assert (tmp_path.resolve() / "docs") in found["staging_dirs"]


def test_a_bib_with_nothing_to_scan_is_still_an_error(tmp_path):
    (tmp_path / "refs.bib").write_text("@article{r, title={T}}\n")
    assert zi.discover_reconcile_files(tmp_path)["errors"]
