// cardicon.h: the Enchanted row's icon per character: the engine kind menu_icons (spec v0.28 A, D, F; plan §2.3; hub
// feature "menu-icons", named by the Mod Loader when the merged table has rows) and the older "card-icon" feature (its
// settings file was the compiled Nathan's last; left out with him by -DHOD_RETIRED_NATHAN: the release proxy from the
// release after 0.5.5, whose host Nathan names his icon as a menu_icons row). Ported from DanaCrysalis's CVHDmods
// core/runtime/equip_card_icon.cpp (with Dana's permission; the user chose Dana's own card drawing over Soma's icon,
// FAMILIARS_PORT Q6). Hub builds (-DHOD_FEATURE_HUB=1) only. The drawings themselves are data: frames the Mod Loader
// appends to data/opd/menu/p_ui_equip0.opd.
//
// How the game draws the icon column: five small functions (823E6958, 823EA810, 823ED418, 823F46A8, 823F47C8), one
// per equipment screen, loop over the display slots (0 X, 1 Y, 2 RB, 3 Enchanted, 4 B, 5-7 Up/Right/Down+B, 8-14
// armour) and ask 823E0410(slot, dim) for p_ui_equip0's frame. Slot 3 answers frame 14 (65 dimmed), but each loop draws
// slot 3 only while a byte of its screen object is set, and every screen sets that byte to "the current character is
// Soma" when it opens (so it is never changed for good). For a listed character: the byte is set only while the column
// draws, and slot 3 answers that character's frames. Everyone else: native.
//
// The Enchanted row's name: two of those screens' draw functions (823E5950, whose column is 823E6958; 823ECAE0, whose
// column is 823ED418) also show the screen's slot-3 name text only while that byte is set (823E5950: widget +116, the
// name 823E60C8 writes for slot 13; 823ECAE0: widget +112, the name 823ED0A0 writes for slot 13). With the byte set
// only around the column, a listed character's card icon drew but its name stayed blank there (seen in the game on
// the Defensive Gear page's right-hand column; the third screen's draw, 823F36F8, shows every name widget). Both
// draws now take the same hook: the byte is set while the whole draw runs (its column's own hook nests inside it).
//
// The table (read once at boot; a character listed by both sources takes the kind's row, with a warning):
//   menu-icons: <HOD_FEATURE_DATA>\kinds\menu_icons.txt (kinds.py): "kinds 1", then
//               "icon enchanted <character> <frame> <dim_frame> <mod id>" (characters 2, 12-15; 1 Soma refused)
//   card-icon:  <HOD_FEATURE_DATA>\card-icon\card-icon.txt (the glyphs.h format, decimal), read when card-icon is named
//               (or menu-icons is not, as before):
//     card_frame        the card icon's frame in p_ui_equip0.opd (Dana: 180)           required, 1..65535 whole
//     card_dim_frame    its dimmed frame (Dana: 181)                                   required, 1..65535 whole
//     character_1 .. character_5   the characters whose Enchanted row shows it: 2 Alucard (Familiars), 12 Nathan (his
//                       character_id), 13-15 another seat's card character; 0 none (1, Soma: ignored); any subset of
//                       the five keys (older Mod Loaders write only the first two)              0..31 whole, default 0
// Every frame is checked against the frame count of the p_ui_equip0.opd the game will open; a bad kind file or a frame
// outside it turns that source off (one log line).
#pragma once

#include <atomic>

#include "hubcore.h"
#include "gamecore.h"   // (the settings reader, the guest helpers: audit A1)

