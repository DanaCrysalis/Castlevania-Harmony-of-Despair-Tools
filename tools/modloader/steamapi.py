"""Steam for the Steam tunnel (steamtunnel.py): steam_api64.dll from Valve's Steamworks SDK, through ctypes on its flat
C API. No native code of ours. Callbacks by manual dispatch; interfaces through the flat accessors (never C++
vtables).

Only what the tunnel needs: an invisible lobby (the room), its data (the stand-in address table), and
ISteamNetworkingMessages over Valve's relays only (ICE off before any session: peers never learn each other's IP).

The DLL is a download (the Steamworks SDK, redistributable/win64/steam_api64.dll): never committed. The loader looks
for it in loader_data/steam/ (see find_dll).
"""
import ctypes
import os
import struct
import sys
import threading

DLL_NAME = "steam_api64.dll"

# ---- constants (steam_api_flat.h / isteammatchmaking.h / steamnetworkingtypes.h, SDK 1.6x)
K_LOBBY_INVISIBLE = 3   # k_ELobbyTypeInvisible
CB_LOBBY_ENTER = 504          # LobbyEnter_t (k_iSteamMatchmakingCallbacks + 4)
CB_LOBBY_CREATED = 513        # LobbyCreated_t (+ 13)
CB_CALL_COMPLETED = 703       # SteamAPICallCompleted_t (k_iSteamUtilsCallbacks + 3)
CB_SESSION_REQUEST = 1251     # SteamNetworkingMessagesSessionRequest_t (k_iSteamNetworkingMessagesCallbacks + 1)
CB_SESSION_FAILED = 1252      # SteamNetworkingMessagesSessionFailed_t
SEND_UNRELIABLE_NONAGLE = 1           # k_nSteamNetworkingSend_UnreliableNoNagle: Steam may hold a game packet a
#   moment while a route is set up instead of dropping it (NoDelay, 5, drops it: docs/research/ONLINE_SYNC_AND_DESYNC.md R9)
SEND_UNRELIABLE_NODELAY = 0 | 1 | 4   # k_nSteamNetworkingSend_UnreliableNoDelay: drops what can't go out at once
SEND_RELIABLE = 8                     # k_nSteamNetworkingSend_Reliable
SEND_AUTO_RESTART = 32                # k_nSteamNetworkingSend_AutoRestartBrokenSession
CFG_P2P_ICE_ENABLE = 104      # k_ESteamNetworkingConfig_P2P_Transport_ICE_Enable
ICE_DISABLE = 0               # k_nSteamNetworkingConfig_P2P_Transport_ICE_Enable_Disable
IDENTITY_STEAMID = 16         # k_ESteamNetworkingIdentityType_SteamID
IDENTITY_BYTES = 136          # SteamNetworkingIdentity: type, size, 128-byte union
CHANNEL = 0
ROOM_ENTER_SUCCESS = 1        # k_EChatRoomEnterResponseSuccess
INIT_RESULTS = {1: "Steam's library failed to start", 2: "Steam is not running (start Steam and sign in)",
                3: "Steam is too old for this library (update Steam)"}


def find_dll(data_dir):
    """steam_api64.dll from loader_data/steam/, or next to this file in steam/; None when not there."""
    for d in (os.path.join(data_dir, "steam"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "steam")):
        p = os.path.join(d, DLL_NAME)
        if os.path.isfile(p):
            return p
    return None


def client_status():
    """Whether the Steam client runs and someone is signed in, without starting Steam's library (the registry the
    client keeps: HKCU\\Software\\Valve\\Steam\\ActiveProcess pid / ActiveUser)."""
    if sys.platform != "win32":
        return {"running": False, "signed_in": False}
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as k:
            pid = winreg.QueryValueEx(k, "pid")[0]
            user = winreg.QueryValueEx(k, "ActiveUser")[0]
    except OSError:
        return {"running": False, "signed_in": False}
    return {"running": bool(pid) and _pid_alive(pid), "signed_in": bool(user)}


