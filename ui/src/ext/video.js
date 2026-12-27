/* ext/video.js — screen extension for the video screen (unit work area).
   Convention: keep function videoExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function videoExt(I18N){
  Object.assign(I18N.id,{
    vPlay:'Putar',vDeleteResult:'Hapus hasil',
    chipMomen:'Deteksi scene',chipSaveFrames:'Simpan frame jadi gambar',vCut:'Potong',vMerge:'Gabung',
    vPlusText:'+ Teks',vPlusAudio:'+ Audio',vActions:'Aksi cepat',hintConcat:'Pilih minimal 2 video untuk digabung (format/codec harus sama).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Teks',tlAudio:'Audio',
    tlPickFirst:'Pilih video dulu untuk melihat timeline.',tlNoText:'Belum ada layer teks.',tlNoAudio:'Belum ada layer audio.',
    tlNote:'Track teks/audio mengikuti job terakhir yang memakai op tersebut.',
    multiPick:'Pilih video (2–20)',multiClear:'Kosongkan',multiSel:'{n} video dipilih',needMulti:'Pilih minimal 2 video terlebih dahulu.',
    needTwoVideos:'Unggah atau pilih minimal 2 video untuk memakai fitur ini.',
    inspClip:'Klip terpilih',inspSpeed:'Ubah kecepatan',inspVolume:'Volume',inspTrans:'Transisi',
    inspColor:'Koreksi warna',inspRatio:'Rasio',inspSub:'Teks & subtitle',inspAudio:'Audio',
    speedFactor:'Faktor kecepatan (0.25–4)',speedRamp:'Bertahap',speedRampEnd:'Faktor akhir kecepatan',
    transType:'Jenis transisi',trFade:'Pudar',trSlide:'Geser',trSlideLeft:'Geser kiri',trSlideRight:'Geser kanan',trSlideUp:'Geser atas',trSlideDown:'Geser bawah',
    transDur:'Durasi transisi (detik)',
    colorReset:'Atur ulang',colorBright:'Kecerahan',colorContrast:'Kontras',colorWarm:'Suhu warna',colorSat:'Saturasi',
    ratioHint:'Potong atau letterbox video ke rasio platform.',
    subTextPh:'Teks subtitle / overlay…',subSrtUpload:'Unggah .srt',subNone:'Belum ada file .srt',
    subFont:'Ukuran font',subPos:'Posisi',posBottom:'Bawah',posTop:'Atas',posCenter:'Tengah',
    audioUpload:'Unggah audio',audioNone:'Belum ada file audio',audioMix:'Campur dengan audio asli',
    audioMixHint:'Audio baru dicampur dengan audio asli.',audioReplaceHint:'Audio asli diganti dengan audio baru.',
    inspWatermark:'Watermark',wmTextPh:'Teks watermark…',wmOpacity:'Opasitas (0.1–1)',
    wmHint:'Watermark tampil di sepanjang durasi video.',
    posTopLeft:'Kiri atas',posTopRight:'Kanan atas',posBottomLeft:'Kiri bawah',posBottomRight:'Kanan bawah',
    needWmText:'Isi teks watermark terlebih dahulu.',
    auxTooBig:'File terlalu besar (maks 100 MB)',needSubSource:'Isi teks subtitle atau unggah file .srt terlebih dahulu.',
    needAudioFile:'Unggah file audio terlebih dahulu.',applyOp:'Terapkan',
    exportTitle:'Ekspor',exportMp4:'Ekspor MP4',exportHint:'Hasil job video terakhir akan muncul di sini untuk diunduh.',
    delResultTitle:'Hapus hasil ini?',delResultBody:'File hasil dihapus permanen dari output/. Job ditandai terhapus di riwayat.',
    delOk:'Hasil dihapus',
  });
  Object.assign(I18N.en,{
    vPlay:'Play',vDeleteResult:'Delete result',
    chipMomen:'Scene detection',chipSaveFrames:'Save frames as images',vCut:'Cut',vMerge:'Merge',
    vPlusText:'+ Text',vPlusAudio:'+ Audio',vActions:'Quick actions',hintConcat:'Pick at least 2 videos to merge (same format/codec).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Text',tlAudio:'Audio',
    tlPickFirst:'Pick a video first to see the timeline.',tlNoText:'No text layer yet.',tlNoAudio:'No audio layer yet.',
    tlNote:'Text/audio tracks follow the latest job that used that op.',
    multiPick:'Pick videos (2–20)',multiClear:'Clear',multiSel:'{n} videos selected',needMulti:'Pick at least 2 videos first.',
    needTwoVideos:'Upload or pick at least 2 videos to use this feature.',
    inspClip:'Selected clip',inspSpeed:'Speed',inspVolume:'Volume',inspTrans:'Transitions',
    inspColor:'Color correction',inspRatio:'Aspect ratio',inspSub:'Text & subtitles',inspAudio:'Audio',
    speedFactor:'Speed factor (0.25–4)',speedRamp:'Speed ramp',speedRampEnd:'Ramp end factor',
    transType:'Transition type',trFade:'Fade',trSlide:'Slide',trSlideLeft:'Slide left',trSlideRight:'Slide right',trSlideUp:'Slide up',trSlideDown:'Slide down',
    transDur:'Transition duration (sec)',
    colorReset:'Reset',colorBright:'Brightness',colorContrast:'Contrast',colorWarm:'Warmth',colorSat:'Saturation',
    ratioHint:'Crop or letterbox the video to a platform ratio.',
    subTextPh:'Subtitle / overlay text…',subSrtUpload:'Upload .srt',subNone:'No .srt file yet',
    subFont:'Font size',subPos:'Position',posBottom:'Bottom',posTop:'Top',posCenter:'Center',
    audioUpload:'Upload audio',audioNone:'No audio file yet',audioMix:'Mix with original audio',
    audioMixHint:'New audio is mixed with the original.',audioReplaceHint:'Original audio is replaced.',
    inspWatermark:'Watermark',wmTextPh:'Watermark text…',wmOpacity:'Opacity (0.1–1)',
    wmHint:'The watermark stays visible for the whole video.',
    posTopLeft:'Top left',posTopRight:'Top right',posBottomLeft:'Bottom left',posBottomRight:'Bottom right',
    needWmText:'Type watermark text first.',
    auxTooBig:'File too large (max 100 MB)',needSubSource:'Type subtitle text or upload an .srt file first.',
    needAudioFile:'Upload an audio file first.',applyOp:'Apply',
    exportTitle:'Export',exportMp4:'Export MP4',exportHint:'The latest video job result will appear here for download.',
    delResultTitle:'Delete this result?',delResultBody:'The result file is deleted permanently from output/. The job is marked deleted in history.',
    delOk:'Result deleted',
  });
  return {
    /* ===== state ===== */
    videoMulti:[],
    opSpeed:{factor:1,ramp:false,factorEnd:2},
    opVolume:100,
    opTrans:{type:'fade',duration:0.5},
    opColor:{brightness:0,contrast:0,saturation:0,warmth:0},
    opRatio:'16:9',
    opSub:{text:'',srtPath:'',srtName:'',fontsize:28,position:'bottom'},
    opAudio:{path:'',name:'',mix:false},
    opWm:{text:'',fontsize:28,opacity:0.5,position:'bottom-right'},
    auxBusy:'',auxErr:'',auxMsg:'',

    /* ===== getters ===== */
    get curVideoResultUrl(){
      const j=this.currentJob;
      if(!j||j.type!=='video'||j.status!=='completed')return '';
      const o=j.meta&&j.meta.out;
      return o?'/ui-output/'+this.baseName(o):'';
    },
    get vidJobActive(){ const j=this.currentJob; return !!(j&&j.type==='video'&&['queued','running'].includes(j.status)); },
    get deletableJob(){
      const ok=j=>!!(j&&j.type==='video'&&j.status==='completed'&&((j.meta&&j.meta.out)||j.output_path));
      if(ok(this.currentJob))return this.currentJob;
      return this.jobsOfType('video').find(ok)||null;
    },
    get exportUrl(){
      const j=this.jobsOfType('video').find(x=>x.status==='completed'&&x.meta&&x.meta.out);
      const u=j?'/ui-output/'+this.baseName(j.meta.out):'';
      return u||this.curVideoResultUrl;
    },
    get timelineResults(){ return this.jobsOfType('video').filter(j=>j.status==='completed'&&j.meta&&j.meta.out).slice(0,12); },
    get timelineText(){ return this.jobsOfType('video').find(j=>j.status==='completed'&&j.meta&&j.meta.op==='subtitle')||null; },
    get timelineAudio(){ return this.jobsOfType('video').find(j=>j.status==='completed'&&j.meta&&j.meta.op==='audio')||null; },

    /* ===== player / panel ===== */
    playSelected(){ const v=this.$refs&&this.$refs.srcPlayer; if(!v)return; try{v.currentTime=0;}catch(e){} v.play().catch(()=>{}); },
    focusPanel(id){ const el=this.$refs&&this.$refs[id]; if(el)el.scrollIntoView({behavior:'smooth',block:'center'}); },
    fmtSigned(x){ const n=Number(x)||0; return (n>0?'+':'')+String(Math.round(n*100)/100); },

    /* ===== multi-select (concat / transition) ===== */
    toggleVideoMulti(p){ const i=this.videoMulti.indexOf(p); if(i<0)this.videoMulti.push(p); else this.videoMulti.splice(i,1); },
    clearVideoMulti(){ this.videoMulti=[]; },

    /* ===== generic op runner (registry ops -> POST /api/video) ===== */
    async runVideoOp(action,opt){
      if(this.isProcessing)return;
      const vids=(opt&&opt.videos&&opt.videos.length)?opt.videos:(this.selectedVideo?[this.selectedVideo]:[]);
      if(!vids.length){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      this.isProcessing=true;
      const p={action,videos:vids.join(',')};
      const params=(opt&&opt.params)||{};
      for(const k in params){const v=params[k]; if(v!==''&&v!=null)p[k]=v;}
      try{
        const d=await this.post('/api/video',p);
        if(d.job_id){this.trackJob(d.job_id);await this.loadHistory();}
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
      finally{this.isProcessing=false;}
    },

    /* ===== inspector ops ===== */
    setSpeed(f){ this.opSpeed.factor=f; },
    runSpeed(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      const p={factor:this.opSpeed.factor};
      if(this.opSpeed.ramp){p.ramp='true';p.factor_end=this.opSpeed.factorEnd;}
      this.runVideoOp('speed',{params:p});
    },
    runVolume(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      this.runVideoOp('volume',{params:{level:this.opVolume}});
    },
    runTransition(){
      if((this.videoMulti||[]).length<2){this.notify('ℹ️',this.tr('needInput'),this.tr('needMulti'));return;}
      this.runVideoOp('transition',{videos:this.videoMulti.slice(),params:{type:this.opTrans.type,duration:this.opTrans.duration}});
    },
    runColor(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      const c=this.opColor;
      this.runVideoOp('color',{params:{brightness:c.brightness,contrast:c.contrast,saturation:c.saturation,warmth:c.warmth}});
    },
    resetColor(){ this.opColor={brightness:0,contrast:0,saturation:0,warmth:0}; },
    runRatio(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      this.runVideoOp('ratio',{params:{ratio:this.opRatio}});
    },
    runSubtitle(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      const p={fontsize:this.opSub.fontsize,position:this.opSub.position};
      if(this.opSub.srtPath)p.srt=this.opSub.srtPath;
      else if(String(this.opSub.text||'').trim())p.text=String(this.opSub.text).trim();
      else{this.notify('ℹ️',this.tr('needInput'),this.tr('needSubSource'));return;}
      this.runVideoOp('subtitle',{params:p});
    },
    runAudio(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      if(!this.opAudio.path){this.notify('ℹ️',this.tr('needInput'),this.tr('needAudioFile'));return;}
      this.runVideoOp('audio',{params:{audio:this.opAudio.path,mix:this.opAudio.mix?'true':'false'}});
    },
    runWatermark(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      const t=String(this.opWm.text||'').trim();
      if(!t){this.notify('ℹ️',this.tr('needInput'),this.tr('needWmText'));return;}
      this.runVideoOp('watermark',{params:{text:t,fontsize:this.opWm.fontsize,opacity:this.opWm.opacity,position:this.opWm.position}});
    },

    /* ===== aux upload (.srt / audio) ===== */
    uploadAux(e,kind){
      const file=e.target.files&&e.target.files[0]; if(!file)return;
      e.target.value='';
      this.auxErr=''; this.auxMsg='';
      if(file.size>100*1024*1024){this.auxErr=this.tr('auxTooBig');return;}
      if(!file.size){this.auxErr=this.tr('upEmpty');return;}
      this.auxBusy=kind;
      const fd=new FormData(); fd.append('file',file,file.name);
      fetch('/api/upload-aux',{method:'POST',body:fd}).then(async r=>{
        let d={}; try{d=await r.json();}catch(err){}
        if(r.ok&&d.ok){
          if(kind==='srt'){this.opSub.srtPath=d.path;this.opSub.srtName=d.name;}
          else{this.opAudio.path=d.path;this.opAudio.name=d.name;}
          this.auxMsg=this.tr('upOk')+(d.renamed?this.tr('upRenamed',{name:d.name}):'')+' · '+Math.round((d.size||0)/1024)+' KB';
        }else this.auxErr=d.error||this.tr('upFailed',{code:r.status});
      }).catch(()=>{this.auxErr=this.tr('upConnLost');}).finally(()=>{this.auxBusy='';});
    },

    /* ===== delete result ===== */
    askDeleteResult(job){
      const hasPath=j=>!!(j&&((j.meta&&j.meta.out)||j.output_path));
      const j=hasPath(job)?job:this.deletableJob;
      if(!j)return;
      const path=(j.meta&&j.meta.out)||j.output_path||'';
      this.pendingConfirm={kind:'delete',job:j,titleKey:'delResultTitle',bodyKey:'delResultBody'};
    },
    async doDelete(job){
      const path=(job&&job.meta&&job.meta.out)||job.output_path||'';
      if(!path)return;
      try{
        const d=await this.post('/api/delete',{path,job_id:(job&&job.job_id)||''});
        if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
        else this.notify('🗑️',this.tr('delOk'),this.baseName(path));
        if(this.currentJob&&job&&this.currentJob.job_id===job.job_id)
          this.currentJob={job_id:'',status:'',meta:{},result:null,error:null,output_path:null};
        await this.loadHistory();
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
    },
    /* override confirm modal OK: delete kind -> doDelete, otherwise system action */
    confirmOk(){
      const p=this.pendingConfirm; this.pendingConfirm=null;
      if(!p)return;
      if(p.kind==='delete'){this.doDelete(p.job);return;}
      this.runSystemAction(p.action);
    },

    /* ===== restore op state from job meta (rerun / retry) ===== */
    applyOpMeta(m){
      const inp=(m&&m.inputs)||[]; const p=(m&&m.params)||{};
      if(!inp.length||!m.op)return false;
      this.selectedVideo=inp[0];
      this.videoMulti=inp.slice();
      switch(m.op){
        case 'speed':
          this.opSpeed={factor:Number(p.factor)||1,ramp:String(p.ramp)==='true',factorEnd:Number(p.factor_end)||2};
          break;
        case 'volume': this.opVolume=Number(p.level)||100; break;
        case 'transition': this.opTrans={type:p.type||'fade',duration:Number(p.duration)||0.5}; break;
        case 'color':
          this.opColor={brightness:Number(p.brightness)||0,contrast:Number(p.contrast)||0,saturation:Number(p.saturation)||0,warmth:Number(p.warmth)||0};
          break;
        case 'ratio': this.opRatio=p.ratio||'16:9'; break;
        case 'subtitle':
          this.opSub={text:p.text||'',srtPath:p.srt||'',srtName:p.srt?this.baseName(p.srt):'',fontsize:Number(p.fontsize)||28,position:p.position||'bottom'};
          break;
        case 'audio':
          this.opAudio={path:p.audio||'',name:p.audio?this.baseName(p.audio):'',mix:String(p.mix)==='true'};
          break;
        default: return false;
      }
      return true;
    },
    runOpNow(op){
      switch(op){
        case 'speed':return this.runSpeed();
        case 'volume':return this.runVolume();
        case 'transition':return this.runTransition();
        case 'color':return this.runColor();
        case 'ratio':return this.runRatio();
        case 'subtitle':return this.runSubtitle();
        case 'audio':return this.runAudio();
        case 'concat':return this.runVideoOp('concat',{videos:(this.videoMulti||[]).slice()});
      }
    },
  };
}