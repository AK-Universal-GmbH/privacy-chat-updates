"""Timestamp of the Privacy Chat update channel. Runs daily in the workflow of the update repository.

  python tools/refresh_timestamp.py refresh metadata   sign timestamp.json again (secret TIMESTAMP_KEY)
  python tools/refresh_timestamp.py check metadata     fail if root, targets or snapshot expire within 45 days

The workflow holds only the timestamp key. With it, nobody can publish or change a release: targets and snapshot
are signed on the vendor's release computer. A stolen timestamp key allows at most to hold back updates until
the last timestamp expires. Generated from deploy/windows/update-repo in the Privacy Chat repository.
"""
import base64
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from securesystemslib.signer import CryptoSigner, SSlibKey
from tuf.api.metadata import Metadata, MetaFile, Timestamp

FORMAT = 'privacy-chat-release-key-v1'
SCHEME = 'ml-dsa-65/1'
TIMESTAMP_DAYS = 14
WARN_DAYS = 45


def unseal(text, passphrase):
    """A sealed key of release_signing.py: scrypt and AES-GCM around the PKCS#8 key."""
    item = json.loads(text)
    if item.get('format') != FORMAT:
        raise SystemExit('Unbekanntes Schlüsselformat.')
    decode = lambda name: base64.b64decode(item[name], validate=True)
    key = Scrypt(salt=decode('salt'), length=32, n=2**17, r=8, p=1).derive(passphrase)
    try:
        der = AESGCM(key).decrypt(decode('nonce'), decode('sealed'), FORMAT.encode())
    except Exception:
        raise SystemExit('Passphrase falsch oder Schlüssel beschädigt.') from None
    private = serialization.load_der_private_key(der, None)
    public = SSlibKey.from_crypto(private.public_key(), None, SCHEME)
    if not isinstance(private, MLDSA65PrivateKey) or public.keyid != item['keyid']:
        raise SystemExit('Schlüssel passt nicht zu seiner Kennung.')
    return CryptoSigner(private, public)


def newest_root(meta):
    """The root chain from 1.root.json on, each version signed by its predecessor and itself."""
    paths = sorted(meta.glob('*.root.json'), key=lambda p: int(p.name.split('.')[0]))
    trusted = None
    for number, path in enumerate(paths, 1):
        root = Metadata.from_file(str(path))
        if root.signed.version != number:
            raise SystemExit(f'Root-Kette unterbrochen bei {path.name}.')
        if trusted is not None:
            trusted.verify_delegate('root', root)
        root.verify_delegate('root', root)
        trusted = root
    if trusted is None:
        raise SystemExit('Keine Root-Metadaten gefunden.')
    return trusted


def current_state(meta):
    root = newest_root(meta)
    timestamp = Metadata.from_file(str(meta/'timestamp.json'))
    root.verify_delegate('timestamp', timestamp)
    number = timestamp.signed.snapshot_meta.version
    snapshot_bytes = (meta/f'{number}.snapshot.json').read_bytes()
    snapshot = Metadata.from_bytes(snapshot_bytes)
    root.verify_delegate('snapshot', snapshot)
    timestamp.signed.snapshot_meta.verify_length_and_hashes(snapshot_bytes)
    targets = Metadata.from_file(str(meta/f'{snapshot.signed.meta["targets.json"].version}.targets.json'))
    root.verify_delegate('targets', targets)
    return root, timestamp, snapshot, snapshot_bytes, targets


def refresh(meta):
    root, timestamp, snapshot, snapshot_bytes, _ = current_state(meta)
    signer = unseal(os.environ['TIMESTAMP_KEY'], os.environ['TIMESTAMP_PASSPHRASE'].encode())
    if root.signed.roles['timestamp'].keyids != [signer.public_key.keyid]:
        raise SystemExit('Der Timestamp-Schlüssel passt nicht zur aktuellen Root.')
    now = datetime.now(timezone.utc).replace(microsecond=0)
    # Minutes since 1970, as on the release computer: both may sign without knowing the other's last number.
    version = max(timestamp.signed.version + 1, int(now.timestamp()) // 60)
    renewed = Metadata(Timestamp(version=version, expires=now + timedelta(days=TIMESTAMP_DAYS),
                                 snapshot_meta=MetaFile.from_data(snapshot.signed.version, snapshot_bytes,
                                                                  ['sha256'])))
    renewed.sign(signer)
    pending = meta/'timestamp.json.new'
    pending.write_bytes(renewed.to_bytes())
    os.replace(pending, meta/'timestamp.json')
    print(f'timestamp Version {version}, gültig bis {renewed.signed.expires:%Y-%m-%d %H:%M} UTC')


def check(meta):
    root, timestamp, snapshot, _, targets = current_state(meta)
    now = datetime.now(timezone.utc)
    late = []
    for role, item in (('root', root), ('targets', targets), ('snapshot', snapshot), ('timestamp', timestamp)):
        left = item.signed.expires - now
        print(f'{role:10} gültig bis {item.signed.expires:%Y-%m-%d %H:%M} UTC ({left.days} Tage)')
        if role != 'timestamp' and left < timedelta(days=WARN_DAYS):
            late.append(role)
    if late:
        print(f'::error::{", ".join(late)} läuft in weniger als {WARN_DAYS} Tagen ab. Auf dem Release-Rechner '
              'erneuern: publish_windows_update.py refresh --all (Root: Schlüsselzeremonie).')
        return 1
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 3 or sys.argv[1] not in ('refresh', 'check'):
        sys.exit(__doc__)
    folder = Path(sys.argv[2])
    sys.exit(check(folder) if sys.argv[1] == 'check' else refresh(folder))
