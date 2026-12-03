"""Report-only staging with a fixture database and an in-process API library."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

import zotero_live

zi = zotero_live.helper_module()

# Userdata schema subset from Zotero 10 (version 130).
SCHEMA = """
CREATE TABLE version (schema TEXT PRIMARY KEY, version INT NOT NULL);
INSERT INTO version VALUES ('userdata', 130);
CREATE TABLE libraries (libraryID INTEGER PRIMARY KEY, type TEXT NOT NULL);
INSERT INTO libraries VALUES (1, 'user'), (3, 'group');
CREATE TABLE groups (groupID INTEGER PRIMARY KEY, libraryID INT NOT NULL UNIQUE);
INSERT INTO groups VALUES (19, 3);
CREATE TABLE itemTypes (itemTypeID INTEGER PRIMARY KEY, typeName TEXT);
INSERT INTO itemTypes VALUES (1, 'journalArticle'), (2, 'book'),
    (3, 'bookSection'), (4, 'attachment'), (5, 'preprint');
CREATE TABLE items (itemID INTEGER PRIMARY KEY, itemTypeID INT NOT NULL,
    libraryID INT NOT NULL, key TEXT NOT NULL, dateModified TIMESTAMP NOT NULL);
CREATE TABLE deletedItems (itemID INTEGER PRIMARY KEY);
CREATE TABLE fields (fieldID INTEGER PRIMARY KEY, fieldName TEXT);
INSERT INTO fields VALUES (1, 'title'), (2, 'DOI'), (3, 'ISBN'),
    (4, 'extra'), (5, 'url'), (6, 'date'), (7, 'archiveID');
CREATE TABLE itemDataValues (valueID INTEGER PRIMARY KEY, value UNIQUE);
CREATE TABLE itemData (itemID INT, fieldID INT, valueID INT, PRIMARY KEY (itemID, fieldID));
CREATE TABLE itemCreators (itemID INT, creatorID INT, orderIndex INT);
CREATE TABLE creators (creatorID INTEGER PRIMARY KEY, firstName TEXT, lastName TEXT);
CREATE TABLE itemAttachments (itemID INTEGER PRIMARY KEY, parentItemID INT, linkMode INT,
    contentType TEXT, storageHash TEXT, storageModTime INT, path TEXT);
