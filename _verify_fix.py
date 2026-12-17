import importlib.util, struct
spec = importlib.util.spec_from_file_location("u", "upload_moy_bg.py")
u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)

orig = open("capture_analysis/moy_user_bg.bin","rb").read()
hud  = open("test_ezip/chip_sf55x/hud_static_rgba.bin","rb").read()
print("orig", len(orig), "hud", len(hud))
print("ctrl0 orig:", u.build_ctrl0(len(orig)).hex(' '))
print("ctrl0 hud :", u.build_ctrl0(len(hud)).hex(' '))
print("path  orig:", u.build_ctrl_path(u.PATH, len(orig))[:16].hex(' '), "... len", len(u.build_ctrl_path(u.PATH, len(orig))))
print("path  hud :", u.build_ctrl_path(u.PATH, len(hud))[:16].hex(' '), "... len", len(u.build_ctrl_path(u.PATH, len(hud))))

# exact compare with captured control messages
exp0 = bytes.fromhex("04000b000000070002000110290300")
expp = bytes.fromhex("04002f0002002b001029030025002f696d616765735f66732f64796e616d69635f62672f6d6f795f757365725f62672e62696e")
print("ctrl0 matches capture:", u.build_ctrl0(len(orig)) == exp0)
print("path  matches capture:", u.build_ctrl_path(u.PATH, len(orig)) == expp)

# stream lengths
s_orig, n_orig = u.build_data_stream(orig)
s_hud, n_hud = u.build_data_stream(hud)
print("orig stream:", len(s_orig), "blocks", n_orig, "| capture stream: 211174")
print("hud  stream:", len(s_hud), "blocks", n_hud)
print("ctrl0 declared size hud:", struct.unpack("<I", u.build_ctrl0(len(hud))[7:11])[0])
