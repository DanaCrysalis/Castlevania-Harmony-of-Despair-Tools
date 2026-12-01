# Netplay: Wrexxial's HarmonyRecomp v0.6.0 vs Dojutsu's HoD build

Research only (2026-11-29). Nothing was built, launched or changed. Wrexxial v0.6.0 is the only supported runtime;
Dojutsu's build was looked at for comparison only.

## Summary

- **Neither build changes how the game itself plays online.** Both keep HoD's own co-op code and its UDP traffic
  untouched (logical port 1000, sent straight between the PCs). Both only replace the Xbox Live services around it:
  sign-in, XNet addresses, QoS, sessions and matchmaking. Any difference in lag, desyncs or drops comes from the
  **network path and the joining flow**, not from the gameplay sync.
- **Wrexxial is stronger on reachability.** It does UDP hole punching and **falls back to a relay server**, so CGNAT
  and strict routers still connect. Dojutsu has **no relay**: a failed punch means no game.
- **Dojutsu is stronger on ease of use and on direct paths:**
  - **Joining.** Online is always on. The start screen has a name box, Play, and an invite-code box. A code joins
    through the game's own "invite accepted" path, with no menu and no restart.
  - **Lobbies.** An HTTPS directory feeds public lobbies into the game's own search, and Quick Search works.
  - **Punching.** It punches every 100 ms from the real game sockets, within a 20 s join-attempt window (checks at 5,
    15 and 30 s), so more routers likely end up on a direct link.
  - **Platforms.** It runs on Windows, Linux, Mac, Android and iOS, with cross-play between them.
- **Why Wrexxial players can feel it's worse:**
  1. **Relay lag.** Wrexxial punches for only 6 s, then relays for the rest of the session with no retry. The only
     relay is the community server `87.106.10.23`, one Python process, which adds a detour through that host to every
     relayed packet. (A punch from the other side, or a new join, can still give a direct link.)
  2. **Mid-game drops.** If the server forgets a client (45 s of silence, or a server restart), it hands out a new
     virtual address. That is the likely cause of the drop in issue #28 (open).
  3. **Setup effort.** Online has to be switched on in F6 and the game restarted. The room code is only shown and
     entered in F6.
- **No public "Dojutsu is better" posts were found** (GitHub, web, X). The points above come from the code and docs.
- **Without touching the exe or runtime, we can:**
  - **(a) Mod Loader "Online setup":** writes the `netplay_*` settings, adds the firewall rule, and shows direct vs
    relay. Easy.
  - **(b) Regional servers:** the server is one standard-library Python file; the Mod Loader could offer them.
    Easy to medium.
  - **(c) Upstream issues to Wrexxial** for the real fixes: longer and retried punching, stable virtual addresses,
    join by code at launch or through the game's invite path, no restart. Each is small to medium for Wrexxial.
  - **Proxy:** possible but not worth it; see Verdict.

## 1. The player's side

