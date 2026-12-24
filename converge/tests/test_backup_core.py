import subprocess, unittest
from pathlib import Path

class Backup(unittest.TestCase):
    def test_core(self):
        subprocess.run(['node','-e',r'''
const b=require('./sources/engine/ENGN-Backup-Core.js'),assert=require('node:assert/strict');
(async()=>{
assert.equal(b.utf8Bytes('é😀'),6);
const check=v=>v===42, p=b.prepare('42',2,check,'a');
assert.throws(()=>b.prepare('42',1,check,'a'));
assert.throws(()=>b.prepare('{',1,check,'a'));
assert.throws(()=>b.prepare('43',2,check,'a'));
let state=[1,2],rev='b',pending=null;
const adapter={lock:f=>f(),revision:()=>rev,snapshot:()=>{pending=state.slice()},apply:v=>{state[0]=v;throw Error('quota')},rollback:()=>{state=pending;pending=null},finish:()=>{pending=null}};
assert.equal(await b.commitPrepared(p,adapter),'stale');
rev='a'; await assert.rejects(b.commitPrepared(p,adapter));assert.deepEqual(state,[1,2]);
adapter.apply=v=>{state=[v,v]};assert.equal(await b.commitPrepared(p,adapter),'saved');
assert.deepEqual(state,[42,42]);assert.equal(pending,null);
adapter.snapshot=()=>{throw Error('full')};await assert.rejects(b.commitPrepared(p,adapter));
assert.deepEqual(state,[42,42]);
const values=new Map([['a','original'],['b','old']]);
const store={getItem:key=>values.get(key)??null,setItem:(key,value)=>{
  if(key==='b' && value==='new')throw Error('quota');
  values.set(key,value);
},removeItem:key=>values.delete(key)};
const keys=['a','b'], snapshot=JSON.stringify(keys.map(key=>[key,store.getItem(key)]));
assert.equal(b.replacePreferences(store,'journal',keys,[['a','new']], '[]'),'stale');
assert.throws(()=>b.replacePreferences(store,'journal',keys,[['a','new'],['b','new']],snapshot));
assert.deepEqual([...values],[['a','original'],['b','old']]);
store.setItem('journal',JSON.stringify([['a','original']]));
store.setItem('a','interrupted');
assert.equal(b.recoverPreferences(store,'journal',keys),true);
assert.equal(b.recoverPreferences(store,'journal',keys),false);
assert.equal(store.getItem('a'),'original');
// A key that keeps refusing writes must not stop the other keys from being put back.
values.clear();for(const [k,v] of [['a','a0'],['b','b0'],['c','c0']])values.set(k,v);
let refuse=()=>false;
const s2={getItem:store.getItem,removeItem:store.removeItem,setItem:(k,v)=>{if(refuse(k,v))throw Error('quota');values.set(k,v);}};
const k3=['a','b','c'],shot=()=>JSON.stringify(k3.map(k=>[k,s2.getItem(k)]));
// b cannot be written at all: it never changed, so the rollback succeeds and nothing is left over.
refuse=k=>k==='b';
assert.throws(()=>b.replacePreferences(s2,'journal',k3,[['a','a1'],['b','b1'],['c','c1']],shot()),/quota/);
assert.deepEqual([...values],[['a','a0'],['b','b0'],['c','c0']]);
// b was written, then refuses its old value: a and c are still put back and the journal stays for a later retry.
refuse=(k,v)=>k==='b'&&v==='b0';
refuse=(k,v)=>(k==='b'&&v==='b0')||(k==='c'&&v==='c1');
assert.equal(b.replacePreferences(s2,'journal',k3,[['b','b1'],['a','a1'],['c','c1']],shot()),'recovery');
assert.equal(s2.getItem('a'),'a0');assert.equal(s2.getItem('b'),'b1');assert.notEqual(s2.getItem('journal'),null);
})().catch(e=>{console.error(e);process.exitCode=1});
'''],cwd=Path(__file__).resolve().parents[2],check=True)