CREATE TABLE fulltextWords (wordID INTEGER PRIMARY KEY, word TEXT NOT NULL UNIQUE);
CREATE TABLE fulltextItemWords (wordID INT, itemID INT, PRIMARY KEY (wordID, itemID));
CREATE TABLE fulltextItems (itemID INTEGER PRIMARY KEY);
"""

LINK_MODES = ["imported_file", "imported_url", "linked_file", "linked_url"]


class FakeLibrary:
    def __init__(self):
        self.records = []
        self.queries = []
        self.fulltext = {}

    def everything(self, records):
        return records

    def top(self, *, q, qmode, limit):
        assert qmode == "everything"
        self.queries.append(q)
        words = q.casefold().split()
        hits = []
        for record in self.records:
            data = record["data"]
            if data.get("deleted") or data.get("parentItem"):
                continue
            children = self.children(record["key"], limit=limit)
            fulltext = [token for item in [record, *children]
                        for token in self.fulltext.get(item["key"], "").casefold().split()]
            metadata = json.dumps(data, ensure_ascii=False).casefold()
            if all(word in metadata or any(token.startswith(word) for token in fulltext)
                   for word in words):
                hits.append(record)
        return hits[:limit]

    def items(self, *, itemType=None, itemKey=None, limit):
        return [r for r in self.records if not r["data"].get("deleted")
                and (r["data"]["itemType"] == itemType if itemType else
                     r["key"] in itemKey.split(","))]

    def children(self, key, *, limit):
        return [r for r in self.records if r["data"].get("parentItem") == key
                and not r["data"].get("deleted")]

    links = {}


@pytest.fixture
def library(tmp_path, monkeypatch):
    data_dir = tmp_path / "Zotero #1"
    data_dir.mkdir()
    monkeypatch.setenv("ZOTERO_DATA_DIR", str(data_dir))
    db = data_dir / "zotero.sqlite"
    docs = tmp_path / "docs"
    docs.mkdir()
    clients = {"user": FakeLibrary(), "19": FakeLibrary()}
    monkeypatch.setattr(zi, "libraries", lambda scope: list(clients.items())
                        if scope == "all" else [(scope, clients[scope])])
    monkeypatch.setattr(zi, "ensure_zotero", lambda: None)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.executescript(SCHEMA)

        def item(key, kind=1, group=False, deleted=False, **fields):
            lib = 3 if group else 1
            cursor = conn.execute("INSERT INTO items VALUES (NULL, ?, ?, ?, '2026-01-01')",
                                  (kind, lib, key))
            iid = cursor.lastrowid
            data = {"itemType": ["", "journalArticle", "book", "bookSection",
                                 "attachment", "preprint"][kind], **fields}
            if deleted:
                conn.execute("INSERT INTO deletedItems VALUES (?)", (iid,))
                data["deleted"] = 1
            for field, value in fields.items():
                conn.execute("INSERT OR IGNORE INTO itemDataValues (value) VALUES (?)", (value,))
                conn.execute("""INSERT INTO itemData
                    SELECT ?, fieldID, valueID FROM fields, itemDataValues
                    WHERE fieldName = ? AND value = ?""", (iid, field, value))
            record = {"key": key, "data": data}
            clients["19" if group else "user"].records.append(record)
            return iid, record

        def attachment(key, parent=None, payload=None, mode=0, size_only=False, deleted=False):
            iid, record = item(key, kind=4, deleted=deleted, title=key)
            parent_id, parent_key = (parent[0], parent[1]["key"]) if parent else (None, None)
            raw = "storage:held.pdf"
            md5 = None
            if payload is not None:
                staged = docs / f"{key}.html"
                staged.write_text(payload)
                md5 = zi.file_md5(staged)
            if size_only:
                stored = data_dir / "storage" / key / "held.pdf"
                stored.parent.mkdir(parents=True)
                stored.write_bytes(b"physical file with no storage hash")
                record["links"] = {"enclosure": {"length": stored.stat().st_size,
                                                 "href": stored.as_uri()}}
            conn.execute("INSERT INTO itemAttachments VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (iid, parent_id, mode, "application/pdf", md5, 123, raw))
            record["data"].update(parentItem=parent_key, linkMode=LINK_MODES[mode],
                                  contentType="application/pdf", md5=md5, path=raw)
            return iid

        work = item("HASFILE", DOI="10.1234/held")
        archive = attachment("BYHASH", parent=work, payload="exact copy")
        clients["user"].fulltext["BYHASH"] = "stratospheric monograph bibliography"
        conn.execute("INSERT INTO fulltextItems VALUES (?)", (archive,))
        for word in clients["user"].fulltext["BYHASH"].split():
            cursor = conn.execute("INSERT INTO fulltextWords (word) VALUES (?)", (word,))
            conn.execute("INSERT INTO fulltextItemWords VALUES (?, ?)", (cursor.lastrowid, archive))
        attachment("STANDALONE", payload="standalone copy")
        trashed = item("DELETED", DOI="10.1234/deleted", deleted=True)
        attachment("TRASHPARENT", parent=trashed, payload="under a deleted parent")
        attachment("TRASHATT", parent=work, payload="deleted child", deleted=True)
        size_only = item("SIZEONLY", DOI="10.1234/size", title="Stored Missing Hash")
        attachment("SIZEATT", parent=size_only, size_only=True)
        preprint = item("ARCHIVE", kind=5, archiveID="arXiv:2401.01234v2")
        attachment("LINKONLY", parent=preprint, mode=3)
        attachment("EMPTYATT", parent=preprint)
        item("VOLUME", kind=2, ISBN="0-306-40615-2")
        item("CHAPTER", kind=3, ISBN="978-0-306-40615-7")
        item("HANDLE", url="https://hdl.handle.net/10419/12345")
        item("URL", url="https://publisher.example/held")
        item("GROUP", group=True, extra="DOI: 10.1234/group")
        title, record = item("TITLE", title="Unexpected Turbine Quasar", date="2023-00-00 2023")
        record["data"]["date"] = "2023"
        conn.execute("INSERT INTO creators VALUES (1, 'Ada', 'Polo')")
        conn.execute("INSERT INTO itemCreators VALUES (?, 1, 0)", (title,))
        record["data"]["creators"] = [{"firstName": "Ada", "lastName": "Polo"}]
    return db, docs, clients


def run_check(docs, capsys, *, stderr=None, **kwargs):
    bib = ["refs.bib"] if (docs.parent / "refs.bib").exists() else []
    args = argparse.Namespace(root=str(docs.parent), dir="docs", out=None,
                              bib=bib, **kwargs)
    assert zi.cmd_check_staging(args) == 0
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    if stderr is not None:
        stderr.append(captured.err)
    return report


def test_sqlite_and_api_staging_verdicts_agree(library, monkeypatch, capsys):
    db, docs, clients = library
    entries = {
        "doi": ("article", "doi={10.1234/HELD}", "work_present_with_file", "HASFILE"),
        "size": ("article", "doi={10.1234/size}", "work_present_with_file", "SIZEONLY"),
        "isbn": ("book", "isbn={978-0-306-40615-7}", "work_present_no_file", "VOLUME"),
        "chapter": ("incollection", "isbn={978-0-306-40615-7}", "unidentified", None),
        "arxiv": ("article", "eprint={2401.01234}", "work_present_no_file", "ARCHIVE"),
        "handle": ("article", "url={https://hdl.handle.net/10419/12345}",
                   "work_present_no_file", "HANDLE"),
        "candidate": ("article", "title={Unexpected Turbine Quasar}", "candidates", None),
        "fulltext": ("article", "title={Strato Monograph Biblio}", "candidates", None),
        "deleted": ("article", "doi={10.1234/deleted}", "absent", None),
        "group": ("article", "doi={10.1234/group}", "work_present_no_file", "GROUP"),
    }
    bib = []
    for name, (kind, fields, _, _) in entries.items():
        (docs / f"{name}.html").write_text(name)
        bib.append(f"@{kind}{{{name}, {fields}, file={{docs/{name}.html}}}}")
    (docs.parent / "refs.bib").write_text("\n".join(bib))
    (docs / "unknown.html").write_text("nothing here")
    url_probe = docs / "url.html"
    url_probe.write_text("receipt identifies this snapshot")
    (docs / ".receipts.jsonl").write_text(json.dumps({
        "md5": zi.file_md5(url_probe), "path": str(url_probe),
        "url": "https://PUBLISHER.example/held/#anchor",
    }) + "\n")

    baseline = run_check(docs, capsys, library="all", edit=True)
    for client in clients.values():
        client.queries.clear()
    actual = run_check(docs, capsys, library="all")
    assert actual["library"]["source"] == zi.SQLITE_SOURCE
    # The flag is the one thing a snapshot row carries that an API row cannot.
    assert [{k: v for k, v in r.items() if k != "snapshot_unverified"}
            for r in actual["rows"]] == baseline["rows"]
    rows = {r["file"]: r for r in actual["rows"]}
    assert rows["BYHASH.html"]["verdict"] == "identical"
    assert rows["STANDALONE.html"]["standalone"]
    assert rows["TRASHPARENT.html"]["verdict"] == "unidentified"
    assert rows["TRASHATT.html"]["verdict"] == "unidentified"
    assert rows["unknown.html"]["verdict"] == "unidentified"
    assert rows["url.html"]["zotero_key"] == "URL"
    assert rows["candidate.html"]["candidates"][0]["creators"] == ["Polo"]
    for name, (_, _, verdict, key) in entries.items():
        assert (rows[f"{name}.html"]["verdict"], rows[f"{name}.html"]["zotero_key"]) == (
            verdict, key)
    assert rows["fulltext.html"]["candidates"][0]["key"] == "HASFILE"
    assert all(not client.queries for client in clients.values())
    assert actual["sqlite"]["items"] >= 10
    assert actual["sqlite"]["attachments"] >= 5
    assert actual["sqlite"]["seconds"] >= 0
    assert actual["sqlite"]["lookups"] > 0
    assert actual["sqlite"]["index_build_seconds"] >= 0
    assert actual["requests"] and sum(actual["requests"].values()) == 0
    assert actual["wall_seconds"] >= 0
    personal = run_check(docs, capsys, library="user")
    assert personal["summary"]["work_present_no_file"] == (
        actual["summary"]["work_present_no_file"] - 1)


def test_compatible_userdata_version_needs_no_api(library, monkeypatch, capsys):
    db, docs, _ = library
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE version SET version = 131")
    (docs / "missing.html").write_text("missing with a curated DOI")
    (docs.parent / "refs.bib").write_text(
        "@article{missing, doi={10.1234/absent}, file={docs/missing.html}}")
    monkeypatch.setattr(zi, "ensure_zotero", lambda: pytest.fail("used the fallback API"))
    actual = run_check(docs, capsys)
    assert actual["library"]["source"] == zi.SQLITE_SOURCE
    assert actual["sqlite"]["userdata_version"] == 131
    assert actual["summary"]["absent"] == 1
    assert sum(actual["requests"].values()) == 0


def test_legacy_fulltext_requires_all_term_prefixes(library, monkeypatch, capsys):
    _, docs, _ = library
    names = ("Strato Monograph Biblio", "Spheric Monograph Biblio",
             "Strato Monograph Missing")
    for title in names:
        (docs / f"{title}.html").write_text("no metadata")
    monkeypatch.setattr(zi, "ensure_zotero", lambda: pytest.fail("used the fallback API"))
    actual = run_check(docs, capsys)
    rows = {r["file"]: r for r in actual["rows"]}
    assert rows[f"{names[0]}.html"]["candidates"][0]["key"] == "HASFILE"
    assert all(rows[f"{title}.html"]["verdict"] == "unidentified" for title in names[1:])


def test_zotero_10_fulltext_sidecar(library, monkeypatch, capsys):
    db, docs, _ = library
    with closing(sqlite3.connect(db)) as conn, conn:
        item, = conn.execute("SELECT itemID FROM items WHERE key = 'BYHASH'").fetchone()
        conn.executescript("""
            UPDATE version SET version = 131;
            DROP TABLE fulltextItemWords;
            DROP TABLE fulltextWords;
        """)
    sidecar = db.with_name("fulltext.sqlite")
    with closing(sqlite3.connect(sidecar)) as conn, conn:
        conn.executescript("""
            CREATE VIRTUAL TABLE fulltextContent USING fts5(
                text, content='', contentless_delete=1);
            CREATE VIRTUAL TABLE fulltextContentCJK USING fts5(
                text, tokenize='ascii', content='', contentless_delete=1);
        """)
        conn.execute("INSERT INTO fulltextContent (rowid, text) VALUES (?, ?)",
                     (item, "stratospheric monograph bibliography"))
        conn.execute("INSERT INTO fulltextContentCJK (rowid, text) VALUES (?, ?)",
                     (item, "地球 球環 環境 海洋 洋循 循環 気候 候変 変動"))
    (docs / "Strato Monograph Biblio.html").write_text("no metadata")
    (docs / "地球環境 海洋循環 気候変動.html").write_text("no metadata")
    monkeypatch.setattr(zi, "ensure_zotero", lambda: pytest.fail("used the fallback API"))
    actual = run_check(docs, capsys)
    assert actual["library"]["source"] == zi.SQLITE_SOURCE
    assert actual["sqlite"]["userdata_version"] == 131
    candidates = [r for r in actual["rows"] if r["verdict"] == "candidates"]
    assert len(candidates) == 2
    assert all(r["candidates"][0]["key"] == "HASFILE" for r in candidates)


def test_title_candidate_cap_preserves_modified_order(library, capsys):
    db, docs, _ = library
    with closing(sqlite3.connect(db)) as conn, conn:
        for i in range(30):
            item = conn.execute("INSERT INTO items VALUES (NULL, 1, 1, ?, ?)",
                                (f"CAP{i}", f"2026-03-{i // 2 + 1:02}")).lastrowid
            conn.execute("""INSERT INTO itemData
                SELECT ?, 1, valueID FROM itemDataValues WHERE value = 'Unexpected Turbine Quasar'
                """, (item,))
    (docs / "Expected Turbine Quasar.html").write_text("metadata substring match")
    actual = run_check(docs, capsys)
    row = next(r for r in actual["rows"] if r["verdict"] == "candidates")
    order = sorted(range(30), key=lambda i: (-(i // 2), i))
    assert [r["key"] for r in row["candidates"]] == [f"CAP{i}" for i in order[:25]]


def test_normalized_query_memo_across_files_and_audit_passes(library, monkeypatch, capsys):
    _, docs, _ = library
    for name in ("one", "two"):
        (docs / f"{name}.pdf").write_text(name)
    titles = iter(["Unexpected Turbine Quasar", "QUASAR Turbine Unexpected"])
    monkeypatch.setattr(zi, "_pdf_info", lambda p: {"Title": next(titles), "Author": ""})
    monkeypatch.setattr(zi, "text_identifiers", lambda p: ({"doi": "10.1234/absent"}, None))
    actual = run_check(docs, capsys)
    assert actual["summary"]["candidates"] == 2
    assert actual["sqlite"]["query_lookups"] == {"title": 1, "identifier": 1}


@pytest.mark.parametrize("failures", [1, 2])
def test_sqlite_database_error_retries_once(library, monkeypatch, capsys, failures):
    db, docs, _ = library
    original = sqlite3.connect
    calls = []

    def connect(database, **kwargs):
        calls.append(database)
        if len(calls) <= failures:
            raise sqlite3.DatabaseError("concurrent change")
        return original(database, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect)
    stderr = []
    actual = run_check(docs, capsys, stderr=stderr)
    if failures == 2:
        assert "database_error" in stderr[0]
    assert len(calls) == actual["sqlite"]["attempts"] == 2
    assert len(actual["sqlite"]["read_errors"]) == failures
    expected = zi.SQLITE_SOURCE if failures == 1 else zi.LIBRARY_SOURCE
    assert actual["library"]["source"] == expected
    assert actual["summary"]["identical"] == 2


@pytest.mark.parametrize(("problem", "reason"), [
    ("missing", "missing_database"),
    ("unreadable", "unreadable_database"),
    ("missing_column", "unsupported_schema"),
    ("missing_fulltext_table", "unsupported_schema"),
])
def test_unusable_database_falls_back_to_api(library, monkeypatch, capsys, problem, reason):
    db, docs, _ = library
    if problem == "missing":
        db.unlink()
    elif problem == "unreadable":
        stat = Path.stat

        def stat_denied(path, *args, **kwargs):
            if path == db:
                raise PermissionError("fixture permission denied")
            return stat(path, *args, **kwargs)

        monkeypatch.setattr(Path, "stat", stat_denied)
    else:
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("DROP TABLE fulltextItemWords" if problem == "missing_fulltext_table"
                         else "ALTER TABLE itemAttachments DROP COLUMN storageHash")
    stderr = []
    actual = run_check(docs, capsys, stderr=stderr)
    assert actual["library"]["source"] == zi.LIBRARY_SOURCE
    assert actual["sqlite"]["fallback_reason"] == reason
    assert reason in stderr[0]
    if reason == "unsupported_schema":
        missing = ("fulltextItemWords" if problem == "missing_fulltext_table"
                   else "itemAttachments.storageHash")
        assert missing in actual["sqlite"]["note"]
        assert missing in stderr[0]
    assert actual["summary"]["identical"] == 2


def test_sqlite_uses_live_file_read_only(library, monkeypatch, capsys):
    db, docs, _ = library
    original = sqlite3.connect
    contents = db.read_bytes()
    calls = []

    def connect(database, **kwargs):
        calls.append((database, kwargs.get("uri")))
        return original(database, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect)
    with closing(original(db)) as writer:
        writer.execute("BEGIN EXCLUSIVE")
        report = run_check(docs, capsys)
        assert report["library"]["source"] == zi.SQLITE_SOURCE
    assert calls == [(db.as_uri() + "?immutable=1", True)]
    assert db.read_bytes() == contents
    assert sorted(p.name for p in db.parent.iterdir()) == ["storage", "zotero.sqlite"]


def test_write_modes_bypass_sqlite(library, monkeypatch, capsys):
    _, docs, _ = library
    monkeypatch.setattr(zi, "reconcile_apply_config", lambda *a, **k: {})
    monkeypatch.setattr(zi, "local_account", lambda: "1")
    monkeypatch.setattr(zi, "library_lock_dir", lambda: docs)
    monkeypatch.setattr(zi, "resolve_target", lambda lib, collection: lib)
    applied = []

    def apply(root, found, lib, config, args):
        applied.append(lib)
        return zi.reconcile_report(root, found, [], []), 0

    monkeypatch.setattr(zi, "reconcile_apply", apply)
    monkeypatch.setattr(sqlite3, "connect", lambda *a, **k: pytest.fail("opened SQLite"))
    assert run_check(docs, capsys, edit=True)["library"]["source"] == zi.LIBRARY_SOURCE
    run_check(docs, capsys, apply=True)
    assert applied == ["user"]


def test_data_dir_resolution(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("ZOTERO_DATA_DIR", raising=False)
    assert zi.zotero_data_dir() == tmp_path / "Zotero"
    profiles = tmp_path / ".zotero" / "zotero"
    profile = profiles / "custom.default"
    profile.mkdir(parents=True)
    (profiles / "profiles.ini").write_text(
        "[Profile0]\nIsRelative=1\nPath=custom.default\nDefault=1\n")
    (profile / "prefs.js").write_text(
        f'user_pref("extensions.zotero.dataDir", {json.dumps(str(tmp_path / "data"))});\n')
    assert zi.zotero_data_dir() == tmp_path / "data"
    (profile / "user.js").write_text(
        f'user_pref("extensions.zotero.dataDir", {json.dumps(str(tmp_path / "user"))});\n')
    assert zi.zotero_data_dir() == tmp_path / "user"
    monkeypatch.setenv("ZOTERO_DATA_DIR", str(tmp_path / "override"))
    assert zi.zotero_data_dir() == tmp_path / "override"


def test_missing_hash_flags_only_rows_with_evidence(library, capsys):
    _, docs, _ = library
    (docs / "elsewhere.html").write_text("unrelated and differently sized")
    (docs / "candidate.html").write_text("same work, different bytes")
    (docs / "same-size.html").write_bytes(b"x" * len(b"physical file with no storage hash"))
    (docs.parent / "refs.bib").write_text(
        "@article{candidate, title={Stored Missing Hash}, file={docs/candidate.html}}")
    actual = run_check(docs, capsys)
    rows = {r["file"]: r for r in actual["rows"]}
    assert "snapshot_unverified" not in rows["elsewhere.html"]
    assert rows["candidate.html"]["verdict"] == "candidates"
    assert rows["candidate.html"]["snapshot_unverified"] == "attachments_without_hash"
    assert rows["same-size.html"]["snapshot_unverified"] == "attachments_without_hash"
    assert actual["sqlite"]["unverified_rows"] == 2


def test_nonempty_wal_flags_positives_and_leaves_misses_unflagged(library, capsys):
    db, docs, _ = library
    (docs / "copy.html").write_text("exact copy")
    (docs / "missing.html").write_text("new DOI known only to the API")
    (docs.parent / "refs.bib").write_text(
        "@article{missing, doi={10.1234/recent}, file={docs/missing.html}}")
    with closing(sqlite3.connect(db)) as writer:
        assert writer.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        with writer:
            writer.execute("""UPDATE itemDataValues SET value = '10.1234/recent'
                              WHERE value = '10.1234/size'""")
        wal_size = db.with_name("zotero.sqlite-wal").stat().st_size
        assert wal_size > 0
        actual = run_check(docs, capsys)
        assert actual["sqlite"]["wal"] == {"state": "nonempty", "bytes": wal_size}
    rows = {r["file"]: r for r in actual["rows"]}
    assert rows["copy.html"]["verdict"] == "identical"
    assert rows["copy.html"]["snapshot_unverified"] == "wal_nonempty"
    assert rows["missing.html"]["verdict"] == "unchecked"
    assert "snapshot_unverified" not in rows["missing.html"]
