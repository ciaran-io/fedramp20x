"""Validation methods for my ten GRC-type KSIs.

Each KSI needs two automated methods (rule FRC-CSX-VVK, Class C):
  static - checks what the policy or configuration says must happen
  live   - checks the records that show it did happen

I write the design for each KSI in docs/validator-design/ first. A KSI counts
only after both methods are registered in validators/registry.py. Functions that
still raise NotImplementedError are not registered, so they change no result.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from .base import Env, MethodResult, result, source_findings

STATIC, LIVE = "static", "live"

ROOT = Path(__file__).resolve().parent.parent


def _load(rel: str) -> dict:
    """Read a JSON file from the repository, by path relative to the repo root."""
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _covering_requirements(policy_id: str, ksi: str) -> list[dict]:
    """Return the requirements of one policy that list the KSI (short form, e.g. "INR-RIR")."""
    pol = next((p for p in _load("policies/policy-set.json")["policies"] if p["id"] == policy_id), None)
    if pol is None:
        return []
    return [r for r in pol.get("requirements", []) if ksi in r.get("ksis", [])]


def _age_days(date_text: str | None, as_of: datetime.date) -> int | None:
    """Days from a YYYY-MM-DD date to as_of (the run date). None when no date is recorded."""
    if not date_text:
        return None
    return (as_of - datetime.date.fromisoformat(date_text)).days


def _is_positive_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _newest(records: list[dict], key: str = "date") -> dict | None:
    """The record with the latest date in `key`, ignoring records with no date."""
    dated = [r for r in records if r.get(key)]
    return max(dated, key=lambda r: r[key]) if dated else None


def _business_days(start_text: str, end_text: str) -> int:
    """Weekdays after start up to and including end. Holidays are not counted."""
    start = datetime.date.fromisoformat(start_text)
    end = datetime.date.fromisoformat(end_text)
    days, d = 0, start
    while d < end:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            days += 1
    return days


def _add_business_days(start_text: str, days: int) -> datetime.date:
    """The date that is `days` weekdays after start. Holidays are not counted."""
    d = datetime.date.fromisoformat(start_text)
    while days > 0:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            days -= 1
    return d


# Review deadlines after a change, by SCN change type (POL-CNA CNA-7b).
# None means the type needs no separate review. "before" means a review is also needed before the change.
CHANGE_REVIEW_DAYS = {"transformative": 5, "adaptive": 10, "not_significant": 20, "routine": None}


def _change_review_findings(label: str, changes: list[dict], review_dates: list[str], as_of: datetime.date,
                            deadlines: dict = CHANGE_REVIEW_DAYS) -> tuple[list[str], list[str]]:
    """Shared change-triggered review check.

    For each change, a review must be dated on or after the change and no later than its deadline in business days.
    A transformative change also needs a review dated before the change. Returns (findings, notes): findings are
    overdue or missing reviews; notes are reviews still due, so evidence shows what is pending without failing.
    """
    findings: list[str] = []
    notes: list[str] = []
    for ch in changes:
        kind = ch.get("scn_category")
        if kind not in deadlines:
            findings.append(f"{ch.get('id')}: unknown change type {kind!r}")
            continue
        days = deadlines[kind]
        if days is None or not ch.get("date"):
            continue
        due = _add_business_days(ch["date"], days)
        after = [d for d in review_dates if ch["date"] <= d <= due.isoformat()]
        if kind == "transformative" and not any(d < ch["date"] for d in review_dates):
            findings.append(f"{ch['id']} ({kind}, {ch['date']}) has no {label} before the change")
        if after:
            continue
        if as_of > due:
            findings.append(f"{ch['id']} ({kind}, {ch['date']}) has no {label} by the deadline {due}")
        else:
            notes.append(f"{ch['id']}: {label} due by {due}")
    return findings, notes


def _review_age_findings(label: str, record: dict | None, as_of: datetime.date, max_days: int) -> tuple[list[str], int | None]:
    """Findings for the newest dated review: none recorded, dated in the future, or too old."""
    if record is None:
        return [f"No {label} is recorded"], None
    age = _age_days(record["date"], as_of)
    if age < 0:
        return [f"{label} dated {record['date']} is after the run date {as_of}"], age
    if age > max_days:
        return [f"Newest {label} was {age} days ago, the limit is {max_days} days"], age
    return [], age


def _reviewer_findings(label: str, record: dict | None, expected: str) -> list[str]:
    """A review must be recorded by the role the policy names."""
    if record is None or record.get("reviewed_by") == expected:
        return []
    return [f"{label} dated {record.get('date')} was recorded by {record.get('reviewed_by')!r}, the policy names {expected!r}"]


def _policy(policy_id: str) -> dict | None:
    return next((p for p in _load("policies/policy-set.json")["policies"] if p["id"] == policy_id), None)


def _effective_pain(incident: dict) -> int | None:
    """The incident's PAIN rating. A reportable incident with no rating counts as N5 (IEC-CSO-DPR)."""
    rating = incident.get("pain_rating")
    if rating is None and incident.get("reportable") is True:
        return 5
    return rating


