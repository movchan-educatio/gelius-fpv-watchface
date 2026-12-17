import re
t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read()
for name in ['ezipa_parse_hdr','ezipa_parse_frame','ezipa_render_next_frame','ezipa_update_output_buf']:
    i=t.find(name)
    print('=====',name,i)
