from PIL import Image, ImageDraw
import os, shutil
os.makedirs('test_ezip', exist_ok=True)
# tiny 4-frame GIF 64x64 moving square
frames=[]
for i in range(4):
    im=Image.new('RGB',(64,64),(0,0,0))
    d=ImageDraw.Draw(im)
    d.rectangle((8+i*10,20,28+i*10,44), fill=(0,255,0) if i%2==0 else (255,60,0))
    d.text((2,2), f'F{i}', fill=(255,255,255))
    frames.append(im)
frames[0].save('test_ezip/tiny.gif', save_all=True, append_images=frames[1:], duration=100, loop=0, disposal=2)
# APNG RGBA 4 frames
aframes=[]
for i in range(4):
    im=Image.new('RGBA',(64,64),(0,0,0,0))
    d=ImageDraw.Draw(im)
    d.rectangle((8+i*10,20,28+i*10,44), fill=(0,255,0,255) if i%2==0 else (255,60,0,255))
    aframes.append(im)
aframes[0].save('test_ezip/tiny_apng.png', save_all=True, append_images=aframes[1:], duration=100, loop=0, format='PNG', disposal=2, blend=0)
# single RGBA png with alpha
im=Image.new('RGBA',(64,64),(0,0,0,0)); d=ImageDraw.Draw(im); d.ellipse((4,4,60,60), fill=(255,0,0,200)); im.save('test_ezip/single_alpha.png')
im2=Image.new('RGB',(64,64),(0,0,0)); d=ImageDraw.Draw(im2); d.rectangle((10,10,50,50), fill=(0,128,255)); im2.save('test_ezip/single_rgb.png')
print('created', os.listdir('test_ezip'))
