#!/usr/bin/env python3
"""Runs a Python program with EVERY WAY OF OPENING A NETWORK CONNECTION REPLACED BY A WATCHER.

    python3 -B watch_sockets.py WATCHFILE PROGRAM.py [arguments...]

Before PROGRAM starts, three things in Python's `socket` module are replaced: `socket.connect` and
`socket.connect_ex` (how any connection is opened), `create_connection`, and `getaddrinfo` (how a host's name is
looked up). Each replacement writes one line to WATCHFILE, saying what was tried and to where, and then refuses.
urllib, http.client and every other library in Python open their connections through these.

So after a run, WATCHFILE lists every attempt PROGRAM made to reach the network, whatever code made it. An empty
WATCHFILE means no attempt was made. This watches from outside the program's own code: it does not rely on anything
the program says about itself.

WHAT IT DOES NOT SEE: a connection opened by another program that PROGRAM starts (the attachments tool starts one:
Git, to ask whether a folder is ignored), or by code that reaches the operating system without Python's `socket`.
"""
import os
import runpy
import socket
import sys


def main():
    watch_file, program, arguments = sys.argv[1], sys.argv[2], sys.argv[3:]

    def note(what, where):
        with open(watch_file, "a", encoding="utf-8") as f:
            f.write("%s %r\n" % (what, where))
        raise OSError("the network is watched and closed during this run")

    socket.socket.connect = lambda self, address: note("connect", address)
    socket.socket.connect_ex = lambda self, address: note("connect_ex", address)
    socket.create_connection = lambda address, *a, **k: note("create_connection", address)
    socket.getaddrinfo = lambda host, *a, **k: note("getaddrinfo", host)
    # No proxy: so that what is written down is where the program meant to go, not a proxy standing in front of it.
    for name in list(os.environ):
        if name.lower().endswith("_proxy"):
            del os.environ[name]
    os.environ["no_proxy"] = "*"
    open(watch_file, "a").close()
    sys.argv = [program] + arguments
    sys.path.insert(0, os.path.dirname(os.path.abspath(program)))
    runpy.run_path(program, run_name="__main__")


if __name__ == "__main__":
    main()
