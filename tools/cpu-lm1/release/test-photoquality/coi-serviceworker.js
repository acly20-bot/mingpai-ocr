const APP_VERSION="1.23.4-test.5-lm1";
const SHELL_CACHE="mingpai-shell-v1234-cpu-lm1-r1-56e151a6f8c2";
const RUNTIME_CACHE="mingpai-runtime-long-v1";
const GZIP_RUNTIME_CACHE="mingpai-runtime-gzip-v1";
const GZIP_RUNTIME_FILE="index-v1234-cpu-lm1-56e151a6f8c2.js";
const RAW_RUNTIME_FILE="index-v1234-cpu-lm1-56e151a6f8c2-raw.js";
const GZIP_INTEGRITY="sha256-VuFRpvjC4AlhKcQJouzvu6zf2ItN5QjyQRDLxv2BbNc=";
const GZIP_DECODED_HEX="56e151a6f8c2e0096129c409a2ecefbbacdfd88b4de508f24110cbc6fd816cd7";
const GZIP_DECODED_BYTES=11057534;
const COS_RUNTIME="https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/";
const scopeUrl=new URL(self.registration.scope);
const runtimePrefix=new URL("./runtime/",scopeUrl).pathname;
const ORT_GZIP={"ort.bundle.min-DkPMIImt.js":{"path":"ort.bundle.min-DkPMIImt-v1230-test6-gzip-r1.js","mime":"application/javascript","sri":"sha256-xsTlUtmDdkje2sGcO8vv2kNOZli/m0vZ1L3GEPyOORU="},"ort-wasm-simd-threaded.jsep-MDYUKy93.wasm":{"path":"ort-wasm-simd-threaded.jsep-MDYUKy93-v1230-test6-gzip-r1.wasm","mime":"application/wasm","sri":"sha256-OtIyMbW9bZ3aVaf4RgYxXgvzW2dQwo7pk8mHxUysqw8="}};
const shellFiles=["./","./index.html","./core.html","./version-v118-test.json","./recognition-rules-v1184-r17.json"];

