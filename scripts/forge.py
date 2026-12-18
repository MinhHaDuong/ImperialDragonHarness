#!/usr/bin/env python3
"""The forge adapter: every read and write of a merge request behind one module (ticket 1271).

    forge.py [--forge auto|gh|none] resolve <ref>
    forge.py [--forge auto|gh|none] list --state open|merged|all [--head <branch>] [--limit N]
    forge.py [--forge auto|gh|none] files <ref>
    forge.py [--forge auto|gh|none] read-back <ref>
    forge.py [--forge auto|gh|none] origin
    forge.py [--forge auto|gh|none] normalize-claims <ref>

The ref-less and shell-facing verbs (ticket 1318; tickets 1319 and 1320 consume them, never extend them):
`list` prints a JSON array of rows {number, branch, title, body, auto, mergedAt, cross_repository,
head_repository} (auto: auto-merge armed; mergedAt: ISO time or null; cross_repository: the head lives
in a repository other than the base's; head_repository: that head repository's owner/name, or null);
`origin` prints the local origin remote's owner/name, read off its URL, what a row's head_repository is compared with to
tell this checkout's own request from a sibling, a fork checkout included (ticket 1325);
`files` prints a JSON array of {path, status} (status as the forge names it: added, modified, ...);
`read-back` prints `STATE head queued|-` (the read_back verb, a landing read: no offline mark, no cache).
All four share one exit contract, read off the repository like `get_forge(landing=True)`:
  0  the answer is on stdout
  2  could not look: gh unavailable, or local notes/required ancestry unreadable (stdout empty)
  3  no forge: none backend has no notes ref for list, or no implementation for another verb
     (typed NOOP on stderr, stdout empty, never `[]`)
The none backend's list is a strict LOCAL snapshot of refs/notes/review: no transport.
Its `number` is an opaque review ID, not a numeric forge request; rows add state,
review_id and request_id. The latest request per native review is OPEN, MERGED
(pinned head ancestor of current recorded base tip), or explicitly ABANDONED; a
request whose recorded base no longer resolves is UNRESOLVED under --state all and
refuses (exit 2) under open or merged;
abandonment wins, a new request reopens, and deleted branches do not abandon.
Any review ever adopted by pr:<n> is excluded. mergedAt stays null: ancestry does
not establish a landing date. A readable store without requests answers [].
A caller may treat exit 3 as "skipped: no forge" and exit 2 as fail-closed. `resolve` keeps exit 1 on refusal.
`normalize-claims` rewrites each short `Ticket: NNNN` claim of the body to the one
`tickets/[closed/]NNNN-*.erg` path it names in this checkout, through the backend's body write
and read-back (skills/merge/references/claims.md), and prints {claims, rewritten}. Same exit
contract as the four above, plus 1: a short claim matching zero or several tickets, a stop the
author fixes by hand; nothing is written then.

A review unit is (branch, base ref, head OID). `resolve` takes a request number
(gh backend) or `branch:<name> [base=<ref>]` (none backend) and returns one record:
id, branch, base, head, state, mergeable, draft, body, claims; the none backend adds
review_id, the latest review naming the branch in refs/notes/review (ticket 1273), or None,
read after a fetch from the remote; an unreadable remote with no local review raises, with one
it answers from the local entries and warns (tickets 1281, 1300). A PR number's notes review
is keyed `pr:<n>` and found by review_notes.find_unit, never through this backend. Backend choice:
`--forge`; `auto` is gh when `gh` is on PATH and the ref is a bare number. There is no environment
switch: the landing route is read off the repository (ticket 1280, design/2026-10-27-review-merge-flows.md).

Operations: resolve, comments, checks, review_state, comment, append_body_line, create, ready,
auto_merge_armed, disarm, merge, read_back. On the `none` backend comment,
append_body_line, ready and disarm return NOOP (falsy, typed, never raising);
comments is empty, checks is "none", auto_merge_armed is False; merge is the
local gated merge of ticket 1275 (design D3 of 1252) and read_back reads the merge
commit back from git, never from the call. merged_at is the merge timestamp of a merged request.
The callers (ticket 1272): gaze_setup, gaze_close, attribution_record, review-anchor, raid_land.
`resolve` never raises on a malformed close claim: it returns `claims: []` and `claims_error`,
so each caller keeps its own order of refusals; parse_claims is the one parser.
ForgeRefusal and MergeRefused here are not raid_land's Refusal: a caller maps them, never
catches one for the other.

Offline (ticket 1308). Review reads (resolve, comments, checks) wait IDH_FORGE_READ_TIMEOUT
seconds (default 5); landing reads (`get_forge(landing=True)`: resolve, read_back, merged_at,
auto_merge_armed, review_state) and every write keep 120 s. A read that times out or
fails on the network raises ForgeUnreachable and marks the forge offline for OFFLINE_TTL
seconds in <git-common-dir>/idh-forge-cache.json, so later review calls, in this process or
another, skip the network at once (a review write raises ForgeUnreachable, a lenient comment
is dropped); any successful read clears the mark. Every successful resolve caches the PR's
mapping (branch, base, body, draft, state) there, first contact included; a review resolve
that finds the forge unreachable answers from that cache with `forge: unread (offline: ...)`,
`cached: true`, `mergeable: None` and the head read from refs/remotes/origin/<branch>. With no
cache entry it refuses: the PR cannot be mapped (ticket 1300's fail-closed first discovery).
Landing never reads the cache. No setting: behaviour follows reachability.
"""

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time


