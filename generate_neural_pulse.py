import math
import random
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

random.seed(42)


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


def create_frame(frame):
    progress = frame / FRAMES
    phase = progress * 2 * math.pi

    image = make_background()

    glow = Image.new(
        "RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)
    )
    draw = ImageDraw.Draw(glow)

    # Draw dotted neural connections.
    draw_dotted_connections(draw)

    # Draw travelling activation signals.
    for pulse_index, edge_index in enumerate(PULSE_EDGES):
        (x1, y1), (x2, y2), layer = EDGES[edge_index]

        offset = (
            progress + pulse_index / len(PULSE_EDGES)
        ) % 1

        px = x1 + (x2 - x1) * offset
        py = y1 + (y2 - y1) * offset

        color = COLORS[layer % len(COLORS)]

        draw.ellipse(
            (px - 8, py - 8, px + 8, py + 8),
            fill=(*color, 65)
        )

        draw.ellipse(
            (px - 2.5, py - 2.5, px + 2.5, py + 2.5),
            fill=(*color, 255)
        )

    # Draw softly glowing neurons.
    for x, y, layer, index in ALL_NODES:
        offset = layer * 0.8 + index * 0.55
        intensity = (math.sin(phase + offset) + 1) / 2

        radius = 4 + intensity * 2.5
        color = COLORS[layer % len(COLORS)]

        draw.ellipse(
            (
                x - radius * 3,
                y - radius * 3,
                x + radius * 3,
                y + radius * 3
            ),
            fill=(*color, int(18 + intensity * 30))
        )

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(*color, int(160 + intensity * 95))
        )

    # Blur the glow without losing the dotted appearance.
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    image = Image.alpha_composite(image, glow)

    # Add crisp dotted connections on top.
    sharp = Image.new(
        "RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0)
    )
    sharp_draw = ImageDraw.Draw(sharp)

    draw_dotted_connections(sharp_draw)

    # Add sharp neuron centres.
    for x, y, layer, index in ALL_NODES:
        offset = layer * 0.8 + index * 0.55
        intensity = (math.sin(phase + offset) + 1) / 2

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


frames = [create_frame(i) for i in range(FRAMES)]

frames[0].save(
    "assets/neural-pulse.gif",
    save_all=True,
    append_images=frames[1:],
    duration=DURATION,
    loop=0,
    optimize=True
)

print("Deep Neural Network animation generated!")
print("Layers:", len(LAYER_COUNTS))
print("Neurons:", len(ALL_NODES))
print("Connections:", len(EDGES))
print("Output: assets/neural-pulse.gif")