| | Wrexxial v0.6.0 | Dojutsu (v2026.10.18, local snapshot `bf77325d`, 2026-10-27) |
| --- | --- | --- |
| Turn online on | F6 > Online: switch on, enter a name, **Save, restart** (`netplay_enabled`, `netplay_name`) | Always on; name box on the start screen |
| Host | Create a team in the game's menu; the room code appears in **F6 > Online** | Create a team in the game's menu; the invite code is shown in the `Online-Harmony.ps1` companion window (from `online-status-<pid>.json`); an in-game display was not confirmed |
| Join | Room code entered in F6 > Online, or the game's own search lists public rooms | Invite code typed on the **start screen**; also the game's Search / Quick Search with directory lobbies |
| Without internet server | LAN broadcast / Radmin / ZeroTier; Tailscale needs `netplay_peers` | LAN broadcast; `--direct_connect_address=<IPv4>` for Tailscale (launch option) |
| Server | `87.106.10.23` UDP 47660 (community, Python), self-hostable (`server/hrnp_server.py`) | `hod.dojutsu.net`: HTTPS directory + UDP 30740 rendezvous (`tools/master_server/server.py`) |
| NAT traversal | Hole punching 6 s, then **relay** through the server | Hole punching from the game's own sockets, 20 s join window; **no relay** ("Restrictive NAT/firewall configurations may still fail", `docs/MASTER_SERVER.md`) |
| Ports / firewall | UDP 47658 (lobby), 49000 (game); allow `harmonyrecomp.exe` on private **and** public networks | UDP 30741 (discovery/join), 30742 (game); no port forwarding with the directory |
| Players | Up to 6 (the game's limit) | Up to 6 (the game's limit; launcher accepts more members in its JSON, the game caps it) |
| Platforms | Windows; Linux via Proton (online works there since v0.6.0) | Windows, Linux/SteamOS, Mac, Android, iOS, cross-play |
| Ping display | Per player in F6 > Online and the F2 overlay, with direct/relay | Not seen in the docs |
| Version mismatch | Lobbies of other game versions (TU or not) or incompatible releases are hidden, with a message why | Only base 1.4 + TU2 is accepted at import; the directory filters by `build_id` |
| DLC mismatch | Allowed; the game names what's missing (v0.6.0 compares by package number) | Not documented |
| Mods | No mod check (HoD's netcode doesn't need the same mods) | No mods |

Reported problems (GitHub, read by a helper agent):

- **Wrexxial issue #28 (open):** mid-chapter, one player's virtual address changed (10.66.11.84 to .90), and both
  players dropped about 5 s later. The workaround was to switch to Radmin or ZeroTier.
- **Wrexxial issue #30 (open):** two copies on one PC fail, because UDP 49000 is already bound. This matters only for
  testing.
- **Fixed in v0.3.5:** a crash on the results screen after an online stage.
- **No lag or desync reports** were found for either build.
- **Dojutsu's own docs** describe their online paths as candidates that still need paired tests. One example is
  `DIRECT_CONNECT.md`, which says the existing 500 ms join timeout "may be too short" on internet paths.

Sources: Wrexxial README and `server/README.md`; release notes v0.3.5, v0.4.0, v0.5.0, v0.6.0;
https://github.com/Wrexxial/HarmonyRecomp/issues/28 and /issues/30; Dojutsu `README.md`,
`docs/DIRECT_CONNECT.md`, `docs/MASTER_SERVER.md`, `.github/release-notes/v2026.10.18.md`.

## 2. The code side

### Common ground

Both are static recompilations on the ReXGlue SDK. In both, HoD opens its VDP socket on logical port 1000 and runs
its own co-op protocol over it, mapped to a native UDP port on the PC: 49000 in Wrexxial, 30742 in Dojutsu.

Neither build buffers, predicts or rolls back game input or state. Each passes the game's datagrams through as they
are. So the tick, the sync model and how the game handles lag are the original game's in both builds. The
differences are only:

- whether the packets go directly between the PCs or through a relay;
- how long it takes to get a direct link;
- whether the transport stays stable for the whole session.

### Wrexxial (`recomps/wrexxial/HarmonyRecomp`, tag v0.6.0, `src/netplay/`, about 3,900 lines plus a 421-line server)

- **Live services in the host code.**
  - `hooks.cpp` replaces the XNet, QoS and XLiveBase calls. For example, `XUserMuteListQuery` is answered, because
    without an answer the joining player is dropped.
  - `sessions.cpp` keeps sessions locally and handles host migration (`XSessionMigrateHost`).
  - `lobby.cpp` runs a UDP lobby on port 47658. It answers searches by broadcast plus `netplay_peers`, and QoS with 3
    tries.
  - Each player's XNADDR is derived from their IPv4 address, so no server is needed on a LAN.
- **Game socket (`gamesock.cpp`).**
  - It rewrites the SDK's broken `WSARecvFrom`, `WSASendTo` and `WSAGetOverlappedResult`.
  - A pump thread completes the overlapped receives, using `select` with a 2 ms timeout. `WSAGetOverlappedResult`
    spins in 1 ms sleeps, with `timeBeginPeriod(1)` set in `game_fixes.cpp`. The latency this adds is in the low
    milliseconds.
