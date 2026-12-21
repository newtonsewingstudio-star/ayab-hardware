import os, socket
from bench import respond
from signing import load, ec
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature

def test():
    key = load()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as board, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as host:
        board.bind(('127.0.0.1',0))
        board.settimeout(2)
        packet = b'AYABFIND'+os.urandom(32)
        for bad in (packet[:-1],packet+b'!',b'x'+packet[1:]):
            assert not respond(host,key,bad,board.getsockname())
        assert respond(host,key,packet,board.getsockname())
        sig,peer = board.recvfrom(100)
        msg = packet+socket.inet_aton(peer[0])
        def verify(data):
            key.public_key().verify(sig,data,ec.ECDSA(hashes.SHA256()))
        verify(msg)
        for changed in (msg[:-1]+b'\x02',msg[:8]+os.urandom(32)+msg[40:]):
            try:
                verify(changed)
            except InvalidSignature:
                continue
            raise AssertionError("Accepted modified discovery")
    print('PASS loopback discovery, malformed query rejection, nonce and address binding')

if __name__ == '__main__':
    test()
