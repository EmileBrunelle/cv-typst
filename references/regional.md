# Regional and language conventions — router

Apply the conventions of the market being applied to, not the user's locale. When the region is ambiguous, ask. Send the version in the language *and spelling variant* of the job posting.

**Load only what you need, by section** (`grep -n '^## ' regional.md`): § Market files is the file list with load conditions (the common markets are also tabulated in [`steps/2-region.md`](steps/2-region.md)); § Universal rules and § Section names per language are read for every CV. This file gives the file list and the universal rules; the per-market depth lives in `regional/<region>/…` — read ONLY the file(s) for the target market, listed below with their load condition. Each market file opens with an "At a glance" (profile columns: paper, photo, CV language, personal data, verb style, length); the add-on files (Québec, `to-…` and `outbound…` files) do not, and always come on top of the target market's file.

## Market files

North America
- [`regional/north-america/common.md`](regional/north-america/common.md) — read IN ADDITION to `canada/market.md` or `us/market.md` for any Canada or USA target (us-letter; no photo/age; length 1-2 p.; protected-title regime; French outside Québec: see `canada/francophone.md`)
- [`regional/north-america/canada/market.md`](regional/north-america/canada/market.md) — Canada, Québec (EN, FR-QC; engineer and other protected titles); read with `common.md`
- [`regional/north-america/us/market.md`](regional/north-america/us/market.md) — USA (EN; EEOC personal-data rule, state engineering titles); read with `common.md`
- [`regional/north-america/us/government.md`](regional/north-america/us/government.md) — read IN ADDITION to `common.md` and `us/market.md` only when the target posting is a US federal (USAJOBS) job: 2-page USAJOBS limit, per-job fields
- [`regional/north-america/canada/government.md`](regional/north-america/canada/government.md) — read IN ADDITION to `common.md` and `canada/market.md` only when the target posting is a Government of Canada (GC Jobs) job: GC Jobs screening-question rules
- [`regional/north-america/canada/francophone.md`](regional/north-america/canada/francophone.md) — read IN ADDITION to `common.md` and `canada/market.md` when the target market is NB, NS, PEI, Ontario or Manitoba AND (the CV is in French OR the employer is francophone); never for a Québec target. Sources loaded for NB, Ontario, PEI, Manitoba and federal jobs; for NS only the posting practice (French as requirement or asset), no level scale
- [`regional/north-america/quebec/market.md`](regional/north-america/quebec/market.md) — read IN ADDITION to `common.md` and `canada/market.md` only when the TARGET market is Québec (a Québec employer or posting; a Québec address alone does not make it the target): length and verbs, protected titles, ATS, OQLF diploma names
- [`regional/north-america/quebec/education.md`](regional/north-america/quebec/education.md) — Québec target AND the education section needs it: foreign diplomas (MIFI evaluation), degree in progress, stopped studies, transfers, DEC-BAC, AEC and bootcamps, GPA
- [`regional/north-america/quebec/academic.md`](regional/north-america/quebec/academic.md) — Québec target AND the document is an academic CV: bilingual CV, FRQ CV-FRQ format (with `fields/academic.md`)
- [`regional/north-america/canada/academic.md`](regional/north-america/canada/academic.md) — Canadian target AND an academic CV: funding and supervision sections, CAD, tri-agency CV (with `fields/academic.md`)
- [`regional/north-america/us/academic.md`](regional/north-america/us/academic.md) — US target AND an academic CV: section order by institution type, references, non-refereed publications (with `fields/academic.md`)
- [`regional/north-america/us/education.md`](regional/north-america/us/education.md) — US target AND the education section has credits, a part-time job beside studies or an MBA (GMAT/GPA, résumé-book length)
- [`regional/north-america/quebec/trades.md`](regional/north-america/quebec/trades.md) — read IN ADDITION when the CV is for a construction/skilled trade in Québec (CCQ, ASP Construction, SIMDUT, RBQ, SAAQ, French trade names); loaded with `fields/trades.md`
- [`regional/north-america/canada/trades.md`](regional/north-america/canada/trades.md) — read IN ADDITION when the CV is for a construction/skilled trade in another Canadian province or under Red Seal; loaded with `fields/trades.md`
- [`regional/north-america/us/trades.md`](regional/north-america/us/trades.md) — read IN ADDITION when the CV is for a construction/skilled trade in the US; loaded with `fields/trades.md`
- [`regional/north-america/quebec/trades-safety.md`](regional/north-america/quebec/trades-safety.md) — read IN ADDITION to `quebec/trades.md` when the Québec trades CV lists an ASP Construction card, the 30-hour site-safety course or SIMDUT (WHMIS) training
- [`regional/north-america/quebec/health.md`](regional/north-america/quebec/health.md) — read IN ADDITION when the CV is for a regulated health profession in Québec (OIIQ nurse or CEPI, OPQ pharmacist, CMQ physician); loaded with `certifications/health.md`
- [`regional/north-america/canada/health.md`](regional/north-america/canada/health.md) — read IN ADDITION when the CV is for a regulated health profession in another Canadian province (Ontario CNO and other colleges); loaded with `certifications/health.md`
- [`regional/north-america/us/health.md`](regional/north-america/us/health.md) — read IN ADDITION when the CV is for a regulated health profession in the US (state nursing licence, NCLEX, Nurse Licensure Compact); loaded with `certifications/health.md`
- [`regional/north-america/quebec/financial-licensing.md`](regional/north-america/quebec/financial-licensing.md) — read IN ADDITION when the CV lists a financial-services registration or licence in Québec (AMF certificate, Chambre de la sécurité financière, Chambre de l'assurance)
- [`regional/north-america/canada/financial-licensing.md`](regional/north-america/canada/financial-licensing.md) — read IN ADDITION when the CV lists a financial-services registration or licence in another Canadian province (CIRO, CSA, Canadian Securities Course)
- [`regional/north-america/us/financial-licensing.md`](regional/north-america/us/financial-licensing.md) — read IN ADDITION when the CV lists a financial-services registration or licence in the US (FINRA, NASAA, state insurance producer)
- [`regional/north-america/quebec/law.md`](regional/north-america/quebec/law.md) — read IN ADDITION when the CV lists « avocat », « Me », « notaire » or « stagiaire en droit » for a Québec target or credential
- [`regional/north-america/canada/occupations/engineering.md`](regional/north-america/canada/occupations/engineering.md) — read IN ADDITION when the CV lists an engineer title or licence (P.Eng., « ing. ») or an engineering degree (B.Eng., B. Ing., BASc) for a Canadian target
- [`regional/north-america/canada/occupations/computing.md`](regional/north-america/canada/occupations/computing.md) — read IN ADDITION when the CV is in software, IT or computing (developer titles, computing degrees such as B.Sc.A., B.Sc., BASc) for a Canadian target
- [`regional/north-america/canada/occupations/law.md`](regional/north-america/canada/occupations/law.md) — read IN ADDITION when the CV lists a lawyer or paralegal licence, a bar admission, an articling position or an NCA certificate for a Canadian target outside Québec
- [`regional/north-america/us/law.md`](regional/north-america/us/law.md) — read IN ADDITION when the CV lists a JD, a US bar exam, a US bar admission or "Esq.", whatever the target country
- [`regional/north-america/quebec/teaching.md`](regional/north-america/quebec/teaching.md) — read IN ADDITION when the CV lists a Québec teaching authorisation (brevet, permis probatoire, licence, autorisation provisoire)
- [`regional/north-america/canada/teaching.md`](regional/north-america/canada/teaching.md) — read IN ADDITION when the CV lists a K-12 teaching certificate from a Canadian province other than Québec
- [`regional/north-america/us/teaching.md`](regional/north-america/us/teaching.md) — read IN ADDITION when the CV lists a US K-12 teaching certificate or credential
- [`regional/north-america/aviation.md`](regional/north-america/aviation.md) — read IN ADDITION when the CV lists a pilot licence, permit, certificate or rating (Transport Canada, FAA)
- [`regional/north-america/workplace-safety.md`](regional/north-america/workplace-safety.md) — read IN ADDITION when the CV lists a workplace first-aid certificate (Québec), an OSHA 10/30-hour card or forklift training
- [`regional/north-america/driving.md`](regional/north-america/driving.md) — read IN ADDITION when the job requires driving a heavy or commercial vehicle and the CV lists a commercial licence (US CDL, Canadian or Québec class 1)
- [`regional/north-america/quebec/outbound/common.md`](regional/north-america/quebec/outbound/common.md) — when the candidate holds Québec credentials (DEC, AEC, DEP, Québec university degree, Québec order membership) and targets ANY market other than Québec: read it IN ADDITION to the target market's file, plus the file for the target country
  - [`regional/north-america/quebec/outbound/canada.md`](regional/north-america/quebec/outbound/canada.md) — target English Canada
  - [`regional/north-america/quebec/outbound/us.md`](regional/north-america/quebec/outbound/us.md) — target USA
  - [`regional/north-america/quebec/outbound/france.md`](regional/north-america/quebec/outbound/france.md) — target France (includes Québec–France double degrees)
- [`regional/europe/outbound/north-america.md`](regional/europe/outbound/north-america.md) — read IN ADDITION to `common.md` and the target country's file (`canada/market.md` or `us/market.md`) when the TARGET market is USA, Canada or Québec and the candidate's credentials or CV habits are European (the target market wins over the address)

Europe
- [`regional/europe/france.md`](regional/europe/france.md) — France (a4; FR; photo declining; 1 p.)
- [`regional/europe/france-education.md`](regional/europe/france-education.md) — France target AND the education section has an alternance programme or a grade
- [`regional/europe/france-academic.md`](regional/europe/france-academic.md) — France target AND an academic CV or CNU qualification dossier (with `fields/academic.md`)
- [`regional/europe/uk-ireland-common.md`](regional/europe/uk-ireland-common.md) — read IN ADDITION to `uk.md` or `ireland.md` for a UK or Ireland target (CV format; British spelling; no photo)
- [`regional/europe/uk.md`](regional/europe/uk.md) — United Kingdom; read with `uk-ireland-common.md`
- [`regional/europe/uk-education.md`](regional/europe/uk-education.md) — UK target AND the education section has an exchange, a predicted grade or credits
- [`regional/europe/ireland.md`](regional/europe/ireland.md) — Ireland; read with `uk-ireland-common.md`
- [`regional/europe/dach-common.md`](regional/europe/dach-common.md) — read IN ADDITION to the country file for a Germany, Austria or Switzerland target (Lebenslauf, photo and Zeugnisse customs)
- [`regional/europe/germany.md`](regional/europe/germany.md) — Germany; read with `dach-common.md`
- [`regional/europe/germany-education.md`](regional/europe/germany-education.md) — Germany/Austria/Switzerland target AND the education section has an exchange, dual study, a grade or an MBA (ELIAS, FIBAA)
- [`regional/europe/austria.md`](regional/europe/austria.md) — Austria; read with `dach-common.md`
- [`regional/europe/switzerland.md`](regional/europe/switzerland.md) — Switzerland; read with `dach-common.md`
- [`regional/europe/spain.md`](regional/europe/spain.md) — Spain only, never Latin America (a4; no consent clause, títulos oficiales vs propios, convocatorias)

Asia

Outbound credentials
- [`regional/asia/outbound/common.md`](regional/asia/outbound/common.md) — read IN ADDITION to the target market's file, plus the origin file(s) below (one or several), when the candidate holds Pakistani, Bangladeshi, Nepali, Philippine or Chinese credentials (2-year bachelor's, K-12 reform, CHSI/CSSD) and targets a market outside their home country
  - [`regional/asia/outbound/south-asia.md`](regional/asia/outbound/south-asia.md) — Pakistani, Bangladeshi or Nepali credentials (one or several)
  - [`regional/asia/outbound/philippines.md`](regional/asia/outbound/philippines.md) — Philippine credentials (K-12, pre-reform degrees)
  - [`regional/asia/outbound/china.md`](regional/asia/outbound/china.md) — Chinese credentials (CHSI, CSSD)