def _needs_after_action_report(incident: dict) -> bool:
    """POL-INR INR-2: every declared incident, reportable or not. Near misses are not declared incidents."""
    return incident.get("near_miss") is not True


def ced_rat_static(env: Env) -> MethodResult:
    """KSI-CED-RAT Reviewing All Training (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: POL-CED requires general, role-specific, secure delivery and incident or recovery training, with a review at least quarterly (read policies/policy-set.json).
    Suggested method_id: "ced-rat-static"
    """
    raise NotImplementedError("Author to write: KSI-CED-RAT static")


def ced_rat_live(env: Env) -> MethodResult:
    """KSI-CED-RAT Reviewing All Training (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: Every person in grc-records training.people has all four training dates within training.cadence_days of as_of, and an effectiveness review exists within the last 100 days.
    Suggested method_id: "ced-rat-live"
    """
    raise NotImplementedError("Author to write: KSI-CED-RAT live")


AAR_MAX_BUSINESS_DAYS = 10  # POL-INR INR-2
AAR_APPROVER = "CISO"  # POL-INR INR-2 and incident response plan section 8


def _plan_section(doc: str | None, heading_text: str) -> list[str] | None:
    """Lines under the first heading that contains heading_text, up to the next level-2 heading. None when absent."""
    if not doc or not (ROOT / doc).exists():
        return None
    lines = (ROOT / doc).read_text(encoding="utf-8").splitlines()
    start = next((n for n, line in enumerate(lines) if line.startswith("#") and heading_text in line.lower()), None)
    if start is None:
        return None
    body = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        body.append(line)
    return body


def inr_aar_static(env: Env) -> MethodResult:
    """KSI-INR-AAR Generating After Action Reports (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: POL-INR covers INR-AAR with a report for every declared incident, reportable or not, within 10 business
    days and approved by the CISO, and the incident response plan has a written after action section that says the same.
    Suggested method_id: "inr-aar-static"
    """
    findings: list[str] = []
    reqs = _covering_requirements("POL-INR", "INR-AAR")
    if not reqs:
        findings.append("No POL-INR requirement covers KSI INR-AAR")
    else:
        text = " ".join(r["text"] for r in reqs)
        for phrase, need in (("declared incident, reportable or not", "a report for every declared incident, reportable or not"),
                             (f"{AAR_MAX_BUSINESS_DAYS} business days", f"the {AAR_MAX_BUSINESS_DAYS} business day limit"),
                             (f"approved by the {AAR_APPROVER}", f"approval by the {AAR_APPROVER}")):
            if phrase not in text:
                findings.append(f"The POL-INR requirement for INR-AAR does not state {need}")
    section = _plan_section(env.grc.get("ir_plan", {}).get("doc"), "after action")
    if section is None:
        findings.append("The incident response plan is missing or has no after action section")
    elif not any(line.strip() for line in section) or any("TODO" in line for line in section):
        findings.append("The after action section of the incident response plan is not written")
    else:
        body = " ".join(section)
        if "every declared incident, reportable or not" not in body:
            findings.append("The after action section of the incident response plan does not require a report for every declared incident")
        if f"the {AAR_APPROVER} approves it" not in body:
            findings.append(f"The after action section of the incident response plan does not name the {AAR_APPROVER} as approver")
    return result("inr-aar-static", STATIC, "policies/policy-set.json#POL-INR",
                  "POL-INR and the plan require an after action report for every declared incident, reportable or not, within 10 business days, approved by the CISO",
                  "POL-INR covers INR-AAR with scope, limit and approver; plan section written and matching", f"{len(findings)} gap(s)", findings)


