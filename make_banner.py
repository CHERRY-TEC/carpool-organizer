"""Create a LinkedIn banner PNG using only Pillow (free, no API)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1600, 900
OUT = "linkedin-banner.png"

NAVY = (12, 24, 45)
TEAL = (16, 96, 104)
MINT = (110, 226, 200)
WHITE = (245, 250, 252)
MUTED = (165, 195, 205)


def font(size, bold=False):
    name = "arialbd.ttf" if bold else "arial.ttf"
    for path in (r"C:\Windows\Fonts\\" + name, r"C:\Windows\Fonts\\calibri.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def center(draw, y, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    x = (W - (box[2] - box[0])) / 2
    draw.text((x, y), text, font=fnt, fill=fill)


# Background gradient
img = Image.new("RGB", (W, H), NAVY)
px = img.load()
for y in range(H):
    for x in range(W):
        t = (x / W * 0.6 + y / H * 0.4)
        r = int(NAVY[0] * (1 - t) + TEAL[0] * t)
        g = int(NAVY[1] * (1 - t) + TEAL[1] * t)
        b = int(NAVY[2] * (1 - t) + TEAL[2] * t)
        px[x, y] = (r, g, b)

# Soft glow
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((480, -280, 1200, 420), fill=(20, 200, 180, 55))
glow = glow.filter(ImageFilter.GaussianBlur(90))
img = Image.alpha_composite(img.convert("RGBA"), glow)
draw = ImageDraw.Draw(img)

# Route lines and pins
routes = [
    [(130, 700), (360, 560), (620, 620), (900, 420), (1240, 500), (1500, 300)],
    [(90, 300), (330, 380), (560, 250), (880, 330), (1150, 190), (1510, 260)],
    [(200, 820), (520, 740), (780, 800), (1080, 660), (1420, 720)],
]
for pts in routes:
    for a, b in zip(pts, pts[1:]):
        draw.line([a, b], fill=(*MINT, 45), width=3)
for x, y in [(360, 560), (900, 420), (330, 380), (880, 330), (780, 800), (1150, 190)]:
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(*MINT, 180))
    draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=WHITE)

# Subtle frame
draw.rectangle((34, 34, W - 34, H - 34), outline=(*MINT, 90), width=2)

# Badge
badge = draw.textbbox((0, 0), "PYTHON PROJECT", font=font(22, True))
bw = badge[2] - badge[0] + 52
bx = (W - bw) / 2
draw.rounded_rectangle((bx, 118, bx + bw, 172), radius=27, fill=(16, 54, 62), outline=MINT, width=2)
draw.text((bx + 26, 130), "PYTHON PROJECT", font=font(22, True), fill=MINT)

# Text
center(draw, 232, "RideTogether", font(104, True), WHITE)
center(draw, 370, "Day Scholar Carpool Organizer", font(44, False), MINT)
draw.line(((W - 420) / 2, 455, (W + 420) / 2, 455), fill=(*MINT, 120), width=2)
center(draw, 500, "Kunta Sharanya   |   Moode Madhavi   |   Singireddy Charishma", font(30, True), WHITE)
center(draw, 566, "Malla Reddy Technical Campus   •   December 2026", font(26, False), MUTED)

# Small feature chips
chips = ["GROUP BY AREA", "SMART DRIVER ASSIGNMENT", "CSV EXPORT", "NEARBY MATCHING"]
f = font(20, True)
widths = [draw.textbbox((0, 0), c, font=f)[2] + 44 for c in chips]
total = sum(widths) + 18 * (len(chips) - 1)
x = (W - total) / 2
for c, w in zip(chips, widths):
    draw.rounded_rectangle((x, 650, x + w, 702), radius=26, fill=(16, 54, 62), outline=(90, 180, 170), width=1)
    draw.text((x + 22, 665), c, font=f, fill=WHITE)
    x += w + 18

img.convert("RGB").save(OUT, quality=95)
print("Created", OUT)
