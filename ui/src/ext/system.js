/* ext/system.js — screen extension for the system screen (unit work area).
   Convention: keep function systemExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function systemExt(I18N){
  Object.assign(I18N.id,{
    subSystem:'Status mesin, kontrol Qwen4, dan benchmark gambar',
    statCpu:'CPU',statMem:'RAM',statGpu:'GPU',statVram:'VRAM',
    sysGrpAi:'Layanan AI',sysGrpHw:'Detail perangkat',
    sysCpuModel:'Prosesor',sysGpuModel:'GPU',sysGpuTemp:'Suhu GPU',sysGpuFan:'Kipas GPU',
    sysGpuPower:'Daya GPU',sysPowerLimit:'Batas daya',
    sysDisk:'Disk proyek',sysDiskFree:'{used} / {total} GB ({free} GB kosong)',
    sysOs:'Sistem operasi',sysUptime:'Waktu aktif',
    sysCores:'{n} thread',sysCoresDetail:'{p} inti · {n} thread',
    qwenControlHint:'Jeda menghentikan Qwen4 sementara; Lanjutkan menyalakannya kembali. Uji cepat hanya mengecek tanpa beban berat; uji lengkap memakai GPU/RAM besar.',
    selftestLight:'Uji cepat',selftestHeavy:'Uji lengkap',
    clearCacheBtn:'Bersihkan cache…',
    confirmClearTitle:'Bersihkan cache?',
    confirmClearBody:'Thumbnail, frame, dan file sementara yang lama dihapus. Hasil job, proyek, dan model tidak disentuh.',
    cacheCleared:'Cache dibersihkan',
    cacheClearedMsg:'{n} file dihapus · {mb} MB dibebaskan',
    cacheAlready:'Cache sudah bersih',
    aiModeTitle:'Mode model pengendali',
    aiModeHint:'Mengatur model yang dipakai Web UI untuk orkestrator (core/mode.json). Qwen4 tidak di-pause atau di-restart. Mode free belum memanggil AI eksternal.',
    'aiMode_local-ai':'Local AI — Qwen4 lokal via Strata (privat)',
    aiMode_free:'OpenCode Free — fondasi; integrasi AI belum aktif',
    aiMode_manual:'Manual — tanpa panggilan AI otomatis',
    aiModeCurrent:'Aktif: {mode}',
    aiModeSave:'Simpan mode',
    aiModeSaved:'Mode AI disimpan: {mode}',
    modelCatTitle:'Katalog model',
    modelCatHint:'File model yang dikenal download_models.py. Status terpasang dicek langsung di folder models/; SHA256 dicatat saat verifikasi unduhan (logs/model-downloads.json).',
    modelInstalled:'Terpasang',
    modelMissing:'Belum diunduh',
    modelCatEmpty:'Katalog model kosong.',
    modelCatHash:'SHA256: {sha}',
    modelCatFolder:'Folder: {folder} · {target}',
  });
  Object.assign(I18N.en,{
    subSystem:'Machine status, Qwen4 control, and image benchmark',
    statCpu:'CPU',statMem:'RAM',statGpu:'GPU',statVram:'VRAM',
    sysGrpAi:'AI services',sysGrpHw:'Device details',
    sysCpuModel:'Processor',sysGpuModel:'GPU',sysGpuTemp:'GPU temp',sysGpuFan:'GPU fan',
    sysGpuPower:'GPU power',sysPowerLimit:'Power limit',
    sysDisk:'Project disk',sysDiskFree:'{used} / {total} GB ({free} GB free)',
    sysOs:'Operating system',sysUptime:'Uptime',
    sysCores:'{n} threads',sysCoresDetail:'{p} cores · {n} threads',
    qwenControlHint:'Pause stops Qwen4 temporarily; Resume turns it back on. Quick test only checks without heavy load; full test uses a lot of GPU/RAM.',
    selftestLight:'Quick test',selftestHeavy:'Full test',
    clearCacheBtn:'Clear cache…',
    confirmClearTitle:'Clear cache?',
    confirmClearBody:'Old thumbnails, frames, and temp files are removed. Job results, projects, and models are untouched.',
    cacheCleared:'Cache cleared',
    cacheClearedMsg:'{n} files removed · {mb} MB freed',
    cacheAlready:'Cache already clean',
    aiModeTitle:'Controller model mode',
    aiModeHint:'Sets the model the Web UI orchestrator uses (core/mode.json). Qwen4 is not paused or restarted. Free mode does not call an external AI yet.',
    'aiMode_local-ai':'Local AI — local Qwen4 via Strata (private)',
    aiMode_free:'OpenCode Free — foundation; AI integration not active yet',
    aiMode_manual:'Manual — no automatic AI calls',
    aiModeCurrent:'Active: {mode}',
    aiModeSave:'Save mode',
    aiModeSaved:'AI mode saved: {mode}',
    modelCatTitle:'Model catalog',
    modelCatHint:'Model files known to download_models.py. Installed status is checked live in the models/ folders; SHA256 is recorded at download verification (logs/model-downloads.json).',
    modelInstalled:'Installed',
    modelMissing:'Not downloaded',
    modelCatEmpty:'Model catalog is empty.',
    modelCatHash:'SHA256: {sha}',
    modelCatFolder:'Folder: {folder} · {target}',
  });
  Object.assign(I18N.id,{logShow:'Lihat log',logHide:'Tutup log',logEmpty:'Belum ada catatan.',benchSettings:'Pengaturan'});
  Object.assign(I18N.en,{logShow:'View log',logHide:'Hide log',logEmpty:'No log entries yet.',benchSettings:'Settings'});
  return {
    sysStats:null, cacheBusy:false, showLog:false, logText:'',
    modelCatalog:null,
    aiMode:'', aiModeDraft:'', aiModes:['local-ai','free','manual'], aiModeBusy:false,

    /* Mode model pengendali (GET/POST /api/mode). */
    async loadAiMode(){
      try{
        const d=await (await fetch('/api/mode')).json();
        if(d&&d.mode){
          this.aiMode=d.mode;
          if(!this.aiModeDraft||this.aiModeDraft===this._aiModeDraftPrev)this.aiModeDraft=d.mode;
          this._aiModeDraftPrev=d.mode;
          if(Array.isArray(d.modes)&&d.modes.length)this.aiModes=d.modes;
        }
      }catch{}
    },
    async saveAiMode(){
      if(this.aiModeBusy||!this.aiModeDraft||this.aiModeDraft===this.aiMode)return;
      this.aiModeBusy=true;
      try{
        const d=await this.post('/api/mode',{mode:this.aiModeDraft});
        if(d&&d.ok&&d.mode){
          this.aiMode=d.mode; this.aiModeDraft=d.mode; this._aiModeDraftPrev=d.mode;
          this.notify('🤖',this.tr('aiModeTitle'),this.tr('aiModeSaved',{mode:this.tr('aiMode_'+d.mode)}));
        }else this.notify('⚠️',this.tr('notifyFailed'),(d&&d.error)||this.tr('notifyFailed'));
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.aiModeBusy=false; }
    },
    async toggleLog(){
      this.showLog=!this.showLog;
      if(!this.showLog)return;
      let lines=[];
      try{ lines=(await (await fetch('/api/logs')).json()).lines||[]; }catch{}
      const failed=(this.jobs||[]).filter(x=>x&&x.error).slice(-5).map(x=>x.type+': '+String(x.error).slice(0,200));
      this.logText=[...lines,...failed].join('\n')||this.tr('logEmpty');
      if(this.rmRaw)this.logText+='\n\n'+this.rmRaw;
    },

    /* Kartu CPU / RAM / GPU / VRAM dari /api/stats. */
    get sysStatCards(){
      const s=this.sysStats||{};
      const loc=this.lang==='en'?'en-US':'id-ID';
      /* Nilai null/kosong dari API = tidak tersedia (bukan 0). */
      const num=v=>{if(v===null||v===undefined||v==='')return NaN;const n=Number(v);return Number.isFinite(n)?n:NaN;};
      const fmtGb=v=>{const n=num(v);return Number.isFinite(n)?n.toLocaleString(loc,{maximumFractionDigits:1}):'';};
      const pctCard=(key,label,v,sub,warn)=>{
        const n=num(v);
        const ok=Number.isFinite(n);
        return {key,label,text:ok?Math.round(n)+'%':'—',pct:ok?Math.min(100,Math.max(0,n)):0,sub:sub||'',warn:!!(warn&&ok)};
      };
      const cpuCores=num(s.cpu_cores), cpuPhysical=num(s.cpu_physical), cpuTemp=num(s.cpu_temp);
      const coresTxt=!Number.isFinite(cpuCores)||cpuCores<=0?'':
        (Number.isFinite(cpuPhysical)&&cpuPhysical>0&&cpuPhysical<cpuCores
          ?this.tr('sysCoresDetail',{p:cpuPhysical,n:cpuCores})
          :this.tr('sysCores',{n:cpuCores}));
      const cpuSub=[coresTxt,Number.isFinite(cpuTemp)?Math.round(cpuTemp)+'°C':''].filter(Boolean).join(' · ');
      const memUsed=num(s.mem_used_gb), memTotal=num(s.mem_total_gb);
      const memSub=(Number.isFinite(memUsed)&&Number.isFinite(memTotal)&&memTotal>0)
        ?(fmtGb(memUsed)+' / '+fmtGb(memTotal)+' GB'):'';
      const gpuTemp=num(s.gpu_temp);
      const gpuSub=Number.isFinite(gpuTemp)?Math.round(gpuTemp)+'°C':'';
      const vramUsed=num(s.gpu_mem), vramTotal=num(s.gpu_mem_total);
      const vramPctRaw=num(s.gpu_mem_pct);
      const vramPct=Number.isFinite(vramPctRaw)?vramPctRaw
        :(Number.isFinite(vramUsed)&&Number.isFinite(vramTotal)&&vramTotal>0?vramUsed/vramTotal*100:NaN);
      const vramSub=(Number.isFinite(vramUsed)&&Number.isFinite(vramTotal)&&vramTotal>0)
        ?(fmtGb(vramUsed/1024)+' / '+fmtGb(vramTotal/1024)+' GB')
        :(Number.isFinite(vramUsed)?fmtGb(vramUsed/1024)+' GB':'');
      return [
        pctCard('cpu',this.tr('statCpu'),s.cpu,cpuSub,num(s.cpu)>=90),
        pctCard('mem',this.tr('statMem'),s.mem,memSub,num(s.mem)>=90),
        pctCard('gpu',this.tr('statGpu'),s.gpu,gpuSub,gpuTemp>=80),
        pctCard('vram',this.tr('statVram'),vramPct,vramSub,vramPct>=90),
      ];
    },
    get sysHwRows(){
      const s=this.sysStats||{};
      const loc=this.lang==='en'?'en-US':'id-ID';
      const num=v=>{if(v===null||v===undefined||v==='')return NaN;const n=Number(v);return Number.isFinite(n)?n:NaN;};
      const fmt=(v,d)=>Number.isFinite(num(v))?num(v).toLocaleString(loc,{maximumFractionDigits:d}):'';
      const rows=[];
      if(s.cpu_name)rows.push({k:'cpu_name',label:this.tr('sysCpuModel'),val:String(s.cpu_name),hot:false});
      if(s.gpu_name)rows.push({k:'gpu_name',label:this.tr('sysGpuModel'),val:String(s.gpu_name),hot:false});
      if(Number.isFinite(num(s.gpu_temp))){
        const t=Math.round(num(s.gpu_temp));
        rows.push({k:'gpu_temp',label:this.tr('sysGpuTemp'),val:t+'°C',hot:t>=80});
      }
      const draw=num(s.gpu_power), limit=num(s.gpu_power_limit);
      if(Number.isFinite(draw)){
        rows.push({k:'gpu_power',label:this.tr('sysGpuPower'),val:fmt(draw,0)+' W'+(Number.isFinite(limit)&&limit>0?' / '+fmt(limit,0)+' W':''),hot:false});
      }else if(Number.isFinite(limit)&&limit>0){
        rows.push({k:'gpu_power_limit',label:this.tr('sysPowerLimit'),val:fmt(limit,0)+' W',hot:false});
      }
      if(Number.isFinite(num(s.gpu_fan))){
        rows.push({k:'gpu_fan',label:this.tr('sysGpuFan'),val:Math.round(num(s.gpu_fan))+'%',hot:false});
      }
      if(s.os_name)rows.push({k:'os',label:this.tr('sysOs'),val:String(s.os_name),hot:false});
      const diskUsed=num(s.disk_used_gb), diskTotal=num(s.disk_total_gb), diskFree=num(s.disk_free_gb);
      if(Number.isFinite(diskUsed)&&Number.isFinite(diskTotal)&&Number.isFinite(diskFree)&&diskTotal>0){
        rows.push({k:'disk',label:this.tr('sysDisk'),val:this.tr('sysDiskFree',{used:fmt(diskUsed,1),total:fmt(diskTotal,1),free:fmt(diskFree,1)}),hot:num(s.disk_pct)>=90});
      }
      if(Number.isFinite(num(s.uptime_sec))){
        const sec=Math.max(0,Math.floor(num(s.uptime_sec)));
        const d=Math.floor(sec/86400), h=Math.floor((sec%86400)/3600), m=Math.floor((sec%3600)/60);
        const parts=[];
        if(d)parts.push(d+(this.lang==='en'?'d':'h'));
        if(h||d)parts.push(h+(this.lang==='en'?'h':'j'));
        parts.push(m+'m');
        rows.push({k:'uptime',label:this.tr('sysUptime'),val:parts.join(' '),hot:false});
      }
      return rows;
    },

    /* Katalog model: baris siap render dari /api/models -> catalog.
       label = nama model; tip = folder/target/ukuran; sha8 = 8 karakter hash pertama. */
    get modelCatalogRows(){
      const fmtSize=b=>{const n=Number(b);if(!Number.isFinite(n)||n<=0)return '';
        return n>=1073741824?(n/1073741824).toFixed(1)+' GB':Math.round(n/1048576)+' MB';};
      return (this.modelCatalog||[]).map(m=>{
        const size=fmtSize(m.size_bytes);
        const folder=m.folder||'', target=m.target||'';
        return {
          name:m.name||'', label:m.name||'',
          installed:!!m.installed,
          sha8:String(m.sha256||'').slice(0,8),
          shaFull:String(m.sha256||''),
          tip:[this.tr('modelCatFolder',{folder,target}),size].filter(Boolean).join(' · '),
        };
      });
    },

    /* Bar hasil benchmark: durasi relatif terhadap hasil terlama. */
    get benchBarRows(){
      const list=(this.benchmarks||[]).filter(b=>b&&(b.status==='success'||Number.isFinite(Number(b.wall_seconds))));
      const max=Math.max(1,...list.map(b=>Number(b.wall_seconds)||0));
      return list.map(b=>{
        const wall=Number(b.wall_seconds);
        const ok=Number.isFinite(wall)&&b.status==='success';
        const label=(b.width?b.width+'×'+b.height+' px':'—')+' · '+(b.steps||'?')+' '+this.tr('stepsLbl').toLowerCase()+(b.lora?' · LoRA':'');
        return {tag:b.tag||'',label,time:ok?this.fmtSec(wall):this.tr('jobFailed'),pct:ok?Math.max(3,Math.round(wall/max*100)):0};
      });
    },

    /* Override: status mesin sekaligus statistik CPU/memori/GPU + katalog model. */
    async refreshStatus(){
      try{const r=await fetch('/api/status'); if(!r.ok)throw new Error('HTTP '+r.status); this.rmStatus=await r.json(); this.serverStatus='online';}
      catch{this.serverStatus='offline';}
      try{this.sysStats=await (await fetch('/api/stats')).json();}catch{this.sysStats=null;}
      try{const d=await (await fetch('/api/models')).json(); this.modelCatalog=(d&&d.catalog)||null;}catch{this.modelCatalog=null;}
      if(!this._aiModeLoaded){ this._aiModeLoaded=true; this.loadAiMode(); }
    },

    /* Bersihkan cache (sinkron di server, tanpa job). */
    askClearCache(){
      if(this.cacheBusy)return;
      this.pendingConfirm={kind:'clearcache',titleKey:'confirmClearTitle',bodyKey:'confirmClearBody'};
    },
    async doClearCache(){
      if(this.cacheBusy)return;
      this.cacheBusy=true;
      try{
        const d=await this.post('/api/system',{action:'clearcache'});
        if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
        else if(d&&d.ok){
          const freed=Number(d.freed_bytes)||0;
          if(!freed&&!(Number(d.removed_files)||0))this.notify('ℹ️',this.tr('cacheCleared'),this.tr('cacheAlready'));
          else this.notify('🧹',this.tr('cacheCleared'),this.tr('cacheClearedMsg',{n:Number(d.removed_files)||0,mb:Math.round(freed/104857.6)/10}));
        }
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
      finally{this.cacheBusy=false;}
    },

    /* Override konfirmasi modal: clearcache baru, lalu delete (video), lalu aksi sistem.
       systemExt diterapkan terakhir, jadi cabang delete wajib dipertahankan di sini. */
    confirmOk(){
      const p=this.pendingConfirm; this.pendingConfirm=null;
      if(!p)return;
      if(p.kind==='orch'){this.orchDecide('approve');return;}
      if(p.kind==='clearcache'){this.doClearCache();return;}
      if(p.kind==='delete'){this.doDelete(p.job);return;}
      this.runSystemAction(p.action);
    },
    /* Batal pada modal approval orkestrator = tolak di server (tanpa aksi). */
    confirmCancel(){
      const p=this.pendingConfirm; this.pendingConfirm=null;
      if(p&&p.kind==='orch')this.orchDecide('deny');
    },
  };
}