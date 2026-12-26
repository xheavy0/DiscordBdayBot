# ============================
# დაბადების დღის ბარათი (სურათი)
# ============================
# ფონზე ხატავს იუბილარის მრგვალ ავატარს, სახელს და ასაკს.
# ფონი: assets/birthday_bg.png (ან .jpg). თუ არ არის, ბოტი სადა ფონს დახატავს.
# ქართული ფონტი: assets/fonts/-ში ჩადებული .ttf ან სერვერზე დაყენებული Noto Sans Georgian
# (sudo apt install fonts-noto-core). ფონტის გარეშე ბარათი არ იხატება და ბოტი ჩვეულებრივ embed-ს აგზავნის.
# Noto Sans Georgian-ში მხოლოდ ქართული ასოებია, ამიტომ ლათინურს, ციფრებსა და „!“-ს
# სათადარიგო ფონტით ვხატავთ (FALLBACK_FONT_CANDIDATES), თორემ მათ ადგილას კუბიკები ჩნდება.
import glob
import io
import os
import random
import unicodedata

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
except ImportError:  # Pillow არ არის დაყენებული — ბარათის გარეშე ვმუშაობთ
    Image = None

CARD_W = 1280
NEON_PINK = (255, 79, 216)
NEON_CYAN = (64, 224, 255)
WHITE = (255, 255, 255)
SOFT = (220, 215, 255)

BG_CANDIDATES = ["assets/birthday_bg.png", "assets/birthday_bg.jpg", "assets/birthday_bg.jpeg"]
FONT_CANDIDATES = [
    "assets/fonts/*Georgian*Bold*.ttf",
    "assets/fonts/*.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansGeorgian-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansGeorgian-Regular.ttf",
    "/usr/share/fonts/**/NotoSansGeorgian*.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",  # ლოკალური ტესტისთვის Windows-ზე
    "C:/Windows/Fonts/sylfaen.ttf",
]
# რაც ქართულ ფონტს აკლია, ამათში ვეძებთ, ამ თანმიმდევრობით
FALLBACK_FONT_CANDIDATES = [
    "assets/fonts/*.ttf",
    "/usr/share/fonts/**/NotoSans-Bold.ttf",
    "/usr/share/fonts/**/NotoSans-Regular.ttf",
    "/usr/share/fonts/**/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/**/NotoSansSymbols2-Regular.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/seguisym.ttf",
]
REQUIRED_CHARS = "აA0!"  # ამათ გარეშე ბარათი კუბიკებით გამოვიდოდა
LETTER_SPACING = 0.08   # ასოებს შორის დაშორება (ფონტის ზომის წილი)
GLITCH = 0.035          # ციანი/ვარდისფერი „გლიჩ“ წანაცვლება (ფონტის ზომის წილი)


def _find_font():
    for pattern in FONT_CANDIDATES:
        matches = sorted(glob.glob(pattern, recursive=True))
        if matches:
            return matches[0]
    return None


def _font_paths() -> list:
    """ქართული ფონტი პირველია, მერე სათადარიგოები."""
    main = _find_font()
    if main is None:
        return []
    paths = [main]
    for pattern in FALLBACK_FONT_CANDIDATES:
        paths += [p for p in sorted(glob.glob(pattern, recursive=True)) if p not in paths]
    return paths


class FontSet:
    """ერთი ზომის რამდენიმე ფონტი: თითო სიმბოლოს ის ხატავს, რომელსაც ეს სიმბოლო აქვს."""

    def __init__(self, paths, size):
        self.size = size
        self.fonts = [ImageFont.truetype(path, size) for path in paths]
        self._by_char = {}

    def font_for(self, ch):
        """None — სიმბოლო არცერთ ფონტში არ არის."""
        if ch not in self._by_char:
            self._by_char[ch] = next((f for f in self.fonts if _has_glyph(f, ch)), None)
        return self._by_char[ch]

    def has(self, ch) -> bool:
        return self.font_for(ch) is not None

    def getmetrics(self):
        return self.fonts[0].getmetrics()


def card_available() -> bool:
    if Image is None:
        return False
    paths = _font_paths()
    if not paths:
        return False
    try:
        fonts = FontSet(paths, 24)
    except OSError as e:
        print(f"⚠️ ბარათის ფონტი ვერ გაიხსნა: {e}")
        return False
    return all(fonts.has(ch) for ch in REQUIRED_CHARS)