- [`regional/asia/india/outbound/anglosphere.md`](regional/asia/india/outbound/anglosphere.md) — read IN ADDITION to the target market's file when the candidate holds Indian credentials or Indian CV habits (3-year bachelor's, ICAI, NBA, ECA, ACS) and targets USA, Canada, UK, Australia or NZ (not Ireland or continental Europe: see below)
- [`regional/asia/india/outbound/europe-common.md`](regional/asia/india/outbound/europe-common.md) — Indian credentials targeting Germany, Ireland, the Netherlands or France: read it IN ADDITION to the target market's file, plus the target's file only (degree evaluation; Blue Card and carte talent diploma conditions):
  - [`regional/asia/india/outbound/germany.md`](regional/asia/india/outbound/germany.md) — Germany (anabin/ZAB)
  - [`regional/asia/india/outbound/ireland.md`](regional/asia/india/outbound/ireland.md) — Ireland (NARIC Ireland)
  - [`regional/asia/india/outbound/netherlands.md`](regional/asia/india/outbound/netherlands.md) — the Netherlands (Nuffic)
  - [`regional/asia/india/outbound/france.md`](regional/asia/india/outbound/france.md) — France (ENIC-NARIC France)

Target markets
- [`regional/asia/east-asia/japan.md`](regional/asia/east-asia/japan.md) — read when the CV goes to a Japanese employer (including a foreign applicant moving to Japan: status-of-residence evidence, HSP points, JLPT wording) or the candidate has Japanese home habits (rirekisho vs shokumu keirekisho); official-source facts only, no full market file
- [`regional/asia/east-asia/korea.md`](regional/asia/east-asia/korea.md) — read when the CV goes to a Korean employer (including a foreign applicant moving to Korea: E-7 wage floors, apostille, TOPIK) or the candidate has Korean home habits (hiring-law personal-data ban); official-source facts only, no full market file
- [`regional/asia/east-asia/taiwan.md`](regional/asia/east-asia/taiwan.md) — read only when the target is Taiwan AND the candidate is a foreign professional (work permit or Gold Card, TOCFL, Employment Service Act discrimination list); official-source facts only, no full market file
- [`regional/asia/east-asia/china.md`](regional/asia/east-asia/china.md) — read when the CV goes to an employer in the PRC (domestic employers; Chinese or foreign candidate) or the candidate has mainland-Chinese home habits (PIPL, hiring-ban rules, photo and personal-data fields, work permit classes); sourced facts and career-guide conventions, no full market file
- [`regional/asia/east-asia/hong-kong.md`](regional/asia/east-asia/hong-kong.md) — read when the CV goes to a Hong Kong employer (HKSAR; never the mainland file for it) or the candidate has Hong Kong home habits (Labour Department guidelines, PCPD code, English or Chinese résumé); official-source facts, no full market file
- [`regional/asia/south-asia/pakistan.md`](regional/asia/south-asia/pakistan.md), [`bangladesh.md`](regional/asia/south-asia/bangladesh.md), [`sri-lanka.md`](regional/asia/south-asia/sri-lanka.md) — read ONLY the target country's file when the CV goes to an employer in that country (thinly sourced; data protection regimes, degree attestation, professional registration); a candidate leaving the country reads [`regional/asia/outbound/south-asia.md`](regional/asia/outbound/south-asia.md) instead
- [`regional/asia/southeast-asia/`](regional/asia/southeast-asia/overview.md) — six *non-interchangeable* markets, one file each: read ONLY the target country's file, never the file average ([`overview.md`](regional/asia/southeast-asia/overview.md) only for the cross-country comparison):
  - [`regional/asia/southeast-asia/indonesia.md`](regional/asia/southeast-asia/indonesia.md) — Indonesia
  - [`regional/asia/southeast-asia/malaysia.md`](regional/asia/southeast-asia/malaysia.md) — Malaysia
  - [`regional/asia/southeast-asia/singapore.md`](regional/asia/southeast-asia/singapore.md) — Singapore
  - [`regional/asia/southeast-asia/philippines.md`](regional/asia/southeast-asia/philippines.md) — Philippines
  - [`regional/asia/southeast-asia/vietnam.md`](regional/asia/southeast-asia/vietnam.md) — Vietnam
  - [`regional/asia/southeast-asia/thailand.md`](regional/asia/southeast-asia/thailand.md) — Thailand
