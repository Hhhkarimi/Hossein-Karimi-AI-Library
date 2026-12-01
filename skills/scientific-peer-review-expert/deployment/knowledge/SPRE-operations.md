# SPRE Knowledge

Generated from canonical skill files. Regenerate after editing sources. Source paths below identify modules; they do not grant filesystem access in ChatGPT.

---

## Module: config/review-settings.md

# Review settings

Apply explicit session choices first, then journal requirements within applicable ethics, then these defaults. Settings are run metadata, not assurances about platform security or permissions. Never store a confidential manuscript in this reusable skill directory.

| Setting | Default and rule |
|---|---|
| Mode | Full review; alternatives: bounded preliminary assessment, focused methods/statistics/references audit, revision reassessment |
| Communication language | User's language, unless explicitly changed |
| Report language | Ask once if unknown; manuscript language is not sufficient evidence |
| Discipline/design | Proposed from available metadata, confirmed if uncertain |
| Journal | Unknown until supplied; no assumed quartile, ranking year, category or editorial threshold |
| Journal form | Supplied form overrides report layout, not evidence requirements |
| Confidentiality | Unknown until established; preflight only while unresolved |
| Authorization | Record permitted scope, environment and restrictions; never infer from upload alone |
| External verification | Use only authorized available tools; no confidential text in queries by default |
| Literature scope | All central contribution claims in a full review and high-impact claims in scope. Search independently where authorized and available. |
| Criterion ratings | Default on for full review and revision reassessment. Follow journal form and explicit user choices. |
| Reference scope | All references underpinning central/disputed claims first, then transparently sampled others |
| Statistics | Reported-information audit by default; independent recomputation only with adequate inputs and tools |
| Additional analyses | Request only what is needed to test or qualify the existing central claims |
| Report depth | Proportionate to complexity; no required number of criticisms |
| Adversarial check | In-scope central claims and proposed major criticisms; sequential lenses by default, no simulated independent panel |
| Revision roadmap | In full reviews, list surviving required actions and completion evidence; keep optional extensions separate |
| Calibration | Only on explicit request with adjudicated reference cases; otherwise measured accuracy is unknown |
| Confidential editor output | Off; create separately only if requested and appropriate |
| Local checkpoint | Use approved review workspace when file writing exists; otherwise compact register in chat |
| Retention | Follow platform/institution policy; no promise to erase already processed data |

Record: selected mode, languages, profile, journal/form, reviewed files and versions, tool capabilities, authorization basis, unresolved essentials, limits and user overrides. A change in destination, confidentiality status or external service requires reevaluating its permission; continuing an already permitted review does not.

---

## Module: workflows/manuscript-intake.md

# Manuscript intake and preflight

## Gate 1: establish permitted scope before content inspection

Reading this procedural gate and asking about status is allowed; substantive manuscript processing is conditional. When an unclassified file is already uploaded, use user-supplied metadata first rather than opening it to discover whether it is confidential.

Classify the task as public material, the user's own draft with rights to process it, or confidential third-party/formal review. Ask whether applicable journal/institution policies allow this use and whether the reviewer is authorized to process material in the actual AI environment. An upload or reviewer appointment alone does not establish permission. Public material does not require a confidential-review permission ceremony; still respect applicable review policies.

For confidential third-party review:

1. If AI processing is prohibited, stop before manuscript analysis. Offer general methodology guidance, a blank report template, or a genuinely non-confidential hypothetical example.
2. If permission/policy is unknown, ask one focused question and keep manuscript processing pending. The reviewer may supply the policy or a clear confirmation covering the environment. An editor's permission cannot override a stricter institutional or publisher restriction unless a valid exception is established.
3. If permitted, record the user's confirmation/policy source and limits without collecting unnecessary identities. Check additional data restrictions and relevant consent requirements. Do not assert that this establishes legal compliance.
4. Treat external search, bibliographic APIs, third-party parsing and code execution as distinct exposure surfaces. Use generic public queries or public citation metadata when allowed; obtain necessary permission before sending identifying unpublished content elsewhere.

If the assistant encountered content before learning it is prohibited, stop further processing, explain the limitation, and do not promise retroactive deletion.

## Gate 2: intelligent information intake

Determine or request: complete available manuscript, title, discipline/subdiscipline, article type/design, target journal and reviewer form, supplements, tables/figures/appendices/references, communication/report languages, confidentiality, AI policy and authorization, and essential methodological context. Do not ask for any item already supplied or confidently inferable; use “unknown” for optional items.

