/* The offline smoke's Lua host: the behaviour engine's own patched Lua 5.4 (tools/hodproxy/behaviour/lua), with the
   libraries the engine opens (base, string, table, math, utf8; no io, os, package, debug, coroutine: spec v0.2 §7),
   plus read_file(path) -> string or nil and load_file(path, name, env) -> function, the calls the mock needs to read
   the mod's files. Runs argv[1] with the
   rest as `arg`. Exit code: 0 when the script returns without error. Built by run.cmd into %TEMP%. */
#include <stdio.h>
#include <stdlib.h>
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"

static int read_file(lua_State* L) {
  const char* path = luaL_checkstring(L, 1);
  FILE* f = fopen(path, "rb");
  if (!f) { lua_pushnil(L); return 1; }
  luaL_Buffer b;
  luaL_buffinit(L, &b);
  char chunk[4096];
  size_t n;
  while ((n = fread(chunk, 1, sizeof chunk, f)) > 0) luaL_addlstring(&b, chunk, n);
  fclose(f);
  luaL_pushresult(&b);
  return 1;
}

/* load_file(path, chunkname, env) -> function or nil, message: a text chunk read straight from the file, as the engine
   loads a script from its buffer (a script past the engine Lua's 64 KB string cap can't go through read_file) */
static int load_file(lua_State* L) {
  const char* path = luaL_checkstring(L, 1);
  const char* name = luaL_optstring(L, 2, path);
  FILE* f = fopen(path, "rb");
  if (!f) { lua_pushnil(L); lua_pushstring(L, "cannot open"); return 2; }
  fseek(f, 0, SEEK_END);
  long n = ftell(f);
  fseek(f, 0, SEEK_SET);
  char* text = (char*)malloc(n > 0 ? (size_t)n : 1);
  size_t got = text ? fread(text, 1, (size_t)n, f) : 0;
  fclose(f);
  if (!text || got != (size_t)n) { free(text); lua_pushnil(L); lua_pushstring(L, "cannot read"); return 2; }
  int rc = luaL_loadbufferx(L, text, (size_t)n, name, "t");
  free(text);
  if (rc != LUA_OK) { lua_pushnil(L); lua_insert(L, -2); return 2; }
  if (!lua_isnoneornil(L, 3)) {
    lua_pushvalue(L, 3);
    lua_setupvalue(L, -2, 1);   /* _ENV */
  }
  return 1;
}

int main(int argc, char** argv) {
  if (argc < 2) { fprintf(stderr, "usage: host <script.lua> [args]\n"); return 2; }
  lua_State* L = luaL_newstate();
  if (!L) return 3;
  static const luaL_Reg libs[] = {{LUA_GNAME, luaopen_base}, {LUA_STRLIBNAME, luaopen_string},
                                  {LUA_TABLIBNAME, luaopen_table}, {LUA_MATHLIBNAME, luaopen_math},
                                  {LUA_UTF8LIBNAME, luaopen_utf8}, {NULL, NULL}};
  for (const luaL_Reg* l = libs; l->func; l++) { luaL_requiref(L, l->name, l->func, 1); lua_pop(L, 1); }
  lua_register(L, "read_file", read_file);
  lua_register(L, "load_file", load_file);
  lua_newtable(L);
  for (int i = 2; i < argc; i++) { lua_pushstring(L, argv[i]); lua_rawseti(L, -2, i - 1); }
  lua_setglobal(L, "arg");
  int rc = luaL_dofile(L, argv[1]);
  if (rc != LUA_OK) { fprintf(stderr, "%s\n", lua_tostring(L, -1)); lua_close(L); return 1; }
  lua_close(L);
  return 0;
}