- [`regional/asia/india/market.md`](regional/asia/india/market.md) — India (a4; resume vs biodata, CA/architect titles, CTC, campus and PSU hiring)

Middle East
- [`regional/middle-east/gulf/market.md`](regional/middle-east/gulf/market.md) — the CV goes to an employer in the UAE, Saudi Arabia or Qatar and the candidate is an expatriate (work authorisation, notice, probation, mobility; no CV-custom source, so no photo/DOB/nationality rule; three *non-interchangeable* markets; Kuwait, Oman and Bahrain: no file)
  - [`regional/middle-east/gulf/nationalisation.md`](regional/middle-east/gulf/nationalisation.md) — read IN ADDITION when the target role may be on a list reserved for nationals; then ONLY the target country's file (one or several):
    - [`regional/middle-east/gulf/nationalisation/saudi-arabia.md`](regional/middle-east/gulf/nationalisation/saudi-arabia.md) — Saudi Arabia
    - [`regional/middle-east/gulf/nationalisation/uae.md`](regional/middle-east/gulf/nationalisation/uae.md) — UAE
    - [`regional/middle-east/gulf/nationalisation/qatar.md`](regional/middle-east/gulf/nationalisation/qatar.md) — Qatar
  - [`regional/middle-east/gulf/credentials.md`](regional/middle-east/gulf/credentials.md) — read IN ADDITION when a degree or licence will be verified (engineering, health, law; UAE "skilled" permit); then ONLY the target country's file (one or several):
    - [`regional/middle-east/gulf/credentials/uae.md`](regional/middle-east/gulf/credentials/uae.md) — UAE
    - [`regional/middle-east/gulf/credentials/saudi-arabia.md`](regional/middle-east/gulf/credentials/saudi-arabia.md) — Saudi Arabia
    - [`regional/middle-east/gulf/credentials/qatar.md`](regional/middle-east/gulf/credentials/qatar.md) — Qatar
