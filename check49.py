import wallet as w
from pathlib import Path
from unittest.mock import Mock
import tempfile,os,time
from types import SimpleNamespace
with tempfile.TemporaryDirectory() as tmp:
 w.home=Path(tmp)
 k=os.urandom(32);a=w.address(k);to=w.address(os.urandom(32));pw="A8g!1234"
 for name in ('account','dest','amount','fee','fee_mode','node','status','balance'):
  setattr(w,name,Mock())
 w.account.get.return_value=a;w.dest.get.return_value=to;w.amount.get.return_value='1'
 w.fee_mode.get.return_value='Auto';w.node.get.return_value=w.NODES[0]
 data=w.seal(k,pw);w.save_new(w.home/(a+'.wart'),data)
 w.root=Mock();w.draw=Mock();w.show=Mock();w.wait_network=lambda f:f()
 w.msg=Mock();w.msg.askyesno.return_value=True
 w.checked=lambda *_:({'pinHeight':32,'pinHash':'aa'*32},300000000)
 w.network_fees=lambda:(1000,1000)
 w.device=Mock(return_value=True);w.prompt=Mock(return_value=pw)
 def rpc(path,tx,**kwargs):return {'txHash':w.pending(a).read_bytes()[:64].decode()}
 w.rpc=Mock(side_effect=rpc)
 w.verify()
 assert w.active() and w.verified[2]-time.monotonic()>895 and w.session_key==k
 w.prompt.reset_mock();w.send();w.prompt.assert_not_called();w.device.assert_not_called()
 w.rpc.assert_called_once();w.pending(a).unlink()
 w.lock();assert not w.session_key and not w.active()
 for minute,dual in [(2,False),(5,True),(15,False)]:
  opts=w.read_options(a,k);opts.update(minutes=minute,dual=dual,reauth=True)
  w.write_options(a,k,opts);w.device.reset_mock();w.verify()
  assert w.active() and not w.session_key and 0<minute*60-(w.verified[2]-time.monotonic())<2
  w.rpc.reset_mock();w.prompt.reset_mock();w.send();w.rpc.assert_called_once()
  assert w.device.call_count==2*int(dual) and w.prompt.call_count==1
  w.pending(a).unlink();w.lock()
 opts.update(dual=False,reauth=False,suffix=True)
 w.write_options(a,k,opts);w.verify();w.ask.askstring=Mock(return_value='bad');w.rpc.reset_mock()
 w.send();w.rpc.assert_not_called()
 opts['suffix']=False;w.write_options(a,k,opts)
 assert not w.active()
 w.verify();w.ask.askstring.side_effect=[to,'0.5'];w.configure();assert not w.active()
 w.verify();w.send();w.rpc.assert_not_called()
 assert w.permitted(a,None,to,100) and not w.permitted(a,None,a,100)
 w.time.monotonic=Mock(return_value=w.verified[2]+1)
 assert not w.active()
 w.lock();assert not w.session_key
 print('PASS: 8-character password, quick send, verification, dual, timeout, suffix, encrypted cap and whitelist, session clearing')
for fee in (1_000_448, 29_999_999, 30_000_000):
 assert not w.guarded(1, fee, 1)
assert w.guarded(30_000_001, 30_000_001, 10**10)
print('PASS: automatic and custom fee threshold')