def inr_aar_live(env: Env) -> MethodResult:
    """KSI-INR-AAR Generating After Action Reports (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: every closed incident that is not a near miss, reportable or not, has an after action report on or after
    closure, within 10 business days and not after the run date, approved by the CISO, with at least one lesson and a
    ticket or change reference for each lesson.
    Suggested method_id: "inr-aar-live"
    """
    incidents = env.grc.get("incidents")
    findings = source_findings(("environment/grc-records.json#incidents", incidents, False))
    in_scope = [i for i in (incidents or []) if i.get("closed") and _needs_after_action_report(i)]
    for inc in in_scope:
        done = inc.get("aar_completed")
        if not done:
            findings.append(f"{inc['id']} closed {inc['closed']} has no after action report")
            continue
        if done < inc["closed"]:
            findings.append(f"{inc['id']} after action report dated {done} is before the incident closed on {inc['closed']}")
        elif datetime.date.fromisoformat(done) > env.as_of:
            findings.append(f"{inc['id']} after action report dated {done} is after the run date {env.as_of}")
        else:
            days = _business_days(inc["closed"], done)
            if days > AAR_MAX_BUSINESS_DAYS:
                findings.append(f"{inc['id']} after action report took {days} business days, the limit is {AAR_MAX_BUSINESS_DAYS}")
        if inc.get("aar_approved_by") != AAR_APPROVER:
            findings.append(f"{inc['id']} after action report was approved by {inc.get('aar_approved_by')!r}, the policy names {AAR_APPROVER!r}")
        lessons = inc.get("lessons") or []
        if not lessons:
            findings.append(f"{inc['id']} after action report records no lessons")
        for les in lessons:
            if not les.get("ref"):
                findings.append(f"{inc['id']} lesson '{les.get('lesson', '')}' has no ticket or change reference")
    reportable = sum(1 for i in in_scope if i.get("reportable") is True)
    return result("inr-aar-live", LIVE, "environment/grc-records.json#incidents",
                  "Every closed incident, reportable or not, has an after action report within 10 business days, approved by the CISO, with a ticket or change reference for each lesson",
                  f"<= {AAR_MAX_BUSINESS_DAYS} business days; approved by {AAR_APPROVER}; every lesson referenced",
                  f"{len(in_scope)} incident(s) need a report ({reportable} reportable)", findings)


def inr_rir_static(env: Env) -> MethodResult:
    """KSI-INR-RIR Reviewing Incident Response Procedures (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: POL-INR covers INR-RIR and names an owner, ir_plan.review_cadence_days is 365 or less, and the plan has no TODO lines.
    Suggested method_id: "inr-rir-static"
    """
    findings: list[str] = []
    if not _covering_requirements("POL-INR", "INR-RIR"):
        findings.append("No POL-INR requirement covers KSI INR-RIR")
    pol = _policy("POL-INR") or {}
    if not pol.get("owner"):
        findings.append("POL-INR names no owner for the plan review")
    plan = env.grc.get("ir_plan", {})
    cadence = plan.get("review_cadence_days")
    if not _is_positive_number(cadence) or cadence > 365:
        findings.append(f"ir_plan.review_cadence_days must be a positive number of 365 or less (found {cadence!r})")
    doc = plan.get("doc")
    if not doc or not (ROOT / doc).exists():
        findings.append(f"The incident response plan document is missing (found {doc!r})")
    else:
        todo = [n for n, line in enumerate((ROOT / doc).read_text(encoding="utf-8").splitlines(), 1) if "TODO" in line]
        if todo:
            findings.append(f"The incident response plan is not finished: TODO on line(s) {', '.join(map(str, todo))}")
    return result("inr-rir-static", STATIC, "environment/grc-records.json#ir_plan",
                  "POL-INR requires a plan review with a named owner, the cadence is 365 days or less, and the plan is written",
                  "POL-INR covers INR-RIR; owner named; cadence <= 365 days; plan with no TODO", f"{len(findings)} gap(s)", findings)

