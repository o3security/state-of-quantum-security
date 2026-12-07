#!/usr/bin/env python3
"""Regenerate data/, regulation/ and data/README.md from the published edition data.

The only inputs are the published edition files behind the live pages (one <slug>.json per edition, the data each page
at https://o3.security/quantum-exposure-index/<slug> is built from) and scripts/regulation_sources.json, which adds
the official source link for each regulation row. No research list, raw scan result or hostname is read. Every figure is copied as published. The script never recomputes a share; the only
arithmetic is "tested minus responded", which the pages print in the same way.

Where a page shows a count instead of a percentage (fewer than 30 responded, or a register we could cover only
thinly), the matching *_pct column is left empty here too, so the files never say more than the pages do.

Usage: python3 scripts/export_editions.py --editions DIR
       DIR holds brazil.json, belgium.json, australia.json, singapore.json, india.json and middle-east.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
REG = ROOT / "regulation"
SLUGS = ["brazil", "belgium", "australia", "singapore", "india", "middle-east"]
PAGE = "https://o3.security/quantum-exposure-index/{slug}"
MIN_N = 30  # fewer responded than this: the pages give "X of N", never a share

# ───────────────────────── column documentation (data/README.md is written from this) ─────────────────────────

TABLES: dict[str, tuple[str, dict[str, str]]] = {
    "summary": (
        "One row per scalar figure the page quotes: dates, totals, world comparisons and the like.",
        {
            "metric": "Name of the figure (snake_case).",
            "value": "The figure as published. Shares are percentages rounded to one decimal.",
            "description": "What the figure counts, in a sentence.",
        },
    ),
    "key_exchange_overview": (
        "The page's opening table: each population we looked at and how much of it accepts post-quantum key exchange.",
        {
            "asset_key": "Stable key for the row (crux, https, cdn, self, gov, bank, edu, ssh, ike).",
            "asset": "Row label as on the page.",
            "responded": "Systems in the base of the share: hosts that completed a handshake, or Shodan's count of servers.",
            "post_quantum": "Of those, how many accept a post-quantum hybrid key exchange.",
            "post_quantum_pct": "post_quantum as a share of responded. Empty where fewer than 30 responded.",
            "basis": "Where the row comes from: our own scan, or Shodan scan data and how it was filtered.",
        },
    ),
    "https_servers": (
        "HTTPS servers hosted in the country or region, from Shodan scan data, with the world for comparison.",
        {
            "group": "all, cdn_edges (CloudFront, Akamai, Cloudflare as Shodan identifies them), self_managed (nginx, Apache httpd, Microsoft IIS) or kubernetes_api.",
            "label": "Row label.",
            "servers": "HTTPS servers in the group.",
            "post_quantum": "Servers that negotiated a post-quantum hybrid in Shodan's TLS 1.3 handshake. Empty where the page gives only the share.",
            "post_quantum_pct": "Share of the group accepting post-quantum key exchange.",
            "world_post_quantum_pct": "The same share worldwide, from the O3 Quantum Exposure Index (all and self_managed rows only).",
        },
    ),
    "websites_people_use": (
        "Our TLS scan of the Chrome UX Report list of sites people in the country visit most. The Middle East file has one row per country plus the region.",
        {
            "scope": "Country name, or the edition name for the overall row.",
            "chrome_ux_report_month": "Month of the Chrome UX Report list we scanned.",
            "tested": "Unique hosts on the list we tried.",
            "responded": "Hosts that completed a TLS handshake.",
            "didnt_respond": "tested minus responded.",
            "timed_out": "Of those that didn't respond, how many timed out even after a slow re-test. Empty where not published.",
            "post_quantum": "Hosts that accepted a post-quantum hybrid. Empty where not published.",
            "post_quantum_pct": "Share of responding hosts that accepted a post-quantum hybrid.",
            "classical_pct": "Share that negotiated TLS 1.3 with a classical key exchange. Empty where not published.",
            "no_tls13_pct": "Share that did not negotiate TLS 1.3 at all, so cannot use a post-quantum hybrid.",
            "top_1k_post_quantum_pct": "Middle East only: share among the country's top 1,000 sites.",
            "post_quantum_only_capable": "Sites that completed a handshake when offered post-quantum hybrids alone. Empty where not published.",
        },
    ),
    "websites_by_popularity": (
        "The Chrome UX Report scan split by popularity rank. Not published for the Middle East.",
        {
            "band": "Band label as on the page (Top 1K, 5K, ...).",
            "rank_from": "First rank in the band.",
            "rank_to": "Last rank in the band.",
            "responded": "Sites in the band that completed a TLS handshake.",
            "post_quantum_pct": "Share accepting post-quantum key exchange.",
            "no_tls13_pct": "Share without TLS 1.3.",
        },
    ),
    "sectors": (
        "Government, banks and education. Country editions give a headline figure per organisation domain "
        "(one main website per registered domain, or per bank) and a second view across every hostname we found. "
        "India and the Middle East count every hostname.",
        {
            "sector_key": "Stable key (gov, bank, edu; India: bank.in, gov.in, nic.in, res.in, ac.in, edu.in).",
            "sector": "Sector label as on the page.",
            "view": "per_domain (one site per registered domain), per_bank (one site per bank) or every_hostname.",
            "tested": "Sites or hostnames we tried.",
            "responded": "Those that completed a TLS handshake on port 443.",
            "didnt_respond": "Refused, timed out or failed even after a slow re-test. Never counted as classical.",
            "timed_out": "Middle East only: of those that didn't respond, how many resolved but timed out.",
            "post_quantum": "Responding sites that accepted a post-quantum hybrid.",
            "classical": "Responding sites on TLS 1.3 with a classical key exchange. Empty where not published.",
            "no_tls13": "Responding sites without TLS 1.3. Empty where not published.",
            "post_quantum_pct": "post_quantum / responded. Empty where fewer than 30 responded.",
            "classical_pct": "classical / responded. Empty where fewer than 30 responded or not published.",
            "no_tls13_pct": "no_tls13 / responded. Empty where fewer than 30 responded or not published.",
        },
    ),
    "countries": (
        "Middle East only: one row per country, the figures behind the page's country tables.",
        {
            "country_code": "ISO 3166-1 alpha-2 code.",
            "country": "Country name.",
            "https_servers": "HTTPS servers Shodan places in the country.",
            "https_post_quantum": "Of those, servers accepting post-quantum key exchange.",
            "https_post_quantum_pct": "Share accepting post-quantum key exchange.",
            "cdn_edges": "HTTPS servers identified as CDN edges.",
            "cdn_edges_post_quantum": "CDN edges accepting post-quantum key exchange (Shodan facet counts, approximate).",
            "self_managed": "nginx, Apache httpd and IIS servers.",
            "self_managed_post_quantum": "Of those, servers accepting post-quantum key exchange.",
            "websites_tested": "Chrome UX Report hosts tried.",
            "websites_responded": "Hosts that completed a handshake.",
            "websites_post_quantum_pct": "Share accepting post-quantum key exchange.",
            "gov_tested": "Government hostnames tried.",
            "gov_responded": "Government hostnames that completed a handshake.",
            "gov_responded_pct": "gov_responded as a share of gov_tested.",
            "gov_timed_out": "Government hostnames that resolved but timed out.",
            "gov_post_quantum": "Responding government hostnames accepting post-quantum key exchange.",
            "gov_post_quantum_pct": "Share; empty where fewer than 30 responded.",
            "edu_responded": "University and education hostnames that completed a handshake.",
            "edu_post_quantum": "Of those, accepting post-quantum key exchange.",
            "edu_post_quantum_pct": "Share; empty where fewer than 30 responded.",
            "bank_responded": "Bank websites (one per bank) that responded.",
            "bank_post_quantum": "Of those, accepting post-quantum key exchange.",
            "ssh_servers": "SSH servers Shodan places in the country.",
            "ssh_post_quantum": "SSH servers offering a post-quantum key exchange.",
            "ssh_post_quantum_pct": "Share offering a post-quantum key exchange.",
            "ssh_mlkem_pct": "Share offering ML-KEM.",
            "ssh_openssh_share_pct": "Share of SSH servers that run OpenSSH.",
            "ssh_openssh_post_quantum_pct": "Share of OpenSSH servers offering post-quantum key exchange.",
            "tls_services": "TLS services of every kind.",
            "tls10": "TLS services still accepting TLS 1.0.",
            "tls10_pct": "tls10 as a share of tls_services.",
            "sslv3": "Services accepting SSLv3.",
            "rsa1024": "Services with an RSA-1024 certificate.",
            "sha1_certificates": "Services with a SHA-1 signed certificate.",
            "expired_certificates": "Services with an expired certificate.",
            "end_of_life": "Services running an end-of-life product, by version banner.",
        },
    ),
    "banks_coverage": (
        "How the central bank's register maps to the bank websites we tested. The Middle East file has one row per country; India counts .bank.in hostnames instead.",
        {
            "scope": "Country, or the edition for a single-country register.",
            "register": "Banks on the register (or the register's name in register_name).",
            "register_name": "The register we used.",
            "own_domain_tested": "Banks with a website on a domain of their own, which we tested.",
            "own_domains": "Distinct own domains (one website per domain).",
            "group_domain_only": "Banks that use only a group-wide or global domain; left out.",
            "no_domain": "Banks with no website we could find.",
            "other_country": "Middle East only: banks whose domain sits in another country's register.",
            "no_response": "Middle East only: tested banks whose website didn't respond.",
            "responded": "Bank websites that completed a handshake.",
            "post_quantum": "Of those, accepting post-quantum key exchange.",
            "post_quantum_pct": "Share; empty where fewer than 30 responded.",
            "no_tls13": "Responding bank websites without TLS 1.3.",
            "no_tls13_pct": "Share; empty where fewer than 30 responded.",
            "dnssec_domains": "Bank domains whose DNS responded.",
            "dnssec_signed": "Of those, DNSSEC-signed.",
            "dnssec_signed_pct": "Share; empty where fewer than 30.",
            "hostnames": "India only: .bank.in hostnames tested.",
            "domains_reached": "India only: bank domains those hostnames sit under.",
            "hostnames_per_domain": "India only: typical hostnames per bank domain.",
            "max_hostnames_per_domain": "India only: most hostnames under one bank domain.",
        },
    ),
    "financial_services": (
        "Financial firms beyond banks, and telecom operators, from each regulator's own register: one main website per firm. "
        "The Middle East file has one row per country and category.",
        {
            "country_code": "Middle East only: ISO 3166-1 alpha-2 code.",
            "category_key": "finance, insurance, payments, securities or telecom.",
            "category": "Category label as on the page.",
            "tested_status": "tested; not_tested (reason in note); or no_websites, where the register lists no website for any firm.",
            "note": "Why a category or country cell has no result (register blocked, not read, no websites listed).",
            "register_source": "The register and its date, as the page names it.",
            "firms_on_register": "Firms on the register.",
            "own_domain": "Firms with a website on their own domain.",
            "no_domain": "Firms that list no website.",
            "group_domain_only": "Firms that use only a group-wide global domain.",
            "domain_not_confirmed": "Firms whose homepage didn't name the firm, so we left them out.",
            "already_tested_as_bank": "Firms whose domain we had already tested as a bank.",
            "not_operating": "Firms the register lists as no longer operating.",
            "in_scope": "Operating firms on the register.",
            "websites_tested": "Websites tested (firms of one group on one domain count once).",
            "responded": "Websites that completed a TLS handshake.",
            "didnt_respond": "websites_tested minus responded.",
            "post_quantum": "Responding websites that accepted a post-quantum hybrid.",
            "post_quantum_pct": "Share; empty where the page gives counts (fewer than 30 responded, or low coverage).",
            "no_tls13": "Responding websites without TLS 1.3.",
            "no_tls13_pct": "Share; empty where the page gives counts.",
            "dnssec_domains": "Registered domains whose DNS responded.",
            "dnssec_signed": "Of those, DNSSEC-signed.",
            "dnssec_signed_pct": "Share; empty where fewer than 30 or low coverage.",
            "low_coverage": "true where we could test websites for fewer than a quarter of the register's operating firms. Not representative.",
            "share_shown": "true where 30 or more responded and coverage is adequate, so the page shows a percentage.",
        },
    ),
    "financial_services_pooled": (
        "Middle East and India: categories pooled across countries (Middle East: only registers we could cover well).",
        {
            "category_key": "finance, insurance, payments, securities, telecom, or all_financial.",
            "category": "Label.",
            "countries": "Countries pooled (ISO codes, space-separated).",
            "tested": "Websites tested.",
            "responded": "Websites that responded.",
            "post_quantum": "Of those, accepting post-quantum key exchange.",
            "post_quantum_pct": "Share; empty where fewer than 30 responded.",
            "largest_country": "Country contributing the most responding websites.",
            "largest_country_responded": "How many it contributes.",
        },
    ),
    "ssh": (
        "SSH key exchange. The all_servers row is Shodan scan data (the key-exchange list each server offers); sector rows are our own probe of port 22 on sector hostnames, without logging in.",
        {
            "scope": "all_servers, or a sector label.",
            "tested": "Hostnames probed. Empty where not published.",
            "servers": "SSH servers reached (sector rows) or in Shodan (all_servers).",
            "post_quantum": "Servers offering a post-quantum key exchange (sntrup761 or ML-KEM hybrids). Empty where not published.",
            "post_quantum_pct": "Share; empty where fewer than 30.",
            "mlkem": "Servers offering ML-KEM. Empty where not published.",
            "mlkem_pct": "Share; empty where fewer than 30.",
            "sha1_kex": "Servers still offering a SHA-1 key exchange (diffie-hellman-group1-sha1, group14-sha1 or group-exchange-sha1).",
            "sha1_kex_pct": "Share; empty where fewer than 30.",
            "host_keys": "all_servers only: SSH host keys Shodan recorded (none post-quantum).",
        },
    ),
    "vpn_ike": (
        "Our IKE probe on UDP 500 of every sector hostname: an IKEv2 offer with classical groups, then one with ML-KEM-768 as an additional key exchange (RFC 9370), then IKEv1 if IKEv2 was refused.",
        {
            "sector": "Sector label, or the all-sectors row.",
            "hostnames_tested": "Hostnames probed.",
            "responded": "Gateways that responded at all.",
            "support_read": "Gateways whose post-quantum support we could read.",
            "support_unknown": "Gateways that responded but rejected both offers, so support is unknown. Not counted as classical.",
            "post_quantum": "Gateways that accepted ML-KEM.",
            "classical_ikev2": "Gateways that completed classical IKEv2 only.",
            "ikev1_only": "Gateways that answered only IKEv1.",
        },
    ),
    "dnssec": (
        "DNSSEC on the sectors' registered domains (DNSKEY and DS lookups). Every signature is RSA or ECDSA.",
        {
            "scope": "Sector label.",
            "domains": "Registered domains whose DNS responded.",
            "signed": "Of those, DNSSEC-signed.",
            "signed_pct": "Share; empty where fewer than 30.",
            "most_common_algorithm": "Most common signing algorithm among signed domains.",
            "most_common_algorithm_pct": "Its share of signed domains. Empty where not published.",
        },
    ),
    "certificates": (
        "Authentication: what a quantum computer would forge. No post-quantum (ML-DSA, SLH-DSA) key was recorded anywhere.",
        {
            "asset": "Certificates on HTTPS servers, SSH host keys or DNSSEC-signed sector domains.",
            "count": "How many.",
            "algorithms": "Algorithms in use.",
            "post_quantum": "How many use a post-quantum signature (zero throughout).",
        },
    ),
    "certificate_key_types": (
        "Key type in the certificates of the hosts we reached, and Shodan's count of RSA and elliptic-curve certificate keys.",
        {
            "scope": "Population.",
            "responded": "Hosts in the base. Empty for percentage rows where not published.",
            "rsa_keys": "Shodan only: RSA certificate keys.",
            "ec_keys": "Shodan only: elliptic-curve certificate keys.",
            "ecdsa_pct": "Share with an ECDSA key.",
            "rsa2048_pct": "Share with RSA-2048.",
            "rsa3072_plus_pct": "Share with RSA-3072 or longer.",
            "rsa1024_or_less_pct": "Share with RSA-1024 or shorter. Empty where not published.",
        },
    ),
    "hosting_providers": (
        "HTTPS servers by hosting provider, by Shodan's organisation label (grouped where one company has several labels). Providers are named; no organisation we tested is.",
        {
            "provider": "Provider label.",
            "https_servers": "HTTPS servers on the provider's networks in the country or region.",
            "post_quantum_pct": "Share accepting post-quantum key exchange. Empty for providers left out of the chart.",
            "global_provider": "true for providers that operate worldwide, false for domestic ones.",
            "charted": "true if the page charts the provider; false if left out because its post-quantum count falls below the cut-off of Shodan's summary.",
            "below_pct": "For providers left out: their share is under this figure.",
        },
    ),
    "server_software": (
        "HTTPS servers by the server software Shodan identifies.",
        {
            "software": "Product.",
            "https_servers": "Servers running it.",
            "post_quantum_pct": "Share accepting post-quantum key exchange. Empty for software left out of the chart.",
            "charted": "true if charted; false if left out because its post-quantum count falls below the cut-off of Shodan's summary.",
            "below_pct": "For software left out: its share is under this figure.",
        },
    ),
    "locations": (
        "HTTPS servers by city or cloud region, as Shodan labels them.",
        {
            "kind": "city or cloud.",
            "location": "City or cloud region label.",
            "https_servers": "Servers there.",
            "post_quantum_pct": "Share accepting post-quantum key exchange.",
        },
    ),
    "weak_protocols": (
        "TLS services with broken, deprecated or out-of-policy cryptography, from Shodan scan data.",
        {
            "group": "Broken, Deprecated or below current minimums, or Out of policy.",
            "issue": "What the services do.",
            "services": "TLS services affected.",
            "why": "Why it matters.",
        },
    ),
    "exposed_services": (
        "Services exposed without encryption, or with TLS 1.2 or older, from Shodan scan data.",
        {
            "kind": "plaintext (no or broken encryption) or legacy_tls (negotiated TLS 1.2 or older).",
            "service": "Service and port.",
            "group": "Kind of service.",
            "exposed": "Services exposed (for legacy_tls rows: those that completed a TLS handshake, where the page says so).",
            "affected": "plaintext: services with no or broken encryption. legacy_tls: services that negotiated TLS 1.2 or older.",
            "why": "plaintext only: the reason.",
        },
    ),
}

REG_COLUMNS = {
    "country": "Country the instrument applies in (EU instruments: European Union).",
    "authority": "Issuing authority, as the page names it.",
    "instrument": "The instrument and its date.",
    "applies_to": "Who it applies to.",
    "what_it_asks": "What it asks for, in the page's words.",
    "force": "Binding, guidance, strategy or roadmap, proposal or consultation. Empty where the page gives force and date together (see deadlines).",
    "deadlines": "Dates the instrument sets. For India and the Middle East this column holds the page's combined force-and-date text.",
    "pq_specific": "yes if the instrument addresses post-quantum cryptography; no for general cryptography rules.",
    "eu_level": "yes for European Union instruments that apply in Belgium.",
    "status": "confirmed (text, or an official summary, read), confirmed_not_counted (listed on the page but not counted, e.g. an annulled ordinance), "
    "reported_not_confirmed (announced or reported; text not read), or no_pq_instrument_found.",
    "text_read_from": "official, or mirror where we read the text from an unofficial copy of the official text. Empty where not stated.",
    "source_url": "The authority's own page or document. Empty where we read only a mirror or news reports.",
}


# ───────────────────────── helpers ─────────────────────────


def pct_if(p, n):
    """A published share, or None where the page shows a count instead."""
    return p if (n is not None and n >= MIN_N) else None


def b(x):
    return None if x is None else ("true" if x else "false")


def write_table(slug: str, name: str, rows: list[dict]) -> None:
    cols = list(TABLES[name][1].keys())
    for r in rows:
        extra = set(r) - set(cols)
        if extra:
            sys.exit(f"{slug}/{name}: undocumented columns {sorted(extra)}")
    used = [c for c in cols if any(r.get(c) is not None for r in rows)]
    out = DATA / slug
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(used)
        for r in rows:
            w.writerow(["" if r.get(c) is None else r[c] for c in used])
    with open(out / f"{name}.json", "w", encoding="utf-8") as f:
        json.dump([{c: r.get(c) for c in used} for r in rows], f, ensure_ascii=False, indent=1)
        f.write("\n")


# ───────────────────────── per-table builders ─────────────────────────


def summary(d: dict) -> list[dict]:
    rows = []

    def add(metric, value, description):
        if value is not None:
            rows.append({"metric": metric, "value": value, "description": description})

    add("edition", d["name"], "Edition name.")
    add("page_url", PAGE.format(slug=d["slug"]), "Live page these files match.")
    add("shodan_date", d["shodanDate"], "Date of the Shodan scan data.")
    add("scan_period", d["scanPeriod"], "When our own scans ran.")
    add("tls_services", d["https"]["tls"], "TLS services of every kind Shodan places in the country or region.")
    add("https_servers", d["https"]["n"], "HTTPS servers Shodan places in the country or region.")
    if d.get("worldRank"):
        add("world_rank_by_https_servers", d["worldRank"]["rank"], f"Rank by number of HTTPS servers among the {d['worldRank']['of']} countries in Shodan's index.")
    add("world_as_of", d["world"]["asOf"], "Date of the world comparison figures.")
    add("world_ssh_post_quantum_pct", d["world"]["sshPqPct"], "SSH servers offering post-quantum key exchange, worldwide.")
    add("world_ssh_mlkem_pct", d["world"]["sshMlkemPct"], "SSH servers offering ML-KEM, worldwide.")
    add("tls10", d["weak"]["tls10"], "TLS services still accepting TLS 1.0.")
    add("tls10_pct", d["weak"]["tls10Pct"], "Share of TLS services still accepting TLS 1.0.")
    add("world_tls10_pct", d["world"]["tls10Pct"], "Share of TLS services accepting TLS 1.0, worldwide.")
    c = d["cover"]
    add("organisation_domains_tested", c.get("units"), "Government, bank and education organisation domains we tested (one main website each).")
    add("organisation_domains_responded", c.get("unitsAnswered"), "Of those, how many responded.")
    add("sector_hostnames_tested", c.get("hostnames"), "Government, bank and education hostnames we tested.")
    add("sector_hostnames_responded", c.get("hostnamesAnswered"), "Of those, how many responded.")
    add("hosts_retested", d["retryAttempted"], "Hosts that refused or timed out and were re-tested slowly through public resolvers.")
    p = d["providers"]
    add("providers_min_servers", p.get("min"), "Smallest provider charted, in HTTPS servers.")
    add("providers_charted_servers", p.get("covered"), "HTTPS servers on the providers charted.")
    add("providers_charted_pct", p.get("coveredPct"), "Their share of all HTTPS servers.")
    add("global_providers_post_quantum_pct", p.get("globalPct"), "Post-quantum share on the global providers charted, together.")
    add("domestic_providers_post_quantum_pct", p.get("otherPct"), "Post-quantum share on the domestic telecom and hosting networks charted, together.")
    if p.get("top"):
        t = p["top"]
        add("largest_provider", t["name"], "Provider hosting the most HTTPS servers.")
        add("largest_provider_share_pct", t["share"], "Its share of the HTTPS servers.")
        add("post_quantum_pct_without_largest_provider", t["withoutPct"], "Post-quantum share of the remaining HTTPS servers.")
    s = d["ssh"]
    add("ssh_openssh_share_pct", s.get("opensshShare"), "Share of SSH servers running OpenSSH.")
    add("ssh_openssh_post_quantum_pct", s.get("opensshPqPct"), "Share of OpenSSH servers offering post-quantum key exchange.")
    i = d["ike"]
    add("ike_modp1024", i.get("modp1024"), "Classical IKEv2 gateways that chose MODP-1024, a 1024-bit Diffie-Hellman group weak even against classical computers.")
    add("ike_top_site_hostnames_left_out", i.get("topProbed"), "India only: top-site hostnames also tested but left out of the IKE table.")
    if d.get("gov"):
        g = d["gov"]
        add("gov_in_from_chrome_list_pct", g["fromCruxPct"], "Share of .gov.in names that came from the Chrome UX Report list.")
        add("gov_in_cert_log_only", g["certLogOnly"], ".gov.in names found only in certificate logs and passive DNS.")
        add("gov_in_chrome_list_only_responded", g["cruxOnly"]["n"], ".gov.in hosts on the Chrome UX Report list alone that responded.")
        add("gov_in_chrome_list_only_post_quantum_pct", g["cruxOnly"]["pqPct"], "Their post-quantum share.")
    bz = d["business"]
    add("financial_websites_tested", bz.get("websites"), "Financial-services and telecom websites tested.")
    add("financial_websites_responded", bz.get("responded"), "Of those, how many responded.")
    return rows


def kex(d: dict) -> list[dict]:
    return [
        {"asset_key": k["key"], "asset": k["label"], "responded": k["n"], "post_quantum": k["pq"], "post_quantum_pct": pct_if(k["pqPct"], k["n"]), "basis": k["basis"]}
        for k in d["kex"]
    ]


def https_servers(d: dict) -> list[dict]:
    h, w = d["https"], d["world"]
    cdn_names = ", ".join(h["cdn"]["names"])
    return [
        {"group": "all", "label": "All HTTPS servers", "servers": h["n"], "post_quantum": h["pq"], "post_quantum_pct": h["pqPct"], "world_post_quantum_pct": w["httpsPqPct"]},
        {"group": "cdn_edges", "label": f"CDN edges ({cdn_names})", "servers": h["cdn"]["n"], "post_quantum": h["cdn"]["pq"], "post_quantum_pct": h["cdn"]["pqPct"]},
        {"group": "self_managed", "label": "nginx, Apache httpd and IIS servers", "servers": h["self"]["n"], "post_quantum": h["self"]["pq"], "post_quantum_pct": h["self"]["pqPct"], "world_post_quantum_pct": w["selfPqPct"]},
        {"group": "kubernetes_api", "label": "Kubernetes API servers", "servers": h["k8s"]["n"], "post_quantum_pct": h["k8s"]["pqPct"]},
    ]


def websites(d: dict) -> list[dict]:
    c = d["crux"]
    rows = []
    for x in d.get("countries") or []:
        rows.append(
            {
                "scope": x["name"],
                "chrome_ux_report_month": c["month"],
                "tested": x["crux"]["attempted"],
                "responded": x["crux"]["n"],
                "didnt_respond": x["crux"]["attempted"] - x["crux"]["n"],
                "post_quantum_pct": pct_if(x["crux"]["pqPct"], x["crux"]["n"]),
                "no_tls13_pct": pct_if(x["crux"]["noTls13Pct"], x["crux"]["n"]),
                "top_1k_post_quantum_pct": x["crux"]["top1kPct"],
            }
        )
    rows.append(
        {
            "scope": d["name"],
            "chrome_ux_report_month": c["month"],
            "tested": c["attempted"],
            "responded": c["n"],
            "didnt_respond": c["attempted"] - c["n"],
            "timed_out": c["timeouts"],
            "post_quantum": c["pq"],
            "post_quantum_pct": c["pqPct"],
            "classical_pct": c["classicalPct"],
            "no_tls13_pct": c["noTls13Pct"],
            "post_quantum_only_capable": c["pqCapable"],
        }
    )
    return rows


def buckets(d: dict) -> list[dict]:
    return [
        {"band": x["label"], "rank_from": x["from"], "rank_to": x["rank"], "responded": x["n"], "post_quantum_pct": pct_if(x["pqPct"], x["n"]), "no_tls13_pct": pct_if(x["noTls13Pct"], x["n"])}
        for x in d["crux"].get("buckets") or []
    ]


def line(key, label, view, v):
    return {
        "sector_key": key,
        "sector": label,
        "view": view,
        "tested": v["attempted"],
        "responded": v["n"],
        "didnt_respond": v["noAnswer"],
        "post_quantum": v["pq"],
        "classical": v["classical"],
        "no_tls13": v["noTls13"],
        "post_quantum_pct": pct_if(v["pqPct"], v["n"]),
        "classical_pct": pct_if(v["classicalPct"], v["n"]),
        "no_tls13_pct": pct_if(v["noTls13Pct"], v["n"]),
    }


def sectors(d: dict) -> list[dict]:
    rows = []
    if d.get("sectorsAll"):
        labels = {"gov": ("Government hostnames", "every_hostname"), "bank": ("Bank websites", "per_bank"), "edu": ("University and education hostnames", "every_hostname")}
        for k, v in d["sectorsAll"].items():
            rows.append(
                {
                    "sector_key": k,
                    "sector": labels[k][0],
                    "view": labels[k][1],
                    "tested": v["attempted"],
                    "responded": v["n"],
                    "didnt_respond": v["attempted"] - v["n"],
                    "timed_out": v["timeouts"],
                    "post_quantum": v["pq"],
                    "post_quantum_pct": pct_if(v["pqPct"], v["n"]),
                }
            )
        return rows
    for s in d["sectors"]:
        if d["sectorUnit"] == "hostname":
            rows.append(line(s["key"], s["label"], "every_hostname", s))
            continue
        rows.append(line(s["key"], s["label"], "per_bank" if s["key"] == "bank" else "per_domain", s))
        if s.get("hosts"):
            rows.append(line(s["key"], s["label"], "every_hostname", s["hosts"]))
    return rows


def countries(d: dict) -> list[dict]:
    rows = []
    for c in d.get("countries") or []:
        h, g, e, bk, s = c["https"], c["gov"], c["edu"], c["bank"], c["ssh"]
        rows.append(
            {
                "country_code": c["cc"],
                "country": c["name"],
                "https_servers": h["n"],
                "https_post_quantum": h["pq"],
                "https_post_quantum_pct": h["pqPct"],
                "cdn_edges": h["cdnN"],
                "cdn_edges_post_quantum": h["cdnPq"] if h["cdnN"] >= MIN_N else None,
                "self_managed": h["selfN"],
                "self_managed_post_quantum": h["selfPq"] if h["selfN"] >= MIN_N else None,
                "websites_tested": c["crux"]["attempted"],
                "websites_responded": c["crux"]["n"],
                "websites_post_quantum_pct": pct_if(c["crux"]["pqPct"], c["crux"]["n"]),
                "gov_tested": g["attempted"],
                "gov_responded": g["n"],
                "gov_responded_pct": g["respondedPct"],
                "gov_timed_out": g["timeouts"],
                "gov_post_quantum": g["pq"],
                "gov_post_quantum_pct": pct_if(g["pqPct"], g["n"]),
                "edu_responded": e["n"],
                "edu_post_quantum": e["pq"],
                "edu_post_quantum_pct": pct_if(e["pqPct"], e["n"]),
                "bank_responded": bk["n"],
                "bank_post_quantum": bk["pq"],
                "ssh_servers": s["n"],
                "ssh_post_quantum": s["pq"],
                "ssh_post_quantum_pct": s["pqPct"],
                "ssh_mlkem_pct": s["mlkemPct"],
                "ssh_openssh_share_pct": s["opensshShare"],
                "ssh_openssh_post_quantum_pct": s["opensshPqPct"],
                "tls_services": c["tls"],
                "tls10": c["tls10"],
                "tls10_pct": c["tls10Pct"],
                "sslv3": c["sslv3"],
                "rsa1024": c["rsa1024"],
                "sha1_certificates": c["sha1"],
                "expired_certificates": c["expired"],
                "end_of_life": c["eol"],
            }
        )
    return rows


def banks(d: dict) -> list[dict]:
    if d.get("bankCoverage"):
        names = {c["cc"]: c["name"] for c in d["countries"]}
        bank_by_cc = {x["cc"]: x for x in d["business"]["banks"]}
        rows = []
        for x in d["bankCoverage"]["rows"]:
            bk = bank_by_cc[x["cc"]]
            assert bk["n"] == x["counted"], x["cc"]
            rows.append(
                {
                    "scope": names[x["cc"]],
                    "register": x["register"],
                    "group_domain_only": x["groupOnly"],
                    "no_domain": x["noDomain"],
                    "other_country": x["otherCountry"],
                    "no_response": x["noResponse"],
                    "responded": bk["n"],
                    "post_quantum": bk["pq"],
                }
            )
        rows.append({"scope": d["name"], "register": d["bankCoverage"]["register"], "own_domain_tested": d["bankCoverage"]["tested"]})
        return rows
    if d.get("bankWeight"):
        bh, bw = d["business"]["bankHosts"], d["bankWeight"]
        return [
            {
                "scope": d["name"],
                "register_name": ".bank.in namespace",
                "hostnames": bh["hostnames"],
                "responded": bh["n"],
                "post_quantum_pct": pct_if(bh["pqPct"], bh["n"]),
                "domains_reached": bw["domainsReached"],
                "hostnames_per_domain": bw["perDomain"],
                "max_hostnames_per_domain": bw["maxPerDomain"],
            }
        ]
    sb, bk = d["sectorDefs"]["banks"], d["business"]["bank"]
    return [
        {
            "scope": d["name"],
            "register": sb["register"],
            "register_name": bk["registerName"].removeprefix("the "),
            "own_domain_tested": bk["tested"],
            "own_domains": sb["ownDomains"],
            "group_domain_only": sb["sharedOnly"],
            "no_domain": sb["noDomain"],
            "responded": bk["n"],
            "post_quantum": bk["pq"],
            "post_quantum_pct": pct_if(bk["pqPct"], bk["n"]),
            "no_tls13": bk["noTls13"],
            "no_tls13_pct": pct_if(bk["noTls13Pct"], bk["n"]),
            "dnssec_domains": bk["dns"]["n"],
            "dnssec_signed": bk["dns"]["signed"],
            "dnssec_signed_pct": pct_if(bk["dns"]["signedPct"], bk["dns"]["n"]),
        }
    ]


WHY = {"blocked": "register blocked", "not read": "no register read", "no sites": "register lists no websites"}


def biz_cell(c: dict, base: dict) -> dict:
    reg = c.get("register") or {}
    dns = c.get("dns") or {}
    ok, low = bool(c.get("ok")), bool(c.get("low"))
    has = c.get("websites") is not None
    row = dict(base)
    row.update(
        {
            "firms_on_register": reg.get("onRegister"),
            "own_domain": reg.get("ownDomain"),
            "no_domain": reg.get("noDomain"),
            "group_domain_only": reg.get("groupDomainOnly"),
            "domain_not_confirmed": reg.get("domainNotConfirmed"),
            "already_tested_as_bank": reg.get("measuredAsBank"),
            "not_operating": reg.get("notOperating"),
            "in_scope": c.get("inScope"),
            "websites_tested": c.get("websites"),
            "responded": c.get("n"),
            "didnt_respond": (c["attempted"] - c["n"]) if has else None,
            "post_quantum": c.get("pq"),
            "post_quantum_pct": c.get("pqPct") if ok else None,
            "no_tls13": c.get("noTls13"),
            "no_tls13_pct": c.get("noTls13Pct") if ok else None,
            "dnssec_domains": dns.get("n"),
            "dnssec_signed": dns.get("signed"),
            "dnssec_signed_pct": dns.get("signedPct") if (dns.get("n") or 0) >= MIN_N and not low else None,
            "low_coverage": b(low) if has else None,
            "share_shown": b(ok) if has else None,
        }
    )
    return row


def financial(d: dict) -> list[dict]:
    rows = []
    bz = d["business"]
    if bz.get("matrix"):
        for m in bz["matrix"]:
            for c in m["cells"]:
                why = c.get("why")
                base = {
                    "country_code": c["cc"],
                    "category_key": m["key"],
                    "category": m["label"],
                    "tested_status": {"blocked": "not_tested", "not read": "not_tested", "no sites": "no_websites"}.get(why, "tested"),
                    "note": WHY.get(why) if why else None,
                }
                rows.append(biz_cell(c, base))
        return rows
    for c in bz["cats"]:
        base = {
            "category_key": c["key"],
            "category": c["label"],
            "tested_status": "tested" if c["state"] == "measured" else "not_tested",
            "note": c.get("note"),
            "register_source": c.get("registers"),
        }
        rows.append(biz_cell(c, base) if c["state"] == "measured" else base)
    return rows


def pooled(d: dict) -> list[dict]:
    bz = d["business"]
    rows = []
    for p in bz.get("pooled") or []:
        rows.append(
            {
                "category_key": p["key"],
                "category": p["label"],
                "countries": " ".join(p["ccs"]),
                "tested": p["attempted"],
                "responded": p["n"],
                "post_quantum": p["pq"],
                "post_quantum_pct": pct_if(p["pqPct"], p["n"]),
                "largest_country": p["top"],
                "largest_country_responded": p["topN"],
            }
        )
    f = bz.get("financial")
    if f:
        rows.append(
            {
                "category_key": "all_financial",
                "category": "All financial categories" + (" (registers covered well)" if d["slug"] == "middle-east" else ""),
                "countries": " ".join(f["ccs"]) if f.get("ccs") else None,
                "tested": f.get("attempted"),
                "responded": f["n"],
                "post_quantum": f["pq"],
                "post_quantum_pct": pct_if(f["pqPct"], f["n"]),
                "largest_country": f.get("top"),
                "largest_country_responded": f.get("topN"),
            }
        )
    return rows


def ssh(d: dict) -> list[dict]:
    s = d["ssh"]
    me = d["slug"] == "middle-east"
    rows = [
        {
            "scope": "all_servers",
            "servers": s["n"],
            "post_quantum": s["pq"],
            "post_quantum_pct": s["pqPct"],
            "mlkem": s["mlkem"],
            "mlkem_pct": s["mlkemPct"],
            "host_keys": s["hostKeys"],
        }
    ]
    for x in s.get("sectors") or []:
        small = x["n"] < MIN_N
        hide_counts = small and me  # the regional page shows a dash, not counts
        rows.append(
            {
                "scope": x["label"],
                "tested": x.get("tested"),
                "servers": x["n"],
                "post_quantum": None if hide_counts else x.get("pq"),
                "post_quantum_pct": None if small else x["pqPct"],
                "mlkem": None if hide_counts else x.get("mlkem"),
                "mlkem_pct": None if small else x["mlkemPct"],
                "sha1_kex": None if hide_counts else x.get("sha1"),
                "sha1_kex_pct": None if small else x["sha1Pct"],
            }
        )
    return rows


def ike(d: dict) -> list[dict]:
    i = d["ike"]

    def r(x):
        return {
            "sector": x["label"],
            "hostnames_tested": x["tested"],
            "responded": x["responded"],
            "support_read": x["answered"],
            "support_unknown": x["undetermined"],
            "post_quantum": x["pq"],
            "classical_ikev2": x["classical"],
            "ikev1_only": x["ikev1"],
        }

    rows = [r(x) for x in i["rows"]]
    for n in i["none"]:
        rows.append({"sector": n["label"].capitalize() + " (no gateway responded)", "hostnames_tested": n["probed"], "responded": 0})
    rows.append(r(i["all"]))
    return rows


def dnssec(d: dict) -> list[dict]:
    return [
        {
            "scope": x["label"],
            "domains": x["n"],
            "signed": x["signed"],
            "signed_pct": pct_if(x["signedPct"], x["n"]),
            "most_common_algorithm": x["alg"],
            "most_common_algorithm_pct": x["algPct"],
        }
        for x in d["dns"]
    ]


def certs(d: dict) -> list[dict]:
    return [{"asset": a["label"], "count": a["n"], "algorithms": a["algo"], "post_quantum": 0} for a in d["auth"]]


def cert_keys(d: dict) -> list[dict]:
    h, c = d["https"], d["crux"]
    rows = [
        {"scope": "HTTPS servers (Shodan)", "responded": h["certs"], "rsa_keys": h["certRsa"], "ec_keys": h["certEc"]},
        {
            "scope": "Websites people use (Chrome UX Report scan)",
            "responded": c["n"],
            "ecdsa_pct": c["certKeys"]["ecdsa"],
            "rsa2048_pct": c["certKeys"]["rsa2048"],
            "rsa3072_plus_pct": c["certKeys"]["rsa3072"],
        },
    ]
    for s in d.get("sectors") or []:
        ok = s["n"] >= MIN_N
        k = s["certKeys"]
        rows.append(
            {
                "scope": s.get("certLabel") or s["label"],
                "responded": s["n"],
                "ecdsa_pct": k["ecdsa"] if ok else None,
                "rsa2048_pct": k["rsa2048"] if ok else None,
                "rsa3072_plus_pct": k["rsa3072"] if ok else None,
                "rsa1024_or_less_pct": k["rsa1024"] if ok else None,
            }
        )
    return rows


def providers(d: dict) -> list[dict]:
    p = d["providers"]
    rows = [{"provider": x["name"], "https_servers": x["n"], "post_quantum_pct": x["pqPct"], "global_provider": b(x.get("global")), "charted": "true"} for x in p["rows"]]
    rows += [{"provider": x["name"], "https_servers": x["n"], "charted": "false", "below_pct": x["below"]} for x in p.get("unread") or []]
    return rows


def software(d: dict) -> list[dict]:
    s = d.get("software")
    if not s:
        return []
    rows = [{"software": x["name"], "https_servers": x["n"], "post_quantum_pct": x["pqPct"], "charted": "true"} for x in s["rows"]]
    rows += [{"software": x["name"], "https_servers": x["n"], "charted": "false", "below_pct": x["below"]} for x in s.get("unread") or []]
    return rows


def places(d: dict) -> list[dict]:
    p = d.get("places")
    if not p:
        return []
    return [{"kind": p["kind"], "location": x["name"], "https_servers": x["n"], "post_quantum_pct": x["pqPct"]} for x in p["rows"]]


def weak(d: dict) -> list[dict]:
    return [{"group": g["group"], "issue": it["label"], "services": it["n"], "why": it["why"]} for g in d["weak"]["groups"] for it in g["items"]]


def services(d: dict) -> list[dict]:
    s = d["services"]
    rows = [{"kind": "plaintext", "service": x["service"], "group": x["group"], "exposed": x["exposed"], "affected": x["bad"], "why": x["why"]} for x in s["plain"]]
    rows += [{"kind": "legacy_tls", "service": x["service"], "group": x["group"], "exposed": x["exposed"], "affected": x["legacy"]} for x in s["legacy"]]
    return rows


# ───────────────────────── regulation ─────────────────────────

EU = "European Union"


def regulation(d: dict, sources: dict) -> list[dict]:
    r = d["regulation"]
    name = d["name"]
    combined = bool(r.get("forceAndDate"))
    rows = []
    for kind in ("pq", "general"):
        for x in r[kind]:
            if "status" in x:  # Middle East: confirmed or announced, per country
                status = "confirmed" if x["status"].startswith("Binding") else "reported_not_confirmed"
            else:
                status = "confirmed" if x.get("counted", True) else "confirmed_not_counted"
            unofficial = x.get("unofficial")
            rows.append(
                {
                    "country": x.get("country") or (EU if x.get("eu") else name),
                    "authority": x["authority"] or None,
                    "instrument": x["instrument"],
                    "applies_to": x["appliesTo"],
                    "what_it_asks": x["asks"],
                    "force": None if combined else x["force"],
                    "deadlines": x["when"],
                    "pq_specific": "yes" if kind == "pq" else "no",
                    "eu_level": "yes" if x.get("eu") else "no",
                    "status": status,
                    "text_read_from": None if unofficial is None else ("mirror" if unofficial else "official"),
                    "source_url": sources.get(x["id"]),
                }
            )
    for t in r.get("notConfirmed") or []:
        rows.append({"country": name, "instrument": t[0].upper() + t[1:], "pq_specific": "yes", "eu_level": "no", "status": "reported_not_confirmed"})
    for n in r.get("none") or []:
        rows.append({"country": n["country"], "instrument": n["found"], "pq_specific": "no", "eu_level": "no", "status": "no_pq_instrument_found"})
    return rows


def write_regulation(slug: str, rows: list[dict]) -> None:
    REG.mkdir(exist_ok=True)
    cols = list(REG_COLUMNS)
    with open(REG / f"{slug}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow(["" if r.get(c) is None else r[c] for c in cols])


# ───────────────────────── README for data/ ─────────────────────────


def data_readme(present: dict[str, list[str]]) -> str:
    out = [
        "# Data dictionary",
        "",
        "Every table is published twice, as `<table>.csv` and `<table>.json` (an array of row objects with the same keys). "
        "Each file in `data/<edition>/` matches the figures on the edition's live page at "
        "`https://o3.security/quantum-exposure-index/<edition>`. `scripts/export_editions.py` writes them from the published edition data behind those pages.",
        "",
        "Conventions:",
        "",
        "- Shares (`*_pct`) are percentages rounded to one decimal, as published. We never recompute them.",
        "- An empty cell means the figure isn't published. Most often the base is under 30 responses, where the pages give a count instead of a share; "
        "or, for financial firms, we could test fewer than a quarter of a register's operating firms.",
        "- \"Responded\" means the host completed a handshake. Hosts that refused or timed out, even after a slow re-test, are left out of every share and never counted as classical.",
        "- A column that would be empty for every row of an edition is left out of that edition's file.",
        "- No organisation we tested is named anywhere in this repository. Hosting providers, cities and regulators may be.",
        "",
        "Which tables each edition has:",
        "",
        "| Table | " + " | ".join(SLUGS) + " |",
        "|---|" + "---|" * len(SLUGS),
    ]
    for t in TABLES:
        out.append(f"| `{t}` | " + " | ".join("yes" if t in present[s] else "" for s in SLUGS) + " |")
    out.append("")
    for t, (about, cols) in TABLES.items():
        out += [f"## `{t}`", "", about, "", "| Column | Meaning |", "|---|---|"]
        out += [f"| `{c}` | {m} |" for c, m in cols.items()]
        out.append("")
    out += [
        "## `regulation/<edition>.csv`",
        "",
        "The instruments each page lists, in the page's own words. An instrument is listed as confirmed only if we read its text or an official summary of it, "
        "and its force is given only as far as that text supports. Absence means we found nothing, not that nothing exists.",
        "",
        "| Column | Meaning |",
        "|---|---|",
    ]
    out += [f"| `{c}` | {m} |" for c, m in REG_COLUMNS.items()]
    out.append("")
    return "\n".join(out)


BUILDERS = [
    ("summary", summary),
    ("key_exchange_overview", kex),
    ("https_servers", https_servers),
    ("websites_people_use", websites),
    ("websites_by_popularity", buckets),
    ("sectors", sectors),
    ("countries", countries),
    ("banks_coverage", banks),
    ("financial_services", financial),
    ("financial_services_pooled", pooled),
    ("ssh", ssh),
    ("vpn_ike", ike),
    ("dnssec", dnssec),
    ("certificates", certs),
    ("certificate_key_types", cert_keys),
    ("hosting_providers", providers),
    ("server_software", software),
    ("locations", places),
    ("weak_protocols", weak),
    ("exposed_services", services),
]


def main() -> None:
    ap = argparse.ArgumentParser(description="Regenerate data/ and regulation/ from the published edition data.")
    ap.add_argument("--editions", type=Path, required=True, help="folder with the published <slug>.json edition files")
    src = ap.parse_args().editions
    sources = json.loads((ROOT / "scripts" / "regulation_sources.json").read_text(encoding="utf-8"))
    present: dict[str, list[str]] = {}
    for slug in SLUGS:
        d = json.loads((src / f"{slug}.json").read_text(encoding="utf-8"))
        assert d["slug"] == slug
        present[slug] = []
        out = DATA / slug
        if out.exists():
            for f in out.iterdir():
                f.unlink()
        for name, fn in BUILDERS:
            rows = fn(d)
            if rows:
                write_table(slug, name, rows)
                present[slug].append(name)
        write_regulation(slug, regulation(d, sources))
    (DATA / "README.md").write_text(data_readme(present), encoding="utf-8")
    n = sum(len(v) for v in present.values())
    print(f"wrote {n} tables (CSV + JSON) for {len(SLUGS)} editions, and {len(SLUGS)} regulation files")


if __name__ == "__main__":
    main()
