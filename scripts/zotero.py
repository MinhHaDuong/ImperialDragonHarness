#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "bibtexparser>=1.4,<2",
#     "httpx2>=2.13,<3",
#     "isbnlib>=3.10,<4",
#     "pyzotero>=1.16,<2",
# ]
# ///
"""Backend helper scripts/zotero.py for the zotero skill.

Subcommands: extract-metadata, find-work, report-duplicates, check-staging,
suggest-attachments, create-items, suggest-edits, publish-notes, pull-notes.

`extract-metadata` reads a PDF without Zotero. Report-only `check-staging`
reads Zotero's SQLite metadata and full-text indexes in immutable mode
when the required schema is present. If SQLite fails, the entire run uses
the desktop client's local API (127.0.0.1:23119) and reports the reason on
stderr. The API also handles find-work, all writes and their guards.
The SQLite indexes and query memo tables live only as long as the run.

API reads need no key. Writes use the key the user grants in Zotero
(key_file(), mode 600, never printed). `create-items` creates items with
their PDFs. `suggest-edits`, `suggest-attachments` and `check-staging --apply`
require --edit to edit existing items. `suggest-attachments` first compares
each file with its parent and refuses a contradiction.
`publish-notes` records the versions it wrote in a state file outside git
to protect notes edited in Zotero.

API calls require Zotero to be running. When it is down, the helper
launches it (except in a container) and waits. An unavailable API produces
EXIT_UNAVAILABLE, or exit 0 with verdict "zotero_unavailable" in an API-only
staging check. A staging report keeps any SQLite results if a live recheck
fails. Slow API reads exit EXIT_SLOW.

Run it as an executable: the shebang has uv install the dependencies above.
"""

import argparse
import contextlib
import fcntl
import hashlib
import io
import json
import mimetypes
import os
import re
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from configparser import ConfigParser, Error as ConfigError
from contextvars import ContextVar
from fnmatch import fnmatchcase
from functools import cache
from heapq import nsmallest
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import bibtexparser
import httpx2
import isbnlib
from bibtexparser.bibdatabase import UndefinedString
from bibtexparser.bparser import BibTexParser
from pyzotero import errors as ze
from pyzotero import zotero

DOI_BARE_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.IGNORECASE)
# Anchor on doi.org/ or "DOI:" / "doi " preamble. Lets us prefer the document's
# own DOI over the first cited DOI in the body text.
DOI_ANCHORED_RE = re.compile(
    r"(?:doi\.org/|doi[:\s]+)(10\.\d{4,9}/[-._;()/:A-Z0-9]+)",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
ISBN_RE = re.compile(
    r"\bISBN(?:[- ]?1[03])?[: ]*((?:97[89][- ]?)?(?:[0-9][- ]?){9}[0-9Xx])\b",
    re.IGNORECASE,
)
HDL_RE = re.compile(r"\bhdl\.handle\.net/[^\s)\]]+", re.IGNORECASE)
ARXIV_RE = re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5})(v\d+)?\b", re.IGNORECASE)
FIRST_PAGES = 2
LAST_PAGES = 2
TEXT_TRUNCATE = 4000
# How far into page 1 to keep scanning for a bare DOI when no anchored DOI is
# found — limits the false-positive risk of picking up a cited DOI from the body.
DOI_BARE_WINDOW = 800


def run(cmd: list[str], **kw: Any) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30, **kw)


def pdfinfo(path: Path) -> dict[str, str]:
    p = run(["pdfinfo", str(path)])
    if p.returncode != 0:
        return {}
    out: dict[str, str] = {}
    for line in p.stdout.splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip()
    return out


def pdftotext_range(path: Path, first: int, last: int) -> str:
    if last < first:
        return ""
    p = run(["pdftotext", "-f", str(first), "-l", str(last), "-layout",
             str(path), "-"])
    if p.returncode != 0:
        return ""
    return p.stdout[:TEXT_TRUNCATE]


def find_doi(front_text: str, back_text: str, subject: str) -> str | None:
    for blob in (front_text, back_text, subject):
        if m := DOI_ANCHORED_RE.search(blob):
            return m.group(1).rstrip(".,;)»")
    if m := DOI_BARE_RE.search(front_text[:DOI_BARE_WINDOW]):
        return m.group(0).rstrip(".,;)»")
    return None


def find_identifier(front_text: str, back_text: str, subject: str
                    ) -> dict[str, str | None]:
    out: dict[str, str | None] = {"doi": None, "isbn": None, "handle": None,
                                  "arxiv": None}
    out["doi"] = find_doi(front_text, back_text, subject)
    combined = front_text + "\n" + back_text + "\n" + subject
    if m := ISBN_RE.search(combined):
        out["isbn"] = re.sub(r"[- ]", "", m.group(1))
    if m := HDL_RE.search(combined):
        out["handle"] = "https://" + m.group(0)
    if m := ARXIV_RE.search(combined):
        out["arxiv"] = m.group(1)
    return out


# --- Deduplication -----------------------------------------------------------
# find_work() asks the selected reader for each key the caller gives. The
# default reader uses Zotero's local API quick search (qmode=everything).
# A match requires an exact identifier in the work's own metadata or a
# matching file hash. A title search returns candidates for the caller to
# judge. Staging builds an md5 index once per audit pass. Scope defaults to
# the user library because create-items writes there.

USER_LIBRARY = "user"
ALL_LIBRARIES = "all"


def classify_matches(matches: list[dict[str, Any]],
                     candidates: list[dict[str, Any]]) -> str:
    """'match' for one exact match; 'ambiguous' for several, which tie
    (ticket 0570: two records legitimately share one attachment md5, and
    answering from matches[0] alone made the second vanish); 'candidates'
    when only the title search answered; 'none' otherwise."""
    if matches:
        return "match" if len(matches) == 1 else "ambiguous"
    return "candidates" if candidates else "none"


