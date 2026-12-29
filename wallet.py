import ctypes,resource,shutil
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import stat,time,tempfile,concurrent.futures
from tkinter import filedialog
import ssl,threading,queue
NODES=("https://warthognode.duckdns.org","https://mainnet.wartnode.com","http://127.0.0.1:3000")
import sys,os,json,secrets,hashlib,struct,re,subprocess,urllib.request
from pathlib import Path
base=Path(__file__).resolve().parent
import tkinter as t
from tkinter import ttk,messagebox as msg,simpledialog as ask
import qrcode
from PIL import ImageTk
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
os.umask(0o077)
home=Path.home()/'Library/Application Support/WartLocal'
sha=lambda x:hashlib.sha256(x).digest()
def address(k):
    assert len(k)==32
    p=ec.derive_private_key(int.from_bytes(k),ec.SECP256K1()).public_key().public_bytes(Encoding.X962,PublicFormat.CompressedPoint)
    a=hashlib.new('ripemd160',sha(p)).digest()
    return (a+sha(a)[:4]).hex()
def cipher(p,s):
    return AESGCM(hashlib.scrypt(p.encode(),salt=s,dklen=32,n=65536,r=8,p=1,maxmem=128<<20))
def seal(k,p):
    s=os.urandom(28)
    return s+cipher(p,s[:16]).encrypt(s[16:],k,address(k).encode())
def unlock(blob,p,a):
    k=cipher(p,blob[:16]).decrypt(blob[16:28],blob[28:],a.encode())
    if address(k)!=a: raise ValueError()
    return k
def units(v):
    if not re.fullmatch('[0-9]{1,10}([.][0-9]{1,8})?',v):raise ValueError()
    i,_,f=v.partition('.')
    return int(i)*10**8+int(f.ljust(8,'0'))
def fmt(n):return '%d.%08d'%divmod(n,10**8)
def payment(k,to,n,f,head):
    h=head['pinHeight']
    nonce=secrets.randbits(32)
    pin=bytes.fromhex(head['pinHash'])
    if len(k)!=32 or len(pin)!=32:raise ValueError()
    digest=sha(pin+struct.pack('>II3xQ',h,nonce,f)+bytes.fromhex(to)[:20]+struct.pack('>Q',n)).hex()
    signer=ctypes.CDLL(str(base/'signer.dylib')).wart_sign
    signer.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p]
    signer.restype=ctypes.c_int
    raw=ctypes.create_string_buffer(65)
    if signer(k,bytes.fromhex(digest),raw)!=1:raise ValueError()
    sig=raw.raw.hex()
    return dict(pinHeight=h,nonceId=nonce,toAddr=to,amount=fmt(n),fee=fmt(f),signature65=sig),digest
def device(reason):
    try:
        subprocess.run([str(base/'Verify'),reason],check=True,timeout=60,env={'PATH':'/usr/bin'})
        return True
    except Exception:
        msg.showwarning('WART','System authentication cancelled or unavailable. Operation stopped.')
        return False
def confirm_recipient(to,n,f):
    text='Check a trusted source and enter the last 8 address characters.'
    value=ask.askstring('WART',text+'\n'+to,parent=root)
    if value is None:return False
    if value.strip().lower()!=to[-8:]:
        msg.showerror('WART','Address mismatch. Not sent.');return False
    return True
def clean_node(value):
    value=value.strip().lower().removesuffix('/')
    match=re.fullmatch(r'(https?)://([a-z0-9.-]{1,253})(?::([0-9]{1,5}))?',value)
    if not match:raise ValueError()
    scheme,host,port=match.groups()
    if not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',part) for part in host.split('.')):raise ValueError()
    if scheme=='http' and (not port or host not in ('localhost','127.0.0.1')):raise ValueError()
    if port and not 1<=int(port)<=65535:raise ValueError()
    return scheme+'://'+host+(':'+str(int(port)) if port and not (scheme=='https' and int(port)==443) else '')
def load_nodes():
    try:
        path=home/'nodes.json'
        size=path.lstat().st_size
        if size>64000:raise ValueError()
        data=json.loads(readfile(path,size))
        saved=list(dict.fromkeys(clean_node(v) for v in data['urls'] if v not in NODES))
        chosen=clean_node(data['selected'])
        return saved,chosen if chosen in [*NODES,*saved] else NODES[0]
    except Exception:return [],NODES[0]
def save_nodes(items,selected):
    if selected not in [*NODES,*items]:raise ValueError()
    payload=json.dumps(dict(urls=items,selected=selected)).encode()
    if len(payload)>64000:raise ValueError()
    with tempfile.NamedTemporaryFile(dir=home,delete=False) as f:
        f.write(payload);f.flush();os.fsync(f.fileno())
    os.replace(f.name,home/'nodes.json')
def select_url(url,remove=False):
    try:
        url=clean_node(url)
        items=list(custom)
        if remove:
            items.remove(url)
            url=NODES[0] if node.get()==url else node.get()
        elif url not in [*NODES,*items]:items.append(url)
        save_nodes(items,url)
    except Exception:
        msg.showerror('WART','Cannot save node. Check the URL and local storage.');return
    custom[:]=items
    node.set(url)
    draw(page)
def node_editor():
    w=t.Toplevel(root);w.title('Custom node');w.transient(root);w.resizable(False,False)
    bg,fg=('#212326','#FFFFFF') if dark else ('#FFFFFF','#202020')
    w.configure(bg=bg)
    box=t.Frame(w,bg=bg);box.pack(padx=24,pady=22)
    def caption(text):
        t.Label(box,text=text,bg=bg,fg=fg,justify='left',wraplength=470,font=(family,13)).pack(anchor='w',pady=6)
    caption('Node URL  ·  WART Legacy mainnet')
    value=t.StringVar(value=node.get() if node.get() in custom else '')
    entry=ttk.Combobox(box,textvariable=value,values=custom,width=48,font=('Menlo',13))
    entry.pack(fill='x',pady=6)
    caption('Use HTTPS or http://127.0.0.1:3000 for a local node.\nNever enter passwords, API keys or private keys.')
    caption('Queries share your address with this node. Transfers require the built-in pair. Testing only requests the chain head.')
    result=t.StringVar(value='')
    t.Label(box,textvariable=result,bg=bg,fg=fg,font=(family,12)).pack(anchor='w',pady=7)
    bar=t.Frame(box,bg=bg);bar.pack(fill='x')
    def run(mode):
        try:url=clean_node(value.get())
        except ValueError:
            result.set('Enter a valid HTTPS URL or localhost with a port.');return
        if mode=='test':
            result.set('Testing…');test.configure(state='disabled')
            q=queue.Queue()
            def fetch():
                try:
                    h=rpc('/chain/head',endpoint=url)
                    if type(h['height'])!=int or not re.fullmatch('[A-Fa-f0-9]{64}',h['hash']):raise ValueError()
                    q.put(('Synced' if h.get('synced') is True else 'Not synced')+' · Block '+str(h['height']))
                except Exception:q.put('Cannot verify node. Check the URL and connection.')
            def poll():
                if q.empty():w.after(100,poll);return
                test.configure(state='normal')
                try:
                    if clean_node(value.get())==url:result.set(q.get())
                except ValueError:pass
            threading.Thread(target=fetch,daemon=True).start();poll();return
        if mode=='remove':
            if url not in custom:result.set('Select a saved custom node to remove.');return
            if not msg.askyesno('Remove node',url,parent=w,default='no'):return
        w.destroy()
        select_url(url,mode=='remove')
    value.trace_add('write',lambda *_:result.set(''))
    test=ttk.Button(bar,text='Test',command=lambda:run('test'),style='Wallet'+('D' if dark else 'L')+'soft.TButton')
    test.pack(side='left')
    ttk.Button(bar,text='Remove',command=lambda:run('remove'),style=test['style']).pack(side='left',padx=7)
    ttk.Button(bar,text='Save & use',command=lambda:run('save'),style='Wallet'+('D' if dark else 'L')+'main.TButton').pack(side='right')
    w.bind('<Escape>',lambda e:w.destroy());w.grab_set();entry.focus_set()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def rpc(path,obj=None,endpoint=None):
    url=(endpoint or node.get()).strip().rstrip('/')
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(:[0-9]+)?|http://(127\.0\.0\.1|localhost):[0-9]+',url):raise ValueError()
    req=urllib.request.Request(url+path,None if obj is None else json.dumps(obj).encode(),{'Content-Type':'application/json'})
    ctx=ssl.create_default_context(cafile='/etc/ssl/cert.pem')
    client=urllib.request.build_opener(NoRedirect,urllib.request.HTTPSHandler(context=ctx))
    with client.open(req,timeout=9) as r:d=json.loads(r.read(2000000))
    return parse_reply(path,d)
