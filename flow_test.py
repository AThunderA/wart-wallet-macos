from pathlib import Path
from unittest.mock import Mock
import os,tempfile,queue,time
import wallet as w
with tempfile.TemporaryDirectory() as folder:
 w.home=Path(folder)
 k=os.urandom(32);a=w.address(k);to=w.address(os.urandom(32));p='offline test'
 for name,value in dict(account=a,dest=to,amount='1',fee='',fee_mode='Auto',node=w.NODES[0],status='',balance='').items():
  setattr(w,name,Mock(get=Mock(return_value=value)))
 w.root=Mock();w.msg=Mock();w.draw=Mock();w.wait_network=lambda job:job()
 b=w.seal(k,p);w.save_new(w.home/(a+'.wart'),b)
 w.authorize(a,b,p)
 deadline=w.verified[2];w.interact();assert w.verified[2]>deadline
 w.checked=lambda *_:({'pinHeight':32,'pinHash':'aa'*32},300000000)
 w.network_fees=Mock(side_effect=[(1000,1000),(2000,2000)]);w.msg.askyesno.side_effect=[True,False]
 w.rpc=Mock(side_effect=lambda *args,**kw:{'txHash':w.pending_info(a)[0]})
 w.send();assert w.msg.askyesno.call_count==2 and not w.pending(a).exists() and not w.rpc.called
 w.msg.askyesno.side_effect=[True,True];w.network_fees=Mock(side_effect=[(1000,1000),(2000,2000),(2000,2000)])
 w.send();assert w.rpc.call_count==1 and w.receipt[3]==2000
 h,pin=w.pending_info(a);w.page='receipt';w.receipt_status=Mock()
 for count in [None,-1,0,1,2]:
  q=queue.Queue();q.put(count);w.poll_job=((a,h,pin),q);w.monitor()
  assert w.pending(a).exists()==(count!=2)
 assert w.receipt[5]=='Confirmed'
 w.verified=(a,w.verified[1],time.monotonic()-1,w.verified[3],w.verified[4]);w.interact();assert not w.active()
 w.forget();assert w.receipt is None and not w.session_key
 print('PASS: idle expiry, changed fee cancel/reapprove, one broadcast, pending retention and 2/2')
