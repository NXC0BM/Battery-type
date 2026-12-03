"""Correlate a private VM PCAP with actual packaged WebView socket observations."""
from pathlib import Path
import json,struct,hashlib
root=Path('submission/evidence/lab8');pcap=root/'native-trace-private/native-vm.pcap'
proof=json.loads((root/'native-live-network.json').read_text(encoding='utf-8-sig'))
data=pcap.read_bytes();assert data[:4]==b'\xd4\xc3\xb2\xa1'
offset=24;packets=0;matched=0;observed=set();payloads=0
while offset<len(data):
    sec,usec,size,original=struct.unpack_from('<IIII',data,offset);offset+=16
    packet=data[offset:offset+size];offset+=size;packets+=1
    assert len(packet)>=54 and packet[12:14]==b'\x08\x00' and packet[23]==6
    tcp=14+(packet[14]&15)*4;source,target=struct.unpack_from('!HH',packet,tcp)
    for port in proof['ClientPorts']:
        if (source,target) in [(port,5400),(5400,port)]:
            observed.add(port);matched+=1
            header=(packet[tcp+12]>>4)*4
            if len(packet)>tcp+header:payloads+=1
assert set(proof['ClientPorts'])==observed and matched>0 and payloads>0
proof.update(PacketCaptureVerified=True,CaptureRequested=True,CaptureMethod='Linux AF_PACKET on WSL eth0; real packaged WebView traffic to VM proxy, not physical Ethernet',CapturePackets=packets,MatchedNativePackets=matched,MatchedPayloadPackets=payloads,CapturedClientPorts=sorted(observed),PcapBytes=len(data),PcapSha256=hashlib.sha256(data).hexdigest(),PcapFile='native-trace-private/native-vm.pcap',PktMonCaptureVerified=False)
(root/'native-live-network.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'PASS: {matched}/{packets} packets match packaged WebView ports {sorted(observed)}; {payloads} have payload bytes')