def parse_reply(path,d):
    if re.fullmatch(r'/account/[0-9a-f]{48}/history/9223372036854775807',path) and d.get('code')==57 and d.get('error')=='not found':
        return {'perBlock':[]}
    if path.startswith('/transaction/lookup/') and d.get('code')==57 and d.get('error')=='not found':return None
    if d.get('code',0) or d.get('error'):raise ValueError()
    return d['data']
verified=None
def save_new(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        try:
            out.write(data);out.flush();os.fsync(out.fileno())
            os.link(out.name,path)
        finally:os.unlink(out.name)
def readfile(path,size):
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size!=size:raise ValueError()
        return f.read(size)
def blob(a):
    if not re.fullmatch('[0-9a-f]{48}',a):raise ValueError()
    if os.path.lexists(rotation_path(a)):raise OSError('Restart to recover interrupted password change')
    return readfile(home/(a+'.wart'),76)
import hmac,base64
session_key=bytearray()
options={}
limits=([],None)
def prefs_file(a):return home/(a+'.security49')
def read_options(a,k=None):
    path=prefs_file(a)
    try:size=path.lstat().st_size
    except FileNotFoundError:return dict(minutes=15,dual=False,reauth=False,suffix=False,touch='')
    if not 32<size<65536:raise ValueError()
    raw=readfile(path,size)
    if k is not None and not hmac.compare_digest(raw[:32],hmac.digest(k,b'WART-local-settings-v1'+raw[32:],'sha256')):raise ValueError()
    v=json.loads(raw[32:])
    if v['minutes'] not in (2,5,15) or any(type(v[i])!=bool for i in ('dual','reauth','suffix')) or not isinstance(v['touch'],str):raise ValueError()
    return v
def encode_options(k,v):
    raw=json.dumps(v,sort_keys=True).encode()
    return hmac.digest(k,b'WART-local-settings-v1'+raw,'sha256')+raw
def write_options(a,k,v):
    replace_file(prefs_file(a),encode_options(k,v))
def touch(a,mode,payload):
    binding=a+':'+sha(blob(a)).hex()
    return subprocess.run([str(base/'Touch'),mode,binding],input=payload,stdout=subprocess.PIPE,
        timeout=60,check=True,env={'PATH':'/usr/bin'}).stdout
def authenticate(a,opts,reason,use_touch=False):
    if opts['dual']:
        if not device(reason):return None
    elif use_touch and opts['touch']:
        try:return touch(a,'open',base64.b64decode(opts['touch'],validate=True)).decode()
        except Exception:
            if not reason.startswith('WART authorize'):msg.showwarning('WART','Touch ID unavailable or cancelled. Use your wallet password.')
            return None
    return prompt('Wallet password')
page=None
receipt=None
poll_job=None
next_poll=0
def interact(event=None):
    global verified
    if not verified or not active():return
    a,b,_,stamp,_=verified
    span=options['minutes']*60
    verified=(a,b,time.monotonic()+span,stamp,time.time()+span)
    root.session=verified

def forget():
    global receipt,poll_job,next_poll
    receipt=poll_job=None
    next_poll=0
    global verified,options,limits
    verified=None
    session_key[:]=bytes(len(session_key));session_key.clear()
    options={};limits=([],None)
def policy_stamp(a):
    result=[]
    for path in (rules_path(a),prefs_file(a)):
        try:size=path.lstat().st_size
        except FileNotFoundError:result.append(None);continue
        if not 0<size<65536:raise ValueError()
        result.append(sha(readfile(path,size)))
    return tuple(result)
def authorize(a,data,password):
    global verified,options,limits
    forget()
    stamp=policy_stamp(a)
    k=unlock(data,password,a)
    opts=read_options(a,k)
    rules=read_limits(a,password)
    if stamp!=policy_stamp(a) or data!=blob(a) or a!=account.get():raise ValueError()
    options=opts;limits=rules
    if not (opts['reauth'] or opts['dual']):session_key.extend(k)
    verified=(a,sha(data),time.monotonic()+opts['minutes']*60,stamp,time.time()+opts['minutes']*60)
def active():
    if not verified:return False
    try:
        a,b,end,stamp,wall=verified
        if a==account.get() and time.monotonic()<end and time.time()<wall and b==sha(blob(a)) and stamp==policy_stamp(a):return True
    except Exception:pass
    return False
def login_settings():
    if not active():return lock()
    a=account.get()
    w=t.Toplevel(root);w.title('Security settings');w.transient(root);w.grab_set()
    area=ttk.Frame(w,padding=24);area.pack()
    minutes=t.StringVar(value=str(options['minutes']))
    ttk.Label(area,text='Lock after inactivity (minutes)').pack(anchor='w')
    ttk.Combobox(area,textvariable=minutes,values=('2','5','15'),state='readonly').pack(anchor='w',pady=8)
    fields={}
    for name,caption in [('touch','Use Touch ID for unlock and verified payments'),('reauth','Verify each transfer'),('dual','Require system + wallet password for unlock and transfers'),('suffix','Confirm last 8 recipient characters')]:
        fields[name]=t.BooleanVar(value=bool(options[name]))
        ttk.Checkbutton(area,text=caption,variable=fields[name]).pack(anchor='w',pady=5)
    ttk.Label(area,text='With both transfer checks off, anyone using this unlocked wallet can send.\nDual verification overrides Touch ID shortcuts. Saving locks this account.',wraplength=440).pack(anchor='w',pady=14)
    def save():
        v=dict(minutes=int(minutes.get()),**{n:x.get() for n,x in fields.items()})
        w.destroy()
        if not active():return lock()
        if not device('WART change security settings'):return
        try:
            p=prompt('Current wallet password')
            if p is None:return
            k=unlock(blob(a),p,a)
            v['touch']=(options['touch'] or base64.b64encode(touch(a,'enable',p.encode())).decode()) if v['touch'] else ''
            if not active() or a!=account.get():return lock()
            write_options(a,k,v)
            lock()
        except Exception:msg.showerror('WART','Not saved. Check password, Touch ID enrollment and Secure Enclave availability.')
    ttk.Button(area,text='Save & lock',command=save).pack(side='right')
    ttk.Button(area,text='Cancel',command=w.destroy).pack(side='left')
def reset_payment():
    dest.set('');amount.set('');fee.set('');fee_mode.set('Auto')
def invalidate():
    global generation
    generation+=1
    balance.set('— WART');status.set('')
generation=0
def wait_network(fn):
    q=queue.Queue()
    w=t.Toplevel(root);w.title('WART');w.transient(root);w.resizable(False,False)
    ttk.Label(w,text='Checking network…',padding=20).pack()
    bar=ttk.Progressbar(w,mode='indeterminate',length=230);bar.pack(padx=24,pady=12);bar.start()
    w.protocol('WM_DELETE_WINDOW',lambda:None);w.grab_set()
    def fetch():
        try:q.put((True,fn()))
        except Exception:q.put((False,None))
    def poll():
        if q.empty():w.after(80,poll)
        else:w.destroy()
    threading.Thread(target=fetch,daemon=True).start();w.after(40,poll);root.wait_window(w)
    ok,data=q.get_nowait()
    if not active():lock();raise ValueError()
    if not ok:raise ValueError()
    return data
def replace_file(path,data):
    with tempfile.NamedTemporaryFile(dir=home,delete=False) as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def sync_dir(folder):
    fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def rotation_path(a):
    return home/('.rotate-'+a)

def recover_rotation(a):
    # The journal is published only after all new files and old links are durable.
    # Compare file identity so a second interrupted rollback is also safe.
    journal=rotation_path(a)
    if not os.path.lexists(journal):return
    if not re.fullmatch('[a-f0-9]{48}',a) or not stat.S_ISDIR(journal.lstat().st_mode):
        raise ValueError('Invalid change journal')
    for suffix in ('wart','rules','security49'):
        old=journal/(suffix+'.old')
        target=home/(a+'.'+suffix)
        if not os.path.lexists(old):continue
        if not stat.S_ISREG(old.lstat().st_mode):raise ValueError()
        if target.exists() and old.samefile(target):continue
        link=journal/(suffix+'.restore')
        link.unlink(missing_ok=True)
        os.link(old,link)
        os.replace(link,target)
    sync_dir(home)
    retire_rotation(journal)

def retire_rotation(journal):
    # Renaming the journal is the commit point. Never undo a committed change.
    retired=home/('.retired-'+secrets.token_hex(16))
    os.rename(journal,retired)
    sync_dir(home)
    shutil.rmtree(retired,ignore_errors=True)

def recover_changes():
    for p in home.glob('.rotate-*'):recover_rotation(p.name[len('.rotate-'):])
    for p in home.iterdir():
        if re.fullmatch(r'\.(retired-[0-9a-f]{32}|stage-[0-9a-f]{32})',p.name) and not p.is_symlink():
            shutil.rmtree(p,ignore_errors=True)

def commit_rotation(a,changes):
    journal=rotation_path(a)
    if os.path.lexists(journal):raise ValueError('Restart required')
    stage=home/('.stage-'+secrets.token_hex(16))
    stage.mkdir(mode=0o700)
    try:
        for suffix,data in changes.items():
            target=home/(a+'.'+suffix)
            if not stat.S_ISREG(target.lstat().st_mode):raise ValueError()
            os.link(target,stage/(suffix+'.old'))
            save_new(stage/(suffix+'.next'),data)
        sync_dir(stage)
        if not active() or account.get()!=a:raise ValueError()
        os.rename(stage,journal)
        sync_dir(home)
        for suffix in changes:
            os.replace(journal/(suffix+'.next'),home/(a+'.'+suffix))
        sync_dir(journal)
        sync_dir(home)
        retire_rotation(journal)
    except Exception:
        forget()
        recover_rotation(a)
        raise
    finally:
        if stage.exists():shutil.rmtree(stage,ignore_errors=True)

def rotate(a,old,new,folder):
    if len(new)<8 or old==new:raise ValueError()
    current=blob(a)
    k=unlock(current,old,a)
    updated=seal(k,new)
    if unlock(updated,new,a)!=k:raise ValueError()
    rules=rules_path(a);replacement=None
    if os.path.lexists(rules):
        length=rules.lstat().st_size
        if not 44<length<1024:raise ValueError()
        raw=readfile(rules,length);aad=b'RULE4'+a.encode()
        data=cipher(old,raw[:16]).decrypt(raw[16:28],raw[28:],aad)
        salt=os.urandom(28)
        replacement=salt+cipher(new,salt[:16]).encrypt(salt[16:],data,aad)
    target=Path(folder)/(a+'-'+secrets.token_hex(4)+'.wartbackup')
    with target.open('xb') as out:
        out.write(b'WRT3'+bytes.fromhex(a)+updated);out.flush();os.fsync(out.fileno())
    addr,copy=unpack(target)
    if addr!=a or copy!=updated or unlock(copy,new,a)!=k:raise ValueError()
    if not active() or account.get()!=a or blob(a)!=current:raise ValueError()
    opts=read_options(a,k)
    changes={}
    if replacement is not None:
        if cipher(new,replacement[:16]).decrypt(replacement[16:28],replacement[28:],aad)!=data:raise ValueError()
        changes['rules']=replacement
    if opts['touch']:
        opts['touch']=''
        changes['security49']=encode_options(k,opts)
    changes['wart']=updated
    commit_rotation(a,changes)
    return True
def change_password():
    if not active() or not device('WART change wallet password'):return
    if not msg.askyesno('Change password','A verified new backup is required. Older backups still work with the old password. Changing this password does not change your private key. Continue?',default='no'):return
    try:
        a=account.get();old=prompt('Current password')
        if old is None:return
        unlock(blob(a),old,a)
        new=prompt('New password · 8+ characters')
        if new is None:return
        if len(new)<8 or old==new or new!=prompt('Repeat new password'):raise ValueError()
        folder=filedialog.askdirectory(title='Choose an offline folder for the new encrypted backup')
        if not folder or not active():return
        rotate(a,old,new,folder)
    except Exception:
        lock()
        msg.showerror('WART','Password change not confirmed. Check storage and restart to finish recovery. Keep both passwords and your verified backups.');return
    lock()
    msg.showinfo('WART','Password changed. New backup verified. Sign in again.')
def history_rows(data,a):
    for block in data['perBlock']:
        for group in ('rewards','transfers'):
            for tx in block['transactions'].get(group,[]):
                incoming=tx['toAddress'].lower()==a
                if not incoming and tx.get('fromAddress','').lower()!=a:continue
                kind='Reward' if group=='rewards' else 'Received' if incoming else 'Sent'
                yield (block['height'],kind,fmt(units(tx['amount'])),fmt(units(tx.get('fee','0'))),block['confirmations']),tx
def history_view(data,a):
    rows=list(history_rows(data,a))
    if not rows:msg.showinfo('WART','No transactions found.');return
    w=t.Toplevel(root);w.title('Recent activity · '+a[:10]+'…'+a[-8:])
    cols=('Block','Type','WART','Fee (WART)','Confirms')
    tree=ttk.Treeview(w,columns=cols,show='headings',selectmode='browse',height=14)
    for col,width in zip(cols,[105,110,170,145,110]):
        tree.heading(col,text=col);tree.column(col,width=width,anchor='center')
    for i,(values,tx) in enumerate(rows):tree.insert('','end',iid=str(i),values=values)
    details=t.Text(w,height=6,width=76,font=('Menlo',12),wrap='char')
    details.pack(side='bottom',fill='x',padx=12,pady=12)
    def select(e=None):
        if not tree.selection():return
        tx=rows[int(tree.selection()[0])][1]
        details.config(state='normal');details.delete('1.0','end')
        details.insert('end','From   '+tx.get('fromAddress','Mining reward')+'\nTo     '+tx['toAddress']+'\nHash   '+tx['txHash'])
        details.config(state='disabled')
    scroll=ttk.Scrollbar(w,orient='vertical',command=tree.yview);scroll.pack(side='right',fill='y')
    tree.config(yscrollcommand=scroll.set);tree.pack(fill='both',expand=True)
    tree.bind('<<TreeviewSelect>>',select);tree.selection_set('0');select()
def fill_max():
    a,url=account.get(),node.get()
    if pending(a).exists():return check_pending()
    if url not in NODES[:2]:msg.showwarning('Max','Choose a built-in public node.');return
    try:
        amount.set('')
        (lo,hi),(_,total)=wait_network(lambda:(network_fees(),checked(url,a)))
        f=hi
        if fee_mode.get()=='Custom':
            f=units(fee.get().strip())
            if f<hi or f>=1<<54 or f%(1<<max(0,f.bit_length()-11)):
                msg.showwarning('Max','Enter an exactly representable fee of at least '+fmt(hi)+' WART.');return
        if total<=f:msg.showwarning('Max','Balance does not cover the fee.');return
        if fee_mode.get()=='Auto' and guarded(lo,hi,total-f):
            msg.showwarning('Max','Automatic fee exceeds 0.3 WART.');return
        amount.set(fmt(total-f));status.set('Max estimate · fee '+fmt(f)+' WART')
    except Exception:msg.showerror('Max','Check nodes, balance and fee. No payment sent.')

def choose_account(a,data=None,password=None):
    forget()
    reset_payment();invalidate()
    account.set(a)
    if data is not None:authorize(a,data,password)
    draw()
def alias(a):
    try:
        path=home/(a+'.label')
        size=path.lstat().st_size
        if 0<size<=64:
            name=readfile(path,size).decode()
            if name.isprintable() and len(name)<=16:return name
    except Exception:pass
    return ''
def rename_account(a,offset):
    if not active() or account.get()!=a:return
    name=ask.askstring('WART','Local label (16 characters max, unencrypted). No secrets.',initialvalue=alias(a),parent=root)
    if name is None or not active() or account.get()!=a:return
    name=name.strip()
    if len(name)>16 or not name.isprintable():
        msg.showerror('WART','Use up to 16 printable characters');return
    try:
        with tempfile.NamedTemporaryFile(dir=home,delete=False) as out:
            out.write(name.encode());out.flush();os.fsync(out.fileno())
        os.replace(out.name,home/(a+'.label'))
    except OSError:
        msg.showerror('WART','Could not save label');return
    draw('accounts',offset)
def lock():
    forget();reset_payment();invalidate();draw()
def tick():
    if verified and not active():
        session_key[:]=bytes(len(session_key));session_key.clear()
        if root.grab_current() is None:lock()
    elif verified and root.grab_current() is None:
        monitor()
    root.after(1000,tick)
def verify(use_touch=False):
    try:
        a=account.get();data=blob(a);opts=read_options(a)
        p=authenticate(a,opts,'WART unlock local wallet',use_touch)
        if p is None:return
        authorize(a,data,p);draw()
    except Exception:msg.showerror('WART','Check wallet password, local settings and transfer rules.')
def unpack(path):
    if path.suffix.lower()=='.wart':
        return path.stem,readfile(path,76)
    raw=readfile(path,104)
    if raw[:4]!=b'WRT3':raise ValueError()
    return raw[4:28].hex(),raw[28:]
def archive(restore=False,verify_only=False):
    if restore and not device('WART manage encrypted backup'):return
    try:
        if restore:
            path=filedialog.askopenfilename(filetypes=[('WART',('*.wart','*.wartbackup'))])
            if not path:return
            a,data=unpack(Path(path))
        else:a=account.get();data=blob(a)
        p=prompt('Verify backup password')
        if p is None:return
        # Legacy AES-GCM uses address as associated data. Preserve the filename.

        if not re.fullmatch('[0-9a-f]{48}',a):raise ValueError()
        unlock(data,p,a)
        if not restore and not active():return lock()
        if verify_only:
            msg.showinfo('WART','Backup decrypts. Check the derived address. Nothing imported.'+'\n'+a)
            return
        if restore:
            target=home/(a+'.wart')
            if target.exists():
                if blob(a)!=data:raise ValueError()
            else:save_new(target,data)
            choose_account(a)
        else:
            folder=filedialog.askdirectory()
            if not folder:return
            target=Path(folder)/(a+'.wartbackup')
            payload=b'WRT3'+bytes.fromhex(a)+data
            with target.open('xb') as out:
                out.write(payload);out.flush();os.fsync(out.fileno())
            addr,copied=unpack(target)
            if addr!=a or copied!=data:raise ValueError()
            unlock(copied,p,a)
        msg.showinfo('WART','Verified. Store your password separately.')
    except Exception:msg.showerror('WART','Check password, filename or conflict. Existing files are preserved.')
def peers(url):
    url=url.strip().rstrip('/')
    if url in NODES[:2]:return (url,NODES[1] if url==NODES[0] else NODES[0])
    return (url,)
def multi(url,path):
    nodes=peers(url)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(lambda u:rpc(path,endpoint=u),nodes))
