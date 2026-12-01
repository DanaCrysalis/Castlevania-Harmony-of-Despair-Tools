// The test's stand-in for a module's generated header (harmonyrecomp_init.h): the SDK's context and memory helpers,
// the indirect call macro through rex::runtime::ResolveIndirectFunction (test_cotmmodule.cpp's fakes) and the log
// macros counted instead of written.
#pragma once
#include <rex/ppc/context.h>
#include <rex/memory/utils.h>

inline int g_test_logs = 0;
#undef REXLOG_INFO
#undef REXLOG_WARN
#define REXLOG_INFO(...) (++g_test_logs)
#define REXLOG_WARN(...) (++g_test_logs)
#define REX_FUNC_PROLOGUE()
#define REX_CALL_INDIRECT_FUNC(x) rex::runtime::ResolveIndirectFunction((uint32_t)(x))(ctx, base)