- [`regional/middle-east/near-east/outbound.md`](regional/middle-east/near-east/outbound.md) — read IN ADDITION to the target market's file when the candidate holds Egyptian, Lebanese or Jordanian credentials (alone or mixed) and targets Québec/Canada or Europe, or asks about Egyptian military status
- [`regional/middle-east/near-east/jordan-foreign-workers.md`](regional/middle-east/near-east/jordan-foreign-workers.md) — a non-Jordanian targets a job in Jordan
- [`regional/middle-east/near-east/turkiye-foreign-workers.md`](regional/middle-east/near-east/turkiye-foreign-workers.md) — a non-Turkish national targets a job in Türkiye

Oceania, Latin America, Africa
- [`regional/oceania/australia.md`](regional/oceania/australia.md) — Australia (a4; no photo; work rights, APS, engineer registration); *non-interchangeable* with New Zealand
- [`regional/oceania/australia-education.md`](regional/oceania/australia-education.md) — Australia target AND the education section has an exchange abroad
- [`regional/oceania/new-zealand.md`](regional/oceania/new-zealand.md) — New Zealand (a4; no photo; work rights); *non-interchangeable* with Australia
- [`regional/latin-america/brazil.md`](regional/latin-america/brazil.md) — Brazil (*non-interchangeable* market; Gupy ATS, CREA/CRC titles)
- [`regional/latin-america/mexico.md`](regional/latin-america/mexico.md) — Mexico (*non-interchangeable* market)
- [`regional/latin-america/argentina.md`](regional/latin-america/argentina.md) — Argentina (*non-interchangeable* market)
- [`regional/latin-america/chile.md`](regional/latin-america/chile.md) — Chile (*non-interchangeable* market)
- [`regional/latin-america/colombia.md`](regional/latin-america/colombia.md) — Colombia (*non-interchangeable* market)
- [`regional/africa/maghreb-common.md`](regional/africa/maghreb-common.md) — read IN ADDITION to the country file for a Morocco, Algeria or Tunisia target (three *non-interchangeable* markets: read the country file, never the average)
- `regional/africa/morocco/` — Morocco, read with `maghreb-common.md`:
  - [`regional/africa/morocco/market.md`](regional/africa/morocco/market.md) — CV conventions and public-sector application
  - [`regional/africa/morocco/education.md`](regional/africa/morocco/education.md) — official diploma titles, lengths and mention scales
  - [`regional/africa/morocco/regulated.md`](regional/africa/morocco/regulated.md) — protected titles: architect, avocat, engineer (registration, penalties)
  - [`regional/africa/morocco/health.md`](regional/africa/morocco/health.md) — physician, dentist, pharmacist, nurse and résident titles
  - [`regional/africa/morocco/academic.md`](regional/africa/morocco/academic.md) — university and school-teaching ranks, exact official names
