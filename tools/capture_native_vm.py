"""Capture TCP 5400 on VM eth0 using Linux AF_PACKET; local evidence only."""
import socket,struct,time,select
from pathlib import Path
out=Path('/mnt/c/Web/Battery-type/submission/evidence/lab8/native-trace-private/native-vm.pcap')
sock=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3));sock.bind(('eth0',0))
count=0
with out.open('wb') as f:
    f.write(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,128,1));f.flush()
    deadline=time.monotonic()+32
    while time.monotonic()<deadline:
        if not select.select([sock],[],[],.5)[0]:continue
        packet=sock.recv(65535)
        if len(packet)<54 or packet[12:14]!=b'\x08\x00' or packet[23]!=6:continue
        offset=14+(packet[14]&15)*4
        ports=struct.unpack('!HH',packet[offset:offset+4])
        if 5400 not in ports:continue
        now=time.time();sec=int(now);data=packet[:128]
        f.write(struct.pack('<IIII',sec,int((now-sec)*1e6),len(data),len(packet))+data);f.flush();count+=1
print('Captured TCP 5400 Ethernet packets:',count,flush=True)