def checked(url,a):
    heads=multi(url,'/chain/head')
    h=heads[0]
    if len(heads)!=len(peers(url)):raise ValueError()
    if any(x['height']==h['height'] and x['hash']!=h['hash'] for x in heads):raise ValueError()
    if any(x['synced'] is not True or (x['pinHeight'],x['pinHash'])!=(h['pinHeight'],h['pinHash']) or abs(x['height']-h['height'])>2 for x in heads):raise ValueError()
    vals=multi(url,'/account/'+a+'/balance')
    if len(vals)!=len(heads):raise ValueError()
    n=units(vals[0]['balance'])
    missing=vals[0].get('address') is None
    for x in vals:
        if type(x.get('balanceE8')) is not int or units(x['balance'])!=n or x['balanceE8']!=n:raise ValueError()
        if missing:
            if n!=0 or x.get('address',False) is not None or x.get('accountId',False) is not None:raise ValueError()
        elif not isinstance(x.get('address'),str) or x['address'].lower()!=a:raise ValueError()
    return h,n
def pending(a):return home/(a+'.pending')
def pending_info(a):
    raw=readfile(pending(a),72)
    h=raw[:64].decode()
    if not re.fullmatch('[a-f0-9]{64}',h):raise ValueError()
    return h,int.from_bytes(raw[64:])