- `regional/africa/algeria/` — Algeria, read with `maghreb-common.md`:
  - [`regional/africa/algeria/market.md`](regional/africa/algeria/market.md) — CV conventions, public-sector application, service national
  - [`regional/africa/algeria/education.md`](regional/africa/algeria/education.md) — official diploma titles, lengths, English-taught programmes
  - [`regional/africa/algeria/regulated.md`](regional/africa/algeria/regulated.md) — protected titles: architect, avocat, engineer (registration, penalties)
  - [`regional/africa/algeria/health.md`](regional/africa/algeria/health.md) — physician, dentist, pharmacist and résident titles
  - [`regional/africa/algeria/academic.md`](regional/africa/algeria/academic.md) — university and school-teaching ranks, exact official names
- `regional/africa/tunisia/` — Tunisia, read with `maghreb-common.md`:
  - [`regional/africa/tunisia/market.md`](regional/africa/tunisia/market.md) — CV conventions and public-sector application
  - [`regional/africa/tunisia/education.md`](regional/africa/tunisia/education.md) — official diploma titles, lengths and mention scales
  - [`regional/africa/tunisia/regulated.md`](regional/africa/tunisia/regulated.md) — protected titles: architect, avocat, engineer (registration, penalties)
  - [`regional/africa/tunisia/health.md`](regional/africa/tunisia/health.md) — physician and dentist titles
  - [`regional/africa/tunisia/academic.md`](regional/africa/tunisia/academic.md) — university and school-teaching ranks, exact official names
