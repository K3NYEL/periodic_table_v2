from collections import Counter
from dataclasses import fields, is_dataclass
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from pages.table.view import Table


def walk(root):
    stack = [root]
    seen = set()
    while stack:
        control = stack.pop()
        if control is None or id(control) in seen or not hasattr(control, "_i"):
            continue
        seen.add(id(control))
        yield control
        children = list(getattr(control, "controls", None) or [])
        content = getattr(control, "content", None)
        if content is not None:
            children.append(content)
        stack.extend(children)


def freeze(value):
    if value is None or isinstance(value, (str, int, float, bool, bytes)):
        return value
    if hasattr(value, "_i"):
        return ("control", id(value))
    if isinstance(value, (tuple, list)):
        return tuple(freeze(item) for item in value)
    if isinstance(value, dict):
        return tuple(sorted((str(key), freeze(item)) for key, item in value.items()))
    if is_dataclass(value):
        return tuple((field.name, freeze(getattr(value, field.name))) for field in fields(value))
    return id(value)


def snapshot(root):
    result = {}
    for control in walk(root):
        if is_dataclass(control):
            values = {field.name: getattr(control, field.name) for field in fields(control)}
        else:
            values = vars(control) if hasattr(control, "__dict__") else {}
        result[id(control)] = {name: freeze(value) for name, value in values.items()}
    return result


def main():
    construction_samples = []
    table = None
    for _ in range(5):
        started = perf_counter()
        table = Table(initial_width=1280)
        construction_samples.append((perf_counter() - started) * 1000)
    construction_ms = statistics.median(construction_samples)
    controls = list(walk(table))
    before = snapshot(table)
    table.element._on_layout_size_change(type("SizeEvent", (), {"width": 1280, "height": 720})())
    after = snapshot(table)
    changed = 0
    for control_id, values in before.items():
        for name, value in values.items():
            if control_id in after and after[control_id].get(name) != value:
                changed += 1
    counts = Counter(type(control).__name__ for control in controls)
    animated = sum(
        1 for control in controls
        if any(
            getattr(control, attribute, None) is not None
            for attribute in ("animate_scale", "animate_opacity", "animate_size", "animate_rotation", "animate_offset")
        )
    )
    tooltips = sum(1 for control in controls if getattr(control, "tooltip", None) is not None)
    print(f"Table construction (median of 5): {construction_ms:.2f} ms")
    print(f"Total controls: {len(controls)}")
    print(f"Animated controls: {animated}")
    print(f"Tooltips: {tooltips}")
    print(f"Properties changed after first size event: {changed}")
    print("Control types:", dict(counts))


if __name__ == "__main__":
    main()
