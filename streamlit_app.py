"""QuantRoadmap SYSTEM laptop companion."""
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import streamlit as st
from laptop.model import study_units, safe_url
from laptop.design import apply as apply_design, hero

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="SYSTEM · QuantRoadmap", page_icon="⚔️", layout="wide")
apply_design()
catalog = json.loads((ROOT / "data/career_catalog.json").read_text())
resources = {r["id"]: r for r in catalog["resources"]}
with st.sidebar:
    st.header("Study desk")
    page = st.radio("Open", ["Study quests", "Resource library", "Four-year roadmap", "NTU timetable", "Projects", "Computing strategy"])
    track = st.selectbox("Track", ["engineering", "low_latency", "research_engineering", "commodities", "research"])
hero(catalog, page, track, datetime.now(ZoneInfo("Asia/Singapore")).strftime("%d %b %Y"))

def link(label, url):
    if safe_url(url):
        st.link_button(label, url)

def resource(r):
    st.write(r.get("author", ""))
    st.caption(r.get("cost", ""))
    link("Optional reference ↗", r.get("url"))
    st.write(r.get("why", ""))
    st.caption(r.get("compatibility", ""))
    for section in r.get("sections", []):
        st.markdown("**" + section["title"] + "**")
        st.write(section.get("exercise", ""))

def ntu_semester():
    schedule = json.loads((ROOT / "data/ntu_plan_b.json").read_text(encoding="utf-8"))
    st.subheader("AY 2026/27 · Semester 2")
    st.caption("Plan B · 8 courses · 20 AUs · Singapore time")
    st.info("Planned STARS indexes. Check your registration and any flagged class changes in STARS.")
    weekly, courses = st.tabs(["Weekly timetable", "Courses and exams"])
    with weekly:
        first_monday = date(2027, 1, 11)
        weeks = [first_monday + timedelta(weeks=i) for i in range(14)]
        labels = [
            f"{'Recess' if i == 7 else f'Week {i + 1 if i < 7 else i}'} · "
            f"{start.strftime('%d %b')}–{(start + timedelta(days=6)).strftime('%d %b')}"
            for i, start in enumerate(weeks)
        ]
        selected = st.selectbox("Teaching week", range(len(weeks)), format_func=labels.__getitem__)
        show_lectures = st.checkbox("Include lectures")
        if selected == 7:
            st.write("Recess week. No classes in Plan B.")
        else:
            week = selected + 1 if selected < 7 else selected
            rows_by_day = {}
            for event_week, day, start, end, code, session, room in schedule["classes"]:
                if event_week != week or (not show_lectures and session.startswith("Lecture")):
                    continue
                rows_by_day.setdefault(day, []).append({
                    "Time": f"{start}–{end}", "Course": code,
                    "Class": session, "Venue": room,
                })
            for day, rows in rows_by_day.items():
                st.markdown("#### " + date.fromisoformat(day).strftime("%A, %d %B"))
                st.dataframe(rows, hide_index=True, width="stretch")
    with courses:
        st.dataframe([{
            "Course": c["code"], "Title": c["title"], "AUs": c["au"],
            "Previous index": c["current"], "Plan B index": c["index"], "Group": c["group"],
        } for c in schedule["courses"]], hide_index=True, width="stretch")
        st.markdown("#### Exam schedule")
        for day, start, end, code, _, room in schedule["exams"]:
            st.write(f"{code} · {date.fromisoformat(day).strftime('%d %B %Y')} · {start}–{end} · {room}")