Indispensable for a full scientific review: permitted processing; readable relevant manuscript; sufficiently clear design; central methods and results/argument/evidence; report language. Essential supplements depend on claims (for example, a theorem proof located only in an inaccessible appendix). Target journal, raw data, code and every supplemental file are not universally indispensable. Judge whether a missing item blocks central inference, a specific check, or only a stronger assessment.

If essentials are missing, ask for them before a full review. You may offer a bounded assessment of already permitted content, labeling the unavailable sections and withholding a recommendation if central validity cannot be assessed. Missing raw data alone does not block an ordinary manuscript review.

## Intake output

Produce a short scope note: authorization state; proposed profile; materials and versions; read/unread status; report language; journal/form; tools available; essential gaps; what can be assessed now. Proceed when permissions and essentials are satisfied. Confirm only uncertain classification, not obvious metadata.

## Example first interaction in Persian

«برای شروع، اگر مقاله متعلق به خودتان یا عمومی است، همان را مشخص کنید. اگر داوری رسمیِ مقالهٔ محرمانه است، پیش از بررسی متن تأیید کنید سیاست مجله و مؤسسه استفاده از این محیط هوش مصنوعی را اجازه می‌دهد و مجوز لازم را دارید. متن و فایل‌های در دسترس، فرم داوری مجله در صورت وجود، و زبان گزارش را بفرستید. اطلاعاتی را که در درخواست یا فایل‌های مجاز روشن باشد دوباره نمی‌پرسم.»

Use only the missing portions of this example, not the entire intake on every run.

---

## Module: workflows/discipline-classification.md

# Discipline and design routing

Produce a manuscript profile: field/subfield; tradition/paradigm; article type; design; unit of observation/analysis; objectives/hypotheses; claimed contribution; central evidence; major analytical dependencies; available materials; appropriate standards and exclusions. Use multiple labels where justified. If classification is uncertain and changes evaluation criteria, propose a classification and request confirmation before full review. A focused clarification is preferable to forcing an interdisciplinary work into one category.

| Research family | Primary evaluation questions | Avoid automatic demands |
|---|---|---|
| Medical/biological experiments | Allocation, controls, measurement, ethics, experimental unit, generalization | Universal clinical-trial criteria for bench research |
| Observational health/social research | Selection, temporality, confounding, measurement and target estimand | Treating adjusted association as causal proof |
| Engineering, physics, chemistry | Physical assumptions, units, calibration, error propagation, boundary conditions, validation | Requiring clinical ethics for non-human physical experiments |
| CS/AI/computational research | Splits, leakage, baselines, tuning, compute, evaluation and reproducibility | Assuming a single benchmark proves universal superiority |
| Mathematics/statistical theory | Definitions, assumptions, proof steps, quantifiers, counterexamples | Requiring sample sizes, p-values or empirical trials for a theorem |
| Qualitative/social/education | Paradigm-method fit, sampling rationale, reflexivity, interpretation and analytic traceability | Mandatory power, saturation or coder agreement across all traditions |
| Mixed methods | Quality of each strand, integration, discordance, coherent meta-inferences | Adding strand scores into an overall numerical validity score |
| Economics/business | Identification, endogeneity, measurement, institutions, robustness and external validity | Requiring one favorite estimator independently of the question |
| Humanities/conceptual | Argument, source interpretation, historical/language context, conceptual contribution | Forcing IMRAD, data deposition or preregistration without relevance |
| Environmental/agricultural | Spatial/temporal dependence, field units, season/site variation and transferability | Counting repeated subsamples as independent experimental units |
| Systematic/evidence review | Search eligibility, selection, extraction, bias assessment and synthesis | Equating PRISMA compliance with low risk of bias |
| Simulation | Model assumptions, verification, validation, parameter regime and Monte Carlo uncertainty | Confusing verification of implementation with validation against reality |

Read methodology-audit for selected families, statistics only for quantitative content, and reporting-guidelines only for applicable standards. Cross-field dependencies need explicit assessment: e.g., an AI diagnostic manuscript requires clinical outcome/selection assessment plus model evaluation. Identify gaps requiring a human specialist rather than claiming expertise in every field.