function isolate(resp){
  if(!resp||resp.type==="opaque")return resp;
  const h=new Headers(resp.headers);
  h.set("Cross-Origin-Opener-Policy","same-origin");
  h.set("Cross-Origin-Embedder-Policy","credentialless");
  h.delete("Content-Disposition");
  return new Response(resp.body,{status:resp.status,statusText:resp.statusText,headers:h});
}
function ctype(path,h){
  if(path.endsWith(".js"))h.set("Content-Type","application/javascript; charset=utf-8");
  else if(path.endsWith(".wasm"))h.set("Content-Type","application/wasm");
}
async function fetchOrtTransport(ort,target,options){
  // Unsupported integrity APIs retain the original unmodified asset path.
  let integritySupported=false;
  try{integritySupported=new Request(target,{mode:"cors",integrity:ort.sri}).integrity===ort.sri;}catch{}
  if(!integritySupported)return {up:await fetch(target,options),cleanWire:false};
  const typeOK=res=>{
    const mime=(res.headers.get("Content-Type")||"").split(";")[0].trim().toLowerCase();
    return ort.mime==="application/wasm"?mime==="application/wasm":mime==="application/javascript"||mime==="text/javascript";
  };
  try{
    const up=await fetch(new URL(ort.path,COS_RUNTIME),{...options,cache:"force-cache",integrity:ort.sri});
    if(!up.ok||!typeOK(up)){
      await up.body?.cancel().catch(()=>{});
      throw new Error("compressed ORT status/MIME");
    }
    return {up,cleanWire:true};
  }catch(err){
    console.debug("ORT 压缩资源暂不可用，回到原资源",err);
    const up=await fetch(target,{...options,integrity:ort.sri});
    return {up,cleanWire:true};
  }
}
async function fetchRuntimeByRel(rel,requestKey,event){
  const compressed=rel===GZIP_RUNTIME_FILE, pinnedMain=compressed||rel===RAW_RUNTIME_FILE;
  const ort=Object.prototype.hasOwnProperty.call(ORT_GZIP,rel)&&(!requestKey||(requestKey.method==="GET"&&!requestKey.headers.has("Range")))?ORT_GZIP[rel]:null;
  const target=new URL(rel,COS_RUNTIME),cache=await caches.open(compressed?GZIP_RUNTIME_CACHE:RUNTIME_CACHE);
  const key=requestKey||new Request(new URL("./runtime/"+rel,scopeUrl),{method:"GET"});
  const hit=await cache.match(key,{ignoreSearch:true});
  if(hit){if(!pinnedMain)return isolate(hit);const bytes=await hit.arrayBuffer();if(bytes.byteLength===GZIP_DECODED_BYTES&&[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x=>x.toString(16).padStart(2,"0")).join("")===GZIP_DECODED_HEX){const h=new Headers(hit.headers);ctype(rel,h);h.delete("Content-Encoding");h.delete("Content-Length");h.delete("Content-Disposition");return isolate(new Response(bytes,{status:hit.status,headers:h}))}}
  if(compressed){
    try{
      const other=await (await caches.open(RUNTIME_CACHE)).match(key,{ignoreSearch:true});
      if(other?.ok){
        const bytes=await other.arrayBuffer();
        if(bytes.byteLength===GZIP_DECODED_BYTES){
          const digest=[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x=>x.toString(16).padStart(2,"0")).join("");
          if(digest===GZIP_DECODED_HEX){
            const h=new Headers(other.headers);ctype(rel,h);h.delete("Content-Disposition");h.delete("Content-Encoding");h.delete("Content-Length");
            h.set("Cross-Origin-Resource-Policy","same-origin");
            const clean=isolate(new Response(bytes,{status:other.status,statusText:other.statusText,headers:h}));
            const saving=cache.put(key,clean.clone()).catch(err=>console.debug("runtime gzip cache migrate",err));
            if(event?.waitUntil)event.waitUntil(saving);else await saving;
            return clean;
          }
        }
      }
    }catch(err){console.debug("runtime gzip prefetch verification",err);}
  }
  const options={mode:"cors",credentials:"omit",cache:"no-store"};
  if(pinnedMain){options.integrity=GZIP_INTEGRITY;options.cache="force-cache";} // immutable URL; reuse a direct browser hit if available
  const {up,cleanWire}=ort?await fetchOrtTransport(ort,target,options):{up:await fetch(target,options),cleanWire:pinnedMain};
  if(!up.ok)throw new Error("COS "+up.status);
  if(pinnedMain&&!/^(?:application|text)\/javascript(?:;|$)/i.test(up.headers.get("Content-Type")||""))throw new Error("COS main MIME");
  const h=new Headers(up.headers);ctype(rel,h);h.delete("Content-Disposition");
  // Fetch supplies decoded bytes. Never copy the encoded wire length/encoding onto this synthetic response.
  if(cleanWire){h.delete("Content-Encoding");h.delete("Content-Length");}
  h.set("Cross-Origin-Opener-Policy","same-origin");
  h.set("Cross-Origin-Embedder-Policy","credentialless");
  h.set("Cross-Origin-Resource-Policy","same-origin");
  const clean=new Response(up.body,{status:up.status,statusText:up.statusText,headers:h});
  // Do not block module evaluation on saving a large JS bundle to CacheStorage.
  const saving=cache.put(key,clean.clone()).catch(err=>console.debug('runtime cache save',err));
  if(event?.waitUntil)event.waitUntil(saving);
  else await saving; // prefetch caller must only report success after saved
  return clean;
}
async function runtime(req,url,event){
  const rel=url.pathname.slice(runtimePrefix.length);
  return fetchRuntimeByRel(rel,req,event);
}
async function shell(req,event){
  const cache=await caches.open(SHELL_CACHE);
  const path=new URL(req.url).pathname;
  const isIndex=path===scopeUrl.pathname||path.endsWith("/index.html");
  // Only the actual index route may fall back to cached index.html.
  // Do not accidentally serve index.html inside core.html iframe.
  const cached=await cache.match(req,{ignoreSearch:true})||
    (isIndex?await cache.match(new URL("./index.html",scopeUrl)):null);
  const ctrl=new AbortController();
  const timer=cached?setTimeout(()=>ctrl.abort(),2400):null;
  try{
    const response=await fetch(req,{cache:"no-store",signal:ctrl.signal});
    if(!response||!response.ok){
      if(cached)return isolate(cached);
      return isolate(response);
    }
    const write=cache.put(req,response.clone()).catch(err=>
      console.debug("HTML shell cache write",err));
    // CacheStore writes should not hold up the first paint.
    if(event?.waitUntil)event.waitUntil(write);
    else await write;
    return isolate(response);
  }catch(err){
    if(cached)return isolate(cached);
    // No cache on first visit: expose failure rather than silently showing
    // the wrong HTML document. Browser retry remains possible.
    throw err;
  }finally{
    if(timer)clearTimeout(timer);
  }
}


