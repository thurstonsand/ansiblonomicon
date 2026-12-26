# sheet.py out cols width img=label ...
import sys

from PIL import Image, ImageDraw, ImageFont

out, cols, w, *items = sys.argv[1:]
cols, w = int(cols), int(w)
ims = []
font = ImageFont.load_default(20)
for it in items:
    p, _, l = it.partition("=")
    im = Image.open(p).convert("RGB")
    im = im.resize((w, im.height * w // im.width), Image.LANCZOS)
    if l:
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, d.textlength(l, font) + 20, 34), fill=(20, 24, 27))
        d.text((10, 5), l, (240, 240, 240), font)
    ims.append(im)
h = max(i.height for i in ims)
rows = -(-len(ims) // cols)
s = Image.new(
    "RGB", (cols * w + 6 * (cols - 1), rows * h + 6 * (rows - 1)), (20, 24, 27)
)
for i, im in enumerate(ims):
    s.paste(im, (i % cols * (w + 6), i // cols * (h + 6)))
s.save(out)
