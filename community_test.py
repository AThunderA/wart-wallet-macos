import json,os,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import wallet as w

class Community(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        w.home=Path(tmp.name)
        w.forget()
        self.key=os.urandom(32)
        self.a=w.address(self.key)
        self.to=w.address(os.urandom(32))
        w.account=Mock()
        w.account.get.return_value=self.a

    def balance(self,first,second):
        head=dict(height=99,hash='ab'*32,pinHash='cd'*32,pinHeight=96,synced=True)
        with patch.object(w,'multi',side_effect=[[head,head],[first,second]]):
            return w.checked(w.NODES[0],self.a)[1]

    def test_empty(self):
        missing=dict(address=None,accountId=None,balance='0',balanceE8=0)
        self.assertEqual(self.balance(missing,missing),0)
        real=dict(missing,address=self.a,accountId=1)
        self.assertEqual(self.balance(real,real),0)
        for bad in [dict(missing,balance='1',balanceE8=100000000),dict(missing,accountId=1),
                    dict(missing,balanceE8=False),dict(missing,address=self.to),dict(address=None,balance='0',balanceE8=0)]:
            with self.assertRaises(ValueError):self.balance(bad,bad)
        with self.assertRaises(ValueError):self.balance(missing,real)

    def test_pending(self):
        pin=96
        block=b'a'*32
        h=w.sha(block+struct.pack('>II3xQ',pin,11,1000)+bytes.fromhex(self.to)[:20]+struct.pack('>Q',100000000)).hex()
        tx=dict(type='Transfer',fromAddress=self.a,toAddress=self.to,blockHeight=0,confirmations=0,
                pinHeight=pin,nonceId=11,amountE8=100000000,amount='1',feeE8=1000,fee='0.00001000',txHash=h)
        def check(x,y):
            with patch.object(w,'multi',return_value=[dict(transaction=x),dict(transaction=y)]),patch.object(w,'block_hash',return_value=block) as bh:
                result=w.progress(self.a,h,pin)
                self.assertNotIn(0,[c.args[0] for c in bh.call_args_list])
                return result
        self.assertEqual(check(tx,tx),0)
        for n in [1,2]:
            mined=dict(tx,blockHeight=98,confirmations=n)
            self.assertEqual(check(mined,mined),n)
            with self.assertRaises(ValueError):check(tx,mined)
        for change in [dict(confirmations=2),dict(nonceId=12),dict(fromAddress=self.to),dict(txHash='00'*32)]:
            bad=dict(tx,**change)
            with self.assertRaises(ValueError):check(bad,bad)

    old='old test only'
    new='new test only'
    def prepare(self):
        a=self.a
        v=w.seal(self.key,self.old)
        w.save_new(w.home/(a+'.wart'),v)
        raw=os.urandom(28)
        raw+=w.cipher(self.old,raw[:16]).encrypt(raw[16:],json.dumps([[self.to],100]).encode(),b'RULE4'+a.encode())
        w.save_new(w.rules_path(a),raw)
        opts=w.read_options(a);opts.update(touch='dummy',dual=True)
        w.write_options(a,self.key,opts)
        w.authorize(a,v,self.old)

    def reopened(self,pwd):
        w.forget()
        w.authorize(self.a,w.blob(self.a),pwd)
        self.assertTrue(w.active())
        self.assertEqual(w.limits,([self.to],100))
        self.assertTrue(w.options['dual'])
        self.assertEqual(w.options['touch'],'dummy' if pwd==self.old else '')
        self.assertFalse(w.permitted(self.a,None,self.to,101))
        self.assertTrue(w.permitted(self.a,None,self.to,100))

    def test_rules_failure(self):
        self.prepare()
        real=os.replace
        def fail(src,dst):
            if Path(dst)==w.rules_path(self.a):raise OSError('simulated storage failure')
            return real(src,dst)
        with patch.object(os,'replace',fail):
            try:w.rotate(self.a,self.old,self.new,w.home)
            except OSError:pass
        self.reopened(self.old)

    def test_history(self):
        missing=dict(code=57,error='not found')
        path='/account/'+self.a+'/history/9223372036854775807'
        self.assertEqual(w.parse_reply(path,missing),dict(perBlock=[]))
        self.assertIsNone(w.parse_reply('/transaction/lookup/x',missing))
        with self.assertRaises(ValueError):w.parse_reply('/chain/head',missing)
        with self.assertRaises(ValueError):w.parse_reply(path,dict(missing,code=58))

    def test_success(self):
        self.prepare()
        self.assertTrue(w.rotate(self.a,self.old,self.new,w.home))
        w.recover_changes()
        self.reopened(self.new)
        self.assertEqual(w.unpack(next(w.home.glob('*.wartbackup'))),(self.a,w.blob(self.a)))

    def test_simple(self):
        v=w.seal(self.key,self.old)
        w.save_new(w.home/(self.a+'.wart'),v)
        w.authorize(self.a,v,self.old)
        w.rotate(self.a,self.old,self.new,w.home)
        w.authorize(self.a,w.blob(self.a),self.new)
        self.assertTrue(w.active())
        self.assertEqual(w.limits,([],None))

    def test_interruption(self):
        class PowerLoss(BaseException):pass
        root=w.home
        for index in range(3):
            for after in [False,True]:
                with self.subTest(index=index,after=after):
                    w.home=root/str(index*2+int(after))
                    w.home.mkdir()
                    self.prepare()
                    calls=[]
                    real=os.replace
                    def interrupt(src,dst):
                        calls.append(dst)
                        if len(calls)==index+1 and not after:raise PowerLoss()
                        real(src,dst)
                        if len(calls)==index+1:raise PowerLoss()
                    with patch.object(os,'replace',interrupt),self.assertRaises(PowerLoss):
                        w.rotate(self.a,self.old,self.new,w.home)
                    w.forget()
                    with self.assertRaises(OSError):w.blob(self.a)
                    if index==2 and after:
                        with patch.object(os,'replace',side_effect=OSError('full')),self.assertRaises(OSError):
                            w.recover_changes()
                        with self.assertRaises(OSError):w.blob(self.a)
                    w.recover_changes()
                    w.recover_changes()
                    self.reopened(self.old)

if __name__=='__main__':unittest.main()
