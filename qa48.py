from pathlib import Path
import os,tempfile,time
import wallet as w
from unittest.mock import Mock
from cryptography.exceptions import InvalidTag
with tempfile.TemporaryDirectory() as d:
 w.home=Path(d);w.root=w.t.Tk();w.root.withdraw();w.root.update()
 for name in ('account','amount','fee_mode','fee','balance','status','dest','node'):
  setattr(w,name,w.t.StringVar())
 k=os.urandom(32);a=w.address(k);other=w.address(os.urandom(32))
 old=os.urandom(16).hex();new=os.urandom(16).hex()
 b=w.seal(k,old);w.save_new(w.home/(a+'.wart'),b)
 w.account.set(a);w.node.set(w.NODES[0]);w.authorize(a,b,old)
 w.draw=Mock();w.msg=Mock();w.device=lambda *_:True;w.prompt=lambda *_:old
 w.ask.askstring=Mock(side_effect=[other,'4'])
 w.configure();w.authorize(a,b,old)
 try:w.rotate(a,old,new,w.home/'missing');raise AssertionError()
 except FileNotFoundError:pass
 assert w.blob(a)==b
 assert w.rotate(a,old,new,w.home)
 assert w.unlock(w.blob(a),new,a)==k
 try:w.unlock(w.blob(a),old,a);raise AssertionError()
 except InvalidTag:pass
 assert w.permitted(a,new,other,400000000) and not w.permitted(a,new,other,400000001) and not w.permitted(a,new,a,1)
 addr,data=w.unpack(next(w.home.glob('*.wartbackup')))
 assert w.unlock(data,new,addr)==k
 print('password, backup, blocked write, encrypted rules OK')
 w.authorize(a,w.blob(a),new)
 w.checked=lambda *_:({'height':10},300000000);w.network_fees=lambda:(1000448,1000448)
 w.fee_mode.set('Auto');w.fill_max();assert w.amount.get()=='2.98999552'
 w.fee_mode.set('Custom');w.fee.set('0.01572864');w.fill_max()
 assert w.amount.get()=='2.98427136',w.amount.get()
 w.dest.set(other);w.draw=Mock();w.lock()
 assert not w.amount.get() and not w.fee.get() and not w.dest.get() and w.fee_mode.get()=='Auto'
 w.authorize(a,w.blob(a),new);w.balance.set('3 WART')
 w.checked=Mock(side_effect=TimeoutError);w.query()
 for _ in range(20):w.root.update();time.sleep(.01)
 assert w.balance.get()=='— WART' and 'failed' in w.status.get()
 print('Max auto/custom, lock reset, stale balance OK')
 item=dict(amount='1',txHash='00'*32,toAddress=a)
 body=dict(perBlock=[dict(height=80,confirmations=2,transactions=dict(rewards=[item],transfers=[dict(item,fromAddress=other),dict(item,fromAddress=a,toAddress=other)]))])
 assert [v[0][1] for v in w.history_rows(body,a)]==['Reward','Received','Sent']
 w.history_view(body,a);w.root.update();w.root.destroy()
 print('history UI and categories OK')
