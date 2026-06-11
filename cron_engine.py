"""Cron parsing, explanation, heatmap, and pattern detection."""
from datetime import datetime, timedelta
from collections import defaultdict
try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo
from croniter import croniter

FIELD_NAMES = ["minute", "hour", "day_of_month", "month", "day_of_week"]
FIELD_RANGES = {
    "minute": (0, 59), "hour": (0, 23), "day_of_month": (1, 31),
    "month": (1, 12), "day_of_week": (0, 6)
}
MONTHS = ["", "January","February","March","April","May","June","July","August","September","October","November","December"]
DAYS = ["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]
DAY_ALIASES = {"sun":0,"mon":1,"tue":2,"wed":3,"thu":4,"fri":5,"sat":6}
MONTH_ALIASES = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}


def _normalize_token(field, tok):
    t = tok.lower()
    if field == "day_of_week":
        # Replace full aliases first (longest match), then shorter ones
        for k, v in sorted(DAY_ALIASES.items(), key=lambda x: -len(x[0])):
            t = t.replace(k, str(v))
    if field == "month":
        for k, v in sorted(MONTH_ALIASES.items(), key=lambda x: -len(x[0])):
            t = t.replace(k, str(v))
    return t


def resolve_values(field, raw):
    """Return sorted list of distinct numeric values that match this field token."""
    lo, hi = FIELD_RANGES[field]
    raw = _normalize_token(field, raw)
    out = set()
    for part in raw.split(","):
        step = 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            step = int(step_s)
        else:
            base = part
        if base == "*" or base == "":
            start, end = lo, hi
        elif "-" in base:
            a, b = base.split("-", 1)
            start, end = int(a), int(b)
        else:
            start = end = int(base)
        # Normalise day_of_week: both 0 and 7 mean Sunday
        if field == "day_of_week" and start == 7:
            start = 0
        if field == "day_of_week" and end == 7:
            end = 6
        if start > end:
            # Wrap-around ranges are not standard 5-field cron; skip silently
            continue
        for v in range(start, end + 1, step):
            if lo <= v <= hi:
                out.add(v)
    return sorted(out)


def field_type(raw):
    if raw == "*": return "wildcard"
    if "/" in raw: return "step"
    if "," in raw and "-" in raw: return "range+list"
    if "," in raw: return "list"
    if "-" in raw: return "range"
    return "exact"


def _hour_str(h):
    if h == 0: return "12:00 AM (midnight)"
    if h == 12: return "12:00 PM (noon)"
    if h < 12: return f"{h}:00 AM"
    return f"{h-12}:00 PM"


def explain_minute(raw):
    if raw == "*": return "Every minute"
    if raw.startswith("*/"):
        n = raw[2:]; return f"Every {n} minute{'s' if n!='1' else ''}"
    vals = resolve_values("minute", raw)
    if not vals: return "Invalid minute value"
    if len(vals) == 1:
        return f"At minute {vals[0]}" + (" (exactly on the hour)" if vals[0]==0 else "")
    if len(vals) <= 6:
        return "At minutes " + ", ".join(str(v) for v in vals)
    return f"At {len(vals)} specific minutes within the hour"


def explain_hour(raw):
    if raw == "*": return "Every hour"
    if raw.startswith("*/"):
        n = raw[2:]; return f"Every {n} hour{'s' if n!='1' else ''}"
    vals = resolve_values("hour", raw)
    if not vals: return "Invalid hour value"
    if len(vals) == 1: return f"At {_hour_str(vals[0])}"
    if len(vals) <= 4:
        return "At " + ", ".join(_hour_str(v) for v in vals)
    return f"At {len(vals)} specific hours of the day"


def explain_dom(raw):
    if raw == "*": return "Every day of the month"
    if raw.startswith("*/"):
        n = raw[2:]; return f"Every {n} day{'s' if n!='1' else ''} of the month"
    vals = resolve_values("day_of_month", raw)
    if not vals: return "Invalid day-of-month value"
    if len(vals) == 1: return f"On day {vals[0]} of the month"
    return "On days " + ", ".join(str(v) for v in vals) + " of the month"


