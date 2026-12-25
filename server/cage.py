"""🧱 6.12 A cage for one program, made by the kernel and with no special rights (Landlock + seccomp). The agent's browser runs in it.

    python -I -S cage.py '{"read": [...], "write": [...], "port": 1234, "fds": [r, w]}' program arg arg ...

What runs inside, and everything it starts, for good:
  · sees only the folders named here; everything else of the disk doesn't open (the videos, the keys, the program itself);
  · writes only in its own empty folder;
  · connects only to one port of this machine: the way out that refuses inside addresses (way.py). No UDP, no raw sockets, no listening;
  · can't look into, stop or trace another program, can't change its rights, load anything into the kernel or make new namespaces.
When the kernel can't promise all of that, nothing is started: the exit code is 97 and the reason is on stderr. It never starts with less."""
import ctypes
import json
import os
import platform
import resource
import struct
import sys

LIB = ctypes.CDLL(None, use_errno=True)
CREATE, RULE, SHUT = 444, 445, 446                         # landlock's calls: the same numbers on every machine
READ = 1 << 0 | 1 << 2 | 1 << 3                            # run, read a file, read a folder
FILE_READ = 1 << 0 | 1 << 2
ALL = (1 << 16) - 1                                        # everything of ABI 5: write, make, remove, link, cut, device calls
FILE_ALL = 1 << 0 | 1 << 1 | 1 << 2 | 1 << 14 | 1 << 15
NEED = 4                                                   # from this version of Landlock the network can be closed too


class Cannot(RuntimeError):
    pass


def abi() -> int:
    return LIB.syscall(CREATE, None, 0, 1)


def call(*a):
    r = LIB.syscall(*a)
    if r < 0:
        raise Cannot(f"syscall {a[0]}: {os.strerror(ctypes.get_errno())}")
    return r


def landlock(read, write, port):
    v = abi()
    if v < NEED:
        raise Cannot(f"landlock version {v}, {NEED} is needed")
    fs = ALL if v >= 5 else ALL & ~(1 << 15)
    a = struct.pack("QQQ", fs, 3, 3 if v >= 6 else 0)      # files; tcp bind + connect; no signals or abstract sockets to the outside
    f = call(CREATE, a, len(a) if v >= 6 else 16, 0)
    for l, whole, one in ((read, READ, FILE_READ), (write, ALL, FILE_ALL)):
        for p in l:
            try:
                d = os.open(p, os.O_PATH | os.O_CLOEXEC)
            except OSError:
                continue                                   # not on this machine
            call(RULE, f, 1, struct.pack("=Qi", (whole if os.path.isdir(p) else one) & fs, d), 0)
            os.close(d)
    if port:
        call(RULE, f, 2, struct.pack("QQ", 2, port), 0)    # connect, to this port
    call(SHUT, f, 0)
    os.close(f)


# ------------------------------------------------------------------ seccomp: the calls that nothing in there needs
X86 = {"ptrace": 101, "syslog": 103, "setuid": 105, "setgid": 106, "setreuid": 113, "setregid": 114, "setgroups": 116, "setresuid": 117, "setresgid": 119, "personality": 135, "pivot_root": 155,
       "acct": 163, "settimeofday": 164, "mount": 165, "umount2": 166, "swapon": 167, "swapoff": 168, "reboot": 169, "sethostname": 170, "iopl": 172, "ioperm": 173, "init_module": 175,
       "delete_module": 176, "quotactl": 179, "add_key": 248, "request_key": 249, "keyctl": 250, "unshare": 272, "perf_event_open": 298, "open_by_handle_at": 304, "setns": 308,
       "process_vm_readv": 310, "process_vm_writev": 311, "finit_module": 313, "bpf": 321, "userfaultfd": 323, "io_uring_setup": 425, "io_uring_enter": 426, "io_uring_register": 427,
       "open_tree": 428, "move_mount": 429, "fsopen": 430, "fsmount": 432, "pidfd_getfd": 438, "mount_setattr": 442}
