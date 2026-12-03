# INR: Incident response

> FICTIONAL DEMO PROJECT. Orrinwick Labs, Inc. and Orrinwick Beacon are invented.

Policy: [POL-INR](../policies/POL-INR.md). Plan: [incident response plan](../incident-response-plan.md).

## KSI-INR-RIR Reviewing Incident Response Procedures

| Field | Design |
|---|---|
| Requirement | Orrinwick must keep reviewing whether its documented incident response procedures work. FedRAMP defines "persistently" (FRD-PER) as a repeated cycle that is intentional, documented and always known. POL-INR documents that cycle for this KSI |
| Policy requirement | POL-INR / INR-1 and INR-3 |
| Resource type | Non-machine (the incident response plan and its review, owned by the CISO) |
| Validation cadence | Every build. VDR-TFR-NMV requires at least every 3 months |
| Static method | `inr-rir-static`. Reads `ir_plan` in `environment/grc-records.json`, `policies/policy-set.json` and the plan. Passes when a POL-INR requirement lists INR-RIR, POL-INR names an owner, `review_cadence_days` is a positive number of 365 or less, and the plan exists with no `TODO` lines |
| Live method | `inr-rir-live`. Reads `ir_plan`, `incidents`, `incident_pattern_reviews`, and measures ages against the run date. Passes when the newest entry in `ir_plan.reviews` is inside the cadence, its `reviewed_by` matches the POL-INR owner, and the review date is on or after every after action report and every quarterly incident review that sets `plan_change_required` |
| Fails when | No POL-INR requirement covers INR-RIR, or POL-INR names no owner. The cadence is missing or longer than 365 days. The plan is missing or still has `TODO` lines. No review is recorded, it is after the run date or older than the cadence, or a person other than the owner recorded it. A report or review required a plan change and no plan review follows it |
| Break test | Static: the outline plan failed the method with "The incident response plan is not finished: TODO on line(s) 14, 17, 20, 23, 26, 29, 32". Live: on 2026-11-21 I set `reviewed_by` to "GRC Lead". The build showed 35 pass and 3 fail, and the method failed with "The plan review was recorded by 'GRC Lead', POL-INR names 'CISO'". Unit tests also cover an overdue review, a review by the wrong person and a plan change with no later review |
| Production source | The document management system or GRC tool: the plan's version history and the CISO's dated approval. The incident tracker for after action reports that require a plan change |
| Gap | The methods prove that the owner reviewed the plan on time and after each required change. They do not prove that the review judged the procedures effective, or that a report correctly decided whether a plan change was needed |
| Status | Verified |

**Decisions.**
- I defined the cycle as annual, and when an after action report (INR-AAR) or a quarterly incident review (INR-RPI) finds that the plan needs to change. A full review after every incident would repeat the after action report. This trigger reviews the plan when the evidence says it is wrong, and it connects the three INR KSIs.
- An outline plan fails the static method. A plan file that exists but has no content is not evidence that procedures are documented.
- The review must be recorded by the role that POL-INR names (CISO). A review with no named owner is weak evidence.
- Plan reviews are a list, and each review is added as a new entry. The approval of version 1.0 on 2026-11-21 is recorded as a review, so the record matches the plan header. Earlier reviews stay as they were.

## KSI-INR-RPI Reviewing Past Incidents

| Field | Design |
|---|---|
| Requirement | Orrinwick must keep looking back at past incidents for repeated causes or weaknesses that were not clear at the time. POL-INR INR-4 documents the cycle |
| Policy requirement | POL-INR / INR-3 and INR-4 |
| Resource type | Non-machine (the quarterly review of past incidents and near misses, by the Security Operations Lead) |
| Validation cadence | Every build. VDR-TFR-NMV requires at least every 3 months |
| Static method | `inr-rpi-static`. Reads `policies/policy-set.json`. Passes when a POL-INR requirement lists INR-RPI and states a review at least every 90 days, the Security Operations Lead as the reviewer, that near misses are reviewed, and that the review lists the incidents it covered |
| Live method | `inr-rpi-live`. Reads `incident_pattern_reviews` and `incidents` in `environment/grc-records.json`, and measures ages against the run date. Passes when the newest review is no older than 90 days, was recorded by the Security Operations Lead and records findings, and every review lists every incident closed after the previous review and up to its own date, and lists no incident that is not recorded |
| Fails when | No POL-INR requirement covers INR-RPI, or the requirement does not state the 90 days, the reviewer, near misses and the list. No review is recorded, the newest is after the run date or older than 90 days, has no findings or was recorded by someone else. An incident closed in a review's period is missing from its list. A review lists an incident ID that is not in the records |
| Break test | Live: on 2026-12-01 I removed INC-003 from the review of 2026-11-20. The build showed 38 pass and 3 fail, and the method failed with "INC-003 closed 2026-10-29 is not listed in the incident pattern review of 2026-11-20". Static: I changed INR-4 back to "The security team reviews ... every quarter". The method failed with "No POL-INR requirement for INR-RPI states a review at least every 90 days" and "... states the Security Operations Lead as the reviewer". Unit tests also cover a missed quarter, an older review that leaves out an incident, an unknown incident ID, the wrong reviewer, a review with no findings and no reviews at all |
| Production source | The incident tracker: its incident and near miss list, and the quarterly review record with the IDs it covered, the causes it found and the reviewer |
| Gap | The methods prove that each quarter has a review by the right person that covered every closed incident and recorded findings. They do not prove that the review found the patterns that were there. The static method checks the policy wording, so a reworded requirement can fail it with no change in practice |
| Status | Verified |

