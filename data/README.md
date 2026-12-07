# Data dictionary

Every table is published twice, as `<table>.csv` and `<table>.json` (an array of row objects with the same keys). Each file in `data/<edition>/` matches the figures on the edition's live page at `https://o3.security/quantum-exposure-index/<edition>`. `scripts/export_editions.py` writes them from the published edition data behind those pages.

Conventions:

- Shares (`*_pct`) are percentages rounded to one decimal, as published. We never recompute them.
- An empty cell means the figure isn't published. Most often the base is under 30 responses, where the pages give a count instead of a share; or, for financial firms, we could test fewer than a quarter of a register's operating firms.
- "Responded" means the host completed a handshake. Hosts that refused or timed out, even after a slow re-test, are left out of every share and never counted as classical.
- A column that would be empty for every row of an edition is left out of that edition's file.
- No organisation we tested is named anywhere in this repository. Hosting providers, cities and regulators may be.

Which tables each edition has:

| Table | brazil | belgium | australia | singapore | india | middle-east |
|---|---|---|---|---|---|---|
| `summary` | yes | yes | yes | yes | yes | yes |
| `key_exchange_overview` | yes | yes | yes | yes | yes | yes |
| `https_servers` | yes | yes | yes | yes | yes | yes |
| `websites_people_use` | yes | yes | yes | yes | yes | yes |
| `websites_by_popularity` | yes | yes | yes | yes | yes |  |
| `sectors` | yes | yes | yes | yes | yes | yes |
| `countries` |  |  |  |  |  | yes |
| `banks_coverage` | yes | yes | yes | yes | yes | yes |
| `financial_services` | yes | yes | yes | yes | yes | yes |
| `financial_services_pooled` |  |  |  |  | yes | yes |
| `ssh` | yes | yes | yes | yes | yes | yes |
| `vpn_ike` | yes | yes | yes | yes | yes | yes |
| `dnssec` | yes | yes | yes | yes | yes | yes |
| `certificates` | yes | yes | yes | yes | yes | yes |
| `certificate_key_types` | yes | yes | yes | yes | yes | yes |
| `hosting_providers` | yes | yes | yes | yes | yes | yes |
| `server_software` | yes | yes | yes | yes | yes |  |
| `locations` | yes | yes | yes | yes | yes |  |
| `weak_protocols` | yes | yes | yes | yes | yes | yes |
| `exposed_services` | yes | yes | yes | yes | yes | yes |

## `summary`

One row per scalar figure the page quotes: dates, totals, world comparisons and the like.

| Column | Meaning |
|---|---|
| `metric` | Name of the figure (snake_case). |
| `value` | The figure as published. Shares are percentages rounded to one decimal. |
| `description` | What the figure counts, in a sentence. |

## `key_exchange_overview`

The page's opening table: each population we looked at and how much of it accepts post-quantum key exchange.

| Column | Meaning |
|---|---|
| `asset_key` | Stable key for the row (crux, https, cdn, self, gov, bank, edu, ssh, ike). |
| `asset` | Row label as on the page. |
| `responded` | Systems in the base of the share: hosts that completed a handshake, or Shodan's count of servers. |
| `post_quantum` | Of those, how many accept a post-quantum hybrid key exchange. |
| `post_quantum_pct` | post_quantum as a share of responded. Empty where fewer than 30 responded. |
| `basis` | Where the row comes from: our own scan, or Shodan scan data and how it was filtered. |

## `https_servers`

HTTPS servers hosted in the country or region, from Shodan scan data, with the world for comparison.

| Column | Meaning |
|---|---|
| `group` | all, cdn_edges (CloudFront, Akamai, Cloudflare as Shodan identifies them), self_managed (nginx, Apache httpd, Microsoft IIS) or kubernetes_api. |
| `label` | Row label. |
| `servers` | HTTPS servers in the group. |
| `post_quantum` | Servers that negotiated a post-quantum hybrid in Shodan's TLS 1.3 handshake. Empty where the page gives only the share. |
| `post_quantum_pct` | Share of the group accepting post-quantum key exchange. |
| `world_post_quantum_pct` | The same share worldwide, from the O3 Quantum Exposure Index (all and self_managed rows only). |

## `websites_people_use`

Our TLS scan of the Chrome UX Report list of sites people in the country visit most. The Middle East file has one row per country plus the region.

