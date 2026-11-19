"""Extend temporary benchmark credentials to D/E; production bootstrap unchanged."""
import hashlib
import json
import ssl
import subprocess
from tools.bootstrap_auth import bootstrap


def bootstrap_five(directory):
    path = bootstrap(directory)
    config = json.loads(path.read_text())
    for identity in 'DE':
        def openssl(*args):
            subprocess.run(['openssl', *args], cwd=directory, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        openssl('req', '-newkey', 'rsa:2048', '-nodes', '-keyout', f'{identity}.key',
                '-out', f'{identity}.csr', '-subj', f'/CN={identity}')
        openssl('x509', '-req', '-in', f'{identity}.csr', '-CA', 'ca.crt', '-CAkey', 'ca.key',
                '-CAcreateserial', '-out', f'{identity}.crt', '-days', '30', '-extfile', 'extensions.cnf')
        der = ssl.PEM_cert_to_DER_cert((directory / f'{identity}.crt').read_text())
        config['identities'][identity] = {'role': 'node', 'cert': f'{identity}.crt',
            'key': f'{identity}.key', 'fingerprint': hashlib.sha256(der).hexdigest()}
    path.write_text(json.dumps(config, indent=2) + '\n')
    for item in directory.iterdir():
        item.chmod(0o600)
    return path
