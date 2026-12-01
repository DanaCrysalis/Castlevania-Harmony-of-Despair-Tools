# Steam tunnel for online co-op: spec

Status (2026-11-29): v1 built in the Mod Loader (Online button; `tools/modloader/steamtunnel.py`, `steamapi.py`),
App ID 480; real Steam smoke test passed (lobby create, data, leave); not yet run with the game. The user chose this route. Background and the code facts it rests on:
`docs/research/NETPLAY_WREXXIAL_VS_DOJUTSU.md`.

## 1. Goal

Wrexxial v0.6.0 players join each other by **room code** (and later by Steam friends list). Nobody shares or sees an
IP address. The game, its runtime, the proxy and the exe are not changed. Everything runs in the Mod Loader.

The traffic goes through **Valve's Steam Datagram Relay (SDR)** with ICE turned off (relay only). That is what hides
the IPs. The user accepted Valve's relays for this.

## 2. How it works

v0.6.0 already has a serverless LAN/VPN mode (`netplay_server = ""`). The Mod Loader turns it into a "LAN" over
Steam:

- **Stand-in addresses.** Every player in a Steam lobby gets one: `127.66.0.N`, N = 1..6, handed out by the lobby
  owner. All of 127.0.0.0/8 is loopback on Windows.
- **Settings.** Before launch, the Mod Loader writes into `harmonyrecomp.toml`:
  - `netplay_enabled = true`
  - `netplay_server = ""`
  - `netplay_ip = "127.66.0.<own N>"` (pinned, so `NoteRemoteHost` never switches it; `src/netplay/netplay.cpp:118`, `:280`)
  - `netplay_peers` = every other player's stand-in address.
- **Bridge sockets.** A bridge (Python, in the Mod Loader) binds UDP `127.66.0.<N>:47658` (lobby) and
  `127.66.0.<N>:49000` (game) for **every other** player N.
- **Outgoing.** When the local game sends to `127.66.0.N:<port>`, the packet lands on the bridge socket for N. The
  bridge sends it over Steam to player N, tagged with the port.
- **Incoming.** A packet from player M with port P is sent by the bridge to the local game at `127.0.0.1:P`, from its
  socket `127.66.0.M:P`. The game then sees the source `127.66.0.M:P`, which is M's stand-in address. That is what
  the game's search result (`sessions.cpp:215`, `FillXnAddr(f.from.ip)`) and XNet need.

**Tested here (2026-11-29, Python):**
- A socket bound to `127.66.0.2:P` and a game socket bound to `0.0.0.0:P` coexist, in either bind order.
- The game sending to `127.66.0.2:P` reaches the bridge socket, which sees the source `127.0.0.1:P`.
- The bridge sending to `127.0.0.1:P` reaches the game, which sees the source `127.66.0.2:P`.
- The game's own sockets do not set exclusive use, so this matches (`gamesock.cpp:724`; `udp.cpp:219`;
  SO_REUSEADDR only when the game asks).

**Not tested yet:**
- the game process itself with the bridge;
- XNet/QoS over the bridge;
- 3+ players. Players also talk to each other, not only to the host, so the bridge carries every pair.

## 3. Steam parts

- **Library.** `steam_api64.dll` from the official Steamworks SDK (Valve). Already downloaded (SDK 1.65, `steamworks_sdk_165.zip` in the repo root, gitignored),
  and don't commit it unless the SDK license allows it. Call its flat C API through `ctypes`. Callbacks go through
  `SteamAPI_ManualDispatch_*`. No native code of ours (only the proxy is native code in this project).
- **App ID: 480 (Spacewar), decided and in use** (the build and the 2026-11-29 Steam smoke test use it). The
  options were:
  - **480 (Spacewar):** Valve's test app, used by many fan mods. Gray area under Valve's terms, and players show as
    "Playing Spacewar".
  - **Own ID:** a Steamworks partner fee and Valve's approval.
  - Make it one setting (`steam_appid`), written to `steam_appid.txt` next to the bridge.
- **Lobby.**
  - `ISteamMatchmaking::CreateLobby(k_ELobbyTypeInvisible, 6)`. Invisible lobbies are not listed, but anyone with the
    lobby ID can join.
  - **Room code** = the lobby's 64-bit SteamID in Crockford base32 (about 13 characters, shown in groups). The code
    is a lobby ID, not an address.
  - The owner hands out the stand-in addresses as **lobby data** `vip:<steamid> = N` (`SetLobbyData`, owner only).
    Not member data: `SetLobbyMemberData` only sets the caller's own entry.
  - **Only the owner allocates; members only read.** A joiner waits until its `vip:<own steamid>` appears before it
    writes the toml and launches. A new owner after migration keeps the existing entries and allocates only for new
    members.
