"""Offline tests: the game is closed and found by its exe's full path, never by its exe name (another install's game,
running at the same time, is never stopped). No process is started or stopped: the process list is faked.
  .venv/Scripts/python.exe -I tools/hodlib/test_procs_paths.py"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hodlib import gamepaths, procs  # noqa: E402


class FakeProcs:
    """A fake process table: pid -> (exe name, full path or None when unreadable). Killed pids leave it."""

    def __init__(self, table):
        self.table = dict(table)
        self.killed = []

    def install(self, test):
        saved = procs.processes, procs.image_path, procs.kill_pids
        procs.processes = lambda: [(pid, name) for pid, (name, _) in self.table.items()]
        procs.image_path = lambda pid: self.table[pid][1] if pid in self.table else None
        procs.kill_pids = self.kill
        test.addCleanup(lambda: setattr(procs, "processes", saved[0]) or setattr(procs, "image_path", saved[1])
                        or setattr(procs, "kill_pids", saved[2]))

    def kill(self, pids, exe):
        for pid in pids:
            if procs.same_exe(self.table.get(pid, (None, None))[1], exe):
                self.killed.append(pid)
                self.table.pop(pid, None)


class PathMatching(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a = os.path.join(self.tmp.name, "InstallA", "harmonyrecomp.exe")
        self.b = os.path.join(self.tmp.name, "InstallB", "harmonyrecomp.exe")
        for p in (self.a, self.b):
            os.makedirs(os.path.dirname(p))
            open(p, "wb").close()
        self.logs = []

    def fake(self, table):
        f = FakeProcs(table)
        f.install(self)
        return f

    def test_linux_proc_names(self):
        proc = os.path.join(self.tmp.name, "proc")
        for pid, comm in ((10, "harmonyrecomp.e"), (11, "harmonyrecomp.e"), (12, "bash")):
            os.makedirs(os.path.join(proc, str(pid)))
            with open(os.path.join(proc, str(pid), "comm"), "w") as f:
                f.write(comm + "\n")
        os.makedirs(os.path.join(proc, "self"))
        links = {os.path.join(proc, "10", "exe"): "/games/A/harmonyrecomp.exe (deleted)"}

        def readlink(p):
            if p in links:
                return links[p]
            raise PermissionError(p)
        got = dict(procs._linux_processes(proc, readlink))
        self.assertEqual(got[10], "harmonyrecomp.exe")   # whole name from the exe link
        self.assertEqual(got[11], "harmonyrecomp.e")     # unreadable link: comm, cut to 15
        self.assertEqual(got[12], "bash")
        self.assertNotIn("self", got)

    def test_truncated_comm_still_matches(self):
        f = self.fake({11: ("harmonyrecomp.e", self.a), 12: ("harmonyrecomp.e", self.b)})
        self.assertEqual(procs.exe_pids(self.a)[0], [11])

    def test_kill_only_own_install(self):
        f = self.fake({10: ("harmonyrecomp.exe", self.a), 20: ("harmonyrecomp.exe", self.b),
                       30: ("python.exe", r"C:\Python\python.exe")})
        self.assertTrue(procs.kill_exe(self.a, wait=0.5, log=self.logs.append))
        self.assertEqual(f.killed, [10])
        self.assertIn(20, f.table)   # (the other install's game stays)
        self.assertIn(30, f.table)

    def test_other_spelling_same_file(self):
        upper = self.a.upper() if os.name == "nt" else self.a
        f = self.fake({10: ("harmonyrecomp.exe", "\\\\?\\" + upper if os.name == "nt" else upper),
                       20: ("harmonyrecomp.exe", self.b)})
        procs.kill_exe(os.path.join(os.path.dirname(self.a), ".", "harmonyrecomp.exe"), wait=0.5, log=self.logs.append)
        self.assertEqual(f.killed, [10])

    def test_unreadable_path_never_killed(self):
        f = self.fake({10: ("harmonyrecomp.exe", None), 20: ("harmonyrecomp.exe", self.b)})
        self.assertTrue(procs.kill_exe(self.a, wait=0.5, log=self.logs.append))
        self.assertEqual(f.killed, [])
        self.assertEqual(len(self.logs), 1)
        self.assertIn("left running", self.logs[0])

    def test_other_install_only_running(self):
        f = self.fake({20: ("harmonyrecomp.exe", self.b)})
        self.assertTrue(procs.kill_exe(self.a, wait=0.5, log=self.logs.append))
        self.assertEqual(f.killed, [])
        self.assertIsNone(procs.find_pid(self.a))
        self.assertFalse(procs.exe_running(self.a))
        self.assertEqual(procs.find_pid(self.b), 20)

    def test_find_and_running(self):
        self.fake({20: ("harmonyrecomp.exe", self.b), 10: ("harmonyrecomp.exe", self.a), 5: ("harmonyrecomp.exe", None)})
        self.assertEqual(procs.find_pid(self.a), 10)
        self.assertEqual(procs.find_pid("harmonyrecomp.exe"), 20)   # (an exe name alone: any, as before)
        self.assertTrue(procs.exe_running(self.a))

    def test_unreadable_counts_for_running_checks_only(self):
        self.fake({5: ("harmonyrecomp.exe", None), 20: ("harmonyrecomp.exe", self.b)})
        self.assertTrue(procs.exe_running(self.a))   # (it may be this install's game: installs wait)
        self.assertFalse(procs.exe_running(self.a, unreadable=False))
        self.assertIsNone(procs.find_pid(self.a))     # (never read or written as this game)

    def test_dump_guest_target(self):
        import dump_guest
        self.addCleanup(dump_guest.set_target, None)
        self.fake({20: ("harmonyrecomp.exe", self.b), 10: ("harmonyrecomp.exe", self.a)})
        dump_guest.set_target(self.a)
        self.assertEqual(dump_guest.find_pid(), 10)
        dump_guest.set_target(None)
        self.assertEqual(dump_guest.find_pid(), 20)
        self.fake({20: ("harmonyrecomp.exe", self.b)})
        dump_guest.set_target(self.a)
        with self.assertRaises(SystemExit):
            dump_guest.find_pid()

    def test_play_exes_dev(self):
        got = gamepaths.play_exes({"exe": self.a, "layout": "dev"})
        self.assertEqual(got[0], self.a)
        self.assertEqual(len(got), 3)
        self.assertEqual(gamepaths.play_exes({"exe": self.a, "layout": "package"}), [self.a])
        self.assertEqual(gamepaths.play_exes({"exe": None, "layout": "package"}), [])

    def test_play_close_own_game(self):
        import play_chapter
        import dump_guest
        self.addCleanup(dump_guest.set_target, None)
        f = self.fake({10: ("harmonyrecomp.exe", self.a), 20: ("harmonyrecomp.exe", self.b)})
        play_chapter.close_own_game(self.a)
        self.assertEqual(f.killed, [10])
        self.assertEqual(dump_guest.TARGET, self.a)

        class A:
            exe, launched_exe = self.b, None
        self.assertEqual(play_chapter.play_target(A, ["x"]), self.b)
        self.assertEqual(dump_guest.find_pid(), 20)
        A.exe = ""
        self.assertIsNone(play_chapter.play_target(A, ["x"]))
        A.launched_exe = self.a   # (attaching without --exe: the running game, as before; not the dev build)
        self.assertIsNone(play_chapter.play_target(A, None))
        self.assertEqual(play_chapter.play_target(A, ["x"]), self.a)

    def test_short_name_configured(self):
        """A configured 8.3 name (HARMON~1.EXE) still finds and closes the game, which runs as harmonyrecomp.exe."""
        if os.name != "nt":
            self.skipTest("8.3 names are Windows only")
        import ctypes
        buf = ctypes.create_unicode_buffer(1024)
        if not ctypes.windll.kernel32.GetShortPathNameW(self.a, buf, 1024) or \
                os.path.basename(buf.value).lower() == "harmonyrecomp.exe":
            self.skipTest("no 8.3 names on this volume")
        short = buf.value
        f = self.fake({10: ("harmonyrecomp.exe", self.a), 20: ("harmonyrecomp.exe", self.b)})
        self.assertEqual(procs.find_pid(short), 10)
        procs.kill_exe(short, wait=0.5, log=self.logs.append)
        self.assertEqual(f.killed, [10])
        # A game started through the short path is listed under the short name: found from either spelling.
        sname = os.path.basename(short).lower()
        f = self.fake({12: (sname, short), 20: ("harmonyrecomp.exe", self.b), 21: (sname, None)})
        self.assertEqual(procs.find_pid(self.a), 12)
        self.assertEqual(procs.find_pid(short), 12)
        self.assertEqual(procs.exe_pids(self.a), ([12], [(21, "its path could not be read")]))
        procs.kill_exe(self.a, wait=0.5, log=self.logs.append)
        self.assertEqual(f.killed, [12])
        self.assertIn(20, f.table)

    def test_pid_reused_before_kill(self):
        """The id's process is checked on the handle it is stopped through: a game listed as this install's whose id
        now belongs to another install's game is not stopped."""
        if os.name != "nt":
            self.skipTest("Windows handles")
        terminated, closed, opened = [], [], []
        handle_images = {10: self.b, 11: self.a}   # (10 was this install's game when listed; now another's)
        saved = procs._open, procs._handle_image, procs._terminate, procs._close
        self.addCleanup(lambda: [setattr(procs, n, v) for n, v in
                                 zip(("_open", "_handle_image", "_terminate", "_close"), saved)])

        def fake_open(pid, access):
            opened.append((pid, access))
            return pid
        procs._open = fake_open
        procs._handle_image = lambda h: handle_images[h]
        procs._terminate = terminated.append
        procs._close = closed.append
        self.assertEqual(procs.kill_pids([10, 11], self.a), [11])
        self.assertEqual(terminated, [11])
        self.assertEqual(sorted(closed), [10, 11])
        self.assertTrue(all(acc == 0x1001 for _, acc in opened))

    def test_samefile_needs_file_ids(self):
        class St:
            def __init__(self, ino, dev=1):
                self.st_ino, self.st_dev = ino, dev
        saved = procs._stat
        self.addCleanup(setattr, procs, "_stat", saved)
        other = os.path.join(self.tmp.name, "x", "harmonyrecomp.exe")
        procs._stat = lambda p: St(0)   # (a file system with no file ids: never taken as the same file)
        self.assertFalse(procs.same_exe(self.a, other))
        procs._stat = lambda p: St(77)
        self.assertTrue(procs.same_exe(self.a, other))
        procs._stat = lambda p: St(77 if p == self.a else 78)
        self.assertFalse(procs.same_exe(self.a, other))
        hard = St(77)
        hard.st_nlink = 2   # (hard-linked copies share a file id: another install's game must not look like ours)
        procs._stat = lambda p: hard
        self.assertFalse(procs.same_exe(self.a, other))
        if os.name == "nt":   # (a real hard link to install A's exe in a third folder)
            link = os.path.join(self.tmp.name, "InstallC", "harmonyrecomp.exe")
            os.makedirs(os.path.dirname(link))
            try:
                os.link(self.a, link)
            except OSError:
                link = None
            procs._stat = saved
            if link:
                self.assertFalse(procs.same_exe(self.a, link))
        procs._stat = saved
        self.assertFalse(procs.same_exe(self.a, self.b))   # (real files: two installs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
