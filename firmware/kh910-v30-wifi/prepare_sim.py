"""Generate the local simulator key once. Keep work and the header private."""
from pathlib import Path
import secrets
root=Path(__file__).resolve().parent
key=root/'work/simulation.key'
header=root/'src/pattern_key.h'
if __name__=='__main__':
    key.parent.mkdir(exist_ok=True)
    if not key.exists():
        if header.exists():raise SystemExit('Restore the matching simulation.key')
        with key.open('xb') as f:f.write(secrets.token_bytes(32))
    secret=key.read_bytes()
    if len(secret)!=32:raise SystemExit('Invalid simulation key')
    text='static const uint8_t patternKey[32]={'+','.join(map(str,secret))+'};\n'
    if header.exists() and header.read_text()!=text:raise SystemExit('Key mismatch')
    if not header.exists():header.write_text(text)
    print('Local pattern key ready')