class ForgeRefusal(Exception):
    """The forge cannot answer or refused; the message says why."""


class ForgeUnreachable(ForgeRefusal):
    """The forge did not answer in time or the network failed: unread, not refused (ticket 1308)."""


OFFLINE_TTL = 300  # seconds an offline mark holds before a review read tries the network again
WRITE_TIMEOUT = 120
# gh's stderr when the network, not the forge, failed. Never bare "could not resolve": gh's
# GraphQL "Could not resolve to a PullRequest" is a missing request, not an unreachable forge.
NET_ERR = re.compile(r"error connecting|could not resolve host|dial tcp|no such host|i/o timeout|"
                     r"connection (refused|reset|timed out)|network is unreachable|TLS handshake|"
                     r"timeout awaiting", re.I)


def read_timeout() -> float:
    """Seconds a review read waits for the forge: IDH_FORGE_READ_TIMEOUT, default 5."""
    try:
        return max(0.1, float(os.environ.get("IDH_FORGE_READ_TIMEOUT", "5")))
    except ValueError:
        return 5.0


def _cache_path(cwd: str | None):
    try:
        done = subprocess.run(["git", "-C", cwd or ".", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                              capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return os.path.join(done.stdout.strip(), "idh-forge-cache.json") if done.returncode == 0 else None


def _load_cache(cwd: str | None) -> dict:
    path = _cache_path(cwd)
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, TypeError, ValueError):
        return {}


def _update_cache(cwd: str | None, change) -> None:
    """Read, `change(data)` in place, write, under an exclusive flock so concurrent reviews never
    drop each other's entries. Best-effort: a cache that cannot be written only costs the next
    offline review its mapping."""
    path = _cache_path(cwd)
    if not path:
        return
    try:
        with open(path + ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = _load_cache(cwd)
            if change(data) is False:
                return
            _save_cache(path, data)
    except OSError:
        pass


def _save_cache(path: str, data: dict) -> None:
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".idh-forge-cache-")
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, sort_keys=True)
        os.replace(tmp, path)
    except OSError:
        pass


class MergeRefused(ForgeRefusal):
    """The forge reported that it refused the merge call."""


class _NoOp:
    """Typed result of an operation the backend does not support."""

    def __bool__(self):
        return False

    def __repr__(self):
        return "NOOP"


NOOP = _NoOp()


def parse_claims(body: str) -> list[str]:
    """Ticket ids claimed in a body by `Ticket: tickets/<id>-...` lines, code fences ignored.
    A malformed claim or an unclosed fence is a stop (skills/merge/references/claims.md):
    raises ForgeRefusal; raid_land.close_claims wraps this into its Refusal."""
    ids: list[str] = []
    fence = None
    for line in body.splitlines():
        m = re.match(r"\s*(`{3,}|~{3,})", line)
        if m:
            mark = m.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        m = re.match(r"\s*(?:\*\*)?Ticket:(?:\*\*)?\s*(\S.*)$", line)
        if not m:
            continue
        value = m.group(1).strip()
        p = re.match(r"tickets/(?:closed/)?(\d{4,})-", value)
        if p:
            ids.append(p.group(1))
        elif value.lower() != "none":
            raise ForgeRefusal(f"close claim not in canonical form: {line.strip()!r}")
    if fence:
        raise ForgeRefusal("unclosed code fence in the request body")
    return list(dict.fromkeys(ids))


SHORT_CLAIM = re.compile(r"(\s*(?:\*\*)?Ticket:(?:\*\*)?\s*)(\d{4})\s*$")


def normalize_short_claims(body: str, tickets: str) -> tuple[str, list[str]]:
    """The body with each short `Ticket: NNNN` claim (code fences ignored) rewritten to the one
    `tickets/[closed/]NNNN-*.erg` path under `tickets`; the rewritten lines. Zero or several
    matches raise ForgeRefusal: that line is fixed by hand."""
    out, done, fence = [], [], None
    for line in body.split("\n"):
        m = re.match(r"\s*(`{3,}|~{3,})", line)
        if m:
            mark = m.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence):
                fence = None
        m = None if fence or line.lstrip().startswith(("```", "~~~")) else SHORT_CLAIM.match(line)
        if m:
            found = []
            for sub in ("", "closed/"):
                d = os.path.join(tickets, sub)
                if os.path.isdir(d):
                    found += [f"tickets/{sub}{f}" for f in sorted(os.listdir(d))
                              if f.startswith(m.group(2) + "-") and f.endswith(".erg")]
            if len(found) != 1:
                raise ForgeRefusal(f"short claim {line.strip()!r} matches {len(found)} ticket(s); fix it by hand")
            line = m.group(1) + found[0]
            done.append(line)
        out.append(line)
    return "\n".join(out), done


def _claims(body: str) -> dict:
    """The claims fields of a resolve record; a malformed claim is reported, not raised."""
    try:
        return {"claims": parse_claims(body)}
    except ForgeRefusal as exc:
        return {"claims": [], "claims_error": str(exc)}


