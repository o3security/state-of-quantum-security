# Method and limitations

This is the method behind every figure in `data/` and `regulation/`. Each report closes with the same section in its own words; where an edition differs, we say so below.

We want to know one thing about each country: how much of the cryptography people and organisations rely on would a large quantum computer break, and how much has already moved to post-quantum algorithms. We answer it from two sources. Shodan's internet-wide scan data shows the servers hosted in a country. Our own scans show the websites people there actually use, and the government, bank, education and financial-firm sites they depend on.

## Servers in each country (Shodan)

All Shodan figures come from its count API with a country filter, as of the date in each edition's `summary.csv` (6 December 2026 for India, 7 December for the other editions). We excluded hosts Shodan tags as honeypots. We queried aggregate counts only and never collected a list of hosts, so every Shodan figure counts services (an IP address and port), not organisations.

- **HTTPS.** A server counts as post-quantum when Shodan's TLS 1.3 handshake negotiated a post-quantum hybrid (its `pqc` tag). For other TLS services Shodan doesn't test post-quantum groups, so we count only those that negotiated TLS 1.2 or older, which can't use one.
- **SSH.** Support comes from the key-exchange list each server sends, which Shodan stores in full. A server counts if the list includes sntrup761x25519 or mlkem768x25519; the base is servers whose banner carries the list. We didn't use version banners, because distributions backport and disable algorithms.
- **Where a server is.** Shodan scans by IP address, mostly without a hostname, and places hosts by IP geolocation. A CDN edge or shared host therefore answers with its default configuration, and a site's own settings may differ. Organisation, city and cloud labels are Shodan's. A cloud provider's label covers its customers' servers as well as its own, which is why providers are named and their customers never are.
- **Cut-off.** Shodan's summary drops values below a cut-off. A provider or product whose post-quantum count falls under it is listed with `charted = false` and the share it is known to be under.

The world comparison figures come from our global Quantum Exposure Index, built the same way on 5 December 2026.

## Our scans

**Websites people use.** The Chrome UX Report top list for the country, October 2026; `websites_people_use.csv` gives how many hosts each list held. For the Middle East we merged the ten countries' lists; a host counts for every country whose list holds it.

**Government, banks and education.** Hostnames come from public certificate-transparency logs, passive DNS and the Chrome UX Report list. Registered domains follow the Public Suffix List. A domain on an explicit list, such as a bank register or a university list, counts in that sector even inside a government namespace, so a state-owned bank on a government domain counts as a bank. Military domains were not collected.

The headline unit differs by edition, and that matters when you compare them:

| Edition | Government | Education | Banks | Unit |
|---|---|---|---|---|
| Brazil | every registered domain under gov.br, federal, state and municipal | every registered domain under edu.br, schools included, plus the universities in the 2024 higher-education census | central bank register | one main website per domain or bank, plus every hostname as a second view |
| Belgium | 117 listed federal, regional and community bodies and the provinces, no municipalities | 69 higher-education institutions, no schools | central bank's list of credit institutions | one main website per body or bank, plus every hostname |
| Australia | every registered domain under gov.au, federal, state and local | every registered domain under edu.au, schools included | prudential regulator's register of deposit-taking institutions | one main website per domain or bank, plus every hostname |
| Singapore | every registered domain under gov.sg | every registered domain under edu.sg, schools included | central bank's register of licensed banks | one main website per domain or bank, plus every hostname |
| India | .gov.in and .nic.in | .ac.in, .edu.in and .res.in | .bank.in | every hostname |
| Middle East | each country's government namespace | each country's education namespace | the ten central banks' registers | every government and education hostname; one website per bank |

One site per domain means a ministry with hundreds of hostnames weighs the same as a small municipality or school. Counting every hostname instead lets large organisations weigh more; in India that is why the bank figure describes hostnames, not banks (about five per bank domain, and up to 334 for one).

A bank is in the bank figure only if it has a website on a domain of its own. Banks that use only a global group domain are left out, because that domain says nothing about the bank's local systems; `banks_coverage.csv` gives the count.

