import re
# Search for EZIPA raw format in SDK-related cached files or web? inspect ezipa_dec.c full key region
t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read().splitlines()
for i,l in enumerate(t,1):
    if re.search(r'ezipa_init_file_mode|ezipa_load_file_data|org_frame_offset_tbl|frame_hdr_offset|palette_num =|EZ_SWAP16|ezipa_frame_hdr_t|dispose_op|blend_op', l):
        print(i,l)
