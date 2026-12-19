"""Launch a private match on a trusted Wi-Fi network."""
import ipaddress, os, socket, subprocess, sys, venv
from pathlib import Path

def main():
    here=Path(__file__).resolve().parent
    if sys.version_info < (3,11): raise RuntimeError('Please use Python 3.11 or newer')
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.connect(('192.0.2.1',80))
        ip=s.getsockname()[0]
    if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise RuntimeError('Connect to a private Wi-Fi network first.')
    env=here/'.lan-env'
    py=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not py.exists():venv.create(env,with_pip=True)
    subprocess.run([str(py),'-m','pip','install','websockets==16.0'],check=True)
    subprocess.run([str(py),str(here/'server.py')],env=dict(os.environ,BIND=ip),check=True)
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
    except Exception as e:input(str(e)+'  Press Enter to close.')