def inr_rir_live(env: Env) -> MethodResult:
    """KSI-INR-RIR Reviewing Incident Response Procedures (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest entry in ir_plan.reviews is inside the cadence, was recorded by the POL-INR owner, and follows every report or review with plan_change_required.
    Suggested method_id: "inr-rir-live"
    """
    findings: list[str] = []
    plan = env.grc.get("ir_plan", {})
    cadence = plan.get("review_cadence_days")
    as_of = env.as_of
    newest = _newest(plan.get("reviews", []))
    last = newest["date"] if newest else None
    # An invalid cadence gives a limit of 0 days, so the method fails here as well as in the static method.
    found, age = _review_age_findings("plan review", newest, as_of, cadence if _is_positive_number(cadence) else 0)
    findings += found
    owner = (_policy("POL-INR") or {}).get("owner")
    findings += _reviewer_findings("Plan review", newest, owner)
    for inc in env.grc.get("incidents", []):
        if inc.get("plan_change_required") is True and inc.get("aar_completed") and (not last or last < inc["aar_completed"]):
            findings.append(f"After action report for {inc['id']} on {inc['aar_completed']} requires a plan change, and no plan review follows it")
    for rev in env.grc.get("incident_pattern_reviews", []):
        if rev.get("plan_change_required") is True and rev.get("date") and (not last or last < rev["date"]):
            findings.append(f"Incident pattern review on {rev['date']} requires a plan change, and no plan review follows it")
    return result("inr-rir-live", LIVE, "environment/grc-records.json#ir_plan",
                  "The plan was reviewed by its owner inside the cadence, and after every report or review that required a plan change",
                  f"<= {cadence} days; reviewed by {owner}; review after each required change", f"{age} days" if age is not None else "no review recorded", findings)

RPI_OWNER = "Security Operations Lead"  # POL-INR INR-4 names this role
RPI_MAX_DAYS = 90  # "every quarter (at least every 90 days)" in POL-INR INR-4


def inr_rpi_static(env: Env) -> MethodResult:
    """KSI-INR-RPI Reviewing Past Incidents (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: POL-INR covers INR-RPI with a review at least every 90 days, by the Security Operations Lead,
    of all incidents and near misses, that lists the incidents it covered.
    Suggested method_id: "inr-rpi-static"
    """
    findings: list[str] = []
    reqs = _covering_requirements("POL-INR", "INR-RPI")
    if not reqs:
        findings.append("No POL-INR requirement covers KSI INR-RPI")
    else:
        text = " ".join(r["text"].lower() for r in reqs)
        for phrase, need in ((f"at least every {RPI_MAX_DAYS} days", f"a review at least every {RPI_MAX_DAYS} days"),
                             (RPI_OWNER.lower(), f"the {RPI_OWNER} as the reviewer"),
                             ("near misses", "that near misses are reviewed"),
                             ("lists the incidents", "that the review lists the incidents it covered")):
            if phrase not in text:
                findings.append(f"No POL-INR requirement for INR-RPI states {need}")
    return result("inr-rpi-static", STATIC, "policies/policy-set.json#POL-INR",
                  "POL-INR requires the Security Operations Lead to review all incidents and near misses at least every 90 days, and to list what each review covered",
                  f"POL-INR covers INR-RPI: <= {RPI_MAX_DAYS} days, {RPI_OWNER}, near misses, list of incidents", f"{len(findings)} gap(s)", findings)


def inr_rpi_live(env: Env) -> MethodResult:
    """KSI-INR-RPI Reviewing Past Incidents (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest incident_pattern_reviews entry is no older than 90 days and not after the run date.
    It was recorded by the Security Operations Lead and records findings. Every review lists every incident
    closed in its period (after the previous review, up to its own date), and lists no incident that is not recorded.
    Suggested method_id: "inr-rpi-live"
    """
    as_of = env.as_of
    reviews = sorted((r for r in env.grc.get("incident_pattern_reviews", []) if r.get("date")), key=lambda r: r["date"])
    newest = reviews[-1] if reviews else None
    findings, age = _review_age_findings("incident pattern review", newest, as_of, RPI_MAX_DAYS)
    if newest is not None:
        if not newest.get("summary"):
            findings.append(f"Incident pattern review dated {newest['date']} records no findings")
        findings += _reviewer_findings("Incident pattern review", newest, RPI_OWNER)
    incidents = env.grc.get("incidents", [])
    known = {inc.get("id") for inc in incidents}
    for i, rev in enumerate(reviews):
        since = reviews[i - 1]["date"] if i else ""
        covered = set(rev.get("incidents_covered", []))
        for inc in incidents:
            if inc.get("closed") and since < inc["closed"] <= rev["date"] and inc["id"] not in covered:
                findings.append(f"{inc['id']} closed {inc['closed']} is not listed in the incident pattern review of {rev['date']}")
        for missing in sorted(covered - known):
            findings.append(f"The incident pattern review of {rev['date']} lists {missing}, which is not in the incident records")
    return result("inr-rpi-live", LIVE, "environment/grc-records.json#incident_pattern_reviews",
                  "The Security Operations Lead reviewed past incidents in the last 90 days and recorded findings, and every review covered every incident closed in its period",
                  f"<= {RPI_MAX_DAYS} days; reviewed by {RPI_OWNER}; findings; every closed incident listed",
                  f"{age} days" if age is not None else "no review recorded", findings)


