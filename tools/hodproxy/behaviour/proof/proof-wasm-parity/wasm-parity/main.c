// proof-wasm-parity / wasm-parity: the in-game check of the Lua/WASM parity work (2026-12-03, stages 1-5) on any
// character. Every piece logs a few "wasm-parity: ..." lines to hodproxy.log; answers are neutral (the same value
// back), so play is unchanged. README.md next to this folder lists the lines to look for.
// Build: ..\build.cmd (clang --target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin ...)
#define IMP(n) __attribute__((import_module("hod"), import_name(n)))
#define EXP(n) __attribute__((export_name(n)))
IMP("on") int hod_on(const char* name, int len, int fn, int order);
IMP("net_on") int hod_net_on(const char* name, int len, int fn, int order);
IMP("answer") int hod_answer(const char* key, int len, double v);
IMP("log") void hod_log(int level, const char* p, int len);
IMP("kind") int hod_kind(int h);
IMP("players") int hod_players(int* dst, int max);
IMP("get_num") double hod_get_num(int h, const char* name, int len);
IMP("collision_boxes") int hod_collision_boxes(double* dst, int max);
IMP("cells") int hod_cells(double x0, double y0, double x1, double y1, unsigned char* dst, int max, int* rect);
IMP("cell_mask") int hod_cell_mask(double x, double y, int* rows);
IMP("ceiling_push") double hod_ceiling_push(double x, double y);
IMP("key") int hod_key(const char* name, int len);

static int slen(const char* s) {
  int n = 0;
  while (s[n]) n++;
  return n;
}
// A log line: "wasm-parity: " + parts (strings and integers)
static char g_line[200];
static int g_n;
static void l_begin(const char* s) {
  g_n = 0;
  const char* pre = "wasm-parity: ";
  for (int i = 0; pre[i]; i++) g_line[g_n++] = pre[i];
  for (int i = 0; s[i] && g_n < 190; i++) g_line[g_n++] = s[i];
}
static void l_str(const char* s) {
  for (int i = 0; s[i] && g_n < 190; i++) g_line[g_n++] = s[i];
}
static void l_int(long long v) {
  char t[24];
  int k = 0;
  int neg = v < 0;
  unsigned long long u = neg ? (unsigned long long)(-v) : (unsigned long long)v;
  do {
    t[k++] = (char)('0' + u % 10);
    u /= 10;
  } while (u && k < 22);
  if (neg && g_n < 190) g_line[g_n++] = '-';
  while (k && g_n < 190) g_line[g_n++] = t[--k];
}
static void l_end(void) { hod_log(1, g_line, g_n); }

static int n_frame, n_spawn[5], n_death, n_hit, n_hurt[5], n_attack, n_mp, n_mastery, n_input, n_body, n_net;
static double g_boxes[20 * 64];
static unsigned char g_cells[64 * 64];