def explain_month(raw):
    if raw == "*": return "Every month"
    vals = resolve_values("month", raw)
    if not vals: return "Invalid month value"
    if len(vals) == 12: return "Every month"
    if len(vals) == 1: return f"In {MONTHS[vals[0]]}"
    return "In " + ", ".join(MONTHS[v] for v in vals)


def explain_dow(raw):
    if raw == "*": return "Every day of the week"
    vals = resolve_values("day_of_week", raw)
    if not vals: return "Invalid day-of-week value"
    if set(vals) == {1,2,3,4,5}: return "Monday through Friday (weekdays)"
    if set(vals) == {0,6}: return "Saturday and Sunday (weekends)"
    if len(vals) == 1: return f"On {DAYS[vals[0]]}"
    if len(vals) == 7: return "Every day of the week"
    return "On " + ", ".join(DAYS[v] for v in vals)


EXPLAINERS = {
    "minute": explain_minute, "hour": explain_hour,
    "day_of_month": explain_dom, "month": explain_month, "day_of_week": explain_dow
}


def validate_expression(expr):
    if not expr:
        return {"is_valid": False, "error": "Empty expression", "field_count": 0, "fields_raw": []}
    tokens = expr.split()
    if len(tokens) != 5:
        return {"is_valid": False, "error": f"Expected 5 fields, got {len(tokens)}",
                "field_count": len(tokens), "fields_raw": tokens}
    if not croniter.is_valid(expr):
        # Try to find which field caused the problem
        for name, tok in zip(FIELD_NAMES, tokens):
            try:
                resolved = resolve_values(name, tok)
                lo, hi = FIELD_RANGES[name]
                if not resolved or any(v < lo or v > hi for v in resolved):
                    return {"is_valid": False,
                            "error": f"Field '{name}' value '{tok}' out of range {lo}-{hi}",
                            "field_count": 5, "fields_raw": tokens}
            except Exception:
                return {"is_valid": False, "error": f"Invalid '{name}' field: '{tok}'",
                        "field_count": 5, "fields_raw": tokens}
        return {"is_valid": False, "error": "Invalid cron expression",
                "field_count": 5, "fields_raw": tokens}
    return {"is_valid": True, "error": None, "field_count": 5, "fields_raw": tokens}


def next_firings(expr, tz_name, count):
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")
    now = datetime.now(tz)
    try:
        itr = croniter(expr, now)
    except Exception:
        return []
    out = []
    for _ in range(count):
        try:
            nxt = itr.get_next(datetime)
            if nxt.tzinfo is None:
                nxt = nxt.replace(tzinfo=tz)
            out.append(nxt.isoformat())
        except Exception:
            break
    return out


def build_heatmap(firings, span_days=14):
    if not firings:
        return {"cells": [], "max_count": 0, "span_days": span_days}
    first = datetime.fromisoformat(firings[0])
    start = first.date()
    counts = defaultdict(list)
    for iso in firings:
        d = datetime.fromisoformat(iso)
        counts[d.date()].append(d.strftime("%H:%M"))
    cells = []
    max_c = 0
    for i in range(span_days):
        day = start + timedelta(days=i)
        times = counts.get(day, [])
        cells.append({"date": day.isoformat(), "count": len(times), "times": times})
        max_c = max(max_c, len(times))
    return {"cells": cells, "max_count": max_c, "span_days": span_days}


