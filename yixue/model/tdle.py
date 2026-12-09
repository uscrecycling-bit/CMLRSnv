"""TDLE research-only comparison. No teacher output is a ground-truth label."""
import hashlib
import json
from . import bazi_model

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
FIELDS = ("格局", "旺衰", "用神")
DISCLAIMER = "传统术数，仅供学习研究，不作人生、医疗、投资决策依据。"

def synthetic_charts():
    """Deterministic synthetic symbolic charts, not personal records.
    Year/month and day/hour obey five-tiger/five-rat relations.
    Calendar reachability is not asserted.
    """
    for i in range(60):
        year = GAN[i % 10] + ZHI[i % 12]
        m = (i * 7 + 3) % 12
        month = GAN[(2 * (i % 5) + 2 + m) % 10] + ZHI[(m + 2) % 12]
        j = (i * 13 + 17) % 60
        day = GAN[j % 10] + ZHI[j % 12]
        h = (i * 5 + 2) % 12
        hour = GAN[(2 * (j % 5) + h) % 10] + ZHI[h]
        yield " ".join((year, month, day, hour))

def student_answer(chart):
    p = bazi_model.predict(chart)
    return {"格局": p.geju, "旺衰": p.strength["强弱"], "用神": p.yongshen}

def questions():
    for chart in synthetic_charts():
        yield {"case_id": hashlib.sha256(chart.encode()).hexdigest(),
               "chart": chart, "fields": list(FIELDS), "kind": "synthetic_symbolic",
               "student": student_answer(chart)}

def compare(question, teacher, teacher_id, source_refs):
    """Return a quarantined research record, never mutate model weights."""
    if question not in list(questions()):
        raise ValueError("only generated symbolic questions accepted")
    if not isinstance(teacher_id, str) or not teacher_id.strip():
        raise ValueError("teacher identity required")
    if set(teacher) != set(FIELDS) or any(not isinstance(v, str) or not v.strip() for v in teacher.values()):
        raise ValueError("structured teacher answer required")
    if not isinstance(source_refs, list) or not source_refs or any(not isinstance(x, str) or not x.strip() for x in source_refs):
        raise ValueError("source references required; still unverified")
    payload = {"case_id": question["case_id"], "student": question["student"],
               "teacher": dict(teacher), "teacher_id": teacher_id,
               "source_refs": list(source_refs), "differences": [
                   {"field": f, "student": question["student"][f], "teacher": teacher[f]}
                   for f in FIELDS if question["student"][f] != teacher[f]],
               "status": "research_only", "ground_truth": False,
               "eligible_for_release": False, "disclaimer": DISCLAIMER}
    payload["content_hash"] = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return payload

if __name__ == "__main__":
    for q in questions():
        print(json.dumps(q, ensure_ascii=False))