def piy_res_static(env: Env) -> MethodResult:
    """KSI-PIY-RES Reviewing Executive Support (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: POL-PIY requires a quarterly, minuted executive security review.
    Suggested method_id: "piy-res-static"
    """
    raise NotImplementedError("Author to write: KSI-PIY-RES static")


def piy_res_live(env: Env) -> MethodResult:
    """KSI-PIY-RES Reviewing Executive Support (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: The newest exec_reviews date is within 100 days of as_of and has a minutes_ref.
    Suggested method_id: "piy-res-live"
    """
    raise NotImplementedError("Author to write: KSI-PIY-RES live")


RIS_MAX_DAYS = 365  # POL-PIY PIY-3: each year, at least every 365 days
RIS_REVIEWER = "Executive team"  # POL-PIY PIY-3
RIS_PRESENTER = "CISO"  # POL-PIY PIY-3
RIS_RESULTS = ("met", "partly met", "not met")
RIS_DECISIONS = ("keep", "increase", "reduce", "stop")


def piy_ris_static(env: Env) -> MethodResult:
    """KSI-PIY-RIS Reviewing Investments in Security (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: POL-PIY covers PIY-RIS with a yearly review of the effectiveness of security investments against the
    security goals, a result and a decision for each investment, and a tracked action where a goal was not fully met.
    The security_goals record declares at least one goal, each with a measure and a data source.
    Suggested method_id: "piy-ris-static"
    """
    findings: list[str] = []
    reqs = _covering_requirements("POL-PIY", "PIY-RIS")
    if not reqs:
        findings.append("No POL-PIY requirement covers KSI PIY-RIS")
    else:
        text = " ".join(r["text"] for r in reqs)
        for phrase, need in (("effectiveness of security investments", "a review of the effectiveness of security investments"),
                             (f"at least every {RIS_MAX_DAYS} days", f"a review at least every {RIS_MAX_DAYS} days"),
                             ("security_goals", "the security goals record the review measures against"),
                             ("a decision", "a decision for each investment"),
                             ("tracked action", "a tracked action where a goal was not fully met")):
            if phrase not in text:
                findings.append(f"The POL-PIY requirement for PIY-RIS does not state {need}")
    goals = env.grc.get("security_goals")
    findings += source_findings(("environment/grc-records.json#security_goals", goals, False))
    for goal in goals or []:
        missing = [f for f in ("id", "goal", "measure", "source") if not goal.get(f)]
        if missing:
            findings.append(f"Security goal {goal.get('id', '?')} has no {', '.join(missing)}")
    return result("piy-ris-static", STATIC, "policies/policy-set.json#POL-PIY",
                  "POL-PIY requires a yearly review of how well security investments meet the declared security goals, with a result, a decision and, where needed, a tracked action for each investment",
                  "POL-PIY covers PIY-RIS; each security goal has a measure and a source", f"{len(findings)} gap(s)", findings)


