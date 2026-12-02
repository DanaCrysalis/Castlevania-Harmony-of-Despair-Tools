/* hodluac: a syntax check of behaviour scripts (`luac -p` for the HoD behaviour engine), Dana's request 6.
   It is the engine's own patched Lua 5.4.9 (tools/hodproxy/behaviour/lua, read only: PATCHES.md), loading each script
   the way the engine does (bh_lua.h lm_require: luaL_loadbufferx, text mode, chunk name "=<script id>"), so it refuses
   exactly what the engine refuses at the mod's start: syntax errors, Lua's limits (200 locals in a function, 255
   upvalues, the parser nesting the engine caps at 64), the '<close>' attribute the engine's parser refuses, a string
   literal past the 64 KB cap. Nothing is run. Built by tools/luacheck/build.cmd into tools/bin/luacheck; hodlib/luacheck.py
   runs it when a mod is added and for `hodtools check`.
     hodluac <name> <file> [<name> <file> ...]
   Prints one line per script that doesn't load: the engine's own message ("<name>:<line>: <what>"). Exit code 0: all
   load; 1: at least one doesn't; 2: usage, or a file can't be read. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lua.h"
#include "lauxlib.h"
#include "lbh.h"

static char* read_all(const char* path, size_t* len) {
  FILE* f = fopen(path, "rb");
  if (!f) return NULL;
  if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return NULL; }
  long n = ftell(f);
  if (n < 0 || fseek(f, 0, SEEK_SET) != 0) { fclose(f); return NULL; }
  char* text = (char*)malloc(n > 0 ? (size_t)n : 1);
  size_t got = text ? fread(text, 1, (size_t)n, f) : 0;
  fclose(f);
  if (!text || got != (size_t)n) { free(text); return NULL; }
  *len = (size_t)n;
  return text;
}

int main(int argc, char** argv) {
  if (argc < 3 || (argc - 1) % 2) {
    fprintf(stderr, "usage: hodluac <name> <file> [<name> <file> ...]\n");
    return 2;
  }
  int bad = 0;
  for (int i = 1; i + 1 < argc; i += 2) {
    size_t n = 0;
    char* text = read_all(argv[i + 1], &n);
    if (!text) {
      fprintf(stderr, "%s: can't read %s\n", argv[i], argv[i + 1]);
      return 2;
    }
    lua_State* L = luaL_newstate();   /* (a fresh state per script, as each mod's own; no hook: bh_charge_hook NULL) */
    if (!L) { free(text); fprintf(stderr, "out of memory\n"); return 2; }
    char name[256];
    snprintf(name, sizeof name, "=%s", argv[i]);
    if (luaL_loadbufferx(L, text, n, name, "t") != LUA_OK) {
      const char* msg = lua_tostring(L, -1);
      size_t k = strlen(argv[i]);
      if (!msg) msg = "(no message)";
      if (strncmp(msg, argv[i], k) == 0 && msg[k] == ':') printf("%s\n", msg);
      else printf("%s: %s\n", argv[i], msg);   /* (a message without the chunk, "C stack overflow": named here) */
      bad = 1;
    }
    lua_close(L);
    free(text);
  }
  fflush(stdout);
  return bad;
}
