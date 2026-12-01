import json
import math
import os
from pathlib import Path
from statistics import median


def quantile(values, fraction):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * (len(ordered) - 1)))]


def active_readings(times, values):
    logs = sorted(math.log(max(value, 1e-12)) for value in values)
    gaps = [(logs[i + 1] - logs[i], i) for i in range(len(logs) - 1)]
    gap, index = max(gaps)
    lower_count = index + 1
    if gap > math.log(2.7) and lower_count >= 3 and len(logs) - lower_count >= 3:
        threshold = math.exp((logs[index] + logs[index + 1]) / 2)
        return [(time, value) for time, value in zip(times, values) if value > threshold]
    return list(zip(times, values))


def smooth(values):
    return [median(values[max(0, i - 2):min(len(values), i + 3)]) for i in range(len(values))]


def classify(times, values):
    readings = active_readings(times, values)
    if len(readings) < 15 or readings[-1][0] - readings[0][0] < 14:
        return "insufficient_data", None

    active_times = [reading[0] for reading in readings]
    active_values = smooth([reading[1] for reading in readings])
    count = len(readings)
    section = max(5, count // 5)
    early_window = active_values[:max(section, count * 2 // 5)]
    early = median(early_window)
    late = median(active_values[-section:])
    variation = median(abs(value - early) for value in early_window)
    minimum_change = max(early * 0.10, variation * 2, 0.02)

    peak_index = max(range(section, count - section), key=lambda i: active_values[i])
    peak_value = active_values[peak_index]
    recovery = median(active_values[min(count - 1, peak_index + 6):])
    if (peak_value > max(early, late) * 1.45 and
            peak_value - recovery > max(early * 0.5, minimum_change) and
            active_times[-1] - active_times[peak_index] >= 14):
        spike_at = max(early * 1.8, peak_value * 0.65)
        onset = next((i for i in range(6, peak_index + 1)
                      if active_values[i] > spike_at and
                      median(active_values[i:i + 3]) > spike_at), None)
        if onset is not None:
            return "spike_recovery", active_times[onset]

    if late - early > minimum_change:
        difference = late - early
        rise_at = early + max(minimum_change * 0.8, variation * 2.5, difference * 0.04)
        onset = next((i for i in range(section, count - 6) if
                      active_values[i] > rise_at and
                      median(active_values[i:i + 5]) > rise_at), None)
        if onset is None:
            return "no_change", None
        preceding = median(active_values[max(0, onset - section):onset])
        following = median(active_values[-section:])
        tail_half = active_values[max(onset + 3, count * 3 // 4):]
        earlier_tail = active_values[max(onset + 3, count // 2):max(onset + 4, count * 3 // 4)]
        if earlier_tail and tail_half and median(tail_half) - median(earlier_tail) > max(difference * 0.2, minimum_change):
            label = "sustained_rise"
        else:
            label = "step_stable"
        if count - onset < 7 or active_times[-1] - active_times[onset] < 14:
            if count - onset <= 5 and active_times[-1] - active_times[onset - 1] < 7:
                return "insufficient_data", None
            return "no_change", None
        return label, active_times[onset]

    peak = max(active_values[section:-section], default=early)
    if peak - early > max(minimum_change, early * 0.2):
        threshold = early + max(minimum_change * 0.5, (peak - early) * 0.18)
        onset = next((i for i in range(6, count - 7) if
                      active_values[i] > threshold and
                      median(active_values[i:i + 4]) > threshold), None)
        if onset is not None and active_times[-1] - active_times[onset] >= 14:
            return "spike_recovery", active_times[onset]

    return "no_change", None


input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
output_dir.mkdir(parents=True, exist_ok=True)
for input_file in input_dir.glob("*.in"):
    case = json.loads(input_file.read_text(encoding="utf-8"))
    label, onset_time = classify(case["timestamps"], case["values"])
    output_file = output_dir / f"{input_file.stem}.out"
    output_file.write_text(json.dumps({"label": label, "onset_time": onset_time}), encoding="utf-8")
