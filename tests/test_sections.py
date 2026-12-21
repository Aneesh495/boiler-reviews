from __future__ import annotations

from datetime import datetime

from boiler_reviews.sections.scheduler import (
    Meeting,
    SectionOption,
    choose_sections,
    export_icalendar,
    validate_schedule,
)


def meeting(start, end, weekday=0, known=True):
    return Meeting(weekday, start, end, "America/Indiana/Indianapolis", known=known)


def test_half_open_boundary_and_multi_meeting_conflicts():
    left = SectionOption("CS101", 1, "A", "Lecture A", (meeting(600, 660), meeting(720, 780, weekday=2)))
    right = SectionOption("MA101", 1, "B", "Lecture B", (meeting(660, 720),))
    assert validate_schedule({"CS101": left, "MA101": right}).status == "valid"
    conflict = SectionOption("MA101", 1, "C", "Lecture C", (meeting(650, 700),))
    assert validate_schedule({"CS101": left, "MA101": conflict}).status == "invalid"


def test_unknown_time_is_warning_not_guaranteed_free():
    option = SectionOption("CS101", 1, "ASYNC", "Online", (meeting(None, None, known=False),))
    result = validate_schedule({"CS101": option})
    assert result.status == "valid"
    assert result.unknown_meetings


def test_section_search_and_calendar_export():
    options = [
        SectionOption("CS101", 1, "A", "Lecture A", (meeting(600, 660),)),
        SectionOption("MA101", 1, "B", "Lecture B", (meeting(600, 660),)),
        SectionOption("MA101", 1, "C", "Lecture C", (meeting(660, 720),)),
    ]
    result = choose_sections({"CS101": 1, "MA101": 1}, options)
    assert result.status == "feasible"
    assert result.selected["MA101"].section_id == "C"
    calendar = export_icalendar(result.selected, term_starts_on="2026-08-24", term_ends_on="2026-12-19")
    assert "BEGIN:VEVENT" in calendar
    assert "RRULE:FREQ=WEEKLY;COUNT=17" in calendar
    assert "TZID=America/Indiana/Indianapolis" in calendar


def test_calendar_omits_a_weekday_not_in_the_term():
    option = SectionOption("CS101", 1, "A", "Lecture A", (meeting(600, 660, weekday=2),))
    calendar = export_icalendar({"CS101": option}, term_starts_on="2026-08-24", term_ends_on="2026-08-25")
    assert "BEGIN:VEVENT" not in calendar


def test_calendar_keeps_the_final_evening_meeting_on_its_local_date():
    option = SectionOption("CS101", 1, "A", "Evening Lecture", (meeting(20 * 60, 21 * 60),))
    calendar = export_icalendar({"CS101": option}, term_starts_on="2026-08-24", term_ends_on="2026-08-31")
    assert "DTSTART;TZID=America/Indiana/Indianapolis:20260824T200000" in calendar
    assert "RRULE:FREQ=WEEKLY;COUNT=2" in calendar


def test_calendar_includes_a_meeting_in_a_one_day_term():
    option = SectionOption("CS101", 1, "A", "Lecture A", (meeting(600, 660),))
    calendar = export_icalendar({"CS101": option}, term_starts_on="2026-08-24", term_ends_on="2026-08-24")
    assert "RRULE:FREQ=WEEKLY;COUNT=1" in calendar


def test_calendar_events_share_a_utc_creation_timestamp():
    option = SectionOption("CS101", 1, "A", "Lecture", (meeting(600, 660), meeting(720, 780, weekday=2)))
    calendar = export_icalendar({"CS101": option}, term_starts_on="2026-08-24", term_ends_on="2026-08-31")
    events = calendar.split("BEGIN:VEVENT\r\n")[1:]
    assert len(events) == 2
    stamps = []
    for event in events:
        event_lines = event.split("END:VEVENT\r\n", 1)[0].splitlines()
        (stamp,) = (line.removeprefix("DTSTAMP:") for line in event_lines if line.startswith("DTSTAMP:"))
        datetime.strptime(stamp, "%Y%m%dT%H%M%SZ")
        stamps.append(stamp)
    assert stamps[0] == stamps[1]


def test_unavailable_time_blocks_overlapping_section_but_not_adjacent_section():
    overlap = SectionOption("CS101", 1, "A", "Earlier", (meeting(600, 660),))
    adjacent = SectionOption("CS101", 1, "B", "Later", (meeting(660, 720),))
    blocked = (meeting(630, 660),)
    conflict = validate_schedule({"CS101": overlap}, blocked=blocked)
    assert conflict.status == "invalid"
    assert conflict.conflicts == ("CS101 Earlier conflicts with an unavailable time",)
    assert validate_schedule({"CS101": adjacent}, blocked=blocked).status == "valid"
    assert choose_sections({"CS101": 1}, [overlap], blocked=blocked).status == "infeasible"
    result = choose_sections({"CS101": 1}, [overlap, adjacent], blocked=blocked)
    assert result.status == "feasible"
    assert result.selected == {"CS101": adjacent}