| Column | Meaning |
|---|---|
| `scope` | Country name, or the edition name for the overall row. |
| `chrome_ux_report_month` | Month of the Chrome UX Report list we scanned. |
| `tested` | Unique hosts on the list we tried. |
| `responded` | Hosts that completed a TLS handshake. |
| `didnt_respond` | tested minus responded. |
| `timed_out` | Of those that didn't respond, how many timed out even after a slow re-test. Empty where not published. |
| `post_quantum` | Hosts that accepted a post-quantum hybrid. Empty where not published. |
| `post_quantum_pct` | Share of responding hosts that accepted a post-quantum hybrid. |
| `classical_pct` | Share that negotiated TLS 1.3 with a classical key exchange. Empty where not published. |
| `no_tls13_pct` | Share that did not negotiate TLS 1.3 at all, so cannot use a post-quantum hybrid. |
| `top_1k_post_quantum_pct` | Middle East only: share among the country's top 1,000 sites. |
| `post_quantum_only_capable` | Sites that completed a handshake when offered post-quantum hybrids alone. Empty where not published. |

## `websites_by_popularity`

The Chrome UX Report scan split by popularity rank. Not published for the Middle East.

| Column | Meaning |
|---|---|
| `band` | Band label as on the page (Top 1K, 5K, ...). |
| `rank_from` | First rank in the band. |
| `rank_to` | Last rank in the band. |
| `responded` | Sites in the band that completed a TLS handshake. |
| `post_quantum_pct` | Share accepting post-quantum key exchange. |
| `no_tls13_pct` | Share without TLS 1.3. |

## `sectors`

Government, banks and education. Country editions give a headline figure per organisation domain (one main website per registered domain, or per bank) and a second view across every hostname we found. India and the Middle East count every hostname.

| Column | Meaning |
|---|---|
| `sector_key` | Stable key (gov, bank, edu; India: bank.in, gov.in, nic.in, res.in, ac.in, edu.in). |
| `sector` | Sector label as on the page. |
| `view` | per_domain (one site per registered domain), per_bank (one site per bank) or every_hostname. |
| `tested` | Sites or hostnames we tried. |
| `responded` | Those that completed a TLS handshake on port 443. |
| `didnt_respond` | Refused, timed out or failed even after a slow re-test. Never counted as classical. |
| `timed_out` | Middle East only: of those that didn't respond, how many resolved but timed out. |
| `post_quantum` | Responding sites that accepted a post-quantum hybrid. |
| `classical` | Responding sites on TLS 1.3 with a classical key exchange. Empty where not published. |
| `no_tls13` | Responding sites without TLS 1.3. Empty where not published. |
| `post_quantum_pct` | post_quantum / responded. Empty where fewer than 30 responded. |
| `classical_pct` | classical / responded. Empty where fewer than 30 responded or not published. |
| `no_tls13_pct` | no_tls13 / responded. Empty where fewer than 30 responded or not published. |

## `countries`

Middle East only: one row per country, the figures behind the page's country tables.

