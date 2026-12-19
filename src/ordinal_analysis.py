"""Secondary ordinal outcomes. No participant identifiers leave the input reader."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
from random import Random
from statistics import median, median_low, median_high

FIELDS = ("clarity","change")
SCALE = range(-2,3)


def read_score(value,flip):
    if value is None or value == "?":
        return None
    if str(value) not in {"-2","-1","0","1","2"}:
        raise ValueError("Unexpected ordinal rating")
    return int(value) * (-1 if flip else 1)


def ordinal_alpha(groups):
    """Krippendorff ordinal distance uses pooled midranks of pairable ratings."""
    paired = [scores for scores in groups if len(scores)>=2]
    counts = Counter(v for scores in paired for v in scores)
    if len(counts)<2:
        return None
    ranks = {}
    offset = 0
    for value,n in sorted(counts.items()):
        ranks[value] = offset + n/2
        offset += n
    def distance(x,y):
        return (ranks[x]-ranks[y])**2
    observed = sum(sum(distance(x,y) for x,y in combinations(scores,2))/(len(scores)-1)
                   for scores in paired)
    expected = sum(counts[x]*counts[y]*distance(x,y)
                   for x,y in combinations(counts,2))/(offset-1)
    return 1-observed/expected


def distribution(values):
    counts = Counter(values)
    return {str(x):counts[x] for x in SCALE}


def human_summary(votes):
    paired = {task:xs for task,xs in votes.items() if len(xs)>=2}
    matches = [a==b for xs in paired.values() for a,b in combinations(xs,2)]
    values = [x for xs in votes.values() for x in xs]
    return dict(valid=len(values),distribution=distribution(values),
                paired_tasks=len(paired),pairs=len(matches),
                split_medians=sum(median_low(xs)!=median_high(xs) for xs in paired.values()),
                raw_agreement=sum(matches)/len(matches) if matches else None,
                ordinal_alpha=ordinal_alpha(paired.values()))


def tau_b(points):
    """Count concordances and discordances with ties in both margins."""
    counts = Counter(points)
    n = sum(counts.values())
    total = n*(n-1)//2
    xcounts,ycounts = Counter(),Counter()
    for (x,y),weight in counts.items():
        xcounts[x] += weight
        ycounts[y] += weight
    def untied(freq):
        return total-sum(v*(v-1)//2 for v in freq.values())
    denom = sqrt(untied(xcounts)*untied(ycounts))
    if not denom:
        return None
    net = 0
    ordered = sorted(counts.items())
    for i,((x,y),a) in enumerate(ordered):
        for (xx,yy),b in ordered[i+1:]:
            if x != xx:
                net += a*b*((yy>y)-(yy<y))
    return net/denom


def tau_interval(points,clusters,draws):
    grouped = defaultdict(list)
    for point,key in zip(points,clusters,strict=True):
        grouped[key].append(point)
    units = list(grouped.values())
    valid = []
    if len(units)>=2 and tau_b(points) is not None:
        rng = Random(625)
        for _ in range(draws):
            sample = rng.choices(units,k=len(units))
            value = tau_b(p for group in sample for p in group)
            if value is not None:
                valid.append(value)
    valid.sort()
    ci = [valid[int(q*(len(valid)-1))] for q in (.025,.975)] if valid else None
    return dict(clusters=len(units),valid_draws=len(valid),ci95=ci)


def compare_scores(model,human,repos,repeats,draws):
    tasks = sorted(t for t,xs in human.items() if len(xs)>=2 and len(model.get(t,()))==repeats)
    def points(fn):
        return [(fn(human[t]),fn(model[t])) for t in tasks]
    pairs = points(median)
    values = [v for xs in model.values() for v in xs]
    def medians(column):
        frequencies = Counter(float(p[column]) for p in pairs)
        return {str(v):frequencies[v] for v in sorted(frequencies)}
    return dict(valid_units=len(values),distribution=distribution(values),
                complete_tasks=sum(len(xs)==repeats for xs in model.values()),
                human_task_medians=medians(0),model_task_medians=medians(1),
                matched_tasks=len(tasks),tau_b=tau_b(pairs),
                tau_low=tau_b(points(median_low)),tau_high=tau_b(points(median_high)),
                task_bootstrap=tau_interval(pairs,tasks,draws),
                repo_bootstrap=tau_interval(pairs,[repos[t] for t in tasks],draws))


def analyze_ordinal(rows,ratings,plan):
    scores = {k:{field:defaultdict(list) for field in FIELDS} for k in ("M2","M3","M4","M6")}
    repos = {}
    for r in rows:
        task = r["id"]
        repos[task] = r["repo"]
        roles = dict(M2="reviewer",M3="investigator",
                     M4="investigator" if r["escalated"] else "reviewer",
                     M6="no_tools" if r["escalated"] else "reviewer")
        for key,role in roles.items():
            decision = (r[role] or {}).get("decision")
            if decision is None:
                continue
            for field in FIELDS:
                value = read_score(decision[field],False)
                if value is not None:
                    scores[key][field][task].append(value)
    repeats = len(plan["prompts"])*len(plan["seeds"])
    return {key:{field:compare_scores(data[field],ratings[field],repos,repeats,plan["bootstrap"])
                 for field in FIELDS} for key,data in scores.items()}