def _pid_alive(pid):
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def pe_exports(path):
    """The exported names of a PE file (the flat accessors carry interface versions: found, not guessed)."""
    with open(path, "rb") as f:
        d = f.read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", d, opt)[0]
    dd = opt + (112 if magic == 0x20B else 96)
    exp_rva = struct.unpack_from("<I", d, dd)[0]
    sec = opt + struct.unpack_from("<H", d, pe + 20)[0]
    secs = [struct.unpack_from("<IIII", d, sec + 40 * i + 8) for i in range(nsec)]   # vsize, va, rawsize, rawptr

    def off(rva):
        for vs, va, rs, rp in secs:
            if va <= rva < va + max(vs, rs):
                return rva - va + rp
        raise ValueError("rva outside the sections")
    if not exp_rva:
        return []
    e = off(exp_rva)
    n_names, names_rva = struct.unpack_from("<I", d, e + 24)[0], struct.unpack_from("<I", d, e + 32)[0]
    out = []
    for i in range(n_names):
        p = off(struct.unpack_from("<I", d, off(names_rva) + 4 * i)[0])
        out.append(d[p:d.index(b"\0", p)].decode("ascii", "replace"))
    return out


class CallbackMsg(ctypes.Structure):
    _fields_ = [("user", ctypes.c_int32), ("callback", ctypes.c_int), ("param", ctypes.c_void_p),
                ("size", ctypes.c_int)]