ARM = {"acct": 89, "umount2": 39, "mount": 40, "pivot_root": 41, "personality": 92, "unshare": 97, "init_module": 105, "delete_module": 106, "syslog": 116, "ptrace": 117, "reboot": 142,
       "setregid": 143, "setgid": 144, "setreuid": 145, "setuid": 146, "setresuid": 147, "setresgid": 149, "setgroups": 159, "add_key": 217, "request_key": 218, "keyctl": 219, "swapon": 224,
       "swapoff": 225, "perf_event_open": 241, "open_by_handle_at": 265, "setns": 268, "process_vm_readv": 270, "process_vm_writev": 271, "finit_module": 273, "bpf": 280, "userfaultfd": 282,
       "io_uring_setup": 425, "io_uring_enter": 426, "io_uring_register": 427, "open_tree": 428, "move_mount": 429, "fsopen": 430, "fsmount": 432, "pidfd_getfd": 438, "mount_setattr": 442}


def calls() -> list:
    """The filter: (code, steps if true, steps if false, value), a step counts from the next line."""
    m = platform.machine()
    if m not in ("x86_64", "aarch64"):
        raise Cannot("no list of calls for " + m)
    arch, no, sock = (0xC000003E, X86, 41) if m == "x86_64" else (0xC00000B7, ARM, 198)
    LD, JEQ, JGE, AND, RET = 0x20, 0x15, 0x35, 0x54, 0x06
    KILL, OK, NO = 0x80000000, 0x7FFF0000, 0x00050001
    p = [(LD, 0, 0, 4), (JEQ, 1, 0, arch), (RET, 0, 0, KILL), (LD, 0, 0, 0)]
    if m == "x86_64":
        p += [(JGE, 0, 1, 0x40000000), (RET, 0, 0, KILL)]  # the second set of numbers (x32)
    for n in sorted(set(no.values())):
        p += [(JEQ, 0, 1, n), (RET, 0, 0, NO)]
    # socket(family, kind): the unix ones (inside the browser) and TCP. No UDP (names, WebRTC, QUIC), nothing raw
    return p + [(JEQ, 0, 8, sock),                         # 0  not socket() -> 9
                (LD, 0, 0, 16),                            # 1  the family
                (JEQ, 6, 0, 1),                            # 2  unix -> 9
                (JEQ, 1, 0, 2),                            # 3  IPv4 -> 5
                (JEQ, 0, 3, 10),                           # 4  IPv6 -> 5, any other -> 8
                (LD, 0, 0, 24),                            # 5  the kind
                (AND, 0, 0, 0xF),                          # 6
                (JEQ, 1, 0, 1),                            # 7  TCP -> 9
                (RET, 0, 0, NO),                           # 8  refused
                (RET, 0, 0, OK)]                           # 9  allowed


def shut_calls():
    p = calls()
    raw = b"".join(struct.pack("=HBBI", *x) for x in p)
    buf = ctypes.create_string_buffer(raw, len(raw))
    prog = struct.pack("HxxxxxxP", len(p), ctypes.addressof(buf))
    if LIB.prctl(22, 2, ctypes.c_char_p(prog), 0, 0):      # PR_SET_SECCOMP, a filter
        raise Cannot("seccomp: " + os.strerror(ctypes.get_errno()))


def no_rights():
    """Whoever starts it (an administrator in a container too), it has no special right left, and can't get one back."""
    n = {"x86_64": 126, "aarch64": 91}.get(platform.machine())
    if not n:
        raise Cannot("no list of calls for " + platform.machine())
    for c in range(64):
        LIB.prctl(24, c, 0, 0, 0)                          # PR_CAPBSET_DROP: refused where there is nothing to drop
    call(n, struct.pack("II", 0x20080522, 0), bytes(24))
    if [l for l in open("/proc/self/status") if l.startswith(("CapEff", "CapPrm")) and int(l.split()[1], 16)]:
        raise Cannot("rights are left")


def enter(read, write, port):
    for k, v in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 512 << 20)):
        resource.setrlimit(k, (v, v))
    if LIB.prctl(38, 1, 0, 0, 0):                          # PR_SET_NO_NEW_PRIVS
        raise Cannot("no_new_privs")
    no_rights()
    landlock(read, write, port)
    shut_calls()


def main():
    o, cmd = json.loads(sys.argv[1]), sys.argv[2:]
    try:
        enter(o.get("read") or [], o.get("write") or [], int(o.get("port") or 0))
    except (Cannot, OSError, ValueError) as e:
        print("cage:", e, file=sys.stderr, flush=True)
        os._exit(97)
    for fd, to in zip(o.get("fds") or [], (3, 4)):
        os.dup2(fd, to)
        os.close(fd)
    os.execv(cmd[0], cmd)


if __name__ == "__main__":
    main()
