# ISO 9241 and ISA-101 Traceability List

This list is the deliverable for requirement SW-F11 (frontend PRD) and for the "display-requirements list traceable to ISO 9241" in the F2 spec. For each principle of the standards the team applies, it names the requirement IDs that carry the principle, how the principle is checked, the phase that proves it, and a status. It is principle-level only (decision D-11): it makes no claim of clause-by-clause conformance with any ISO 9241 part or with ANSI/ISA-101.01. Which requirement carries which principle is a research judgement (assumption A1), so the owner reviews the list before it binds Phase 2, Phase 3 or the dashboard-detail phases.

## How to read this list

Each standard has one table with one row per principle. A principle appears once and has exactly one status. A requirement ID may appear under several principles.

The columns:

- Principle: the name as the standard publishes it.
- Definition: the standard's own wording, in quotation marks, with its clause. Anything that is not the standard's wording is labelled as a retailer abstract or a secondary source.
- Requirement IDs: the IDs in REQUIREMENTS.md that carry the principle. UI-17, UI-18 and UI-19 are gap requirements the owner approved at plan 01-03 (D-14); plan 01-08 added them to REQUIREMENTS.md.
- How checked: the test or review that shows the principle is met, or the reason a row is not applicable.
- Proved in: where the check runs. SD-1, SD-2 and SD-3 are the software-dashboard workstream's Phases 1 to 3. DD-1 and DD-2 are the dashboard-detail workstream's Phases 1 and 2.
- Status: exactly one of the values below.

The status values:

- covered: at least one requirement carries the principle and a check is named.
- partial: requirements carry part of the principle; the row says what is missing.
- A gap starts as a requirement drafted below for the owner to decide (D-14). Every gap in this list has now been decided, so each carries one of the next two statuses.
- gap (approved): the owner approved the drafted requirement and it has been added to the requirements documents.
- gap (rejected): the owner declined the drafted requirement; the gap stays visible here with the owner's reason.
- not applicable: the principle does not apply to this dashboard; the row gives the reason.
- process evidence: the principle governs how the project works, so its evidence is documents and phase artifacts, not a screen requirement.

ISO 9241-110 clause 4.5 allows a principle to carry reduced weight or to be left out with a reason. It reads: "Each of the principles needs to be considered in analysis, design and evaluation. However, principles can vary in their relative importance depending on the context of use and any constraints on the design." That is why some rows below are not applicable instead of forced onto a requirement.

Requirement IDs that belong to the PRD, such as SW-F11 and SW-NF1, are named only in prose; the tables cite only IDs from REQUIREMENTS.md.

## Sources and editions

All wording in quotation marks was read from the documents named below. The ISO Online Browsing Platform and the ANSI webstore returned HTTP 403 to automated fetches, so the ISO texts were read as publisher previews (iTeh Standards PDF previews, which reproduce the cover, contents, foreword, introduction, scope and early clauses) and the ISA text as a table-of-contents excerpt. Clause bodies beyond the previews are paywalled and were not read.

| Standard | Title as published | Edition | How it was read |
|----------|--------------------|---------|-----------------|
| ISO 9241-11:2018 | Ergonomics of human-system interaction - Part 11: Usability: Definitions and concepts | Second edition, 2018-03 | Publisher preview, cover. The definitions are quoted in Parts 110 and 210, each tagged as sourced from ISO 9241-11:2018 |
| ISO 9241-110:2020 | Ergonomics of human-system interaction - Part 110: Interaction principles | Second edition, 2020-05; replaces ISO 9241-110:2006 | Publisher preview, cover, foreword and clause 4 |
| ISO 9241-112:2025 | Ergonomics of human-system interaction - Part 112: Principles for the presentation of information | Second edition, 2025; cancels and replaces ISO 9241-112:2017, which has been technically revised | Final Draft (ISO/FDIS 9241-112:2025, voting ended 2025-05-06) and the 2017 preview. Publication of the final text was not confirmed on ISO's own page |
| ISO 9241-171:2025 | Ergonomics of human-system interaction - Part 171: Software accessibility | December 2025; replaces ISO 9241-171:2008, titled Guidance on software accessibility | Retailer abstract (AFNOR). Clause content not read |
| ISO 9241-210:2019 | Ergonomics of human-system interaction - Part 210: Human-centred design for interactive systems | Second edition, 2019-07; a minor revision of ISO 9241-210:2010 | Publisher preview, cover, foreword, scope and clause 5.1 |
| ANSI/ISA-101.01-2015 | Human Machine Interfaces for Process Automation Systems | Approved 9 July 2015 | ISA table-of-contents excerpt and introduction; isa.org pages. Clause bodies not read |