namespace cardicon {

using hubcore::rd8;
using hubcore::wr8;

constexpr uint32_t kFnGame = 0x82223348, kCharacterOffset = 0xFC1, kEnchantedSlot = 3;
constexpr int kChars = 5;   // (Alucard + the four character seats)
const char* const kKeys[] = {"card_frame", "card_dim_frame", "character_1", "character_2", "character_3",
                             "character_4", "character_5"};
struct Icon { uint32_t character, frame, dim; };
static gc::Settings g_set;
static SRWLOCK g_set_lock = SRWLOCK_INIT;
static uint32_t g_frame, g_dim, g_char[kChars];   // (card-icon.txt's values)
static Icon g_icons[kChars];   // (the merged table: immutable once g_ok is set)
static int g_nicons;
static std::atomic<bool> g_ok;   // (set last, after the values)

static uint32_t menu_frames() {   // the frame count of the menu sprite the game will open (0: not found)
  std::wstring host;
  bool have = false;
#ifdef HOD_FEATURE_REDIRECTS
  have = redirects::game_file("data/opd/menu/p_ui_equip0.opd", host);
#endif
  return have ? gc::opd_frames(host) : 0;
}
static bool icon_character(uint32_t c) { return c == 2 || (c >= 12 && c <= 15); }

// menu_icons.txt -> rows (false with the reason; nothing added)
static bool parse_icons(const std::string& text, Icon* out, int* n, std::string& mods, char* why, size_t whyn) {
  *n = 0;
  size_t pos = 0;
  int line_no = 0;
  while (pos < text.size()) {
    size_t e = text.find('\n', pos);
    std::string ln = text.substr(pos, (e == std::string::npos ? text.size() : e) - pos);
    pos = e == std::string::npos ? text.size() : e + 1;
    line_no++;
    if (!ln.empty() && ln.back() == '\r') ln.pop_back();
    auto fail = [&](const char* w) { return snprintf(why, whyn, "line %d: %s", line_no, w), *n = 0, false; };
    if (line_no == 1) {
      if (ln != "kinds 1") return fail("the file does not start with \"kinds 1\"");
      continue;
    }
    if (ln.find_first_not_of(' ') == std::string::npos) continue;
    char a[16], slot[32], mod[80];
    unsigned c = 0, f = 0, d = 0;
    int used = 0;
    if (sscanf(ln.c_str(), "%15s %31s %u %u %u %79s %n", a, slot, &c, &f, &d, mod, &used) != 6 || strcmp(a, "icon") ||
        (size_t)used != ln.size())
      return fail("not \"icon <slot> <character> <frame> <dim_frame> <mod>\"");
    if (strcmp(slot, "enchanted")) return fail("an unknown slot (v1: enchanted)");
    if (!icon_character(c)) return fail("a character outside 2, 12-15");
    if (!f || !d || f > 65535 || d > 65535) return fail("a frame outside 1-65535");
    bool dup = false;
    for (int i = 0; i < *n; i++)
      if (out[i].character == c) {
        if (out[i].frame != f || out[i].dim != d) return fail("two different rows for one character");
        dup = true;
      }
    if (dup) continue;
    out[(*n)++] = Icon{c, f, d};
    if (mods.find(mod) == std::string::npos) mods += (mods.empty() ? "" : ", ") + std::string(mod);
  }
  if (!*n) return snprintf(why, whyn, "the file has no icon rows"), false;
  return true;
}

static void read_menu_icons(uint32_t frames) {
  std::string text, mods;
  char why[200];
  Icon rows[kChars];
  int n = 0;
  int r = hub::kind_text("menu_icons.txt", text);
  if (r == 0) return logf("kinds: menu_icons off (no menu_icons.txt)");
  if (r < 0) return logf("kinds: menu_icons off (menu_icons.txt can't be read or is over 1 MB)");
  if (!parse_icons(text, rows, &n, mods, why, sizeof why)) return logf("kinds: menu_icons off (menu_icons.txt %s)", why);
  for (int i = 0; i < n; i++)
    if (!frames || rows[i].frame >= frames || rows[i].dim >= frames)
      return logf("kinds: menu_icons off (frames %u/%u are not in data/opd/menu/p_ui_equip0.opd (%u frames))",
                  (unsigned)rows[i].frame, (unsigned)rows[i].dim, (unsigned)frames);
  for (int i = 0; i < n; i++) g_icons[g_nicons++] = rows[i];
  if (mods.size() > 200) mods = mods.substr(0, 197) + "...";
  logf("kinds: menu_icons on (%d icons from %s)", n, mods.c_str());
}

#ifndef HOD_RETIRED_NATHAN
static void read_card_icon(uint32_t frames) {
  const char* id = "card-icon";
  const gc::Settings& s = g_set;
  if (!(gc::read_settings(id, kKeys, 2 + kChars, g_set) && gc::need(id, s, kKeys, 0, 1, 65535, true) &&
        gc::need(id, s, kKeys, 1, 1, 65535, true)))
    return;
  g_frame = (uint32_t)s.v[0];
  g_dim = (uint32_t)s.v[1];
  bool any = false;
  for (int i = 0; i < kChars; i++) {
    uint32_t& c = g_char[i] = (uint32_t)gc::opt(id, s, kKeys, 2 + i, 0, 31, 0, true);
    if (c == 1) logf("card-icon: character 1 is Soma, whose Enchanted row is his own: ignored"), c = 0;
    any = any || c;
  }
  if (!any) return logf("card-icon: no card character (character_1 .. character_5 all 0): the feature does nothing");
  // (the frames must be in the menu sprite the game will open: the Mod Loader's appended ones)
  if (!frames || g_frame >= frames || g_dim >= frames)
    return logf("card-icon: frames %u/%u are not in data/opd/menu/p_ui_equip0.opd (%u frames): the feature does nothing",
                (unsigned)g_frame, (unsigned)g_dim, (unsigned)frames);
  logf("card-icon: frames %u/%u for characters %u, %u, %u, %u, %u", (unsigned)g_frame, (unsigned)g_dim,
       (unsigned)g_char[0], (unsigned)g_char[1], (unsigned)g_char[2], (unsigned)g_char[3], (unsigned)g_char[4]);
  g_set.ok = true;
  for (int i = 0; i < kChars; i++) {
    if (!g_char[i]) continue;
    bool have = false;
    for (int k = 0; k < g_nicons; k++)
      if (g_icons[k].character == g_char[i]) {
        have = true;
        if (g_icons[k].frame != g_frame || g_icons[k].dim != g_dim)
          logf("kinds: warning: menu_icons: character %u is in menu_icons.txt and card-icon.txt: the kind's frames %u/%u "
               "are used", (unsigned)g_char[i], (unsigned)g_icons[k].frame, (unsigned)g_icons[k].dim);
      }
    if (!have && g_nicons < kChars) g_icons[g_nicons++] = Icon{g_char[i], g_frame, g_dim};
  }
}
#endif  // HOD_RETIRED_NATHAN

static bool ready() {
  AcquireSRWLockExclusive(&g_set_lock);
  if (!g_set.loaded) {
    g_set.loaded = true;
    g_nicons = 0;
    bool menu = hub::named("menu-icons");
    uint32_t frames = menu_frames();
    if (menu) read_menu_icons(frames);
#ifndef HOD_RETIRED_NATHAN
    if (!menu || hub::named("card-icon")) read_card_icon(frames);
#endif
    g_ok = g_nicons > 0;
  }
  bool ok = g_ok.load();
  ReleaseSRWLockExclusive(&g_set_lock);
  return ok;
}
// hub Spec::when of all six hooks (of both features): the table read at boot; nothing to show: no hook at all
static bool boot_settings() { return ready(); }

// the current character's (the game context's byte +0xFC1) row, or null
static const Icon* card_character(void* ctx, uint8_t* b) {
  if (!g_ok.load(std::memory_order_acquire)) return nullptr;
  uint64_t a[1] = {0}, game = 0;
  if (!hub::call(ctx, b, kFnGame, a, 1, &game) || !(uint32_t)game) return nullptr;
  uint8_t id = rd8(b, (uint32_t)game + kCharacterOffset);
  if (!id) return nullptr;
  for (int i = 0; i < g_nicons; i++)
    if (id == g_icons[i].character) return &g_icons[i];
  return nullptr;
}

// 823E0410 (display slot r3, dim r4) -> p_ui_equip0's frame in r3: slot 3 of a listed character answers its frames
static void slot_frame(const hub::Next& next, void* ctx, uint8_t* b) {
  const Icon* ic = (uint32_t)reg(ctx, 3) == kEnchantedSlot ? card_character(ctx, b) : nullptr;
  if (ic) {
    reg(ctx, 3) = (uint32_t)reg(ctx, 4) ? ic->dim : ic->frame;
    return;   // (the game's function does not run: its answer is the character's frame)
  }
  next(ctx, b);
}
// an icon column (screen r3): its "Soma" byte set only while it draws, for a listed character
static void column(const hub::Next& next, void* ctx, uint8_t* b, uint32_t flag) {
  uint32_t screen = (uint32_t)reg(ctx, 3);
  if (!screen || !card_character(ctx, b)) return next(ctx, b);
  uint8_t old = rd8(b, screen + flag);
  wr8(b, screen + flag, 1);
  next(ctx, b);
  wr8(b, screen + flag, old);
}
static void column_216(const hub::Next& next, void* ctx, uint8_t* b) { column(next, ctx, b, 216); }
static void column_456(const hub::Next& next, void* ctx, uint8_t* b) { column(next, ctx, b, 456); }
static void column_224(const hub::Next& next, void* ctx, uint8_t* b) { column(next, ctx, b, 224); }
// a screen's draw (screen r3) that shows the Enchanted name only while the byte is set: the same scope as a column
static void name_216(const hub::Next& next, void* ctx, uint8_t* b) { column(next, ctx, b, 216); }

}  // namespace cardicon
