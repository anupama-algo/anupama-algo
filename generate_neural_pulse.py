import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


WIDTH, HEIGHT = 960, 360
FRAMES = 24
DURATION = 120

BACKGROUND = (7, 12, 27)

COLORS = [
    (105, 175, 235),
    (88, 202, 190),
    (157, 151, 225),
    (190, 207, 231),
]

LAYER_COUNTS = [5, 7, 8, 9, 8, 6, 4]
LAYER_X = [75, 210, 345, 480, 615, 750, 885]

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "contributions.json"
OUTPUT_FILE = BASE_DIR / "assets" / "neural-pulse.gif"

random.seed(42)


def load_contribution_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            "contributions.json was not found."
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    days = data.get("days", [])

    if not days:
        raise ValueError(
            "No daily contribution data was found."
        )

    days = sorted(days, key=lambda item: item["date"])

    counts = [
        max(0, int(day["count"]))
        for day in days
    ]

    if not any(counts):
        raise ValueError(
            "Contribution data contains no activity."
        )

    return data, counts


CONTRIBUTION_DATA, DAILY_COUNTS = load_contribution_data()


def build_frame_activations(counts):
    segment_totals = []

    for frame in range(FRAMES):
        start = frame * len(counts) // FRAMES
        end = (frame + 1) * len(counts) // FRAMES

        segment_total = sum(counts[start:end])
        segment_totals.append(segment_total)

    maximum = max(segment_totals)

    normalized = [
        math.log1p(value) / math.log1p(maximum)
        if maximum > 0 else 0
        for value in segment_totals
    ]

    activations = []

    for frame in range(FRAMES):
        previous = normalized[(frame - 1) % FRAMES]
        current = normalized[frame]
        following = normalized[(frame + 1) % FRAMES]

        smoothed = (
            previous * 0.20
            + current * 0.60
            + following * 0.20
        )

        activations.append(smoothed)

    return segment_totals, activations


SEGMENT_TOTALS, FRAME_ACTIVATIONS = build_frame_activations(
    DAILY_COUNTS
)


def create_network():
    nodes = []
    edges = []

    for layer, count in enumerate(LAYER_COUNTS):
        column = []

        spacing = min(43, 250 / max(count - 1, 1))
        start_y = HEIGHT / 2 - (count - 1) * spacing / 2

        for index in range(count):
            x = LAYER_X[layer]
            y = start_y + index * spacing
            y += random.uniform(-4, 4)

            column.append((x, y))

        nodes.append(column)

    for layer in range(len(nodes) - 1):
        for source in nodes[layer]:
            for target in nodes[layer + 1]:
                edges.append((source, target, layer))

    return nodes, edges


LAYERS, EDGES = create_network()

ALL_NODES = [
    (x, y, layer, index)
    for layer, column in enumerate(LAYERS)
    for index, (x, y) in enumerate(column)
]

PULSE_EDGES = random.sample(
    range(len(EDGES)),
    min(65, len(EDGES))
)


def make_background():
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)

    atmosphere = Image.new(
        "RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(atmosphere)

    draw.ellipse(
        (210, -80, 750, 440),
        fill=(35, 80, 130, 25)
    )

    atmosphere = atmosphere.filter(
        ImageFilter.GaussianBlur(85)
    )

    return Image.alpha_composite(
        image.convert("RGBA"),
        atmosphere
    )


def draw_dotted_connections(draw):
    for (x1, y1), (x2, y2), layer in EDGES:
        distance = math.hypot(x2 - x1, y2 - y1)
        dot_count = max(2, int(distance / 13))

        color = COLORS[layer % len(COLORS)]

        for i in range(1, dot_count):
            t = i / dot_count

            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t

            draw.ellipse(
                (
                    px - 1,
                    py - 1,
                    px + 1,
                    py + 1
                ),
                fill=(*color, 45)
            )


def get_node_intensity(frame, layer, index):
    activity = FRAME_ACTIVATIONS[frame]

    progress = frame / FRAMES
    wave_layer = progress * (len(LAYER_COUNTS) - 1)

    distance = abs(layer - wave_layer)

    propagation = max(
        0.12,
        1.0 - distance * 0.14
    )

    local_activity = activity * propagation

    phase = (
        progress * 2 * math.pi
        + layer * 0.8
        + index * 0.55
    )

    subtle_pulse = (
        (math.sin(phase) + 1) / 2
    ) * 0.10

    intensity = (
        0.12
        + local_activity * 0.78
        + subtle_pulse
    )

    return min(1.0, intensity)


def create_frame(frame):
    progress = frame / FRAMES
    activity = FRAME_ACTIVATIONS[frame]

    image = make_background()

    glow = Image.new(
        "RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(glow)

    # Draw the original dotted neural connections.
    draw_dotted_connections(draw)

    # Contribution-driven travelling signals.
    active_pulses = round(
        activity * len(PULSE_EDGES)
    )

    for pulse_index, edge_index in enumerate(
        PULSE_EDGES[:active_pulses]
    ):
        (x1, y1), (x2, y2), layer = EDGES[edge_index]

        offset = (
            progress * 1.8
            + pulse_index / max(active_pulses, 1)
        ) % 1

        px = x1 + (x2 - x1) * offset
        py = y1 + (y2 - y1) * offset

        color = COLORS[layer % len(COLORS)]

        draw.ellipse(
            (px - 8, py - 8, px + 8, py + 8),
            fill=(*color, int(25 + activity * 40))
        )

        draw.ellipse(
            (px - 2.5, py - 2.5, px + 2.5, py + 2.5),
            fill=(*color, 255)
        )

    # Draw contribution-responsive glowing neurons.
    for x, y, layer, index in ALL_NODES:
        intensity = get_node_intensity(
            frame, layer, index
        )

        radius = 4 + intensity * 2.5
        color = COLORS[layer % len(COLORS)]

        draw.ellipse(
            (
                x - radius * 3,
                y - radius * 3,
                x + radius * 3,
                y + radius * 3
            ),
            fill=(
                *color,
                int(18 + intensity * 30)
            )
        )

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(
                *color,
                int(160 + intensity * 95)
            )
        )

    # Blur the glow without losing the dotted appearance.
    glow = glow.filter(
        ImageFilter.GaussianBlur(5)
    )

    image = Image.alpha_composite(image, glow)

    # Restore crisp dotted connections.
    sharp = Image.new(
        "RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)
    )
    sharp_draw = ImageDraw.Draw(sharp)

    draw_dotted_connections(sharp_draw)

    # Add sharp neuron centres.
    for x, y, layer, index in ALL_NODES:
        intensity = get_node_intensity(
            frame, layer, index
        )

        radius = 2 + intensity * 1.5
        color = COLORS[layer % len(COLORS)]

        sharp_draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(*color, 255)
        )

    image = Image.alpha_composite(image, sharp)

    return image.convert("RGB")


def main():
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    frames = [
        create_frame(i)
        for i in range(FRAMES)
    ]

    frames[0].save(
        OUTPUT_FILE,
        save_all=True,
        append_images=frames[1:],
        duration=DURATION,
        loop=0,
        optimize=True
    )

    print("Contribution-driven neural network generated!")
    print("Username:", CONTRIBUTION_DATA["username"])
    print(
        "Total contributions:",
        CONTRIBUTION_DATA["total_contributions"]
    )
    print("Days processed:", len(DAILY_COUNTS))
    print("Animation frames:", FRAMES)
    print("Layers:", len(LAYER_COUNTS))
    print("Neurons:", len(ALL_NODES))
    print("Connections:", len(EDGES))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