| Column | Meaning |
|---|---|
| `country_code` | ISO 3166-1 alpha-2 code. |
| `country` | Country name. |
| `https_servers` | HTTPS servers Shodan places in the country. |
| `https_post_quantum` | Of those, servers accepting post-quantum key exchange. |
| `https_post_quantum_pct` | Share accepting post-quantum key exchange. |
| `cdn_edges` | HTTPS servers identified as CDN edges. |
| `cdn_edges_post_quantum` | CDN edges accepting post-quantum key exchange (Shodan facet counts, approximate). |
| `self_managed` | nginx, Apache httpd and IIS servers. |
| `self_managed_post_quantum` | Of those, servers accepting post-quantum key exchange. |
| `websites_tested` | Chrome UX Report hosts tried. |
| `websites_responded` | Hosts that completed a handshake. |
| `websites_post_quantum_pct` | Share accepting post-quantum key exchange. |
| `gov_tested` | Government hostnames tried. |
| `gov_responded` | Government hostnames that completed a handshake. |
| `gov_responded_pct` | gov_responded as a share of gov_tested. |
| `gov_timed_out` | Government hostnames that resolved but timed out. |
| `gov_post_quantum` | Responding government hostnames accepting post-quantum key exchange. |
| `gov_post_quantum_pct` | Share; empty where fewer than 30 responded. |
| `edu_responded` | University and education hostnames that completed a handshake. |
| `edu_post_quantum` | Of those, accepting post-quantum key exchange. |
| `edu_post_quantum_pct` | Share; empty where fewer than 30 responded. |
| `bank_responded` | Bank websites (one per bank) that responded. |
| `bank_post_quantum` | Of those, accepting post-quantum key exchange. |
| `ssh_servers` | SSH servers Shodan places in the country. |
| `ssh_post_quantum` | SSH servers offering a post-quantum key exchange. |
| `ssh_post_quantum_pct` | Share offering a post-quantum key exchange. |
| `ssh_mlkem_pct` | Share offering ML-KEM. |
| `ssh_openssh_share_pct` | Share of SSH servers that run OpenSSH. |
| `ssh_openssh_post_quantum_pct` | Share of OpenSSH servers offering post-quantum key exchange. |
| `tls_services` | TLS services of every kind. |
| `tls10` | TLS services still accepting TLS 1.0. |
| `tls10_pct` | tls10 as a share of tls_services. |
| `sslv3` | Services accepting SSLv3. |
| `rsa1024` | Services with an RSA-1024 certificate. |
| `sha1_certificates` | Services with a SHA-1 signed certificate. |
| `expired_certificates` | Services with an expired certificate. |
| `end_of_life` | Services running an end-of-life product, by version banner. |

## `banks_coverage`

How the central bank's register maps to the bank websites we tested. The Middle East file has one row per country; India counts .bank.in hostnames instead.

