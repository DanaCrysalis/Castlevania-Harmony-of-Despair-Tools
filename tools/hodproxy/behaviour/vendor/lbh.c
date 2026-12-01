/*
** lbh.c: the HoD behaviour engine's hooks inside the Lua VM (see lbh.h). Not part of Lua.
*/
#define LUA_CORE

#include "lprefix.h"

#include "lua.h"

#include "lstate.h"
#include "lbh.h"

void (*bh_charge_hook) (lua_State *L, size_t units) = NULL;

LUA_API int bh_hookcount (lua_State *L) {
  return L->hookcount;
}