class Steam:
    """One Steam session for this process. Thread use: poll() and the lobby calls on one thread (steamtunnel.Online
    holds its lock); send/receive/ping (ISteamNetworkingMessages, thread-safe) also from the bridge's thread."""

    def __init__(self, dll_path, app_id):
        if sys.platform != "win32":
            raise RuntimeError("the Steam tunnel runs on Windows")
        if not dll_path or not os.path.isfile(dll_path):
            raise RuntimeError("steam_api64.dll is missing (put Steamworks SDK redistributable_bin\\win64\\"
                               "steam_api64.dll in the Mod Loader's loader_data\\steam folder)")
        st = client_status()
        if not st["running"]:
            raise RuntimeError("Steam is not running: start Steam and sign in")
        if not st["signed_in"]:
            raise RuntimeError("Steam runs but nobody is signed in")
        folder = os.path.dirname(os.path.abspath(dll_path))
        with open(os.path.join(folder, "steam_appid.txt"), "w") as f:   # (also next to the bridge, as Steam looks)
            f.write("%d\n" % app_id)
        os.environ["SteamAppId"] = os.environ["SteamGameId"] = str(app_id)   # (what SteamAPI_Init reads first)
        self.dll = ctypes.CDLL(dll_path)
        self.exports = set(pe_exports(dll_path))
        self._lock = threading.Lock()
        self._allowed = set()
        self._pending = set()   # (session requests from players the room list didn't have yet)
        try:
            self._init()
        finally:   # (Steam reads them at start only; the game started from the loader must not inherit them)
            os.environ.pop("SteamAppId", None)
            os.environ.pop("SteamGameId", None)

    # ---- binding
    def _fn(self, name, res, *args):
        f = getattr(self.dll, name)
        f.restype, f.argtypes = res, list(args)
        return f

    def _accessor(self, prefix):
        """SteamAPI_SteamMatchmaking_v009 and the like: the newest version this DLL exports."""
        cands = sorted((n for n in self.exports if n.startswith(prefix + "_v") and n[len(prefix) + 2:].isdigit()),
                       key=lambda n: int(n[len(prefix) + 2:]))
        if not cands:
            raise RuntimeError("this steam_api64.dll has no %s (an older SDK?)" % prefix)
        return self._fn(cands[-1], ctypes.c_void_p)()

    def _init(self):
        P, U64, I, B, S = ctypes.c_void_p, ctypes.c_uint64, ctypes.c_int, ctypes.c_bool, ctypes.c_char_p
        if "SteamAPI_InitFlat" in self.exports:
            err = ctypes.create_string_buffer(1024)
            r = self._fn("SteamAPI_InitFlat", I, P)(err)
            if r != 0:
                raise RuntimeError("Steam did not start: %s%s" % (INIT_RESULTS.get(r, "code %d" % r),
                                   " (%s)" % err.value.decode("utf-8", "replace") if err.value else ""))
        elif not self._fn("SteamAPI_Init", B)():
            raise RuntimeError("Steam did not start (is Steam running and signed in?)")
        self._fn("SteamAPI_ManualDispatch_Init", None)()
        self.pipe = self._fn("SteamAPI_GetHSteamPipe", ctypes.c_int32)()
        self._run_frame = self._fn("SteamAPI_ManualDispatch_RunFrame", None, ctypes.c_int32)
        self._next = self._fn("SteamAPI_ManualDispatch_GetNextCallback", B, ctypes.c_int32, ctypes.POINTER(CallbackMsg))
        self._free = self._fn("SteamAPI_ManualDispatch_FreeLastCallback", None, ctypes.c_int32)
        self._call_result = self._fn("SteamAPI_ManualDispatch_GetAPICallResult", B, ctypes.c_int32, U64, P, I, I,
                                     ctypes.POINTER(B))
        self.mm = self._accessor("SteamAPI_SteamMatchmaking")
        self.user = self._accessor("SteamAPI_SteamUser")
        self.friends = self._accessor("SteamAPI_SteamFriends")
        self.msgs = self._accessor("SteamAPI_SteamNetworkingMessages_SteamAPI")
        self.utils = self._accessor("SteamAPI_SteamNetworkingUtils_SteamAPI")
        f = self._fn
        self._create = f("SteamAPI_ISteamMatchmaking_CreateLobby", U64, P, I, I)
        self._join = f("SteamAPI_ISteamMatchmaking_JoinLobby", U64, P, U64)
        self._leave = f("SteamAPI_ISteamMatchmaking_LeaveLobby", None, P, U64)
        self._count = f("SteamAPI_ISteamMatchmaking_GetNumLobbyMembers", I, P, U64)
        self._member = f("SteamAPI_ISteamMatchmaking_GetLobbyMemberByIndex", U64, P, U64, I)
        self._owner = f("SteamAPI_ISteamMatchmaking_GetLobbyOwner", U64, P, U64)
        self._get = f("SteamAPI_ISteamMatchmaking_GetLobbyData", S, P, U64, S)
        self._set = f("SteamAPI_ISteamMatchmaking_SetLobbyData", B, P, U64, S, S)
        self._del = f("SteamAPI_ISteamMatchmaking_DeleteLobbyData", B, P, U64, S)
        self._mget = f("SteamAPI_ISteamMatchmaking_GetLobbyMemberData", S, P, U64, U64, S)
        self._mset = f("SteamAPI_ISteamMatchmaking_SetLobbyMemberData", None, P, U64, S, S)
        self._data_count = f("SteamAPI_ISteamMatchmaking_GetLobbyDataCount", I, P, U64)
        self._data_at = f("SteamAPI_ISteamMatchmaking_GetLobbyDataByIndex", B, P, U64, I, P, I, P, I)
        self._my_id = f("SteamAPI_ISteamUser_GetSteamID", U64, P)
        self._logged_on = f("SteamAPI_ISteamUser_BLoggedOn", B, P)
        self._my_name = f("SteamAPI_ISteamFriends_GetPersonaName", S, P)
        self._name = f("SteamAPI_ISteamFriends_GetFriendPersonaName", S, P, U64)
        self._send = f("SteamAPI_ISteamNetworkingMessages_SendMessageToUser", I, P, P, P, ctypes.c_uint32, I, I)
        self._recv = f("SteamAPI_ISteamNetworkingMessages_ReceiveMessagesOnChannel", I, P, I, P, I)
        self._accept = f("SteamAPI_ISteamNetworkingMessages_AcceptSessionWithUser", B, P, P)
        self._close = f("SteamAPI_ISteamNetworkingMessages_CloseSessionWithUser", B, P, P)
        self._info = f("SteamAPI_ISteamNetworkingMessages_GetSessionConnectionInfo", I, P, P, P, P)
        self._release = f("SteamAPI_SteamNetworkingMessage_t_Release", None, P)
        self._set_id = f("SteamAPI_SteamNetworkingIdentity_SetSteamID64", None, P, U64)
        self._relay = f("SteamAPI_ISteamNetworkingUtils_InitRelayNetworkAccess", None, P)
        self._cfg_int = f("SteamAPI_ISteamNetworkingUtils_SetGlobalConfigValueInt32", B, P, I, ctypes.c_int32)
        self._shutdown = f("SteamAPI_Shutdown", None)
        # Relay only, before any session (no ICE: no direct route, no IP learned by anyone).
        if not self._cfg_int(self.utils, CFG_P2P_ICE_ENABLE, ICE_DISABLE):
            self._shutdown()
            raise RuntimeError("Steam would not turn direct connections off, so the tunnel does not start "
                               "(it never shows your IP to other players)")
        self._relay(self.utils)
        self.calls = {}   # SteamAPICall_t -> what it was
        self.joining = None

    # ---- helpers
    def _identity(self, steam_id):
        buf = ctypes.create_string_buffer(IDENTITY_BYTES)
        self._set_id(buf, steam_id)
        return buf

    # ---- events: [{"kind": "created"|"entered", ...}]
    def poll(self):
        out = []
        self._run_frame(self.pipe)
        msg = CallbackMsg()
        while self._next(self.pipe, ctypes.byref(msg)):
            try:
                data = ctypes.string_at(msg.param, msg.size) if msg.param and msg.size > 0 else b""
                if msg.callback == CB_CALL_COMPLETED and len(data) >= 16:
                    call, cb, size = struct.unpack_from("<QiI", data)
                    buf = ctypes.create_string_buffer(max(size, 1))
                    failed = ctypes.c_bool(False)
                    if self._call_result(self.pipe, call, buf, size, cb, ctypes.byref(failed)) and not failed.value:
                        ev = self._parse(cb, buf.raw[:size])
                        if ev:
                            out.append(ev)
                    elif self.calls.get(call) == "join":
                        out.append({"kind": "entered", "ok": False, "lobby": self.joining, "why": "Steam call failed"})
                    elif self.calls.get(call) == "create":
                        out.append({"kind": "created", "ok": False, "lobby": None, "why": "Steam call failed"})
                    self.calls.pop(call, None)
                elif msg.callback == CB_SESSION_REQUEST and len(data) >= 16:
                    t, _size, sid = struct.unpack_from("<iiQ", data)
                    with self._lock:
                        ok = t == IDENTITY_STEAMID and sid in self._allowed
                        if t == IDENTITY_STEAMID and not ok and len(self._pending) < 64:
                            self._pending.add(sid)   # (answered when the room list has them: allow_peers)
                    if ok:   # (only players in the room; anyone else's request stays unanswered)
                        self._accept(self.msgs, self._identity(sid))
                elif msg.callback == CB_LOBBY_ENTER:
                    ev = self._parse(msg.callback, data)
                    if ev:
                        out.append(ev)
            finally:
                self._free(self.pipe)
        return out

    def _parse(self, cb, data):
        if cb == CB_LOBBY_CREATED and len(data) >= 16:
            result, lobby = struct.unpack_from("<i4xQ", data)
            return {"kind": "created", "ok": result == 1, "lobby": lobby, "why": "result %d" % result}
        if cb == CB_LOBBY_ENTER and len(data) >= 20:
            lobby, _perm, _locked, resp = struct.unpack_from("<QI?3xI", data)
            return {"kind": "entered", "ok": resp == ROOM_ENTER_SUCCESS, "lobby": lobby,
                    "why": "the room is full, gone or closed (code %d)" % resp}
        return None

    # ---- lobby
    def create_lobby(self, max_members):
        self.calls[self._create(self.mm, K_LOBBY_INVISIBLE, max_members)] = "create"

    def join_lobby(self, lobby):
        self.joining = lobby
        self.calls[self._join(self.mm, lobby)] = "join"

    def leave_lobby(self, lobby):
        self._leave(self.mm, lobby)

    def members(self, lobby):
        return [self._member(self.mm, lobby, i) for i in range(self._count(self.mm, lobby))]

    def owner(self, lobby):
        return self._owner(self.mm, lobby)

    def get_lobby_data(self, lobby, key):
        v = self._get(self.mm, lobby, key.encode())
        return v.decode("utf-8", "replace") if v else ""

    def set_lobby_data(self, lobby, key, value):
        return bool(self._set(self.mm, lobby, key.encode(), str(value).encode("utf-8")))

    def delete_lobby_data(self, lobby, key):
        return bool(self._del(self.mm, lobby, key.encode()))

    def get_member_data(self, lobby, member, key):
        v = self._mget(self.mm, lobby, member, key.encode())
        return v.decode("utf-8", "replace") if v else ""

    def set_member_data(self, lobby, key, value):
        """This player's own entry (Steam lets each member set only theirs; everyone in the room can read it)."""
        self._mset(self.mm, lobby, key.encode(), str(value).encode("utf-8"))

    def lobby_data(self, lobby):
        out = {}
        k, v = ctypes.create_string_buffer(256), ctypes.create_string_buffer(8192)
        for i in range(self._data_count(self.mm, lobby)):
            if self._data_at(self.mm, lobby, i, k, len(k), v, len(v)):
                out[k.value.decode("utf-8", "replace")] = v.value.decode("utf-8", "replace")
        return out

    def my_id(self):
        return self._my_id(self.user)

    def signed_in(self):
        return bool(self._logged_on(self.user))

    def persona(self, steam_id):
        v = self._my_name(self.friends) if steam_id == self.my_id() else self._name(self.friends, steam_id)
        return v.decode("utf-8", "replace") if v else ""

    def allow_peers(self, ids):
        with self._lock:
            gone = self._allowed - set(ids)
            self._allowed = set(ids)
            now = self._pending & self._allowed
            self._pending -= now
            if not self._allowed:
                self._pending.clear()
        for sid in gone:
            self._close(self.msgs, self._identity(sid))
        for sid in now:
            self._accept(self.msgs, self._identity(sid))

    # ---- transport (steamtunnel.Bridge)
    gentle = True   # (the Online dialog's "Steadier connection": NoNagle; off: NoDelay, as before 2026-11-29)

    def send(self, peer, data, reliable):
        with self._lock:
            if peer not in self._allowed:
                return False
        flags = (SEND_RELIABLE if reliable else SEND_UNRELIABLE_NONAGLE if self.gentle else SEND_UNRELIABLE_NODELAY) \
            | SEND_AUTO_RESTART
        return self._send(self.msgs, self._identity(peer), data, len(data), flags, CHANNEL) == 1   # k_EResultOK

    def receive(self, limit=64):
        arr = (ctypes.c_void_p * limit)()
        n = self._recv(self.msgs, CHANNEL, arr, limit)
        out = []
        for i in range(max(n, 0)):
            p = arr[i]
            try:
                # SteamNetworkingMessage_t: m_pData @0, m_cbSize @8, m_conn @12, m_identityPeer @16 (type, size, id)
                head = ctypes.string_at(p, 32)
                data_p, size = struct.unpack_from("<Qi", head)
                t, sid = struct.unpack_from("<i", head, 16)[0], struct.unpack_from("<Q", head, 24)[0]
                with self._lock:
                    ok = t == IDENTITY_STEAMID and sid in self._allowed
                if ok and size >= 0:
                    out.append((sid, ctypes.string_at(data_p, size)))
            finally:
                self._release(p)
        return out

    def ping(self, peer):
        status = ctypes.create_string_buffer(512)   # SteamNetConnectionRealTimeStatus_t: m_eState @0, m_nPing @4
        state = self._info(self.msgs, self._identity(peer), None, status)
        if state != 3:   # k_ESteamNetworkingConnectionState_Connected
            return None
        ms = struct.unpack_from("<i", status.raw, 4)[0]
        return ms if ms >= 0 else None

    def quality(self, peer):
        """{"ping": ms, "local": 0..1, "remote": 0..1} for a connected peer, else None. The qualities are Steam's
        estimate of the share of packets that arrive (here from them, and there from us)."""
        status = ctypes.create_string_buffer(512)   # m_eState @0, m_nPing @4, m_flConnectionQualityLocal @8, Remote @12
        state = self._info(self.msgs, self._identity(peer), None, status)
        if state != 3:
            return None
        ms, ql, qr = struct.unpack_from("<iff", status.raw, 4)
        return {"ping": ms if ms >= 0 else None, "local": ql if 0 <= ql <= 1 else None,
                "remote": qr if 0 <= qr <= 1 else None}

    def shutdown(self):
        self._shutdown()