def piy_ris_live(env: Env) -> MethodResult:
    """KSI-PIY-RIS Reviewing Investments in Security (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest security_investment_reviews entry is no older than 365 days and not after the run date, was
    recorded by the executive team with the CISO presenting, and has a summary. Every investment line names a declared
    goal, a result and a decision; every line that did not meet its goal has a tracked action; every declared goal is
    reviewed by at least one line.
    Suggested method_id: "piy-ris-live"
    """
    reviews = env.grc.get("security_investment_reviews")
    findings = source_findings(("environment/grc-records.json#security_investment_reviews", reviews, False))
    newest = _newest(reviews or [])
    age_findings, age = _review_age_findings("security investment review", newest, env.as_of, RIS_MAX_DAYS)
    findings += age_findings
    if newest is not None:
        label = f"Security investment review dated {newest['date']}"
        findings += _reviewer_findings("Security investment review", newest, RIS_REVIEWER)
        if newest.get("presented_by") != RIS_PRESENTER:
            findings.append(f"{label} was presented by {newest.get('presented_by')!r}, the policy names {RIS_PRESENTER!r}")
        if not newest.get("summary"):
            findings.append(f"{label} records no summary")
        goal_ids = {g.get("id") for g in env.grc.get("security_goals") or []}
        lines = newest.get("investments") or []
        if not lines:
            findings.append(f"{label} reviews no investments")
        for line in lines:
            name = line.get("investment", "?")
            if line.get("goal") not in goal_ids:
                findings.append(f"{label}: '{name}' names goal {line.get('goal')!r}, which is not in security_goals")
            if line.get("result") not in RIS_RESULTS:
                findings.append(f"{label}: '{name}' records result {line.get('result')!r}, expected one of {', '.join(RIS_RESULTS)}")
            if line.get("decision") not in RIS_DECISIONS:
                findings.append(f"{label}: '{name}' records decision {line.get('decision')!r}, expected one of {', '.join(RIS_DECISIONS)}")
            if line.get("result") in ("partly met", "not met") and not (line.get("action") or {}).get("ref"):
                findings.append(f"{label}: '{name}' did not meet its goal and has no tracked action")
        for gid in sorted(goal_ids - {line.get("goal") for line in lines}):
            findings.append(f"{label} does not review any investment against goal {gid}")
    return result("piy-ris-live", LIVE, "environment/grc-records.json#security_investment_reviews",
                  "The executive team reviewed every security goal in the last 365 days, with a result and a decision for each investment and a tracked action where a goal was not met",
                  f"<= {RIS_MAX_DAYS} days; {RIS_REVIEWER} with the {RIS_PRESENTER}; every goal reviewed; result, decision and action recorded",
                  f"{age} days" if age is not None else "no review recorded", findings)


def piy_rvd_static(env: Env) -> MethodResult:
    """KSI-PIY-RVD Reviewing Vulnerability Disclosures (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: A disclosure policy URL and inbox are set, and the target response time is stated and matches POL-PIY.
    Suggested method_id: "piy-rvd-static"
    """
    raise NotImplementedError("Author to write: KSI-PIY-RVD static")


def piy_rvd_live(env: Env) -> MethodResult:
    """KSI-PIY-RVD Reviewing Vulnerability Disclosures (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: Every report in vulnerability_disclosure.reports got a first response within response_target_business_days, and last_program_review is within 365 days.
    Suggested method_id: "piy-rvd-live"
    """
    raise NotImplementedError("Author to write: KSI-PIY-RVD live")


def cmt_rvp_static(env: Env) -> MethodResult:
    """KSI-CMT-RVP Reviewing Change Procedures (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: a POL-CMT requirement covers CMT-RVP and sets a yearly review and a review after failed or emergency
    changes, the review cadence is 365 days or less, and the procedure it points to exists.
    Suggested method_id: "cmt-rvp-static"
    """
    findings: list[str] = []
    reqs = _covering_requirements("POL-CMT", "CMT-RVP")
    if not reqs:
        findings.append("No POL-CMT requirement covers KSI CMT-RVP")
    text = " ".join(r["text"] for r in reqs)
    if reqs and "each year" not in text:
        findings.append("No POL-CMT requirement for CMT-RVP sets a yearly review")
    if reqs and "failed or emergency change" not in text:
        findings.append("No POL-CMT requirement for CMT-RVP sets a review after a failed or emergency change")
    proc = env.grc.get("change_procedure", {})
    cadence = proc.get("review_cadence_days")
    if not _is_positive_number(cadence) or cadence > 365:
        findings.append(f"change_procedure.review_cadence_days must be a positive number of 365 or less (found {cadence!r})")
    ref = proc.get("doc") or ""
    path, _, anchor = ref.partition("#")
    if not path or not (ROOT / path).exists():
        findings.append(f"The change procedure reference does not resolve (found {ref!r})")
    elif anchor and not any(p["id"] == anchor for p in _load(path).get("policies", [])):
        findings.append(f"{anchor} is not in {path}")
    return result("cmt-rvp-static", STATIC, "environment/grc-records.json#change_procedure",
                  "POL-CMT requires a yearly review of the change procedure and a review after failed or emergency changes, and the procedure exists",
                  "POL-CMT CMT-3 covers CMT-RVP; cadence <= 365 days; procedure present", f"{len(findings)} gap(s)", findings)


