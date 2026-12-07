# NOTE: meson REPLACES (not appends to) the c_args/cpp_args option when it is
# given on the command line, so repeated c_args entries on the CLI keep only
# the last value. The [built-in options] section of a native file is the
# reliable way to pass an ARRAY of compiler arguments.

native_file_content = """[binaries]
c = 'cl'
cpp = 'cl'
ar = 'lib'
ld = 'link'
exe_wrapper = ''

[host_machine]
system = 'windows'
cpu_family = 'x86_64'
cpu = 'x86_64'
endian = 'little'

[built-in options]
c_args = ['/DWINAPI_FAMILY=WINAPI_FAMILY_APP', '/D_WIN32_WINNT=0x0A00', '/DSEM_FAILCRITICALERRORS=1', '/DHAVE_DBGHELP=0', '/wd4189', '/wd4267', '/wd4996', '/wd4146', '/wd4244', '/wd4389', '/wd4838', '/wd4302', '/wd4018', '/wd4056', '/wd4305', '/wd4351', '/wd4756', '/wd4800', '/wd4291', '/wd4624', '/wd4309', '/wd5105']
cpp_args = ['/DWINAPI_FAMILY=WINAPI_FAMILY_APP', '/D_WIN32_WINNT=0x0A00', '/DSEM_FAILCRITICALERRORS=1', '/DHAVE_DBGHELP=0', '/wd4189', '/wd4267', '/wd4996', '/wd4146', '/wd4244', '/wd4389', '/wd4838', '/wd4302', '/wd4018', '/wd4056', '/wd4305', '/wd4351', '/wd4756', '/wd4800', '/wd4291', '/wd4624', '/wd4309', '/wd5105']
"""
with open("mesa/native-file.txt", "w", encoding="utf-8") as f:
    f.write(native_file_content)
print("Native file created")
