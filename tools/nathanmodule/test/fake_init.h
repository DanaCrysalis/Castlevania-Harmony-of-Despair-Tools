// The test's stand-in for the module's generated header (hodmod_init.h): the SDK's context and memory helpers, the
// generated functions nathan_module.cpp calls (defined by test_nathanmodule.cpp as fakes) and the indirect call macro.
#pragma once
#include <rex/ppc/context.h>
#include <rex/memory/utils.h>

#define REX_FUNC_PROLOGUE()
#define NATHAN_TEST_IMP(n) extern "C" REX_FUNC(__imp__##n);
NATHAN_TEST_IMP(sub_836D0000)
NATHAN_TEST_IMP(sub_836D00F8)
NATHAN_TEST_IMP(sub_836D11B8)
NATHAN_TEST_IMP(sub_836D1358)
NATHAN_TEST_IMP(sub_836D1378)
NATHAN_TEST_IMP(sub_836D16C8)
NATHAN_TEST_IMP(sub_836D17A8)
NATHAN_TEST_IMP(sub_836D18B8)
NATHAN_TEST_IMP(sub_836D1948)
NATHAN_TEST_IMP(sub_836D1FC8)
NATHAN_TEST_IMP(sub_836D3670)
NATHAN_TEST_IMP(sub_836D36B8)
NATHAN_TEST_IMP(sub_836D3790)
NATHAN_TEST_IMP(sub_836D4638)
NATHAN_TEST_IMP(sub_836D7C50)
NATHAN_TEST_IMP(sub_836DBEF8)
NATHAN_TEST_IMP(sub_836DC9A0)
NATHAN_TEST_IMP(sub_836DD610)
NATHAN_TEST_IMP(sub_836EC160)
NATHAN_TEST_IMP(sub_836EC170)
#define REX_CALL_INDIRECT_FUNC(x) rex::runtime::ResolveIndirectFunction((uint32_t)(x))(ctx, base)
extern "C" REX_FUNC(sub_836DC760);   // (generated functions the tackle calls directly)
extern "C" REX_FUNC(sub_836DC8B0);
