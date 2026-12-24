"""Small fictional examples for maintainers. Run locally with Python 3."""
import json
from check_trace import digest, review


def examples():
    # A repeated result is guaranteed if both fits read the same stored values.
    # Independent rules below use different inputs or boundary cases.
    windows = [[int(j == i) for j in range(n)] for n in range(1, 6) for i in range(n)]
    yield "event", "Event anywhere in the window", windows, (
        lambda v: max(v[:3])), (lambda v: int(1 in v))
    yield "unit", "Read cents as dollars at every length", [[200], [100, 300]], (
        lambda v: v[0] if len(v) == 1 else sum(v) / (100 * len(v))), (
        lambda v: sum(x/100 for x in v) / len(v))
    yield "group", "Blank answers stay unclassified", [1, 2, None], (
        lambda v: "A" if (v or 0) < 2 else "B"), (
        lambda v: {1:"A", 2:"B"}.get(v))
    yield "filter", "Apply eligibility before counting", [True, False], (
        lambda v: 1), (lambda v: int(v))
    yield "correct", "A clean comparison stays clean", [0, 1, 2], (
        lambda v: v*2), (lambda v: v+v)


def exercise():
    output = []
    for key, rule, inputs, implementation, reference in examples():
        stored = [implementation(x) for x in inputs]
        target = [reference(x) for x in inputs]
        replay = [implementation(x) for x in inputs]
        if stored != replay:
            raise ValueError("Unexpected implementation drift")
        differences = [i for i, (a,b) in enumerate(zip(stored,target)) if a != b]
        output.append(dict(id=key, rule=rule, cases=len(inputs), replay_matches=True,
                           independent_differences=len(differences)))
    if [v["independent_differences"] for v in output] != [3,1,1,1,0]:
        raise ValueError("Example tests have drifted")
    plan = dict(paper="Toy", version="1", main_claims=["A"], carry=["old"],
                tests=[dict(id="inputs", claims=["A"], input="toy cases",
                            rule="Compare independent results", cases=[r["id"] for r in output])])
    checks = []
    for row in output:
        n = row["independent_differences"]
        checks.append(dict(id="inputs", case=row["id"], status="repaired" if n else "verified",
                           evidence="toy inputs", independent=row["rule"], finding=str(n)+" differences",
                           effect="See independent differences", paired="stored and target lists"))
    answers = dict(plan_sha256=digest(plan), checks=checks, starting_point="generated toy data",
                   consequential_review="group and units", favorable_review="correct branch",
                   anomalies=[dict(id="old", test="inputs", signal="Earlier concern",
                                   status="resolved", resolution="tested all periods", evidence="event fixture")])
    if review(plan, answers)["status"] != "covered":
        raise ValueError("Complete trace rejected")
    if review(plan, dict(answers, checks=checks[:-1]))["status"] != "unfinished":
        raise ValueError("Missing comparison passed")
    try:
        review(plan, dict(answers, anomalies=[]))
    except ValueError as exc:
        if "disappeared" not in str(exc):
            raise
    else:
        raise ValueError("A prior concern was dropped")
    return output


if __name__ == "__main__":
    print(json.dumps(exercise(), indent=2))
