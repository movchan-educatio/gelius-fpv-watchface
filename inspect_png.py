from PIL import Image
import collections
im=Image.open("capture_analysis/moy_user_bg_decoded.png")
print(im.size, im.mode)
px=im.load()
alphas=collections.Counter(im.getchannel("A").getdata())
print("alpha values top:", alphas.most_common(8), "unique", len(alphas))
# bbox of non-transparent
print("bbox non-transparent:", im.getchannel("A").getbbox())
# opaque pixel colors distribution sample
rgb=im.convert("RGB")
print("extrema:", rgb.getextrema())
