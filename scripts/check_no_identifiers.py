#!/usr/bin/env python3
"""Leak gate: fail if any CSV, JSON, Markdown or CFF file in the repository could identify an organisation we tested.

It fails on:
  1. any hostname or domain, except o3.security, public suffixes on their own (gov.br, bank.in: sector namespaces the
     pages name), hosting-provider labels (one is "Amazon.com"), and official regulator or standards-body links in a
     source column (regulation/*.csv source_url, scripts/regulation_sources.json);
  2. any e-mail address;
  3. any token- or key-like string;
  4. any absolute local path;
  5. any bank, insurer, firm, agency or university name, or domain, from the research lists we built the study from.
     Those lists are not public, so pass their folders with --research; without them, check 5 is skipped and the
     gate says so. Hosting-provider, server-software and location labels are allowed in their own columns: the pages
     name providers, never the organisations on them.

PDFs are exempt: the reports are already published.

Usage: python3 scripts/check_no_identifiers.py [--research DIR ...]
Exit code 0 when clean, 1 when anything is found.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SCAN_SUFFIXES = {".csv", ".json", ".md", ".cff"}
OWN_DOMAIN = "o3.security"

# Official publishers allowed in source columns only: regulators, government portals, official journals, standards bodies.
OFFICIAL_SOURCE_DOMAINS = {
    "gov.br",
    "bcb.gov.br",
    "bipt.be",
    "europa.eu",
    "gegevensbeschermingsautoriteit.be",
    "protectivesecurity.gov.au",
    "cyber.gov.au",
    "apra.gov.au",
    "rba.gov.au",
    "mas.gov.sg",
    "csa.gov.sg",
    "by.gov.sg",
    "cert-in.org.in",
    "sama.gov.sa",
    "cbk.gov.kw",
    "u.ae",
}
# ASD publishes the Information Security Manual's official machine-readable catalogue on GitHub.
OFFICIAL_SOURCE_PREFIXES = ("https://github.com/AustralianCyberSecurityCentre/",)

# Regulators the pages name as the authority behind an instrument or a register. They also appear on our research lists
# (a central bank's own website was tested as a public body), so the names are removed before matching. Reviewed by hand.
REGULATOR_NAMES = ("Central Bank of Jordan", "National Bank of Belgium")
# Research-list names that are ordinary English words; they match only as part of a longer name. Reviewed by hand.
GENERIC_WORD_NAMES = {"Protect"}

# Columns (CSV) or JSON keys whose values are hosting-provider, software or location labels.
LABEL_COLUMNS = {
    ("hosting_providers", "provider"),
    ("server_software", "software"),
    ("locations", "location"),
}
LABEL_JSON_PATHS = re.compile(r"^(providers\.(rows|unread)\[\d+\]\.name|providers\.top\.(name|prose)|software\.(rows|unread)\[\d+\]\.name|places\.(rows\[\d+\]\.name|topName))$")
SUMMARY_LABEL_METRICS = {"largest_provider"}

# File extensions that look like TLDs: a token ending in one of these is a file name, not a host.
FILE_EXTS = {"md", "py", "csv", "json", "pdf", "cff", "txt", "dat", "webp", "html", "yml", "yaml"}

DOMAIN_RE = re.compile(r"(?<![\w@/.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62})(?![\w-])", re.I)
URL_RE = re.compile(r"https?://[^\s\"'<>)\]|,]+", re.I)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PATH_RE = re.compile(r"(?:/Users/|/home/|/private/|/var/folders/|/tmp/|/opt/homebrew|/root/|[A-Za-z]:\\\\|~/)")
KEY_RES = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*(?:PRIVATE KEY|CERTIFICATE)-----"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
]
GENERIC_KEY_RE = re.compile(r"(?<![A-Za-z0-9+/_-])[A-Za-z0-9+/_-]{32,}={0,2}(?![A-Za-z0-9+/_-])")


def load_psl(path: Path) -> set[str]:
    out = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s and not s.startswith("//"):
            out.add(s.lstrip("!*.").lower())
    return out


PSL = load_psl(ROOT / "scripts" / "public_suffix_list.dat")
TLDS = {s for s in PSL if "." not in s}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip()


def host_ok_anywhere(host: str) -> bool:
    h = host.lower().rstrip(".")
    return h == OWN_DOMAIN or h.endswith("." + OWN_DOMAIN) or h in PSL


def official_url(url: str) -> bool:
    if url.startswith(OFFICIAL_SOURCE_PREFIXES):
        return True
    h = (urlparse(url).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in OFFICIAL_SOURCE_DOMAINS)


# ───────────────────────── research blocklist ─────────────────────────


def read_tsv(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return []
    head = [h.split("(")[0].strip().lower() for h in lines[0].split("\t")]
    has_header = any(h in ("bank", "firm", "body", "domain") for h in head)
    if not has_header:  # header-less parts: banks (iso2, bank, type, domain, ...) or business (iso2, category, subtype, firm, domain, ...)
        n = len(lines[0].split("\t"))
        head = ["iso2", "bank", "type", "domain", "shared_group", "register_url", "note", "in_scope"][:n] if "bank" in path.name else ["iso2", "category", "subtype", "firm", "domain"]
        body = lines
    else:
        body = lines[1:]
    rows = []
    for ln in body:
        cells = ln.split("\t")
        rows.append({head[i]: cells[i].strip() for i in range(min(len(head), len(cells)))})
    return rows


def load_blocklist(dirs: list[Path]) -> tuple[set[str], set[str], int]:
    names, domains, files = set(), set(), 0
    for d in dirs:
        for pat in ("banks*.tsv", "business*.tsv", "*domains.tsv"):
            for f in sorted(d.glob(pat)):
                files += 1
                for r in read_tsv(f):
                    for col in ("bank", "firm", "body"):
                        v = norm(r.get(col, ""))
                        if len(v) >= 3 and not v.isdigit():
                            names.add(v)
                    dom = r.get("domain", "").lower().strip().removeprefix("www.")
                    if "." in dom:
                        domains.add(dom)
    return names, domains, files


class NameMatcher:
    """Whole-word matching. Names of four characters or fewer (acronyms) match case-sensitively, longer names case-insensitively."""

    def __init__(self, names: set[str]):
        short = sorted((n for n in names if len(n) <= 4), key=len, reverse=True)
        long_ = sorted((n for n in names if len(n) > 4), key=len, reverse=True)
        self.short = self._compile(short, 0)
        self.long = self._compile(long_, re.I)

    @staticmethod
    def _compile(names, flags):
        if not names:
            return None
        alts = "|".join(re.escape(n) for n in names)
        return re.compile(rf"(?<![\w]){'(?:' + alts + ')'}(?![\w])", flags)

    def find(self, text: str) -> list[str]:
        t = norm(text)
        hits = []
        for r in REGULATOR_NAMES:
            t = re.sub(re.escape(r), " ", t, flags=re.I)
        for rx in (self.short, self.long):
            if rx:
                hits += [m.group(0) for m in rx.finditer(t) if m.group(0) not in GENERIC_WORD_NAMES and m.group(0).capitalize() not in GENERIC_WORD_NAMES]
        return hits


# ───────────────────────── scanning ─────────────────────────


class Gate:
    def __init__(self, matcher: NameMatcher | None, blocked_domains: set[str]):
        self.matcher = matcher
        self.blocked_domains = blocked_domains
        self.findings: list[tuple[str, str, str]] = []
        self.cells = 0

    def flag(self, where: str, kind: str, what: str) -> None:
        self.findings.append((where, kind, what))

    def check(self, where: str, text: str, *, source_col: bool = False, label_col: bool = False) -> None:
        if not text:
            return
        self.cells += 1
        rest = text
        if source_col:
            for u in URL_RE.findall(text):
                if not official_url(u):
                    self.flag(where, "source URL not on an official publisher", u)
                rest = rest.replace(u, " ")
        for m in EMAIL_RE.finditer(rest):
            self.flag(where, "e-mail address", m.group(0))
        for m in PATH_RE.finditer(rest):
            self.flag(where, "absolute local path", rest[max(0, m.start() - 10) : m.end() + 30])
        for rx in KEY_RES:
            for m in rx.finditer(text):
                self.flag(where, "token or key", m.group(0)[:12] + "…")
        for m in GENERIC_KEY_RE.finditer(rest):
            s = m.group(0)
            words = re.fullmatch(r"[a-z0-9/._-]+", s) and not re.search(r"[0-9a-f]{32,}", s)
            if re.search(r"\d", s) and re.search(r"[A-Za-z]", s) and not words:
                self.flag(where, "key-like string", s[:12] + "…")
        for m in DOMAIN_RE.finditer("" if label_col else rest):
            host = m.group(1).lower()
            tld = host.rsplit(".", 1)[-1]
            if tld not in TLDS or tld in FILE_EXTS:
                continue
            if not host_ok_anywhere(host):
                self.flag(where, "hostname or domain", host)
        low = rest.lower()
        for dom in self.blocked_domains:
            if dom in low and re.search(rf"(?<![\w.-]){re.escape(dom)}(?![\w-])", low):
                self.flag(where, "research domain", dom)
        if self.matcher and not label_col:
            for h in self.matcher.find(rest):
                self.flag(where, "organisation name from research lists", h)

    def scan_csv(self, path: Path, rel: str) -> None:
        table = path.stem
        rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"))))
        if not rows:
            return
        head = rows[0]
        for c in head:
            self.check(f"{rel}:header", c)
        metric_i = head.index("metric") if "metric" in head else None
        for ln, row in enumerate(rows[1:], start=2):
            for i, v in enumerate(row):
                col = head[i] if i < len(head) else ""
                is_source = rel.startswith("regulation/") and col == "source_url"
                is_label = (table, col) in LABEL_COLUMNS or (table == "summary" and col == "value" and metric_i is not None and row[metric_i] in SUMMARY_LABEL_METRICS)
                self.check(f"{rel}:{ln}:{col}", v, source_col=is_source, label_col=is_label)

    def scan_json(self, path: Path, rel: str) -> None:
        data = json.loads(path.read_text(encoding="utf-8"))
        table = path.stem
        is_sources = rel == "scripts/regulation_sources.json"

        def walk(o, p, row=None):
            if isinstance(o, dict):
                for k, v in o.items():
                    self.check(f"{rel}:{p}{k}:key", k)
                    walk(v, f"{p}{k}.", o)
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, f"{p.rstrip('.')}[{i}].", None)
            elif isinstance(o, str):
                path_ = p.rstrip(".")
                key = path_.rsplit(".", 1)[-1]
                is_label = (
                    (table, key) in LABEL_COLUMNS
                    or bool(LABEL_JSON_PATHS.match(path_))
                    or (table == "summary" and key == "value" and isinstance(row, dict) and row.get("metric") in SUMMARY_LABEL_METRICS)
                )
                is_source = (is_sources and key != "_about") or (rel.startswith("regulation/") and key == "source_url")
                self.check(f"{rel}:{path_}", o, source_col=is_source, label_col=is_label)

        walk(data, "")

    def scan_text(self, path: Path, rel: str) -> None:
        for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            self.check(f"{rel}:{ln}", line)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--research", nargs="*", type=Path, default=[], help="folders holding banks*.tsv, business*.tsv and *domains.tsv")
    a = ap.parse_args()

    names, domains, nfiles = load_blocklist(a.research)
    gate = Gate(NameMatcher(names) if names else None, domains)
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and p.suffix.lower() in SCAN_SUFFIXES)
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix == ".csv":
            gate.scan_csv(p, rel)
        elif p.suffix == ".json":
            gate.scan_json(p, rel)
        else:
            gate.scan_text(p, rel)

    print(f"scanned {len(files)} files ({gate.cells} cells and lines); PDFs exempt")
    if names:
        print(f"name blocklist: {len(names)} names and {len(domains)} domains from {nfiles} research files")
    else:
        print("name blocklist: SKIPPED (no --research folders given)")
    if gate.findings:
        for where, kind, what in gate.findings:
            print(f"FAIL  {where}  {kind}: {what}")
        print(f"\nleak gate: FAILED ({len(gate.findings)} findings)")
        return 1
    print("leak gate: PASSED (no hostnames, e-mail addresses, tokens, local paths or organisation names)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