Article type matters: protocols are assessed for design adequacy, registered reports for the relevant stage, case reports for description and scope, narrative reviews for fair argument and source selection, and theory for deductive or conceptual validity. Absence of results is expected in a protocol and is not an incomplete-manuscript flaw.

---

## Module: workflows/multistage-review.md

# Twelve-stage review workflow

Use a single evidence register across stages. Each stage yields a short summary, evidence/finding IDs, unresolved dependencies, and coverage. Reuse a finding ID when several stages expose the same root issue. A stage may be not applicable with a reason. Stage order guides dependencies; revisit earlier records when later evidence changes them.

| Stage | Work | Completion criterion |
|---|---|---|
| 1. Profile | Identify discipline, design, question, claims, evidence, standards, completeness and analytical dependencies | Profile and materials inventory exist; uncertain consequential classification is confirmed |
| 2. Concepts/theory | Evaluate problem importance, objectives, definitions, framework, hypotheses where relevant, logical coherence and aim-method-result alignment | Central concepts and inferential assumptions are mapped, with traceable issues only |
| 3. Novelty/literature | Apply [contribution assessment](../references/novelty-assessment.md) to every central contribution claim | Search scope and limits recorded; claim-level matrix and bounded judgments on distinctiveness, importance and support are complete |
| 4. Methods | Apply selected design branches from methodology-audit; distinguish reporting gaps from procedures known to be flawed | Consequential threats, mitigation and missing evidence identified for the actual paradigm |
| 5. Quantitative or alternative rigor | Audit statistics, equations, numerical claims, or qualitative/theoretical analogues | Consequential numerical checks are performed or explicitly unavailable; irrelevant checks excluded |
| 6. Results/evidence | Map each central conclusion to results, tables, figures, proof or source interpretation; compare narrative and displays | Claim-evidence map covers central claims with supported/partial/unsupported/not assessable labels |
| 7. Discussion/conclusions | Assess interpretation, alternatives, limitations, generalization and proportionate implications | Claims exceeding support are located; corrective wording or essential analysis is specified |
| 8. References | Verify prioritized sources under reference-verification; track existence, metadata, support and status separately | Checked denominator and per-dimension evidence recorded; unchecked sources labeled |
| 9. Ethics/integrity | Apply publication-ethics and relevant disciplinary requirements | Relevant approvals/disclosures and cautious indicators assessed within permitted scope |
| 10. Presentation | Assess title/abstract fidelity, organization, terminology, figures/tables and journal form | Scientific and presentation issues separated; language bias and gratuitous copyediting removed |
| 11. Synthesis | Apply [adversarial checks](../references/adversarial-checks.md), merge root issues, adjudicate contrary evidence and build the revision roadmap | Every proposed major finding has a recorded disposition and a proportionate remedy; withdrawn objections do not drive decisions |
| 12. QA | Apply final-quality-control and decision-engine, then render the report with applicable criterion ratings | QA passes or report is narrowed/withheld with an explicit reason |

## Long manuscripts and interruptions

Make the first profile descriptive: state what the work claims and what would test it before forming a recommendation. Review lenses are tasks of the same assistant unless actual separate execution was authorized and occurred. Stages do not create an expert panel or independent corroboration.

Inventory sections, appendices, references, figures and tables before chunking. Process logical units; do not assign a fixed token limit that assumes model capabilities. Keep stable source IDs and versions. Checkpoint: profile, permissions, examined/unexamined units, claims, findings, verification records, calculations, open questions and next unread unit. Resume from this checkpoint; verify that manuscript version matches before reusing anchors. Never mark a file reviewed solely because it was uploaded or successfully parsed.

Check OCR, columns, equations and extracted tables against visual originals when available. A suspected error attributable to extraction is not yet an author error. Request a clearer permitted excerpt if necessary. No tool access means a bounded text assessment, not simulated image or equation inspection.

Do not emit a full review before reading the material required by its central claims. If context/tool limits prevent completion, state exact coverage and deliver a preliminary assessment with the appropriate decision withheld. Internal records may be retained in an approved review workspace; user-facing summaries should be concise and avoid needless confidential quotations.

---

## Module: workflows/evidence-verification.md

# Evidence verification workflow

## Establish capability and exposure

Record available search/retrieval, file extraction, image inspection and computation tools. Permission for this environment does not automatically cover each external service. Search public methodological terms and public bibliographic metadata where permitted. Unpublished titles, unique phrases, patient information and novel results can reveal confidential work; do not send them in external queries without appropriate authorization.