// Reuse only a byte-for-byte match for the iframe URL tied to this release.
// Outer navigation, update checks, and navigations for other revisions stay network-first.
const BOUND_CORE_REV="v1234-cpu-lm1-shell-r1-56e151a6f8c2";
const BOUND_CORE_BYTES=69199;
const BOUND_CORE_SHA="36d45ffb45a85d73db4656400aa1cb663e3eb7a253da7c92adda50f43b651e76";
const BOUND_CORE_URL=new URL("./core.html",scopeUrl).href;
const BOUND_CORE_QUERY="?field=v12&rev="+BOUND_CORE_REV;
async function verifiedBoundCore(response){
  if(!response?.ok||(response.headers.get("Content-Type")||"").split(";")[0].trim().toLowerCase()!=="text/html")return null;
  const bytes=await response.arrayBuffer();
  if(bytes.byteLength!==BOUND_CORE_BYTES)return null;
  const hash=[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x=>x.toString(16).padStart(2,"0")).join("");
  if(hash!==BOUND_CORE_SHA)return null;
  const h=new Headers(response.headers);
  h.delete("Content-Encoding");h.delete("Content-Length");
  return isolate(new Response(bytes,{status:response.status,statusText:response.statusText,headers:h}));
}
async function serveBoundCore(req,event){
  let cache=null;
  try{
    cache=await caches.open(SHELL_CACHE);
    const hit=await verifiedBoundCore(await cache.match(BOUND_CORE_URL));
    if(hit)return hit;
  }catch(err){console.debug("versioned core cache read",err);}
  try{
    const fresh=await verifiedBoundCore(await fetch(req,{cache:"no-store"}));
    if(fresh){
      if(cache)event.waitUntil(cache.put(BOUND_CORE_URL,fresh.clone()).catch(err=>console.debug("versioned core cache save",err)));
      return fresh;
    }
  }catch(err){console.debug("versioned core network read",err);}
  // Never mix mismatched bytes into this pinned revision, even during propagation.
  return isolate(new Response("该版本的网页资源暂未就绪。请联网后从入口重新打开。",{status:502,headers:{"Content-Type":"text/plain; charset=utf-8"}}));
}

self.addEventListener("install",e=>e.waitUntil((async()=>{
  const cache=await caches.open(SHELL_CACHE);
  await Promise.all(shellFiles.map(async p=>{try{const r=await fetch(new URL(p,scopeUrl),{cache:"no-store"});if(r.ok)await cache.put(new Request(new URL(p,scopeUrl)),r.clone())}catch{}}));
  await self.skipWaiting();
})()));
self.addEventListener("activate",e=>e.waitUntil((async()=>{
  // Preserve old caches during the safety trial.
  await self.clients.claim();
})()));
self.addEventListener("message",e=>{
  if(e.data?.type==="SKIP_WAITING"){e.waitUntil(self.skipWaiting());return}

  const d=e.data||{};
  if(d.type==="PREFETCH_VERSION"&&Array.isArray(d.runtimeFiles)){
    e.waitUntil((async()=>{
      const reply=msg=>{
        try{
          if(e.ports&&e.ports[0]) e.ports[0].postMessage(msg);
          else e.source?.postMessage?.(msg);
        }catch{}
      };
      try{
        for(const rel of d.runtimeFiles)await fetchRuntimeByRel(String(rel||""));
        reply({type:"PREFETCH_VERSION_DONE",version:d.version||"",ok:true});
      }catch(err){
        reply({type:"PREFETCH_VERSION_DONE",version:d.version||"",ok:false,error:err?.message||String(err)});
      }
    })());
  }
});
self.addEventListener("fetch",e=>{
  const req=e.request,url=new URL(req.url);
  if(req.cache==="only-if-cached"&&req.mode!=="same-origin")return;
  if(url.origin===scopeUrl.origin&&url.pathname.startsWith(runtimePrefix)){
    e.respondWith(runtime(req,url,e).catch(err=>new Response("runtime proxy failed: "+err.message,{status:502,headers:{"Content-Type":"text/plain; charset=utf-8","Cross-Origin-Opener-Policy":"same-origin","Cross-Origin-Embedder-Policy":"credentialless"}})));
    return;
  }
  if(url.origin===scopeUrl.origin){
    if(url.pathname.endsWith("/version-v118-test.json")&&url.searchParams.has("mpcheck")){
      e.respondWith(fetch(req,{cache:"no-store"}).then(isolate).catch(()=>new Response("{}",{status:503,headers:{"Content-Type":"application/json"}})));return;
    }
    if(url.pathname.endsWith("/version-v118-test.json")){
      e.respondWith(fetch(req,{cache:"no-store"}).then(isolate).catch(()=>caches.match(req,{ignoreSearch:true}).then(r=>r?isolate(r):new Response("{}",{headers:{"Content-Type":"application/json"}}))));
      return;
    }
    if(req.mode==="navigate"&&url.pathname===new URL(BOUND_CORE_URL).pathname&&url.search===BOUND_CORE_QUERY&&globalThis.crypto?.subtle){
      e.respondWith(serveBoundCore(req,e));return;
    }
    if(req.mode==="navigate"||url.pathname.endsWith(".html")||url.pathname===scopeUrl.pathname){
      e.respondWith(shell(req,e));
      return;
    }
    e.respondWith(fetch(req).then(isolate).catch(async()=>{const c=await caches.open(SHELL_CACHE),r=await c.match(req,{ignoreSearch:true});if(r)return isolate(r);throw new Error("offline")}));
  }
});