- **Online without a VPN (`online.cpp`, `server/hrnp_server.py`).**
  - The server gives each player a virtual address in 10.66.0.0/16 and a 6-letter room code, and introduces the
    peers to each other.
  - Peers punch every 200 ms for **6 s** (`kPunchTime`). If no answer comes, the client logs "using the relay", and
    every game packet is wrapped in `RELAY` to the server. Punching restarts only when the server re-introduces the
    peer (a new join), or when a punch from the other side gets through. There is no timed re-punch during a
    session.
  - A peer times out after 20 s.
  - The client sends `HELLO` to the server every 10 s. The server forgets a client after 45 s of silence. A
    forgotten client, or one whose server restarted, gets a **new** virtual address on its next `HELLO`.
  - On the new `WELCOME` the client just overwrites its address (`online.cpp:349`), while the game's sessions still
    hold the old XNADDR. That is the **likely** cause of issue #28; it was not confirmed in a game test.
- **One relay for everyone.** The relay is a single-threaded Python process at one location. Each relayed player
  gets the route through that host on every packet, in both directions.

### Dojutsu (`external/Harmony-of-Despair`)

- **Where the code is.** The networking is in Dojutsu's ReXGlue fork, not in the game repo. That fork is pinned
  privately in `thirdparty/rexglue-sdk.lock.json`; the README says it is on the public `rexglue-sdk/*` branches, which
  were not fetched. The public overlay `thirdparty/patches/rexglue-harmony-online-directory.patch` (19,695 lines,
  about 40% of it tests) was read by searching it.
- **Sessions inside the SDK's XAM layer.**
  - `session.cpp` and `xgi_app.cpp` do discovery and join on UDP 30741.
  - `session_directory.cpp` is a WinHTTP client for the HTTPS directory. The host registers its lobby with a
    heartbeat every 15 s; the lobby expires after 120 s in production.
  - Search results from the directory are probed by unicast and merged into the game's own search list.
- **Invite codes.**
  - `accepted_invite.cpp` stores an "invite accepted" record (`kXnLiveInviteAccepted = 0x02000002`). The game then
    joins through its **native invite path**, without the player searching.
  - `session_directory.cpp` resolves the code to a session and creates a join attempt.
- **NAT traversal (`nat_probe.cpp`, `gameplay_traversal.cpp`, `xsocket.cpp`).**
  - The directory issues a short-lived join attempt (20 s), with separate capabilities for host and client.
  - Both sides register with the UDP 30740 rendezvous, which sees their public endpoints. They then punch **from the
    real discovery and gameplay sockets** every 100 ms, with checks at 5, 15 and 30 s.
  - Inbound gameplay sources are normalized to logical addresses, so a NAT port change does not reach the game.
  - **No relay** (no "relay" anywhere in the overlay; `MASTER_SERVER.md` says "No relay is implemented").
- **Other.**
  - Sockets are non-blocking. A receive loop consumes punch packets, with 1 ms waits.
  - There is an experimental encrypted "protected LAN" mode with invitation files (`PROTECTED_LAN.md`).

### Side by side

