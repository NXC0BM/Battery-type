"""LAN TCP reverse proxy in the existing WSL VM, so native traffic crosses a NIC."""
import socket, socketserver, select, struct, os

def windows_gateway():
    configured=os.environ.get('BATTERY_TYPE_WINDOWS_HOST')
    if configured:return configured
    with open('/proc/net/route') as routes:
        for line in routes:
            fields=line.split()
            if len(fields)>2 and fields[1]=='00000000':
                return socket.inet_ntoa(struct.pack('<I',int(fields[2],16)))
    raise RuntimeError('WSL default gateway not found')

class BatteryTypeRelay(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection((windows_gateway(),5400),timeout=10) as upstream:
            peers=[self.request,upstream]
            while True:
                ready,_,_=select.select(peers,[],[],30)
                if not ready:return
                for source in ready:
                    data=source.recv(65536)
                    if not data:return
                    (upstream if source is self.request else self.request).sendall(data)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True

if __name__=='__main__':
    with Server(('0.0.0.0',5400),BatteryTypeRelay) as server:
        print('battery_type VM relay :5400 -> Windows API :5400',flush=True)
        server.serve_forever()