Assumption A8: the 2025 text of Part 112 was read as a Final Draft and the 2025 text of Part 171 only as a retailer abstract. The owner chose the 2025 editions of Parts 112 and 171 at Task 2 of plan 01-03 (2026-11-26), over the 2017 and 2008 editions most teaching material still names. The principle names are the same under either edition.

## ISO 9241-110:2020 Interaction principles

Part 110 clause 4.1 lists seven principles. It says: "The order in which the principles are presented here does not imply any priority". The 2020 edition renamed "dialogue principles" to "interaction principles"; its foreword says "the principle of individualization has been merged into the principle of controllability; a new principle on user engagement has been developed". A 2006-edition list with different names (including error tolerance and suitability for learning) is still taught widely and is not used here.

Scope note: Part 110 clause 1 says "While this document is applicable to all types of interactive systems, it does not cover the specifics of every application domain (e.g. safety critical systems, collaborative work, artificial intelligence features)." That is the published reason ANSI/ISA-101.01 is included below.

| Principle | Definition (verbatim, clause 4.1) | Requirement IDs | How checked | Proved in | Status |
|-----------|-----------------------------------|-----------------|-------------|-----------|--------|
| Suitability for the user's tasks | "An interactive system is suitable for the user's tasks when it supports the users in the completion of their tasks, i.e. when the operating functions and the user-system interactions are based on the task characteristics (rather than the technology chosen to perform the task)." | OVR-01, OVR-02, HEAD-01, FRESH-01, DET-01, DET-02, DET-03, DET-04, DET-05, DET-06 | The first four IDs answer the three overview questions of ch. 2.2; the DET IDs answer questions 4 to 6. Five-second test UI-03 and Phase 3 task success | SD-2, SD-3, DD-1, DD-2 | covered |
| Self-descriptiveness | "The interactive system presents appropriate information, where needed by the user, to make its capabilities and use immediately obvious to the user without unnecessary user-system interactions." | STA-01, UI-08, UI-13, UI-14, UI-15, LBL-01, HEAD-01, UI-16 | Automated wording test for the plain-language rule of ch. 2.3, greyscale screenshot, and UI-03 | SD-1, SD-2 | covered |
| Conformity with user expectations | "The interactive system's behaviour is predictable based on the context of use and commonly accepted conventions in this context." | UI-04, UI-06, UI-07, OVR-01 | Bounding-box test that nothing moves, and format fixtures for UI-06 and UI-07. Note: blue for the weather-based rating departs from the green convention on purpose (ch. 6.4 Why and What) | SD-1, SD-2 | covered |
| Learnability | "The interactive system supports discovery of its capabilities and how to use them, allows exploration of the interactive system, minimizes the need for learning and provides support when learning is needed." | OVR-03, STA-05, HEAD-01 | UI-03 testers, against the ch. 2.1 aim of use without additional guidance. Note: no requirement says how an operator discovers that a card is clickable beyond OVR-03 | SD-2, SD-3 | partial |
| Controllability | "The interactive system allows the user to maintain control of the user interface and the interactions, including the speed and sequence and individualization of the user-system interaction." | UI-12, UI-04, DET-03, DET-06, OVR-03 | Browser test that focus and scroll are unchanged on a refresh. Note: individualization is not applicable because the dashboard is read-only | SD-1, SD-2, DD-1, DD-2 | covered |
| Use error robustness | "The interactive system assists the user in avoiding errors and in case of identifiable errors treats them tolerantly and assists the user when recovering from errors." | STA-02, STA-03, UI-08, UI-14, UI-15 | Fail-safe tests in Phase 1. For this dashboard the use error is reading a late or suspect rating as current (PRD SW-NF1). UI-14 clears itself when a poll succeeds, which is the recovery | SD-1 | covered |
| User engagement | "The interactive system presents functions and information in an inviting and motivating manner supporting continued interaction with the system." | UI-11, UI-12 | Reason: an operator monitoring tool; clause 4.5 allows weighting. UI-11 and UI-12 are restraint requirements, so the dashboard deliberately does not try to motivate or attract | none | not applicable |

