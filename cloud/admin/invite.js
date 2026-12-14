'use strict';
const $=id=>document.getElementById(id);
$('form').addEventListener('submit',async e=>{
 e.preventDefault();const secret=$('secret').value;$('secret').value='';$('generate').disabled=true;$('result').hidden=true;$('code').value='';$('status').textContent='Создаём код…';
 try{
  const r=await fetch('https://skidki-catalog.personalpro24.workers.dev/admin/invite',{method:'POST',headers:{Authorization:'Bearer '+secret,'Content-Type':'application/json'},body:'{}',cache:'no-store',redirect:'error'});
  if(!r.ok)throw Error('HTTP '+r.status);const j=await r.json();if(!/^[a-f0-9]{64}$/.test(j.code))throw Error('Неверный ответ');
  $('code').value=j.code;$('result').hidden=false;$('status').textContent='Код создан. Введите его на одном устройстве Android.';
 }catch(e){$('status').textContent='Не удалось создать код: '+e.message}finally{$('generate').disabled=false}
});
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('code').value);$('status').textContent='Код скопирован'}catch{$('code').focus();$('code').select();$('status').textContent='Выделите и скопируйте код'}});
