"""Flag sudden, sustained changes in paired pedestrian kerb measurements."""
from statistics import median


def width_steps(runs, edges):
    """Index review positions by the first sample after the change."""
    run = [sample for segment in runs for sample in segment]
    findings = {}
    for i in range(3, len(run) - 2):
        before = run[i - 3:i]
        after = run[i:i + 3]
        # A ray landing exactly on a kerb endpoint is rejected by the profiler.
        # Bridge at most that single missed sample; never bridge an open plaza.
        if (before[-1][0] - before[0][0] != 2 or after[-1][0] - after[0][0] != 2
                or after[0][0] - before[-1][0] > 2):
            continue
        left, right = median(x[1] for x in before), median(x[1] for x in after)
        change = right - left
        # Opposing lines can change identity around branches. Require a plateau
        # on each side and a jump between their nearest measured widths.
        if abs(change) < .30 or (after[0][1] - before[-1][1]) / change < .75:
            continue
        if any(max(abs(row[1] - centre) for row in rows) > .12
               for rows, centre in ((before, left), (after, right))):
            continue
        start, end = before[-1][3], after[0][3]
        findings[after[0][0]] = {
            "at": [round((start.x + end.x) / 2, 3), round((start.y + end.y) / 2, 3)],
            "before": round(left, 3), "after": round(right, 3),
            "opposite_before": edges[before[-1][2]][0],
            "opposite_after": edges[after[0][2]][0],
        }
    return findings