def block_hash(height):
    pair=multi(NODES[0],f'/chain/block/{height}/hash')
    x,y=[d['hash'].lower() for d in pair]
    if x!=y or not re.fullmatch('[a-f0-9]{64}',x):raise ValueError()
    return bytes.fromhex(x)
def progress(a,h,pin):
    count=2
    pair=multi(NODES[0],'/transaction/lookup/'+h)
    if pair==[None,None]:return -1
    if len(pair)!=2:raise ValueError()
    first=None
    for d in pair:
        tx=d['transaction']
        if tx['type']!='Transfer' or tx['txHash'].lower()!=h or tx['fromAddress'].lower()!=a:raise ValueError()
        for name in ('confirmations','blockHeight','pinHeight','nonceId','amountE8','feeE8'):
            if type(tx[name]) is not int:raise ValueError()
        count=min(count,tx['confirmations'])
        if count<0 or tx['pinHeight']!=pin or pin<=0:raise ValueError()
        if tx['blockHeight']==0:
            if tx['confirmations']!=0:raise ValueError()
        elif tx['blockHeight']<=pin or tx['confirmations']==0:raise ValueError()
        b=bytes.fromhex(tx['toAddress'])
        if len(b)!=24 or sha(b[:20])[:4]!=b[20:]:raise ValueError()
        n,f=units(tx['amount']),units(tx['fee'])
        if (n,f)!=(tx['amountE8'],tx['feeE8']):raise ValueError()
        fields=(tx['blockHeight'],b,n,f,tx['nonceId'])
        if first is not None and fields!=first:raise ValueError()
        first=fields
    if first[0]:block_hash(first[0])
    digest=sha(block_hash(pin)+struct.pack('>II3xQ',pin,first[4],f)+b[:20]+struct.pack('>Q',n)).hex()
    if digest!=h:raise ValueError()
    return count

def confirmed(a,h,pin):
    count=progress(a,h,pin)
    if count in (0,1):raise ValueError()
    return count==2

def monitor():
    global poll_job,next_poll,receipt
    a=account.get()
    try:
        h,pin=pending_info(a)
    except FileNotFoundError:
        poll_job=None
        return
    except Exception:
        status.set('Unreadable pending record · sending paused')
        return
    key=(a,h,pin)
    if poll_job and poll_job[0]!=key:poll_job=None
    if not poll_job:
        if time.monotonic()<next_poll:return
        q=queue.Queue()
        poll_job=(key,q)
        def fetch():
            try:q.put(progress(*key))
            except Exception:q.put(None)
        threading.Thread(target=fetch,daemon=True).start()
        return
    try:count=poll_job[1].get_nowait()
    except queue.Empty:return
    poll_job=None
    next_poll=time.monotonic()+15
    if not active() or account.get()!=a:return
    if count==2:
        try:
            if pending_info(a)!=(h,pin):return
            pending(a).unlink()
        except Exception:
            status.set('Cannot clear pending record · check manually')
            return
        invalidate()
        if receipt and receipt[0]==h:
            receipt[5]='Confirmed'
        if page in ('overview','receipt'):draw(page)
        if page=='receipt':receipt_status.set('Confirmed · 2/2')
        status.set('Transfer confirmed · 2/2')
        return
    note=('Checking both nodes · retrying' if count is None else
          'Not yet found · do not resend' if count<0 else f'Confirmations · {count}/2')
    status.set(note)
    if page=='receipt':receipt_status.set(note)

def rules_path(a):return home/(a+'.rules')
def configure():
    try:
        if not active():return lock()
        a=account.get()
        text=ask.askstring('WART','Allowed addresses, comma-separated. Blank allows all. Replaces existing rules.',parent=root)
        if text is None:return
        targets=sorted(set(v.strip().lower() for v in text.split(','))) if text.strip() else []
        if len(targets)>8:raise ValueError()
        for v in targets:
            b=bytes.fromhex(v)
            if len(v)!=48 or len(b)!=24 or sha(b[:20])[:4]!=b[20:] or v==a:raise ValueError()
        value=ask.askstring('WART','Maximum per transfer including fee, WART. Blank for unlimited.',parent=root)
        if value is None:return
        cap=units(value.strip()) if value.strip() else None
        if cap==0:raise ValueError()
        desc=('\n'.join(targets) or 'All addresses')+'\n'+'Limit '+(fmt(cap)+' WART' if cap else 'Unlimited')
        if not msg.askyesno('WART',desc,default='no'):return
        if not device('WART change transfer rules'):return
        password=prompt('Current wallet password')
        if password is None:return
        unlock(blob(a),password,a)
        raw=os.urandom(28)
        raw+=cipher(password,raw[:16]).encrypt(raw[16:],json.dumps([targets,cap]).encode(),b'RULE4'+a.encode())
        if not active():return lock()
        with tempfile.NamedTemporaryFile(dir=home,delete=False) as out:
            out.write(raw);out.flush();os.fsync(out.fileno())
        os.replace(out.name,rules_path(a))
        lock();msg.showinfo('WART','Rules saved. Unlock to continue.')
    except Exception:msg.showerror('WART','Not saved. Check password, limit and up to 8 addresses.')