| Column | Meaning |
|---|---|
| `scope` | Country, or the edition for a single-country register. |
| `register` | Banks on the register (or the register's name in register_name). |
| `register_name` | The register we used. |
| `own_domain_tested` | Banks with a website on a domain of their own, which we tested. |
| `own_domains` | Distinct own domains (one website per domain). |
| `group_domain_only` | Banks that use only a group-wide or global domain; left out. |
| `no_domain` | Banks with no website we could find. |
| `other_country` | Middle East only: banks whose domain sits in another country's register. |
| `no_response` | Middle East only: tested banks whose website didn't respond. |
| `responded` | Bank websites that completed a handshake. |
| `post_quantum` | Of those, accepting post-quantum key exchange. |
| `post_quantum_pct` | Share; empty where fewer than 30 responded. |
| `no_tls13` | Responding bank websites without TLS 1.3. |
| `no_tls13_pct` | Share; empty where fewer than 30 responded. |
| `dnssec_domains` | Bank domains whose DNS responded. |
| `dnssec_signed` | Of those, DNSSEC-signed. |
| `dnssec_signed_pct` | Share; empty where fewer than 30. |
| `hostnames` | India only: .bank.in hostnames tested. |
| `domains_reached` | India only: bank domains those hostnames sit under. |
| `hostnames_per_domain` | India only: typical hostnames per bank domain. |
| `max_hostnames_per_domain` | India only: most hostnames under one bank domain. |

## `financial_services`

Financial firms beyond banks, and telecom operators, from each regulator's own register: one main website per firm. The Middle East file has one row per country and category.

| Column | Meaning |
|---|---|
| `country_code` | Middle East only: ISO 3166-1 alpha-2 code. |
| `category_key` | finance, insurance, payments, securities or telecom. |
| `category` | Category label as on the page. |
| `tested_status` | tested; not_tested (reason in note); or no_websites, where the register lists no website for any firm. |
| `note` | Why a category or country cell has no result (register blocked, not read, no websites listed). |
| `register_source` | The register and its date, as the page names it. |
| `firms_on_register` | Firms on the register. |
| `own_domain` | Firms with a website on their own domain. |
| `no_domain` | Firms that list no website. |
| `group_domain_only` | Firms that use only a group-wide global domain. |
| `domain_not_confirmed` | Firms whose homepage didn't name the firm, so we left them out. |
| `already_tested_as_bank` | Firms whose domain we had already tested as a bank. |
| `not_operating` | Firms the register lists as no longer operating. |
| `in_scope` | Operating firms on the register. |
| `websites_tested` | Websites tested (firms of one group on one domain count once). |
| `responded` | Websites that completed a TLS handshake. |
| `didnt_respond` | websites_tested minus responded. |
| `post_quantum` | Responding websites that accepted a post-quantum hybrid. |
| `post_quantum_pct` | Share; empty where the page gives counts (fewer than 30 responded, or low coverage). |
| `no_tls13` | Responding websites without TLS 1.3. |
| `no_tls13_pct` | Share; empty where the page gives counts. |
| `dnssec_domains` | Registered domains whose DNS responded. |
| `dnssec_signed` | Of those, DNSSEC-signed. |
| `dnssec_signed_pct` | Share; empty where fewer than 30 or low coverage. |
| `low_coverage` | true where we could test websites for fewer than a quarter of the register's operating firms. Not representative. |
| `share_shown` | true where 30 or more responded and coverage is adequate, so the page shows a percentage. |

## `financial_services_pooled`

Middle East and India: categories pooled across countries (Middle East: only registers we could cover well).

| Column | Meaning |
|---|---|
| `category_key` | finance, insurance, payments, securities, telecom, or all_financial. |
| `category` | Label. |
| `countries` | Countries pooled (ISO codes, space-separated). |
| `tested` | Websites tested. |
| `responded` | Websites that responded. |
| `post_quantum` | Of those, accepting post-quantum key exchange. |
| `post_quantum_pct` | Share; empty where fewer than 30 responded. |
| `largest_country` | Country contributing the most responding websites. |
| `largest_country_responded` | How many it contributes. |

## `ssh`

SSH key exchange. The all_servers row is Shodan scan data (the key-exchange list each server offers); sector rows are our own probe of port 22 on sector hostnames, without logging in.

| Column | Meaning |
|---|---|
| `scope` | all_servers, or a sector label. |
| `tested` | Hostnames probed. Empty where not published. |
| `servers` | SSH servers reached (sector rows) or in Shodan (all_servers). |
| `post_quantum` | Servers offering a post-quantum key exchange (sntrup761 or ML-KEM hybrids). Empty where not published. |
| `post_quantum_pct` | Share; empty where fewer than 30. |
| `mlkem` | Servers offering ML-KEM. Empty where not published. |
| `mlkem_pct` | Share; empty where fewer than 30. |
| `sha1_kex` | Servers still offering a SHA-1 key exchange (diffie-hellman-group1-sha1, group14-sha1 or group-exchange-sha1). |
| `sha1_kex_pct` | Share; empty where fewer than 30. |
| `host_keys` | all_servers only: SSH host keys Shodan recorded (none post-quantum). |

## `vpn_ike`

Our IKE probe on UDP 500 of every sector hostname: an IKEv2 offer with classical groups, then one with ML-KEM-768 as an additional key exchange (RFC 9370), then IKEv1 if IKEv2 was refused.

| Column | Meaning |
|---|---|
| `sector` | Sector label, or the all-sectors row. |
| `hostnames_tested` | Hostnames probed. |
| `responded` | Gateways that responded at all. |
| `support_read` | Gateways whose post-quantum support we could read. |
| `support_unknown` | Gateways that responded but rejected both offers, so support is unknown. Not counted as classical. |
| `post_quantum` | Gateways that accepted ML-KEM. |
| `classical_ikev2` | Gateways that completed classical IKEv2 only. |
| `ikev1_only` | Gateways that answered only IKEv1. |

## `dnssec`

DNSSEC on the sectors' registered domains (DNSKEY and DS lookups). Every signature is RSA or ECDSA.

| Column | Meaning |
|---|---|
| `scope` | Sector label. |
| `domains` | Registered domains whose DNS responded. |
| `signed` | Of those, DNSSEC-signed. |
| `signed_pct` | Share; empty where fewer than 30. |
| `most_common_algorithm` | Most common signing algorithm among signed domains. |
| `most_common_algorithm_pct` | Its share of signed domains. Empty where not published. |

## `certificates`

Authentication: what a quantum computer would forge. No post-quantum (ML-DSA, SLH-DSA) key was recorded anywhere.

| Column | Meaning |
|---|---|
| `asset` | Certificates on HTTPS servers, SSH host keys or DNSSEC-signed sector domains. |
| `count` | How many. |
| `algorithms` | Algorithms in use. |
| `post_quantum` | How many use a post-quantum signature (zero throughout). |

## `certificate_key_types`

Key type in the certificates of the hosts we reached, and Shodan's count of RSA and elliptic-curve certificate keys.

| Column | Meaning |
|---|---|
| `scope` | Population. |
| `responded` | Hosts in the base. Empty for percentage rows where not published. |
| `rsa_keys` | Shodan only: RSA certificate keys. |
| `ec_keys` | Shodan only: elliptic-curve certificate keys. |
| `ecdsa_pct` | Share with an ECDSA key. |
| `rsa2048_pct` | Share with RSA-2048. |
| `rsa3072_plus_pct` | Share with RSA-3072 or longer. |
| `rsa1024_or_less_pct` | Share with RSA-1024 or shorter. Empty where not published. |

## `hosting_providers`

HTTPS servers by hosting provider, by Shodan's organisation label (grouped where one company has several labels). Providers are named; no organisation we tested is.

| Column | Meaning |
|---|---|
| `provider` | Provider label. |
| `https_servers` | HTTPS servers on the provider's networks in the country or region. |
| `post_quantum_pct` | Share accepting post-quantum key exchange. Empty for providers left out of the chart. |
| `global_provider` | true for providers that operate worldwide, false for domestic ones. |
| `charted` | true if the page charts the provider; false if left out because its post-quantum count falls below the cut-off of Shodan's summary. |
| `below_pct` | For providers left out: their share is under this figure. |

## `server_software`

HTTPS servers by the server software Shodan identifies.

| Column | Meaning |
|---|---|
| `software` | Product. |
| `https_servers` | Servers running it. |
| `post_quantum_pct` | Share accepting post-quantum key exchange. Empty for software left out of the chart. |
| `charted` | true if charted; false if left out because its post-quantum count falls below the cut-off of Shodan's summary. |
| `below_pct` | For software left out: its share is under this figure. |

## `locations`

HTTPS servers by city or cloud region, as Shodan labels them.

| Column | Meaning |
|---|---|
| `kind` | city or cloud. |
| `location` | City or cloud region label. |
| `https_servers` | Servers there. |
| `post_quantum_pct` | Share accepting post-quantum key exchange. |

## `weak_protocols`

TLS services with broken, deprecated or out-of-policy cryptography, from Shodan scan data.

| Column | Meaning |
|---|---|
| `group` | Broken, Deprecated or below current minimums, or Out of policy. |
| `issue` | What the services do. |
| `services` | TLS services affected. |
| `why` | Why it matters. |

## `exposed_services`

Services exposed without encryption, or with TLS 1.2 or older, from Shodan scan data.

| Column | Meaning |
|---|---|
| `kind` | plaintext (no or broken encryption) or legacy_tls (negotiated TLS 1.2 or older). |
| `service` | Service and port. |
| `group` | Kind of service. |
| `exposed` | Services exposed (for legacy_tls rows: those that completed a TLS handshake, where the page says so). |
| `affected` | plaintext: services with no or broken encryption. legacy_tls: services that negotiated TLS 1.2 or older. |
| `why` | plaintext only: the reason. |

## `regulation/<edition>.csv`

The instruments each page lists, in the page's own words. An instrument is listed as confirmed only if we read its text or an official summary of it, and its force is given only as far as that text supports. Absence means we found nothing, not that nothing exists.

| Column | Meaning |
|---|---|
| `country` | Country the instrument applies in (EU instruments: European Union). |
| `authority` | Issuing authority, as the page names it. |
| `instrument` | The instrument and its date. |
| `applies_to` | Who it applies to. |
| `what_it_asks` | What it asks for, in the page's words. |
| `force` | Binding, guidance, strategy or roadmap, proposal or consultation. Empty where the page gives force and date together (see deadlines). |
| `deadlines` | Dates the instrument sets. For India and the Middle East this column holds the page's combined force-and-date text. |
| `pq_specific` | yes if the instrument addresses post-quantum cryptography; no for general cryptography rules. |
| `eu_level` | yes for European Union instruments that apply in Belgium. |
| `status` | confirmed (text, or an official summary, read), confirmed_not_counted (listed on the page but not counted, e.g. an annulled ordinance), reported_not_confirmed (announced or reported; text not read), or no_pq_instrument_found. |
| `text_read_from` | official, or mirror where we read the text from an unofficial copy of the official text. Empty where not stated. |
| `source_url` | The authority's own page or document. Empty where we read only a mirror or news reports. |
