"""Anonymous scenario inputs shared by the offline studies. No contact eligibility."""
from contextvars import ContextVar
from datetime import date
from functools import wraps
from pathlib import Path
import re

from .. import clock
from .freelancers import loads
from .growth_calls import Profile, SEGMENTS, profile
from .__main__ import desk


_response = ContextVar("historical_study_response", default=None)


def response(prior):
    """A pooled historical sensitivity replaces all method-specific reply priors."""
    scenario = _response.get()
    return prior if scenario is None else scenario


def calibrated(experiment):
    """Keep old experiments byte-reproducible and overrides local to one replay."""
    @wraps(experiment)
    def run(*args,calibration=None,**kwargs):
        if calibration is None:
            return experiment(*args,**kwargs)
        values, meta = parameters(calibration,{"response":.21})
        if "response" not in meta["reviewed_counts"]:
            raise ValueError("Supply a reviewed response estimate for a calibrated replay.")
        token = _response.set(values["response"])
        try:
            result = experiment(*args,**kwargs)
            report = result[0] if isinstance(result,tuple) else result
            meta["other_parameters"]="Historical priors and fixed rate probes remain unchanged."
            report["calibration"] = meta
            return result
        finally:
            _response.reset(token)
    return run


def replay_page(template,report):
    """Omit the named-studio sections for anonymous lists. Keep the reference intact."""
    anonymous = not report.get("cards",report.get("plans"))
    if not anonymous and "calibration" not in report:
        return template
    lines=["Historical simulation. Conversation thresholds are sensitivity checks only."]
    if "calibration" in report:
        info=report["calibration"]
        rate=info["values"]["response"]
        n=info["reviewed_counts"]["response"]
        lines.append(f"All modeled response rates use {rate:.2%} from a reviewed aggregate (n = {n}). "
                     "Fixed probability probes and every other assumption remain synthetic.")
    if anonymous:
        lines.append("Anonymous inputs have no studio or title cards.")
        template=(template.replace("function inspect(offset=0){","function inspect(offset=0){if(!cards.length)return;")
                  .replace("function selectPlan(offset=0){","function selectPlan(offset=0){if(!plans.length)return;")
                  .replace('<section id="studios"', '<section hidden id="studios"')
                  .replace('<a href="#studios">Studios</a>',"")
                  .replace('<button data-page="calls"', '<button hidden data-page="calls"')
                  .replace('<article class="box">\n    <label for="studio">','<article class="box" hidden>\n    <label for="studio">'))
    return template.replace("</header>","</header><p class=\"wrap\">"+" ".join(lines)+"</p>",1)


def _reviewed(data, field):
    if isinstance(data, (str, Path)):
        data = loads(Path(data).read_text(encoding="utf-8-sig"))
    if (not isinstance(data, dict) or set(data) != {"namespace", "reviewed", "as_of", field}
            or data["namespace"] != "planning" or data["reviewed"] is not True):
        raise ValueError(f"Use a reviewed planning object with as_of and {field}.")
    day = data["as_of"]
    if not isinstance(day,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",day) or date.fromisoformat(day)>clock.today():
        raise ValueError("Planning as_of must be a past or current ISO date.")
    return day, data[field]


def population(profiles=None):
    """Strip identifiers before allocating paired draws. Skip all holds."""
    if profiles is None:
        day, rows = desk()
        pool = [p for row in sorted(rows,key=lambda r:r["id"]) if (p:=profile(row)) is not None]
        if len({r["id"] for r in rows}) != len(rows) or not pool:
            raise ValueError("Require distinct source IDs and at least one eligible profile.")
        return day,rows,pool
    day,rows = _reviewed(profiles,"records")
    if not isinstance(rows,list):
        raise ValueError("Planning records must be a list.")
    seen, pool = set(), []
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"group","segment","team_clue","sales_clue","held","suppressed"}
                or row["segment"] not in tuple(SEGMENTS)
                or any(type(row[k]) is not bool for k in ("team_clue","sales_clue","held","suppressed"))
                or not isinstance(row["group"],str) or not re.fullmatch(r"org-[1-9][0-9]{0,8}",row["group"])
                or row["group"] in seen):
            raise ValueError("Use one distinct, anonymous, reviewed planning record per studio group.")
        seen.add(row["group"])
        if not row["held"] and not row["suppressed"]:
            pool.append(Profile(row["segment"],row["team_clue"],row["sales_clue"]))
    if not pool:
        raise ValueError("Require one eligible planning profile after all holds.")
    return day, rows, sorted(pool,key=lambda p:(p.segment,p.team_clue,p.sales_clue))


def parameters(calibration, defaults):
    """Only reviewed aggregate inputs with support counts. Never change hard gates."""
    day, updates = (None,{}) if calibration is None else _reviewed(calibration,"assumptions")
    if not isinstance(updates,dict) or set(updates)-set(defaults):
        raise ValueError("Check calibration.assumptions against the allowed planning parameters.")
    values, counts = defaults.copy(), {}
    for key, data in updates.items():
        if (not isinstance(data,dict) or set(data)!={"value","n"}
                or type(data["n"]) is not int or data["n"]<=0
                or type(data["value"]) not in (int,float)
                or not 0<=data["value"]<=(1440 if key.endswith("_minutes") else 1)):
            raise ValueError(f"calibration.assumptions.{key} needs a supported value and positive integer n.")
        values[key],counts[key]=data["value"],data["n"]
    return values,dict(as_of=day,values=values,reviewed_counts=counts,priors=sorted(set(defaults)-set(counts)))
