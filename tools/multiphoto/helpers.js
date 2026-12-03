const mpKey = id => 'v120-supplement:' + id;
const mpLimit = 2;
function mpRead(id) {
  return new Promise((resolve,reject)=>{
    const req=n.transaction(k,'readonly').objectStore(k).get(mpKey(id));
    req.onsuccess=()=>resolve(req.result?.photos || []);
    req.onerror=()=>reject(req.error);
  });
}
function mpWrite(id,photos) {
  return new Promise((resolve,reject)=>{
    const tx=n.transaction([C,k],'readwrite'), records=tx.objectStore(C), meta=tx.objectStore(k);
    const q=records.get(id);
    q.onsuccess=()=>{
      if (!q.result) { tx.abort(); return; }
      if (photos.length) meta.put({key:mpKey(id),photos}); else meta.delete(mpKey(id));
    };
    tx.oncomplete=()=>resolve();
    tx.onabort=tx.onerror=()=>reject(tx.error || new Error('记录已删除或存储失败'));
  });
}
async function mpSaveSerial(rec,code,manual) {
  if (!v.includes(rec)||EI.has(rec.id)||v195Syncing.has(rec.id)||!code) throw new Error('记录已变化，请重新打开核对');
  if (rec.code===code) return;
  const next={...rec,code};
  if (manual) next.mpSerialManual=true;
  if (rec.status==='confirmed') {
    next.status='pending';
    if (rec.feishuRecordId||rec.remoteRecordId) next.syncStatus='pending';
  }
  await PA(next);
  Object.assign(rec,next);
  v11713PatchCard(rec);v11715RefreshDupNotes();v11712RefreshCounts();
}