def _match_pattern(fields_raw):
    m, h, dom, mon, dow = fields_raw
    if m=="0" and h=="9" and dom=="*" and mon=="*" and dow=="1-5":
        return ("Every Weekday Morning", "Fires once each weekday at 9 AM", "business", "<i class='bi bi-briefcase-fill'></i>")
    if m.startswith("*/") and h=="*" and dom=="*" and mon=="*" and dow=="*":
        return (f"Every {m[2:]} Minutes", "High-frequency periodic trigger", "frequent", "<i class='bi bi-lightning-charge-fill'></i>")
    if m=="*" and h=="*" and dom=="*" and mon=="*" and dow=="*":
        return ("Every Minute", "Fires once per minute, constantly", "frequent", "<i class='bi bi-lightning-charge-fill'></i>")
    if m=="0" and h=="0" and dom=="*" and mon=="*" and dow=="*":
        return ("Daily at Midnight", "Nightly job at start of each day", "nightly", "<i class='bi bi-moon-stars-fill'></i>")
    if m=="0" and h=="*" and dom=="*" and mon=="*" and dow=="*":
        return ("Hourly on the Hour", "Fires at the top of every hour", "hourly", "<i class='bi bi-clock-fill'></i>")
    if m=="0" and h.startswith("*/") and dom=="*" and mon=="*" and dow=="*":
        return (f"Every {h[2:]} Hours", "Periodic hourly trigger", "hourly", "<i class='bi bi-clock-fill'></i>")
    if dom=="1" and mon=="*" and dow=="*":
        return ("Monthly on the 1st", "Runs once per month on the first day", "monthly", "<i class='bi bi-calendar-event-fill'></i>")
    if dow in ("0","7") and dom=="*" and mon=="*":
        return ("Weekly on Sunday", "Once-a-week trigger on Sundays", "nightly", "<i class='bi bi-calendar-week-fill'></i>")
    if dow=="1-5" and dom=="*" and mon=="*":
        return ("Every Weekday", "Runs Monday through Friday", "business", "<i class='bi bi-briefcase-fill'></i>")
    return None


def detect_pattern(fields_raw):
    p = _match_pattern(fields_raw)
    if p:
        name, desc, cat, icon = p
        return {"detected": True, "name": name, "description": desc, "category": cat, "icon": icon}
    return {"detected": False, "name": "Custom Schedule",
            "description": "A custom schedule that does not match a common preset",
            "category": "custom", "icon": "<i class='bi bi-stars'></i>"}


def human_summary(fields, pattern, tz):
    parts = []
    hour_exp = fields["hour"]["explanation"].replace("At ", "at ")
    parts.append(hour_exp)
    if fields["minute"]["raw"] not in ("0", "*"):
        parts.insert(0, fields["minute"]["explanation"].lower())
    dow_e = fields["day_of_week"]["explanation"]
    dom_e = fields["day_of_month"]["explanation"]
    mon_e = fields["month"]["explanation"]
    schedule = []
    if fields["day_of_week"]["raw"] != "*":
        schedule.append(dow_e.lower())
    elif fields["day_of_month"]["raw"] != "*":
        schedule.append(dom_e.lower())
    else:
        schedule.append("every day")
    if fields["month"]["raw"] != "*":
        schedule.append(mon_e.lower())
    base = f"Runs {schedule[0]}"
    if len(schedule) > 1:
        base += f", {schedule[1]}"
    base += f", {parts[0]}"
    return base + f" ({tz})"


def parse_expression(expr, tz, count):
    v = validate_expression(expr)
    if not v["is_valid"]:
        return {"expression": expr, "is_valid": False, "error": v["error"]}
    tokens = expr.split()
    fields = {}
    for name, tok in zip(FIELD_NAMES, tokens):
        fields[name] = {
            "raw": tok,
            "explanation": EXPLAINERS[name](tok),
            "type": field_type(tok)
        }
    pattern = detect_pattern(tokens)
    firings = next_firings(expr, tz, count)
    heatmap = build_heatmap(firings, 14)
    summary = human_summary(fields, pattern, tz)
    return {
        "expression": expr, "is_valid": True, "fields": fields, "pattern": pattern,
        "next_firings": firings, "heatmap": heatmap,
        "human_summary": summary, "timezone": tz
    }


def explain_field(field, value):
    if field not in FIELD_NAMES:
        return {"field": field, "value": value, "explanation": "Unknown field",
                "resolved_values": [], "type": "unknown"}
    try:
        resolved = resolve_values(field, value)
    except Exception:
        resolved = []
    return {
        "field": field, "value": value,
        "explanation": EXPLAINERS[field](value),
        "resolved_values": resolved,
        "type": field_type(value)
    }