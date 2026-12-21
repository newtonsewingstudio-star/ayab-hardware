"""Run discovery and telemetry. Updating requires an explicit board address."""
import argparse
import select
import socket
import subprocess
import sys
import time
from signing import ec, load, root
from cryptography.hazmat.primitives import hashes

def respond(sock, key, packet, peer):
    if len(packet) != 40 or not packet.startswith(b'AYABFIND'):
        return False
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect(peer)
        local = socket.inet_aton(route.getsockname()[0])
    sock.sendto(key.sign(packet + local, ec.ECDSA(hashes.SHA256())), peer)
    return True

def run(target=None, update=False, seconds=180):
    key = load()
    end = time.monotonic() + seconds
    proc = None
    seen = False
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as query, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as stream:
        query.bind(('',49108))
        stream.bind(('',49106))
        try:
            while time.monotonic() < end:
                if proc and proc.poll() is not None:
                    return proc.returncode
                for sock in select.select([query,stream],[],[],1)[0]:
                    packet, peer = sock.recvfrom(2048)
                    if target and peer[0] != target:
                        continue
                    if sock is query:
                        if peer[1] == 49109 and respond(sock,key,packet,peer):
                            print("Discovery response to",peer[0],flush=True)
                    elif packet.startswith(b'AYAB-V30-0BFC '):
                        seen = True
                        print(peer[0],packet.decode('ascii','replace'),flush=True)
                        if update and target and not proc:
                            proc = subprocess.Popen([sys.executable,str(root/'update_board.py'),target])
        finally:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait()
    return 0 if seen and not update else 1

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--board')
    parser.add_argument('--update', action='store_true')
    parser.add_argument('--seconds', type=int, default=180)
    args = parser.parse_args()
    if args.update and not args.board:
        parser.error('--update requires --board IP')
    sys.exit(run(args.board,args.update,args.seconds))
