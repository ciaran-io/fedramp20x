# PIY: Policy and inventory

> FICTIONAL DEMO PROJECT. Orrinwick Labs, Inc. and Orrinwick Beacon are invented.

Policy: [POL-PIY](../policies/POL-PIY.md). Decision: [SD-007](../security-decision-record.md#sd-007-security-investments-are-reviewed-each-year-against-measured-security-goals).

## KSI-PIY-RIS Reviewing Investments in Security

| Field | Design |
|---|---|
| Requirement | Orrinwick must keep reviewing how well its security investments achieve its security goals. FedRAMP defines "persistently" (FRD-PER) as a documented cycle whose status is always known, with no fixed interval, so POL-PIY sets the cycle |
| Policy requirement | POL-PIY / PIY-3 |
| Resource type | Non-machine (the executive team's yearly review of security investments, presented by the CISO) |
| Validation cadence | Every build. VDR-TFR-NMV requires the status of non-machine resources to be validated at least every 3 months. It does not set how often the review itself happens |
| Static method | `piy-ris-static`. Reads `policies/policy-set.json` and `security_goals` in `environment/grc-records.json`. Passes when a POL-PIY requirement lists PIY-RIS and states a review of the effectiveness of security investments at least every 365 days, against the `security_goals` record, with a decision for each investment and a tracked action where a goal was not fully met, and when every security goal has an ID, a goal, a measure and a data source |
| Live method | `piy-ris-live`. Reads `security_investment_reviews` and `security_goals` in `environment/grc-records.json`, and measures against the run date. Passes when the newest review is no older than 365 days and not after the run date, was recorded by the executive team with the CISO presenting, has a summary, and each investment line names a declared goal, a result (met, partly met, not met) and a decision (keep, increase, reduce, stop). Every line that did not meet its goal has a tracked action, and every declared goal is reviewed by at least one line |
| Fails when | No POL-PIY requirement covers PIY-RIS, or it lacks the effectiveness review, the 365 days, the goals record, the decision or the tracked action. The goals record is missing or empty, or a goal has no measure or source. No review is recorded, the newest is after the run date or older than 365 days, was recorded or presented by someone else, or has no summary. A line names an unknown goal, result or decision. A line that did not meet its goal has no action. A declared goal is not reviewed |
| Break test | Live: on 2026-12-04 I removed the SEC-212 action from the credential monitoring line. The build showed 40 pass and 3 fail, and the method failed with "Security investment review dated 2026-11-25: 'Third-party credential monitoring' did not meet its goal and has no tracked action". Static: I changed PIY-3 back to "The executive team reviews security spending against the risk register each year." The method failed with five findings, starting "The POL-PIY requirement for PIY-RIS does not state a review of the effectiveness of security investments". Unit tests also cover a missed year, a review after the run date, an unreviewed goal, an unknown goal, result or decision, the wrong reviewer or presenter, no reviews, no goals, and a goal with no measure |
| Production source | The minutes of the yearly budget review, with each security budget line mapped to a security goal, the measured result from the goal's data source, and the backlog ticket for each line that fell short |
| Gap | The methods prove that each goal was reviewed with a recorded result, decision and action. They do not recompute each result from its data source, so a result recorded as "met" is taken as the executive team recorded it. A later improvement could compare each result with the goal's source on the review date |
| Status | Verified |

**Decisions.**
- Effectiveness is measured against security goals, as the KSI states. PIY-3 used to say "security spending against the risk register", which compares spending with risks rather than results, and no risk register existed to check.
- Each goal is measured from data the repository already holds: restore tests (G1), the identity export (G2), after action report lessons (G3) and the daily validation history (G4). No goal needs a new data source.
- The review is yearly, with the budget. FRD-PER sets no interval, the budget is when investment decisions are made, and the daily run meets VDR-TFR-NMV for the status of the review.
- Each investment that did not fully meet its goal needs a tracked action. The 2026 review shows the loop working: SEC-212, a lesson from INC-001, was overdue when INC-003 repeated its cause, so G3 was not met and funding for credential monitoring was increased.
- Costs are recorded for each line, but the check does not test them. The KSI asks about effectiveness, not the amount spent.
