import tempfile,os
from pathlib import Path
from unittest.mock import Mock
import wallet as w
with tempfile.TemporaryDirectory() as td:
 w.home=Path(td);w.en=True;w.device=lambda *_:True;w.msg=Mock();w.draw=Mock();w.root=None
 for name in ('fee_mode','account','amount','balance','fee','status','dest'):
  setattr(w,name,Mock())
 w.account.set.side_effect=lambda x:setattr(w.account.get,'return_value',x)
 p='example only password'
 w.prompt=lambda *_:p
 w.create();assert len(w.accounts())==1
 a=w.accounts()[0];saved=w.blob(a)
 k=os.urandom(32);b=w.address(k)
 w.prompt=lambda v:k.hex() if 'private key' in v else p
 w.create(True);assert len(w.accounts())==2
 old=w.blob(b);w.create(True);assert w.blob(b)==old and w.blob(a)==saved
 assert w.unlock(old,p,b)==k
 w.account.get.return_value=b;w.ask.askstring=lambda *args,**kwargs:'Mining'
 w.rename_account(b,0);assert w.alias(b)=='Mining' and not w.alias(a)
 print('create, import, duplicate and label OK')
