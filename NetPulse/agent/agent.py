"""NetPulse endpoint agent. Sends basic host telemetry to an authorised server."""
import argparse, os, platform, socket, time
import psutil, requests

def collect():
    disk=psutil.disk_usage(os.path.abspath(os.sep))
    return {'hostname':socket.gethostname(),'ip_address':socket.gethostbyname(socket.gethostname()),'os_name':platform.platform(),'device_type':'Endpoint','department':os.getenv('NETPULSE_DEPARTMENT','Unassigned'),'cpu':psutil.cpu_percent(interval=1),'memory':psutil.virtual_memory().percent,'disk':disk.percent,'latency':0,'packet_loss':0}
def main():
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--interval',type=int,default=60);a=p.parse_args()
    url=os.getenv('NETPULSE_URL','http://127.0.0.1:8000').rstrip('/')+'/api/ingest';token=os.getenv('NETPULSE_AGENT_TOKEN','')
    while True:
        data=collect()
        if a.dry_run: print(data)
        else:
            if not token: raise SystemExit('Set NETPULSE_AGENT_TOKEN before sending telemetry.')
            r=requests.post(url,json=data,headers={'X-Agent-Key':token},timeout=15);r.raise_for_status();print('Telemetry accepted:',r.json())
        if a.once or a.dry_run: break
        time.sleep(max(15,a.interval))
if __name__=='__main__': main()