- [`regional/africa/south-africa/market.md`](regional/africa/south-africa/market.md) — South Africa (`--lang en --region za`): Employment Equity Act, no race/gender line by default, SAQA and NQF wording; official-source facts only
- [`regional/africa/nigeria/market.md`](regional/africa/nigeria/market.md) — Nigeria (`--region ng`): Data Protection Act 2023, NYSC certificate and exemption; official-source facts only
- [`regional/africa/outbound/common.md`](regional/africa/outbound/common.md) — read IN ADDITION to the target market's file when the candidate holds Moroccan, Algerian or Tunisian credentials (alone or mixed with other countries') and targets Québec/Canada or Europe, plus ONE of:
  - [`regional/africa/outbound/quebec-canada.md`](regional/africa/outbound/quebec-canada.md) — target Québec or English Canada (MIFI, IRCC ECA, OIQ)
  - [`regional/africa/outbound/europe.md`](regional/africa/outbound/europe.md) — target France; Belgium, Spain and Germany not covered
  - [`regional/africa/outbound/transnational.md`](regional/africa/outbound/transnational.md) — read IN ADDITION when a credential was earned on a campus abroad of a foreign school, delivered under a foreign partnership, or is a double/joint diploma (LaSalle Maroc/Tunis, delocalised Québec AEC, Dauphine Tunis)

**If the target market has no file, do not infer from training data** — markets outside this set (Kuwait, Oman, Bahrain, other Middle East and Asian markets…) do not form a bloc: conventions vary more inside that group than between Europe and North America (Japan, Korea, Taiwan and China have only official-source or career-guide facts, in the [`regional/asia/east-asia/`](regional/asia/east-asia/japan.md) files, the Chinese photo and field conventions being in [`china.md`](regional/asia/east-asia/china.md) rather than summarised here; the rirekisho has an MHLW sample form with photo and age fields, but MHLW says employers may use other forms; the Gulf and Near East files cover foreign workers, not a CV-custom source). Verify with a current local source or ask, label the assumption in the deliverable — and consider contributing the file. The same warning applies *inside* a multi-market file: Singapore and Thailand are neighbouring markets and disagree on nearly every axis (photo, personal data, formality).

## Universal rules (every market)