if page == "Study quests":
    st.subheader("Choose your next study session")
    st.caption("Choose a project milestone and reserve a short work session. The full project briefs live in Four-year roadmap; milestone evidence is recorded once on Android.")
    skills = {s["id"]: s for s in catalog["skills"]}
    include_optional = st.checkbox("Show optional labs", value=False)
    options = study_units(catalog, track, include_optional)
    projects = {p["id"]: p for p in catalog["projects"] if p.get("roadmapProject")}
    topics = list(dict.fromkeys(u["projectId"] for u in options))
    topic = st.selectbox("Study topic", topics, format_func=lambda key: projects[key]["title"])
    options = [u for u in options if u["projectId"] == topic]
    prerequisites = []
    if prerequisites:
        st.caption("Recommended prerequisites: " + ", ".join(skills[key]["title"] for key in prerequisites))
    budget = st.slider("Study budget (minutes)", 15, 120, 120, 15)
    for index, u in enumerate(options):
        if index % 2 == 0:
            quest_columns = st.columns(2, gap="large")
        with quest_columns[index % 2], st.container(border=True, key="quest_" + u["id"]):
            st.html(f'<div class="quest-index">SESSION {index + 1:02} / {u["skill"].upper()}</div>')
            st.markdown("### " + u["title"])
            st.caption(f'{min(budget, u["minutes"])} min work session · project MVP {projects[topic]["estimatedHours"]} hours')
            if budget < u["minutes"]:
                st.caption("Partial session: continue the remaining work later.")
            st.write(u.get("instruction", ""))
            st.write(u["assignment"])
            r = resources[u["resource"]]
            for heading, key in [("Deliverables", "deliverables"), ("Completion checks", "acceptanceChecks")]:
                if u.get(key):
                    st.markdown("**" + heading + "**")
                    for text in u[key]: st.write("• " + text)
            with st.expander("Optional supporting reference"):
                for sid in u.get("sourceRefs", []):
                    source = next(x for x in catalog["sources"] if x["id"] == sid)
                    link(source["title"] + " ↗", source["url"])
            section = u.get("section", 0)
            if isinstance(section, int) and 1 <= section <= len(r.get("sections", [])):
                st.write("Section: " + r["sections"][section - 1]["title"])
            st.caption("Evidence: " + u.get("evidence", "Keep a record of your independent work."))
elif page == "Resource library":
    st.subheader("All study material")
    query = st.text_input("Search titles, authors, topics or modules").casefold()
    for r in catalog["resources"]:
        if query and query not in json.dumps(r, ensure_ascii=False).casefold():
            continue
        with st.expander(r["title"]):
            resource(r)
    with st.expander("Textbook-to-project mappings"):
        for m in catalog.get("bookMappings", []):
            st.markdown("**" + m["listedTitle"] + "**")
            st.caption(m["difficulty"] + (" · Optional" if m["optional"] else ""))
            for uid in m["unitIds"]:
                u = next(u for u in catalog["units"] if u["id"] == uid)
                st.write(u["assignment"])
    with st.expander("Legacy sessions — original definitions"):
        for u in catalog["units"]:
            if u.get("archived"):
                st.markdown("**" + u["title"] + "**")
                st.write(u["assignment"])
elif page == "Four-year roadmap":
    st.subheader("Your quant developer roadmap")
    project_by_id = {p["id"]: p for p in catalog["projects"]}
    source_by_id = {s["id"]: s for s in catalog["sources"]}
    projects = [p for p in catalog["projects"] if p.get("roadmapProject")]
    optional_count = sum(p["optional"] for p in projects)
    st.caption(f'{len(projects) - optional_count} main projects · {optional_count} optional companions')
    for term in catalog["projectSemesters"]:
        focus = term.get("developerFocus")
        label = f'{term["semester"]} · {focus["title"]}' if focus else term["semester"]
        with st.expander(label, expanded=True):
            if focus:
                st.write(focus["focus"])
            for pid in term["projectIds"]:
                p = project_by_id[pid]
                st.markdown("### " + p["title"])
                st.caption(("Optional companion" if p["optional"] else "Main project") + " · " + p["difficulty"] + " · " + p["estimatedHours"] + " hours MVP")
                st.write(p["fun"])
                st.write(p["objective"])
                st.write("Skills: " + " · ".join(p["skillsTaught"]))
                req = p["milestones"][0]["requiresProjectMilestones"]
                for prerequisite in req:
                    project, milestone = next(
                        (pr, m) for pr in projects for m in pr["milestones"] if m["id"] == prerequisite
                    )
                    st.write(f'Before starting: {project["title"]} · {milestone["title"]}')
                st.write("MVP: " + p["mvp"])
                for n, m in enumerate(p["milestones"], 1):
                    st.markdown("**" + str(n) + ". " + m["title"] + "**")
                    st.write(m["deliverable"])
                    for step in m["steps"]: st.write("• " + step)
                    for check in m["acceptanceChecks"]: st.caption("Check: " + check)
                st.write("Demo: " + p["demo"])
                for sid in p["sourceRefs"]:
                    source = source_by_id[sid]
                    link("Optional reference: " + source["title"], source["url"])
    st.caption("References support techniques; these project designs and effort ranges are proposals. Check current API access and data licensing before starting. Synthetic fixtures are suitable for baseline builds.")
