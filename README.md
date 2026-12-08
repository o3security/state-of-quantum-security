# The State of Quantum Security 2026

Reports and data from O3 Security's 2026 study of how ready the internet is for post-quantum cryptography, country by country: Brazil, Belgium, Australia, Singapore, India and ten countries of the Middle East, plus the global report.

We tested the websites people in each country use most, the main websites of government bodies, banks, universities and licensed financial firms, and their SSH servers, VPN gateways and DNS. We set that against Shodan's scan data for every server hosted in the country, and read what each country's regulators now require. One result holds in every edition: no certificate, SSH host key or DNSSEC signature we saw uses a post-quantum algorithm, and no VPN gateway that completed our IKE test chose post-quantum key exchange. Where post-quantum key exchange has arrived, on websites and SSH servers, it mostly came with a default that a CDN, a cloud provider or OpenSSH switched on.

## The editions

| Edition | Live page | Report | Data | Regulation |
|---|---|---|---|---|
| Brazil | [page](https://o3.security/quantum-exposure-index/brazil) | [English](reports/the-state-of-quantum-security-brazil-2026.pdf), [Português](reports/the-state-of-quantum-security-brazil-2026-pt.pdf) | [data/brazil](data/brazil) | [regulation/brazil.csv](regulation/brazil.csv) |
| Belgium | [page](https://o3.security/quantum-exposure-index/belgium) | [English](reports/the-state-of-quantum-security-belgium-2026.pdf) | [data/belgium](data/belgium) | [regulation/belgium.csv](regulation/belgium.csv) |
| Australia | [page](https://o3.security/quantum-exposure-index/australia) | [English](reports/the-state-of-quantum-security-australia-2026.pdf) | [data/australia](data/australia) | [regulation/australia.csv](regulation/australia.csv) |
| Singapore | [page](https://o3.security/quantum-exposure-index/singapore) | [English](reports/the-state-of-quantum-security-singapore-2026.pdf) | [data/singapore](data/singapore) | [regulation/singapore.csv](regulation/singapore.csv) |
| India | [page](https://o3.security/quantum-exposure-index/india) | [English](reports/the-state-of-quantum-security-india-2026.pdf) | [data/india](data/india) | [regulation/india.csv](regulation/india.csv) |
| Middle East | [page](https://o3.security/quantum-exposure-index/middle-east) | [English](reports/the-state-of-quantum-security-middle-east-2026.pdf), [العربية](reports/the-state-of-quantum-security-middle-east-2026-ar.pdf) | [data/middle-east](data/middle-east) | [regulation/middle-east.csv](regulation/middle-east.csv) |
| Global | [Quantum Exposure Index](https://o3.security/quantum-exposure-index) | [English](reports/the-state-of-quantum-security-2026.pdf) | | |

The PDFs are byte-for-byte the files you download from each edition's page, for example [the Brazil report](https://o3.security/reports/the-state-of-quantum-security-brazil-2026.pdf).

## Key findings

**Brazil.** Brazil's banks are well ahead of its government: about three in four bank websites that responded (75.3%, 70 of 93) accept post-quantum key exchange, against just over a third of government websites (35.3%, one site per domain). Brazil's HTTPS servers are ahead of the world, 57.4% against 38.7%, but much of that is one provider: Amazon's networks outside AWS host 35.9% of them, and without those the share falls to 34.8%. ICP-Brasil now permits ML-DSA and ML-KEM, yet neither post-quantum instrument we confirmed sets a date.

**Belgium.** Belgian public bodies trail the web their citizens use. Only 26.7% of the government websites that responded accept post-quantum key exchange, against 62.7% of the sites people in Belgium visit most, and servers that organisations run themselves are at 11.7%. None of the eight post-quantum instruments we confirmed binds anyone. The firmest dates are recommendations: the EU's coordinated roadmap (the end of 2026, 2030 and 2035) and BIPT's communication to telecom operators (an inventory and risk analysis in 2027, migration plans in 2028).

**Australia.** Australian government and education sites are close behind the popular web: 72.1% of government websites and 75.3% of education websites that responded accept post-quantum key exchange, against 80.3% of the sites people visit most. Self-managed nginx, Apache and IIS servers are at 14.0%. The 2025 Protective Security Policy Framework made post-quantum algorithms mandatory for federal agencies' new cryptographic purchases, the one binding rule among the five post-quantum instruments we confirmed; we couldn't confirm whether the 2026 release keeps it.

**Singapore.** Singapore's government websites are the furthest along of any sector in any edition we published: 89.1% of those that responded accept post-quantum key exchange, against 72.6% of the sites people in Singapore visit most. Many didn't respond to us from abroad, though (315 of 775). Every post-quantum instrument we confirmed is guidance or a consultation, but the dates are specific: CSA asks critical information infrastructure owners to plan by 31 March 2027 and migrate by the end of 2031, and MAS has proposed dates for the financial sector.

**India.** India's government sites are furthest behind. Just 8.4% of .gov.in hostnames that responded accept post-quantum key exchange, and 2.2% on .nic.in, while 71.3% of the sites people in India visit most already do. Regulators have started with inventories: IRDAI makes insurers keep an up-to-date cryptographic inventory, and DST's roadmap asks critical infrastructure to finish migrating by the end of 2029.

**Middle East.** Across the ten countries, 37.1% of the government hostnames that responded accept post-quantum key exchange, from 72.2% in Bahrain (where only 22.1% responded) down to 16.5% in Egypt. Bank websites split exactly in half, 94 of 188. Saudi Arabia and Kuwait are the two countries with a binding post-quantum rule we could confirm, and SAMA wants inventory procedures in place by the end of 2026.

## What's in this repository

```
reports/          the published PDFs: six editions, two translations, the global report
data/<edition>/   one CSV and one JSON file per table; data/README.md documents every column
regulation/       the regulation table each page publishes, one CSV per edition
scripts/          export_editions.py rebuilds data/ and regulation/; check_no_identifiers.py is the leak gate
METHODOLOGY.md    how we tested, what we left out and why
```

The tables cover the websites people use (overall and by popularity), government, banks and education (a headline figure per organisation and a view across every hostname, with how many didn't respond), bank register coverage, financial services and telecom by category, SSH, VPN gateways, DNSSEC, certificates, hosting providers, server software and weak protocols.

Every figure matches the live page for its edition. Where a page gives a count instead of a percentage, because fewer than 30 hosts responded or we could test only a small part of a register, the files leave the percentage empty too.

No organisation we tested is named anywhere here. Hosting providers and regulators are, as they are on the pages.

## Rebuilding the files

```
python3 scripts/export_editions.py --editions <folder with the six edition files>
python3 scripts/check_no_identifiers.py
```

The export reads only the edition data the live pages are built from, plus `scripts/regulation_sources.json`, which adds each regulation row's official source link. The leak gate fails on any hostname other than o3.security, any e-mail address, key-like string or local path, and, given `--research` folders, any name from the research lists behind the study. We run it with those lists before every release.

## How to cite

> O3 Security, "The State of Quantum Security 2026", version 2026.12, 8 December 2026. https://o3.security/quantum-exposure-index

For one edition, cite its page, for example `https://o3.security/quantum-exposure-index/brazil`. Machine-readable metadata is in [CITATION.cff](CITATION.cff).

Corrections are welcome through https://o3.security/contact-us.

## Licence

Data, reports and documentation are released under [Creative Commons Attribution 4.0 International](LICENSE) (CC BY 4.0). You may share and adapt them for any purpose, commercial included, as long as you credit O3 Security and link to the licence. `scripts/public_suffix_list.dat` is the ICANN section of the Mozilla Public Suffix List, under the Mozilla Public License 2.0.

## What these files don't cover

These files cover only what can be tested from the internet, and much of that is served by CDNs and cloud providers that set the defaults. Code, cloud accounts, internal load balancers, VPN gateways and HSMs can't be seen from outside, and those are the systems that usually take longest to change.

O3 Security is a software supply chain security company, and post-quantum readiness is one of its main focus areas. We build the full inventory of where an organisation relies on quantum-vulnerable cryptography, a cryptographic bill of materials (CBOM), across its code, cloud and network. Already live at top banks and fintechs across India and the US.

- [Request a PQC posture evaluation](https://o3.security/book-demo)
- [Check one website for free](https://o3.security/tools/pqc-readiness-checker)