def cmt_rvp_live(env: Env) -> MethodResult:
    """KSI-CMT-RVP Reviewing Change Procedures (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest entry in change_procedure.reviews is inside the cadence and was recorded by the POL-CMT owner.
    Suggested method_id: "cmt-rvp-live"
    """
    findings: list[str] = []
    proc = env.grc.get("change_procedure", {})
    cadence = proc.get("review_cadence_days")
    newest = _newest(proc.get("reviews", []))
    # An invalid cadence gives a limit of 0 days, so the method fails here as well as in the static method.
    found, age = _review_age_findings("change procedure review", newest, env.as_of, cadence if _is_positive_number(cadence) else 0)
    findings += found
    owner = (_policy("POL-CMT") or {}).get("owner")
    findings += _reviewer_findings("Change procedure review", newest, owner)
    return result("cmt-rvp-live", LIVE, "environment/grc-records.json#change_procedure",
                  "The newest review of the change procedure is inside the cadence and was recorded by the POL-CMT owner",
                  f"<= {cadence} days; reviewed by {owner}", f"{age} days" if age is not None else "no review recorded", findings)


# Review deadline in business days after a failed or emergency change (POL-CMT CMT-3).
CHANGE_FAILURE_REVIEW_DAYS = {"failed": 10, "emergency": 10}


def cmt_rvp_change(env: Env) -> MethodResult:
    """KSI-CMT-RVP Reviewing Change Procedures (change-triggered, live).

    Check: every failed or emergency change has a review of the change procedure within 10 business days.
    """
    proc = env.grc.get("change_procedure", {})
    changes = [{"id": c.get("id"), "date": c.get("date"), "scn_category": c.get("type")}
               for c in proc.get("failed_or_emergency_changes", [])]
    dates = [r["date"] for r in proc.get("reviews", []) if r.get("date")]
    findings, notes = _change_review_findings("change procedure review", changes, dates, env.as_of, CHANGE_FAILURE_REVIEW_DAYS)
    observed = f"{len(changes)} failed or emergency change(s), {len(findings)} overdue" + (f"; {'; '.join(notes)}" if notes else "")
    return result("cmt-rvp-change", LIVE, "environment/grc-records.json#change_procedure.failed_or_emergency_changes",
                  "Every failed or emergency change has a review of the change procedure within 10 business days",
                  "review within 10 business days of each failed or emergency change", observed, findings)


def cna_rvp_static(env: Env) -> MethodResult:
    """KSI-CNA-RVP Reviewing Protections (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: POL-CNA requires an annual review of protections (CNA-7a) and a review after each recorded change, with a deadline by SCN change type (CNA-7b).
    Suggested method_id: "cna-rvp-static"
    """
    findings: list[str] = []
    reqs = {r["id"]: r for r in _covering_requirements("POL-CNA", "CNA-RVP")}
    if not reqs:
        findings.append("No POL-CNA requirement covers KSI CNA-RVP")
    text = " ".join(r["text"] for r in reqs.values())
    if reqs and "once a year" not in text:
        findings.append("No POL-CNA requirement for CNA-RVP sets an annual review")
    if reqs and "scope-changes.json" not in text:
        findings.append("No POL-CNA requirement for CNA-RVP sets a review after recorded changes")
    for kind in ("Transformative", "Adaptive", "Not significant", "Routine recurring"):
        if reqs and kind not in text:
            findings.append(f"The POL-CNA requirement for CNA-RVP sets no deadline for {kind.lower()} changes")
    return result("cna-rvp-static", STATIC, "policies/policy-set.json#POL-CNA",
                  "POL-CNA requires an annual review of protections and a review after each change, with a deadline for each SCN change type",
                  "CNA-7a annual; CNA-7b deadlines for all four change types", f"{len(findings)} gap(s)", findings)

def cna_rvp_live(env: Env) -> MethodResult:
    """KSI-CNA-RVP Reviewing Protections (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest protection review is within 365 days of as_of, was recorded by the Platform Lead, has a summary, and lists every protection resource in the IaC plan.
    Suggested method_id: "cna-rvp-live"
    """
    as_of = env.as_of
    newest = _newest(env.grc.get("protection_reviews", []))
    findings, age = _review_age_findings("protection review", newest, as_of, 365)
    if newest is not None:
        if not newest.get("summary"):
            findings.append(f"Protection review dated {newest['date']} has no summary")
        covered = set(newest.get("resources_covered", []))
        for r in env.iac.get("resources", []):
            if r["type"] in PROTECTION_RESOURCE_TYPES and f"{r['type']}.{r['name']}" not in covered:
                findings.append(f"Protection review dated {newest['date']} does not cover {r['type']}.{r['name']}")
    findings += _reviewer_findings("Protection review", newest, "Platform Lead")
    return result("cna-rvp-live", LIVE, "environment/grc-records.json#protection_reviews",
                  "The newest review of protections is no older than 365 days, was done by the Platform Lead and covers every protection resource",
                  "<= 365 days, Platform Lead, all protection resources covered", f"{age} days" if age is not None else "no review recorded", findings)