class GhForge:
    """Backend over the `gh` CLI, resolved from PATH at each call; `cwd` is where gh runs.
    `landing` keeps the 120 s reads and never answers from the offline cache (ticket 1308)."""

    def __init__(self, cwd: str | None = None, landing: bool = False):
        self.cwd = cwd
        self.landing = landing

    def _offline(self) -> str | None:
        """The offline mark's reason while it holds (review calls only), else None."""
        if self.landing:
            return None
        mark = _load_cache(self.cwd).get("offline") or {}
        if time.time() - float(mark.get("at", 0)) < OFFLINE_TTL:
            return mark.get("reason") or "forge offline"
        return None

    def _mark(self, reason: str | None) -> None:
        """Set (reason) or clear (None) the offline mark; a clear writes only when a mark exists."""
        if self.landing:
            return
        def change(data):
            if reason is None:
                return data.pop("offline", None) is not None  # nothing to clear: no write
            data["offline"] = {"at": time.time(), "reason": reason}
        if reason is None and "offline" not in _load_cache(self.cwd):
            return  # the common case, no lock taken
        _update_cache(self.cwd, change)

    def _gh(self, *args: str, stdin: str | None = None, read: bool = False) -> subprocess.CompletedProcess:
        offline = self._offline()
        if offline:
            raise ForgeUnreachable(offline)
        timeout = read_timeout() if read and not self.landing else WRITE_TIMEOUT
        try:
            done = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, timeout=timeout,
                                  cwd=self.cwd)
        except OSError as exc:
            raise ForgeRefusal(f"gh unavailable: {exc}") from exc
        except subprocess.TimeoutExpired as exc:
            self._mark(f"gh timed out after {exc.timeout}s")
            raise ForgeUnreachable(f"gh timed out after {exc.timeout}s") from exc
        if done.returncode != 0 and NET_ERR.search(done.stderr or ""):
            reason = f"network: {done.stderr.strip().splitlines()[-1]}"
            self._mark(reason)
            raise ForgeUnreachable(reason)
        if read and done.returncode == 0:
            self._mark(None)
        return done

    def _view(self, ref: str, fields: str) -> dict:
        done = self._gh("pr", "view", str(ref), "--json", fields, read=True)
        if done.returncode != 0:
            raise ForgeRefusal(f"cannot read request {ref}: {done.stderr.strip()}")
        return json.loads(done.stdout)

    def resolve(self, ref: str) -> dict:
        key = str(ref).lstrip("#")
        try:
            d = self._view(ref, "number,state,isDraft,mergeable,headRefName,baseRefName,headRefOid,body,"
                               "isCrossRepository")
        except ForgeUnreachable as exc:
            if self.landing:
                raise
            return self._cached(key, exc)
        body = d.get("body") or ""
        record = {"id": str(d.get("number", ref)), "branch": d["headRefName"], "base": d["baseRefName"],
                  "head": d["headRefOid"], "state": d["state"], "mergeable": d.get("mergeable"),
                  "draft": bool(d.get("isDraft")), "body": body, **_claims(body), "forge": "read"}
        entry = {k: record[k] for k in ("branch", "base", "body", "draft", "state")}
        entry["fork"] = bool(d.get("isCrossRepository"))
        _update_cache(self.cwd, lambda data: data.setdefault("prs", {}).__setitem__(record["id"], entry))
        return record

    def _cached(self, key: str, exc: ForgeUnreachable) -> dict:
        """The mapping cached at an earlier contact, the head from the remote-tracking ref."""
        hit = (_load_cache(self.cwd).get("prs") or {}).get(key)
        if not hit:
            raise ForgeRefusal(f"forge unreachable ({exc}) and PR {key} was never resolved on this clone: "
                               "cannot map it to a branch; retry when the forge answers")
        if hit.get("fork"):  # its head lives in another repository: origin/<branch> is not it
            raise ForgeRefusal(f"forge unreachable ({exc}) and PR {key} comes from a fork: its head is not "
                               "on origin; retry when the forge answers")
        ref = f"refs/remotes/origin/{hit['branch']}"
        done = subprocess.run(["git", "-C", self.cwd or ".", "rev-parse", "--verify", "-q", ref],
                              capture_output=True, text=True)
        if done.returncode != 0:
            raise ForgeRefusal(f"forge unreachable ({exc}) and {ref} is missing: cannot read PR {key}'s head")
        body = hit.get("body") or ""
        return {"id": key, "branch": hit["branch"], "base": hit["base"], "head": done.stdout.strip(),
                "state": hit.get("state") or "OPEN", "mergeable": None, "draft": bool(hit.get("draft")),
                "body": body, **_claims(body), "forge": f"unread (offline: {exc})", "cached": True}

    def comments(self, ref: str, reviews: bool = True) -> list[dict]:
        """Comments, then formal reviews unless `reviews` is False."""
        d = self._view(ref, "comments,reviews" if reviews else "comments")
        return d.get("comments", []) + (d.get("reviews", []) if reviews else [])

    def checks(self, ref: str) -> str:
        """`none`, `passing`, `pending`, or `failing: <names>`. `pending` means a check has not
        finished (no conclusion yet); callers gate on `passing` only. Failing wins over pending."""
        rollup = self._view(ref, "statusCheckRollup").get("statusCheckRollup") or []
        bad = [c for c in rollup if (c.get("conclusion") or c.get("state") or "").upper()
               in ("FAILURE", "ERROR", "TIMED_OUT", "CANCELLED")]
        if not rollup:
            return "none"
        if bad:
            return "failing: " + ",".join(c.get("name", "?") for c in bad)
        done = [(c.get("conclusion") or c.get("state") or "").upper() for c in rollup]
        return "pending" if any(d in ("", "PENDING", "EXPECTED") for d in done) else "passing"

    def comment(self, ref: str, body: str, strict: bool = False) -> None:
        """Post a comment. Lenient by default (a failure, offline included, is not reported);
        `strict` raises ForgeRefusal with gh's stderr."""
        try:
            done = self._gh("pr", "comment", str(ref), "--body", body)
        except ForgeUnreachable:
            if strict:
                raise
            return
        if strict and done.returncode != 0:
            raise ForgeRefusal(done.stderr.strip())

    def merged_at(self, ref: str) -> str | None:
        """The merge timestamp (ISO 8601) of a merged request, else None."""
        return self._view(ref, "mergedAt").get("mergedAt") or None

    REVIEW_STATE_QUERY = """query($owner:String!,$name:String!,$pr:Int!){repository(owner:$owner,name:$name){
pullRequest(number:$pr){
reviews(last:100){pageInfo{hasPreviousPage} nodes{author{login} state submittedAt}}
reviewThreads(first:100){pageInfo{hasNextPage}
 nodes{isResolved path comments(last:100){pageInfo{hasPreviousPage} nodes{author{login} createdAt updatedAt}}}}}}}"""

    def review_state(self, ref: str) -> list[dict]:
        """The reviews that block a landing (ticket 1308), each `{what, at}` with `at` ISO 8601:
        an author whose latest deciding review is CHANGES_REQUESTED (at its submission), and an
        unresolved review thread (at its latest comment written or edited). Pointer and conversation
        comments are not read. A thread reopened with no new comment carries no time of its own: it
        dates from its latest comment, so a recheck windowed after that misses it. A truncated or unreadable answer raises ForgeRefusal: never "nothing blocks"."""
        done = self._gh("api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", f"pr={ref}",
                        "-f", f"query={self.REVIEW_STATE_QUERY}", read=True)
        if done.returncode != 0:
            raise ForgeRefusal(f"cannot read the reviews of request {ref}: {done.stderr.strip()}")
        try:
            pr = json.loads(done.stdout)["data"]["repository"]["pullRequest"]
            reviews, threads = pr["reviews"], pr["reviewThreads"]
            if reviews["pageInfo"]["hasPreviousPage"] is not False or threads["pageInfo"]["hasNextPage"] is not False:
                raise ForgeRefusal(f"the reviews of request {ref} span more than one page")
            latest = {}
            for r in reviews["nodes"]:
                if r["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                    latest[(r.get("author") or {}).get("login", "<deleted>")] = r
            out = [{"what": f"changes requested by {who}", "at": r["submittedAt"]}
                   for who, r in latest.items() if r["state"] == "CHANGES_REQUESTED"]
            for t in threads["nodes"]:
                if t["isResolved"]:
                    continue
                if t["comments"]["pageInfo"]["hasPreviousPage"] is not False or not t["comments"]["nodes"]:
                    raise ForgeRefusal(f"a review thread of request {ref} is truncated or empty")
                def touched(c):
                    return max(c["createdAt"], c.get("updatedAt") or c["createdAt"])
                last = max(t["comments"]["nodes"], key=touched)
                out.append({"what": f"unresolved thread on {t.get('path') or '?'} "
                                    f"(last by {(last.get('author') or {}).get('login', '<deleted>')})",
                            "at": touched(last)})
        except (KeyError, TypeError, ValueError) as exc:
            raise ForgeRefusal(f"unexpected review payload for request {ref}: {exc!r}") from exc
        return out

    def append_body_line(self, ref: str, line: str, edit=None) -> None:
        """Append lines to the body; the read-back is the evidence. The forge has no
        compare-and-swap, so one retry re-fetches the body before giving up. `edit(body)`
        returns the new body in place of the plain append and is applied on every attempt."""
        wanted = line.strip("\n").splitlines()
        for _ in range(2):
            body = self._view(ref, "body").get("body") or ""
            if edit is not None or not all(item in body.splitlines() for item in wanted):
                body = edit(body) if edit else body.rstrip("\n") + "\n" + line.strip("\n") + "\n"
                done = self._gh("api", f"repos/{{owner}}/{{repo}}/pulls/{ref}", "-X", "PATCH", "--input", "-",
                                stdin=json.dumps({"body": body}))
                if done.returncode != 0:
                    raise ForgeRefusal(f"gh api failed: {done.stderr.strip()}")
            seen = (self._view(ref, "body").get("body") or "").splitlines()
            if all(item in seen for item in wanted):
                return
        raise ForgeRefusal(f"PR #{ref} body lost the appended line twice; append it by hand")

    def create(self, branch: str, base: str, title: str, body: str) -> str:
        """Open a request from a pushed branch; its number."""
        done = self._gh("pr", "create", "--head", branch, "--base", base, "--title", title, "--body", body)
        number = re.search(r"/pull/(\d+)\s*$", done.stdout.strip())
        if done.returncode != 0 or not number:
            raise ForgeRefusal(f"cannot open a request from {branch}: {done.stderr.strip() or done.stdout.strip()}")
        return number.group(1)

    def ready(self, ref: str) -> None:
        self._gh("pr", "ready", str(ref))

    def auto_merge_armed(self, ref: str) -> bool:
        done = self._gh("pr", "view", str(ref), "--json", "autoMergeRequest", "-q", ".autoMergeRequest != null")
        if done.returncode != 0 or done.stdout.strip() not in ("true", "false"):
            raise ForgeRefusal("auto-merge state unreadable")
        return done.stdout.strip() == "true"

    def disarm(self, ref: str) -> None:
        self._gh("pr", "merge", str(ref), "--disable-auto")

    def merge(self, ref: str, head: str, auto: bool) -> None:
        args = ("pr", "merge", str(ref), "--merge", "--match-head-commit", head)
        done = self._gh(*args, *(["--auto"] if auto else []))
        # This repository setting definitively refused the auto request. Retry only that
        # refusal, preserving the captured head and all direct-merge policy checks.
        disabled = "Auto merge is not allowed for this repository (enablePullRequestAutoMerge)"
        if auto and done.returncode != 0 and done.stderr.strip() in (disabled, "GraphQL: " + disabled):
            done = self._gh(*args)
        if done.returncode != 0:
            raise MergeRefused(done.stderr.strip() or f"gh exit {done.returncode}")

    def list_requests(self, state: str = "open", head: str | None = None, limit: int = 100) -> list[dict]:
        """Rows {number, branch, title, body, auto, mergedAt, cross_repository, head_repository}."""
        args = ["pr", "list", "--state", state, "--limit", str(limit), "--json",
                "number,headRefName,title,body,autoMergeRequest,mergedAt,isCrossRepository,headRepository"]
        if head:
            args += ["--head", head]
        done = self._gh(*args)
        if done.returncode != 0:
            raise ForgeRefusal(f"cannot list requests: {done.stderr.strip() or f'gh exit {done.returncode}'}")
        try:
            raw = json.loads(done.stdout)
        except ValueError as exc:
            raise ForgeRefusal(f"cannot list requests: unreadable gh output ({exc})") from exc
        return [{"number": r["number"], "branch": r.get("headRefName"), "title": r.get("title") or "",
                 "body": r.get("body") or "", "auto": r.get("autoMergeRequest") is not None,
                 "mergedAt": r.get("mergedAt") or None, "cross_repository": bool(r.get("isCrossRepository")),
                 "head_repository": (r.get("headRepository") or {}).get("nameWithOwner") or None}
                for r in raw]

    def origin(self) -> str:
        """The local origin remote's owner/name, read off its URL. Parsed locally, never asked of gh:
        `gh repo view <url>` takes an ssh host alias (git@github-work:o/r) for an API host and fails,
        and `gh repo view` without a URL may name the upstream of a fork checkout (ticket 1325)."""
        url = subprocess.run(["git", "-C", self.cwd or ".", "remote", "get-url", "origin"],
                             capture_output=True, text=True).stdout.strip()
        m = re.search(r"[:/]([^/:]+)/([^/:]+?)(?:\.git)?/?$", url)
        if not m:
            raise ForgeRefusal(f"cannot name the origin repository from its URL {url!r}")
        return f"{m.group(1)}/{m.group(2)}"

    def files(self, ref: str) -> list[dict]:
        """Rows {path, status} of the files a request changes."""
        done = self._gh("api", f"repos/{{owner}}/{{repo}}/pulls/{str(ref).lstrip('#')}/files", "--paginate",
                        "--jq", ".[] | [.filename, .status] | @tsv")
        if done.returncode != 0:
            raise ForgeRefusal(f"cannot read the files of request {ref}: "
                               f"{done.stderr.strip() or f'gh exit {done.returncode}'}")
        rows = [line.split("\t", 1) for line in done.stdout.splitlines() if "\t" in line]
        return [{"path": path, "status": status} for path, status in rows]

    def read_back(self, ref: str) -> str | None:
        """`<STATE> <head> <queued|->`, or None when unreadable."""
        done = self._gh(
            "pr", "view", str(ref), "--json", "state,headRefOid,autoMergeRequest", "-q",
            '"\\(.state) \\(.headRefOid) \\(if .autoMergeRequest then "queued" else "-" end)"')
        out = done.stdout.strip()
        return out if done.returncode == 0 and len(out.split()) == 3 else None


class NoneForge:
    """Backend for a repository with no forge: git only, over `branch:<name> [base=<ref>]`."""

    def __init__(self, cwd: str | None = None):
        self.cwd = cwd

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        cmd = ["git"] + (["-C", self.cwd] if self.cwd else []) + list(args)
        return subprocess.run(cmd, capture_output=True, text=True)

    def _rev(self, ref: str) -> str:
        done = self._git("rev-parse", "--verify", "-q", ref + "^{commit}")
        if done.returncode != 0:
            raise ForgeRefusal(f"cannot resolve {ref}")
        return done.stdout.strip()

    def resolve(self, ref: str) -> dict:
        m = re.fullmatch(r"branch:(\S+)(?:\s+base=(\S+))?", ref.strip())
        if not m:
            raise ForgeRefusal(f"none backend takes 'branch:<name> [base=<ref>]', got {ref!r}")
        branch, base = m.group(1), m.group(2) or "origin/main"
        if not m.group(2) and self._git("rev-parse", "--verify", "-q", base).returncode != 0:
            base = "main"
        head, base_oid = self._rev(branch), self._rev(base)
        merged = self._git("merge-base", "--is-ancestor", head, base_oid).returncode == 0
        tree = self._git("merge-tree", "--write-tree", base_oid, head)
        trailers = self._git("log", "--format=%B", f"{base_oid}..{head}").stdout
        return {"id": f"branch:{branch}", "branch": branch, "base": base, "head": head,
                "state": "MERGED" if merged else "OPEN",
                "mergeable": "MERGEABLE" if tree.returncode == 0 else "CONFLICTING",
                "draft": False, "body": "", **_claims(trailers), "review_id": self._review_id(branch)}

    def _review_id(self, branch: str) -> str | None:
        """The review of the latest request naming `branch` in refs/notes/review (ticket 1273),
        after a read-only refresh from the remote (ticket 1281: a fresh clone finds the
        published review; an unreadable remote is a refusal, never "no review")."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "review_notes", os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_notes.py"))
        rn = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rn)
        try:
            return rn.resolve(self.cwd or ".", branch)
        except rn.Tamper as exc:  # surfaced, never read as "no review"
            raise ForgeRefusal(f"refs/notes/review: TAMPER: {exc}") from exc
        except rn.Refusal as exc:  # an unreadable store is not an empty one (ticket 1281)
            raise ForgeRefusal(f"refs/notes/review unreadable: {exc}") from exc

    def comments(self, ref: str, reviews: bool = True) -> list[dict]:
        return []

    def checks(self, ref: str) -> str:
        return "none"

    def review_state(self, ref: str) -> list[dict]:
        return []  # no forge: no human or Copilot review to recheck

    def comment(self, ref: str, body: str, strict: bool = False):
        return NOOP

    local = True  # raid_land runs its local-landing path for this backend (ticket 1275)

    def base_branch(self, info: dict) -> str:
        """The local branch a request's base names: `origin/main` and `main` both give `main`."""
        base = info["base"]
        return base[len("origin/"):] if base.startswith("origin/") else base

    def has_remote(self) -> bool:
        return self._git("remote", "get-url", "origin").returncode == 0

    def _landing(self, info: dict) -> str | None:
        """The merge commit that brought `info.head` into the base branch (first-parent walk), else None."""
        walk = self._git("log", "--first-parent", "--merges", "--format=%H %P", "-n", "200",
                         f"refs/heads/{self.base_branch(info)}")
        for line in walk.stdout.splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[2] == info["head"]:
                return parts[0]
        return None

    def merged_at(self, ref: str):
        """The committer date (ISO 8601) of the merge commit that landed the unit, else None."""
        landed = self._landing(self.resolve(ref))
        return (self._git("show", "-s", "--format=%cI", landed).stdout.strip() or None) if landed else None

    def append_body_line(self, ref: str, line: str, edit=None):
        return NOOP

    def create(self, branch: str, base: str, title: str, body: str) -> str:
        return f"branch:{branch}"

    def ready(self, ref: str):
        return NOOP

    def auto_merge_armed(self, ref: str) -> bool:
        return False

    def disarm(self, ref: str):
        return NOOP

    def _checked_out(self, bname: str) -> str | None:
        """The worktree that has refs/heads/<bname> checked out, else None."""
        path = None
        for line in self._git("worktree", "list", "--porcelain").stdout.splitlines():
            if line.startswith("worktree "):
                path = line[len("worktree "):]
            elif line == f"branch refs/heads/{bname}":
                return path
        return None

    def merge(self, ref: str, head: str, auto: bool):
        """D3 of ticket 1252: merge `head` (pinned by OID) into the local base branch, no forge.

        In a throwaway detached worktree at the base tip: `git merge --no-ff <head>`. The new tip
        then replaces the old one by compare-and-swap (`update-ref ... <old>`), or, when a worktree
        has the base checked out, by a fast-forward there so its files follow the ref. Either
        way the main-update guard (hooks/reference-transaction) judges the move; a refusal is a
        MergeRefused carrying its stderr. With a remote the base is then pushed (fast-forward only);
        a failed push leaves the local base moved and raises ForgeRefusal saying so.
        The caller has already checked the gate record (raid_land.record)."""
        info = self.resolve(ref)
        if info["state"] != "OPEN":
            raise MergeRefused(f"unit is {info['state']}, not OPEN")
        if info["head"] != head:
            raise MergeRefused(f"{info['branch']} is at {info['head'][:12]}, not the pinned {head[:12]}")
        if info["mergeable"] != "MERGEABLE":
            raise MergeRefused(f"{info['branch']} does not merge cleanly into {info['base']}")
        bname = self.base_branch(info)
        bref = f"refs/heads/{bname}"
        old = self._rev(bref)
        with tempfile.TemporaryDirectory(prefix="forge-merge-") as tmp:
            tree = os.path.join(tmp, "candidate")
            added = self._git("worktree", "add", "-q", "--detach", tree, old)
            if added.returncode != 0:
                raise MergeRefused(f"cannot create the merge worktree: {added.stderr.strip()}")
            try:
                msg = f"Merge branch '{info['branch']}' into {bname}\n\nreviewed-head: {head}\n"
                done = subprocess.run(["git", "-C", tree, "merge", "--no-ff", "-q", "-m", msg, head],
                                      capture_output=True, text=True)
                if done.returncode != 0:
                    raise MergeRefused(f"git merge failed: {(done.stderr or done.stdout).strip()}")
                new = subprocess.run(["git", "-C", tree, "rev-parse", "HEAD"], capture_output=True,
                                     text=True).stdout.strip()
            finally:
                self._git("worktree", "remove", "--force", tree)
        if self._git("rev-parse", f"{new}^2").stdout.strip() != head:
            raise MergeRefused("the merge commit's second parent is not the pinned head")
        where = self._checked_out(bname)
        if where:
            moved = subprocess.run(["git", "-C", where, "merge", "--ff-only", "-q", new],
                                   capture_output=True, text=True)
        else:
            moved = self._git("update-ref", bref, new, old)
        if moved.returncode != 0:
            raise MergeRefused(f"{bname} not moved: {(moved.stderr or moved.stdout).strip()}")
        if self._git("rev-parse", bref).stdout.strip() != new:  # a checkout switched under us: publish nothing
            raise MergeRefused(f"{bname} is not at the new merge {new[:12]} after the move; nothing pushed")
        if self.has_remote():
            pushed = self._git("push", "-q", "origin", f"{new}:{bref}")
            if pushed.returncode != 0:
                raise ForgeRefusal(f"{bname} moved locally to {new[:12]} but the push failed: "
                                   f"{pushed.stderr.strip()}; push it by hand, never re-merge")

    def list_requests(self, state: str = "open", head: str | None = None, limit: int = 100):
        """Latest native request per review, from a strict local notes snapshot."""
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "review_notes", os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_notes.py"))
        rn = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rn)
        try:
            es = rn.listing_entries(self.cwd or ".")
        except rn.Refusal as exc:
            raise ForgeRefusal(f"refs/notes/review unreadable: {exc}") from exc
        if es is None:
            return NOOP
        if state not in ("open", "merged", "all") or limit < 0:
            raise ForgeRefusal("listing needs open|merged|all and a nonnegative limit")
        latest, adopted, abandoned = {}, set(), set()
        for e in es:
            if e["kind"] == "request":
                latest[e["review_id"]] = e
                if e.get("unit", "").startswith("pr:"):
                    adopted.add(e["review_id"])
            elif e["kind"] == "abandon":
                abandoned.add((e["review_id"], e["request_id"]))
        rows = []
        for req in sorted(latest.values(), key=rn.entry_order, reverse=True):
            rid = req["review_id"]
            if rid in adopted:
                continue
            if (rid, req["request_id"]) in abandoned:
                status = "ABANDONED"
            else:
                # A deleted/moved branch is irrelevant: the submitted head is
                # pinned on its request. Resolve the recorded base's current tip.
                if not self._git("rev-parse", "--verify", "-q", req["base_ref"] + "^{commit}").stdout.strip():
                    # The base was deleted (a stacked branch after its base merged): the state is
                    # unknowable, but an unfiltered listing still owes the row and its body.
                    if state != "all":
                        raise ForgeRefusal(f"cannot resolve {req['base_ref']}")
                    status = "UNRESOLVED"
                    if not head or req["branch"] == head:
                        rows.append(self._row(rid, req, status))
                    continue
                base = self._rev(req["base_ref"])
                pinned = self._rev(req["head"])
                ancestry = self._git("merge-base", "--is-ancestor", pinned, base)
                if ancestry.returncode not in (0, 1):
                    raise ForgeRefusal("cannot determine request ancestry")
                if ancestry.returncode == 1:
                    shallow = self._git("rev-parse", "--is-shallow-repository")
                    if shallow.returncode or shallow.stdout.strip() != "false":
                        raise ForgeRefusal("negative ancestry is unavailable in shallow or unreadable history")
                status = "MERGED" if ancestry.returncode == 0 else "OPEN"
            # Classify before filtering: a partial answer must not hide unreadable evidence.
            if (state != "all" and status != state.upper()) or (head and req["branch"] != head):
                continue
            rows.append(self._row(rid, req, status))
        return rows[:limit]

    @staticmethod
    def _row(rid, req, status):
        return {"number": rid, "branch": req["branch"], "title": req.get("why", ""),
                "body": req.get("intent", ""), "auto": False, "mergedAt": None,
                "cross_repository": False, "head_repository": None, "state": status,
                "review_id": rid, "request_id": req["request_id"]}

    def files(self, ref: str):
        return NOOP

    def origin(self):
        return NOOP

    def read_back(self, ref: str):
        """`<STATE> <head> -`: MERGED with the second parent of the merge commit that landed the
        unit (first-parent walk of the base). A head in the base by no such merge commit reads
        `MERGED - -`, which matches no pinned head; otherwise OPEN with the branch tip."""
        info = self.resolve(ref)
        landed = self._landing(info)
        if landed:
            return f"MERGED {self._git('rev-parse', landed + '^2').stdout.strip()} -"
        return "MERGED - -" if info["state"] == "MERGED" else f"OPEN {info['head']} -"


