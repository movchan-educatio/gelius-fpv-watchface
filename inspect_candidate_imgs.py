from PIL import Image
import os
for p in [r'C:\Users\USER_UA\Desktop\00171aeb-97e0-4612-9e14-8379e6639d5f.webp', r'C:\Users\USER_UA\Desktop\Без імені.png']:
    try:
        im=Image.open(p)
        print(p, im.size, im.mode, 'frames', getattr(im,'n_frames',1), 'anim', getattr(im,'is_animated',False), 'format',im.format)
        if getattr(im,'is_animated',False):
            for i in range(min(im.n_frames,12)):
                im.seek(i); print(' frame',i, im.info.get('duration'), im.size)
    except Exception as e: print('ERR',p,e)