- In every tense-based convention, the **current role is written in the present tense**, finished roles in the convention's past form.
- Anti-discrimination norms shift everywhere toward *no photo, no personal data* on the CV; when in doubt, omit and tell the user the local custom. **The CV photo rule never applies to LinkedIn** — a profile photo is expected on LinkedIn in every market.
- Employment gaps: present honestly — real month+year dates, no camouflage via year-only ranges; a short neutral mention beats an unexplained hole, and the candidate decides the wording.
- Hobbies/interests: personality signal in France/Germany, filler in the US/UK unless directly relevant — see the market file.
- **Protected titles exist in many fields and jurisdictions** (health, law, finance, engineering…). The market files give known cases; the list is never exhaustive — check the target country's professional regulator for any regulated-sounding field. Rule of thumb everywhere: header title = unregulated role name + degree in parentheses; the degree carries the professional signal legally.
- **Gloss local institutions and diplomas** for foreign readers: keep the original name + a short gloss rather than a lossy translation. The gloss may only restate what the fact sheet says; any explanation of your own is an addition — flag it to the user for approval, never print it unapproved (SKILL.md: page text is facts only). When you judge the target recruiter likely does not know the school or degree (school location in the facts vs the job's location), the gloss shows the degree's value through a reference that reader already trusts: the accreditation they recognize, or the equivalent degree in their own system (North-American case: [`regional/north-america/common.md`](regional/north-america/common.md)); never through size, rankings or reputation claims, and still only what the fact sheet supports.
- **Translation is adaptation, not word-mapping.** Watch for calques (FR→EN "within a team" → "on a team"); include a native-reviewer pass in the adversarial loop for any translated version.
- Set `lang:` on `#set text(...)` per document — it drives hyphenation and smart-quote behavior.
- **The target market caps the visual audacity dial, never raises it.** A conservative target market forces `sober` ([`references/design/core.md`](design/core.md) § colour; `scripts/pick_design.py --conservative`), whatever the candidate's field or the design family. Whether a market is conservative for this purpose is established the same way as everything else in this file — the market's own file, current sources, or the user — never assumed from training data, and the assumption gets labelled in the deliverable when it cannot be verified. A market may also cap it *below* the candidate's request; the dial is only ever raised by the explicit request of the candidate or user.
- **Cautions the market files compress:** **us-letter is firm only in North America and Philippines print; Mexico, Chile and Colombia are LOW confidence** (see [`regional/latin-america/mexico.md`](regional/latin-america/mexico.md), [`chile.md`](regional/latin-america/chile.md) and [`colombia.md`](regional/latin-america/colombia.md)); **a national ID number never belongs on a CV in any market listed**; a **Thai** document's Buddhist-Era year (B.E. = CE + 543) must be converted before it reaches a foreign reader; and where a photo is expected, the usual mechanics are formal, front-facing, plain background (convention, no official source; LOW confidence) — Indonesia and the Philippines additionally fix a print size.

## Section names per language

| | FR | EN |
|---|---|---|
| Profile | Profil | Profile / Summary |
| Experience (target field) | Expérience en (domaine) | (Field) Experience |
| Other experience | Autre expérience professionnelle | Other Professional Experience |
| Education | Formation | Education |
| Skills | Compétences techniques | Technical Skills / Skills |
| Soft skills (only with evidence) | Compétences générales | Core Strengths |
| Languages | Langues | Languages |

Derive the target-field section name with the same pattern for any field ("Expérience en soins infirmiers", "Nursing Experience"). Keep names close to conventional stems — a qualifier after a conventional stem is safe; fully exotic names risk ATS misclassification.

**Accepted variants** (the lexical skeleton is part of the anti-clone system — [`references/design/core.md`](design/core.md) § Section labels; each design family carries its own defaults and `scripts/pick_design.py` draws a variant per candidate):

| | FR | EN |
|---|---|---|
| Profile | Profil · Sommaire | Profile · Summary · Professional Summary |
| Skills | Compétences techniques · Compétences et outils · Expertise | Technical Skills · Skills & Tools · Skills · Expertise |

**Education**, **Languages** and the experience sections do NOT vary: their stems are what ATS section classifiers key on. Where a market file names one convention explicitly, that wins over the draw.
