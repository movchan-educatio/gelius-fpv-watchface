from PIL import Image, ImageDraw
import os, math
os.makedirs('frames_hud', exist_ok=True)
W,H=466,466
cx,cy=W//2,H//2
R=150
for i in range(8):
    im=Image.new('RGB',(W,H),(0,0,0))
    d=ImageDraw.Draw(im)
    # верхня вільна зона для zegara (~0-90 px) - залишаємо чорну
    # центральний приціл
    d.ellipse((cx-18,cy-18,cx+18,cy+18), outline=(0,255,255), width=3)
    d.line((cx-30,cy,cx+30,cy), fill=(0,255,255), width=2)
    d.line((cx,cy-30,cx,cy+30), fill=(0,255,255), width=2)
    # círculi HUD
    ang = i*math.pi/4
    x = cx + int(R*math.cos(ang)); y = cy + int(R*math.sin(ang))
    d.ellipse((x-22,y-22,x+22,y+22), outline=(255,120,0), width=3)
    d.line((cx,cy,x,y), fill=(255,120,0), width=3)
    # lower "skeleton" lines
    for k in range(4):
        a = ang + k*math.pi/2
        x2 = cx + int(200*math.cos(a)); y2 = cy + int(200*math.sin(a))
        d.line((cx+120*math.cos(a), cy+120*math.sin(a), x2, y2), fill=(80,80,80), width=2)
    # corner brackets
    for (sx,sy) in [(40,40),(W-40,40),(40,H-40),(W-40,H-40)]:
        d.line((sx,sy,sx+30,sy), fill=(0,180,255), width=3)
        d.line((sx,sy,sx,sy+30), fill=(0,180,255), width=3)
    p=f'frames_hud/f{i:02d}.png'
    im.save(p)
print('saved', len(os.listdir('frames_hud')))
# make gif
ims=[Image.open(f'frames_hud/f{i:02d}.png') for i in range(8)]
ims[0].save('test_ezip/hud8.gif', save_all=True, append_images=ims[1:], duration=120, loop=0, disposal=2)
print('gif made', os.path.getsize('test_ezip/hud8.gif'))