def _has_origin(cwd: str | None) -> bool:
    return subprocess.run(["git", "-C", cwd or ".", "remote", "get-url", "origin"],
                          capture_output=True, text=True).returncode == 0


def get_forge(choice: str | None = None, ref: str = "", cwd: str | None = None, landing: bool = False):
    """Pick a backend: `choice` (auto|gh|none; default auto). No environment switch (ticket 1280).

    auto reads the route off the repository. Reviewing: gh when it is on PATH and the ref is a bare
    number, else none (review on notes). Landing (`landing=True`): with a remote named origin the
    forge is the only route, so gh or a refusal naming the cause, never the local merge; with no origin
    remote the local gated merge (none). An explicit `gh` or `none` is for tests and the --forge flag."""
    choice = choice or "auto"
    if choice == "gh":
        return GhForge(cwd, landing)
    if choice == "none":
        return NoneForge(cwd)
    if choice != "auto":
        raise ForgeRefusal(f"unknown forge {choice!r} (auto|gh|none)")
    numeric = bool(re.fullmatch(r"#?\d+", ref.strip()))
    if landing and _has_origin(cwd):
        if not shutil.which("gh"):
            raise ForgeRefusal("this repository has an origin remote and gh is not available; "
                               "landing waits for the forge")
        if not numeric:
            raise ForgeRefusal(f"this repository has an origin remote; landing {ref!r} needs a forge "
                               "request number, never the local merge")
        return GhForge(cwd, landing=True)
    if landing:
        return NoneForge(cwd)  # no origin remote: the local gated merge, whatever the ref
    return GhForge(cwd) if shutil.which("gh") and numeric else NoneForge(cwd)


