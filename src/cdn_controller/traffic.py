from __future__ import annotations


def normalize_timestamp(value: float) -> float:
    """Normalize Unix timestamps expressed in seconds, milliseconds, microseconds or nanoseconds."""
    result = float(value)
    while abs(result) >= 100_000_000_000:
        result /= 1000.0
    return result


def integrate_rate_series(timestamps: list[float], values: list[float], after: float | None = None) -> tuple[float, float | None]:
    """Integrate bytes/second samples using trapezoids, excluding already processed timestamps."""
    all_points = sorted(
        (normalize_timestamp(ts), float(value))
        for ts, value in zip(timestamps, values) if value is not None
    )
    after = normalize_timestamp(after) if after is not None else None
    if after is None:
        points = all_points
    else:
        anchors = [point for point in all_points if point[0] <= after]
        fresh = [point for point in all_points if point[0] > after]
        points = ([anchors[-1]] if anchors else []) + fresh
    if not points:
        return 0.0, after
    total = 0.0
    for index in range(1, len(points)):
        left, right = points[index - 1], points[index]
        if after is not None and right[0] <= after:
            continue
        delta = max(0.0, right[0] - max(left[0], after or left[0]))
        total += delta * (left[1] + right[1]) / 2.0
    return total, max(after or 0, points[-1][0])


def extract_series(payload: dict) -> tuple[list[float], list[float]]:
    # Monitoring can return multiple series for the same metric (for example,
    # one per CDN edge/label set).  edge.bytes_sent is a rate, so the resource
    # total is the sum of all series at a timestamp.  Flattening the series and
    # then integrating them as one line connects unrelated points and commonly
    # undercounts the result (by roughly 50% when two series are present).
    totals: dict[float, float] = {}
    for metric in payload.get("metrics", []):
        series = metric.get("timeseries", {})
        ts = series.get("timestamps", [])
        raw = series.get("doubleValues") or series.get("int64Values") or []
        for timestamp, value in zip(ts, raw):
            if value is None:
                continue
            normalized = normalize_timestamp(float(timestamp))
            totals[normalized] = totals.get(normalized, 0.0) + float(value)
    timestamps = sorted(totals)
    return timestamps, [totals[timestamp] for timestamp in timestamps]