def _background():
    """ფონი იმავე პროპორციით, რაც ფაილს აქვს (სიგანე CARD_W)."""
    for path in BG_CANDIDATES:
        if os.path.exists(path):
            bg = Image.open(path).convert("RGB")
            height = round(CARD_W * bg.height / bg.width)
            return bg.resize((CARD_W, height), Image.LANCZOS)

    # სადა ფონი კონფეტით, სანამ საკუთარი ფონი არ გვაქვს
    w, h = CARD_W, 720
    bg = Image.new("RGB", (w, h), (24, 20, 60))
    draw = ImageDraw.Draw(bg)
    draw.ellipse((-120, -160, 380, 300), fill=(52, 40, 120))
    draw.ellipse((950, 450, 1450, 950), fill=(100, 30, 80))
    rng = random.Random(7)
    colors = [NEON_PINK, NEON_CYAN, (239, 159, 39), (175, 169, 236)]
    for _ in range(70):
        x, y, s = rng.randint(0, w), rng.randint(0, h), rng.randint(8, 18)
        draw.rectangle((x, y, x + s, y + s // 2), fill=rng.choice(colors))
    return bg


def _has_glyph(font, ch) -> bool:
    if ch.isspace():
        return True
    missing = font.getmask("\U0010FFFF")
    mask = font.getmask(ch)
    if 0 in mask.size or mask.getbbox() is None:  # უხილავი სიმბოლო (მაგ. emoji-ს ვარიაციის ნიშანი)
        return False
    return mask.size != missing.size or bytes(mask) != bytes(missing)


def _drawable(text: str, fonts) -> str:
    """ტოვებს მხოლოდ იმას, რისი დახატვაც შეგვიძლია: 𝓓𝓪𝓭𝓭𝔂 → Daddy, emoji ამოვარდება."""
    out = []
    for ch in unicodedata.normalize("NFC", text):
        out += ch if fonts.has(ch) else filter(fonts.has, unicodedata.normalize("NFKC", ch))
    return " ".join("".join(out).split())


def _cyber_case(text: str, font) -> str:
    """ქართულ ტექსტს მთავრულით (დიდი ასოებით) ვწერთ, თუ ფონტს ეს ასოები აქვს."""
    upper = text.upper()
    if all(font.has(ch) for ch in upper):
        return upper
    return text


def _spacing(font):
    return font.size * LETTER_SPACING


def _text_width(draw, text, font):
    return sum(draw.textlength(ch, font=font.font_for(ch)) for ch in text) + _spacing(font) * max(len(text) - 1, 0)


def _draw_spaced(draw, x, y, text, font, fill):
    baseline = y + font.getmetrics()[0]  # სხვადასხვა ფონტი ერთ ხაზზე რომ დაჯდეს
    for ch in text:
        ch_font = font.font_for(ch)
        draw.text((x, baseline), ch, font=ch_font, fill=fill, anchor="ls")
        x += draw.textlength(ch, font=ch_font) + _spacing(font)


def _fit_font(draw, text, paths, start_size, max_width):
    size = start_size
    while size > 24:
        font = FontSet(paths, size)
        if _text_width(draw, _cyber_case(text, font), font) <= max_width:
            return font
        size -= 4
    return FontSet(paths, size)


def _neon_text(card, cx, y, text, font, fill, glow, radius=10, glitch=False) -> int:
    """ნეონის ნათება + სურვილისამებრ „გლიჩ“ ეფექტი. აბრუნებს ხაზის სიმაღლეს."""
    text = _cyber_case(text, font)
    measure = ImageDraw.Draw(card)
    x = cx - _text_width(measure, text, font) / 2

    layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
    _draw_spaced(ImageDraw.Draw(layer), x, y, text, font, glow + (255,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    card.alpha_composite(layer)
    card.alpha_composite(layer)  # ორჯერ, რომ ნათება უფრო მკვეთრი იყოს

    if glitch:
        shift = max(2, round(font.size * GLITCH))
        split = Image.new("RGBA", card.size, (0, 0, 0, 0))
        split_draw = ImageDraw.Draw(split)
        _draw_spaced(split_draw, x - shift, y, text, font, NEON_CYAN + (210,))
        _draw_spaced(split_draw, x + shift, y, text, font, NEON_PINK + (210,))
        card.alpha_composite(split)

    _draw_spaced(ImageDraw.Draw(card), x, y, text, font, fill)
    ascent, descent = font.getmetrics()
    return ascent + descent


def render_card(avatar_bytes: bytes, name: str, title: str, age_line: str = "",
                fallback_name: str = "") -> io.BytesIO:
    """fallback_name — რას დავწერთ, თუ name-ის არცერთი სიმბოლო არ იხატება (მაგ. მხოლოდ emoji-ა)."""
    font_paths = _font_paths()
    fonts = FontSet(font_paths, 24)
    name = _drawable(name, fonts) or _drawable(fallback_name, fonts)
    title = _drawable(title, fonts)
    age_line = _drawable(age_line, fonts)

    card = _background().convert("RGBA")
    W, H = card.size

    # ცენტრში ოდნავ ვამუქებთ, რომ ტექსტი ნებისმიერ ფონზე იკითხებოდეს
    shade = Image.new("L", card.size, 0)
    ImageDraw.Draw(shade).ellipse((W * 0.22, H * 0.02, W * 0.78, H * 0.68), fill=150)
    shade = shade.filter(ImageFilter.GaussianBlur(70))
    dark = Image.new("RGBA", card.size, (5, 3, 20, 255))
    dark.putalpha(shade)
    card = Image.alpha_composite(card, dark)

    # მრგვალი ავატარი ნეონის ჩარჩოთი
    size = int(H * 0.30)
    cx, top = W // 2, int(H * 0.08)
    avatar = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA")
    avatar = ImageOps.fit(avatar, (size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)

    ring = 7
    box = (cx - size // 2 - ring, top - ring, cx + size // 2 + ring, top + size + ring)
    glow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(box, outline=NEON_PINK + (255,), width=ring * 3)
    card.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(card).ellipse(box, fill=NEON_PINK)
    card.paste(avatar, (cx - size // 2, top), mask)

    # ტექსტი ავატარის ქვეშ, ცენტრში
    draw = ImageDraw.Draw(card)
    max_w = int(W * 0.60)
    title_font = _fit_font(draw, title, font_paths, int(H * 0.058), max_w)
    name_font = _fit_font(draw, name, font_paths, int(H * 0.105), max_w)
    age_font = _fit_font(draw, age_line or " ", font_paths, int(H * 0.045), max_w)

    y = top + size + int(H * 0.025)
    y += _neon_text(card, cx, y, title, title_font, NEON_CYAN, NEON_CYAN, radius=8)
    y += _neon_text(card, cx, y, name, name_font, WHITE, NEON_PINK, radius=12, glitch=True)
    if age_line:
        _neon_text(card, cx, y, age_line, age_font, SOFT, NEON_PINK, radius=6)

    out = io.BytesIO()
    card.convert("RGB").save(out, "JPEG", quality=90)
    out.seek(0)
    return out