## ISO 9241-112:2025 Presentation of information

Part 112 has six principles. The 2025 Final Draft lists them in this order: Detectability; Discriminability; Conciseness; Unambiguous interpretability; Freedom from distraction; Consistency (internal and external). The 2017 edition's contents call the fourth one "Interpretability"; it is the same principle, and the wording of Part 110:2020 Figure 1 uses "unambiguous interpretability" as well.

The exact principle definitions are in clauses 6.x.1 of the paid text, which were not read. The Definition column below holds the standard's own problem statement instead: the Introduction lists the "usability problems with presented information" that each principle prevents, with the same wording in both editions. It is labelled as the standard's problem statement, not as the principle's definition. Part 112's scope also says the guidance "is aimed at helping the user to accomplish tasks" and is "not aimed at the presentation of information for other reasons (e.g. corporate branding or advertising)".

| Principle | Problem it prevents (verbatim, Introduction; the standard's problem statement, not the clause 6.x.1 definition) | Requirement IDs | How checked | Proved in | Status |
|-----------|----------------------------------------------------------------------------------------------------------------|-----------------|-------------|-----------|--------|
| Detectability | "Users do not detect information, although the information is present." | STA-01, UI-02, UI-05, UI-14, UI-16 | Greyscale screenshot and automated accessibility scan | SD-2 | covered |
| Discriminability | "Users cannot discriminate between pieces of information, since they appear to be identical." | UI-05, STA-04, STA-01 | Greyscale screenshot; STA-04 keeps Below normal visibly distinct from Weather-based rating | SD-2 | covered |
| Conciseness | "Users expend unnecessary time in understanding information since the information presented is unnecessarily lengthy." | OVR-02, UI-02, UI-03 | Five-second test, and the column tiers of ch. 4 that keep the overview short | SD-2, SD-3 | covered |
| Unambiguous interpretability | "Users misinterpret information since the meaning of the information is ambiguous." | UI-06, UI-07, UI-08, HEAD-01, LBL-01 | Wording test for ch. 2.3 and format fixtures | SD-1, SD-2 | covered |
| Freedom from distraction | "Users are distracted from information they are focusing on by other information." | UI-04, UI-11, UI-12, UI-05 | CSS search for animation and behavioural tests; UI-05 reserves red for the unreachable state only | SD-1, SD-2 | covered |
| Consistency (internal and external) | "Users do not understand information due to unknown conventions used in the information presented." | UI-05, UI-06, UI-07, OVR-01 | Shared-component tests: one badge, one banner, one age algorithm and one clock for every page | SD-1, SD-2 | covered |

## ISO 9241-11:2018 Usability outcomes

Part 11 defines usability as the "extent to which a system, product or service can be used by specified users to achieve specified goals with effectiveness, efficiency and satisfaction in a specified context of use". These definitions are quoted in Part 110:2020 clauses 3.6 and 4.4 and in Part 210:2019 clause 3, each tagged "SOURCE: ISO 9241-11:2018". The Phase 3 usability review measures the three outcomes below. The context of use is defined as the "combination of users, goals and tasks, resources, and environment". The 2018 contents also list outcomes of use beyond the three (accessibility, user experience, avoidance of harm from use, clause 6.6), which this list does not trace separately.

| Principle | Definition (verbatim, quoted in Parts 110 and 210 from ISO 9241-11:2018) | Requirement IDs | How checked | Proved in | Status |
|-----------|---------------------------------------------------------------------------|-----------------|-------------|-----------|--------|
| Effectiveness | "accuracy and completeness with which users achieve specified goals" | UI-03 | At least four of five testers answer correctly for a fixture with all four states present | SD-3 | covered |
| Efficiency | "resources used in relation to the results achieved" (Part 210 adds: "Typical resources include time, human effort, costs and materials") | UI-17 (G-A, approved) | Phase 3 records an operator response time against a bar set before the test (UI-17) | SD-3 | gap (approved) |
| Satisfaction | "extent to which the user's physical, cognitive and emotional responses that result from the use of a system, product or service meet the user's needs and expectations" | UI-17 (G-A, approved) | Phase 3 records each tester's satisfaction rating (UI-17) | SD-3 | gap (approved) |

## ISO 9241-210:2019 Human-centred design process

Part 210 governs how the project works, not what a screen shows, so its evidence is documents and phase artifacts. Its scope reads: "This document provides requirements and recommendations for human-centred design principles and activities throughout the life cycle of computer-based interactive systems. It is intended to be used by those managing design processes". Clause 5.1 lists six principles, quoted below. Clause 7 names four activity groups (understand and specify the context of use; specify the user requirements; produce design solutions; evaluate the design), and Annex B is a checklist for claims of conformance; this list does not use that checklist and claims no conformance.

| Principle | Definition (verbatim, clause 5.1) | Requirement IDs | How checked | Proved in | Status |
|-----------|-----------------------------------|-----------------|-------------|-----------|--------|
| Explicit understanding of users, tasks and environments | "the design is based upon an explicit understanding of users, tasks and environments (see 5.2)" | UI-01, UI-03 | Documents: ch. 2 of the requirements document (the operator, the questions, the plain-language rule) and ch. 6.1 (screen and viewing distance) | SD-1 | process evidence |
| Users involved throughout design and development | "users are involved throughout design and development (see 5.3)" | UI-03, UI-19 (G-C, approved) | Users take part only at the Phase 3 test, so this row is partial. G-C adds a domain-user review of the overview design before that test (UI-19) | SD-3 | partial |
| Design driven and refined by user-centred evaluation | "the design is driven and refined by user-centred evaluation (see 5.4)" | UI-03 | Phase 3 findings are filed against requirement IDs (ROADMAP Phase 3) | SD-3 | process evidence |
| Iterative process | "the process is iterative (see 5.5)" | none: process only | Phases, plans and plan summaries in the planning documents | SD-1, SD-2, SD-3 | process evidence |
| Whole user experience | "the design addresses the whole user experience (see 5.6)" | UI-03, UI-16 | The Phase 3 review covers the overview, History and Forecast pages. The detail view's share is pending until dashboard-detail Phase 2 completes (D-02), so this row is partial; it was process evidence before Phase 3. | SD-3, DD-2 | partial |
| Multidisciplinary skills and perspectives | "the design team includes multidisciplinary skills and perspectives (see 5.7)" | none: process only | Team composition: the Software, Data Science and Power Systems sub-teams named in REQUIREMENTS.md | SD-1 | process evidence |

## ISO 9241-171:2025 Software accessibility

One row, because accessibility is carried by a small set of requirements: UI-16 (WCAG 2.1 AA basis), UI-05 (contrast), UI-02 (minimum text size), STA-01 (not colour alone) and UI-08 (missing values announced), together with the screen-reader announcement contract in the UI design specification. The abstract below is a retailer abstract (secondary source), not the standard's text. The 2008 edition (ISO 9241-171:2008, Guidance on software accessibility) is the one most teaching material still names.

| Principle | Abstract (retailer abstract, AFNOR; secondary source) | Requirement IDs | How checked | Proved in | Status |
|-----------|--------------------------------------------------------|-----------------|-------------|-----------|--------|
| Software accessibility | "sets requirements and gives guidelines for designing software that is accessible to people with a wide range of physical, sensory, and cognitive abilities". The abstract adds that it complements ISO 9241-11 and ISO 9241-210 and does not cover assistive technologies | UI-16, UI-05, UI-02, STA-01, UI-08 | Automated accessibility scan plus keyboard walk-through. Clause-level conformance is not claimed (D-11) | SD-2, DD-1 | covered |

## ANSI/ISA-101.01-2015 HMI for process automation

ANSI/ISA-101.01-2015 is the named HMI safety standard the Project Definition asks for (D-13). Its purpose, verbatim from the Introduction: "The purpose of this standard is to address the philosophy, design, implementation, operation, and maintenance of Human Machine Interfaces (HMIs) for process automation systems, including multiple work processes throughout the HMI lifecycle." The standard says "Clause 4 presents the lifecycle model for the HMI. Clauses 5 through 9 provide additional details to support the lifecycle."

Applicability caveat: ISA-101.01 is written for operator interfaces of process automation systems. This dashboard is a read-only monitoring display fed from a database, so the standard's principles apply by analogy only. The standard's own clause 1.2 Exclusions governs what is excluded, and that text was not read. The standard has no clause for alarms or for colour, so this list does not claim ISA-101 alarm conventions or colour conventions as clause content.

The "What it covers" column below comes only from the verified table of contents. Any gloss beyond the contents is labelled "(secondary source, not verified against the standard)" and comes from a vendor guide (assumption A2); the owner or a copy holder should confirm those glosses before Phase 3 cites them.

| Principle area | What it covers (from the verified table of contents) | Requirement IDs | How checked | Proved in | Status |
|----------------|-------------------------------------------------------|-----------------|-------------|-----------|--------|
| HMI lifecycle and system management (cl. 4) | Clause 4 HMI System Management: system standards, the design process, the implementation stage, the operate stage and continuous work processes. Gloss (secondary source, not verified against the standard): a style guide, with palette, fonts and symbols, is fixed before screens are drawn | none: process only | Documents: the token block of the UI design specification (the style guide) and the Phase 3 review (operate and improve) | SD-1, SD-3 | process evidence |
| Human factors and ergonomics (cl. 5) | Clause 5 Human Factors Engineering and Ergonomics: general principles of HMI design, user sensory limits, user cognitive limits (clause titles only). Gloss (secondary source, not verified against the standard): situation awareness means perceive, comprehend, project | UI-02, UI-05, UI-03 | Computed font sizes, contrast script and UI-03 testers | SD-2, SD-3 | covered |
| Display styles and display hierarchy (cl. 6) | Clause 6 Display Styles and Overall HMI Structure: display styles and display hierarchy; the excerpt names four sample display levels (Figures 3 to 6). Gloss (secondary source, not verified against the standard): level 1 overview, level 2 unit or area, level 3 equipment detail, level 4 diagnostics | OVR-03, DET-06 | Navigation test over the three tiers of ch. 4: overview, detail and technical details | SD-2, DD-1 | covered |
| User interaction (cl. 7) | Clause 7 User Interaction: software methods for user interaction and hardware interfaces; the excerpt includes an example table on numeric decimal formatting. Gloss (secondary source, not verified against the standard): consistent symbols and numeric alignment | UI-06, UI-08 | Format fixtures | SD-2 | covered |
| Performance: access and navigation (cl. 8) | Clause 8 Performance: HMI categories and HMI duty factors; the excerpt includes an example table on access and navigation performance. No gloss | UI-18 (G-B, approved) | A test with a slow database shows the Loading or banner state by 5 seconds for a page and 10 seconds for a refresh (UI-18) | SD-1 | gap (approved) |
| Training (cl. 9) | Clause 9 Training: user training. No gloss | UI-03 | Reason: the dashboard is meant to be read without additional guidance, and UI-03 tests exactly that, so there is no operator training programme to trace | none | not applicable |

## Drafted requirements for gaps

Each gap below was drafted as a requirement and approved by the owner at plan 01-03 (D-14, 2026-11-26). Plan 01-08 added all three to REQUIREMENTS.md and DASHBOARD-REQUIREMENTS.md in the same commit that marks them approved here. An approved requirement binds both workstreams and the Phase 3 review. The IDs were the next free in ch. 6, which ended at UI-16.

### G-A: satisfaction and response time (drafted UI-17)

- Drafted ID: UI-17
- Chapter it would join: ch. 6.2, Hierarchy and the five-second test
- Drafted requirement: The usability review records each tester's satisfaction rating and an operator response time, against a bar the team sets before the test.
- Done when: the Phase 3 results table has both a satisfaction rating and a response time for every tester, and the bar was written down before the first test.
- Principle it closes: ISO 9241-11 satisfaction, and the numeric bar for efficiency. ROADMAP Phase 3 criterion 3 already names an operator response time against a numeric bar the team sets; UI-17 now carries it.
- Proved in: SD-3
- Status: gap (approved), owner decision of plan 01-03, on the Phase 3 (SD-3) Requirements line

### G-B: how fast a page answers (drafted UI-18)

- Drafted ID: UI-18
- Chapter it would join: ch. 6.8, Loading, error and empty states
- Drafted requirement: A page and a refresh show their values or an explicit state within a stated number of seconds. As approved, the starting thresholds are 5 seconds for a page and 10 seconds for a refresh.
- Done when: a test with a slow database shows the Loading or banner state by the stated time.
- Principle it closes: ISA-101.01 clause 8 access and navigation performance, and the Part 110 recommendation for a clear indication of processing status. The Phase 1 design values are a 5 s render budget and a 10 s refresh abort; UI-18 now puts a requirement behind them.
- Proved in: SD-1 (changed from SD-3 by the owner, because Phase 1 already builds the behaviour; the Phase 1 verification must cover it with a stated-time test)
- Status: gap (approved), owner decision of plan 01-03, on the Phase 1 (SD-1) Requirements line

### G-C: a domain user reviews the design early (drafted UI-19)

- Drafted ID: UI-19
- Chapter it would join: ch. 6.2, Hierarchy and the five-second test
- Drafted requirement: A domain user, an operator or a team member acting as one, reviews the overview design before the Phase 3 test, and each finding is filed against a requirement ID.
- Done when: a review record names the reviewer and the date, is dated before the Phase 3 test, and every finding in it carries a requirement ID.
- Principle it closes: ISO 9241-210 principle b, users involved throughout design and development. Without UI-19 a real user sees the dashboard only at the Phase 3 test.
- Proved in: SD-3
- Status: gap (approved), owner decision of plan 01-03, on the Phase 3 (SD-3) Requirements line

## Residual risks

Browser sleep. To stop a wrong desktop clock from fooling the page, the browser script times each card's age with the browser's monotonic timer (performance.now), never the desktop clock (D-04, FRESH-02). MDN says the specification requires that timer to keep ticking while the operating system sleeps, but "It appears that only browsers on Windows keep ticking during sleep". A search summary reports Chrome on macOS and Linux reading a timer that does not tick in sleep. So on a Mac that sleeps for two hours and wakes with no network, a card can read "Updated 20 min ago" when the rating is really over two hours old, and it will not turn to Data late until the network returns. With the network up nothing goes wrong: the page refreshes as soon as it is visible again and takes the true age from the server. Using the desktop clock as a second check would fix sleep but would break the wrong-desktop-clock test, so it is not an option.

Sleep decision: option-conservative. The owner decided this at plan 01-03 (2026-11-26). It is IMPLEMENTED and tested: plan 01-07 built it in the browser script and `SleepChoiceTests` in `frontend/dlrcore/tests/test_live_browser.py` proves it.

What it means for an operator: when the page becomes visible again after a sleep, it asks Django for fresh values at once. If that refresh fails, every card shows Data late until a refresh succeeds, so a late rating never looks current after a wake with no network. The script still times ages with the browser's monotonic timer only, never the desktop clock, so the wrong-desktop-clock test still holds. The accepted cost: during a server outage, switching tabs and back marks every card Data late even when its rating is under 90 minutes old.

Visible-tab sleep (review WR-01): ACCEPTED by the owner on 2026-11-28. A computer that sleeps with the dashboard tab still visible may fire no `visibilitychange` or `pageshow` on waking, so the sleep rule above does not run. If the next scheduled refresh then fails, cards keep their monotonic-timer ages and are not marked Data late until the network returns. With the network up nothing goes wrong: the next refresh, at most 2 minutes after waking, takes the true age from the server. The owner kept this rather than mark every card late on any failed refresh, which would show Data late on every brief network blip.

## Notes for the owner

- The course documents (Project Definition and System Design Report) quote ISO 9241 as establishing "requirements and recommendations for human-centered design principles applied throughout the development lifecycles of interactive computer-based systems", but that is not Part 210's published wording. Part 210's scope reads as quoted in the Part 210 section above, with the spelling "centred". Either quote the published text or drop the quotation marks. The fix is in course documents outside this phase's document list, so it is a note, not a Phase 1 task.
- The course documents cite "ISO 9241, 2019". The only 2019 edition in this set is Part 210, which fits the scope text they quote.
- ISA-TR101.02, a companion report on HMI usability and performance, may suit the Phase 3 review method. Its date is unsettled (ISA says 2019, the ANSI store says 2022), so it is not cited as a source here.
- ANSI/ISA-101.01 is being adopted by IEC as IEC 63303 according to an ISA article; that adoption status was not checked.