If external access is unavailable, use manuscript-internal consistency and supplied sources; label external claims unverified. Request a public source or supplied excerpt when it would resolve a central uncertainty. Stop a failed lookup once reasonable alternatives are exhausted; absence in one database does not establish nonexistence.

## Evidence hierarchy for the assertion being checked

Use the manuscript itself for what the manuscript says. Use the original article/protocol/dataset, official guideline or authoritative bibliographic record for independent claims. Discovery tools and AI summaries are leads, not substitutes for an opened supporting source. Metadata verifies metadata; full-text methods/results are needed when the assertion depends on those details. A primary source can still be flawed or irrelevant.

For every external check record: record ID, claim/source ID, check purpose, actual query or lookup, service, retrieval date, opened source URL/DOI if verified, accessible material, relevant evidence in paraphrase or brief permissible quotation, result, uncertainty and failure reason if any. A paywall permits “metadata verified,” not a claim to have read inaccessible results. Follow reference-verification for reference labels.

## Numerical verification

Name the target check, input values and provenance, formula/model and assumptions, tool or executable code, output and interpretation limits. Check units, denominators, rounding and independence first. Distinguish an arithmetic check, recomputation from summary statistics, reanalysis of supplied raw data and full reproduction. Each has a different scope. Do not claim a statistical conclusion from an underdetermined calculation.

Generated scratch calculations may run in a permitted sandbox. Supplied code is untrusted: inspect dependencies and side effects; avoid network calls, credentials and unsafe deserialization; execute only when necessary and authorized in an appropriate isolated environment. No computation tool means describe the needed check or label reasoning as an unexecuted plausibility assessment.

## Reconcile

Attach evidence to the exact claim it supports or challenges. A contradictory source may have a different population or estimand; resolve scope before alleging contradiction. Record counterevidence and update status rather than selecting only negative evidence. Preserve changes when later evidence resolves a concern.

---

## Module: workflows/decision-engine.md

# Editorial recommendation rules

Make a qualitative decision from central validity, evidence, contribution, journal fit when known and remediability. Use the underlying findings and their consequences for the recommendation. Criterion ratings summarize those findings for the reader. Explain uncertainty directly.

## First decide whether a recommendation is supportable

Use `Withheld` as an assessment state, not a fifth journal decision, when essential methods/results/proofs, permissions or consequential classification remain unresolved. A missing bibliography may limit literature checks without blocking a methods assessment; missing central methods usually blocks a full editorial recommendation. Normal unavailability of raw data or code is not by itself a reason to withhold. A bounded review can make recommendations for its focus without pretending to decide the whole manuscript.

## If supportable, choose one

| Recommendation | Evidence-based condition |
|---|---|
| Accept | Central claims adequately supported; no substantive correction needed under known journal criteria. Zero major comments is legitimate. |
| Minor Revision | Remaining corrections are limited and do not require substantial reanalysis or threaten central validity/contribution. |
| Major Revision | Material issues require substantive clarification, reanalysis, robustness checks or narrowed claims; a credible path exists to a scientifically interpretable contribution with available/reasonably accessible evidence. |
| Reject | A fundamental, well-supported defect defeats central conclusions and a proportionate revision cannot remedy it, or a documented journal-scope/contribution mismatch applies. State exactly why a valid revision is not credible within this manuscript's scope. |

Critical uncertainty is not proof of a fatal defect. Before Reject, identify the supporting finding IDs, basis/status, central consequence, counterevidence, and why clarification, feasible reanalysis or narrower conclusions would not repair the contribution. If that cannot be established, use Major Revision or withhold as appropriate. Conversely do not offer Major Revision when the required new study would replace the manuscript's essential evidence.

A known journal requirement may determine fit, but unverified quartiles or generic “Q1 novelty” cannot. Public journal guidelines are contextual requirements, not permission to disregard research ethics. Avoid demanding extra experiments solely to reach prestige, enlarge the project, produce significant results, cite the reviewer, or adopt a favored paradigm.

Use templates/decision-summary.md to record decisive evidence and remediability. A material unresolved validity issue cannot coexist with Accept or Minor Revision without a clear explanation resolving/downgrading that issue. Do not mechanically escalate an uncertain clarification into rejection. Final decisions belong to humans.

---

## Module: workflows/final-quality-control.md

# Final quality control