**Decisions.**
- I use 90 days for "every quarter", so a review must happen a little before the calendar quarter ends. INR-4 states the 90 days, so the policy and the check use the same number.
- The Security Operations Lead does the review. INR-4 said "the security team", which is not a role the check can test, and the incident response plan already says the review is led by the Security Operations Lead.
- The review covers all incidents and near misses of any rating. Patterns often show first in small events, as INC-002 and INC-003 show.
- Each review lists the incidents it covered, so the check can prove that none was left out. Every review is checked against its own period, so an edit to an old review is found too.
- A review that finds the plan must change sets `plan_change_required`. INR-RIR then requires a plan review after it.

## KSI-INR-AAR Generating After Action Reports

| Field | Design |
|---|---|
| Requirement | Orrinwick must write an after action report for each incident and carry each lesson into tracked work. The KSI sets no trigger, so POL-INR sets it: every declared incident, reportable or not |
| Policy requirement | POL-INR / INR-2. Incident response plan section 8 |
| Resource type | Non-machine (after action reports, written by the incident lead and approved by the CISO) |
| Validation cadence | Every build. VDR-TFR-NMV requires at least every 3 months |
| Static method | `inr-aar-static`. Reads `policies/policy-set.json` and the incident response plan. Passes when a POL-INR requirement lists INR-AAR and states a report for every declared incident, reportable or not, the 10 business day limit and approval by the CISO, and the plan's after action section is written, has no `TODO`, requires a report for every declared incident and names the CISO as approver |
| Live method | `inr-aar-live`. Reads `incidents` in `environment/grc-records.json`, and measures against the run date. For every closed incident that is not a near miss, reportable or not, passes when the report is dated on or after closure, within 10 business days and not after the run date, was approved by the CISO, and records at least one lesson with a ticket or change reference for each |
| Fails when | No POL-INR requirement covers INR-AAR, or it lacks the scope, the limit or the approver. The plan has no after action section, the section is empty, has `TODO`, limits the scope or does not name the CISO. The incident records are missing or empty. A closed incident has no report, a report before closure, after the run date or later than 10 business days, a report approved by someone else, no lessons, or a lesson with no reference |
| Break test | Live: on 2026-12-02 I removed the `ref` from the INC-004 lesson for SEC-219. The build showed 39 pass and 3 fail, and the method failed with "INC-004 lesson 'Alert the on-call responder when a directory sync from an agency fails' has no ticket or change reference". Static: I changed INR-2 back to "Each FedRAMP Reportable Incident, and each incident rated N2 or above". The method failed with "... does not state a report for every declared incident, reportable or not" and "... does not state approval by the CISO". Unit tests also cover a late report, no report for a non-reportable and for a reportable incident, a near miss with no report, no lessons, the wrong approver, a report before closure or after the run date, no incident records, and a data test that only reportable incidents carry a PAIN rating |
| Production source | The incident tracker: the reportability decision and reason, the PAIN rating for a reportable incident, close date, a linked report with its approval, and the backlog tickets raised from each lesson |
| Gap | A ticket reference shows that a lesson entered the backlog. It does not prove that the change was made: SEC-212 from INC-001 is still open, and the quarterly review (INR-RPI) is where that shows. Business days skip weekends but not federal holidays. The methods do not check the report's content against the six parts in plan section 8. FedRAMP report times (IIR, OIR, FIR) belong to the IEC rules, not this KSI; INC-004 records them, and a check for them is planned in the INR design review |
| Status | Verified |

**Decisions.**
- Every declared incident gets a report, reportable or not. KSI-INR-AAR sets no trigger, and FedRAMP's definition of an incident (FRD-INT) includes availability, so a report only for reportable incidents would miss incidents the KSI covers. Near misses are not declared incidents, and the quarterly review (INR-RPI) covers them.
- PAIN ratings apply only to FedRAMP Reportable Incidents. The IEC workflow ends at a "no" reportability decision (IEC-CSO-EFR), so the threshold cannot use a rating, and the first draft's N2 rating on a non-reportable outage was wrong. See SD-006.
- The examples show both paths. INC-001 (SMS outage) is availability only: not reportable, no rating, no FedRAMP reports, and an after action report under Orrinwick's own process. INC-004 (directory sync failure) exposed one agency's alert content to a former responder: reportable, rated N2 after a default N5, with initial, ongoing and final reports inside the N2 timeframes, and an after action report.
- Each lesson needs a ticket or change reference. A yes or no flag set by a person is weak evidence, so `lessons_incorporated` is replaced by a `lessons` list on every incident.
- The CISO approves each report, as POL-INR INR-2 and plan section 8 say. A report with no approval is a draft.
- An empty incident record fails. With no records, the method has nothing to check and proves nothing (issue #44).
