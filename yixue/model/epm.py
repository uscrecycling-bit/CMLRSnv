"""Local aggregate probability validation. No personal data or individual predictions."""
from math import isfinite, sqrt

VERSION = "0.1"

def evaluate(rows):
    """Evaluate held-out (predicted probability, observed binary outcome) pairs."""
    rows = list(rows)
    if not rows:
        raise ValueError("empty validation set")
    for p, y in rows:
        if not isinstance(p, (float, int)) or not isfinite(p) or not 0 <= p <= 1:
            raise ValueError("invalid probability")
        if y not in (0, 1):
            raise ValueError("invalid outcome")
    n = len(rows)
    rate = sum(y for _, y in rows) / n
    brier = sum((p-y)**2 for p,y in rows) / n
    bins = []
    for i in range(10):
        group = [(p,y) for p,y in rows if min(int(p*10),9)==i]
        if group:
            bins.append({"bin":i,"n":len(group),"mean_prediction":sum(p for p,_ in group)/len(group),"observed_rate":sum(y for _,y in group)/len(group)})
    return {"n":n,"observed_rate":rate,"brier":brier,"calibration":bins,"status":"research_only"}

def compare(rows, baseline_probability):
    """Baseline probability must be estimated on training data only."""
    rows = list(rows)
    model = evaluate(rows)
    baseline = evaluate([(baseline_probability,y) for _,y in rows])
    return {"model":model,"baseline":baseline,"brier_improvement":baseline["brier"]-model["brier"],"release_approved":False}

def annual_symbols(pillars, years, gender=None):
    """Reuse EIR rules without saving inputs or inferring actual behavior."""
    from .eir import annual
    return [{"year":year,"symbols":annual(pillars,gz,gender),"event_probability":None} for year,gz in years]