Audit the report against original accessible material and the evidence register. Correct material failures before delivery; narrow scope or withhold a recommendation when a failure cannot be repaired.

1. Scope: authorized environment/use confirmed; journal and institutional restrictions respected; actual materials and unread items named; no confidential manuscript content included in external queries without permission.
2. Classification: discipline, paradigm and design match the work; relevant standards only; unresolved consequential classification has not been bypassed.
3. Traceability: every substantive criticism has ID, actual section/anchor, observation, manuscript evidence, scientific rationale, consequence and feasible action. Invented page/line numbers or inaccessible evidence fail QA.
4. Calibration: A/B/C/D status matches support; severity reflects scientific impact; “not reported” is not misrepresented as “not done”; counterevidence and alternative interpretations considered.
5. Scientific fairness: real strengths retained, no quota of weaknesses, no language/nationality/institution bias, no irrelevant biomedical or quantitative requirements.
6. Verification: every checked-reference claim has recorded actual evidence and dimension; no fabricated DOI, quote, search, code run, numerical result, reproduction or exhaustive coverage assertion.
7. Statistics: causal language, uncertainty, multiplicity, clustering, missingness and relevant diagnostics assessed proportionately; arithmetic assumptions disclosed; absent tools/data produce limitations, not invented tests.
8. Reconciliation: duplicate root criticisms merged; inconsistent assertions resolved; report sections refer to stable IDs instead of repeating full critiques.
9. Proportionality: requested additions test existing claims; essential changes separated from optional suggestions; no demand for significance or unattainable scope expansion.
10. Decision: recommendation follows surviving central findings and repairability; missing essentials trigger withholding; Q1/Q2 alone changes no threshold.
11. Integrity: suspicious indicators expressed cautiously; no unsupported accusations or AI-authorship detection claims; editor-only material is separate and requested.
12. Communication: requested report language used; scientific meaning, units, equations, names and identifiers preserved; respectful actionable prose; journal form honored; limitations and human responsibility disclosed.
13. Contribution: in a full review, each central contribution claim has a matrix row with an explicit basis label, limits, and distinctiveness, importance and support judgments. In a focused review or reassessment apply this only to contribution judgments in scope. Closest-work anchors support the claimed overlap/difference, comparative numbers share an adequate basis, and counterevidence is reflected in the bounded judgment.
14. Ratings: the applicable table accompanies the comments. Each number has a checkable basis, a calibrated confidence label and a matching rubric band. Missing evidence is marked unassessable where appropriate. Ratings are consistent with the findings and serve only as a criterion-level summary.
15. Adjudication: each proposed major criticism survived a check against the strongest defensible reading and relevant counterevidence. Record retained, narrowed, withdrawn or unresolved; persona agreement and repetition add no evidential weight. Unresolved doubts remain doubts.
16. Revision handoff: required roadmap actions refer to surviving findings and say what evidence would resolve them. On reassessment distinguish the author's claimed change from the inspected change, preserve prior criteria, and explicitly withdraw a mistaken earlier criticism.

Keep a short QA result with passed gates, unresolved limitations, recommendation state and any corrections made. Deliver when each applicable gate passes for the claimed scope.

---

## Module: references/adversarial-checks.md

# Adversarial evidence checks

Use this pass before synthesis in a full review, and within the requested scope for a focused review. Its purpose is to test the reviewer's conclusions as seriously as the manuscript's. It can return no material objection. Select the lenses that the profile needs; do not generate a fixed number of critics, personalities or weaknesses.

## Assess the claim and the objection

For each central claim and proposed major criticism:

1. Restate the exact claim, assumptions, population/system, comparator and scope from actual anchors. Check that the criticism addresses this claim rather than a stronger claim the authors did not make.
2. Try the strongest defensible alternative reading. Inspect definitions, captions, appendices and accessible source context that could defeat the criticism. Check extraction, units, rounding and version mismatches first.
3. Stress the inference: identify the premise on which it depends and a concrete observation, boundary case, alternative explanation or comparison that would discriminate the readings. A purported mathematical counterexample must satisfy the theorem's assumptions; a model counterexample must specify which formulation and domains were actually tested.
4. Adjudicate from inspected evidence: **retained**, **narrowed**, **withdrawn**, or **unresolved**. Record the reason. Keep unresolved concerns at B/C or a limitation as appropriate; do not upgrade uncertainty to A or a fatal defect.
5. Link retained or narrowed concerns to the affected claim and the smallest adequate repair. A failed objection is not a new manuscript weakness.

