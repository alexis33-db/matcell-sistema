from PIL import Image, ImageDraw, ImageFont


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if bold:
        candidates.extend(
            [
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/segoeuib.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ]
        )
    else:
        candidates.extend(
            [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]
        )

    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue

    return ImageFont.load_default()


def build_background(output_path: str):
    width, height = 1600, 700
    img = Image.new("RGB", (width, height), (8, 8, 10))
    draw = ImageDraw.Draw(img)

    for x in range(width):
        ratio = x / width
        shade = int(6 + (ratio**2.1) * 60)
        draw.line([(x, 0), (x, height)], fill=(shade, shade, shade))

    draw.ellipse((450, -140, 1300, 180), fill=(18, 18, 22))
    draw.ellipse((690, -48, 940, 26), fill=(238, 238, 238))
    draw.ellipse((640, -12, 1000, 140), fill=(75, 75, 78))
    draw.ellipse((900, 40, 1600, 720), fill=(57, 58, 60))
    draw.ellipse((980, 90, 1540, 650), fill=(63, 64, 66))

    orange = (255, 102, 0)
    white = (245, 245, 245)

    title_font = load_font(102, bold=True)
    stripe_font = load_font(74, bold=True)
    subtitle_font = load_font(44, bold=True)
    text_font = load_font(24)
    number_font = load_font(52, bold=True)

    draw.text((62, 26), "SOPORTE", fill=orange, font=title_font)
    draw.text((62, 158), "TECNICO", fill=orange, font=title_font)

    stripe_y = 312
    draw.rectangle((0, stripe_y, 730, stripe_y + 96), fill=orange)
    draw.text((52, stripe_y + 8), "iPhone - Multimarca", fill=white, font=stripe_font)

    draw.text((176, 414), "Banos de Agua Santa", fill=white, font=subtitle_font)
    draw.text(
        (84, 484), "MatCell - Calle Oriente y Pedro Vicente", fill=white, font=text_font
    )
    draw.text((280, 526), "Maldonado", fill=white, font=text_font)
    draw.text((90, 586), "0982448614", fill=white, font=number_font)
    draw.text((520, 586), "0987816143", fill=white, font=number_font)

    draw.ellipse((1330, 16, 1540, 226), outline=orange, width=3)
    draw.text((1380, 108), "MATCELL", fill=white, font=subtitle_font)

    draw.polygon(
        [(1535, 654), (1550, 670), (1565, 654), (1550, 638)],
        fill=(198, 198, 198),
    )

    img.save(output_path, format="PNG")


if __name__ == "__main__":
    build_background("app/static/img/matcell-login-bg.png")