elif page == "NTU timetable":
    ntu_semester()
    st.divider()
    st.subheader("Provisional NTU degree plan")
    st.warning("This is a planning aid, not an approved degree audit. Confirm prerequisites, waivers and course availability with NTU.")
    for semester in [f"Y{y} S{s}" for y in range(1, 5) for s in (1, 2)] + ["Unscheduled"]:
        if semester == "Y1 S2":
            continue
        rows = [m for m in catalog["modules"] if m["semester"] == semester]
        if rows:
            with st.expander(f'{semester} · {sum(m["au"] for m in rows)} AU'):
                st.dataframe([{k: m.get(k, "") for k in ("code", "title", "au", "status", "dependency")} for m in rows], hide_index=True, width="stretch")
    for gate in catalog["gates"]:
        with st.expander(gate["title"]):
            st.write(gate["issue"])
            st.write(gate["action"])
elif page == "Projects":
    st.subheader("Project briefs & previous roadmap archive")
    for p in sorted(catalog["projects"], key=lambda project: (bool(project.get("archived")), project.get("semester", ""), bool(project.get("optional")))):
        with st.expander(("Previous roadmap · " if p.get("archived") else p.get("semester", "") + " · ") + p["title"]):
            for key in ("period", "objective", "mvp", "stack", "architecture", "testing", "metrics", "github", "integration", "demo"):
                if p.get(key):
                    st.markdown("**" + key.title() + "**")
                    st.write(p[key])
            for m in p["milestones"]:
                st.markdown("**" + m["title"] + "**")
                st.write(m["deliverable"])
else:
    st.subheader("Laptop, campus computing and storage")
    strategy = catalog.get("computingStrategy", {})
    st.write(strategy.get("decision", ""))
    st.caption("Reviewed " + strategy.get("reviewed", ""))
    computer = strategy.get("computer", {})
    with st.container(border=True):
        st.markdown("### " + computer.get("name", "Computer"))
        st.dataframe([{"Component": k.upper(), "Specification": computer[k]}
                      for k in ("cpu", "memory", "storage", "gpu", "npu", "display") if k in computer],
                     hide_index=True, width="stretch")
        for item in computer.get("bestFor", []):
            st.markdown("- " + item)
        st.caption(computer.get("limits", ""))
    for facility in strategy.get("facilities", []):
        with st.expander(facility["title"]):
            st.write(facility.get("purpose", ""))
            for key in ("verification", "guardrails", "workflow"):
                st.markdown("**" + key.title() + "**")
                st.write(facility.get(key, ""))
            for item in facility.get("checklist", []):
                st.markdown("- " + item)
    st.markdown("### Purchase gates")
    for item in strategy.get("purchaseGates", []):
        st.markdown("- " + item)
    st.markdown("### Semester approach")
    for item in strategy.get("semesterApproach", []):
        st.markdown("**" + item["period"] + "**")
        st.write(item["approach"])
    for source in strategy.get("sources", []):
        st.caption(source)
    with st.expander("Full computing strategy record"):
        st.json(strategy, expanded=False)
st.divider()
st.caption("Shared catalogue " + catalog["version"] + " · Source checks recorded " + catalog["verified"] + " · Links open the original provider; some materials require purchase or university access.")

