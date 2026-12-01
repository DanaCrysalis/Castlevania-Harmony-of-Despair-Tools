"""One-off: add the opt-in --hod_trace_files log to the runtime's NtCreateFile."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "external", "rexglue-sdk", "src", "kernel", "xboxkrnl", "xboxkrnl_io.cpp")
s = open(p, encoding="utf-8").read()
if "hod_trace_files" in s:
    raise SystemExit("already patched")
old = """  *handle_out = handle;
  if (XFAILED(result)) {
    REXKRNL_IMPORT_FAIL("NtCreateFile", "path='{}' -> {:#x}", target_path, result);"""
new = """  *handle_out = handle;
  if (REXCVAR_GET(hod_trace_files)) {
    REXKRNL_INFO("HoD file open: '{}' -> {:#x}", target_path, result);
  }
  if (XFAILED(result)) {
    REXKRNL_IMPORT_FAIL("NtCreateFile", "path='{}' -> {:#x}", target_path, result);"""
assert old in s
s = s.replace(old, new, 1)
anchor = "u32 NtCreateFile_entry("
s = s.replace(anchor, 'REXCVAR_DEFINE_BOOL(hod_trace_files, false, "HoD Editor",\n'
              '                    "Log every guest file open (map/asset debugging).");\n\n' + anchor, 1)
open(p, "w", encoding="utf-8").write(s)
print("patched")
