import sys,os,tempfile,importlib.util
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(".").resolve()))
import wallet as w
with tempfile.TemporaryDirectory() as td:
 w.home=Path(td)
 k=os.urandom(32);a=w.address(k);p=os.urandom(16).hex();b=w.seal(k,p);f=w.home/(a+'.wart')
 w.save_new(f,b);assert w.unlock(w.blob(a),p,a)==k
 to=w.address(os.urandom(32))
 w.fee_mode=Mock(get=Mock(return_value='Auto'))
 w.balance=Mock();w.status=Mock();w.account,w.dest,w.amount,w.fee,w.node=[Mock(get=Mock(return_value=v)) for v in (a,to,'1','0.00001000',w.NODES[0])]
 w.device=lambda *_:True;w.en=True;w.msg=Mock();w.show=Mock();w.prompt=lambda *_:p;w.draw=Mock();w.authorize(a,b,p)
 assert w.active()
 f.write_bytes(b[:-1]+bytes([b[-1]^1]));assert not w.active()
 f.write_bytes(b);folder=w.home/'export';folder.mkdir();w.filedialog.askdirectory=lambda:str(folder)
 w.archive();backup=folder/(a+'.wartbackup');backup=backup.rename(folder/'renamed.wartbackup');assert w.unpack(backup)==(a,b)
 w.filedialog.askopenfilename=lambda **kwargs:str(backup)
 w.home=w.home/'restore';w.home.mkdir();w.archive(True,True);assert not w.accounts();w.archive(True);assert w.blob(a)==b
 print('encrypted wallet, tamper, backup and recovery OK')
 head=dict(pinHeight=32,height=48,pinHash='aa'*32,synced=True,hash='22'*32)
 txs=[];conflict=True;confirmed=False
 def rpc(path,obj=None,endpoint=None):
  if path.endswith('minfee'):return {'16bit':10192,'E8':1000,'amount':'0.00001000'}
  if path.endswith('balance'):
   n=3+int(conflict and endpoint==w.NODES[1]);return dict(balance=str(n),balanceE8=n*10**8,address=a)
  if path.endswith('head'):return head
  if 'lookup' in path:
   if not confirmed:raise TimeoutError()
   info=dict(txs[0],type='Transfer',txHash=path.split('/')[-1],fromAddress=a,confirmations=2,toAddress=to,blockHeight=50,amountE8=10**8,feeE8=1000)
   if endpoint==w.NODES[1]:info.update(change)
   return dict(transaction=info)
  if path.endswith('/hash'):
   return dict(hash='bb'*32 if fork and endpoint==w.NODES[1] else head['pinHash'])
  assert path=='/transaction/add';txs.append(obj);raise TimeoutError()
 w.wait_network=lambda fn:fn();w.root=None
 answers=iter([to,"1.00001000"])
 w.ask.askstring=lambda *args,**kwargs:next(answers)
 w.authorize(a,b,p);w.configure()
 opts=w.read_options(a,k);opts.update(dual=True,suffix=True);w.write_options(a,k,opts);w.authorize(a,b,p)
 assert w.permitted(a,p,to,100001000) and not w.permitted(a,p,to,100001001)
 assert not w.permitted(a,p,a,1)
 raw=w.rules_path(a).read_bytes()
 w.rules_path(a).write_bytes(raw[:-1]+bytes([raw[-1]^1]))
 from cryptography.exceptions import InvalidTag
 try:w.permitted(a,p,to,1);raise AssertionError()
 except InvalidTag:pass
 w.rules_path(a).write_bytes(raw)
 print('limit, fee, whitelist, integrity OK')
 w.rpc=rpc;w.send();assert not txs
 conflict=False;w.wait_network=lambda fn:fn();w.root=None;w.ask.askstring=lambda *args,**kwargs:to[-8:]
 w.device=lambda *_:False
 w.send();assert not txs and not w.pending(a).exists()
 w.device=lambda *_:True
 w.ask.askstring=lambda *args,**kwargs:'invalid'
 w.send();assert not txs
 w.ask.askstring=lambda *args,**kwargs:to[-8:]
 original=w.network_fees
 w.network_fees=Mock(side_effect=[(1000,1000),(1100,1100)])
 w.send();assert not txs and not w.pending(a).exists()
 w.network_fees=lambda:(1000,30000001)
 w.send();assert not txs
 w.fee_mode.get.return_value='Custom'
 w.send();assert not txs
 w.network_fees=original
 w.fee_mode.get.return_value='Auto'
 w.send();assert len(txs)==1 and w.pending(a).exists() and txs[0]['fee']=='0.00001000'
 w.verified=None;w.authorize(a,w.blob(a),p);w.send();assert len(txs)==1 and w.pending(a).exists()
 confirmed=True;fork=False
 for change in [dict(blockHeight=51),dict(nonceId=0,feeE8=2000,fee='0.00002000'),dict(confirmations=1),dict(toAddress=a),dict(amountE8=1)]:
  w.check_pending();assert w.pending(a).exists()
 change={};fork=True
 w.check_pending();assert w.pending(a).exists()
 fork=False;w.check_pending();assert not w.pending(a).exists()
 print('conflict, timeout, persisted hold, confirmations OK')