| | Wrexxial | Dojutsu |
| --- | --- | --- |
| Live emulation | Host code `src/netplay/` (hooks the SDK imports) | Inside its own ReXGlue fork (XAM / XGI / XSocket) |
| Game transport | Plain UDP 49000, direct or via relay | Plain UDP 30742, direct only |
| Lobby / matchmaking | LAN broadcast + UDP server rooms | LAN broadcast + HTTPS directory merged into the game's search |
| Join by code | Yes, in F6 (room code) | Yes, on the start screen, through the game's invite path |
| Punching | 6 s, 200 ms, then relay (no timed re-punch) | 100 ms, 20 s join window, from the game sockets; "retry Search after a bounded miss" (`MASTER_SERVER.md`) |
| Address stability | Server-assigned virtual address; it changes if the server forgets the client (#28) | Logical addresses bound to the session and member; NAT source changes are normalized |
| Fallback | Relay (works behind CGNAT) | None (CGNAT on both sides can't connect) |
| Prediction / rollback | None (game's own) | None (game's own) |

## 3. Verdict

**What Dojutsu does better, and why players would notice:**

1. **Joining is one step.** You type a code on the start screen and you're in, with no settings menu and no restart.
   This is the most visible difference.
2. **More sessions end up direct.** Punching is longer, comes from the real sockets, and is coordinated by the
   rendezvous. A direct link has no extra hop. A Wrexxial player who falls to the relay after 6 s keeps the detour
   through the community server for the whole session. For players far from that server (e.g. Asia or the Americas),
   that adds a lot of ping.
3. **Address stability.** Its addresses are bound to the session, so there is no #28-style drop when a server
   forgets a client.
4. **Cross-platform play,** including handhelds and phones.

**Where Wrexxial is better:** it has a relay, so it connects in cases Dojutsu cannot. It also shows ping and
direct/relay status per player, and explains version and DLC mismatches. The weak point is that the relay is used too
early and for too long.

**What could reach Wrexxial users without changing the exe or runtime on disk:**

| Idea | What it does | How hard |
| --- | --- | --- |
| **Mod Loader "Online setup" panel** | Writes `netplay_enabled`, `netplay_name`, `netplay_server` and `netplay_public_rooms` into `harmonyrecomp.toml`. Adds a Windows Firewall rule for `harmonyrecomp.exe` on private and public profiles (admin prompt, after the user agrees). Explains that a restart is needed. Reads the game's `[netplay]` log lines to show "direct" or "relay" and the ping per player after a session. | Easy (Python, existing toml/log handling) |
| **Regional relay servers + picker** | Community-run copies of `hrnp_server.py` (standard-library Python, one UDP port) in other regions. The Mod Loader pings each one and writes the nearest to `netplay_server`. Everyone in a game must use the same server, so the picker should make that clear. | Easy to medium (someone has to run servers) |
| **"Join by code" from the Mod Loader** | Not possible today: v0.6.0 has no setting or command line for a room code to join at start. Needs (c). | — |
| **Upstream issues to Wrexxial** (runtime changes, so Wrexxial's call) | 1) Punch longer (about 20 s, 100 ms) and keep re-punching every 30-60 s while relayed, switching to direct when it works. 2) Keep the virtual address across server forget/restart: send the old address in `HELLO`, and have the server re-grant it if free (fixes #28). 3) Accept a room code at launch (`--join CODE` or a toml key) and raise the game's invite-accepted notification, as Dojutsu does, so a code joins without searching. 4) Enable online without a restart. 5) Optionally, UPnP/NAT-PMP for the game port. | Small to medium each for Wrexxial; (2) and (1) matter most |
| **Proxy (`dxgi.dll`) feature** | In theory it could hook the netplay functions in memory and change the punch timing or the HELLO handling. That would mean rewriting a part of Wrexxial's runtime from outside, with no symbols and for each release. Not worth it, because (c) gives the same result cleanly. A cheap proxy option would be an overlay of the existing ping/relay status. That status is already in F2, so it's low value. | Hard and fragile; not recommended |
| **`.hodmod`** | No effect: the networking lives in the runtime, not in game data. | — |

**Recommended order:** first, file the two main upstream issues (re-punch/longer punch, and a stable virtual
address), referencing #28. Second, add the Mod Loader Online setup panel. Third, offer a server picker if anyone
volunteers to run regional servers.

## Not verified

- No in-game test of either build's online play (no launches in this research).
- Dojutsu's full SDK branches were not read, only the public overlay patch.
- Dojutsu's local snapshot is from 2026-10-27, so its upstream may have changed since.
- The location of `87.106.10.23` was not checked. The size of the relay detour depends on where the players are
  relative to it.
- No player reports were found that measure lag on either build.
