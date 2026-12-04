"""Repeat the public Pi catalog screen used by the session-role design note."""

import argparse
import concurrent.futures
from datetime import datetime, timezone
import html
import json
import math
import os
from pathlib import Path
import re
import tempfile
import urllib.request

CATALOG_URL = "https://pi.dev/packages"
PATTERN = (
    r"sub.?agent|multi.?agent|delegat|orchestrat|swarm|crew|collaborat|"
    r"agent.team|team.agent|persona|profile|model.rout|subscription.rout|"
    r"agent.mail|inter.agent"
)


def read_page(page):
    url = CATALOG_URL + ("" if page == 1 else f"?page={page}")
    for _attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=25) as response:
                source = response.read().decode()
            rows = []
            cards = re.findall(
                r'<article\b[^>]*data-package-card="true".*?</article>',
                source,
                re.S,
            )
            for card in cards:

                def field(pattern):
                    match = re.search(pattern, card, re.S)
                    return (
                        html.unescape(re.sub("<[^>]+>", "", match[1])) if match else ""
                    )

                name = field(r'data-package-name="([^"]+)"')
                rows.append(
                    {
                        "name": name,
                        "description": field(r'<p class="packages-desc">(.*?)</p>'),
                        "types": field(r'data-package-types="([^"]*)"'),
                        "url": CATALOG_URL + "/" + name,
                    }
                )
            if not rows:
                raise ValueError("No package cards found; inspect page layout")
            return page, rows, None, source
        except (OSError, ValueError) as exc:
            error = str(exc)
    return page, [], error, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    _page, rows, error, source = read_page(1)
    if error:
        parser.exit(1, f"First catalog page unreadable: {error}\n")
    match = re.search(r'packages-count">[^<]* / ([\d,]+)', source)
    if not match:
        parser.exit(1, "Catalog count unavailable; inspect page layout\n")
    count = int(match[1].replace(",", ""))
    pages = math.ceil(count / 50)
    entries = {row["name"]: row for row in rows}
    receipts = [{"page": 1, "rows": len(rows)}]
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for page, rows, error, _source in pool.map(read_page, range(2, pages + 1)):
            receipts.append({"page": page, "rows": len(rows), "error": error})
            entries.update({row["name"]: row for row in rows})
            if error:
                errors.append({"page": page, "error": error})
    candidates = [
        row
        for row in entries.values()
        if re.search(PATTERN, row["name"] + " " + row["description"], re.I)
    ]
    result = {
        "date": datetime.now(timezone.utc).date().isoformat(),
        "catalog_url": CATALOG_URL,
        "reported_count_first_page": count,
        "planned_pages": pages,
        "visited_pages": len(receipts),
        "unique_packages": len(entries),
        "candidate_pattern": PATTERN,
        "candidate_count": len(candidates),
        "errors": errors,
        "method": (
            "All catalog pagination pages; regex screening of package names and "
            "descriptions only. No package installation or execution. Live "
            "pagination may duplicate or omit moving entries."
        ),
        "page_receipts": receipts,
        "candidates": sorted(candidates, key=lambda row: row["name"]),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=args.output.parent,
        delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
    os.replace(temporary.name, args.output)
    print(
        f"Read {len(receipts)} pages; {len(errors)} errors; {len(candidates)} candidates"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
