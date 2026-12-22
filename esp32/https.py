"""One HTTPS request at a time, read as a stream because the board has little memory.

Certificates are checked against the ones in roots.py, and the board checks their dates too,
so set its clock (ntptime.settime()) first. Runs on the board and on a Mac.
"""
import binascii, socket, ssl, sys

_contexts = {}


def request(method, host, path, headers="", body=b"", verify=True):
    """Returns (status, headers, stream); close the stream. verify=False is only for public data."""
    if verify not in _contexts:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        if verify:
            context.verify_mode = ssl.CERT_REQUIRED
            import roots
            for root in roots.ROOTS:
                context.load_verify_locations(cadata=binascii.a2b_base64(root))
            del roots, sys.modules["roots"]  # frees 4 KB
        else:
            if hasattr(context, "check_hostname"):  # CPython
                context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        _contexts[verify] = context
    ai = socket.getaddrinfo(host, 443, 0, socket.SOCK_STREAM)[0]
    s = socket.socket(ai[0], ai[1], ai[2])
    try:
        s.settimeout(10)
        s.connect(ai[-1])
        s = _contexts[verify].wrap_socket(s, server_hostname=host)
        # HTTP/1.0: the servers answer with a length or close the connection, never in chunks
        s.write(("%s %s HTTP/1.0\r\nHost: %s\r\n%sContent-Length: %d\r\n\r\n"
                 % (method, path, host, headers, len(body))).encode() + body)
        if hasattr(s, "makefile"):  # CPython; the board's TLS socket reads lines itself
            f = s.makefile("rb")
            s.close()  # the socket stays open until f is closed
            s = f
        status = s.readline().split()
        if len(status) < 2:
            raise OSError(host + ": no reply")
        head = {}
        while True:
            line = s.readline().decode()
            if not line.strip():
                break
            k, _, v = line.partition(":")
            k = k.strip().lower()
            if k in ("content-length", "retry-after", "transfer-encoding"):
                head[k] = v.strip()
        if "transfer-encoding" in head:
            raise ValueError(host + ": chunked reply")
        return int(status[1]), head, s
    except BaseException:
        s.close()
        raise