# Resource types whose protection against denial of service and unwanted traffic the review must cover.
PROTECTION_RESOURCE_TYPES = ("aws_wafv2_web_acl", "aws_lb_listener", "aws_guardduty_detector")


def cna_rvp_change(env: Env) -> MethodResult:
    """KSI-CNA-RVP Reviewing Protections (change-triggered, live).

    Check: every change in mas/scope-changes.json has a protection review inside its deadline (POL-CNA CNA-7b).
    """
    as_of = env.as_of
    changes = _load("mas/scope-changes.json").get("entries", [])
    dates = [r["date"] for r in env.grc.get("protection_reviews", []) if r.get("date")]
    findings, notes = _change_review_findings("protection review", changes, dates, as_of)
    observed = f"{len(changes)} change(s), {len(findings)} overdue" + (f"; {'; '.join(notes)}" if notes else "")
    return result("cna-rvp-change", LIVE, "mas/scope-changes.json",
                  "Every recorded change has a protection review inside the deadline for its SCN change type",
                  "review before the deadline for each change", observed, findings)

def rpl_rro_static(env: Env) -> MethodResult:
    """KSI-RPL-RRO Reviewing Recovery Objectives (static).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check to write: environment/recovery-objectives.json defines rto_hours, rpo_hours and review_cadence_days, and a POL-RPL requirement covers RPL-RRO.
    Suggested method_id: "rpl-rro-static"
    """
    findings: list[str] = []
    obj = _load("environment/recovery-objectives.json")
    for key in ("rto_hours", "rpo_hours", "review_cadence_days"):
        value = obj.get(key)
        if not isinstance(value, (int, float)) or value <= 0:
            findings.append(f"{key} is missing or not a positive number (found {value!r})")
    policies = _load("policies/policy-set.json")["policies"]
    pol = next((p for p in policies if p["id"] == "POL-RPL"), None)
    if pol is None:
        findings.append("POL-RPL is missing from policies/policy-set.json")
    elif not any("RPL-RRO" in req.get("ksis", []) for req in pol.get("requirements", [])):
        findings.append("No POL-RPL requirement covers KSI RPL-RRO")
    return result("rpl-rro-static", STATIC, "environment/recovery-objectives.json",
                  "Recovery time, recovery point and review cadence are defined, and policy POL-RPL requires the review",
                  "RTO, RPO and cadence set; POL-RPL covers RPL-RRO", f"{len(findings)} gap(s)", findings)


def rpl_rro_live(env: Env) -> MethodResult:
    """KSI-RPL-RRO Reviewing Recovery Objectives (live).

    Official statement: see FedRAMP/rules (after `make frmr`, also frmr/fedramp-consolidated-rules.json).

    Check: the newest entry in reviews in recovery-objectives.json is within review_cadence_days of the run date and was recorded by the POL-RPL owner.
    Suggested method_id: "rpl-rro-live"
    """
    findings: list[str] = []
    obj = _load("environment/recovery-objectives.json")
    cadence = obj.get("review_cadence_days")
    as_of = env.as_of
    newest = _newest(obj.get("reviews", []))
    # An invalid cadence gives a limit of 0 days, so the method fails here as well as in the static method.
    found, age = _review_age_findings("review of the recovery objectives", newest, as_of, cadence if _is_positive_number(cadence) else 0)
    findings += found
    owner = (_policy("POL-RPL") or {}).get("owner")
    findings += _reviewer_findings("Review of the recovery objectives", newest, owner)
    return result("rpl-rro-live", LIVE, "environment/recovery-objectives.json",
                  "The newest review of the recovery objectives is inside the review cadence and was recorded by the POL-RPL owner",
                  f"<= {cadence} days since last review; reviewed by {owner}", f"{age} days" if age is not None else "no review recorded", findings)