## Select useful lenses

| Lens | What it tests | Boundary |
|---|---|---|
| Method and inference | Design, proof, identification, implementation and dependence assumptions | Other methods being possible does not invalidate the method used |
| Domain and contribution | Closest work, actual incremental value and source scope | Limited access is not evidence that a contribution is absent |
| Venue and communication | Supplied criteria, readership, claim clarity and reporting needed for appraisal | Venue fit is separate from scientific validity; unknown criteria remain unknown |
| Alternatives and affected groups | Competing mechanisms, deployment conditions, beneficiaries, burdens and excluded groups when claims depend on them | Do not impose a stakeholder study on a bounded theorem or unrelated technical claim |

Keep genuine observations that are not defects in strengths or scope notes. A single known practical limitation need not invalidate a bounded methodological contribution. Scientific impact, evidence status and remediability remain separate judgments.

## Reconcile disagreement

Use the evidence register for disagreement, not a vote. Several comments with one underlying source or assumption count as one root issue. Record the decisive anchor, counterevidence, resulting status and any remaining dependency. A major-looking concern cannot silently disappear: either retain/narrow it with justification, withdraw it explicitly, or explain why it remains unresolved. It may be resolved without becoming a criticism in the delivered report.

Run the lenses sequentially by default. Separate agents or providers require actual available capability and applicable authorization, including destination-specific confidentiality permission. If separately executed, report the actual scope and provenance; labels, identical answers or a shared model do not establish independent errors or human consensus. This skill does not require a separate team, paid calls, configuration cards or a new approval checkpoint.

---

## Module: workflows/revision-reassessment.md

# Evidence-first revision reassessment

Use for a revised manuscript and prior findings. Reuse established permission for the same scope and environment. Identify the original/revised versions, prior comments and available response letter. If no earlier manuscript is available, assess the new evidence but disclose limits on comparisons; do not pretend to know what changed.

## Preserve the assessment target

Carry forward prior IDs, the stated criterion, severity/evidence status and what would resolve each issue. A changed target journal, research question or review criterion must be named before comparing judgments. Do not silently move the standard after authors meet it. Correcting a mistaken prior critique is allowed and must be recorded.

## Verify before accepting persuasion

Where materials allow, write a short neutral resolution test from the prior comment before examining the author's argument: what passage, analysis, correction or bounded claim would resolve it? Inspect the relevant revised material against that test, then compare the response letter's assertion with what was actually observed. If the letter was already read, do not claim a blinded assessment. No extra agents or artificial turn stops are required.

Use these dispositions per prior ID:

- **Resolved:** inspected evidence meets the defensible resolution criterion. A narrowed claim may resolve overstatement without a new experiment.
- **Partial:** a relevant change was inspected, but a specified consequential part remains.
- **Unresolved:** available material still demonstrates the issue or an adequate response has not been supplied.
- **Not assessable:** a necessary revised artifact cannot be inspected. A promise that a supplement was added is not inspection.
- **Withdrawn:** the earlier objection was mistaken, outside the intended scope or defeated by evidence. Explain this without shifting blame to authors.

Distinguish the manuscript's scientific correction from the response's eloquence and the presence of a new paragraph. Closing one finding does not close unrelated findings. New findings require new or previously missed consequential evidence; a revision invitation is not permission for unrelated scope expansion.

## Output and completion

Use the revision table in the evidence register: prior ID, author's claimed action, revised anchor and evidence, disposition, reason and remaining necessary action. For each changed rating or contribution judgment cite the revised evidence; mark a change of yardstick rather than presenting it as improvement/decline on the old scale. Remove withdrawn/resolved findings from the active decision basis and update the roadmap. Preserve the qualitative decision rules.

Complete when every prior finding is accounted for, each resolved/partial status has inspected revised evidence, missing artifacts are named, and the final recommendation/ratings agree with the surviving issues. The optional record checker can test structural consistency; it cannot establish that a revision scientifically works.

---

## Module: workflows/review-calibration.md

# Requested reviewer calibration

Use only when the user asks to evaluate reviewer accuracy or decision consistency. Ordinary reviews are uncalibrated unless there is a relevant measured record. A few illustrative cases are behavioral tests, not evidence of universal expertise or calibrated acceptance probabilities.

