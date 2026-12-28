"""Night Ferry. Play the two sample exports with python3 -B crossing.py."""
import json
from pathlib import Path


def landing(pier, sprite):
    """Edit this function only. The result is the sprite origin at arrival."""
    return pier - len(sprite["rows"][0])


def replay(sprite, scene, trace, rule=landing):
    """Yield a raster at each tick. A dot in a sprite is transparent."""
    if trace["event"] == "SEND_FERRY":
        start, end = scene["start"], rule(scene["pier"], sprite)
    elif trace["event"] == "RETURN_TO_WEST":
        start, end = scene["waypoint"], scene["start"]
    else:
        raise ValueError("Unknown input.")
    pier, width, ticks = scene["pier"], scene["width"], trace["ticks"]
    base = [" " * width] * scene["water"] + ["~" * width] * (scene["height"] - scene["water"])
    for y in range(scene["deck"], scene["deck"] + 3):
        base[y] = base[y][:pier] + "P" * (width - pier)
    for t in range(ticks + 1):
        # Integer smoothstep keeps the same raster on every supported platform.
        x = start + (end - start) * t**2 * (3 * ticks - 2 * t) // ticks**3
        frame = base.copy()
        for y, row in enumerate(sprite["rows"], start=scene["deck"] - 3):
            line = list(frame[y])
            for i, pixel in enumerate(row, start=x):
                if pixel != ".":
                    if i < 0 or i >= width:
                        raise ValueError("Sprite outside frame.")
                    line[i] = pixel
            frame[y] = "".join(line)
        yield frame


if __name__ == "__main__":
    def read(name):
        return json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))

    for label, export in read("art.json").items():
        last = list(replay(export, read("layout.json"), read("trace.json")))[-1]
        print(label)
        print("\n".join(row for row in last if "H" in row or "C" in row))
