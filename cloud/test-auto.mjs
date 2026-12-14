import assert from 'node:assert/strict';
import worker from './worker.mjs';
import {webcrypto} from 'node:crypto';
if(!globalThis.crypto)globalThis.crypto=webcrypto;
const counts=new Map(),devices=new Set();
const env={ADMIN_SECRET:'a'.repeat(48),DB:{prepare(sql){return {bind(...args){return {async first(){if(!sql.startsWith('INSERT INTO quota'))throw Error(sql);let [key,max]=args,n=counts.get(key)||0;if(n>=max)return null;counts.set(key,n+1);return {used:n+1}},async run(){assert.match(sql,/INSERT INTO devices/);devices.add(args[0]);return {success:true}}}}}}}};
const post=(consent=true,ip='192.0.2.1')=>worker.fetch(new Request('https://example.test/enroll/auto',{method:'POST',headers:{'CF-Connecting-IP':ip,'Content-Type':'application/json'},body:JSON.stringify({consent,version:1})}),env);
assert.equal((await post(false)).status,400);
for(let i=0;i<3;i++){const r=await post();assert.equal(r.status,200);const j=await r.json();assert.match(j.token,/^[a-f0-9]{64}$/);assert(devices.has(j.deviceId));}
assert.equal((await post()).status,429);
for(let i=2;i<=10;i++)for(let j=0;j<3;j++)assert.equal((await post(true,'192.0.2.'+i)).status,200);
assert.equal((await post(true,'192.0.2.11')).status,429);
env.AUTO_ENROLL='off';assert.equal((await post()).status,503);console.log('auto enrollment tests passed');