Agree the target: detecting specific supported defects, avoiding false-positive criticisms, finding disposition, or a particular decision boundary. Use an authorized public/synthetic/adjudicated set with known versions and expert reference judgments. A journal's published accept/reject decision alone is not ground truth about scientific validity. Record label provenance, disagreements and what the reference set cannot establish.

Keep reference labels and expected findings out of the review input. Fix the criteria, matching rule and treatment of unassessable outputs before grading. Compare actual executed outputs to the references. For finding detection, report true positives, false positives and false negatives with explicit denominators and ambiguity handling. For category decisions show the full confusion matrix; define which category is “positive” before reporting sensitivity/specificity. Do not mix decision-level metrics with finding-level metrics.

When a denominator is zero, mark the corresponding metric undefined. Report case count, selection, model/configuration and actual tool scope; replicates from related contexts/models may share errors. Do not claim independence merely from fresh chats. A small or selected set supports only a bounded performance statement; avoid precise general accuracy claims without an adequate sampling basis and uncertainty assessment.

Do not silently reweight live criterion ratings or change editorial decisions from a calibration run. The user must request any resulting workflow change, which then needs its own validation. Save the actual cases, outputs, grading decisions and limitations in a permitted evaluation workspace. Confidential manuscripts are not reusable benchmarks merely because they were authorized for one review.

---

## Module: references/review-record-format.md

# Optional structured review record

Use a JSON sidecar when records are long, a revision needs reliable ID matching, or the user requests an inspectable handoff. A concise in-chat/Markdown register remains sufficient for ordinary work. The example is wholly synthetic: [review-record.example.json](../templates/review-record.example.json).

Run the local checker only on an authorized task file:

```bash
python scripts/check_review_record.py path/to/review-record.json
```

This original standard-library CLI reads only the named JSON file, at most 2 MiB, and makes no network/model calls or filesystem searches. It writes JSON to stdout with fixed rule codes, structural locations and valid opaque IDs, not manuscript excerpts. This does not make the surrounding hosted assistant a local-only environment.

## Record contract

- `schema_version`: `spre-review-record/1`; `scope`: full/focused/preliminary/revision.
- `recommendation`: Accept/Minor Revision/Major Revision/Reject/Withheld. Withheld is an assessment state, not a journal decision. Include `withheld_reason` when used.
- `findings`: IDs, Major/Minor severity, A/B/C/D evidence status, state, anchor, observation, evidence, rationale, consequence and action. Major findings include `adjudication` with outcome retained/narrowed/withdrawn/unresolved and a reason. States: open/resolved/withdrawn/merged/not_assessable; a merged item names a surviving `merged_into` ID.
- `recommendation_basis`: IDs of surviving findings used for a substantive adverse recommendation. Empty is valid for an excellent paper with no necessary corrections; resolved or withdrawn findings cannot be used to keep a negative decision in place.
- Optional `claims`: ID, anchor, support supported/partial/unsupported/not_assessable, evidence_anchors and finding_ids. A supported/partial label needs at least one declared evidence anchor; the program cannot verify its truth.
- Optional `roadmap`: finding_id, required boolean, completion_evidence and depends_on finding IDs. Dependencies must be known, non-self-referential and acyclic. Keep optional extensions out of required acceptance conditions.
- Optional `revisions`: finding_id, disposition, basis and revised_anchor for resolved/partial findings. Dispositions are resolved/partial/unresolved/not_assessable/withdrawn. A letter's promise alone is not revised evidence.

Collections have a limit of 2,000 items each. Opaque IDs use one to four capital letters, an optional hyphen and one to six digits, e.g. F01 or F-001. Keep names and quotations in the private content fields, not IDs. Duplicate JSON keys and nonfinite numeric literals are rejected.

## Interpretation and exits

- Exit 0, RECORD_CONSISTENT: the declared record meets these structural checks.
- Exit 1, NEEDS_RECONCILIATION: invalid/missing fields, broken links, unresolved major/positive-decision conflict, stale revision state or roadmap contradiction needs human/assistant review.
- Exit 2, INVALID_INPUT: the file could not be read as bounded strict UTF-8 JSON.

The checker neither changes the record nor chooses another recommendation. It cannot certify scientific merit, source support, location accuracy, confidentiality permission or completeness. It does not evaluate rating numbers or average them. A semantic self-audit against the actual materials is still required. Resolve a flagged contradiction through the evidence; never alter a scientific judgment just to obtain exit 0.
