# Print ezipa_dec.c parsing sections around init_file_mode and load_file_data
t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read()
a=t.find('static int32_t ezipa_init_file_mode')
print(t[a:a+6200])
