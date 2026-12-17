from PIL import Image, ImageDraw
import os, math
W,H=466,466
cx,cy=W//2,H//2
im=Image.new('RGBA',(W,H),(0,0,0,0))  # прозорий фон
d=ImageDraw.Draw(im)
# центральний приціл (циан, непрозорий)
d.ellipse((cx-18,cy-18,cx+18,cy+18), outline=(0,255,255,255), width=3)
d.line((cx-34,cy,cx+34,cy), fill=(0,255,255,255), width=2)
d.line((cx,cy-34,cx,cy+34), fill=(0,255,255,255), width=2)
# динамічне колесо (помаранчеве, непрозорий)
d.ellipse((cx-130,cy+60,cx+130,cy+320), outline=(255,120,0,255), width=3)
d.line((cx,cy+60,cx,cy+320), fill=(255,120,0,255), width=2)
d.line((cx-130,cy+190,cx+130,cy+190), fill=(255,120,0,255), width=2)
# corner brackets (блакитний)
for (sx,sy) in [(40,40),(W-40,40),(40,H-40),(W-40,H-40)]:
    d.line((sx,sy,sx+34,sy), fill=(0,180,255,255), width=3)
    d.line((sx,sy,sx,sy+34), fill=(0,180,255,255), width=3)
# низький рядок даних
d.text((40,H-30),'FPV  HD  ALT  SPD', fill=(0,255,255,255))
im.save('frames_hud/hud_static_rgba.png')
print('saved RGBA', im.size)
