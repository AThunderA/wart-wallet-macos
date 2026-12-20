"""Read-only offline verifier for WART Beta backups. No network or file writes."""
import hashlib, os, stat, resource
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def verify(path,password):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError()
        raw=f.read(105)
    if len(raw)==104 and raw[:4]==b'WRT3':
        address,raw=raw[4:28],raw[28:]
    elif len(raw)==76:
        address=bytes.fromhex(Path(path).stem)
    else:raise ValueError()
    secret=hashlib.scrypt(password.encode(),salt=raw[:16],n=65536,r=8,p=1,dklen=32,maxmem=134217728)
    key=AESGCM(secret).decrypt(raw[16:28],raw[28:],address.hex().encode())
    pub=ec.derive_private_key(int.from_bytes(key,'big'),ec.SECP256K1()).public_key()
    compressed=pub.public_bytes(Encoding.X962,PublicFormat.CompressedPoint)
    body=hashlib.new('ripemd160',hashlib.sha256(compressed).digest()).digest()
    if body+hashlib.sha256(body).digest()[:4]!=address:raise ValueError()
    return address.hex()
if __name__=='__main__':
    from tkinter import Tk,filedialog,simpledialog,messagebox
    app=Tk();app.withdraw()
    path=filedialog.askopenfilename(title='Select offline backup')
    if path:
        password=simpledialog.askstring('WART','Backup password',show='•')
        if password is not None:
            try:
                result=verify(path,password)
                del password
                messagebox.showinfo('WART','Compare the full address independently\n'+result)
            except Exception:messagebox.showerror('WART','File or password could not be verified')
    app.destroy()