def get_forge_listing(choice: str | None = None, cwd: str | None = None):
    """The backend for a ref-less verb (list, files, read-back), read off the repository (ticket 1318).

    No origin remote, or `none`: NoneForge; list reads local notes, other ref-less verbs answer NOOP. An origin remote with
    gh on PATH: the gh backend on the landing footing (no offline mark, no cache). An origin remote
    without gh: a refusal, the forge could not be read. An empty ref is not numeric, so `get_forge`
    cannot serve these verbs."""
    choice = choice or "auto"
    if choice == "gh":
        return GhForge(cwd, landing=True)
    if choice == "none":
        return NoneForge(cwd)
    if choice != "auto":
        raise ForgeRefusal(f"unknown forge {choice!r} (auto|gh|none)")
    if not _has_origin(cwd):
        return NoneForge(cwd)
    if not shutil.which("gh"):
        raise ForgeRefusal("this repository has an origin remote and gh is not available; the forge cannot be read")
    return GhForge(cwd, landing=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--forge", choices=["auto", "gh", "none"], default=None)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("resolve").add_argument("ref")
    q = sub.add_parser("list")
    q.add_argument("--state", choices=["open", "merged", "all"], required=True)
    q.add_argument("--head")
    q.add_argument("--limit", type=int, default=100)
    sub.add_parser("files").add_argument("ref")
    sub.add_parser("read-back").add_argument("ref")
    sub.add_parser("origin")
    sub.add_parser("normalize-claims").add_argument("ref")
    a = p.parse_args(argv)
    try:
        if a.cmd == "resolve":
            print(json.dumps(get_forge(a.forge, a.ref).resolve(a.ref), indent=2))
            return 0
        backend = get_forge_listing(a.forge)
        if a.cmd == "normalize-claims":
            if isinstance(backend, NoneForge):
                out = NOOP
            else:
                top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                                     text=True).stdout.strip() or "."
                tickets = os.path.join(top, "tickets")
                body = backend.resolve(a.ref)["body"]  # a read refusal exits 2, never 1
                try:
                    _, rewritten = normalize_short_claims(body, tickets)
                except ForgeRefusal as exc:
                    print(f"forge: {exc}", file=sys.stderr)
                    return 1
                if rewritten:
                    backend.append_body_line(a.ref, "\n".join(rewritten), edit=lambda body: normalize_short_claims(
                        body, tickets)[0])
                back = backend.resolve(a.ref)
                out = {"claims": back["claims"], "rewritten": rewritten,
                       **({"claims_error": back["claims_error"]} if "claims_error" in back else {})}
        elif a.cmd == "list":
            out = backend.list_requests(a.state, a.head, a.limit)
        elif a.cmd == "files":
            out = backend.files(a.ref)
        elif a.cmd == "origin":
            out = backend.origin()
        else:
            out = NOOP if isinstance(backend, NoneForge) else backend.read_back(a.ref)
    except ForgeRefusal as exc:
        print(f"forge: {exc}", file=sys.stderr)
        return 1 if a.cmd == "resolve" else 2
    if out is NOOP:
        print("forge: no forge (no origin remote, or the none backend); nothing was read", file=sys.stderr)
        return 3
    if out is None:
        print(f"forge: cannot read back request {a.ref}", file=sys.stderr)
        return 2
    print(out if isinstance(out, str) else json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