def duplicate_hash_report(attachments: list[dict[str, Any]],
                          works: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Exact-file candidates under distinct parents in My Library.

    The library-to-library form of the strongest key, ``storageHash``: the
    md5 Zotero reports for each stored file. An attachment without one (a
    linked file, a stored file missing on disk) is not compared. `works`
    holds the parents worth grouping: those not trashed. It reports candidates, never a
    merge decision: two records can deliberately carry the same file. Other
    bibliographic keys are shown as supporting evidence, not as a
    substitute for the hash.
    """
    scanned = 0
    by_hash: dict[str, dict[str, list[dict[str, str]]]] = {}
    for att in attachments:
        if not att.get("md5") or not att.get("parent"):
            continue
        scanned += 1
        if att["parent"] not in works:
            continue
        by_hash.setdefault(att["md5"], {}).setdefault(att["parent"], []).append({
            "key": att["key"], "filename": att.get("filename") or "",
            "content_type": att.get("contentType") or ""})

    def signals(left: dict[str, str], right: dict[str, str]) -> list[str]:
        found = []
        if left["item_type"] != right["item_type"]:
            return found
        if left["doi"] and normal_doi(left["doi"]) == normal_doi(right["doi"]):
            found.append("doi")
        if isbn13s(left["isbn"]) & isbn13s(right["isbn"]):
            found.append("isbn")
        if left["title"] and fold(left["title"]) == fold(right["title"]):
            found.append("title")
        return found

    clusters = []
    for digest, parents in sorted(by_hash.items()):
        if len(parents) < 2:
            continue
        items = []
        for key in sorted(parents):
            w = works[key]
            items.append({"key": key, "item_type": w.get("itemType", ""),
                          "title": w.get("title") or "", "doi": w.get("DOI") or "",
                          "isbn": w.get("ISBN") or "", "date": w.get("date") or "",
                          "first_author": (w.get("creators") or [""])[0],
                          "attachments": parents[key],
                          "url": f"zotero://select/library/items/{key}"})
        overlap = []
        for pos, left in enumerate(items):
            for right in items[pos + 1:]:
                shared = signals(left, right)
                if shared:
                    overlap.append({"items": [left["key"], right["key"]],
                                    "keys": shared})
        clusters.append({"hash": digest, "matched_by": "storageHash",
                         "items": items, "bibliographic_overlap": overlap})
    return {"library_id": USER_LIBRARY,
            "hashed_attachments_scanned": scanned,
            "candidate_clusters": len(clusters),
            "clusters": clusters}


def extract_one(pdf: Path) -> dict[str, Any]:
    """Metadata of one PDF from its own bytes: no Zotero, no network."""
    info = pdfinfo(pdf)
    try:
        page_count = int(info.get("Pages", "0"))
    except ValueError:
        page_count = 0
    text_front = pdftotext_range(pdf, 1, FIRST_PAGES)
    text_back = ""
    if page_count > FIRST_PAGES:
        text_back = pdftotext_range(
            pdf, max(page_count - LAST_PAGES + 1, FIRST_PAGES + 1), page_count,
        )
    year = None
    if "CreationDate" in info:
        ym = YEAR_RE.search(info["CreationDate"])
        if ym:
            year = ym.group(0)
    return {
        "pdf": str(pdf.resolve()),
        "pdf_size": pdf.stat().st_size,
        "page_count": page_count,
        "pdfinfo": {k: info.get(k) for k in ("Title", "Author", "Subject",
                                             "Keywords", "Creator", "Producer",
                                             "CreationDate", "ModDate", "Pages")},
        "first_pages_text": text_front,
        "last_pages_text": text_back,
        "identifiers": find_identifier(text_front, text_back,
                                       info.get("Subject") or ""),
        "year_hint": year,
        "filename": pdf.name,
    }


def last_first(a: str) -> str:
    """"First Last" as "Last, First"; a name with a comma, or one word, as is."""
    a = a.strip()
    if "," in a:
        return a
    parts = a.split()
    if len(parts) >= 2:
        return f"{parts[-1]}, {' '.join(parts[:-1])}"
    return a


# --- Zotero item JSON --------------------------------------------------------
# `create-items` hands Zotero item JSON to pyzotero's local client, which
# creates it as the client's own UI would.

# An entry's `type` is a Zotero item type (`journalArticle`, `report`, ...),
# checked against the running client's schema; an unknown one is refused.
ENTRY_TYPE_DEFAULT = "journalArticle"
# Item types that are not works.
NOT_WORKS = {"attachment", "note", "annotation"}

# Field placement is per item type. Zotero gives each type its own field set,
# and a field the type does not own is refused on save (`'numPages' is not a
# valid field for type 'report'`), so a mapper that emits `publisher`/
# `volume`/`seriesTitle` unconditionally cannot import a report, a thesis or
# a manuscript at all. Each slot below lists the fields that can hold it, in
# preference order; the first one the target type owns in the running
# client's schema (pyzotero's item_type_fields) wins, else the value goes to
# `extra`.
ZOTERO_SLOT_PREFERENCES: dict[str, tuple[str, ...]] = {
    "container": ("publicationTitle", "proceedingsTitle", "bookTitle",
                  "websiteTitle", "seriesTitle", "series"),
    # `assignee` is NOT in this chain. A patent's assignee is its owner, not
    # its publisher, and a wrong field is worse than an honest `extra` line.
    "publisher": ("publisher", "university", "institution", "organization"),
    # `date` is not universal: `patent` has no such field, only filingDate /
    # issueDate / priorityDate. An entry's year is its issue year.
    "date": ("date", "issueDate"),
    "place": ("place",),
    "number": ("reportNumber", "patentNumber", "number"),
    "genre": ("reportType", "thesisType", "manuscriptType", "websiteType",
              "type"),
    "conferenceName": ("conferenceName",),
    "edition": ("edition",),
    "seriesNumber": ("seriesNumber",),
    # A page *count* only ever goes in a real numPages field. `report` has a
    # `pages` field, but that is its page *range* (Zotero labels it "Pages",
    # not "# of Pages"), so borrowing it would conflate the two and clobber a
    # genuine range. Reports send the count to `extra` instead.
    "numPages": ("numPages",),
    "pages": ("pages",),
    "volume": ("volume",),
    "issue": ("issue",),
    "DOI": ("DOI",),
    "ISBN": ("ISBN",),
    "ISSN": ("ISSN",),
}

# Labels used when a slot has no home on the target type. These are CSL
# variable names, which Zotero parses back out of the Extra field and feeds to
# citeproc — so a homeless value still cites correctly instead of being lost.
ZOTERO_SLOT_EXTRA_LABEL: dict[str, str] = {
    "container": "container-title",
    "publisher": "publisher",
    "date": "issued",
    "place": "publisher-place",
    "number": "number",
    "genre": "genre",
    "conferenceName": "event-title",
    "edition": "edition",
    "seriesNumber": "collection-number",
    "numPages": "number-of-pages",
    "pages": "page",
    "volume": "volume",
    "issue": "issue",
    "DOI": "DOI",
    "ISBN": "ISBN",
    "ISSN": "ISSN",
}

# Every key an entry may carry. An
# unrecognised key is refused rather than ignored: a misspelt `reportNmbr`
# that silently does nothing is the same defect class as a field the mapper
# drops, and the caller has no way to notice it.
ENTRY_KEYS = frozenset({
    "type", "title", "shortTitle", "authors", "year", "doi", "isbn", "issn",
    "url", "journal", "volume", "issue", "pages", "numPages", "publisher",
    "place", "number", "genre", "conferenceName", "edition", "seriesNumber",
    "language", "abstract", "pdf", "attach_pdf",
})


def validate_entry_keys(entries: list[dict[str, Any]]) -> None:
    """Abort on any entry key the mapper does not read."""
    unknown = sorted({k for e in entries for k in e} - ENTRY_KEYS)
    if unknown:
        raise SystemExit(
            f"unknown entry key(s): {', '.join(unknown)}. "
            f"Known keys: {', '.join(sorted(ENTRY_KEYS))}")


def author_to_creator(a: str) -> dict[str, str]:
    a = last_first(a)  # normalize to "Last, First"
    last, _, first = a.partition(",")
    if first.strip():
        return {"creatorType": "author", "firstName": first.strip(),
                "lastName": last.strip()}
    return {"creatorType": "author", "name": last.strip()}


def schema_fields(z: zotero.Zotero) -> Any:
    """item type -> the fields it owns, from the running client's schema,
    each type asked once per run; a type the schema does not know, or one
    that is not a work, is refused."""
    known: dict[str, frozenset[str]] = {}
    types: set[str] = set()

    def owned(item_type: str) -> frozenset[str]:
        if not types:
            with local_api():
                types.update(t["itemType"] for t in z.item_types())
        if item_type not in types - NOT_WORKS:
            raise ValueError(f"entry type {item_type!r} is not a Zotero item "
                             f"type; use one of "
                             f"{', '.join(sorted(types - NOT_WORKS))}")
        if item_type not in known:
            with local_api():
                known[item_type] = frozenset(
                    f["field"] for f in z.item_type_fields(item_type))
        return known[item_type]
    return owned


def place_slot(item: dict[str, Any], extra: list[str], slot: str, value: str,
               owned: Any) -> None:
    """Store `value` in the slot's field for this item type, else in `extra`.

    Nothing is dropped: a slot the target type has no field for (or whose
    field is already taken) is appended to `extra` under its CSL variable
    name, where Zotero still reads it.
    """
    fields = owned(item["itemType"])
    field = next((f for f in ZOTERO_SLOT_PREFERENCES[slot] if f in fields), None)
    if field and field not in item:
        item[field] = value
    else:
        extra.append(f"{ZOTERO_SLOT_EXTRA_LABEL[slot]}: {value}")


def entry_to_zotero_item(e: dict[str, Any], owned: Any) -> dict[str, Any]:
    """Zotero item JSON for one entry; `owned(item_type)` is the set of
    fields the type owns (schema_fields)."""
    item: dict[str, Any] = {"itemType": e.get("type") or ENTRY_TYPE_DEFAULT}
    owned(item["itemType"])  # refuses an unknown type
    extra: list[str] = []
    # Universal fields: every regular Zotero type owns them, and Zotero maps
    # `title` onto a type's own title field (caseName, nameOfAct, subject).
    # `date` is NOT among them (patent has none); it goes through a slot.
    if t := e.get("title"):
        item["title"] = t
    if st := e.get("shortTitle"):
        item["shortTitle"] = st
    if authors := e.get("authors"):
        item["creators"] = [author_to_creator(a) for a in authors]
    if url := e.get("url"):
        item["url"] = url
    if lang := e.get("language"):
        item["language"] = lang
    if ab := e.get("abstract"):
        item["abstractNote"] = " ".join(ab.split())
    # Type-dependent slots. Order matters: `pages` claims a shared field
    # before `numPages` would, so an explicit range beats a derived count.
    for slot, value in (("date", e.get("year")),
                        ("DOI", e.get("doi")),
                        ("ISBN", e.get("isbn")),
                        ("ISSN", e.get("issn")),
                        ("container", e.get("journal")),
                        ("conferenceName", e.get("conferenceName")),
                        ("volume", e.get("volume")),
                        ("issue", e.get("issue")),
                        ("edition", e.get("edition")),
                        ("seriesNumber", e.get("seriesNumber")),
                        ("pages", e.get("pages")),
                        ("numPages", e.get("numPages")),
                        ("number", e.get("number")),
                        ("genre", e.get("genre")),
                        ("place", e.get("place")),
                        ("publisher", e.get("publisher"))):
        if value:
            place_slot(item, extra, slot, str(value), owned)
    if extra:
        item["extra"] = "\n".join(extra)
    return item


def plan_enrichment(data: dict[str, Any], sets: dict[str, str],
                    expect_title: str,
                    overwrite: bool = False) -> tuple[dict[str, str], list[str]]:
    """Decide which edits to suggest on an existing item. Pure: no I/O.

    Returns (fields to change, refusals). A refusal is a reason NOT to suggest
    a given field; the caller reports every one of them and suggests the rest.
    Nothing here writes: `suggest-edits --edit` writes the returned fields.

    Three guards, in the order they catch real mistakes:

    1. Wrong item. `expect_title` must appear in the item's title. Item keys
       are opaque, so a transposed key silently points the author at an
       unrelated work. An empty title on the target is a refusal, not a
       pass: "could not check" is not "clear".
    2. Already correct. A field whose stored value equals the requested one is
       dropped, not suggested — there is nothing to do.
    3. Conflicting value. A field that already holds something DIFFERENT is
       refused unless `overwrite` is passed. Replacing a curated value is an
       arbitration the caller must make explicitly; correcting an empty field
       is not.
    """
    refusals: list[str] = []
    title = (data.get("title") or "").strip()
    if not title:
        return {}, [f"item {data.get('key', '?')}: no title to check against "
                    f"{expect_title!r} — refusing to write blind"]
    if expect_title.lower() not in title.lower():
        return {}, [f"item {data.get('key', '?')}: title {title!r} does not "
                    f"contain {expect_title!r} — wrong item?"]

    patch: dict[str, str] = {}
    for field, value in sets.items():
        if field not in data:
            refusals.append(f"{field}: item type {data.get('itemType')!r} has "
                            f"no such field (Zotero field names are "
                            f"case-sensitive, e.g. DOI not doi)")
            continue
        current = (data.get(field) or "").strip()
        if current == value:
            continue
        if current and not overwrite:
            refusals.append(f"{field}: already holds {current!r}, not "
                            f"{value!r} — pass --overwrite to arbitrate")
            continue
        patch[field] = value
    return patch, refusals


# --- The running Zotero, through pyzotero's local client --------------------
# All API reads and writes go through the desktop client's local API
# (/api/ on 127.0.0.1:23119). Zotero 10 or later is the floor for the API
# path: local writes need it, and its
# item JSON reports each stored file's md5. Reads need no key. Writes need a
# local API key that the user grants once in Zotero's Allow / Always Allow /
# Deny dialog (`authorize_local`); only an "Always Allow" key is accepted,
# kept in key_file(), a credential file, and nothing else is kept between
# runs.
#
# The user enables the local API under LOCAL_API_SETTING; until then every
# /api/ request answers 403 "Local API is not enabled".
#
# Zotero must be running. When nothing answers, ensure_zotero() launches the
# desktop client, except in a container, and waits for it; when that fails
# the command does nothing and says Zotero was unavailable. A request Zotero
# accepts but does not finish in time is another answer, ZoteroSlow: the
# read is incomplete, and no command reports it as "unavailable".

DEFAULT_ZOTERO_URL = "http://127.0.0.1:23119"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
# Items per local API page. pyzotero gives each read request 30 s, and
# Zotero 10 hashes every stored file it lists, so pages stay small.
PAGE = 100
# The oldest Zotero the helper talks to (its X-Zotero-Version header).
MIN_ZOTERO = 10
# Writes and uploads: a large PDF on a slow disk.
WRITE_TIMEOUT = 300.0
LOCAL_API_SETTING = ('Zotero Settings > Advanced > "Allow other applications '
                     'on this computer to communicate with Zotero"')
# How long a launched Zotero gets to answer, and how often it is asked.
LAUNCH_WAIT = 90.0
LAUNCH_POLL = 1.0
# How long a check-and-create run waits for another one to finish.
LOCK_WAIT = 600.0
# How long Zotero's authorization dialog waits for the user's answer.
AUTHORIZE_WAIT = 120.0
# The name Zotero shows in its authorization dialog.
APP_NAME = "zotero.py (agent harness)"
# The variable holding the local API key in key_file().
KEY_VARIABLE = "ZOTERO_LOCAL_API_KEY"
# Exit status of a command that needed Zotero and found it unavailable: it
# did nothing. EX_TEMPFAIL from sysexits.h, "try again later". `check-staging`
# exits 0 instead, with verdict "zotero_unavailable", so an unattended sweep
# reads the no-op as clean.
EXIT_UNAVAILABLE = 75
# Exit status of a read Zotero did not finish in time: EX_IOERR. Never 0 and
# never EXIT_UNAVAILABLE, check-staging included: an incomplete read is not
# a clean no-op.
EXIT_SLOW = 74


class ZoteroUnavailable(RuntimeError):
    """Zotero is not running and could not be launched: nothing was done."""


class ZoteroSlow(RuntimeError):
    """Zotero accepted a request and did not finish it in time: whatever
    was being read is incomplete. Not ZoteroUnavailable, on purpose."""


class LocalAPIError(RuntimeError):
    """Zotero answers, but its local API refused or is not the local API."""


def zotero_url() -> str:
    """The Zotero URL: ZOTERO_CONNECTOR_URL, read on every call, else 23119.
    A trailing slash is dropped, so paths join without a `//`."""
    return (os.environ.get("ZOTERO_CONNECTOR_URL")
            or DEFAULT_ZOTERO_URL).rstrip("/")


def zotero_base() -> str:
    """The Zotero URL, refused unless it is on this machine and carries no
    credentials.

    The override serves a Zotero on another port, such as the tests'
    throwaway client; a remote host would send item metadata and PDFs off
    the machine, which a local-only helper must not do.
    """
    url = zotero_url()
    parts = urllib.parse.urlsplit(url)
    if parts.username is not None or parts.password is not None:
        # Never echoed: the userinfo is a credential.
        raise LocalAPIError("refusing a Zotero URL that carries credentials "
                            "(user:password@): the local API takes none")
    host = parts.hostname
    if host not in LOOPBACK_HOSTS:
        raise LocalAPIError(f"refusing non-local Zotero URL {url}: "
                            f"the helper is local-only")
    return url


def http_client(timeout: float = WRITE_TIMEOUT) -> httpx2.Client:
    """No proxy, no redirect: a loopback URL must stay on the loopback,
    whatever http_proxy says and whatever the listener answers."""
    metrics = STAGING_METRICS.get()
    hooks = {"request": [metrics.count_request]} if metrics is not None else None
    return httpx2.Client(follow_redirects=False, trust_env=False,
                         timeout=timeout, event_hooks=hooks)


def local_library(library: str = USER_LIBRARY, *,
                  timeout: float = WRITE_TIMEOUT) -> zotero.Zotero:
    """pyzotero's local client for one library: "user" or a groupID."""
    if library == USER_LIBRARY:
        lib_id, lib_type = "0", "user"
    elif str(library).isdigit():
        lib_id, lib_type = str(library), "group"
    else:
        raise ValueError(f"--library {library!r}: use 'user', 'all' or a groupID")
    z = zotero.Zotero(lib_id, lib_type, local=True,
                      client=http_client(timeout), upload_timeout=timeout)
    # pyzotero's local endpoint is fixed at 23119; the URL may say otherwise.
    z.endpoint = f"{zotero_base()}/api"
    return z


def refusal(exc: Exception) -> LocalAPIError:
    """A local API refusal, naming its cause when the error tells it, else
    the version floors and the setting that usually cause it."""
    text = str(exc).strip()
    if "Local API is not enabled" in text:
        return LocalAPIError(f"Zotero's local API is disabled. Enable "
                             f"{LOCAL_API_SETTING} and retry.")
    reason = text.splitlines()[-1] if text else type(exc).__name__
    if isinstance(exc, ze.ServerIDMismatchError):
        return LocalAPIError(f"another Zotero instance answers than the one "
                             f"this run started with ({reason}); rerun")
    if isinstance(exc, (ze.PreConditionFailedError, ze.ConflictError)):
        return LocalAPIError(f"Zotero refused the write as conflicting: the "
                             f"item or library changed since this run read "
                             f"it ({reason}); rerun to read it again")
    return LocalAPIError(f"Zotero's local API refused the request ({reason}). "
                         f"The helper needs Zotero {MIN_ZOTERO} or later, with "
                         f"{LOCAL_API_SETTING} enabled.")


@contextlib.contextmanager
def local_api():
    """Turn a timeout into ZoteroSlow, other transport failures into
    ZoteroUnavailable and refusals into LocalAPIError; a missing item and a
    missing key pass through."""
    try:
        yield
    except httpx2.TimeoutException as exc:
        raise ZoteroSlow(f"Zotero at {zotero_url()} did not finish a request "
                         f"in time ({type(exc).__name__}); the read is "
                         f"incomplete, so nothing was concluded") from exc
    except httpx2.TransportError as exc:
        raise ZoteroUnavailable(f"Zotero stopped answering at {zotero_url()} "
                                f"({exc})") from exc
    except (ze.ResourceNotFoundError, ze.LocalAPIKeyRequiredError):
        raise
    except ze.FileDoesNotExistError as exc:
        # A local file, not a refusal: the setting is not the cause.
        raise LocalAPIError(f"the file to store cannot be read ({exc})"
                            ) from exc
    except ze.UploadError as exc:
        # pyzotero raises it only when the upload POST cannot connect or
        # times out: a transport loss, not a refusal.
        raise ZoteroUnavailable(f"Zotero stopped answering at {zotero_url()} "
                                f"during an upload ({exc})") from exc
    except ze.PyZoteroError as exc:
        raise refusal(exc) from exc


def not_zotero(url: str, status: int) -> LocalAPIError:
    """Something other than Zotero answers at `url`: the root of Zotero's
    local API always sends an X-Zotero-Version header."""
    return LocalAPIError(
        f"something other than Zotero answers at {url} (HTTP {status}, no "
        f"X-Zotero-Version header). Point ZOTERO_CONNECTOR_URL at Zotero "
        f"(unset, it is {DEFAULT_ZOTERO_URL}) or free that port, and check "
        f"that {LOCAL_API_SETTING} is enabled in Zotero.")


def zotero_answers(timeout: float = 2.0) -> bool:
    """Does Zotero answer on its port? Its local API root answers with the
    client's version header, which must name Zotero 10 or later; anything
    else listening there is an error, and a listener that accepts the
    connection without answering is ZoteroSlow."""
    try:
        with http_client(timeout) as client:
            resp = client.get(f"{zotero_base()}/api/")
    except httpx2.ConnectTimeout:
        return False
    except httpx2.TimeoutException as exc:
        raise ZoteroSlow(f"something accepts connections at {zotero_url()} "
                         f"but did not answer within {timeout:.0f} s") from exc
    except httpx2.TransportError:
        return False
    if "x-zotero-version" not in resp.headers:
        raise not_zotero(zotero_url(), resp.status_code)
    check_version(resp.headers["x-zotero-version"])
    if resp.status_code != 200:
        raise refusal(RuntimeError(resp.text or f"HTTP {resp.status_code}"))
    return True


def check_version(version: str) -> None:
    """Zotero 10 or later, as its X-Zotero-Version header says; else refuse."""
    major = version.split(".", 1)[0]
    if not major.isdigit() or int(major) < MIN_ZOTERO:
        raise LocalAPIError(f"Zotero {version} answers at {zotero_url()}; the "
                            f"helper needs Zotero {MIN_ZOTERO} or later")


def in_container() -> str | None:
    """Why Zotero must not be launched here, else None: a container, a
    headless runner, or the explicit ZOTERO_NO_LAUNCH opt-out."""
    if os.environ.get("ZOTERO_NO_LAUNCH"):
        return "ZOTERO_NO_LAUNCH is set"
    for marker in ("/.dockerenv", "/run/.containerenv"):
        if os.path.exists(marker):
            return marker
    if os.environ.get("container"):
        return f"container={os.environ['container']}"
    for name in ("CI", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE", "JENKINS_URL"):
        if os.environ.get(name):
            return f"{name} is set"
    try:
        cgroup = Path("/proc/1/cgroup").read_text()
    except OSError:
        cgroup = ""
    for hint in ("docker", "kubepods", "containerd", "lxc", "podman", "libpod"):
        if hint in cgroup:
            return f"/proc/1/cgroup names {hint}"
    if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        return "no display"
    return None


def find_zotero_launcher() -> list[str] | None:
    """The command that starts the desktop client here, if one is installed."""
    if found := shutil.which("zotero"):
        return [found]
    home = Path.home()
    for candidate in (home / "Zotero_linux-x86_64" / "zotero",
                      home / ".local" / "Zotero_linux-x86_64" / "zotero",
                      home / ".local" / "share" / "zotero" / "zotero",
                      Path("/opt/zotero/zotero"), Path("/usr/lib/zotero/zotero"),
                      Path("/usr/local/bin/zotero")):
        if os.access(candidate, os.X_OK):
            return [str(candidate)]
    flatpak = shutil.which("flatpak")
    if flatpak:
        try:
            found_app = subprocess.run([flatpak, "info", "org.zotero.Zotero"],
                                       capture_output=True,
                                       timeout=10).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            found_app = False
        if found_app:
            return [flatpak, "run", "org.zotero.Zotero"]
    return None


def launch_zotero(command: list[str]) -> subprocess.Popen:
    """Start the desktop client detached; it outlives this process."""
    return subprocess.Popen(command, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)


def stop_launched(process: subprocess.Popen) -> None:
    """Stop a client this helper launched, its process group included.

    Only the process the helper started itself, never a Zotero it found:
    a launch that missed its deadline must not come up after the helper
    has reported doing nothing.
    """
    for sig, wait in ((signal.SIGTERM, 10.0), (signal.SIGKILL, 5.0)):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            break
        try:
            process.wait(timeout=wait)
            break
        except subprocess.TimeoutExpired:
            continue
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)


def ensure_zotero() -> str:
    """Make sure Zotero answers: "running" or "launched".

    When nothing answers, the desktop client is launched and given
    LAUNCH_WAIT seconds, except in a container or headless runner, where
    nothing is launched. A launch that does not answer in time is stopped.
    ZoteroUnavailable means nothing was done.
    """
    if zotero_answers():
        return "running"
    reason = in_container()
    if reason:
        raise ZoteroUnavailable(f"Zotero is not running and is not launched "
                                f"here ({reason}). Nothing was done.")
    command = find_zotero_launcher()
    if command is None:
        raise ZoteroUnavailable("Zotero is not running and no Zotero "
                                "installation was found to launch. Start "
                                "Zotero and retry; nothing was done.")
    try:
        process = launch_zotero(command)
    except OSError as exc:
        raise ZoteroUnavailable(f"Zotero is not running and launching it "
                                f"({' '.join(command)}) failed: {exc}. "
                                f"Nothing was done.") from exc
    deadline = time.monotonic() + LAUNCH_WAIT
    try:
        while not answers_yet():
            if time.monotonic() >= deadline:
                raise ZoteroUnavailable(
                    f"Zotero was launched ({' '.join(command)}) but did not "
                    f"answer within {LAUNCH_WAIT:.0f} s, so the helper "
                    f"stopped it. Start Zotero and retry; nothing was done.")
            time.sleep(LAUNCH_POLL)
    except (ZoteroUnavailable, KeyboardInterrupt):
        # Missed deadline or an interrupt: the launch never answered. A
        # client that answered with an error (local API disabled) stays
        # open, since the message asks the user to change its setting.
        stop_launched(process)
        raise
    return "launched"


def answers_yet() -> bool:
    """zotero_answers() while a launched client starts: busy is not yet."""
    try:
        return zotero_answers()
    except ZoteroSlow:
        return False


def unavailable_payload(exc: ZoteroUnavailable) -> dict[str, Any]:
    return {"zotero": "unavailable", "error": str(exc), "verdict": "unchecked"}


def slow_payload(exc: ZoteroSlow) -> dict[str, Any]:
    return {"zotero": "slow", "error": str(exc), "verdict": "unchecked"}


# --- The local API key: a credential, never printed --------------------------

def key_file() -> Path:
    """Where the granted key lives: ZOTERO_LOCAL_KEY_FILE, else the harness
    keystore ~/.config/keys/zotero-local.env."""
    override = os.environ.get("ZOTERO_LOCAL_KEY_FILE")
    if override:
        return Path(override)
    return Path.home() / ".config" / "keys" / "zotero-local.env"


def stored_key() -> str | None:
    """The kept local API key, None when there is none."""
    try:
        text = key_file().read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    for line in text.splitlines():
        name, sep, value = line.strip().removeprefix("export ").partition("=")
        if sep and name.strip() == KEY_VARIABLE:
            return value.strip().strip("'\"") or None
    return None


def store_key(key: str) -> None:
    """Keep a key granted with "Always Allow": mode 600, directory 700.

    The key is written to a fresh temporary file (O_EXCL, never through a
    planted name) and renamed over the key file; a key file that is a
    symlink, or a directory another user owns, is refused.
    """
    path = key_file()
    parent = path.parent
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise OSError(f"refusing to write the key through the symlink {path}")
    info = parent.stat()
    if info.st_uid != os.getuid():
        raise OSError(f"refusing to write the key into {parent}: another "
                      f"user owns it")
    if info.st_mode & 0o077:
        parent.chmod(0o700)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(f"{KEY_VARIABLE}={key}\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise


class KeyNotGranted(RuntimeError):
    """Zotero did not grant a usable local API key; the message says what,
    if anything, the refused operation had already stored."""


NOTHING_WRITTEN = "nothing was written"

# A batch stops at the first key Zotero did not grant: asking again per row
# would open one more dialog, and wait AUTHORIZE_WAIT, for each.
KEY_NOT_ATTEMPTED = "not attempted after Zotero granted no key"


def authorize(z: zotero.Zotero, *, saved: str | None = None) -> None:
    """Ask Zotero for a key through its Allow / Always Allow / Deny dialog,
    awaited AUTHORIZE_WAIT seconds, before anything is sent with it.

    Only a key granted with "Always Allow" is accepted, and stored: storing
    a file takes three keyed writes and a batch one per write, which a
    one-time "Allow" key cannot carry. `saved` is what the operation had
    already stored, for the messages.
    """
    done = saved or NOTHING_WRITTEN
    asker = zotero.Zotero(z.library_id, z.library_type.rstrip("s"), local=True,
                          client=http_client(AUTHORIZE_WAIT))
    asker.endpoint = z.endpoint
    try:
        with local_api():
            granted = asker.authorize_local(APP_NAME)
    except ZoteroSlow as exc:
        # Zotero is up; its dialog was not answered in time.
        raise KeyNotGranted(f"Zotero gave no local API key: its dialog went "
                            f"unanswered for {AUTHORIZE_WAIT:.0f} s; {done}"
                            ) from exc
    except ZoteroUnavailable as exc:
        raise KeyNotGranted(f"Zotero gave no local API key within "
                            f"{AUTHORIZE_WAIT:.0f} s ({exc}); {done}") from exc
    except LocalAPIError as exc:
        raise KeyNotGranted(f"Zotero refused a local API key ({exc}); "
                            f"{done}") from exc
    accept_key(z, granted, saved=saved)


def accept_key(z: zotero.Zotero, granted: dict[str, Any], *,
               saved: str | None = None) -> None:
    """Take Zotero's answer {"key", "remember"}: an "Always Allow" key is
    handed to `z` and kept on disk; a one-time "Allow" key is refused."""
    if not granted.get("remember"):
        raise KeyNotGranted(
            f'Zotero granted a one-time key ("Allow"); the helper accepts only '
            f'a key granted with "Always Allow". Rerun and answer "Always '
            f'Allow"; {saved or NOTHING_WRITTEN}')
    z.local_api_key = granted["key"]
    try:
        store_key(granted["key"])
    except OSError as exc:
        # The key still serves this run; Zotero asks again next time.
        print(f"zotero.py: the granted key was not kept ({exc}); Zotero "
              f"will ask again on the next run", file=sys.stderr)


def write(z: zotero.Zotero, call: Any, *, saved: Any = lambda: None) -> Any:
    """Run one pyzotero write operation, with the stored key or one asked
    for before anything is sent.

    A 401 can still come part-way (a stored key Zotero no longer honours):
    the key is asked for once more and the call retried. `saved()` then says
    what the attempt had stored, None for nothing, and the messages repeat
    it.
    """
    if not z.local_api_key:
        z.local_api_key = stored_key()
    if not z.local_api_key:
        authorize(z)
    for attempt in (1, 2):
        try:
            with local_api():
                return call()
        except ze.LocalAPIKeyRequiredError as exc:
            done = saved()
            if attempt == 2:
                raise KeyNotGranted(f"Zotero refused the new local API key "
                                    f"({exc}); {done or NOTHING_WRITTEN}"
                                    ) from exc
            authorize(z, saved=done)
    return None


def create_item(z: zotero.Zotero, item: dict[str, Any],
                collection: str | None) -> str:
    """Create one item, in `collection` when given; its key."""
    payload = {**item, "collections": [collection] if collection else []}
    result = write(z, lambda: z.create_items([payload]))
    if not result.get("successful"):
        failed = next(iter((result.get("failed") or {}).values()), {})
        raise LocalAPIError(f"Zotero did not create the item: "
                            f"{failed.get('message', result)}")
    return next(iter(result["successful"].values()))["key"]


def attach_file(z: zotero.Zotero, parent: str, path: Path) -> str:
    """Store a copy of `path` under item `parent`; the attachment's key.

    pyzotero records the attachment's key in `attachment` once Zotero has
    created it, and a retry with that key resumes at the upload instead of
    creating a second attachment.
    """
    attachment = {"itemType": "attachment", "linkMode": "imported_file",
                  "title": path.name, "filename": str(path.resolve()),
                  "contentType": mimetypes.guess_type(path.name)[0]
                  or "application/octet-stream",
                  "tags": [], "relations": {}}

    def saved() -> str | None:
        if not attachment.get("key"):
            return None
        return (f"attachment {attachment['key']} was created under {parent} "
                f"and may lack its file; check it in Zotero")

    try:
        result = write(z, lambda: z.upload_attachments([attachment],
                                                       parentid=parent),
                       saved=saved)
    except (ZoteroUnavailable, ZoteroSlow) as exc:
        if done := saved():
            raise type(exc)(f"{exc}; {done}") from exc
        raise
    except OSError as exc:
        done = saved()
        raise LocalAPIError(f"could not read {path}: {exc}"
                            + (f"; {done}" if done else "")) from exc
    if result.get("failure") or not result.get("success"):
        raise LocalAPIError(f"Zotero did not store {path.name}: {result}")
    return result["success"][0]["key"]


def library_ids(library: str = USER_LIBRARY) -> list[str]:
    """The libraries a selector names: "user" is the signed-in user's
    library, a number is a groupID (as in zotero.org/groups/<groupID>),
    "all" is the user library and every group."""
    if library == ALL_LIBRARIES:
        z = local_library()
        with local_api():
            groups = z.groups()
        return [USER_LIBRARY] + [str(g["id"]) for g in groups]
    if str(library).isdigit():
        return [str(library)]
    if library != USER_LIBRARY:
        raise ValueError(f"--library {library!r}: use 'user', 'all' or a groupID")
    return [USER_LIBRARY]


def library_lock_dir() -> Path:
    """The directory whose flock serialises this user's check-and-create runs:
    the per-user runtime directory, else the home directory, never a shared
    temp directory other users lock too."""
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime and Path(runtime).is_dir():
        return Path(runtime)
    return Path.home()


def has_collection(library: str, key: str) -> bool:
    try:
        with local_api():
            local_library(library).collection(key)
    except ze.ResourceNotFoundError:
        return False
    return True


def resolve_target(library: str, collection: str | None) -> str:
    """The library new items land in.

    A collection key names its own library; otherwise the library selector
    does, the user library by default. "all" names no single destination.
    """
    if library == ALL_LIBRARIES and not collection:
        raise ValueError("--library all names no single destination library")
    if not collection:
        (lib_id,) = library_ids(library)
        return lib_id
    homes = [lib for lib in library_ids(ALL_LIBRARIES)
             if has_collection(lib, collection)]
    if not homes:
        raise ValueError(f"collection {collection!r} is in no local library")
    if len(homes) > 1:
        raise ValueError(f"collection key {collection!r} exists in several "
                         f"libraries ({', '.join(homes)})")
    return homes[0]


def load_entries(args: argparse.Namespace) -> list[dict[str, Any]]:
    """Entries from --entries-json, --entries-file or stdin; keys validated."""
    if args.entries_json:
        entries = json.loads(args.entries_json)
    elif args.entries_file:
        entries = json.loads(Path(args.entries_file).read_text())
    else:
        entries = json.loads(sys.stdin.read())
    if isinstance(entries, dict):
        entries = [entries]
    validate_entry_keys(entries)
    return entries


def emit_json(payload: Any) -> None:
    json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


def cmd_create_items(args: argparse.Namespace) -> int:
    entries = load_entries(args)
    # check-staging --apply holds the lock and has made Zotero answer.
    locked = getattr(args, "_locked", False)
    library = getattr(args, "library", USER_LIBRARY)
    collection = getattr(args, "collection", None)
    try:
        if not locked:
            ensure_zotero()
        owned = schema_fields(local_library())
        items = [entry_to_zotero_item(e, owned) for e in entries]
    except ZoteroUnavailable as exc:
        print(f"create-items: {exc}", file=sys.stderr)
        emit_json(unavailable_payload(exc))
        return EXIT_UNAVAILABLE
    except ZoteroSlow as exc:
        print(f"create-items: {exc}", file=sys.stderr)
        emit_json(slow_payload(exc))
        return EXIT_SLOW
    except (LocalAPIError, ValueError) as exc:
        print(f"create-items: {exc}", file=sys.stderr)
        emit_json({"error": str(exc)})
        return 1
    if args.dry_run:
        emit_json({"items": items})
        return 0
    # The duplicate checks and the saves happen inside one critical section
    # on this machine, so two local runs cannot both create one work.
    lock = (contextlib.nullcontext() if locked
            else directory_locks([library_lock_dir()]))
    with contextlib.ExitStack() as held:
        try:
            held.enter_context(lock)
        except OSError as exc:  # another run held the lock too long
            emit_json({"error": str(exc)})
            return 1
        try:
            lib_id = resolve_target(library, collection)
        except ZoteroUnavailable as exc:
            emit_json(unavailable_payload(exc))
            return EXIT_UNAVAILABLE
        except ZoteroSlow as exc:
            emit_json(slow_payload(exc))
            return EXIT_SLOW
        except (ValueError, LocalAPIError, OSError) as exc:
            emit_json({"error": str(exc)})
            return 1
        results, status = create_entries(entries, items, lib_id,
                                         collection, getattr(args, "force",
                                                             False))
    zotero_state = {EXIT_SLOW: "slow", EXIT_UNAVAILABLE: "unavailable"}
    emit_json({"library_id": lib_id, "collection": collection,
               "zotero": zotero_state.get(status, zotero_url()),
               "results": results})
    return status


def entry_query(entry: dict[str, Any]) -> dict[str, Any]:
    """find_work's keys for one create-items entry."""
    derived = url_identifiers(entry.get("url"))
    return {"title": entry.get("title"),
            "doi": entry.get("doi") or derived["doi"],
            "isbn": entry.get("isbn"),
            "item_type": entry.get("type") or ENTRY_TYPE_DEFAULT,
            "arxiv": derived["arxiv"], "handle": derived["handle"]}


def create_entries(entries: list[dict[str, Any]], items: list[dict[str, Any]],
                   lib_id: str,
                   collection: str | None,
                   force: bool) -> tuple[list[dict[str, Any]], int]:
    """Look each entry up in the destination library, then save it, one at a
    time: the lookups are live, so an entry for a work an earlier entry of
    the same batch just created finds it and is refused."""
    results: list[dict[str, Any]] = [{"title": entry.get("title")}
                                     for entry in entries]
    z = local_library(lib_id)
    status = 0
    # Zotero has no search by md5: a file this batch already stored is
    # remembered here, so a second entry carrying it is refused.
    stored: dict[str, int] = {}

    def stop(after: int, why: str) -> None:
        for row in results[after + 1:]:
            if "error" not in row:
                row["error"] = why

    for n, entry in enumerate(entries):
        row = results[n]
        pdf = Path(entry["pdf"]) if entry.get("pdf") else None
        if not force and (pdf is None or not pdf.is_file()):
            row["error"] = "no readable PDF for duplicate guard; use --force"
            status = 1
            continue
        if entry.get("attach_pdf") and pdf is not None and not pdf.is_file():
            # --force skips the duplicate guard, not the file to store.
            row["error"] = f"PDF to attach not found: {pdf}"
            status = 1
            continue
        # Only a file this entry stores; a PDF used as evidence alone is not.
        digest = (file_md5(pdf) if entry.get("attach_pdf") and pdf is not None
                  and pdf.is_file() else None)
        if not force and digest in stored:
            row["error"] = (f"same file as entry {stored[digest]} of this "
                            f"batch; use --force")
            status = 1
            continue
        if not force:
            try:
                found = find_work([(lib_id, z)], pdf_path=pdf,
                                  **entry_query(entry))
            except (ZoteroUnavailable, ZoteroSlow, LocalAPIError) as exc:
                row["error"] = f"duplicate guard could not look: {exc}"
                stop(n, "not attempted after the duplicate guard failed")
                # 74/75 say "nothing was done": only true before any save.
                if any(r.get("status") == "created" for r in results):
                    return results, 1
                return results, (EXIT_SLOW if isinstance(exc, ZoteroSlow)
                                 else EXIT_UNAVAILABLE
                                 if isinstance(exc, ZoteroUnavailable) else 1)
            if found["matches"]:
                row["error"] = "already in the library: duplicate match"
                row["matches"] = found["matches"][:5]
                status = 1
                continue
            if found["candidates"]:
                # Never judged here: the caller looks, then passes --force.
                row["error"] = ("works with this title are in the library; "
                                "examine the candidates, then use --force")
                row["candidates"] = found["candidates"][:5]
                status = 1
                continue
            if not set(KEYS) & set(found["consulted"]):
                row["error"] = ("insufficient work identity for duplicate "
                                "guard; use --force")
                status = 1
                continue
        try:
            row["key"] = create_item(z, items[n], collection)
            row["status"] = "created"
            if digest:
                stored[digest] = n
        except (ZoteroUnavailable, ZoteroSlow, LocalAPIError,
                KeyNotGranted) as exc:
            # A save that failed in transit may still have reached Zotero.
            # Stop here: the next run reads the library again, live, and
            # sees the item if it was created.
            row["error"] = (f"create outcome unknown: {exc}"
                            if isinstance(exc, (ZoteroUnavailable, ZoteroSlow))
                            else f"not created: {exc}")
            stop(n, "not attempted after a failed save")
            return results, 1
        if entry.get("attach_pdf") and entry.get("pdf"):
            pdf = Path(entry["pdf"])
            try:
                attach_file(z, row["key"], pdf)
                row["attachment"] = pdf.name
            except (ZoteroUnavailable, ZoteroSlow) as exc:
                row["transport_error"] = (f"created, then Zotero stopped "
                                          f"answering: {exc}")
                stop(n, "not attempted after Zotero stopped")
                return results, 1
            except (LocalAPIError, KeyNotGranted) as exc:
                row["attachment_error"] = str(exc)
                status = 1
    return results, status


def parse_set(pairs: list[str]) -> dict[str, str]:
    """`--set DOI=10.x/y` pairs into a dict. Splits on the FIRST `=` only."""
    out: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise SystemExit(f"--set expects FIELD=VALUE, got {pair!r}")
        field, value = pair.split("=", 1)
        out[field.strip()] = value.strip()
    return out


def find_item(item_key: str, library: str = USER_LIBRARY
              ) -> tuple[zotero.Zotero, dict[str, Any]] | None:
    """(client of its library, item JSON) for a key, None when absent."""
    for lib_id in library_ids(library):
        z = local_library(lib_id)
        try:
            with local_api():
                return z, z.item(item_key)
        except ze.ResourceNotFoundError:
            continue
    return None


def item_fields(z: zotero.Zotero, item: dict[str, Any]) -> dict[str, Any]:
    """An item's fields as Zotero names them: every field its type owns,
    empty when unset, so plan_enrichment can tell "empty" from "this type
    has no such field" (the item JSON omits empty fields)."""
    data = item.get("data", {})
    with local_api():
        fields = z.item_type_fields(data.get("itemType", ""))
    out: dict[str, Any] = {f["field"]: "" for f in fields if "field" in f}
    out.update({k: v for k, v in data.items() if k in out})
    out.update({"key": item.get("key"), "itemType": data.get("itemType")})
    return out


# Bookkeeping item_fields adds; never a field to edit.
NOT_FIELDS = {"key", "itemType"}


def enrich_one(job: dict[str, Any], overwrite: bool, edit: bool,
               library: str = USER_LIBRARY) -> dict[str, Any]:
    """Suggest field edits on ONE existing item; write them with `edit`.
    See plan_enrichment for the guards."""
    item_key = job["item_key"]
    row: dict[str, Any] = {"itemKey": item_key}
    found = find_item(item_key, library)
    if found is None:
        row["status"] = "not found"
        return row
    z, item = found
    data = item_fields(z, item)
    row["title"] = data.get("title")
    sets = {f: v for f, v in job["set"].items() if f not in NOT_FIELDS}
    patch, refusals = plan_enrichment(data, sets, job["expect_title"], overwrite)
    refusals += [f"{f}: not an item field" for f in job["set"] if f in NOT_FIELDS]
    if refusals:
        row["refused"] = refusals
    row["suggested"] = [{"itemKey": item_key, "field": field,
                         "old": data.get(field) or "", "new": value}
                        for field, value in patch.items()]
    row["status"] = "suggested" if patch else "nothing to change"
    if edit and patch:
        try:
            write(z, lambda: z.update_item({**item["data"], **patch}))
            row["status"] = "written"
        except LocalAPIError as exc:
            row["status"] = "not written"
            row["error"] = str(exc)
        except KeyNotGranted as exc:
            row.update(status="not written", error=str(exc))
            exc.row = row  # run_jobs reports it and stops the batch
            raise
    return row


def cmd_suggest_edits(args: argparse.Namespace) -> int:
    """Report the edits; write them only with --edit."""
    if args.jobs_file:
        jobs = json.loads(Path(args.jobs_file).read_text())
    else:
        jobs = [{"item_key": args.item_key,
                 "expect_title": args.expect_title,
                 "set": parse_set(args.set or [])}]
    if isinstance(jobs, dict):
        jobs = [jobs]
    for job in jobs:
        missing = {"item_key", "expect_title", "set"} - set(job)
        if missing:
            raise SystemExit(f"job missing {sorted(missing)}: {job}")
        if not job["set"]:
            raise SystemExit(f"job for {job['item_key']} sets nothing")
        if not isinstance(job["expect_title"], str) or not job["expect_title"]:
            raise SystemExit(f"job for {job['item_key']} has no expect_title")

    def run() -> dict[str, Any]:
        return {"results": run_jobs(
            jobs, lambda j: enrich_one(j, args.overwrite, args.edit,
                                       args.library),
            wrote=args.edit)}

    out, rc = with_zotero("suggest-edits", run)
    if rc is not None:
        return rc
    emit_json({"zotero": zotero_url(), "source": LIBRARY_SOURCE,
               "edit": args.edit,
               **({} if args.edit else {"apply": EDIT_HINT}), **out})
    return enrich_status(out["results"])


EDIT_HINT = "report only: rerun with --edit to write, or edit by hand in Zotero"


def run_jobs(jobs: list[dict[str, Any]], one: Any,
             wrote: bool) -> list[dict[str, Any]]:
    """`one(job)` for each job, in order. When Zotero goes away part-way
    through a run that writes, the rows already done are kept, the job in
    flight is marked unknown and the rest not attempted; a read-only run
    has done nothing, so ZoteroUnavailable (exit 75) and ZoteroSlow (exit
    74) pass through. A key
    Zotero did not grant stops the run too: the rest are not attempted."""
    results: list[dict[str, Any]] = []
    for n, job in enumerate(jobs):
        try:
            results.append(one(job))
        except KeyNotGranted as exc:
            results.append(getattr(exc, "row", None) or {
                "itemKey": job["item_key"], "status": "not written",
                "error": str(exc)})
            results += [{"itemKey": rest["item_key"], "status": "not attempted",
                         "error": KEY_NOT_ATTEMPTED} for rest in jobs[n + 1:]]
            break
        except (ZoteroUnavailable, ZoteroSlow) as exc:
            if not wrote:
                raise
            results.append({"itemKey": job["item_key"], "status": "unknown",
                            "error": f"write outcome unknown: {exc}"})
            results += [{"itemKey": rest["item_key"], "status": "not attempted",
                         "error": "not attempted after Zotero stopped"}
                        for rest in jobs[n + 1:]]
            break
    return results


def enrich_status(results: list[dict[str, Any]]) -> int:
    """Exit code for a suggest-edits run. Non-zero when anything asked for cannot
    be suggested or written — a refusal or a missing item included. A run
    that refused every field and one that suggested every field must not
    return the same code, or the caller cannot tell "ready" from "declined
    to act".
    """
    ok = {"suggested", "nothing to change", "written"}
    return int(any(row.get("refused") or row.get("status") not in ok
                   for row in results))


# --- publish-notes: merged HTML drafts become child notes --------------------
# A reading-note draft is an HTML file reviewed in a project's repository:
# a YAML frontmatter block, which stays in the repository, then the HTML
# body, which becomes the note. Once merged, publish-notes files the body
# as a child note under the work the frontmatter names (`zotero_item`), or
# failing that the body's field table (the row whose first cell reads
# "zotero_item"). The note
# is found again by a Zotero tag, wiki:<project>/<slug>, the slug being the
# draft's file name without extension: never by the note's HTML, which
# Zotero's editor rewrites (a <tbody>, each cell wrapped in a <p>). A note
# is updated in place only while its version is the one this machine
# recorded when it last published it, in a state file outside git; a note
# edited in Zotero since then is refused, never overwritten.

NOTE_TAG_PREFIX = "wiki:"
# Statuses of a publish-notes row that are not a failure.
PUBLISH_OK = {"created", "updated", "in sync", "in sync (markup differs)", "edited in zotero",
              "would create", "would update"}


class _TableRows(HTMLParser):
    """Every table row's cell texts, whatever markup wraps them."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._row is not None and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def draft_field(text: str, name: str) -> str | None:
    """The value of field `name` in a draft's field table: the second cell
    of the first row whose first cell reads `name`; None when absent."""
    parser = _TableRows()
    parser.feed(text)
    parser.close()
    for row in parser.rows:
        if len(row) >= 2 and row[0] == name and row[1]:
            return row[1]
    return None


def split_draft(text: str) -> tuple[dict[str, str], str]:
    """(frontmatter scalars, HTML body) of a draft. The reading-note
    template opens with a YAML block between `---` lines; only its top-level
    `key: value` scalars are read (no YAML library), quotes and a trailing
    `# comment` dropped. A draft without one is all body."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip() != "---":
        return {}, text
    for end in range(1, len(lines)):
        if lines[end].rstrip() == "---":
            break
    else:
        return {}, text
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        match = re.match(r'([A-Za-z_][\w-]*):\s*("[^"]*"|\'[^\']*\'|[^#]*)', line)
        if match:
            meta[match.group(1)] = match.group(2).strip().strip("\"'")
    return meta, "".join(lines[end + 1:])


def publish_state_file(given: str | None = None) -> Path:
    """Where publish-notes records what it published: --state-file, else
    $XDG_STATE_HOME/idh/zotero/publish-notes.json. Outside any repository."""
    if given:
        return Path(given)
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "idh" / "zotero" / "publish-notes.json"


def read_publish_state(path: Path) -> dict[str, Any]:
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"notes": {}}
    if not isinstance(state, dict) or not isinstance(state.get("notes"), dict):
        raise ValueError(f"{path}: not a publish-notes state file")
    return state


def write_publish_state(path: Path, state: dict[str, Any]) -> None:
    """Replace the state file atomically, so a crash keeps the old record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise


def note_tags(note: dict[str, Any]) -> set[str]:
    return {t.get("tag") for t in note.get("data", {}).get("tags", [])}


NOTE_VOID_TAGS = frozenset("area base br col embed hr img input link meta param source track wbr".split())
NOTE_BLOCK_TAGS = frozenset(
    "blockquote dd div dl dt h1 h2 h3 h4 h5 h6 hr li ol p pre table tbody td th thead tr ul".split())
NOTE_WHITESPACE = re.compile(r"[ \t\n\r\f]+")


class NoteMarkup(HTMLParser):
    """Tokenize HTML, retaining structure and any attributes that affect the note."""

    def __init__(self) -> None:
        super().__init__()
        self.tokens: list[tuple] = []

    def handle_starttag(self, tag, attrs):
        self.tokens.append(("start", tag, tuple(sorted(attrs, key=lambda a: a[0]))))

    def handle_endtag(self, tag):
        if tag not in NOTE_VOID_TAGS:
            self.tokens.append(("end", tag))

    def handle_data(self, data):
        self.tokens.append(("text", data))

    def handle_comment(self, data):
        self.tokens.append(("comment", data))

    def handle_decl(self, decl):
        self.tokens.append(("declaration", decl))

    def unknown_decl(self, data):
        self.tokens.append(("unknown_declaration", data))

    def handle_pi(self, data):
        self.tokens.append(("instruction", data))


def canonical_note_markup(text: str) -> list[tuple]:
    parser = NoteMarkup()
    parser.feed(text.strip(" \t\n\r\f"))
    parser.close()
    tokens = parser.tokens
    if (tokens and tokens[0][:2] == ("start", "div")
            and len(tokens[0][2]) == 1
            and tokens[0][2][0][0] == "data-schema-version"):
        depth = 1
        for n, token in enumerate(tokens[1:], 1):
            if token[:2] == ("start", "div"):
                depth += 1
            elif token == ("end", "div"):
                depth -= 1
                if depth == 0:
                    if n == len(tokens) - 1:
                        tokens = tokens[1:-1]
                    break

    def block(token: tuple) -> bool:
        return token[0] in ("start", "end") and token[1] in NOTE_BLOCK_TAGS

    result = []
    literal_depth = 0
    literal_tags = {"pre", "textarea", "script", "style"}
    # A user style can make any whitespace significant.
    styled_whitespace = any(
        name == "style" and value and "white-space" in value.lower()
        for token in tokens if token[0] == "start" for name, value in token[2])
    for n, token in enumerate(tokens):
        kind, data = token[:2]
        if kind == "start" and data in literal_tags:
            literal_depth += 1
        elif kind == "end" and data in literal_tags:
            literal_depth -= 1
        elif kind == "text" and not literal_depth and not styled_whitespace:
            data = NOTE_WHITESPACE.sub(" ", data)
            if n == 0 or block(tokens[n - 1]):
                data = data.lstrip(" ")
            if n == len(tokens) - 1 or block(tokens[n + 1]):
                data = data.rstrip(" ")
            if not data:
                continue
            token = ("text", data)
        result.append(token)
    return result


def plan_note(z: zotero.Zotero, project: str, draft: Path,
              state: dict[str, Any]) -> dict[str, Any]:
    """What publishing one draft takes, read only: a row whose `status` is
    "would create", "would update", "in sync", "in sync (markup differs)",
    "edited in zotero" or "refused", with private fields for apply."""
    slug = draft.stem
    tag = f"{NOTE_TAG_PREFIX}{project}/{slug}"
    row: dict[str, Any] = {"draft": str(draft), "slug": slug, "tag": tag}
    try:
        text = draft.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {**row, "status": "refused", "reason": f"cannot read the draft: {exc}"}
    if any(c.isspace() for c in slug):
        return {**row, "status": "refused",
                "reason": "the draft's file name holds whitespace; a tag key cannot"}
    meta, text = split_draft(text)
    parent = meta.get("zotero_item") or draft_field(text, "zotero_item")
    row["item"] = parent
    if not parent:
        return {**row, "status": "refused",
                "reason": "no zotero_item in the draft's frontmatter or "
                          "field table"}
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    try:
        with local_api():
            children = z.everything(z.children(parent, limit=PAGE))
    except ze.ResourceNotFoundError:
        return {**row, "status": "refused",
                "reason": f"no item {parent} in the library"}
    tagged = [c for c in children if c.get("data", {}).get("itemType") == "note"
              and tag in note_tags(c)]
    row.update(_text=text, _digest=digest)
    if not tagged:
        return {**row, "status": "would create"}
    if len(tagged) > 1:
        return {**row, "status": "refused",
                "note": [c["key"] for c in tagged],
                "reason": f"{len(tagged)} notes under {parent} carry {tag}"}
    note = tagged[0]
    row.update(note=note["key"], _note=note)
    record = state["notes"].get(f"{project}/{slug}")
    # The record must be this note's: same key, library and parent item.
    if not record or (record.get("note"), str(record.get("library")),
                      record.get("item")) != (note["key"], str(z.library_id),
                                              parent):
        note_text = note["data"].get("note")
        if note_text == text:
            return {**row, "status": "in sync", "_adopt": True}
        if (isinstance(note_text, str)
                and canonical_note_markup(note_text) == canonical_note_markup(text)):
            return {**row, "status": "in sync (markup differs)", "_adopt": True}
        return {**row, "status": "refused",
                "reason": "the tagged note has no publish record on this "
                          "machine (published elsewhere, or the state file "
                          "was lost); compare it with the draft in Zotero"}
    if note["version"] != record.get("version"):
        if digest == record.get("sha256"):
            return {**row, "status": "edited in zotero"}
        return {**row, "status": "refused",
                "reason": "edited in Zotero since last publish (version "
                          f"{note['version']}, published as "
                          f"{record.get('version')}); reconcile the draft "
                          "with Zotero's note by hand"}
    if digest == record.get("sha256"):
        return {**row, "status": "in sync"}
    return {**row, "status": "would update"}


def apply_note(z: zotero.Zotero, project: str, row: dict[str, Any],
               state: dict[str, Any], state_path: Path) -> None:
    """Carry out a planned row; record the note's new version at once."""
    if row["status"] == "would create":
        payload = {"itemType": "note", "parentItem": row["item"],
                   "note": row["_text"], "tags": [{"tag": row["tag"]}],
                   "collections": [], "relations": {}}
        result = write(z, lambda: z.create_items([payload]))
        if not result.get("successful"):
            failed = next(iter((result.get("failed") or {}).values()), {})
            raise LocalAPIError(f"Zotero did not create the note: "
                                f"{failed.get('message', result)}")
        row["note"] = next(iter(result["successful"].values()))["key"]
        row["status"] = "created"
    elif row["status"] == "would update":
        note = row["_note"]
        write(z, lambda: z.update_item({**note["data"], "note": row["_text"],
                                        "version": note["version"]}))
        row["status"] = "updated"
    elif not row.get("_adopt"):
        return
    if row["status"] == "in sync (markup differs)":
        # Record the version whose body was compared, even if a later
        # edit has already changed it.
        version = row["_note"]["version"]
    else:
        with local_api():
            version = z.item(row["note"])["version"]
    state["notes"][f"{project}/{row['slug']}"] = {
        "library": z.library_id, "item": row["item"], "note": row["note"],
        "version": version, "sha256": row["_digest"],
        "published": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    write_publish_state(state_path, state)


def resolve_collection(z: zotero.Zotero, given: str) -> str:
    """The key of the collection `given` names in z's library: a key, or a
    path of names joined by '/' ("Project / Sources"). Raises ValueError."""
    with local_api():
        every = z.everything(z.collections(limit=PAGE))
    if any(c["key"] == given for c in every):
        return given
    names = [n.strip() for n in given.split("/")]
    parent: str | bool = False
    for name in names:
        hits = [c for c in every if c["data"]["name"] == name
                and c["data"].get("parentCollection", False) == parent]
        if len(hits) != 1:
            raise ValueError(f"--collection {given!r}: {len(hits)} "
                             f"collections named {name!r} at that level, "
                             f"or no such key in this library")
        parent = hits[0]["key"]
    return str(parent)


def plan_filing(z: zotero.Zotero, row: dict[str, Any], collection: str) -> None:
    """Say, read only, whether the row's parent item needs filing."""
    if row["status"] == "refused" or not row.get("item"):
        return
    with local_api():
        held = z.item(row["item"])["data"].get("collections", [])
    row["collection"] = "already in" if collection in held else "would add"


def apply_filing(z: zotero.Zotero, row: dict[str, Any], collection: str) -> None:
    """Add the parent to the collection, keeping its others; read it back."""
    if row.get("collection") != "would add":
        return
    with local_api():
        item = z.item(row["item"])
    write(z, lambda: z.addto_collection(collection, item))
    with local_api():
        held = z.item(row["item"])["data"].get("collections", [])
    if collection not in held:
        raise LocalAPIError(f"read back: {row['item']} is not in "
                            f"collection {collection}")
    row["collection"] = "added"


def public_row(row: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def cmd_publish_notes(args: argparse.Namespace) -> int:
    project = args.project
    if not project or any(c.isspace() or c == "/" for c in project):
        emit_json({"error": f"--project {project!r}: one word, no '/'"})
        return 1
    state_path = publish_state_file(getattr(args, "state_file", None))
    drafts = [Path(d) for d in args.drafts]
    try:
        state = read_publish_state(state_path)
    except (OSError, ValueError) as exc:
        emit_json({"error": str(exc)})
        return 1
    payload: dict[str, Any] = {"project": project, "dry_run": args.dry_run,
                               "state_file": str(state_path)}
    try:
        ensure_zotero()
        z = local_library(getattr(args, "library", USER_LIBRARY))
    except ZoteroUnavailable as exc:
        print(f"publish-notes: {exc}", file=sys.stderr)
        emit_json({**payload, **unavailable_payload(exc)})
        return EXIT_UNAVAILABLE
    except ZoteroSlow as exc:
        print(f"publish-notes: {exc}", file=sys.stderr)
        emit_json({**payload, **slow_payload(exc)})
        return EXIT_SLOW
    except (LocalAPIError, ValueError) as exc:
        emit_json({**payload, "error": str(exc)})
        return 1
    payload["zotero"] = zotero_url()
    target = getattr(args, "collection", None)
    if target:
        try:
            target = resolve_collection(z, target)
        except ZoteroUnavailable as exc:
            print(f"publish-notes: {exc}", file=sys.stderr)
            emit_json({**payload, **unavailable_payload(exc)})
            return EXIT_UNAVAILABLE
        except ZoteroSlow as exc:
            print(f"publish-notes: {exc}", file=sys.stderr)
            emit_json({**payload, **slow_payload(exc)})
            return EXIT_SLOW
        except (LocalAPIError, ValueError) as exc:
            emit_json({**payload, "error": str(exc)})
            return 1
        payload["collection"] = target
    rows: list[dict[str, Any]] = []
    status = 0
    if not args.dry_run:
        state_path.parent.mkdir(parents=True, exist_ok=True)
    lock = (contextlib.nullcontext() if args.dry_run
            else directory_locks([state_path.parent]))
    with contextlib.ExitStack() as held:
        try:
            held.enter_context(lock)
            # Read again under the lock: another run may have just written.
            if not args.dry_run:
                state = read_publish_state(state_path)
        except (OSError, ValueError) as exc:
            emit_json({**payload, "error": str(exc)})
            return 1
        for n, draft in enumerate(drafts):
            row: dict[str, Any] = {"draft": str(draft), "slug": draft.stem}
            try:
                row = plan_note(z, project, draft, state)
                if target:
                    plan_filing(z, row, target)
                if not args.dry_run:
                    apply_note(z, project, row, state, state_path)
                    if target:
                        apply_filing(z, row, target)
                rows.append(row)
            except (ZoteroUnavailable, ZoteroSlow) as exc:
                code = (EXIT_UNAVAILABLE if isinstance(exc, ZoteroUnavailable)
                        else EXIT_SLOW)
                in_flight = (not args.dry_run and row.get("status")
                             in ("would create", "would update"))
                if not rows and not in_flight:
                    # Nothing written: the whole run is a no-op.
                    print(f"publish-notes: {exc}", file=sys.stderr)
                    emit_json({**payload, **(unavailable_payload(exc)
                               if code == EXIT_UNAVAILABLE
                               else slow_payload(exc))})
                    return code
                if in_flight:
                    row.update(status="unknown",
                               reason=f"write outcome unknown: {exc}")
                else:
                    row.update(status="not attempted", reason=str(exc))
                rows.append(row)
                rows += [{"draft": str(d), "slug": d.stem,
                          "status": "not attempted",
                          "reason": "not attempted after Zotero stopped"}
                         for d in drafts[n + 1:]]
                payload["zotero"] = ("unavailable" if code == EXIT_UNAVAILABLE
                                     else "slow")
                status = code
                break
            except (LocalAPIError, KeyNotGranted, OSError) as exc:
                row.update(status="not written", reason=str(exc))
                rows.append(row)
                if isinstance(exc, KeyNotGranted):
                    rows += [{"draft": str(d), "slug": d.stem,
                              "status": "not attempted", "reason": KEY_NOT_ATTEMPTED}
                             for d in drafts[n + 1:]]
                    break
    if not status and any(r["status"] not in PUBLISH_OK for r in rows):
        status = 1
    emit_json({**payload, "results": [public_row(r) for r in rows]})
    return status


# --- pull-notes: a project's child notes back to HTML snapshots --------------
# The read side of publish-notes: the notes tagged wiki:<project>/<slug>, as
# the HTML Zotero holds now (an edit made in Zotero's editor included) with
# the metadata that tells which version it is. Nothing is written to Zotero.
# The consumer wraps the HTML in whatever envelope it needs.

def project_notes(z: zotero.Zotero, project: str) -> list[tuple[str, dict[str, Any]]]:
    """(tag, note) for every child note carrying a tag of `project`, each
    page read to its end. The tag list is asked for by prefix; a tag is
    matched exactly again here, whatever the server's matching."""
    prefix = f"{NOTE_TAG_PREFIX}{project}/"
    found: dict[str, tuple[str, dict[str, Any]]] = {}
    with local_api():
        tags = z.everything(z.tags(q=prefix, qmode="startsWith", limit=PAGE))
        for name in sorted({t if isinstance(t, str) else t.get("tag", "")
                            for t in tags}):
            if not name.startswith(prefix) or len(name) == len(prefix):
                continue
            for item in z.everything(z.items(tag=name, itemType="note",
                                             limit=PAGE)):
                if (item["data"].get("itemType") == "note"
                        and name in note_tags(item)):
                    found[f"{name}\0{item['key']}"] = (name, item)
    return list(found.values())


def pulled_row(tag: str, note: dict[str, Any], prefix: str) -> dict[str, Any]:
    data = note["data"]
    return {"slug": tag[len(prefix):], "tag": tag,
            "item": data.get("parentItem"), "note": note["key"],
            "version": note["version"],
            "date_modified": data.get("dateModified"),
            "html": data.get("note", ""), "status": "pulled"}


def cmd_pull_notes(args: argparse.Namespace) -> int:
    project = args.project
    if not project or any(c.isspace() or c == "/" for c in project):
        emit_json({"error": f"--project {project!r}: one word, no '/'"})
        return 1
    payload: dict[str, Any] = {"project": project}
    prefix = f"{NOTE_TAG_PREFIX}{project}/"
    try:
        ensure_zotero()
        z = local_library(getattr(args, "library", USER_LIBRARY))
        found = project_notes(z, project)
    except ZoteroUnavailable as exc:
        print(f"pull-notes: {exc}", file=sys.stderr)
        emit_json({**payload, **unavailable_payload(exc)})
        return EXIT_UNAVAILABLE
    except ZoteroSlow as exc:
        print(f"pull-notes: {exc}", file=sys.stderr)
        emit_json({**payload, **slow_payload(exc)})
        return EXIT_SLOW
    except (LocalAPIError, ValueError) as exc:
        emit_json({**payload, "error": str(exc)})
        return 1
    payload["zotero"] = zotero_url()
    rows = sorted((pulled_row(t, n, prefix) for t, n in found),
                  key=lambda r: (r["slug"], r["note"]))
    slugs = [r["slug"] for r in rows]
    status = 0
    for row in rows:
        if slugs.count(row["slug"]) > 1:
            row.update(status="ambiguous", html=None,
                       reason=f"{slugs.count(row['slug'])} notes carry {row['tag']}")
            status = 1
    if getattr(args, "out_dir", None):
        out = Path(args.out_dir)
        try:
            out.mkdir(parents=True, exist_ok=True)
            for row in rows:
                if row["status"] == "pulled":
                    target = out / f"{row['slug']}.html"
                    target.write_text(row.pop("html"), encoding="utf-8")
                    row["file"] = str(target)
        except OSError as exc:
            emit_json({**payload, "error": f"cannot write {out}: {exc}"})
            return 1
        for row in rows:
            row.pop("html", None)
    emit_json({**payload, "results": rows})
    return status


# --- CLI -------------------------------------------------------------------

def with_zotero(command: str, read: Any) -> tuple[Any, int | None]:
    """Run `read()` against a Zotero made to answer: (result, None), or
    (None, exit status) after printing why nothing was done."""
    try:
        ensure_zotero()
        return read(), None
    except ZoteroUnavailable as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        emit_json(unavailable_payload(exc))
        return None, EXIT_UNAVAILABLE
    except ZoteroSlow as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        emit_json(slow_payload(exc))
        return None, EXIT_SLOW
    except (LocalAPIError, ValueError) as exc:
        print(f"{command}: {exc}", file=sys.stderr)
        emit_json({"error": str(exc), "verdict": "unchecked"})
        return None, 1


def cmd_extract_metadata(args: argparse.Namespace) -> int:
    """What each PDF says about itself. Input-format dependent (PDF), and
    never contacts Zotero: its output is find-work's input."""
    out: list[dict[str, Any]] = []
    for pdf_arg in args.pdf:
        pdf = Path(pdf_arg)
        if not pdf.is_file():
            out.append({"pdf": str(pdf), "error": "not found"})
            continue
        try:
            out.append(extract_one(pdf))
        except Exception as exc:
            out.append({"pdf": str(pdf), "error": f"{type(exc).__name__}: {exc}"})
    emit_json({"items": out})
    return int(any("error" in row for row in out))


# ---------------------------------------------------------------------------
# The library, as Zotero's own search answers
#
# find-work and create-items ask Zotero's search for each key. Report-only
# check-staging looks in an immutable database read first. Its API-only
# path and report-duplicates list attachments once per pass.
#
# Content identity is the strongest key: it survives renaming, re-filing and
# metadata drift. Zotero 10 reports each stored file's md5 (Zotero's own
# hash; the harness hashes only the staged file, with the same algorithm).
# Zotero offers no search by md5, so check-staging looks the staged file's
# md5 up in that run's listing (hash_index); find-work, for one file, and
# create-items compare it only with the works another key found.
# ---------------------------------------------------------------------------

LIBRARY_SOURCE = "zotero local API (live)"
SQLITE_SOURCE = "zotero.sqlite (immutable read)"
# A title with fewer words of three letters or more is not searched: its
# hits would be any work at all, and the key could vouch for nothing.
TITLE_MIN_WORDS = 3
# Title candidates returned per query: one page, never the whole library.
CANDIDATES = 25
WORK_FIELDS = ("title", "date", "DOI", "ISBN", "url", "extra", "archiveID",
               "number")


def file_url_path(url: str | None) -> str | None:
    """Local path of a file:// URL, None for anything else."""
    if not url:
        return None
    parts = urllib.parse.urlsplit(url)
    # A host in the URL (file://server/share) is not a path on this machine.
    if parts.scheme != "file" or parts.netloc not in ("", "localhost"):
        return None
    return urllib.request.url2pathname(parts.path)


def _attachment_record(item: dict[str, Any], lib_id: str) -> dict[str, Any]:
    """What identifies an attachment's file: its md5 (Zotero 10 reports it
    for a stored file), its size and its path (`links.enclosure`; a linked
    file's absolute `data.path`)."""
    data = item.get("data", {})
    link = data.get("linkMode") or ""
    enclosure = item.get("links", {}).get("enclosure") or {}
    path = file_url_path(enclosure.get("href"))
    raw = data.get("path") or ""
    if link == "linked_file" and raw and Path(raw).is_absolute():
        path = raw
    return {"key": item["key"], "parent": data.get("parentItem") or None,
            "title": data.get("title") or "",
            "filename": data.get("filename") or Path(raw.partition(":")[2]
                                                      or raw).name,
            "md5": (data.get("md5") or "").lower() or None,
            "size": enclosure.get("length"), "path": path,
            "contentType": data.get("contentType") or "", "linkMode": link,
            "library": lib_id}


def work_record(item: dict[str, Any], lib_id: str) -> dict[str, Any]:
    data = item.get("data", {})
    return {"key": item["key"], "itemType": data.get("itemType", ""),
            "creators": [c.get("lastName") or c.get("name") or ""
                         for c in data.get("creators", [])
                         if c.get("lastName") or c.get("name")],
            "library": lib_id,
            **{f: str(data.get(f) or "") for f in WORK_FIELDS}}


def libraries(library: str = USER_LIBRARY) -> list[tuple[str, zotero.Zotero]]:
    """(library id, client) for each library a selector names."""
    return [(lib_id, local_library(lib_id)) for lib_id in library_ids(library)]


def search_works(z: zotero.Zotero, lib_id: str, query: str,
                 limit: int | None = None) -> list[dict[str, Any]]:
    """Top-level works matching `query` in any field or creator, through
    Zotero's quick search (`qmode=everything`); trash excluded. Every page,
    or the first `limit` hits."""
    with local_api():
        first = z.top(q=query, qmode="everything", limit=limit or PAGE)
        items = first if limit else z.everything(first)
    return [work_record(i, lib_id) for i in items
            if i.get("data", {}).get("itemType") not in NOT_WORKS
            and not i.get("data", {}).get("parentItem")]


def works_by_key(z: zotero.Zotero, lib_id: str, keys: set[str]
                 ) -> dict[str, dict[str, Any]]:
    """The works among `keys` that exist and are not trashed."""
    found: dict[str, dict[str, Any]] = {}
    ordered = sorted(keys)
    for start in range(0, len(ordered), 50):
        chunk = ",".join(ordered[start:start + 50])
        with local_api():
            items = z.everything(z.items(itemKey=chunk, limit=PAGE))
        found.update({i["key"]: work_record(i, lib_id) for i in items
                      if i.get("data", {}).get("itemType") not in NOT_WORKS})
    return found


def file_evidence(z: zotero.Zotero, lib_id: str, key: str,
                  digest: str | None) -> tuple[dict[str, bool],
                                               dict[str, Any] | None]:
    """Whether a work holds a stored file (a PDF), and its attachment whose
    md5 is `digest`. A stored file counts only when Zotero shows one, its
    md5 or its size: the enclosure URL alone is sent for every stored-file
    attachment, one created without its file included."""
    return _attachment_evidence(_file_attachments(z, lib_id, key), digest)


def _file_attachments(z: zotero.Zotero, lib_id: str, key: str) -> list[dict[str, Any]]:
    with local_api():
        children = z.everything(z.children(key, limit=PAGE))
    return [_attachment_record(c, lib_id) for c in children
            if c.get("data", {}).get("itemType") == "attachment"]


def _attachment_evidence(atts: list[dict[str, Any]], digest: str | None
                         ) -> tuple[dict[str, bool], dict[str, Any] | None]:
    stored = [a for a in atts if a["linkMode"].startswith("imported")
              and (a["md5"] or a["size"] is not None)]
    same = next((a for a in atts if digest and a["md5"] == digest), None)
    return ({"has_file": bool(stored),
             "has_pdf": any(a["contentType"] == "application/pdf"
                            for a in stored)}, same)


class StagingLookups:
    """Reuse library reads across files and retries within one audit pass."""

    def __init__(self) -> None:
        self.search = cache(search_works)
        self.attachments = cache(_file_attachments)

    source = LIBRARY_SOURCE

    def identifier(self, z: zotero.Zotero, lib_id: str, kind: str, supplied: str,
                   queries: list[str], carries) -> list[dict[str, Any]]:
        return [work for query in queries for work in self.search(z, lib_id, query)
                if carries(work, supplied)]

    def works_by_key(self, z: zotero.Zotero, lib_id: str, keys: set[str]
                     ) -> dict[str, dict[str, Any]]:
        return works_by_key(z, lib_id, keys)

    def file_evidence(self, z: zotero.Zotero, lib_id: str, key: str, digest: str | None
                      ) -> tuple[dict[str, bool], dict[str, Any] | None]:
        return _attachment_evidence(self.attachments(z, lib_id, key), digest)


# The whole attachment listing's budget, in seconds. Zotero hashes each
# stored file it lists, so the listing is slow: measured 2026-11-10 on the
# author's library, 8,850 hashed attachments in 63 s at PAGE = 100. Each
# page also has pyzotero's own per-request timeout.
INDEX_WAIT = 600.0


def list_attachments(z: zotero.Zotero, lib_id: str,
                     deadline: float | None = None) -> list[dict[str, Any]]:
    """Every attachment of one library, trash excluded, with the md5
    Zotero reports for its stored file. The local API has no md5 filter
    (an `md5` parameter is ignored, a quick search for the md5 finds
    nothing), so the whole list is read. Past `deadline` (time.monotonic),
    no further page is asked for: ZoteroSlow."""
    def in_time() -> None:
        if deadline is not None and time.monotonic() >= deadline:
            raise ZoteroSlow(f"the attachment listing did not finish within "
                             f"{INDEX_WAIT:.0f} s")

    with local_api():
        in_time()
        items = list(z.items(itemType="attachment", limit=PAGE))
        while z.links and z.links.get("next"):
            in_time()
            items.extend(z.follow())
    return [_attachment_record(i, lib_id) for i in items
            if not i.get("data", {}).get("deleted")]


def hash_index(libs: list[tuple[str, zotero.Zotero]]) -> dict[str, Any]:
    """Zotero's own attachment md5s for the libraries looked in, for one
    run: never computed by the harness over library files, never kept.

    A listing Zotero does not finish in time, or refuses, leaves the index
    `skipped` with its reason: the run goes on with the other keys and
    concludes no absence. Zotero going away is the whole run's failure."""
    by_md5: dict[str, list[dict[str, Any]]] = {}
    started = time.monotonic()
    try:
        for lib_id, z in libs:
            for att in list_attachments(z, lib_id, started + INDEX_WAIT):
                if att["md5"]:
                    by_md5.setdefault(att["md5"], []).append(att)
    except (ZoteroSlow, LocalAPIError, ze.ResourceNotFoundError) as exc:
        return {"status": "skipped", "slow": isinstance(exc, ZoteroSlow),
                "reason": str(exc).splitlines()[0] if str(exc)
                else type(exc).__name__, "by_md5": {}}
    return {"status": "built", "libraries": [lib for lib, _ in libs],
            "hashed_attachments": sum(len(v) for v in by_md5.values()),
            "seconds": round(time.monotonic() - started, 1),
            "by_md5": by_md5}


def index_summary(index: dict[str, Any]) -> dict[str, Any]:
    """The index as a report shows it: its status, not its contents."""
    return {k: v for k, v in index.items() if k != "by_md5"}


# A user id no account has: the local API refuses it and names the real one.
_FOREIGN_USER = "999999999999"


def local_account() -> str | None:
    """The zotero.org user id the client is signed in as, None if none.

    The local API is asked for another user's data, which it refuses with
    "use userID 0 or <id>" naming the signed-in account, or "use userID 0"
    alone when no one is signed in; the opt-in check then refuses: it fails
    closed.
    """
    z = zotero.Zotero(_FOREIGN_USER, "user", local=True, client=http_client())
    z.endpoint = f"{zotero_base()}/api"
    try:
        with local_api():
            z.settings()
    except LocalAPIError as exc:
        text = str(exc.__cause__ or exc)
        if "use userID 0" not in text:
            raise
        match = re.search(r"use userID 0 or (\d+)", text)
        return match.group(1) if match else None
    raise LocalAPIError("the local API served another user's data; "
                        "cannot tell the signed-in account")


def file_md5(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "md5").hexdigest()


@contextlib.contextmanager
def directory_locks(directories: list[Path], wait: float = LOCK_WAIT):
    """One advisory flock per directory, in stable order.

    The lock is taken on the directory itself, so it leaves no file behind
    and dies with the process. A lock not obtained within `wait` seconds
    raises OSError rather than hang an unattended run.
    """
    with contextlib.ExitStack() as stack:
        for directory in sorted({Path(d).resolve() for d in directories}):
            if not directory.is_dir():
                continue
            fd = os.open(directory, os.O_RDONLY)
            stack.callback(os.close, fd)
            deadline = time.monotonic() + wait
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise OSError(f"{directory} is locked by another run "
                                      f"for over {wait:.0f} s") from None
                    time.sleep(0.2)
            stack.callback(fcntl.flock, fd, fcntl.LOCK_UN)
        yield


def fold(s: str | None) -> str:
    """Accent-, case- and punctuation-insensitive form, words single-spaced."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", s.casefold()))


# Both forms Zotero actually stores: "arXiv:2401.01234" in Extra, and an
# arxiv.org/abs/ URL in the url field.
ARXIV_ANY_RE = re.compile(
    r"(?:arxiv\.org/(?:abs|pdf)/|arxiv[:\s]\s*)"
    r"((?:\d{4}\.\d{4,5})|(?:[a-z-]+/\d{7}))",
    re.IGNORECASE)
HDL_ANY_RE = re.compile(r"hdl\.handle\.net/([^\s)\]]+)", re.IGNORECASE)


def normal_doi(raw: str | None) -> str:
    return re.sub(r"^(?:(?:https?://)?(?:www\.|dx\.)?doi\.org/|doi:\s*)", "",
                  (raw or "").strip(), flags=re.IGNORECASE).strip().lower()


def isbn13s(raw: str | None) -> set[str]:
    """Every valid ISBN in `raw`, as ISBN-13 (isbnlib checks the digit)."""
    return {code for code in (isbnlib.to_isbn13(isbnlib.canonical(c))
                              for c in isbnlib.get_isbnlike(raw or ""))
            if code}


def isbn_queries(isbn: str) -> list[str]:
    """The spellings of one ISBN a Zotero field may hold: 13 and 10 digits,
    bare and hyphenated (Zotero's search matches the stored text)."""
    forms: set[str] = set()
    for code13 in isbn13s(isbn):
        for code in (code13, isbnlib.to_isbn10(code13)):
            if code:
                forms |= {code, isbnlib.mask(code) or code}
    return sorted(forms)


def normal_arxiv(raw: str) -> str:
    """An arXiv id, from a bare id, `arXiv:` form or arxiv.org URL, without
    its version suffix; "" when there is none."""
    match = ARXIV_ANY_RE.search(raw) or re.fullmatch(
        r"\s*((?:\d{4}\.\d{4,5})|(?:[a-z-]+/\d{7}))(?:v\d+)?\s*", raw,
        re.IGNORECASE)
    return match.group(1).lower() if match else ""


def handle_path(raw: str) -> str:
    match = HDL_ANY_RE.search(raw)
    return (match.group(1) if match else raw).lower().rstrip("/")


DOI_HOSTS = {"doi.org", "dx.doi.org", "www.doi.org"}


def url_identifiers(url: str | None) -> dict[str, str | None]:
    """The identifiers a URL's own grammar states: an arXiv id
    (arxiv.org/abs|pdf/...), a handle (hdl.handle.net/...), a DOI (a
    doi.org URL, whose path is the DOI). A DOI inside a publisher's path is
    not taken: where it ends is not stated there, and a wrong DOI that
    misses would read as a key that looked."""
    url = str(url or "").strip()
    arxiv = ARXIV_ANY_RE.search(url)
    handle = HDL_ANY_RE.search(url)
    parts = urllib.parse.urlsplit(url)
    doi = urllib.parse.unquote(parts.path.lstrip("/"))
    return {"arxiv": arxiv.group(1) if arxiv else None,
            "handle": handle.group(1) if handle else None,
            "doi": doi if parts.netloc.lower() in DOI_HOSTS
            and DOI_BARE_RE.fullmatch(doi) else None}


# ---------------------------------------------------------------------------
# Fetch receipts (ticket 1503)
#
# A fetcher (scripts/fulltext_cascade.py, skills/zotero/scripts/probe-url.py)
# appends the JSON line it prints to `.receipts.jsonl` beside the file it
# fetched: its identifiers as given or found, its URL, its md5. This side only
# reads. Losing the file loses nothing but these keys.
# ---------------------------------------------------------------------------

RECEIPTS_NAME = ".receipts.jsonl"
RECEIPT_IDS = ("doi", "isbn", "arxiv", "handle")


def normal_url(raw: str | None) -> str:
    """A URL as compared with an item's `url` field: scheme and host in
    lower case, no fragment, no trailing slash on the path. The query string
    and the rest of the path are kept as they are."""
    parts = urllib.parse.urlsplit(str(raw or "").strip())
    if not (parts.scheme and parts.netloc):
        return ""
    host = parts.netloc.rpartition("@")
    netloc = host[0] + host[1] + host[2].lower()
    return urllib.parse.urlunsplit((parts.scheme.lower(), netloc,
                                    parts.path.rstrip("/"), parts.query, ""))


def read_receipts(directory: Path) -> list[dict[str, Any]]:
    """The receipts of one staging folder, oldest first; a line that is not
    a JSON object is passed over."""
    rows: list[dict[str, Any]] = []
    try:
        lines = (directory / RECEIPTS_NAME).read_text(
            encoding="utf-8").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def find_receipt(path: Path) -> tuple[dict[str, Any] | None, bool]:
    """(receipt, exact): the newest receipt of `path`, the one holding its
    md5 (exact), so that a rename does not lose it; else the one recording
    its name (not exact), so that an edit (OCR, page cuts) does not either.
    A name-only receipt may be stale (the file replaced by another under the
    same name), so its keys are hints, never grounds to write. A file both
    renamed and edited has none."""
    rows = read_receipts(path.parent)
    if not rows or not path.is_file():
        return None, False
    digest = file_md5(path)
    for row in reversed(rows):
        if row.get("md5") == digest:
            return row, True
    for row in reversed(rows):
        if isinstance(row.get("path"), str) and Path(row["path"]).name == path.name:
            return row, False
    return None, False


def receipt_keys(receipt: dict[str, Any] | None
                 ) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """(given identifiers, scraped identifiers, URLs) a receipt states.
    Scraped ones were read from page text by the fetcher
    (`identifiers_scraped` names them): a cited work's may be among them.
    An identifier the URL's own grammar states is given."""
    receipt = receipt or {}
    ids = receipt.get("identifiers")
    ids = ids if isinstance(ids, dict) else {}
    marked = receipt.get("identifiers_scraped")
    marked = set(marked) if isinstance(marked, list) else set()
    urls = list(dict.fromkeys(
        normal_url(u) for u in (receipt.get("url"), receipt.get("final_url"))
        if isinstance(u, str) and normal_url(u)))
    given = {k: str(ids[k]) for k in RECEIPT_IDS
             if ids.get(k) and k not in marked}
    for url in urls:
        for key, value in url_identifiers(url).items():
            if value and key not in given:
                given[key] = value
    scraped = {k: str(ids[k]) for k in RECEIPT_IDS
               if ids.get(k) and k in marked and k not in given}
    return given, scraped, urls


# biblatex `eprinttype` (BibTeX's `archiveprefix`) values naming a scheme
# the lookup knows; an eprint of another scheme is not looked up.
EPRINT_ARXIV = {"arxiv"}
EPRINT_HANDLE = {"hdl", "handle"}


def bib_identifiers(entry: dict[str, Any]) -> dict[str, str | None]:
    """A .bib entry's identifiers: its doi, isbn, arxiv and handle fields,
    then those its url and eprint state (an eprint with no type is taken as
    arXiv when it has an arXiv id's form). A field given wins."""
    ids: dict[str, str | None] = {
        k: str(entry.get(k) or "").strip() or None
        for k in ("doi", "isbn", "arxiv", "handle")}
    derived = url_identifiers(entry.get("url"))
    eprint = str(entry.get("eprint") or "").strip()
    scheme = str(entry.get("eprinttype") or entry.get("archiveprefix")
                 or "").strip().lower()
    if eprint and scheme in EPRINT_HANDLE:
        derived["handle"] = derived["handle"] or eprint
    elif eprint and (scheme in EPRINT_ARXIV or not scheme):
        derived["arxiv"] = derived["arxiv"] or normal_arxiv(eprint) or None
    return {k: ids[k] or derived.get(k) for k in ids}


def extra_lines(extra: str, label: str) -> list[str]:
    """The values of `label:` lines in an Extra field, the form Zotero (and
    create-items) store an identifier a type has no field for in. A DOI
    elsewhere in Extra ("Comment on 10.1234/x") is another work's."""
    return [m.group(1) for m in re.finditer(
        rf"(?im)^\s*{label}:\s*(.+?)\s*$", extra or "")]


ARXIV_URL_RE = re.compile(r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/\S+",
                          re.IGNORECASE)
HANDLE_URL_RE = re.compile(r"https?://hdl\.handle\.net/\S+", re.IGNORECASE)


def first_token(value: str) -> str:
    return (value.split() or [""])[0]


# A part of a volume carries the volume's ISBN, which identifies the volume,
# not the part: another chapter of the same book is not this work.
ISBN_OF_A_VOLUME = {"bookSection", "conferencePaper", "encyclopediaArticle",
                    "dictionaryEntry"}

# Each identifier key: the queries to send Zotero, and the check that a
# returned work's own field carries the identifier (the quick search matches
# a substring in any field, an abstract citing the DOI included).
IDENTIFIER_KEYS: tuple[tuple[str, Any, Any], ...] = (
    ("doi", lambda v: [d for d in [normal_doi(v)] if DOI_BARE_RE.fullmatch(d)],
     lambda w, v: normal_doi(v) in {
         normal_doi(first_token(d))
         for d in [w["DOI"], *extra_lines(w["extra"], "DOI")] if d}),
    ("isbn", isbn_queries,
     lambda w, v: w["itemType"] not in ISBN_OF_A_VOLUME and bool(
         isbn13s(v) & isbn13s(" ".join([w["ISBN"],
                                        *extra_lines(w["extra"], "ISBN")])))),
    ("arxiv", lambda v: [a for a in [normal_arxiv(v)] if a],
     lambda w, v: normal_arxiv(v) in {
         normal_arxiv(first_token(a))
         for a in [*extra_lines(w["extra"], "arXiv"), w["archiveID"],
                   w["url"] if ARXIV_URL_RE.fullmatch(w["url"]) else ""]
         if a} - {""}),
    ("handle", lambda v: [h for h in [handle_path(v)]
                          if re.fullmatch(r"[^\s/:]+/\S+", h)],
     lambda w, v: bool(HANDLE_URL_RE.fullmatch(w["url"]))
     and handle_path(v) == handle_path(w["url"])),
)


KEYS = ("doi", "isbn", "arxiv", "handle", "title")


def find_work(libs: list[tuple[str, zotero.Zotero]], *,
              doi: str | None = None, isbn: str | None = None,
              arxiv: str | None = None, handle: str | None = None,
              title: str | None = None, item_type: str | None = None,
              pdf_path: Path | None = None,
              isbn_unusable: str | None = None,
              md5_index: dict[str, Any] | None = None,
              from_text: bool = False,
              hints: dict[str, str | None] | None = None,
              urls: list[str] | None = None,
              staging_lookups: StagingLookups | None = None) -> dict[str, Any]:
    """Is this work in the libraries? Search each key through the selected reader.

    `matches` are the works whose own field carries a given identifier
    (DOI, ISBN, arXiv id, handle), or that hold a stored copy of `pdf_path`
    (`storageHash`): the only matches asserted. `candidates` are what
    Zotero's search returns for the title, for the caller to judge; they
    are never a match unless their stored file is `pdf_path` itself.
    "consulted" and "skipped" keep a clean negative apart from a lookup
    that could not run. `isbn_unusable`, a reason, skips the ISBN.

    With `md5_index` (hash_index()), the file's md5 is looked up among
    every stored attachment of the libraries, so a copy no other key finds
    is still seen; without it, only the works another key found are
    compared. `from_text` labels the identifiers as read from the file's
    own pages ("doi (from text)"), which may be a cited work's. `urls`
    (a fetch receipt's) are matched against a work's `url` field, equal
    after `normal_url`. `hints` are identifiers of the same kinds that are
    looked up and reported as "doi (hint)" but license neither `absent` nor a
    write.
    """
    consulted: list[str] = []
    skipped: list[str] = []
    found: dict[str, dict[str, Any]] = {}
    owner: dict[str, tuple[str, zotero.Zotero]] = {}

    def emit(work: dict[str, Any], why: str,
             lib: tuple[str, zotero.Zotero]) -> None:
        if work["key"] in found:
            if why != "title" and why not in found[work["key"]]["why"]:
                found[work["key"]]["why"].append(why)
            return
        owner[work["key"]] = lib
        found[work["key"]] = {
            "key": work["key"], "why": [why], "title": work["title"],
            "date": work["date"], "itemType": work["itemType"],
            "creators": work["creators"], "library": work["library"],
            "attachment": None}

    search = staging_lookups.search if staging_lookups else search_works
    identifier = (staging_lookups or StagingLookups()).identifier
    evidence_for = staging_lookups.file_evidence if staging_lookups else file_evidence
    by_key = staging_lookups.works_by_key if staging_lookups else works_by_key
    digest = file_md5(pdf_path) if pdf_path and pdf_path.is_file() else None
    indexed = md5_index is not None and md5_index["status"] == "built"
    if digest and indexed:
        consulted.append("storageHash")
        hits = md5_index["by_md5"].get(digest, [])
        for lib in libs:
            mine = [a for a in hits if a["library"] == lib[0]]
            parents = {a["parent"] for a in mine if a["parent"]}
            # Not trashed: works_by_key leaves a trashed parent out.
            works = by_key(lib[1], lib[0], parents) if parents else {}
            for att in mine:
                if att["parent"] in works:
                    emit(works[att["parent"]], "storageHash", lib)
                    found[att["parent"]]["attachment"] = att
                elif not att["parent"]:
                    # A standalone attachment: the file is stored, under
                    # no work.
                    emit({"key": att["key"], "title": att["title"],
                          "date": "", "itemType": "attachment",
                          "creators": [], "library": lib[0]},
                         "storageHash", lib)
                    found[att["key"]].update(
                        attachment=att, standalone=True, has_file=True,
                        has_pdf=att["contentType"] == "application/pdf")
    elif digest and md5_index is not None:
        skipped.append(f"storageHash (index skipped: {md5_index['reason']})")

    given_ids = {"doi": doi, "isbn": isbn, "arxiv": arxiv, "handle": handle}
    passes = [("", given_ids)]
    if hints:
        passes.append((" (hint)", {k: v for k, v in hints.items()
                                   if v and v != given_ids.get(k)}))
    for suffix, source, label, queries, carries in (
            (sfx, src, *key) for sfx, src in passes
            for key in IDENTIFIER_KEYS):
        supplied = source.get(label)
        if not supplied:
            if not suffix:
                skipped.append(f"{label} (none supplied)")
            continue
        if label == "isbn" and item_type in ISBN_OF_A_VOLUME:
            # A chapter's ISBN is its book's: the book is not this work.
            skipped.append(f"isbn (the volume's, for a {item_type})")
            continue
        if label == "isbn" and isbn_unusable:
            skipped.append(f"isbn ({isbn_unusable})")
            continue
        sent = queries(supplied)
        if not sent:
            # Nothing to send (an ISBN with a bad check digit): not looked up.
            skipped.append(f"{label} (not a valid {label}: {supplied})")
            continue
        used = (f"{label} (from text)" if from_text else label) + suffix
        consulted.append(used)
        for lib in libs:
            for work in identifier(lib[1], lib[0], label, supplied, sent, carries):
                emit(work, used, lib)

    for url in dict.fromkeys(normal_url(u) for u in urls or []):
        if not url:
            continue
        if "url" not in consulted:
            consulted.append("url")
        # Without the scheme, so http and https spellings both come back;
        # `normal_url` then decides.
        for lib in libs:
            for work in identifier(lib[1], lib[0], "url", url, [url.partition("://")[2]],
                                   lambda w, v: normal_url(w["url"]) == v):
                emit(work, "url", lib)

    words = re.findall(r"[^\W_]{3,}", title or "")
    if not title:
        skipped.append("title (none supplied)")
    elif len(words) < TITLE_MIN_WORDS:
        skipped.append(f"title (fewer than {TITLE_MIN_WORDS} words to search)")
    else:
        consulted.append("title")
        # Words, not the title string: the quick search wants every word
        # somewhere, and punctuation would glue a word to its neighbour.
        for lib in libs:
            for work in search(lib[1], lib[0], " ".join(words), limit=CANDIDATES):
                emit(work, "title", lib)

    if digest is None:
        skipped.append("storageHash (no file on disk)")
    elif md5_index is not None:
        pass  # consulted, or skipped with its reason, above
    elif not found:
        skipped.append("storageHash (no work found to compare with)")
    else:
        consulted.append("storageHash")
    for key, hit in found.items():
        if hit.get("standalone"):
            continue
        if staging_lookups and indexed and hit["why"] == ["title"]:
            # The full index already checked the digest. The staging
            # verdict uses attachment evidence only for a match.
            continue
        lib_id, z = owner[key]
        evidence, same = evidence_for(z, lib_id, key, digest)
        hit.update(evidence)
        if same and "storageHash" not in hit["why"]:
            hit.update(why=["storageHash"] + hit["why"], attachment=same)
    matches = [h for h in found.values() if h["why"] != ["title"]]
    candidates = [h for h in found.values() if h["why"] == ["title"]]
    matches.sort(key=lambda m: "storageHash" not in m["why"])
    verdict = (classify_matches(matches, candidates) if consulted
               else "unchecked")
    return {"matches": matches, "candidates": candidates, "verdict": verdict,
            "consulted": consulted, "skipped": skipped,
            "source": staging_lookups.source if staging_lookups else LIBRARY_SOURCE}


class BadQuery(ValueError):
    """find-work's input cannot say which works to look up."""


def metadata_items(text: str) -> list[Any]:
    """The rows of a --metadata input: extract-metadata's `{"items": [...]}`,
    a fetch receipt (one JSON object, or the lines of `.receipts.jsonl`), or
    probe-url's list of records. ValueError/KeyError/TypeError when it is
    none of them."""
    try:
        data = json.loads(text)
    except ValueError:
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(data, dict):
        data = data["items"] if "items" in data else (
            [data] if "md5" in data else data["items"])
    return data


def work_queries(args: argparse.Namespace) -> list[dict[str, Any]]:
    """The works to look up: each item of extract-metadata's output or each
    fetch receipt (--metadata, a file or - for stdin), else one work from
    the flags. A
    flag overrides the extracted value, so a refined title replaces the
    pdfinfo one; that needs a metadata file of one work, since flags
    applied to several would describe them all as one. An extraction row
    with an error stays in the results, as an error."""
    flags = {"title": args.title, "doi": args.doi, "isbn": args.isbn,
             "arxiv": args.arxiv, "handle": args.handle, "pdf": args.pdf,
             "type": getattr(args, "type", None),
             "url": getattr(args, "url", None)}
    if not args.metadata:
        return [flags]
    try:
        text = (sys.stdin.read() if args.metadata == "-"
                else Path(args.metadata).read_text(encoding="utf-8"))
        items = metadata_items(text)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise BadQuery(f"--metadata {args.metadata}: not extract-metadata "
                       f"output ({type(exc).__name__}: {exc})") from exc
    if not isinstance(items, list) or not items:
        raise BadQuery(f"--metadata {args.metadata}: no work to look up")
    overrides = sorted(k for k, v in flags.items() if v)
    if overrides and len(items) > 1:
        raise BadQuery(f"--{', --'.join(overrides)} would describe all "
                       f"{len(items)} works of --metadata as one; give a "
                       f"metadata file of one work, or no flag")
    works = []
    for item in items:
        if not isinstance(item, dict):
            raise BadQuery(f"--metadata {args.metadata}: an item is not an "
                           f"object")
        if item.get("error"):
            works.append({"error": item["error"],
                          "pdf": item.get("pdf") or item.get("path")})
            continue
        ids = item.get("identifiers") or {}
        pdfinfo_fields = item.get("pdfinfo") or {}
        if not (isinstance(ids, dict) and isinstance(pdfinfo_fields, dict)):
            raise BadQuery(f"--metadata {args.metadata}: identifiers and "
                           f"pdfinfo must be objects")
        work = {"title": pdfinfo_fields.get("Title"), "pdf": item.get("pdf"),
                "type": None,
                **{k: ids.get(k) for k in ("doi", "isbn", "arxiv", "handle")}}
        if "md5" in item:
            # A fetch receipt: its path, title and URLs; the scraped
            # identifiers are as extract-metadata's, looked up unlabelled.
            given, scraped, urls = receipt_keys(item)
            meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
            work.update(title=item.get("title") or meta.get("title"),
                        pdf=item.get("path"), urls=urls,
                        **{k: (given | scraped).get(k) for k in RECEIPT_IDS})
        work.update({k: v for k, v in flags.items() if v})
        works.append(work)
    return works


def cmd_find_work(args: argparse.Namespace) -> int:
    """Is this work already in the library? Local API only."""
    try:
        works = work_queries(args)
    except BadQuery as exc:
        print(f"find-work: {exc}", file=sys.stderr)
        emit_json({"error": str(exc), "verdict": "unchecked"})
        return 1
    if all("error" in work for work in works):
        # Nothing to look up: Zotero is neither asked nor launched.
        emit_json({"results": [{"query": {"pdf": w["pdf"]}, "error": w["error"],
                                "verdict": "unchecked"} for w in works]})
        return 1

    def look_up(libs: list[tuple[str, zotero.Zotero]],
                work: dict[str, Any]) -> dict[str, Any]:
        if "error" in work:
            return {"query": {"pdf": work["pdf"]}, "error": work["error"],
                    "verdict": "unchecked"}
        return {"query": {k: v for k, v in work.items() if v},
                **find_work(libs, doi=work["doi"], isbn=work["isbn"],
                            arxiv=work["arxiv"], handle=work["handle"],
                            title=work["title"], item_type=work["type"],
                            pdf_path=Path(work["pdf"]) if work["pdf"] else None,
                            urls=[u for u in [work.get("url"),
                                              *work.get("urls", [])] if u])}

    def look() -> list[dict[str, Any]]:
        libs = libraries(args.library)
        return [look_up(libs, work) for work in works]

    results, rc = with_zotero("find-work", look)
    if rc is not None:
        return rc
    emit_json({"zotero": zotero_url(), "source": LIBRARY_SOURCE,
               "library": args.library, "results": results})
    return int(any("error" in r for r in results))


def write_report_file(output: Path, body: str) -> None:
    """Write a report readable by its owner only."""
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(body)


def cmd_report_duplicates(args: argparse.Namespace) -> int:
    """Report existing-library duplicate-file candidates, as JSON, without
    Zotero writes."""
    def read() -> dict[str, Any]:
        z = local_library()
        attachments = list_attachments(z, USER_LIBRARY)
        owners: dict[str, set[str]] = {}
        for att in attachments:
            if att["md5"] and att["parent"]:
                owners.setdefault(att["md5"], set()).add(att["parent"])
        shared = {p for parents in owners.values() if len(parents) > 1
                  for p in parents}
        return duplicate_hash_report(attachments,
                                     works_by_key(z, USER_LIBRARY, shared))

    found, rc = with_zotero("report-duplicates", read)
    if rc is not None:
        return rc
    report = {**found, "zotero": zotero_url(), "source": LIBRARY_SOURCE}
    if not report["hashed_attachments_scanned"]:
        raise SystemExit("report-duplicates: no stored attachment could be "
                         "compared; cannot call this an empty library")
    body = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        write_report_file(Path(args.out), body)
        print(f"report-duplicates: {report['candidate_clusters']} candidate "
              f"groups written to {args.out}")
    else:
        sys.stdout.write(body)
    return 0


STAGING_EXTENSIONS = frozenset(
    {".pdf", ".html", ".htm", ".jpg", ".jpeg", ".png", ".djvu", ".epub"}
)


# BibTeX blocks that hold no entry.
BIB_NOT_ENTRIES = {"string", "preamble", "comment"}
BIB_ENTRY_START = re.compile(r"@\s*(\w+)\s*[{(]")


def _bib_entries(path: Path) -> list[dict[str, Any]]:
    """Entries of one BibTeX file, parsed by bibtexparser; fail closed.

    bibtexparser drops an entry it cannot parse (an unclosed brace, a field
    with no `=`) and carries on. A reconciliation sweep must not: the
    dropped entry might link the only staged file needing import, so an
    entry count short of the `@type{` openings is an error, and so is a
    value naming an undefined `@string` macro.
    """
    content = path.read_text(encoding="utf-8")
    parser = BibTexParser(common_strings=True, ignore_nonstandard_types=False)
    try:
        entries = bibtexparser.loads(content, parser).entries
    except UndefinedString as exc:
        # A KeyError: left alone it would crash the sweep before --out.
        raise ValueError(f"undefined @string macro {exc}") from exc
    declared = sum(1 for m in BIB_ENTRY_START.finditer(content)
                   if m.group(1).lower() not in BIB_NOT_ENTRIES)
    if declared != len(entries):
        raise ValueError(f"{declared - len(entries)} of {declared} BibTeX "
                         f"entries could not be parsed (unclosed or malformed)")
    return [{**{k.lower(): v for k, v in e.items()
                if k not in ("ID", "ENTRYTYPE")},
             "_key": e.get("ID", ""), "_type": e.get("ENTRYTYPE", "").lower()}
            for e in entries]


def _bib_file_values(value: str) -> list[str]:
    """Split the usual path and Better BibTeX `:path:TYPE` forms."""
    paths = []
    for part in value.split(";"):
        part = part.strip()
        if part.startswith(":"):
            part = part[1:]
        if ":" in part and part.rsplit(":", 1)[1].lower() in {
            "pdf", "html", "htm", "jpg", "jpeg", "png", "djvu", "epub"
        }:
            part = part.rsplit(":", 1)[0]
        if part:
            paths.append(part)
    return paths


def project_reconcile_config(root: Path) -> dict[str, Any]:
    config_file = root / ".zotero-reconcile.json"
    if not config_file.is_file():
        return {}
    config = json.loads(config_file.read_text())
    return config if isinstance(config, dict) else {}


def reconcile_path_list(config: dict[str, Any], key: str) -> list[str]:
    paths = config.get(key, [])
    if not isinstance(paths, list) or not all(
            isinstance(p, str) and p.strip() for p in paths):
        raise ValueError(f".zotero-reconcile.json: {key} must be a list of strings")
    return paths


def project_bib_paths(root: Path) -> list[str]:
    return reconcile_path_list(project_reconcile_config(root), "bib_paths")


def staging_excludes(config: dict[str, Any]) -> tuple[tuple[str, ...], ...]:
    patterns = [Path(p) for p in reconcile_path_list(config, "exclude")]
    if any(p.is_absolute() or not p.parts or ".." in p.parts for p in patterns):
        raise ValueError(".zotero-reconcile.json: exclude globs must be relative "
                         "to the project root and stay within it")
    return tuple(p.parts for p in patterns)


def staged_path_excluded(path: Path, exclude: tuple[tuple[str, ...], ...]) -> bool:
    """Match root-relative globs, also excluding descendants of a matching directory."""
    def matches(parts: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
        if not pattern:
            return True  # A matching prefix excludes its descendants.
        if pattern[0] == "**":
            return any(matches(parts[n:], pattern[1:]) for n in range(len(parts) + 1))
        return bool(parts and fnmatchcase(parts[0], pattern[0])
                    and matches(parts[1:], pattern[1:]))

    return any(matches(path.parts, pattern) for pattern in exclude)


def named_bib_files(root: Path, names: list[str],
                    errors: list[str]) -> set[Path]:
    """The bibliographies named by --bib or `bib_paths`, relative to the
    root; one that is missing or leaves the repository is an error."""
    found: set[Path] = set()
    for name in names:
        bib = (root / name).resolve()
        if not bib.is_relative_to(root):
            errors.append(f"BibTeX file outside repository: {name}")
        elif not bib.is_file():
            errors.append(f"BibTeX file not found: {name}")
        else:
            found.add(bib)
    return found


def _under_skipped_dir(path: Path, base: Path) -> bool:
    """True when `path` sits below a directory of `base` named `_...`."""
    return any(part.startswith("_") for part in path.relative_to(base).parts[:-1])


def link_bib_entries(root: Path, bib_files: list[Path], errors: list[str],
                     only_under: Path | None = None,
                     skip_underscore: bool = False,
                     exclude: tuple[tuple[str, ...], ...] = ()
                     ) -> tuple[list[dict[str, Any]], set[Path], set[Path]]:
    """(linked, linked_paths, staging_dirs) from the `file=` fields of
    `bib_files`. With `only_under`, entries linking elsewhere are ignored.
    Like the orphans, a linked file with an extension the helper does not read
    is left out, and with `skip_underscore` so is one below a `_...` directory."""
    linked: list[dict[str, Any]] = []
    linked_paths: set[Path] = set()
    staging_dirs: set[Path] = set()
    for bib in bib_files:
        if not bib.resolve().is_relative_to(root):
            errors.append(f"BibTeX file outside repository: {bib.relative_to(root)}")
            continue
        try:
            entries = _bib_entries(bib)
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            errors.append(f"cannot read {bib.relative_to(root)}: {exc}")
            continue
        for entry in entries:
            for raw in _bib_file_values(str(entry.get("file", ""))):
                candidate = Path(raw).expanduser()
                paths = ([candidate] if candidate.is_absolute() else
                         [root / candidate, bib.parent / candidate])
                path = next((p for p in paths if p.is_file()), paths[0])
                resolved = path.resolve()
                if only_under is not None and not resolved.is_relative_to(only_under):
                    continue
                if not resolved.is_relative_to(root):
                    errors.append(f"file path outside repository: {bib.relative_to(root)} "
                                  f"entry {entry.get('_key', '?')}")
                    continue
                relative = resolved.relative_to(root)
                if len(relative.parts) > 1:
                    staging_dirs.add(root / relative.parts[0])
                if (staged_path_excluded(relative, exclude) or
                        (path.is_relative_to(root)
                         and staged_path_excluded(path.relative_to(root), exclude))):
                    continue
                if len(relative.parts) < 2:
                    errors.append(f"cannot infer staging root from root-level "
                                  f"file: {relative}")
                if resolved.suffix.lower() not in STAGING_EXTENSIONS:
                    continue
                if skip_underscore and len(relative.parts) > 1 and _under_skipped_dir(
                        resolved, only_under or root / relative.parts[0]):
                    continue
                if not resolved.is_file():
                    errors.append(f"missing file: {resolved.relative_to(root)} "
                                  f"in {bib.relative_to(root)}")
                    continue
                if resolved in linked_paths:
                    errors.append(f"multiple BibTeX entries reference "
                                  f"{resolved.relative_to(root)}")
                    continue
                linked.append({"path": resolved, "bib": bib,
                               "key": entry.get("_key", ""), "entry": entry})
                linked_paths.add(resolved)
    return linked, linked_paths, staging_dirs


def reconcile_bib_files(root: Path, bib_names: list[str] | None,
                        errors: list[str]) -> list[Path]:
    """The bibliographies a sweep of `root` (resolved) reads: the named ones
    (--bib, `bib_paths`), then those at the root or one directory below."""
    by_target: dict[Path, Path] = {}
    for bib in (sorted(named_bib_files(root, bib_names or [], errors))
                + sorted(root.glob("*.bib")) + sorted(root.glob("*/*.bib"))):
        by_target.setdefault(bib.resolve(), bib)  # a symlink read once
    return sorted(by_target.values())


def discover_reconcile_files(root: Path, bib_names: list[str] | None = None,
                             skip_underscore: bool = False,
                             exclude: tuple[tuple[str, ...], ...] = ()
                             ) -> dict[str, Any]:
    """Find BibTeX-linked staging files and orphans without touching Zotero.

    A BibTeX file may sit at the repository root or one directory below it,
    or be named (`bib_names`: --bib, `bib_paths`) wherever it sits in the
    repository. Only paths within the repository are scanned. If BibTeX
    exists but there is nothing to scan (no `docs/`, no directory inferred
    from its `file=` links), report that uncertainty rather than an empty
    clean sweep. `docs/`, the canonical staging directory
    (`rules/zotero.md`), is always scanned when it exists, beside the
    directories the links name. Exclude globs and `skip_underscore` apply
    to it as to any other.
    """
    root = root.resolve()
    errors: list[str] = []
    bib_files = reconcile_bib_files(root, bib_names, errors)
    linked, linked_paths, staging_dirs = link_bib_entries(
        root, bib_files, errors, None, skip_underscore, exclude)
    if (root / "docs").is_dir() or not bib_files:
        staging_dirs.add(root / "docs")
    if bib_files and not staging_dirs:
        errors.append("BibTeX files found but no docs/ and no staging "
                      "directory inferred from file= links: nothing scanned")
    return {"bib_files": bib_files, "linked": linked,
            "orphans": staged_files(root, staging_dirs, linked_paths, errors,
                                    skip_underscore, exclude),
            "errors": errors, "staging_dirs": sorted(staging_dirs)}


def discover_directory(root: Path, directory: Path,
                       bib_names: list[str] | None = None,
                       skip_underscore: bool = False,
                       exclude: tuple[tuple[str, ...], ...] = ()
                       ) -> dict[str, Any]:
    """The --dir mode: every staging file under `directory`. Named
    bibliographies (--bib, `bib_paths`) describe the files they link there;
    without any, no BibTeX is read."""
    root, directory = root.resolve(), (root / directory).resolve()
    errors: list[str] = []
    bib_files = sorted(named_bib_files(root, bib_names or [], errors))
    if not directory.is_relative_to(root):
        errors.append(f"staging directory outside repository: {directory}")
        dirs: set[Path] = set()
    elif not directory.is_dir():
        errors.append(f"not a directory: {directory}")
        dirs = set()
    else:
        dirs = {directory}
    linked, linked_paths, _ = (link_bib_entries(root, bib_files, errors, directory,
                                     skip_underscore, exclude)
                               if dirs else ([], set(), set()))
    return {"bib_files": bib_files, "linked": linked,
            "orphans": staged_files(root, dirs, linked_paths, errors,
                                    skip_underscore, exclude),
            "errors": errors, "staging_dirs": sorted(dirs)}


def staged_files(root: Path, staging_dirs: set[Path], linked_paths: set[Path],
                 errors: list[str], skip_underscore: bool = False,
                 exclude: tuple[tuple[str, ...], ...] = ()) -> list[Path]:
    """Staging files under `staging_dirs` no BibTeX entry links; a file or
    directory reaching outside `root` is an error, not a row. With
    `skip_underscore`, a file below a directory named `_...` (say
    `_superseded/`) is not staged."""
    orphans: list[Path] = []
    for directory in sorted(staging_dirs):
        if not directory.is_dir():
            continue
        if not directory.resolve().is_relative_to(root):
            errors.append(f"staging directory outside repository: {directory}")
            continue
        for path in sorted(directory.rglob("*")):
            if staged_path_excluded(path.relative_to(root), exclude):
                continue
            if path.is_symlink() and (path.is_dir() or not path.is_file()):
                errors.append(f"cannot scan symlinked staging directory: {path}")
                continue
            if not path.is_file() or path.suffix.lower() not in STAGING_EXTENSIONS:
                continue
            if skip_underscore and _under_skipped_dir(path, directory):
                continue
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                errors.append(f"staged file outside repository: {path}")
            elif (resolved not in linked_paths
                  and not staged_path_excluded(resolved.relative_to(root), exclude)):
                orphans.append(resolved)
    return sorted(set(orphans))


def _filename_title(path: Path) -> str:
    """The words a staging filename like 'Afriat1967-MethodOfLimits.pdf'
    gives to search by: its surnames and its slug, camelCase split."""
    stem = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", path.stem)
    stem = re.sub(r"[-_]+", " ", stem)
    stem = re.sub(r"(?:1[6-9]|20)\d\d\b", " ", stem)
    return " ".join(stem.split())


def _pdf_info(pdf: Path) -> dict[str, str]:
    """The container's recorded Title and Author, a junk title dropped.

    pdfinfo reads container metadata, pdftotext reads the text layer; they are
    independent. Gating the first on the second throws the Title away on every
    scanned or OCR-less file — routine material in a staging folder, and
    precisely the case where the text layer has nothing else to offer.
    """
    try:
        info = pdfinfo(pdf)
    except Exception:
        return {"Title": "", "Author": ""}
    title = info.get("Title", "") or ""
    return {"Title": "" if title.lower().endswith(".pdf") else title,
            "Author": info.get("Author", "") or ""}


def _staging_verdict(res: dict[str, Any], filename_only: bool,
                     hash_skipped: bool = False) -> str:
    """Classify lookup evidence for a staged file. With the hash index
    skipped, a would-be `absent` is `unchecked`: a stored copy under a work
    no other key finds went unseen. A miss on a hint alone (`filename_only`)
    stays `unidentified`, listing or not: it was never a would-be `absent`,
    and the report's own verdict already says the listing was skipped."""
    top = res["matches"][0] if res["matches"] else None
    if res["verdict"] == "unchecked":
        verdict = "unidentified"
    elif top and "storageHash" in top["why"]:
        verdict = "identical"
    elif top:
        verdict = ("work_present_with_file" if top.get("has_file")
                   else "work_present_no_file")
    elif res["candidates"]:
        verdict = "candidates"
    elif filename_only:
        verdict = "unidentified"
    else:
        verdict = "unchecked" if hash_skipped else "absent"
    return verdict


# The identifier keys a curated source gives; a key read from the page text
# carries " (from text)" and is not among them.
# The keys whose hit licenses a library write and whose miss licenses
# `absent`: exact identifiers. A URL is positive-only (ticket 1503): a hit on
# an item's url field matches and is reported, a miss says nothing, since that
# field holds a landing page, a PDF link or a DOI resolver at the
# cataloguer's whim; a page URL is also too weak an identity to write on.
# A hint (a name-only receipt's identifier, or any receipt identifier beside
# a .bib one) is labelled "doi (hint)" and is in neither role.
GIVEN_KEYS = ("doi", "isbn", "arxiv", "handle")
EXHAUSTIVE_KEYS = GIVEN_KEYS


def licenses_attach(why: list[str] | None) -> bool:
    """Whether a lookup's labels license storing the file under the work:
    only a given identifier does (skills/zotero/references/backfill.md
    § What licenses an attach). check-staging decides by it, for the caution
    on a suggested edit and for its sweep; suggest-attachments is handed the
    parent, so it compares the file with it instead (attach_licence)."""
    return any(label in GIVEN_KEYS for label in why or [])


def text_identifiers(path: Path) -> tuple[dict[str, str | None], str | None]:
    """Identifiers printed in a PDF's first and last pages
    (find_identifier); ({}, why) when the file cannot be read."""
    try:
        return extract_one(path)["identifiers"], None
    except Exception as exc:
        return {}, f"text identifiers (unreadable: {type(exc).__name__})"


def file_claims(path: Path, bib_entry: dict[str, Any] | None
                ) -> dict[str, Any]:
    """What a file's curated sources say it is: `given` identifiers (its
    .bib entry's; else those of a receipt found by md5), `hints`, the
    receipt's `scraped` identifiers and `urls`; `receipt_given` is the part
    of `given` the receipt supplied.

    The fetcher's receipt, found by the file's md5 or name, says what it was
    fetched by. Its identifiers count as given only when found by md5 and the
    .bib entry gives none: the .bib is the curated identity, and a name-only
    receipt may be stale. Otherwise they are hints, looked up and reported
    but never licensing `absent` or a write."""
    ids = bib_identifiers(bib_entry or {})
    receipt, exact = find_receipt(path)
    r_given, r_scraped, r_urls = receipt_keys(receipt)
    hints: dict[str, str | None] = {}
    if exact and not any(ids.values()):
        ids = {k: ids[k] or r_given.get(k) for k in ids}
    else:
        hints = dict(r_given)
        r_given = {}
    return {"given": ids, "hints": hints, "receipt_given": r_given,
            "scraped": r_scraped, "urls": r_urls}


def audit_one(path: Path, libs: list[tuple[str, zotero.Zotero]],
              bib_entry: dict[str, Any] | None = None,
              md5_index: dict[str, Any] | None = None,
              staging_lookups: StagingLookups | None = None) -> dict[str, Any]:
    """Look one staged file up in the libraries: by its md5 (with
    `md5_index`), by the identifiers its .bib entry gives or, failing
    those, its own pages print, then by title."""
    bib_entry = bib_entry or {}
    info = (_pdf_info(path) if path.suffix.lower() == ".pdf"
            else {"Title": "", "Author": ""})
    title = str(bib_entry.get("title") or info["Title"])
    filename_title = False
    if len(re.findall(r"[^\W_]{3,}", title)) < TITLE_MIN_WORDS:
        # The filename carries the author's own naming intent.
        title = _filename_title(path)
        filename_title = True
    bib_type = str(bib_entry.get("_type", "")).lower()
    item_type = BIB_TO_ZOTERO_TYPE.get(bib_type)
    claims = file_claims(path, bib_entry)
    ids, hints = claims["given"], claims["hints"]
    r_given, r_scraped, r_urls = (claims["receipt_given"], claims["scraped"],
                                  claims["urls"])
    # A fetched ISBN names the whole volume being sought, not a part.
    whole_volume = bool(r_given.get("isbn")) and not bib_entry
    from_text = False
    text_skip = None

    def look(searched: str) -> dict[str, Any]:
        res = find_work(libs, title=searched, **ids,
                        item_type=item_type, pdf_path=path, urls=r_urls,
                        hints=hints,
                        # Fail closed: an unplaced type may be a part whose
                        # ISBN is its volume's.
                        isbn_unusable=None if item_type or (
                            whole_volume and ids["isbn"] == r_given["isbn"])
                        else f"unmapped .bib type @{bib_type}: part or "
                        "volume unknown",
                        md5_index=md5_index, from_text=from_text,
                        staging_lookups=staging_lookups)
        if text_skip:
            res["skipped"].append(text_skip)
        return res

    res = look(title)
    if (not any(ids.values()) and not res["matches"]
            and (path.suffix.lower() == ".pdf" or r_scraped)):
        # Only when no curated key exists and no stored copy or URL
        # answered: a DOI on the page may be a cited work's. Its lookups are
        # labelled "(from text)". The fetcher's own scrape stands in for
        # reading the file (an HTML snapshot has no PDF text).
        scraped, text_skip = ((r_scraped, None) if r_scraped
                              else text_identifiers(path))
        if any(scraped.values()):
            ids, from_text = scraped, True
            res = look(title)
        elif text_skip:
            res["skipped"].append(text_skip)
    if not (res["matches"] or res["candidates"]):
        # A junk or garbled embedded /Title (publisher tool strings) matches
        # no item and so never reaches the hash comparison; the filename
        # carries the author's own naming intent (issue #1654).
        fallback = _filename_title(path)
        if (fallback != title and not bib_entry.get("title")
                and len(re.findall(r"[^\W_]{3,}", fallback))
                >= TITLE_MIN_WORDS):
            # Failed container metadata plus a filename guess does not
            # establish absence either. Preserve the retry's uncertainty.
            res = look(fallback)
            filename_title = True
    top = res["matches"][0] if res["matches"] else None
    # Six answers, not four. Collapsing title candidates into "absent" is
    # the expensive mistake in both directions: called present, a document
    # is skipped and its full text never lands; called absent, a duplicate
    # item is minted. Candidates are a document to look at. And a file with
    # no key to look it up by is "unidentified", never "absent": an
    # all-clear indistinguishable from "could not look" is no check.
    # An identifier read from the page text is not a curated key: alone, it
    # cannot establish absence. Nor is a title taken from the file itself,
    # container or filename: it is a search hint. Only a .bib title, when it
    # was the one searched, is given.
    title_given = bool(bib_entry.get("title")) and not filename_title
    filename_only = not title_given and not any(
        key in res["consulted"] for key in EXHAUSTIVE_KEYS)
    verdict = _staging_verdict(
        res, filename_only,
        hash_skipped=md5_index is not None and md5_index["status"] != "built")
    row = {"file": path.name, "verdict": verdict,
           "zotero_key": top.get("key") if top else None,
           "zotero_title": top.get("title") if top else None,
           "why": top.get("why") if top else None,
           "consulted": res["consulted"], "skipped": res["skipped"]}
    if top and top.get("standalone"):
        # Stored, but under no work: its attachment key, not a work's.
        row["standalone"] = True
    if verdict == "candidates":
        row["candidates"] = [{"key": c["key"], "title": c["title"],
                              "date": c["date"], "creators": c["creators"]}
                             for c in res["candidates"]]
    # A tie (ticket 0570): the verdict stays what the first match supports
    # ("identical" is still true: the file IS stored), but every other
    # matching parent is named, so `suggest-attachments --parent` is not
    # aimed at an arbitrary one.
    if len(res["matches"]) > 1:
        row["also_matches"] = [
            {"key": m["key"], "title": m.get("title"), "why": m["why"]}
            for m in res["matches"][1:]]
    if (isinstance(staging_lookups, SQLiteStagingLookups) and verdict != "identical"
            and "storageHash" in res["consulted"]
            and staging_lookups.could_match_unhashed(path, res)):
        row["snapshot_unverified"] = "attachments_without_hash"
    return row


def count_verdicts(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Verdict counts, plus the ties a human reader must see."""
    summary: dict[str, int] = {}
    for row in rows:
        summary[row["verdict"]] = summary.get(row["verdict"], 0) + 1
    # A tie must reach the summary a human reads, not only the rows behind
    # --out — a tied file counted as plain "identical"/"nothing" is the
    # silent clean answer this report exists to avoid (ticket 0570).
    tied = sum(1 for row in rows if row.get("also_matches"))
    if tied:
        summary["tied_parents"] = tied
    return summary


TIED_ACTION = ("several records match (also_matches); pick one before "
               "attaching by hand")


RECONCILE_ACTIONS = {
    "identical": "nothing",
    "work_present_with_file": "nothing; report the second copy",
    "work_present_no_file": "suggest-attachments: see suggested_edits, or "
                            "--apply --edit (never create-items)",
    "candidates": "judge the title candidates; neither create nor skip",
    "unidentified": "no reliable identification: give it a .bib entry, or name "
                    "it Author1999-title",
    "absent": "create-items, or --apply with the project opt-in",
    "error": "inspect unreadable file",
    "unchecked": "resolve discovery or check error; with the hash index "
                 "skipped, rerun once Zotero lists the attachments in time",
    "tied_parents": TIED_ACTION,
    "deferred": "give it a .bib entry with title, author and year, or "
                "create-items",
    "created": "created in Zotero through its local API",
    "attached": "stored under the existing item (--edit)",
    "failed_write": "inspect the outcome in Zotero before retrying",
    "apply_failed": "inspect error; no clean sweep",
}


def reconcile_apply_config(root: Path, account: str | None, *,
                           check_account: bool = True) -> dict[str, Any]:
    """Read the explicit project opt-in; its user_id must be the local account.

    `check_account=False` checks the file alone, before Zotero is contacted.
    """
    config = json.loads((root / ".zotero-reconcile.json").read_text())
    if not isinstance(config, dict) or config.get("apply") is not True:
        raise ValueError("apply must be true")
    if not check_account:
        return config
    if account is None:
        raise ValueError("the local Zotero is signed in to no account; "
                         "cannot check the configured user_id")
    if str(config.get("user_id")) != str(account):
        raise ValueError("configured user_id differs from the account the "
                         f"local Zotero is signed in as ({account})")
    return config


def reconcile_report(root: Path, found: dict[str, Any], rows: list[dict[str, Any]],
                     errors: list[str], verdict: str | None = None
                     ) -> dict[str, Any]:
    """The one report shape every check-staging exit writes, early or not."""
    summary = count_verdicts(rows)
    if errors:
        summary["unchecked"] = summary.get("unchecked", 0) + len(errors)
    return {"verdict": verdict or ("unchecked" if errors else "checked"),
            "root": str(root),
            "bib_files": [str(p.relative_to(root)) for p in found["bib_files"]],
            "staging_dirs": [str(p.relative_to(root))
                             for p in found["staging_dirs"] if p.is_dir()],
            "files": len(rows), "summary": summary,
            "actions": {k: RECONCILE_ACTIONS[k] for k in summary},
            "suggested_edits": [
                {"itemKey": row.get("zotero_key"), "field": "attachment",
                 "old": "", "new": row.get("path", row.get("file")),
                 **({} if licenses_attach(row.get("why"))
                    else {"caution": TEXT_KEY_ONLY})}
                for row in rows if row["verdict"] == "work_present_no_file"],
            "rows": rows, "errors": errors}


def mark_apply_failed(report: dict[str, Any], exc: BaseException) -> None:
    report["apply_error"] = str(exc)
    report["apply_status"] = "failed"
    report["summary"]["apply_failed"] = 1
    report["actions"]["apply_failed"] = RECONCILE_ACTIONS["apply_failed"]


SQLITE_STAGING_SCHEMA = {
    "version": ("schema", "version"),
    "libraries": ("libraryID", "type"),
    "groups": ("libraryID", "groupID"),
    "deletedItems": ("itemID",),
    "items": ("itemID", "itemTypeID", "libraryID", "key", "dateModified"),
    "itemTypes": ("itemTypeID", "typeName"),
    "itemData": ("itemID", "fieldID", "valueID"),
    "fields": ("fieldID", "fieldName"),
    "itemDataValues": ("valueID", "value"),
    "itemCreators": ("itemID", "creatorID", "orderIndex"),
    "creators": ("creatorID", "firstName", "lastName"),
    "itemAttachments": ("itemID", "parentItemID", "linkMode", "contentType", "storageHash", "path"),
    "fulltextItems": ("itemID",),
}
SQLITE_WORD_SCHEMA = {"fulltextWords": ("wordID", "word"),
                      "fulltextItemWords": ("wordID", "itemID")}
SQLITE_FTS_SCHEMA = {"fulltextContent": ("text",), "fulltextContentCJK": ("text",)}
# Zotero's CJK index stores overlapping bigrams of these script runs.
CJK = re.compile(r"[㐀-鿿豈-﫿𠀀-𲎯"
                 r"぀-ヿㇰ-ㇿ가-힯ᄀ-ᇿ"
                 r"㄰-㆏ꥠ-꥿ힰ-퟿]")
SQLITE_LINK_MODES = {0: "imported_file", 1: "imported_url", 2: "linked_file",
                     3: "linked_url", 4: "embedded_image"}
DATA_PREF = re.compile(
    r'^\s*user_pref\("extensions\.zotero\.(dataDir|useDataDir)",\s*'
    r'("(?:[^"\\]|\\.)*"|true|false)\s*\);', re.MULTILINE)


def zotero_data_dir() -> Path:
    """Resolve the Linux desktop profile's data directory, or ~/Zotero."""
    if override := os.environ.get("ZOTERO_DATA_DIR"):
        return Path(override).expanduser().absolute()
    home = Path.home()
    profiles = home / ".zotero" / "zotero"
    config = ConfigParser(interpolation=None)
    try:
        with (profiles / "profiles.ini").open(encoding="utf-8") as file:
            config.read_file(file)
    except FileNotFoundError:
        pass
    installed = {config[s]["Default"] for s in config
                 if s.startswith("Install") and config[s].get("Default")}
    entries = [config[s] for s in config if s.startswith("Profile")]
    defaults = [p for p in entries if p.get("Path") in installed]
    defaults = defaults or [p for p in entries if p.get("Default") == "1"]
    selected = defaults or entries
    if len(selected) > 1:
        raise OSError("ambiguous Zotero profile, set ZOTERO_DATA_DIR")
    profile = None
    if selected and (name := selected[0].get("Path")):
        profile = profiles / name if selected[0].get("IsRelative") == "1" else Path(name)
    elif not entries:
        found = [path for path in profiles.glob("*.default*") if path.is_dir()]
        if len(found) > 1:
            raise OSError("ambiguous Zotero profile, set ZOTERO_DATA_DIR")
        profile = next(iter(found), None)
    if profile is not None:
        prefs = {}
        for file in ("prefs.js", "user.js"):
            try:
                raw = (profile / file).read_text(encoding="utf-8")
            except FileNotFoundError:
                continue
            prefs.update((name, json.loads(value)) for name, value in DATA_PREF.findall(raw))
        if prefs.get("useDataDir") is not False and (custom := prefs.get("dataDir")):
            return Path(custom).expanduser().absolute()
    return home / "Zotero"


class UnsupportedZoteroSchema(ValueError):
    """The database lacks a table or column staging needs."""


def missing_sqlite_schema(conn: sqlite3.Connection, schema: dict[str, tuple[str, ...]],
                          db: str = "main") -> list[str]:
    missing = []
    for table, required in schema.items():
        columns = {row[1].casefold() for row in conn.execute(f"PRAGMA {db}.table_info({table})")}
        if not columns:
            missing.append(f"{db}.{table}")
        else:
            missing.extend(f"{db}.{table}.{column}" for column in required
                           if column.casefold() not in columns)
    return missing


def trigrams(word: str) -> set[str]:
    return {word[i:i + 3] for i in range(len(word) - 2)}


class SQLiteStagingLookups(StagingLookups):
    """Run-local exact keys and quick-search postings for the shared matcher."""

    source = SQLITE_SOURCE

    def __init__(self, conn: sqlite3.Connection, sidecar: Path | None) -> None:
        self.conn = conn
        self.sidecar = sidecar
        self.signatures: dict[Path, tuple[int, ...]] = {}
        self.libraries: list[tuple[str, Any]] = []
        self.works: dict[str, dict[str, dict[str, Any]]] = {}
        self.children: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.by_md5: dict[str, list[dict[str, Any]]] = {}
        self.by_identifier: dict[tuple[str, str, str], set[int]] = defaultdict(set)
        self.by_title: dict[str, set[int]] = defaultdict(set)
        self.words: dict[str, set[int]] = defaultdict(set)
        self.grams: dict[str, set[str]] = defaultdict(set)
        self.records: dict[int, dict[str, Any]] = {}
        self.rank: dict[int, int] = {}
        self.fulltext_parents: dict[int, int] = {}
        self.unhashed_parents: set[tuple[str, str]] = set()
        self.unhashed_sizes: set[int] = set()
        self.lookups = 0
        self.items_read = 0
        self.attachments_read = 0
        self.unhashed = 0
        self._title_hits = cache(self._title_hits)
        self._identifier_hits = cache(self._identifier_hits)
        self._word_hits = cache(self._word_hits)
        self._parent_attachments = cache(self._parent_attachments)

    def index_work(self, item: int, work: dict[str, Any], text: str) -> None:
        lib_id = work["library"]
        self.works[lib_id][work["key"]] = work
        self.rank[item] = len(self.records)
        self.records[item] = work
        held = held_identifiers(work)
        normalizers = {"doi": normal_doi, "arxiv": normal_arxiv, "handle": handle_path}
        for kind, normalize in normalizers.items():
            for value in held.get(kind, []):
                if key := normalize(value):
                    self.by_identifier[lib_id, kind, key].add(item)
        isbns = isbn13s(" ".join([work["ISBN"], *extra_lines(work["extra"], "ISBN")]))
        if work["itemType"] not in ISBN_OF_A_VOLUME:
            for key in isbns:
                self.by_identifier[lib_id, "isbn", key].add(item)
        try:
            url = normal_url(work["url"])
        except ValueError:
            url = ""  # An invalid stored URL cannot match a receipt URL.
        if url:
            self.by_identifier[lib_id, "url", url].add(item)
        self.by_title[fold(work["title"])].add(item)
        for word in set(fold(text).split()) | isbns:
            self.words[word].add(item)

    def finish_metadata_index(self) -> None:
        for title, items in self.by_title.items():
            for word in set(title.split()):
                self.words[word].update(items)
        for word in self.words:
            for gram in trigrams(word):
                self.grams[gram].add(word)

    def search(self, _z, lib_id: str, query: str, limit: int = CANDIDATES
               ) -> list[dict[str, Any]]:
        words = tuple(sorted(set(fold(query).split())))
        return self._title_hits(lib_id, words, limit)

    def identifier(self, _z, lib_id: str, kind: str, supplied: str,
                   queries: list[str], _carries) -> list[dict[str, Any]]:
        # Validation and API spellings are shared with find_work. Collapse the
        # ISBN spellings to canonical ISBN-13s for the local index.
        keys = tuple(sorted(isbn13s(supplied))) if kind == "isbn" else (queries[0],)
        if kind == "url":
            keys = (supplied,)
        return self._identifier_hits(lib_id, kind, keys)

    def _identifier_hits(self, lib_id: str, kind: str, keys: tuple[str, ...]
                         ) -> list[dict[str, Any]]:
        ids = set().union(*(self.by_identifier.get((lib_id, kind, k), ()) for k in keys))
        return [self.records[item] for item in sorted(ids, key=self.rank.__getitem__)]

    def _title_hits(self, lib_id: str, words: tuple[str, ...], limit: int
                    ) -> list[dict[str, Any]]:
        if not words:
            return []
        postings = sorted((self._word_hits(word) for word in words), key=len)
        ids = postings[0].intersection(*postings[1:])
        ranked = nsmallest(limit, (i for i in ids if self.records[i]["library"] == lib_id),
                           key=self.rank.__getitem__)
        return [self.records[item] for item in ranked]

    def _word_hits(self, word: str) -> set[int]:
        # Metadata still matches substrings, including inside words. Trigram
        # intersections narrow the vocabulary before checking the substring.
        grams = trigrams(word)
        if grams:
            buckets = sorted((self.grams.get(g, set()) for g in grams), key=len)
            vocabulary = buckets[0].intersection(*buckets[1:])
        else:
            vocabulary = self.words
        ids = set().union(*(self.words[w] for w in vocabulary if word in w))
        ids.update(self.fulltext_parents[item] for (item,) in self._fulltext_hits(word)
                   if item in self.fulltext_parents)
        return ids

    def _fulltext_hits(self, word: str):
        if self.sidecar is None:
            # Search the existing word/postings indexes with a prefix range.
            return self.conn.execute("""
                SELECT iw.itemID FROM fulltextWords w JOIN fulltextItemWords iw USING (wordID)
                JOIN fulltextItems fi USING (itemID)
                WHERE w.word >= ? AND w.word < ?
                """, (word, word + chr(0x10ffff)))
        if CJK.fullmatch(word[0]):
            if len(word) < 2 or not all(CJK.fullmatch(c) for c in word):
                return ()
            table = "fulltextContentCJK"
            match = '"' + " ".join(word[i:i + 2] for i in range(len(word) - 1)) + '"'
        elif len(word) >= 3 and not CJK.search(word):
            table = "fulltextContent"
            match = f'"{word}"*'
        else:
            return ()
        return self.conn.execute(f"SELECT rowid FROM ft.{table} WHERE {table} MATCH ?", (match,))

    def works_by_key(self, _z, lib_id: str, keys: set[str]) -> dict[str, dict[str, Any]]:
        self.lookups += 1
        works = self.works[lib_id]
        return {key: works[key] for key in keys if key in works}

    def could_match_unhashed(self, path: Path, result: dict[str, Any]) -> bool:
        if any((hit["library"], hit["key"]) in self.unhashed_parents
               for group in ("matches", "candidates") for hit in result[group]):
            return True
        if not self.unhashed_sizes:
            return False
        return path.stat().st_size in self.unhashed_sizes

    def _parent_attachments(self, lib_id: str, key: str) -> list[dict[str, Any]]:
        self.lookups += 1
        return self.children.get((lib_id, key), [])

    def file_evidence(self, _z, lib_id: str, key: str, digest: str | None
                      ) -> tuple[dict[str, bool], dict[str, Any] | None]:
        return _attachment_evidence(self._parent_attachments(lib_id, key), digest)


def sqlite_attachment(db: Path, lib_id: str, row: sqlite3.Row,
                      data: dict[str, Any]) -> dict[str, Any]:
    raw = row["path"] or ""
    link = SQLITE_LINK_MODES.get(row["linkMode"], "")
    stored = link.startswith("imported")
    filename = Path(raw.removeprefix("storage:")).name
    path = None
    if stored and raw.startswith("storage:") and filename:
        path = str(db.parent / "storage" / row["key"] / filename)
    elif link == "linked_file" and Path(raw).is_absolute():
        path = raw
    digest = row["storageHash"] if stored else None
    return {"key": row["key"], "parent": row["parentKey"],
            "title": data.get("title", ""), "filename": filename,
            "md5": digest.lower() if digest else None,
            "size": None, "path": path, "contentType": row["contentType"] or "",
            "linkMode": link, "library": lib_id}


def read_sqlite_staging(db: Path, library: str, info: dict[str, Any],
                        stack: contextlib.ExitStack) -> SQLiteStagingLookups:
    """Read metadata in bulk and keep the immutable full-text indexes open."""
    conn = stack.enter_context(contextlib.closing(
        sqlite3.connect(db.as_uri() + "?immutable=1", uri=True)))
    conn.row_factory = sqlite3.Row
    conn.execute("BEGIN")
    missing = missing_sqlite_schema(conn, SQLITE_STAGING_SCHEMA)
    if not any(name.startswith("main.version") for name in missing):
        version = conn.execute("SELECT version FROM version WHERE schema = 'userdata'").fetchone()
        info["userdata_version"] = version[0] if version else None
    words_missing = missing_sqlite_schema(conn, SQLITE_WORD_SCHEMA)
    sidecar = None
    if words_missing:
        # Zotero 10 dropped both word tables in migration 127 and stores its
        # replacement FTS5 index in the adjacent fulltext.sqlite.
        ft = db.with_name("fulltext.sqlite")
        if set(words_missing) == {f"main.{table}" for table in SQLITE_WORD_SCHEMA} and ft.is_file():
            sidecar = ft
            info["fulltext_wal"] = sqlite_wal_status(ft)
            ft_signature = sqlite_file_signature(ft)
            conn.execute("ATTACH DATABASE ? AS ft", (ft.as_uri() + "?immutable=1",))
            missing.extend(missing_sqlite_schema(conn, SQLITE_FTS_SCHEMA, "ft"))
        else:
            missing.extend(words_missing)
    if missing:
        raise UnsupportedZoteroSchema("missing " + ", ".join(missing))
    snapshot = SQLiteStagingLookups(conn, sidecar)
    if sidecar is not None:
        snapshot.signatures[sidecar] = ft_signature
    scope = {}
    for row in conn.execute("""
        SELECT l.libraryID, l.type, g.groupID
        FROM libraries l LEFT JOIN groups g USING (libraryID)
        WHERE l.type = 'user' OR g.groupID IS NOT NULL
        ORDER BY l.type = 'user' DESC, g.groupID
        """):
        lib_id = USER_LIBRARY if row["type"] == "user" else str(row["groupID"])
        if library in (lib_id, ALL_LIBRARIES):
            scope[row["libraryID"]] = lib_id
    if not scope:
        raise UnsupportedZoteroSchema(f"library {library} missing from the database")
    snapshot.libraries = [(lib, None) for lib in scope.values()]
    snapshot.works = {lib: {} for lib in scope.values()}
    scoped = f"i.libraryID IN ({','.join('?' for _ in scope)})"
    active = f"{scoped} AND NOT EXISTS (SELECT 1 FROM deletedItems d WHERE d.itemID=i.itemID)"
    fields: dict[int, dict[str, Any]] = {}
    for item, name, value in conn.execute(f"""
        SELECT i.itemID, f.fieldName, v.value
        FROM items i JOIN itemData d USING (itemID) JOIN fields f USING (fieldID)
        JOIN itemDataValues v USING (valueID) WHERE {active}
        """, tuple(scope)):
        fields.setdefault(item, {})[name] = str(value or "")
    creators: dict[int, list[dict[str, str]]] = {}
    for item, first, last in conn.execute(f"""
        SELECT i.itemID, c.firstName, c.lastName
        FROM items i JOIN itemCreators ic USING (itemID) JOIN creators c USING (creatorID)
        WHERE {active} ORDER BY i.itemID, ic.orderIndex
        """, tuple(scope)):
        creators.setdefault(item, []).append({"firstName": first or "", "lastName": last or ""})
    items = conn.execute(f"""
        SELECT i.itemID, i.libraryID, i.key, t.typeName, p.key AS parentKey,
               a.parentItemID, a.linkMode, a.contentType, a.storageHash, a.path
        FROM items i JOIN itemTypes t USING (itemTypeID)
        LEFT JOIN itemAttachments a USING (itemID)
        LEFT JOIN items p ON p.itemID = a.parentItemID
        WHERE {active} ORDER BY i.dateModified DESC, i.itemID
        """, tuple(scope)).fetchall()
    indexed_at = time.monotonic()
    parents: dict[int, int] = {}
    unhashed: list[tuple[int, dict[str, Any]]] = []
    snapshot.items_read = len(items)
    for row in items:
        item, lib_id = row["itemID"], scope[row["libraryID"]]
        data = fields.get(item, {})
        if row["typeName"] == "attachment":
            snapshot.attachments_read += 1
            att = sqlite_attachment(db, lib_id, row, data)
            if row["parentItemID"] is not None:
                parents[item] = row["parentItemID"]
            if digest := att["md5"]:
                snapshot.by_md5.setdefault(digest, []).append(att)
            elif att["linkMode"].startswith("imported"):
                unhashed.append((item, att))
            if att["parent"]:
                snapshot.children.setdefault((lib_id, att["parent"]), []).append(att)
        elif row["typeName"] not in NOT_WORKS:
            if date := data.get("date"):
                # Zotero stores a sortable YYYY-MM-DD prefix and the display value.
                data["date"] = re.sub(r"^\d{4}-\d{2}-\d{2} ", "", date)
            names = creators.get(item, [])
            work = work_record({"key": row["key"], "data": {
                **data, "itemType": row["typeName"], "creators": names}}, lib_id)
            text = " ".join([*(v for k, v in data.items() if k != "title"),
                             *(n for c in names for n in c.values())])
            snapshot.index_work(item, work, text)
    snapshot.fulltext_parents = {item: item for item in snapshot.records}
    snapshot.fulltext_parents.update((child, parent) for child, parent in parents.items()
                                     if parent in snapshot.records)
    snapshot.unhashed = len(unhashed)
    for item, att in unhashed:
        if not att["path"] or (att["parent"] and item not in snapshot.fulltext_parents):
            continue
        try:
            attrs = Path(att["path"]).stat()
        except OSError:
            continue
        if stat.S_ISREG(attrs.st_mode):
            att["size"] = attrs.st_size
            snapshot.unhashed_sizes.add(attrs.st_size)
            if att["parent"]:
                snapshot.unhashed_parents.add((att["library"], att["parent"]))
    snapshot.finish_metadata_index()
    info["index_build_seconds"] = round(time.monotonic() - indexed_at, 3)
    return snapshot


def sqlite_wal_status(db: Path) -> dict[str, Any]:
    try:
        size = db.with_name(db.name + "-wal").stat().st_size
    except FileNotFoundError:
        return {"state": "missing", "bytes": 0}
    except OSError:
        return {"state": "unreadable", "bytes": None}
    return {"state": "nonempty" if size else "empty", "bytes": size}


def sqlite_file_signature(db: Path) -> tuple[int, ...]:
    attrs = db.stat()
    if not stat.S_ISREG(attrs.st_mode):
        raise OSError(f"not a regular Zotero database: {db}")
    return (attrs.st_dev, attrs.st_ino, attrs.st_size, attrs.st_mtime_ns, attrs.st_ctime_ns)


def update_wal_status(db: Path, info: dict[str, Any], key: str) -> None:
    wal = sqlite_wal_status(db)
    if wal["state"] == "nonempty" or info[key]["state"] in ("missing", "empty"):
        info[key] = wal


def verify_sqlite_snapshot(snapshot: SQLiteStagingLookups, info: dict[str, Any]) -> None:
    for db, before in snapshot.signatures.items():
        try:
            after = sqlite_file_signature(db)
        except OSError as exc:
            raise sqlite3.OperationalError(str(exc)) from exc
        if before != after:
            raise sqlite3.OperationalError(f"{db.name} changed during the immutable read")
        update_wal_status(db, info, "fulltext_wal" if db == snapshot.sidecar else "wal")


def warn_staging_fallback(info: dict[str, Any]) -> None:
    info["fallback_source"] = LIBRARY_SOURCE
    details = info.get("note") or "; ".join(info["read_errors"])
    reason = info["fallback_reason"]
    suffix = f" - {details}" if details else ""
    print(f"Zotero staging switched to the local API ({reason}){suffix}", file=sys.stderr)


def load_staging_snapshot(library: str, info: dict[str, Any],
                          stack: contextlib.ExitStack) -> SQLiteStagingLookups | None:
    """Try SQLite, retry a failed read once, then let the live API take over."""
    started = time.monotonic()
    try:
        if os.environ.get("ZOTERO_CONNECTOR_URL") and not os.environ.get("ZOTERO_DATA_DIR"):
            # A different endpoint can point at a different desktop profile.
            info["fallback_reason"] = "custom_api_endpoint"
            return None
        db = zotero_data_dir() / "zotero.sqlite"
        info["wal"] = sqlite_wal_status(db)
        for _ in range(2):
            before = sqlite_file_signature(db)
            info["attempts"] += 1
            try:
                with contextlib.ExitStack() as attempt:
                    snapshot = read_sqlite_staging(db, library, info, attempt)
                    snapshot.signatures[db] = before
                    verify_sqlite_snapshot(snapshot, info)
                    info.update(items=snapshot.items_read, attachments=snapshot.attachments_read)
                    stack.enter_context(attempt.pop_all())
                    return snapshot
            except sqlite3.DatabaseError as exc:
                info["read_errors"].append(str(exc))
            finally:
                update_wal_status(db, info, "wal")
        info["fallback_reason"] = "database_error"
    except UnsupportedZoteroSchema as exc:
        info.update(fallback_reason="unsupported_schema", note=str(exc))
    except FileNotFoundError as exc:
        info.update(fallback_reason="missing_database", note=str(exc))
    except (OSError, ValueError, ConfigError, RuntimeError) as exc:
        info.update(fallback_reason="unreadable_database", note=str(exc))
    finally:
        info["seconds"] = round(time.monotonic() - started, 3)
    return None


class StagingMetrics:
    def __init__(self) -> None:
        self.started = time.monotonic()
        self.sqlite: dict[str, Any] | None = None
        self.requests = dict.fromkeys(
            ("md5_index", "works_by_key", "quick_search", "title_search", "children", "other"), 0)

    def count_request(self, request: httpx2.Request) -> None:
        url = request.url
        kind = "other"
        if request.method == "GET":
            if url.path.endswith("/children"):
                kind = "children"
            elif "itemKey" in url.params:
                kind = "works_by_key"
            elif "q" in url.params:
                kind = ("title_search" if url.params.get("limit") == str(CANDIDATES)
                        else "quick_search")
            elif url.params.get("itemType") == "attachment":
                kind = "md5_index"
        self.requests[kind] += 1


STAGING_METRICS: ContextVar[StagingMetrics | None] = ContextVar(
    "staging_metrics", default=None)


def emit_reconcile_report(report: dict[str, Any], out: str | None) -> None:
    """Write the full artifact and keep stdout compact when a path is given."""
    metrics = STAGING_METRICS.get()
    if metrics is not None:
        report["wall_seconds"] = round(time.monotonic() - metrics.started, 3)
        report["requests"] = metrics.requests
        if metrics.sqlite is not None:
            report["sqlite"] = metrics.sqlite
    if out:
        Path(out).write_text(json.dumps(report, indent=2,
                                       ensure_ascii=False) + "\n")
    emit_json({k: v for k, v in report.items() if k != "rows"} if out else report)


def reconcile_unavailable(root: Path, found: dict[str, Any],
                          exc: ZoteroUnavailable | ZoteroSlow,
                          out: str | None) -> int:
    """Zotero could not be reached or launched: a clean no-op, exit 0.

    Nothing was compared and nothing was created. The verdict says so, and
    the exit status lets an unattended sweep move on instead of crashing.
    Discovery errors (a broken bib) do not depend on Zotero: they are still
    reported, and exit 1. A read Zotero did not finish in time is not that
    no-op: verdict zotero_slow, exit EXIT_SLOW, whatever had been compared.
    """
    errors = list(found["errors"])
    slow = isinstance(exc, ZoteroSlow)
    report = reconcile_report(
        root, found, [], errors,
        verdict="zotero_slow" if slow else "zotero_unavailable")
    report["zotero"] = {"status": "slow" if slow else "unavailable",
                        "reason": str(exc)}
    print(f"check-staging: {exc}", file=sys.stderr)
    emit_reconcile_report(report, out)
    if slow:
        return EXIT_SLOW
    return 1 if errors else 0


def reconcile_empty_report(root: Path, found: dict[str, Any],
                           args: argparse.Namespace) -> int:
    """Nothing staged: no library read, but an apply still checks its opt-in.

    The opt-in is checked against the signed-in account, so a broken
    `.zotero-reconcile.json` fails now instead of on the first staged file.
    """
    staged = any(p.is_dir() for p in found["staging_dirs"])
    report = reconcile_report(
        root, found, [], [],
        verdict="checked" if staged or found["bib_files"] else "no_staging")
    rc = 0
    if getattr(args, "apply", False):
        try:
            reconcile_apply_config(root, None, check_account=False)
            ensure_zotero()
            account = local_account()
            report["library"] = {"zotero": zotero_url(), "source": LIBRARY_SOURCE}
            reconcile_apply_config(root, account)
            report.update({"applied": [], "apply_status": "nothing"})
        except (ZoteroUnavailable, ZoteroSlow) as exc:
            return reconcile_unavailable(root, found, exc, args.out)
        except (OSError, ValueError, TypeError, LocalAPIError) as exc:
            mark_apply_failed(report, exc)
            rc = 1
    emit_reconcile_report(report, args.out)
    return rc


def audit_sources(root: Path, found: dict[str, Any],
                  libs: list[tuple[str, zotero.Zotero]], *,
                  snapshot: SQLiteStagingLookups | None = None,
                  sqlite_info: dict[str, Any] | None = None
                  ) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    """Look every linked and orphan file up; (rows, errors, hash index).
    An API pass builds its own md5 index. The SQLite pass uses one immutable
    read and one set of query memo tables for all files and metadata retries."""
    rows: list[dict[str, Any]] = []
    errors = list(found["errors"])
    index = hash_index(libs) if snapshot is None else {
        "status": "built", "libraries": [lib for lib, _ in libs],
        "hashed_attachments": sum(map(len, snapshot.by_md5.values())),
        "seconds": sqlite_info["seconds"], "by_md5": snapshot.by_md5,
        "source": SQLITE_SOURCE,
    }
    lookups = snapshot if snapshot is not None else StagingLookups()

    sources = found["linked"] + [{"path": path} for path in found["orphans"]]
    for source in sources:
        path = source["path"]
        try:
            row = audit_one(path, libs, bib_entry=source.get("entry"),
                            md5_index=index, staging_lookups=lookups)
        except (ZoteroUnavailable, ZoteroSlow, LocalAPIError, sqlite3.DatabaseError):
            raise
        except Exception as exc:
            errors.append(f"cannot check {path.relative_to(root)}: {exc}")
            continue
        if "bib" in source:
            row.update({"source": "bib",
                        "bib": str(source["bib"].relative_to(root)),
                        "key": source["key"]})
        else:
            row["source"] = "orphan"
        row["path"] = str(path.relative_to(root))
        rows.append(row)
    if snapshot is not None:
        verify_sqlite_snapshot(snapshot, sqlite_info)
        flag_unverified(rows, sqlite_info)
        query_lookups = {"title": snapshot._title_hits.cache_info().misses,
                         "identifier": snapshot._identifier_hits.cache_info().misses}
        sqlite_info["query_lookups"] = query_lookups
        sqlite_info["lookups"] = snapshot.lookups + sum(query_lookups.values())
        sqlite_info["attachments_without_hash"] = snapshot.unhashed
    return rows, errors, index


def flag_unverified(rows: list[dict[str, Any]], info: dict[str, Any]) -> None:
    """Flag snapshot positives when either database can hide WAL changes."""
    main_wal = info["wal"]["state"]
    text_wal = info.get("fulltext_wal", {}).get("state")
    for row in rows:
        verdict = row["verdict"]
        if verdict == "absent":
            if (main_wal in ("nonempty", "unreadable") or
                    ("title" in row["consulted"] and text_wal in ("nonempty", "unreadable"))):
                row["verdict"] = "unchecked"
        elif verdict not in ("unidentified", "unchecked"):
            if main_wal == "nonempty" or (verdict == "candidates" and text_wal == "nonempty"):
                row["snapshot_unverified"] = "wal_nonempty"
    info["unverified_rows"] = sum("snapshot_unverified" in row for row in rows)


def index_refusal(index: dict[str, Any]) -> Exception:
    """Why an apply writes nothing on a skipped index: ZoteroSlow for a
    listing not finished in time, ValueError for one refused."""
    why = (f"storageHash index skipped ({index['reason']}): a stored copy "
           f"may have gone unseen, so nothing is created or attached")
    return ZoteroSlow(why) if index.get("slow") else ValueError(why)


def cmd_check_staging(args: argparse.Namespace) -> int:
    """Compare staged files with the library: the files the repository's
    BibTeX links (and the unlinked ones beside them), or with --dir every
    file of one directory. Report by default; apply only with a matching
    project opt-in file."""
    token = STAGING_METRICS.set(StagingMetrics())
    try:
        return check_staging(args)
    finally:
        STAGING_METRICS.reset(token)


def check_staging(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        emit_reconcile_report({"verdict": "unchecked",
                               "error": f"not a directory: {root}"}, args.out)
        return 1
    if args.dir is not None and not args.dir.strip():
        # An empty variable must not widen --dir to the whole repository.
        emit_reconcile_report({"verdict": "unchecked",
                               "error": "--dir is empty"}, args.out)
        return 1
    skip = bool(getattr(args, "skip_underscore_dirs", False))
    try:
        project_config = project_reconcile_config(root)
        bib_names = reconcile_path_list(project_config, "bib_paths") + list(
            getattr(args, "bib", None) or [])
        exclude = staging_excludes(project_config)
    except (OSError, ValueError) as exc:
        emit_reconcile_report({"verdict": "unchecked", "error": str(exc)}, args.out)
        return 1
    found = (discover_directory(root, Path(args.dir), bib_names, skip, exclude)
             if args.dir else discover_reconcile_files(root, bib_names, skip, exclude))
    if not (found["linked"] or found["orphans"]):
        if found["errors"]:
            # Nothing to compare, and discovery failed: say so, without Zotero.
            emit_reconcile_report(
                reconcile_report(root, found, [], found["errors"]), args.out)
            return 1
        # Nothing staged: no library comparison is needed.
        return reconcile_empty_report(root, found, args)
    library = getattr(args, "library", USER_LIBRARY)
    sqlite_info = None
    snapshot = None
    try:
        if not (getattr(args, "apply", False) or getattr(args, "edit", False)):
            sqlite_info = {"source": SQLITE_SOURCE, "library_id": library,
                           "attempts": 0, "read_errors": [], "items": 0,
                           "attachments": 0, "lookups": 0, "index_build_seconds": 0}
            if (metrics := STAGING_METRICS.get()) is not None:
                metrics.sqlite = sqlite_info
            with contextlib.ExitStack() as stack:
                snapshot = load_staging_snapshot(library, sqlite_info, stack)
                if snapshot is not None:
                    try:
                        rows, errors, index = audit_sources(
                            root, found, snapshot.libraries, snapshot=snapshot, sqlite_info=sqlite_info)
                    except sqlite3.DatabaseError as exc:
                        sqlite_info["read_errors"].append(str(exc))
                        sqlite_info["fallback_reason"] = "database_error"
                        snapshot = None
            if snapshot is None:
                warn_staging_fallback(sqlite_info)
        if snapshot is None:
            ensure_zotero()
            rows, errors, index = audit_sources(root, found, libraries(library))
    except (ZoteroUnavailable, ZoteroSlow) as exc:
        return reconcile_unavailable(root, found, exc, args.out)
    except (LocalAPIError, ValueError) as exc:
        report = reconcile_report(root, found, [], found["errors"] + [
            f"cannot read the Zotero library: {exc}"])
        emit_reconcile_report(report, args.out)
        return 1
    report = reconcile_report(root, found, rows, errors)
    report["library"] = {"zotero": zotero_url(), "source": LIBRARY_SOURCE,
                         "library_id": library}
    if snapshot is not None:
        report["library"]["source"] = SQLITE_SOURCE
    report["hash_index"] = index_summary(index)
    skipped = index["status"] != "built"
    if skipped or (snapshot is not None and report["summary"].get("unchecked")):
        report["verdict"] = "unchecked"
    apply_rc = 0
    if getattr(args, "apply", False):
        try:
            if skipped:
                raise ValueError(str(index_refusal(index)))
            config = reconcile_apply_config(root, local_account())
            if errors:
                raise ValueError("discovery or check is unchecked")
            with directory_locks(found["staging_dirs"] + [library_lock_dir()]):
                # Look again under the locks and keep them through the
                # saves, so two local sweeps cannot both act on the same
                # pre-lock answer. The lookup covers the library the items
                # will land in: a collection in a group is checked against
                # that group.
                target_lib = resolve_target(library, config.get("collection"))
                report, apply_rc = reconcile_apply(root, found, target_lib,
                                                   config, args)
        except (ZoteroUnavailable, ZoteroSlow) as exc:
            # Gone before anything was created (Zotero vanishing during the
            # saves is reported per entry by create-items): a clean no-op.
            return reconcile_unavailable(root, found, exc, args.out)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError,
                LocalAPIError) as exc:
            mark_apply_failed(report, exc)
            apply_rc = 1
    emit_reconcile_report(report, args.out)
    if skipped and index.get("slow"):
        # The rule for a read Zotero did not finish: never a clean 0.
        return EXIT_SLOW
    return 1 if report["errors"] or apply_rc or skipped else 0


def reconcile_apply(root: Path, found: dict[str, Any], target_lib: str,
                    config: dict[str, Any], args: argparse.Namespace
                    ) -> tuple[dict[str, Any], int]:
    """Create the absent PDFs a .bib entry describes, looked up again under
    the lock."""
    rows, errors, index = audit_sources(root, found, libraries(target_lib))
    if errors:
        raise ValueError("discovery or check is unchecked")
    if index["status"] != "built":
        raise index_refusal(index)
    entries = {item["path"]: item.get("entry") or {} for item in found["linked"]}
    jobs: list[dict[str, Any]] = []
    job_paths: list[str] = []
    deferred = []
    for row in rows:
        if row["verdict"] != "absent":
            continue
        path = root / row["path"]
        entry = bib_to_inject_entry(entries.get(path.resolve(), {}), path)
        if entry is None:
            deferred.append({"file": row["path"],
                             "reason": "no .bib entry with title, author and "
                                       "year: nothing curated to create it "
                                       "from"})
        else:
            jobs.append(entry)
            job_paths.append(row["path"])
    # The displayed report describes the same locked lookup that decides the
    # writes; the earlier one can predate another sweep.
    report = reconcile_report(root, found, rows, [])
    report["library"] = {"zotero": zotero_url(), "source": LIBRARY_SOURCE,
                         "library_id": target_lib}
    report["hash_index"] = index_summary(index)
    summary, actions = report["summary"], report["actions"]
    report["deferred"] = deferred
    if deferred:
        summary["absent"] -= len(deferred)
        summary["deferred"] = len(deferred)
        actions["deferred"] = RECONCILE_ACTIONS["deferred"]
    report["applied"] = []
    rc = 0
    if jobs:
        inject_args = argparse.Namespace(
            entries_json=json.dumps(jobs), entries_file=None,
            collection=config.get("collection"), library=target_lib,
            dry_run=False, force=False,
            _locked=True)
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            rc = cmd_create_items(inject_args)
        outcome = json.loads(captured.getvalue())
        if outcome.get("zotero") == "slow":
            raise ZoteroSlow(outcome.get("error", "create-items read slowly"))
        if outcome.get("zotero") == "unavailable":
            raise ZoteroUnavailable(outcome.get("error", "Zotero went away"))
        if "results" not in outcome:
            raise RuntimeError(outcome.get("error", "create-items failed"))
        report["applied"] = outcome["results"]
        for file, result in zip(job_paths, report["applied"]):
            result["file"] = file
            summary["absent"] -= 1
            if result.get("status") == "created" and not (
                    result.get("error") or result.get("attachment_error")
                    or result.get("transport_error")):
                summary["created"] = summary.get("created", 0) + 1
                actions["created"] = RECONCILE_ACTIONS["created"]
            else:
                summary["failed_write"] = summary.get("failed_write", 0) + 1
                actions["failed_write"] = RECONCILE_ACTIONS["failed_write"]
    if getattr(args, "edit", False):
        rc = max(rc, attach_present_works(root, rows, target_lib, report))
    for verdict in ("absent", "work_present_no_file"):
        if summary.get(verdict) == 0:
            summary.pop(verdict)
            actions.pop(verdict, None)
    report["apply_status"] = (
        "partial" if summary.get("failed_write") else
        "deferred" if deferred else
        "applied" if summary.get("created") or summary.get("attached")
        else "nothing")
    return report, rc


# --- What licenses an attach ------------------------------------------------
#
# The one statement, in code, of skills/zotero/references/backfill.md § What
# licenses an attach. A lookup labelled with a given identifier licenses a
# write (licenses_attach); suggest-attachments, handed a file and a parent,
# compares them first (attach_licence). The file's md5 under another item, or
# a given identifier of a kind the parent holds with another value, refuses;
# a hint or an identifier read from the pages may refuse, never agrees; a
# given identifier the parent carries agrees; anything else is `unverified`
# and attaches (author ruling, 2026-11-10). An identifier of a kind the
# parent does not hold is nothing to compare: works carry several DOIs and
# ISBNs (author, 2026-11-10), so a refusal says how to record the second one.

# The Extra label under which IDENTIFIER_KEYS reads a second identifier; a
# handle is read from the url field alone.
EXTRA_LABEL = {"doi": "DOI", "isbn": "ISBN", "arxiv": "arXiv"}
CARRIES = {label: carries for label, _queries, carries in IDENTIFIER_KEYS}


def held_identifiers(work: dict[str, Any]) -> dict[str, list[str]]:
    """The identifiers a work holds, per kind, where IDENTIFIER_KEYS' checks
    read them. A part of a volume holds no ISBN of its own."""
    url = work["url"]
    held = {
        "doi": [first_token(d) for d in [work["DOI"],
                                         *extra_lines(work["extra"], "DOI")]
                if d.strip()],
        "isbn": [] if work["itemType"] in ISBN_OF_A_VOLUME else [
            i.strip() for i in [work["ISBN"], *extra_lines(work["extra"],
                                                           "ISBN")]
            if i.strip()],
        "arxiv": [first_token(a) for a in [
            *extra_lines(work["extra"], "arXiv"), work["archiveID"],
            url if ARXIV_URL_RE.fullmatch(url) else ""]
            if a.strip() and normal_arxiv(first_token(a))],
        "handle": [url] if HANDLE_URL_RE.fullmatch(url) else [],
    }
    return {kind: values for kind, values in held.items() if values}


def _differs(kind: str, value: str, held: list[str], caution: str = "") -> str:
    way = (f"add the line `{EXTRA_LABEL[kind]}: {value}` to the item's Extra "
           f"and rerun" if kind in EXTRA_LABEL
           else "attach the file by hand")
    return (f"the file's {kind} {value} differs from the item's "
            f"({', '.join(held)}){caution}; if both name this work, {way}")


def attach_licence(work: dict[str, Any], given: dict[str, str],
                   weak: list[tuple[str, str, str]],
                   holders: list[dict[str, Any]],
                   own: str | None) -> dict[str, Any]:
    """Whether to store a file under `work` (work_record), from what is
    known of the file: `given` identifiers (its .bib entry's, an md5-found
    receipt's), `weak` ones as (kind, value, "hint" or "from text"), the
    other items already holding its md5 (`holders`), and the key of the
    parent's own attachment holding it (`own`).

    {"licence": "already stored", "note"}, {"licence": "refused", "error"},
    {"licence": "agreed", "on": [kinds]} or {"licence": "unverified"}. A
    weak identifier refuses only when no given one agrees: the curated
    identity settles what a stale receipt or a cited work's DOI suggests."""
    if own:
        return {"licence": "already stored",
                "note": f"the item already holds this file (attachment "
                        f"{own}); nothing stored twice"}
    if holders:
        names = "; ".join(
            f"{'standalone attachment ' if h.get('standalone') else ''}"
            f"{h['key']}" + (f" ({h['title']})" if h.get("title") else "")
            for h in holders)
        return {"licence": "refused",
                "error": f"the file is already stored under another item: "
                         f"{names}; if that is the wrong home, remove the "
                         f"copy there first"}
    held = held_identifiers(work)
    agreed: list[str] = []
    for kind, value in given.items():
        if not value or kind not in held:
            continue
        if not CARRIES[kind](work, value):
            return {"licence": "refused",
                    "error": _differs(kind, value, held[kind])}
        agreed.append(kind)
    if agreed:
        return {"licence": "agreed", "on": agreed}
    for kind, value, label in weak:
        if value and kind in held and not CARRIES[kind](work, value):
            caution = (" (read from the file's pages: it may be a cited "
                       "work's; a .bib entry giving the item's identifier "
                       "settles it)" if label == "from text" else
                       " (from a receipt found by name or beside a .bib "
                       "identifier, which may be stale)")
            return {"licence": "refused",
                    "error": _differs(kind, value, held[kind], caution)}
    return {"licence": "unverified"}


def file_project_root(path: Path) -> Path | None:
    """The project a file belongs to: its nearest ancestor holding `.git`
    or `.zotero-reconcile.json`, never the current directory."""
    for parent in path.resolve().parents:
        if (parent / ".git").exists() or (
                parent / ".zotero-reconcile.json").is_file():
            return parent
    return None


def bib_entry_of(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """(the .bib entry linking `path`, None) through check-staging's own
    discovery from the file's project root, or (None, why it was not read)
    when no root or the discovery's errors may have hidden it."""
    root = file_project_root(path)
    if root is None:
        return None, ".bib entry (no project root above the file)"
    errors: list[str] = []
    try:
        names = project_bib_paths(root)
    except (OSError, ValueError) as exc:
        return None, f".bib entry ({exc})"
    linked, _, _ = link_bib_entries(root, reconcile_bib_files(root, names,
                                                              errors), errors)
    target = path.resolve()
    entry = next((link["entry"] for link in linked if link["path"] == target),
                 None)
    if entry is None and errors:
        more = f"; {len(errors) - 1} more" if len(errors) > 1 else ""
        return None, f".bib entry (discovery: {errors[0]}{more})"
    return entry, None


def attach_evidence(path: Path, work: dict[str, Any], z: zotero.Zotero,
                    lib_id: str, run: dict[str, Any]) -> dict[str, Any]:
    """What can be known of `path` against the parent `work` of library
    `lib_id`, and attach_licence's answer, plus what was `skipped`. The md5
    index of the parent's library is built once per run, in `run`; one that
    cannot be built skips the md5 comparison and blocks nothing."""
    skipped: list[str] = []
    entry, why = bib_entry_of(path)
    if why:
        skipped.append(why)
    claims = file_claims(path, entry)
    given = {k: str(v) for k, v in claims["given"].items() if v}
    weak = [(k, str(v), "hint") for k, v in claims["hints"].items() if v]
    if not given and (path.suffix.lower() == ".pdf" or claims["scraped"]):
        scraped, text_skip = ((claims["scraped"], None) if claims["scraped"]
                              else text_identifiers(path))
        weak += [(k, str(v), "from text") for k, v in scraped.items() if v]
        if text_skip:
            skipped.append(text_skip)
    _, own = file_evidence(z, lib_id, work["key"], file_md5(path))
    holders: list[dict[str, Any]] = []
    if own is None:
        if "index" not in run:
            run["index"] = hash_index([(lib_id, z)])
        index = run["index"]
        if index["status"] == "built":
            res = find_work([(lib_id, z)], pdf_path=path, md5_index=index)
            holders = [m for m in res["matches"] if m["key"] != work["key"]]
        else:
            skipped.append(f"storageHash (md5 comparison skipped: "
                           f"{index['reason']})")
    decision = attach_licence(work, given, weak, holders,
                              own["key"] if own else None)
    return {**decision, **({"skipped": skipped} if skipped else {})}


def client_library(z: Any, fallback: str) -> str:
    """The library id of a pyzotero client: "user" or its groupID."""
    kind = getattr(z, "library_type", None)
    if kind == "users":
        return USER_LIBRARY
    if kind == "groups":
        return str(z.library_id)
    return fallback


TEXT_KEY_ONLY = ("found only by a key that is no grounds to write (a URL, a "
                 "hint from a receipt found by name or beside a .bib "
                 "identifier, or an identifier read from the file's pages, "
                 "which may be a cited work's): give it a .bib entry with "
                 "the identifier, or attach by hand")


def attach_present_works(root: Path, rows: list[dict[str, Any]],
                         target_lib: str, report: dict[str, Any]) -> int:
    """--edit: store each staged file under the one existing work that
    lacks it. A tie between parents is left for the author."""
    summary, actions = report["summary"], report["actions"]
    z = local_library(target_lib)
    report["edits"] = []
    rc = 0
    refused = False
    for row in rows:
        if (row["verdict"] != "work_present_no_file" or row.get("also_matches")
                or not row.get("zotero_key")):
            continue
        edit = {"itemKey": row["zotero_key"], "file": row["path"]}
        if not licenses_attach(row.get("why")):
            # Found only by an identifier printed in the file, perhaps a
            # cited work's: never grounds for a write.
            edit.update(status="not attempted", error=TEXT_KEY_ONLY)
            report["edits"].append(edit)
            continue
        if refused:
            edit.update(status="not attempted", error=KEY_NOT_ATTEMPTED)
            report["edits"].append(edit)
            continue
        try:
            edit["attachment"] = attach_file(z, row["zotero_key"],
                                             root / row["path"])
            edit["status"] = "attached"
            summary["work_present_no_file"] -= 1
            summary["attached"] = summary.get("attached", 0) + 1
            actions["attached"] = RECONCILE_ACTIONS["attached"]
        except (ZoteroUnavailable, ZoteroSlow, LocalAPIError,
                KeyNotGranted) as exc:
            edit.update(status="failed", error=str(exc))
            summary["failed_write"] = summary.get("failed_write", 0) + 1
            actions["failed_write"] = RECONCILE_ACTIONS["failed_write"]
            rc = 1
            refused = isinstance(exc, KeyNotGranted)
        report["edits"].append(edit)
    report["suggested_edits"] = [
        e for e in report["suggested_edits"]
        if not any(d["status"] == "attached" and d["itemKey"] == e["itemKey"]
                   for d in report["edits"])]
    return rc


# BibTeX and biblatex entry types as Zotero item types, after Zotero's own
# BibTeX translator; any other type becomes `document`. Every part of a
# volume maps to a type in ISBN_OF_A_VOLUME, every volume to `book`: an
# unmapped type is never looked up by ISBN (audit_one).
BIB_TO_ZOTERO_TYPE = {
    "article": "journalArticle", "book": "book", "inbook": "bookSection",
    "incollection": "bookSection", "inproceedings": "conferencePaper",
    "conference": "conferencePaper", "inreference": "encyclopediaArticle",
    "bookinbook": "bookSection", "suppbook": "bookSection",
    "suppcollection": "bookSection",
    "proceedings": "book", "collection": "book", "reference": "book",
    "mvbook": "book", "mvcollection": "book", "mvreference": "book",
    "phdthesis": "thesis",
    "mastersthesis": "thesis", "techreport": "report",
    "unpublished": "manuscript"}


def bib_to_inject_entry(bib: dict[str, Any], path: Path) -> dict[str, Any] | None:
    """A create-items entry from the author's curated BibTeX entry, None
    unless it gives a title, an author and a year for a PDF. Page text and
    pdfinfo are never trusted to create an item unattended."""
    title, author, year = (str(bib.get(k) or "").strip()
                           for k in ("title", "author", "year"))
    if not (title and author and year and path.suffix.lower() == ".pdf"):
        return None
    entry: dict[str, Any] = {
        "type": BIB_TO_ZOTERO_TYPE.get(str(bib.get("_type", "")).lower(),
                                       "document"),
        "title": title, "authors": [a.strip() for a in author.split(" and ")],
        "year": year, "pdf": str(path), "attach_pdf": True}
    for source, target in (("doi", "doi"), ("isbn", "isbn"),
                           ("url", "url"), ("journal", "journal"),
                           ("publisher", "publisher"), ("pages", "pages")):
        if bib.get(source):
            entry[target] = str(bib[source])
    return entry


def cmd_suggest_attachments(args: argparse.Namespace) -> int:
    """File documents onto an EXISTING item: report, or store with --edit.

    The repair for `work_present_no_file`. `create-items` cannot do it: it
    only creates items, and creating a second item to carry the file is how
    duplicates are born. Each file is first compared with the item
    (attach_evidence), with or without --edit, and its row says how: a
    refused row writes nothing. Exit 1 on any refusal, failure, or md5
    comparison skipped (74 and 75 would say nothing was saved).
    """
    found, rc = with_zotero("suggest-attachments",
                            lambda: find_item(args.parent, args.library))
    if rc is not None:
        return rc
    if found is None:
        emit_json({"parent": args.parent, "source": LIBRARY_SOURCE,
                   "error": "item not found"})
        return 1
    z, item = found
    lib_id = client_library(z, args.library)
    parent = work_record({"key": args.parent, **item}, lib_id)
    run: dict[str, Any] = {}
    rc = 0
    rows = []
    refused = False
    with contextlib.ExitStack() as stack:
        if args.edit:
            # The comparison and the saves under one lock, so two local runs
            # cannot both store one file on the same pre-lock answer.
            try:
                stack.enter_context(directory_locks([library_lock_dir()]))
            except OSError as exc:
                emit_json({"parent": args.parent, "source": LIBRARY_SOURCE,
                           "error": str(exc)})
                return 1
        for f in args.file:
            p = Path(f)
            if not p.is_file():
                rows.append({"file": f, "error": "not found"})
                rc = 1
                continue
            row: dict[str, Any] = {"itemKey": args.parent,
                                   "field": "attachment", "old": "",
                                   "new": str(p.resolve())}
            rows.append(row)
            if args.edit and refused:
                row.update(status="not attempted", error=KEY_NOT_ATTEMPTED)
                continue
            try:
                row.update(attach_evidence(p, parent, z, lib_id, run))
            except (ZoteroUnavailable, ZoteroSlow, LocalAPIError,
                    OSError) as exc:
                row.update(licence="unchecked",
                           error=f"could not compare the file with the "
                                 f"item, nothing stored: {exc}")
                if args.edit:
                    row["status"] = "failed"
                rc = 1
                continue
            if row["licence"] == "refused":
                rc = 1
                if args.edit:
                    row["status"] = "refused"
            elif row["licence"] == "already stored":
                if args.edit:
                    row["status"] = "already stored"
            elif args.edit:
                try:
                    row["attachment"] = attach_file(z, args.parent, p)
                    row["status"] = "attached"
                except (ZoteroUnavailable, ZoteroSlow, LocalAPIError,
                        KeyNotGranted) as exc:
                    row.update(status="failed", error=str(exc))
                    rc = 1
                    refused = isinstance(exc, KeyNotGranted)
    if run.get("index", {}).get("status") == "skipped":
        rc = 1
    emit_json({"parent": args.parent, "title": item["data"].get("title"),
               "source": LIBRARY_SOURCE, "edit": args.edit,
               **({} if args.edit else {"apply": EDIT_HINT}),
               ("attached" if args.edit else "suggested"): rows})
    return rc


def add_library_args(parser: argparse.ArgumentParser, help_scope: str) -> None:
    parser.add_argument("--library", default=USER_LIBRARY, help=help_scope)


def add_edit_arg(parser: argparse.ArgumentParser, help_text: str) -> None:
    """The one flag that lets a command edit an existing item."""
    parser.add_argument("--edit", action="store_true", help=help_text)


def main() -> int:
    p = argparse.ArgumentParser(prog="zotero.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    scope = ("dedup scope: 'user' (default, the create-items destination), "
             "'all', or a numeric groupID")

    px = sub.add_parser("extract-metadata",
                        help="what each PDF says about itself: identifiers, "
                             "text, pdfinfo; never contacts Zotero")
    px.add_argument("pdf", nargs="+")
    px.set_defaults(func=cmd_extract_metadata)

    pf = sub.add_parser("find-work",
                        help="is this work already in the library? Zotero's "
                             "local API only; reads extract-metadata output "
                             "or the flags")
    pf.add_argument("--metadata", help="extract-metadata JSON or a fetch "
                                       "receipt (.receipts.jsonl): a file, "
                                       "or - for stdin; the flags override "
                                       "it")
    pf.add_argument("--title", help="title to search: its hits are "
                                    "candidates to judge, never a match")
    pf.add_argument("--doi", help="DOI to exact-match")
    pf.add_argument("--isbn", help="ISBN to exact-match (any hyphenation)")
    pf.add_argument("--arxiv", help="arXiv id to match (e.g. 2401.01234)")
    pf.add_argument("--handle", help="handle URL or hdl.handle.net path")
    pf.add_argument("--type", help="the work's Zotero item type; a "
                                   "bookSection or conferencePaper is not "
                                   "looked up by its volume's ISBN")
    pf.add_argument("--pdf", help="PDF path: its content hash is compared "
                                  "with the files of each work found")
    pf.add_argument("--url", help="URL to match against a work's url field "
                                  "(equal after lower-casing scheme and "
                                  "host, dropping the fragment and a "
                                  "trailing slash)")
    add_library_args(pf, scope)
    pf.set_defaults(func=cmd_find_work)

    pd = sub.add_parser("report-duplicates",
                        help="read-only JSON report of identical stored files "
                             "under distinct My Library items")
    pd.add_argument("--out", help="write the report to this file (else stdout)")
    pd.set_defaults(func=cmd_report_duplicates)

    pr = sub.add_parser("check-staging",
                        help="compare staged files with the library: the "
                             "files .bib entries link (and unlinked ones), "
                             "or every staging file under --dir; explicit "
                             "opt-in to apply")
    pr.add_argument("root", nargs="?", default=".",
                    help="repository root (default: current directory)")
    pr.add_argument("--dir", help="check every staging file under this "
                                  "directory of the root instead of the "
                                  "BibTeX-linked ones")
    pr.add_argument("--bib", action="append", metavar="PATH",
                    help="a BibTeX file of the root to read besides the "
                         "default ones (repeatable; also `bib_paths` in "
                         ".zotero-reconcile.json); with --dir it describes "
                         "the files it links under that directory")
    pr.add_argument("--skip-underscore-dirs", action="store_true",
                    help="leave out files below a directory whose name "
                         "starts with an underscore (e.g. _superseded/)")
    pr.add_argument("--out", help="write the full JSON report to this path")
    pr.add_argument("--apply", action="store_true",
                    help="create the absent PDFs .bib entries describe, only "
                         "when the root has .zotero-reconcile.json with "
                         "apply=true and the user_id local Zotero is signed "
                         "in as")
    add_edit_arg(pr, "with --apply, also store each staged file under the "
                     "one existing item that lacks it")
    add_library_args(pr, scope)
    pr.set_defaults(func=cmd_check_staging)

    pt = sub.add_parser("suggest-attachments",
                        help="report how to file documents onto an EXISTING "
                             "item (the present-no-file case), each compared "
                             "with it first: a file stored under another "
                             "item, or whose .bib or receipt identifier "
                             "differs from the item's, is refused; writes "
                             "only with --edit")
    pt.add_argument("--parent", required=True, help="parent item key")
    pt.add_argument("file", nargs="+")
    add_edit_arg(pt, "store the files under the item (default: report)")
    add_library_args(pt, scope)
    pt.set_defaults(func=cmd_suggest_attachments)

    pi = sub.add_parser("create-items",
                        help="create items (and attach PDFs) through the "
                             "Zotero local API; Zotero is launched "
                             "if it is not running")
    gi = pi.add_mutually_exclusive_group()
    gi.add_argument("--entries-json", help="inline JSON: array of entry dicts")
    gi.add_argument("--entries-file", help="path to JSON file with entries")
    pi.add_argument("--collection", help="collection key to file items under "
                                         "(its library is the destination)")
    add_library_args(pi, "destination and dedup scope: 'user' (default) or "
                         "a numeric groupID, e.g. an editable group")
    pi.add_argument("--dry-run", action="store_true",
                    help="print the Zotero item JSON (built against the "
                         "running client's schema), create nothing")
    pi.add_argument("--force", action="store_true",
                    help="explicitly bypass the library and batch duplicate "
                         "guard; use only after examining the matches and "
                         "candidates")
    pi.set_defaults(func=cmd_create_items)

    pe = sub.add_parser("suggest-edits",
                        help="report missing fields on EXISTING items for the "
                             "author; writes them only with --edit")
    ge = pe.add_mutually_exclusive_group(required=True)
    ge.add_argument("--item-key", help="the item to complete")
    ge.add_argument("--jobs-file",
                    help="path to JSON: array of {item_key, expect_title, "
                         "set:{field: value}}")
    pe.add_argument("--expect-title",
                    help="fragment that MUST appear in the item's title; "
                         "guards against a transposed item key")
    pe.add_argument("--set", action="append", metavar="FIELD=VALUE",
                    help="field to suggest, repeatable. Zotero field names are "
                         "case-sensitive: DOI, url, publisher")
    pe.add_argument("--overwrite", action="store_true",
                    help="also suggest replacing fields that already hold a "
                         "DIFFERENT value; without it those are refused")
    add_edit_arg(pe, "write the suggested fields (default: report)")
    add_library_args(pe, scope)
    pe.set_defaults(func=cmd_suggest_edits)

    pn = sub.add_parser("publish-notes",
                        help="file merged HTML note drafts as child notes "
                             "under the item each draft's field table names "
                             "(zotero_item), through the local API; found "
                             "again by the tag wiki:<project>/<slug>")
    pn.add_argument("drafts", nargs="+", metavar="DRAFT.html",
                    help="merged drafts; the file name without extension "
                         "is the slug")
    pn.add_argument("--project", required=True,
                    help="the project the notes belong to, the tag's first "
                         "part (one word, no '/')")
    pn.add_argument("--dry-run", action="store_true",
                    help="read only: print what would be created, updated "
                         "or refused")
    pn.add_argument("--collection",
                    help="also add each published note's parent item to "
                         "this collection (a key, or a path 'A / B'); add "
                         "only, idempotent, read back; --dry-run names the "
                         "additions")
    pn.add_argument("--state-file",
                    help="where the published versions are recorded "
                         "(default: $XDG_STATE_HOME/idh/zotero/"
                         "publish-notes.json)")
    pn.add_argument("--library", default=USER_LIBRARY,
                    help="'user' (default) or a numeric groupID")
    pn.set_defaults(func=cmd_publish_notes)

    pl = sub.add_parser("pull-notes",
                        help="read a project's notes (tag wiki:<project>/"
                             "<slug>) back as HTML snapshots with their "
                             "item, version and date, through the local API")
    pl.add_argument("--project", required=True,
                    help="the project the notes belong to (one word, no '/')")
    pl.add_argument("--out-dir",
                    help="write <slug>.html per note here; the JSON on "
                         "stdout then carries the file path, not the HTML")
    pl.add_argument("--library", default=USER_LIBRARY,
                    help="'user' (default) or a numeric groupID")
    pl.set_defaults(func=cmd_pull_notes)

    args = p.parse_args()
    if args.cmd == "suggest-edits" and args.item_key and not args.expect_title:
        p.error("--expect-title is required with --item-key")
    if args.cmd == "check-staging" and args.edit and not args.apply:
        p.error("--edit needs --apply")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