def read_limits(a,password):
    path=rules_path(a)
    if not os.path.lexists(path):return ([],None)
    size=path.lstat().st_size
    if not 44<size<1024:raise ValueError()
    raw=readfile(path,size)
    targets,cap=json.loads(cipher(password,raw[:16]).decrypt(raw[16:28],raw[28:],b'RULE4'+a.encode()))
    return targets,cap
def permitted(a,password,to,total):
    targets,cap=read_limits(a,password) if password is not None else limits
    return (not targets or to in targets) and (cap is None or total<=cap)
def check_pending():
    a=account.get()
    try:
        h,pin=pending_info(a)
        if not re.fullmatch('[a-f0-9]{64}',h):raise ValueError()
    except FileNotFoundError:
        msg.showinfo('WART','No pending local record');return
    except Exception:
        msg.showerror('WART','Invalid record. Transfers paused.');return
    try:
        if not active():return lock()
        count=wait_network(lambda:progress(a,h,pin))
        if count in (0,1):
            show('Confirmations · '+str(count)+'/2',h);return
        ok=count==2
        if not ok:
            heads=wait_network(lambda:multi(NODES[0],'/chain/head'))
            if len(heads)!=2 or not all(x['synced'] is True and x['height']>pin+8300 for x in heads):raise ValueError()
            wait_network(lambda:block_hash(min(x['height'] for x in heads)))
            if not msg.askyesno('WART','Both nodes report missing after expiry. Independently verify nonpayment before clearing. Clear hold?'+'\n'+h,default='no'):return
            if not device('WART release expired hold'):return
        if not active() or pending_info(a)!=(h,pin):raise ValueError()
        pending(a).unlink();reset_payment();invalidate()
        if page=='overview':draw('overview')
        show('Confirmed · 2/2' if ok else 'Hold cleared, payment unverified',h)
    except Exception:
        show('Unverified or inconsistent. Sending paused.',h)
def prompt(title):return ask.askstring('WART',title,show='•',parent=root)
def create(importing=False):
    if importing and not device('WART import account'):return
    try:
        if importing:
            v=prompt('64 hex characters · private key')
            if not v:return
            k=bytes.fromhex(v.strip())
        else:k=os.urandom(32)
        a=address(k)
        p=prompt('New password · 8+ characters, no reset')
        if p is None:return
        if len(p)<8 or p!=prompt('Repeat password'):raise ValueError()
        data=seal(k,p)
        unlock(data,p,a)
        save_new(home/(a+'.wart'),data)
        choose_account(a,data,p)
        msg.showinfo('WART','Choose Backup, then Verify backup and check the address before receiving funds.')
    except Exception:msg.showerror('WART','Check key, duplicate account or password.')
def key():
    a=account.get()
    p=prompt('Wallet password')
    if p is None:return
    return unlock(blob(a),p,a)
def show(title,body,secret=False):
    w=t.Toplevel(root);w.title(title)
    box=t.Text(w,width=70,height=4 if secret else 20,wrap='char',font=('Menlo',13))
    box.pack(padx=20,pady=20);box.insert('1.0',body);box.config(state='disabled')
    if secret:
        w.grab_set();w.after(15000,w.destroy)
        box.bind('<<Copy>>',lambda e:'break')
        box.bind('<Command-c>',lambda e:'break')
        box.focus_set()
        w.bind('<FocusOut>',lambda e:w.after_idle(lambda:w.destroy() if w.winfo_exists() and w.focus_displayof() is None else None))
def backup():
    if not active() or not device('WART reveal private key'):return
    try:
        k=key()
        if k and active():show('Keep private · closes in 15s',k.hex(),True)
    except Exception:msg.showerror('WART','Unlock failed')
def query(history=False):
    a,url=account.get(),node.get()
    invalidate();token=generation
    result=queue.Queue()
    status.set('Loading…')
    def fetch():
        try:
            head,n=checked(url,a)
            body=None
            if history:body=rpc('/account/'+a+'/history/9223372036854775807',endpoint=url)
            result.put((head['height'],(n,body)))
        except Exception:result.put((None,None))
    def poll():
        if token!=generation or not active() or (a,url)!=(account.get(),node.get()):return
        if result.empty():root.after(100,poll);return
        height,data=result.get()
        if not height:
            status.set('Query failed or nodes disagree')
            return
        status.set(('Dual check · ' if len(peers(url))==2 else 'Single node · ')+str(height))
        balance.set(fmt(data[0])+' WART')
        status.set(status.get()+' · '+time.strftime('%H:%M:%S'))
        if history:
            try:history_view(data[1],a)
            except Exception:status.set('Invalid transaction history')
        def stale():
            if generation==token and active():
                invalidate();status.set('Balance expired · Refresh')
        root.after(60000,stale)
    threading.Thread(target=fetch,daemon=True).start()
    poll()
def network_fees():
    fees=[]
    for d in multi(NODES[0],'/transaction/minfee'):
        raw,n=d['16bit'],d['E8']
        if type(raw)!=int or type(n)!=int or not 0<=raw<=65535:raise ValueError()
        decoded=((1024+(raw&1023))<<(raw>>10))>>10
        if not 0<n<1<<54 or n!=decoded or n!=units(d['amount']):raise ValueError()
        fees.append(n)
    if len(fees)!=2:raise ValueError()
    return min(fees),max(fees)
def guarded(low,high,n):
    return high > 30_000_000
def send():
    global receipt,poll_job,next_poll
    sent=False
    reason='Check wallet state'
    try:
        a=account.get();to=dest.get().strip().lower()
        if pending(a).exists():return check_pending()
        if not active():return lock()
        reason='Invalid recipient or checksum'
        b=bytes.fromhex(to)
        if len(to)!=48 or len(b)!=24 or sha(b[:20])[:4]!=b[20:]:raise ValueError()
        reason='Cannot send to the same account'
        if a==to:raise ValueError()
        reason='Enter a positive amount with up to 8 decimals'
        n=units(amount.get().strip())
        if not n:raise ValueError()
        url=node.get()
        if url not in NODES[:2]:
            msg.showwarning('WART','Select a built-in public node to send');return
        auto=fee_mode.get()=='Auto'
        reason='Cannot verify both minimum fees. Try again later.'
        low,minimum=wait_network(network_fees)
        if not active():return lock()
        if auto:
            if guarded(low,minimum,n):
                msg.showwarning('Auto fee paused','Node minimums: '+fmt(low)+' / '+fmt(minimum)+' WART.\nFee exceeds 0.3 WART. Check independently before using Custom.');return
            f=minimum
        else:
            reason='Enter a positive fee with up to 8 decimals'
            f=units(fee.get().strip())
            if not 0<f<1<<54:raise ValueError()
            step=1<<max(0,f.bit_length()-11)
            exact=f-f%step
            if exact<minimum:
                msg.showwarning('Fee too low','Use at least '+fmt(minimum)+' WART to cover the higher minimum. Edit the fee or choose Auto.');return
            if exact!=f:
                if not msg.askyesno('Round fee down?',fmt(f)+' → '+fmt(exact)+' WART',default='no'):return
                f=exact;fee.set(fmt(f))
            if guarded(low,f,n) and not msg.askyesno('High fee','You will pay '+fmt(f)+' WART in fees. Continue?',default='no'):return
        for attempt in range(3):
            details='Beta · irreversible payment\n'+a+'\n→ '+to+'\nAmount '+fmt(n)+' WART\n'+fee_mode.get()+' fee '+fmt(f)+' WART\nTotal '+fmt(n+f)+' WART\nNode minimums '+fmt(low)+' / '+fmt(minimum)+' WART\n'+url
            if not msg.askyesno('Fee changed · confirm again' if attempt else 'Confirm payment',details,default='no'):return
            reason='Nodes unavailable, unsynced or inconsistent'
            head,total=wait_network(lambda:checked(url,a))
            if total<n+f:
                reason='Insufficient balance. Available '+fmt(total)+' / required '+fmt(n+f)+' WART'
                raise ValueError()
            if not active():return lock()
            if options['suffix'] and not confirm_recipient(to,n,f):return
            if not active():return lock()
            password=None
            if options['dual'] or options['reauth']:
                use_touch=False
                if options['touch'] and not options['dual']:
                    use_touch=True
                password=authenticate(a,options,'WART authorize '+fmt(n+f)+' WART to '+to,use_touch)
                if password is None and use_touch and active():
                    if msg.askyesno('Touch ID','Use your wallet password instead?',default='no'):
                        password=prompt('Wallet password')
                if password is None:return
            reason='Check password and transfer rules'
            if not permitted(a,password,to,n+f):
                msg.showerror('WART','Recipient not allowed or total exceeds limit. Not sent.');return
            if not active():return lock()
            reason='Fee recheck failed. Review again.'
            latest=wait_network(network_fees)
            if auto and guarded(*latest,n):
                msg.showwarning('Auto fee paused','Updated fee exceeds 0.3 WART. Nothing sent.');return
            if not auto and latest[1]>f:
                msg.showwarning('Fee changed','New minimum: '+fmt(latest[1])+' WART. Edit your custom fee. Nothing sent.');return
            if not auto or latest[1]==f:break
            password=None
            low,minimum=latest
            f=minimum
            if not active():return lock()
        else:
            msg.showwarning('Fee unstable','Nothing sent. Review again later.');return
        if not active():return lock()
        reason='Wrong password or invalid wallet file'
        k=unlock(blob(a),password,a) if password is not None else bytes(session_key)
        if len(k)!=32 or address(k)!=a:raise ValueError()
        del password
        reason='Local signing failed. Check app integrity'
        try:tx,h=payment(k,to,n,f,head)
        finally:del k
        if not active():return lock()
        reason='Cannot save pending record. Check disk or existing hold'
        save_new(pending(a),h.encode()+head['pinHeight'].to_bytes(8))
        reset_payment();invalidate()
        sent=True
        if wait_network(lambda:rpc('/transaction/add',tx,endpoint=url))['txHash'].lower()!=h:raise ValueError()
        amount.set('')
        next_poll=0;poll_job=None
        receipt=[h,to,n,f,a,'Submitted']
        draw('receipt')
    except Exception:
        if sent:
            if active():
                next_poll=0;poll_job=None
                receipt=[h,to,n,f,a,'Result unknown']
                draw('receipt')
            else:lock()
        else:msg.showerror('WART','Not sent. '+reason)