static void frame(int p, double dt) {
  (void)p, (void)dt;
  n_frame++;
  if (n_frame == 1) {
    l_begin("frame handlers run");
    l_end();
  }
  // the debug view: armed by the first call, read after (the capture is the last complete frame's)
  if (n_frame == 600 || n_frame == 601 || n_frame == 1800) {
    int n = hod_collision_boxes(g_boxes, 64);
    l_begin("collision_boxes n=");
    l_int(n);
    if (n > 0) {
      l_str(" first kind=");
      l_int((long long)g_boxes[0]);
      l_str(" owner=");
      l_int((long long)g_boxes[11]);
    }
    l_end();
    int ps[4];
    if (hod_players(ps, 4) > 0) {
      double x = hod_get_num(ps[0], "x", 1), y = hod_get_num(ps[0], "y", 1);
      if (!(x == x && y == y)) x = y = 64;   // (an unreadable position: NaN would trap cells / cell_mask)
      int rect[4] = {0, 0, 0, 0};
      int c = hod_cells(x - 64, y - 64, x + 64, y + 64, g_cells, (int)sizeof g_cells, rect);
      l_begin("cells around player n=");
      l_int(c);
      l_str(" w=");
      l_int(rect[2]);
      l_str(" h=");
      l_int(rect[3]);
      int rows[16];
      l_str(" mask_below=");
      l_int(hod_cell_mask(x, y + 8, rows));
      double cp = hod_ceiling_push(x, y - 40);
      l_str(cp == cp ? " ceiling_push=num" : " ceiling_push=nil");
      l_end();
    }
  }
  if (hod_key("F9", 2) && n_frame % 30 == 0) {   // (hold F9: key works)
    l_begin("key F9 held");
    l_end();
  }
}
static void spawn(int h) {
  int k = hod_kind(h);
  if (k < 0 || k > 4) k = 0;
  if (n_spawn[k]++ < 2) {
    l_begin("spawn kind=");
    l_int(k);
    l_end();
  }
}
static void death(int h) {
  if (n_death++ < 3) {
    l_begin("death kind=");
    l_int(hod_kind(h));
    l_end();
  }
}
static void hit(int attacker, int target, double hp, int elements) {
  if (n_hit++ < 3) {
    l_begin("hit attacker_kind=");
    l_int(hod_kind(attacker));
    l_str(" target_kind=");
    l_int(hod_kind(target));
    l_str(" hp_lost=");
    l_int((long long)hp);
    l_str(" elements=");
    l_int(elements);
    l_end();
  }
}
static void hurt(int target, int source, double amount, int elements, int status, int by) {
  (void)elements, (void)status;
  int r = hod_answer("amount", 6, amount);   // (neutral)
  int tk = hod_kind(target);
  if (tk < 0 || tk > 4) tk = 0;
  if (n_hurt[tk]++ < 3) {   // (the first 3 per target kind: enemies get hurt too)
    l_begin("hurt target_kind=");
    l_int(hod_kind(target));
    l_str(" source_kind=");
    l_int(hod_kind(source));
    l_str(" by=");
    l_int(by != 0);
    l_str(" amount=");
    l_int((long long)amount);
    l_str(" answer=");
    l_int(r);
    l_end();
  }
}
static void attack(int p, int hit_h) {
  int r = hod_answer("scale", 5, 1.0);   // (neutral)
  if (n_attack++ < 3) {
    l_begin("attack player_kind=");
    l_int(hod_kind(p));
    l_str(" hit=");
    l_int(hit_h != 0);
    l_str(" answer=");
    l_int(r);
    l_end();
  }
}
static void mp_gain(int p, double amount, int source) {
  (void)p;
  int r = hod_answer("amount", 6, amount);
  if (n_mp++ < 3) {
    l_begin("mp_gain amount=");
    l_int((long long)amount);
    l_str(" source=");
    l_int(source);
    l_str(" answer=");
    l_int(r);
    l_end();
  }
}
static void mastery(int p, int kind, int index, int points) {
  (void)p;
  int r = hod_answer("points", 6, points);
  if (n_mastery++ < 3) {
    l_begin("mastery kind=");
    l_int(kind);
    l_str(" index=");
    l_int(index);
    l_str(" points=");
    l_int(points);
    l_str(" answer=");
    l_int(r);
    l_end();
  }
}
static void input(int p, int held, int pressed, int released) {
  (void)p, (void)held, (void)released;
  if (pressed && n_input++ < 3) {   // (no answer: the buttons pass through)
    l_begin("input pressed=");
    l_int(pressed);
    l_end();
  }
}
static void draw_body(int p, int frame_no, int palette) {
  (void)p, (void)palette;
  if (n_body++ < 1) {
    l_begin("draw_body frame=");
    l_int(frame_no);
    l_end();
  }
}
static void net_ping(int sender, int value) {
  if (n_net++ < 3) {
    l_begin("net ping from_kind=");
    l_int(hod_kind(sender));
    l_str(" value=");
    l_int(value);
    l_end();
  }
}

EXP("hod_init") void hod_init(void) {
  int ok = hod_on("frame", 5, (int)frame, 0) & hod_on("spawn", 5, (int)spawn, 0) & hod_on("death", 5, (int)death, 0) &
           hod_on("hit", 3, (int)hit, 0) & hod_on("hurt", 4, (int)hurt, 0) & hod_on("attack", 6, (int)attack, 0) &
           hod_on("mp_gain", 7, (int)mp_gain, 0) & hod_on("mastery", 7, (int)mastery, 0) &
           hod_on("input", 5, (int)input, 0) & hod_on("draw_body", 9, (int)draw_body, 0) &
           hod_net_on("wasm-parity-ping", 16, (int)net_ping, 0);
  l_begin("loaded, handlers registered=");
  l_int(ok);
  l_end();
  (void)slen;
}
