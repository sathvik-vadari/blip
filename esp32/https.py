"""One HTTPS request at a time, read as a stream because the board has little memory.

Each host's certificate is checked against the one root in roots/ that it chains to. The board checks the
dates too, so set its clock (ntptime.settime()) first. Runs on the board and on a Mac.
"""
import socket, ssl

# Checked in Dec 2026 with openssl. SHA-256 of the files in roots/:
#   starfield-g2     2CE1CB0BF9D2F9E102993FBE215152C3B2DD0CABDE1C68E5319B839154DBB7F5
#   digicert-g2      CB3CCBB76031E5E0138F8DD39A23F9DE47FFC35E43C1144CEA27D46A5AB1CB5F
#   digicert-ecc-g5  018E13F0772532CF809BD1B17281867283FC48C6E13BE9C69812854A490C1B05
#   google-r1        D947432ABDE7B7FA90FC2E6B59101B1280E0E1C7E4E40FA3C6887FFF57A7F4CF
ROOTS = {"accounts.spotify.com": "starfield-g2", "api.spotify.com": "digicert-g2", "i.scdn.co": "digicert-ecc-g5"}
OTHERS = "google-r1"  # Blip's website on vercel.app
FOLDER = __file__[:__file__.rfind("/") + 1] + "roots/"


def _context(host, verify):
    """Made for each request: the board has no memory to keep certificates it isn't using."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    if verify:
        context.verify_mode = ssl.CERT_REQUIRED
        with open(FOLDER + ROOTS.get(host, OTHERS) + ".der", "rb") as f:
            context.load_verify_locations(cadata=f.read())
    else:
        if hasattr(context, "check_hostname"):  # CPython
            context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def request(method, host, path, headers="", body=b"", verify=True):
    """Returns (status, headers, stream); close the stream. verify=False is only for public data."""
    ai = socket.getaddrinfo(host, 443, 0, socket.SOCK_STREAM)[0]
    s = socket.socket(ai[0], ai[1], ai[2])
    try:
        s.settimeout(10)
        s.connect(ai[-1])
        s = _context(host, verify).wrap_socket(s, server_hostname=host)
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