def brand_fonts():
    import tkinter.font as fonts
    try:
        cf=ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
        ct=ctypes.CDLL('/System/Library/Frameworks/CoreText.framework/CoreText')
        ptr=ctypes.c_void_p
        make=cf.CFURLCreateFromFileSystemRepresentation
        make.argtypes=[ptr,ctypes.c_char_p,ctypes.c_long,ctypes.c_bool];make.restype=ptr
        register=ct.CTFontManagerRegisterFontsForURL
        register.argtypes=[ptr,ctypes.c_uint32,ptr];register.restype=ctypes.c_bool
        cf.CFRelease.argtypes=[ptr];cf.CFRelease.restype=None
        for weight in ('Regular','Bold'):
            path=os.fsencode(base/'brand'/('Montserrat-'+weight+'.ttf'))
            url=make(None,path,len(path),False)
            if url:
                register(url,1,None);cf.CFRelease(url)
        if fonts.Font(family='Montserrat',size=14).actual('family')=='Montserrat':return 'Montserrat'
    except Exception:pass
    return 'Helvetica Neue'
def brand_logo():
    from PIL import Image
    name='circle_negative_yellow.png' if dark else 'circle_yellow.png'
    if name not in logos:
        with Image.open(base/'brand'/name) as im:
            logos[name]=ImageTk.PhotoImage(im.resize((44,44),Image.Resampling.LANCZOS))
    return logos[name]
def switch_theme():
    global dark
    dark=not dark
    with tempfile.NamedTemporaryFile(dir=home,delete=False) as f:
        f.write(b'dark' if dark else b'light')
    os.replace(f.name,home/'appearance')
    draw(page)