- **Transport.**
  - `ISteamNetworkingMessages`: `SendMessageToUser` with `k_nSteamNetworkingSend_UnreliableNoNagle | AutoRestartBrokenSession`
    (it was UnreliableNoDelay until 2026-11-29; that flag drops a packet Steam can't send at once:
    `ONLINE_SYNC_AND_DESYNC.md` R9). Port 0 in the packet header is the bridges' own control channel
    (heartbeat, desync fingerprints), never passed to the game.
    on one channel, and `ReceiveMessagesOnChannel`.
  - Accept `SteamNetworkingMessagesSessionRequest_t` only from current lobby members.
  - Set `k_ESteamNetworkingConfig_P2P_Transport_ICE_Enable = 0` globally **before** any session, so SDR is used only
    and peers never learn each other's IP.
- **Packet format:** 1 byte version, 2 bytes port (47658 or 49000), then the game's datagram unchanged.
  - **Sizes and delivery.** Lobby packets (port 47658) go up to 1400 bytes (`lobby.cpp:25`, `kMaxDatagram`): search
    answers carry the DLC list and session ad. Send them with `k_nSteamNetworkingSend_Reliable`, which also fragments
    them. They are request/answer packets, so the delay doesn't matter. Game packets (49000) go unreliable and
    no-Nagle. If one is larger than an unreliable message allows (about 1100-1200 bytes), send it reliable and log it,
    and count the 3 header bytes. Never drop a packet silently for its size.
  - Drop anything from non-members or with an unknown port.
  - Call `ISteamNetworkingUtils::InitRelayNetworkAccess()` at start. Free every received message
    (`SteamAPI_SteamNetworkingMessage_t_Release`). Use the flat-API interface accessors, not C++ vtables.
- **Ping.** `ISteamNetworkingMessages::GetSessionConnectionInfo` gives the ping per player; show it in the Mod Loader.

## 4. Mod Loader flow

1. **Online tab:**
   - Steam status: running and signed in, or not.
   - **Host** button: creates the lobby and shows the code with a copy button.
   - **Join** box: code entry.
   - Player list: name, stand-in address, ping, and "relay" (always, by design).
2. **Launch.** Once the lobby is set:
   - back up the `netplay_*` lines of `harmonyrecomp.toml`, then write the values from section 2;
   - start the bridge;
   - start the game. Use the existing launch path; on Wrexxial that is `play_chapter --launch` / `gamepaths`.
3. **Late joiners.** Someone joining after the game started needs a stand-in address that the running games already
   know: `netplay_peers` is read once at start (`netplay.cpp` Startup).
   - **v1:** write all six possible addresses (`127.66.0.1-6`, minus your own) into `netplay_peers` from the start,
     and bind bridge sockets for each one as soon as that slot gets a member. A search to an empty slot just gets no
     answer.
4. **In the game.** Everyone uses the game's normal Search; the host's team appears and they join as usual. The
   search also broadcasts on the real LAN (`lobby.cpp:471-485`). That never reaches the bridge, but on a shared home
   network it can find real LAN players too.
5. **Game exit / Leave:** stop the bridge, leave the lobby, and restore the backed-up toml lines. Do this on a crash
   of the Mod Loader too, at the next start, if a backup is still there.
   - The backup is kept twice: `loader_data\online_toml_backup.json` and `harmonyrecomp.toml.hodtools-online-backup.json`
     next to the toml (user 2026-12-01: these toml edits are the accepted exception to "never write the install").
     The copy next to the toml restores after a crash even from a new or moved tools folder.
6. **Firewall.** Loopback traffic needs no firewall rule. Note this in the UI, because players often expect one.

## 5. Edge cases to handle

- **Steam not running, or no App ID:** show a clear message; don't touch the toml.
- **Lobby owner leaves:** Steam picks a new owner, and the stand-in addresses must stay the same. Store them in lobby
  data, not only in memory. The game itself migrates its host (`XSessionMigrateHost`).
- **Version mismatch:** the game's own lobby check still hides incompatible teams. Put the game version in the lobby
  data too and warn before launch.
- **Name:** `netplay_name` = the Steam persona name, cut to 15 characters and made unique per lobby (the game needs
  different names).
- **Two copies on one PC:** not supported (UDP 49000 is fixed; Wrexxial issue #30).

## 6. Testing (needs the user)

1. **Unit tests**, no Steam: encode and decode the code, the packet format, the toml write/restore, and a loopback
   bridge with a fake transport between two local socket sets.
2. **One PC, two Steam accounts:** not possible (one Steam client per PC). Instead, an in-process fake transport
   test with two bridges on different stand-in addresses.
3. **Two PCs on different internet connections, with the user and a friend** (game launches only with the user's
   OK): host, join by code, play one chapter. Check the ping and that Search finds the team. Repeat with 3 players if
   possible.

## 7. Open decisions for the user

- ~~App ID 480 vs own ID~~: decided, 480 is used (section 3). An own ID stays possible later through the
  `steam_appid` setting.
- ~~Download of the Steamworks SDK~~: done. Steamworks SDK 1.65 (`steamworks_sdk_165.zip`) is in the repo root,
  gitignored.
- Steam friends invite (later): needs Rich Presence or overlay, which isn't available for the Mod Loader's browser
  UI. Leave it out of v1.