**Financial firms and telecom.** Each firm comes from its regulator's own register, and each telecom operator from the telecom regulator's licence list or, where we found none, from the operators' own sites. `register_source` names each register and its date. On 8 December 2026 we tested one main website per firm, on its own domain (www, else the bare domain), after checking that the homepage names the firm. Parked pages and pages naming another firm were dropped. Firms of one group on one domain count once, and a domain we had already tested as a bank stays with the banks. Where a register was blocked from abroad or couldn't be read, the table says so.

**TLS.** One browser-like TLS 1.3 handshake on port 443 offering X25519MLKEM768, X25519, P-256 and P-384. If the server chose a classical group, one more handshake offering only post-quantum hybrids, which tells us whether it could have used one. Certificate checks were recorded, not enforced.

**SSH.** A connection to port 22 that reads the server's identification and key-exchange offer. No key exchange is completed and no login is attempted.

**IKE (VPN gateways).** On UDP 500, one IKEv2 IKE_SA_INIT offering classical groups, then one offering ML-KEM-768 as an additional key exchange (RFC 9370, with the intermediate exchange of RFC 9242). If IKEv2 was refused, one IKEv1 offer. No authentication was attempted. Gateways that responded but rejected both offers are reported as `support_unknown`, never as classical.

**DNS.** DNSKEY and DS lookups for each registered domain.

## Where the scans ran from, and what was left out

The scans ran in December 2026 from our own infrastructure outside each country (for India and the Middle East, from a cloud region in India), with the input shuffled so that no provider received concentrated load. Hosts resolving to private or reserved addresses were skipped before any packet was sent.

Hosts that refused the connection or timed out were re-tested at a low rate with long timeouts through public resolvers, and a success replaced the first result. Hosts that still failed are reported as `didnt_respond` beside each figure and are never counted as classical. In India, connections from the cloud region to the National Informatics Centre's networks timed out, so the government hosts that failed there were re-tested from an Indian fixed-line connection; SSH and IKE were not re-tested, so their India figures exclude .nic.in.

A vantage point outside the country can be filtered where a local one is not, and a host can answer differently from another network or at another time. Where a sector has many hosts that didn't respond, the shares lean towards hosts behind global CDNs, which still answer. We say so beside the figures where it matters most (Bahrain's and Singapore's government sites, for example).

We count only what we could see. Where post-quantum status can't be established from outside, such as database encryption, TLS 1.3 services other than HTTPS, or gateways that didn't respond, the systems are left out rather than estimated. A website is an organisation's public face, not its core systems: payment networks, trading platforms and telecom cores can't be seen from the internet.

## Thresholds

- **30 responses.** Where fewer than 30 hosts responded, the pages give a count ("11 of 17"), not a percentage. The files follow the pages: the count is there and the `*_pct` cell is empty.
- **A quarter of a register.** Where we could test websites for fewer than a quarter of a register's operating firms, the category is marked `low_coverage = true` and shown as counts only. It is not representative of that category.

## Regulation

Each edition's regulation table was researched from primary documents in December 2026 (India: from the India file of the regulatory tracker we operate, reviewed on 4 December 2026, and the primary documents it cites; the Middle East in English and Arabic). An instrument is listed as confirmed only if we read its text, or an official summary of it, and we give its force only as far as that text supports. Instruments known only from news reports, or whose text we couldn't read, are marked `reported_not_confirmed`. Where we read a text only from an unofficial copy, `text_read_from` says `mirror`. Absence means we found nothing, not that nothing exists.

`source_url` links to the authority's own page or document. It is empty where we read only a mirror or news coverage.

## What is never in this repository

No organisation we tested is named, here or in the reports. We publish aggregates only: no hostname, IP address, certificate or per-site result. Hosting providers, server software, cities and regulators are named, as they are on the pages.

## How the files are produced

`scripts/export_editions.py` writes every CSV and JSON file from the edition data the live pages are built from, copying each figure as published. It never recomputes a share; the only arithmetic is "tested minus responded", which the pages print the same way. `scripts/check_no_identifiers.py` then checks every CSV, JSON and Markdown file for hostnames, e-mail addresses, key-like strings, local paths and the names of the organisations on our research lists, and fails if it finds any.