def draw(section='overview',offset=None):
    global photo,page,receipt_status
    opened=bool(active())
    page=section if opened or section in ('accounts','backup','add') else 'overview'
    for c in root.winfo_children():c.destroy()
    if not opened or section=='overview' and page=='overview' and getattr(root,'session',None)!=verified:
        balance.set('— WART');status.set('')
    root.session=verified
    bg,fg,title,line,muted,hover,sel,link=('#111214','#E9E9E9','#FFFFFF','#343539','#B6B7BE','#212326','#FDB913','#FDB913') if dark else ('#FFFFFF','#202020','#000000','#E9E9E9','#555555','#F3F4F6','#FDB913','#653E00')
    accent='#FDB913'
    root.configure(bg=bg)
    root.option_add('*selectBackground',accent);root.option_add('*selectForeground','#000000')
    style=ttk.Style(root)
    if style.theme_use()!='clam':style.theme_use('clam')
    for name in ('TEntry','TCombobox'):
        style.configure(name,fieldbackground=bg,foreground=title,background=hover,bordercolor=line,lightcolor=bg,darkcolor=bg,arrowcolor=link,insertcolor=title,selectbackground=accent,selectforeground="#000000",padding=8)
        style.map(name,fieldbackground=[('readonly',bg)],foreground=[('readonly',title)],bordercolor=[('focus',accent)])
    root.option_add('*TCombobox*Listbox.background',bg)
    root.option_add('*TCombobox*Listbox.foreground',fg)
    def frame(parent,side='top',x=0,y=0,color=None,fill='x',expand=False):
        f=t.Frame(parent,bg=color or bg)
        f.pack(side=side,padx=x,pady=y,fill=fill,expand=expand)
        return f
    def label(p,text,size=14,color=None,bold=False,side='top',y=0,mono=False,var=None):
        item=t.Label(p,text=text,textvariable=var,bg=p['bg'],fg=color or fg,font=('Menlo' if mono else family,size,'bold' if bold else 'normal'),anchor='w',justify='left',bd=0,padx=0,pady=0)
        item.pack(side=side,anchor='w',pady=y)
        return item
    def button(p,text,fn,kind='plain',side='left',icon=None):
        from PIL import Image,ImageDraw
        mode='D' if dark else 'L'
        key='Wallet'+mode+kind+'.TButton'
        main=kind in ('main','current')
        ink='#141414' if main else fg
        if key not in logos:
            colors=(accent,'#FFD15B','#E79300') if main else ((hover,line,line) if kind=='soft' else (bg,hover,line))
            imgs=[]
            for shade in colors:
                im=Image.new('RGBA',(96,96))
                ImageDraw.Draw(im).rounded_rectangle((0,0,95,95),radius=30,fill=shade)
                imgs.append(ImageTk.PhotoImage(im.resize((32,32),Image.Resampling.LANCZOS)))
            logos[key]=imgs
            style.element_create(key+'shape','image',imgs[0],('pressed',imgs[2]),('active',imgs[1]),border=12,sticky='nsew')
            style.layout(key,[(key+'shape',{'sticky':'nsew','children':[('Button.focus',{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})]})])
            style.configure(key,foreground=ink,background=bg,anchor='w' if side=='top' else 'center',font=(family,13,'bold' if main else 'normal'),padding=(13,9),focuscolor=muted)
            style.map(key,foreground=[('active',ink)])
        extra={}
        if icon:
            im=Image.new('RGBA',(80,80));pen=ImageDraw.Draw(im)
            def lineart(*pts):pen.line(pts,fill=ink,width=6,joint='curve')
            if icon=='overview':
                for x in (6,45):
                    for y in (6,45):pen.rounded_rectangle((x,y,x+28,y+28),6,outline=ink,width=6)
            elif icon=='send':
                lineart(9,68,68,9);lineart(19,9,68,9,68,58)
            elif icon=='accounts':
                pen.ellipse((23,5,57,39),outline=ink,width=6);pen.arc((7,44,73,101),180,360,fill=ink,width=6)
            elif icon=='backup':
                pen.rounded_rectangle((6,29,74,71),7,outline=ink,width=6);lineart(12,18,68,18);lineart(19,6,61,6);lineart(29,45,51,45)
            else:
                lineart(40,5,70,16,68,46,58,62,40,75,22,62,12,46,10,16,40,5);lineart(25,37,36,48,55,28)
            picture=ImageTk.PhotoImage(im.resize((19,19),Image.Resampling.LANCZOS))
            extra=dict(image=picture,compound='left');text='   '+text
        b=ttk.Button(p,text=text,command=fn,style=key,cursor='pointinghand',**extra)
        if icon:b.icon=picture
        b.pack(side=side,fill='x' if side=='top' else 'none',padx=0 if side=='top' else 3,pady=3)
    def hero(caption,value,detail,variable=None):
        import math
        h=132 if variable else 126
        c=t.Canvas(content,height=h,width=1,highlightthickness=0,bg=bg)
        c.pack(fill='x',pady=(10,7))
        def paint(event=None):
            w=c.winfo_width()
            if w<100:return
            c.delete('all')
            c.create_line(19,h/2,w-19,h/2,width=h,fill='#191A1D')
            c.create_rectangle(0,18,w,h-18,outline='',fill='#191A1D')
            for x in (18,w-18):
                for y in (18,h-18):c.create_oval(x-18,y-18,x+18,y+18,fill='#191A1D',outline='')
            for j in range(32):
                pts=[]
                for i in range(81):
                    u=i/80
                    pts.extend((w*(.55+.45*u),h*(.98-.018*j-.36*u+.13*math.sin(7*u+j*.085))))
                rgb=(95+j*5,62+4*j,18+int(.8*j))
                c.create_line(*pts,fill='#%02x%02x%02x'%rgb,width=1.3,smooth=True)
            c.create_text(24,25,anchor='w',text=caption,fill=accent,font=(family,13,'bold'))
            text=variable.get() if variable else value
            c.create_text(23,h//2,anchor='w',text=text,fill='white',font=(family,29 if len(text)<17 else 20,'bold'))
            c.create_text(24,h-24,anchor='w',text=detail,fill='#D1D2D4',font=(family,12))
        c.bind('<Configure>',paint)
        if variable is not None:
            trace=variable.trace_add('write',lambda *_:paint())
            c.bind('<Destroy>',lambda e:variable.trace_remove('write',trace))
    def rule(p):t.Frame(p,bg=line,height=1).pack(fill='x')
    top=frame(root,x=22,y=7)
    t.Label(top,image=brand_logo(),bg=bg,bd=0).pack(side='left',padx=(0,10))
    label(top,'Warthog Wallet   ',19,title,True,'left')
    chip=frame(top,'left',color=hover,fill='none')
    label(chip,'  BETA 5.1.1  ',11,muted,True,y=5)
    if opened:button(top,'Lock',lock,'soft','right')
    button(top,'Light mode' if dark else 'Dark mode',switch_theme,'plain','right')
    rule(root)
    bottom=frame(root,'bottom',22,6)
    label(bottom,'Unofficial beta  ·  Avoid storing large balances',13,'#F0B67E' if dark else '#96551E',side='left')
    label(bottom,'',13,link,side='right',var=status)
    t.Frame(root,bg=line,height=1).pack(side='bottom',fill='x')
    body=frame(root,fill='both',expand=True)
    rail=frame(body,'left',fill='y');rail.configure(width=240);rail.pack_propagate(False)
    t.Frame(body,bg=line,width=1).pack(side='left',fill='y')
    nav=frame(rail,x=14,y=8)
    content=frame(body,x=30,y=6,fill='both',expand=True)
    pages={'receipt':'Transfer details','add':'Add account','overview':'Overview','send':'Send WART','accounts':'Accounts','backup':'Backup & restore','security':'Security'}
    for heading,items in [('WALLET',['overview','send']),('MANAGE',['accounts','backup','security'])]:
        label(nav,'   '+heading,12,muted,True,y=(20,7))
        for name in items:
            button(nav,pages[name],lambda n=name:navigate(n),'current' if page==name else 'nav','top',name)
    button(frame(rail,x=14,y=16),'+ Add account',lambda:draw('add'),'soft','top')
    def navigate(name):
        if name in ('send','security') and not active():
            status.set('Unlock your wallet first');return
        draw(name)
    aside=frame(rail,'bottom',20,22)
    label(aside,'Idle lock  ·  '+str(options['minutes'])+' min' if opened else 'Locked',13,link,True)
    label(aside,'WART  /  Legacy Mainnet',12,muted,y=(5,0))
    heading=frame(content,y=(3,6))
    label(heading,pages[page] if account.get() else (pages[page] if page=='backup' else 'Welcome'),27,title,True,'left')
    if opened and page not in ('overview','accounts'):label(heading,'WART   /   MAINNET',11,muted,True,'right',y=9)
    def field(caption,v,combo=False):
        label(content,caption,13,muted,True,y=(13,5))
        item=ttk.Combobox(content,values=(*NODES,*custom),state='readonly',textvariable=v,font=('Menlo',13)) if combo else ttk.Entry(content,textvariable=v,font=('Menlo',13))
        item.pack(fill='x')
        if combo:item.bind('<<ComboboxSelected>>',lambda e:select_url(v.get()))
    def note(text):
        box=frame(content,y=8,color=hover)
        t.Frame(box,width=4,bg=accent).pack(side='left',fill='y')
        label(frame(box,x=12,y=10,color=hover),text,13,fg).configure(wraplength=510)
    def action(text,caption,cmd):
        row=frame(content,y=10)
        button(row,text,cmd,'soft','right')
        label(row,caption,14,fg,y=7).configure(wraplength=360)
        rule(content)
    a=account.get()
    if page=='backup':
        note('Store backups and passwords separately. Verification checks the address without importing it.')
        if opened:action('Backup','Save an encrypted account copy',archive)
        action('Verify backup','Check decryption and derived address',lambda:archive(True,True))
        action('Restore','Restore a .wart or .wartbackup file',lambda:archive(True))
        return
    if page=='accounts' and a:
        names=accounts()
        if offset is None:offset=names.index(a)//4*4 if a in names else 0
        button(heading,'+ Add account',lambda:draw('add'),'main','right')
        note('Back up each account separately. Switching locks the previous account and clears the transfer form.')
        for index,v in enumerate(names[offset:offset+4],offset+1):
            selected=v==a
            row=frame(content,y=3,color=hover if selected else bg)
            inner=frame(row,x=12,y=5,color=row['bg'])
            if selected and opened:
                button(inner,'Rename',lambda:rename_account(a,offset),'plain','right')
                button(inner,'Open',lambda:draw(),'main','right')
            elif selected:button(inner,'Unlock',verify,'main','right')
            else:button(inner,'Switch',lambda addr=v:choose_account(addr),'soft','right')
            title_text=alias(v) or 'Account '+v[:6]
            label(inner,title_text+('   ·   Current' if selected else ''),14,title,True)
            label(inner,v[:12]+'…'+v[-12:],13,muted,mono=True,y=(4,0))
        footer=frame(content,y=10)
        label(footer,str(offset+1)+'–'+str(min(offset+4,len(names)))+' / '+str(len(names)),13,muted,side='left',y=10)
        if offset+4<len(names):button(footer,'Next',lambda:draw('accounts',offset+4),'soft','right')
        if offset:button(footer,'Previous',lambda:draw('accounts',offset-4),'soft','right')
        return
    if page=='add' or not a:
        if a:note('Each account has its own key and password. Existing accounts are kept. Back up each account separately.')
        if not a:hero('WART    /    MAINNET','Set up your wallet','Keys are encrypted on this Mac')
        action('Create wallet','Generate a new address and password',create)
        action('Import key','Use a 64-character hexadecimal key',lambda:create(True))
        action('Restore','Restore an encrypted local backup',lambda:archive(True))
        if a:button(frame(content),'Back to accounts',lambda:draw('accounts'),'plain')
        return
    if page=='overview':
        if not opened and page=='overview':
            hero('WART    /    MAINNET','Wallet locked','Unlock this account to continue')
        names=accounts()
        compact=opened and page=='overview'
        if not compact:label(content,'Current account',13,muted,True,y=(12,5))
        combo=ttk.Combobox(heading if compact else content,width=25,values=[(alias(v)[:6]+'  '+v[:4]+'…'+v[-6:]) if alias(v) else v[:10]+'…'+v[-10:] for v in names],state='readonly',font=('Menlo',14))
        if a in names:combo.current(names.index(a))
        combo.pack(side='right' if compact else 'top',fill='x')
        def select(event):
            choose_account(names[combo.current()])
        combo.bind('<<ComboboxSelected>>',select)
        if not opened:
            note('Unlock to view balance and receive funds.')
            row=frame(content)
            button(row,'Wallet password',verify,'main')
            try:opts=read_options(a)
            except Exception:return
            if opts['touch'] and not opts['dual']:button(row,'Touch ID',lambda:verify(True),'soft')
            return
    if page=='receipt':
        h,to,n,f,owner,state=receipt
        if owner!=a:return lock()
        hero(state.upper(),fmt(n)+' WART','Network fee  '+fmt(f)+' WART    ·    Total  '+fmt(n+f)+' WART')
        receipt_status=t.StringVar(value='Confirmed · 2/2' if state=='Confirmed' else 'Waiting for both nodes · do not resend')
        label(content,'',16,link,True,y=12,var=receipt_status)
        label(content,'Recipient',13,muted,True,y=(12,5))
        label(content,to,13,fg,mono=True)
        label(content,'Transaction ID',13,muted,True,y=(18,5))
        label(content,h[:32]+'\n'+h[32:],14,fg,mono=True)
        def copy_id():
            if not active():return lock()
            root.clipboard_clear();root.clipboard_append(h);status.set('Transaction ID copied')
        row=frame(content,y=20)
        button(row,'Done',lambda:draw('overview'),'main')
        button(row,'Copy transaction ID',copy_id,'soft')
        return
    if page=='security':
        note('Rules apply on this Mac only. Stop screen sharing before revealing a key.')
        action('Transfer rules','Optional whitelist and transfer limit',configure)
        action('View key','Visible for 15 seconds. Do not capture.',backup)
        action('Change password','Re-encrypt this account and its rules',change_password)
        action('Security settings','Touch ID, transfer checks and auto-lock',login_settings)
        return
    if page=='send':
        source=frame(content,y=(4,2),color=hover)
        label(frame(source,x=14,y=7,color=hover),'From  '+a,13,title,mono=True)
        field('Recipient',dest)
        label(content,'Amount  ·  WART',13,muted,True,y=(9,2))
        amountrow=frame(content)
        button(amountrow,'Max',fill_max,'soft','right')
        ttk.Entry(amountrow,textvariable=amount,font=('Menlo',13)).pack(fill='x',expand=True)
        label(content,'Network fee  ·  WART',13,muted,True,y=(10,3))
        costs=frame(content)
        selector=ttk.Combobox(costs,values=('Auto','Custom'),width=9,state='readonly',textvariable=fee_mode)
        selector.pack(side='left',padx=(0,8))
        def mode_changed(event=None):
            for widget in costs.winfo_children()[1:]:widget.destroy()
            if fee_mode.get()=='Custom':
                ttk.Entry(costs,textvariable=fee,font=('Menlo',13)).pack(fill='x',expand=True)
            else:label(costs,'Higher of two minimums · checked at review',12,muted,y=6)
        selector.bind('<<ComboboxSelected>>',mode_changed)
        mode_changed()
        def preview():
            result=toplevel_result
            result.set('Checking…')
            q=queue.Queue()
            def worker():
                try:
                    lo,hi=network_fees()
                    q.put('Minimums: '+fmt(lo)+' / '+fmt(hi)+' WART')
                except Exception:q.put('Fee check unavailable')
            def poll():
                if q.empty():costs.after(100,poll);return
                result.set(q.get())
            threading.Thread(target=worker,daemon=True).start();poll()
        toplevel_result=t.StringVar(value='Check the fee before sending.')
        previewrow=frame(content)
        button(previewrow,'Check fee',preview,'soft','right')
        label(previewrow,'',12,muted,y=5,var=toplevel_result)
        field('Node',node,True)
        actions=frame(content,y=7)
        button(actions,'Review & send',send,'main')
        button(actions,'Check pending',check_pending,'soft')
        button(actions,'Transfer rules',configure)
        label(content,'Check the full address independently. Transfers are irreversible.',12,muted)
        return
    hero('ACCOUNT BALANCE','','Refresh to check the on-chain balance',balance)
    ops=frame(content,y=(2,5))
    if pending(a).exists():
        button(ops,'Pending',lambda:draw('receipt') if receipt and receipt[4]==a else check_pending(),'main')
    else:button(ops,'Send WART',lambda:navigate('send'),'main')
    button(ops,'Refresh balance',query,'soft')
    button(ops,'History',lambda:query(True),'soft')
    rule(content)
    row=frame(content,y=3)
    photo=ImageTk.PhotoImage(qrcode.make(a,box_size=4).get_image().convert('RGB'))
    t.Label(row,image=photo,bg='white',bd=0).pack(side='right')
    label(row,'Receive address',15,title,True,y=(14,8))
    label(row,a,13,fg,mono=True)
    def copy():
        if not active():return lock()
        root.clipboard_clear();root.clipboard_append(a);status.set('Address copied')
    button(frame(row,y=9),'Copy address',copy,'soft')
    rule(content)
    field('Node',node,True)
    info=frame(content,y=2)
    button(info,'+ Custom node',node_editor,'soft','right')
    label(info,'Both public nodes see your address.' if node.get() in NODES[:2] else 'Single node · Queries only',12,muted,y=7)
def accounts():return sorted(p.stem for p in home.glob('*.wart') if re.fullmatch('[a-f0-9]{48}',p.stem))
if __name__=='__main__':
    if '--test' in sys.argv:
        temp=tempfile.TemporaryDirectory();home=Path(temp.name)
    if getattr(sys,'frozen',False):
        bundle=Path(sys.executable).parents[2]
        if subprocess.run(['/usr/bin/codesign','--verify','--strict',str(bundle)],env={'PATH':'/usr/bin'}).returncode:
            if '--check-install' in sys.argv:
                sys.exit('Integrity check failed')
            msg.showerror('WART','Integrity check failed. Replace Wart.app with a freshly extracted, verified release ZIP. Keep your wallet files.');sys.exit(1)
    if '--check-install' in sys.argv:
        if not getattr(sys,'frozen',False):
            sys.exit('Run this check from the packaged app')
        print('Wart 5.1.1 startup integrity check passed')
        sys.exit(0)
    home.mkdir(parents=True,exist_ok=True)
    if home.is_symlink() or home.stat().st_uid!=os.getuid():raise PermissionError()
    home.chmod(0o700)
    import fcntl
    instance=os.open(home,os.O_RDONLY)
    try:fcntl.flock(instance,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        msg.showinfo('WART','Wallet already open');sys.exit()
    try:recover_changes()
    except Exception:
        msg.showerror('WART','Could not recover a password change. Check free space and file permissions, then restart. Keep all wallet files.');sys.exit(1)
    root=t.Tk();root.title('WART   •   Beta 5.1.1');root.geometry('1030x780');root.minsize(940,740)
    for event in ('<KeyPress>','<ButtonPress>','<MouseWheel>'):
        root.bind_all(event,interact,add='+')
    family=brand_fonts();logos={}
    dark=(home/'appearance').is_file() and (home/'appearance').read_bytes()==b'dark'
    custom,selected=load_nodes()
    account,node,balance,status,dest,amount,fee=[t.StringVar(value=x) for x in [(accounts() or [''])[0],selected,'','','','','']]
    fee_mode=t.StringVar(value='Auto')
    node.trace_add("write",lambda *_:invalidate())
    draw()
    tick()
    if '--test' in sys.argv:
        print('Font',family);assert family=='Montserrat'
        k=os.urandom(32);a=address(k);data=seal(k,'temporary test')
        save_new(home/(a+'.wart'),data);account.set(a);authorize(a,data,'temporary test')
        for _ in range(5):
            other=os.urandom(32);addr=address(other)
            save_new(home/(addr+'.wart'),seal(other,'another test password'))
        assert len(accounts())==6
        receipt=['ab'*32,addr,100000000,1000,a,'Submitted']
        heights={}
        for dark in (False,True):
            for section in ('overview','send','security','backup','accounts','add','receipt'):
                draw(section);root.update()
                assert active(),section
                heights[('dark' if dark else 'light',section)]=root.winfo_reqheight()
        print('Window heights',heights,flush=True)
        assert max(heights.values())<=740,heights
        draw('overview');root.update()
        node_editor();root.update();root.grab_current().destroy()
        select_url('https://test.invalid:3001');root.update()
        assert load_nodes()==(['https://test.invalid:3001'],'https://test.invalid:3001')
        select_url(node.get(),True);root.update();assert load_nodes()==([],NODES[0])
        draw('accounts',4);root.update()
        switch_theme();root.update()
        dest.set(a);amount.set('45');fee.set('1')
        choose_account(addr);root.update()
        assert not active() and not dest.get() and not amount.get() and fee.get()=='' and fee_mode.get()=='Auto'
        assert unlock(blob(addr),'another test password',addr)==other
        assert unlock(blob(a),'temporary test',a)==k
        assert payment(k,address(os.urandom(32)),100,1,dict(pinHeight=32,pinHash='00'*32))[0]['signature65']
        subprocess.run([str(base/'Verify'),'--check'],check=True)
        lock();root.update();assert not active();root.destroy()
    else:
        try:root.mainloop()
        finally:forget()
