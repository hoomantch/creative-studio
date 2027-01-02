/* ext/motion.js — screen extension for the motion screen (unit work area).
   Convention: keep function motionExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function motionExt(I18N){
  const steps=[
    {id:'brief',label:'mvBrief'},{id:'direction',label:'mvStory'},{id:'compose',label:'mvCompose'},
    {id:'render',label:'mvCheckRender'},{id:'results',label:'mvPreview'},
  ];
  const motionBriefLimit=4000;
  Object.assign(I18N.id,{
    mvSceneTotal:'{n} dari {target} detik',
    mvGoCompose:'Lanjut ke Susun',
    mvCreateBeforePreview:'Buat proyek sebelum memeriksa atau merender komposisi.',
    mvCheckRender:'Cek & render',mvRenderPending:'Hasil siap ditonton setelah render selesai.',
    mvCheckInvalid:'Respons pemeriksaan komposisi tidak valid.',
    mvSceneDurationInvalid:'Isi durasi setiap adegan dengan angka bulat antara 1 dan 300 detik.',
    mvBriefTooLong:'Ringkas brief dan rencana adegan hingga {limit} karakter. Saat ini {count} karakter.',
  });
  Object.assign(I18N.en,{
    mvSceneTotal:'{n} of {target} seconds',
    mvGoCompose:'Continue to Compose',
    mvCreateBeforePreview:'Create a project before checking or rendering the composition.',
    mvCheckRender:'Check & render',mvRenderPending:'The result will be available when rendering finishes.',
    mvCheckInvalid:'The composition check returned an invalid response.',
    mvSceneDurationInvalid:'Enter a whole number between 1 and 300 seconds for each scene.',
    mvBriefTooLong:'Shorten the brief and storyboard to {limit} characters. Current length: {count}.',
  });
  Object.assign(I18N.id,{
    tplGallery:'Galeri template',tplSearchPh:'Cari template…',tplAll:'Semua',tplEmpty:'Template tidak ditemukan.',
    catJudul:'Judul',catKutipan:'Kutipan',catPromo:'Promo',catSosial:'Sosial',catPenjelasan:'Penjelasan',catCerita:'Bercerita',catData:'Data',catInfo:'Info',catHiburan:'Hiburan',catUmum:'Umum',
    motionTitleLbl:'Judul video',motionTitlePh:'mis. Promo Akhir Tahun',
    motionBriefLbl:'Ceritakan isi videonya (opsional)',motionBriefPh:'Gaya, pesan, atau detail produk…',
    motionNewVideo:'Buat video baru',motionScaffoldHint:'Pilih template di langkah Arah cerita. Proyek dibuat di langkah Susun, lalu cek komposisi sebelum render.',
    needTpl:'Pilih template terlebih dahulu.',tplCreated:'Proyek dibuat',tplCreatedMsg:'Proyek {name} dibuat. Periksa komposisi sebelum render.',
    videoResultUnavailable:'Video hasil tidak tersedia (file sudah dihapus).',
  });
  Object.assign(I18N.en,{
    tplGallery:'Template gallery',tplSearchPh:'Search templates…',tplAll:'All',tplEmpty:'No templates found.',
    catJudul:'Title',catKutipan:'Quote',catPromo:'Promo',catSosial:'Social',catPenjelasan:'Explainer',catCerita:'Storytelling',catData:'Data',catInfo:'Info',catHiburan:'Entertainment',catUmum:'General',
    motionTitleLbl:'Video title',motionTitlePh:'e.g. Year-End Promo',
    motionBriefLbl:'Describe the video (optional)',motionBriefPh:'Style, message, or product details…',
    motionNewVideo:'Create new video',motionScaffoldHint:'Pick a template in Direction. The project is created in Compose, then check the composition before rendering.',
    needTpl:'Pick a template first.',tplCreated:'Project created',tplCreatedMsg:'Project {name} created. Check the composition before rendering.',
    videoResultUnavailable:'Result video unavailable (file was deleted).',
  });
  Object.assign(I18N.id,{mvProgress:'Progres pembuatan video',mvStoryboard:'Rencana adegan',mvStoryboardHint:'Pecah video menjadi beberapa adegan. Rencana ini ikut disimpan ke brief proyek dan menjadi panduan Agent.',mvScene:'Adegan',mvSceneTitle:'Nama adegan',mvSceneVisual:'Visual / aksi',mvSceneDuration:'Detik',mvAddScene:'Tambah adegan',mvRemoveScene:'Hapus adegan',mvSceneDurationMismatch:'Total durasi adegan berbeda dari durasi video. Sesuaikan agar pacing lebih konsisten.',mvCreate:'Buat video',mvBack:'Template dan proyek lama',mvBrief:'Brief',mvStory:'Arah cerita',mvCompose:'Susun',mvPreview:'Hasil',mvRender:'Render',mvPrev:'Sebelumnya',mvNext:'Berikutnya',mvAbout:'Videonya tentang apa?',mvDur:'Durasi',dur60:'1 mnt',dur120:'2 mnt',dur180:'3 mnt',dur300:'5 mnt',mvStyle:'Gaya (opsional)',mvFree:'Bebas',mvBrand:'Materi brand (opsional)',mvColor:'Warna',mvColorHue:'Rona',mvColorSat:'Saturasi',mvColorLit:'Terang',mvLogo:'Logo',mvMedia:'Gambar / footage',mvMusic:'Musik',mvAssetOk:'Materi ditambahkan',mvAssetRemove:'Hapus materi',mvAssetsHint:'Materi dipindah ke folder proyek saat proyek dibuat di langkah Susun.',mvMake:'Buat proyek',mvStoryHint:'Pilih template sebagai dasar. Template pertama dipilih otomatis; proyek dibuat di langkah berikutnya.',mvNoProject:'Buat proyek di langkah Susun dulu.',mvComposeHint:'Proyek starter sudah dibuat. Salin instruksi ini ke Claude atau opencode untuk menyusun adegannya, lalu jalankan Cek komposisi sebelum Render.',mvCopy:'Salin instruksi',mvCopied:'Instruksi disalin'});
  Object.assign(I18N.en,{mvProgress:'Video creation progress',mvStoryboard:'Storyboard',mvStoryboardHint:'Break the video into scenes. This plan is saved with the project brief and guides the Agent.',mvScene:'Scene',mvSceneTitle:'Scene title',mvSceneVisual:'Visual / action',mvSceneDuration:'Seconds',mvAddScene:'Add scene',mvRemoveScene:'Remove scene',mvSceneDurationMismatch:'Scene durations do not match the video duration. Adjust them for more consistent pacing.',mvCreate:'Create video',mvBack:'Templates and projects',mvBrief:'Brief',mvStory:'Direction',mvCompose:'Compose',mvPreview:'Results',mvRender:'Render',mvPrev:'Previous',mvNext:'Next',mvAbout:'What is the video about?',mvDur:'Duration',dur60:'1 min',dur120:'2 min',dur180:'3 min',dur300:'5 min',mvStyle:'Style (optional)',mvFree:'Free',mvBrand:'Brand assets (optional)',mvColor:'Color',mvColorHue:'Hue',mvColorSat:'Saturation',mvColorLit:'Lightness',mvLogo:'Logo',mvMedia:'Images / footage',mvMusic:'Music',mvAssetOk:'Asset added',mvAssetRemove:'Remove asset',mvAssetsHint:'Assets move into the project folder when the project is created in the Compose step.',mvMake:'Create project',mvStoryHint:'Pick a base template. The first template is selected automatically; the project is created in the next step.',mvNoProject:'Create a project in the Compose step first.',mvComposeHint:'Starter project created. Copy these instructions into Claude or opencode to compose the scenes, then run Check composition before Render.',mvCopy:'Copy instructions',mvCopied:'Instructions copied'});
  Object.assign(I18N.id,{mvRatio:'Rasio'});
  Object.assign(I18N.id,{
    mvRefs:'Referensi: link atau foto/video (opsional)',
    mvRefsHint:'Tambah link referensi ATAU unggah foto / video asli. Semuanya tersimpan di brief proyek sebagai arahan AI.',
    mvRefsPh:'https://… (foto, video, atau halaman referensi)',
    mvRefsAdd:'Tambah',
    mvRefsUpload:'Unggah foto / video',
    mvRefsInvalid:'Masukkan URL yang diawali http:// atau https://.',
    mvRefsFull:'Maksimal 5 referensi (link + file).',
    mvRefsRemove:'Hapus referensi',
    mvRefsCount:'{n} referensi',
    mvDurCustomPh:'Custom',
    mvDurInvalid:'Durasi harus antara 3 dan 300 detik.',
  });
  Object.assign(I18N.en,{mvRatio:'Aspect ratio'});
  Object.assign(I18N.en,{
    mvRefs:'References: link or photo/video (optional)',
    mvRefsHint:'Add reference links OR upload real photos / videos. All are saved in the project brief to guide the AI.',
    mvRefsPh:'https://… (photo, video, or reference page)',
    mvRefsAdd:'Add',
    mvRefsUpload:'Upload photo / video',
    mvRefsInvalid:'Enter a URL starting with http:// or https://.',
    mvRefsFull:'Maximum 5 references (links + files).',
    mvRefsRemove:'Remove reference',
    mvRefsCount:'{n} references',
    mvDurCustomPh:'Custom',
    mvDurInvalid:'Duration must be between 3 and 300 seconds.',
  });
  Object.assign(I18N.id,{
    mvSubtitle:'Subjudul / keterangan (opsional)',mvSubtitlePh:'mis. Creative Studio · 2026',
    mvMakeNew:'Buat proyek baru dari konfigurasi ini',mvCreatedBtn:'Proyek sudah dibuat',
    mvConfigChanged:'Konfigurasi berubah setelah proyek dibuat. Proyek lama tidak ikut berubah; buat proyek baru untuk menerapkan konfigurasi ini.',
    mvCreatedOk:'Proyek dibuat. Salin instruksi atau buka Agent untuk menyusun adegannya.',
    mvCurrentProject:'Proyek terpilih: {name}',mvSummary:'Ringkasan konfigurasi',mvTemplate:'Template',mvSubtitleShort:'Subjudul',mvAssetsCount:'{n} materi',
    mvOpenAgent:'Buka papan Agent',
    mvNoRenderForProject:'Belum ada render selesai untuk proyek ini. Buka langkah Render untuk mulai.',
    mvGoRender:'Ke Cek & render',mvGoPreview:'Lihat hasil',
    mvQuickLint:'Lint cepat',mvCheck:'Cek komposisi',mvChecking:'Memeriksa komposisi…',
    mvCheckHint:'Cek komposisi menjalankan HyperFrames check (lint, runtime, layout, kontras) sebelum render.',
    mvCheckOk:'Komposisi lolos pengecekan.',mvCheckIssues:'{errors} error, {warnings} peringatan.',
    mvCheckFail:'Pemeriksaan gagal: {error}',
    mvCatalog:'Katalog blok HyperFrames',mvCatalogSearch:'Cari',mvCatalogSearchPh:'Cari blok/komponen…',
    mvCatalogType:'Jenis katalog',mvCatalogAll:'Semua',mvCatalogBlock:'Blok',mvCatalogComponent:'Komponen',
    mvCatalogTotal:'{shown}/{total} · total katalog {catalog}',mvCatalogHint:'Blok siap pakai dari registry lokal. Salin nama blok ke prompt Agent.',
    mvCatalogEmpty:'Tidak ada blok yang cocok.',mvCatalogErr:'Katalog gagal dimuat: {error}',mvCatalogCopy:'Salin nama',mvCatalogCopied:'Nama blok disalin.',
    mvRenderError:'Render tidak dijalankan',mvJobDoneLink:'Render selesai — lihat hasil',
    mvAiHelp:'Bantuan AI',
    mvAiBrief:'Kembangkan dengan AI',mvAiBriefHint:'Tulis ide singkat di kolom Brief, AI mengembangkannya jadi judul + brief lengkap. Review, edit, lalu lanjut.',
    mvAiBriefOk:'Brief dikembangkan AI',mvAiReviewBrief:'Review drafnya, edit bila perlu, lalu lanjut ke langkah berikutnya.',
    mvAiTpl:'Rekomendasikan template',
    mvAiTplOk:'Template direkomendasikan',mvAiReviewTpl:'AI memilih template — ganti manual bila tidak cocok.',
    mvAiScenes:'Buat storyboard dengan AI',mvAiScenesOk:'Storyboard dibuat',
    mvAiReviewScenes:'Review adegan dari AI, sesuaikan durasi/visual, lalu buat proyek.',
    mvAiNeedIdea:'Tulis ide singkat dulu di kolom Brief.',
    mvAiNeedTpl:'Muat template dulu (tombol ↻ di atas).',
    mvAiEmpty:'Tidak ada template termuat.',
  });
  Object.assign(I18N.en,{
    mvSubtitle:'Subtitle / caption (optional)',mvSubtitlePh:'e.g. Creative Studio · 2026',
    mvMakeNew:'Create new project from this config',mvCreatedBtn:'Project already created',
    mvConfigChanged:'Configuration changed after the project was created. The existing project is unchanged; create a new project to apply this config.',
    mvCreatedOk:'Project created. Copy the instructions or open Agent to compose its scenes.',
    mvCurrentProject:'Selected project: {name}',mvSummary:'Configuration summary',mvTemplate:'Template',mvSubtitleShort:'Subtitle',mvAssetsCount:'{n} assets',
    mvOpenAgent:'Open Agent board',
    mvNoRenderForProject:'No completed render for this project yet. Open the Render step to start.',
    mvGoRender:'Go to Check & render',mvGoPreview:'View results',
    mvQuickLint:'Quick lint',mvCheck:'Check composition',mvChecking:'Checking composition…',
    mvCheckHint:'Check composition runs HyperFrames check (lint, runtime, layout, contrast) before rendering.',
    mvCheckOk:'Composition passed the check.',mvCheckIssues:'{errors} errors, {warnings} warnings.',
    mvCheckFail:'Check failed: {error}',
    mvCatalog:'HyperFrames block catalog',mvCatalogSearch:'Search',mvCatalogSearchPh:'Search blocks/components…',
    mvCatalogType:'Catalog type',mvCatalogAll:'All',mvCatalogBlock:'Blocks',mvCatalogComponent:'Components',
    mvCatalogTotal:'{shown}/{total} · catalog total {catalog}',mvCatalogHint:'Ready-made blocks from the local registry. Copy a block name into the Agent prompt.',
    mvCatalogEmpty:'No matching blocks.',mvCatalogErr:'Failed to load catalog: {error}',mvCatalogCopy:'Copy name',mvCatalogCopied:'Block name copied.',
    mvRenderError:'Render was not started',mvJobDoneLink:'Render done — view results',
    mvAiHelp:'AI help',
    mvAiBrief:'Develop with AI',mvAiBriefHint:'Write a short idea in the Brief box; AI expands it into a title + full brief. Review, edit, then continue.',
    mvAiBriefOk:'Brief developed by AI',mvAiReviewBrief:'Review the draft, edit if needed, then go to the next step.',
    mvAiTpl:'Recommend a template',
    mvAiTplOk:'Template recommended',mvAiReviewTpl:'AI picked a template — switch manually if it does not fit.',
    mvAiScenes:'Build storyboard with AI',mvAiScenesOk:'Storyboard created',
    mvAiReviewScenes:'Review the AI scenes, adjust durations/visuals, then create the project.',
    mvAiNeedIdea:'Write a short idea in the Brief box first.',
    mvAiNeedTpl:'Load templates first (↻ button above).',
    mvAiEmpty:'No templates loaded.',
  });
  const CAT={judul:'catJudul',kutipan:'catKutipan',promo:'catPromo',sosial:'catSosial',penjelasan:'catPenjelasan',cerita:'catCerita',data:'catData',info:'catInfo',hiburan:'catHiburan',umum:'catUmum'};
  const ASSET_ACCEPT={logo:'.png,.jpg,.jpeg,.webp,.svg,.gif',
    media:'.png,.jpg,.jpeg,.webp,.gif,.mp4,.mov,.webm,.mkv,.avi',
    music:'.mp3,.wav,.m4a,.aac,.ogg,.flac',
    ref:'.png,.jpg,.jpeg,.webp,.gif,.mp4,.mov,.webm,.mkv,.avi'};
  return {
    motionTemplates:[], motionTplQuery:'', motionTplCat:'', selectedTemplate:'', motionTitle:'', motionSubtitle:'', motionBrief:'', motionBusy:false,
    motionView:'create', motionStep:'brief', motionSteps:steps, motionDur:15, motionDurCustom:false, motionStyle:'', motionAccent:'#d1fe17',
    motionRatio:'16:9',
    motionRatioOpen:false,
    motionColorOpen:false,
    colorHue:72,colorSat:99,colorLit:54,
    motionScenes:[{title:'',duration:4,visual:''},{title:'',duration:7,visual:''},{title:'',duration:4,visual:''}],
    motionAssets:[], motionAssetBusy:false, motionAssetKind:'logo',
    motionRefs:[], motionRefDraft:'', motionRefFiles:[], motionRefBusy:false,
    motionCreatedProject:'', motionProjectSig:'',
    motionPreflight:null, motionPreflightBusy:false, motionRenderErr:'',
    hfCatalogItems:[], hfCatalogQuery:'', hfCatalogType:'all', hfCatalogLoading:false,
    hfCatalogTotal:0, hfCatalogCatalogTotal:0, hfCatalogErr:'',
    motionStepAllowed(step){
      if(step==='compose')return !!this.selectedTemplate;
      if(step==='render'||step==='results')return !!this.selectedProject;
      return step==='brief'||step==='direction';
    },
    get motionPreviousStep(){ return steps[steps.findIndex(s=>s.id===this.motionStep)-1]?.id; },
    get motionNextStep(){ return steps[steps.findIndex(s=>s.id===this.motionStep)+1]?.id; },
    get durSelectValue(){
      if(this.motionDurCustom)return 'custom';
      const presets=[15,20,30,60,120,180,300];
      return presets.includes(Number(this.motionDur))?String(Number(this.motionDur)):'custom';
    },
    get colorPresets(){
      return ['#d1fe17','#c4122f','#ff5722','#ff9800','#ffd600','#4caf50',
              '#00bcd4','#2979ff','#7c4dff','#e91e63','#ffffff','#111111'];
    },
    get ratioOptions(){
      return [
        {v:'16:9',label:'Landscape',r:'(16:9)'},
        {v:'9:16',label:'Portrait',r:'(9:16)'},
        {v:'1:1',label:'Square',r:'(1:1)'},
        {v:'4:5',label:'Social',r:'(4:5)'}];
    },
    get motionRatioLabel(){
      const o=this.ratioOptions.find(x=>x.v===this.motionRatio);
      return o?o.label:'16:9';
    },
    setDurSelect(v){
      if(v==='custom'){ this.motionDurCustom=true; return; }
      this.motionDurCustom=false;
      this.motionDur=Number(v);
    },
    motionGoStep(step){
      if(!this.motionStepAllowed(step))return false;
      this.motionStep=step;
      this.motionView='create';
      return true;
    },
    motionToggleView(){
      if(this.motionView==='create'){ this.motionView='gallery'; return; }
      this.motionGoStep('brief');
    },
    motionDraftBusy:false, motionDraftErr:'', motionTplReason:'',
    async motionAiDraft(step,payload){
      this.motionDraftBusy=true; this.motionDraftErr='';
      try{
        const r=await fetch('/api/motion-draft',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({step,payload})});
        const d=await r.json().catch(()=>({}));
        if(!r.ok||d.ok===false)throw new Error((d&&d.error)||('HTTP '+r.status));
        return d.draft;
      }catch(e){ this.motionDraftErr=e.message; this.notify('⚠️',this.tr('notifyFailed'),e.message); return null; }
      finally{ this.motionDraftBusy=false; }
    },
    async motionAiBrief(){
      const idea=(this.motionBrief||'').trim();
      if(!idea){ this.notify('ℹ️',this.tr('mvAiHelp'),this.tr('mvAiNeedIdea')); return; }
      const draft=await this.motionAiDraft('brief',{idea});
      if(!draft)return;
      if(draft.title)this.motionTitle=draft.title;
      if(draft.subtitle)this.motionSubtitle=draft.subtitle;
      if(draft.brief)this.motionBrief=draft.brief;
      if(draft.style)this.motionStyle=draft.style;
      this.notify('✨',this.tr('mvAiBriefOk'),this.tr('mvAiReviewBrief'));
    },
    async motionAiTemplate(){
      const tpls=(this.motionTemplates||[]);
      if(!tpls.length){ this.notify('ℹ️',this.tr('mvAiHelp'),this.tr('mvAiNeedTpl')); return; }
      const draft=await this.motionAiDraft('direction',{brief:this.motionBrief||this.motionTitle,
        templates:tpls.map(t=>({id:t.id,name:t.name,ratio:t.ratio,duration:t.duration}))});
      if(!draft)return;
      if(draft.template)this.selectedTemplate=draft.template;
      this.motionTplReason=draft.reason||'';
      this.notify('✨',this.tr('mvAiTplOk'),this.tr('mvAiReviewTpl'));
    },
    async motionAiScenes(){
      const draft=await this.motionAiDraft('compose',{dur:this.motionDur,title:this.motionTitle,brief:this.motionBrief});
      if(!draft)return;
      const scenes=(draft.scenes||[]).map(s=>({title:s.title||'',duration:Number(s.duration)||3,visual:s.visual||''}));
      if(!scenes.length){ this.notify('⚠️',this.tr('notifyFailed'),this.tr('mvAiEmpty')); return; }
      this.motionScenes=scenes;
      this.notify('✨',this.tr('mvAiScenesOk'),this.tr('mvAiReviewScenes'));
    },
    motionAssetAccept(){ return ASSET_ACCEPT[this.motionAssetKind]||''; },
    fmtAssetSize(n){ n=Number(n)||0; return n>=1048576?(n/1048576).toFixed(1)+' MB':Math.max(1,Math.round(n/1024))+' KB'; },
    async uploadMotionAsset(input){
      const f=input&&input.files&&input.files[0];
      if(input)input.value='';
      if(!f||this.motionAssetBusy)return;
      this.motionAssetBusy=true;
      try{
        const fd=new FormData(); fd.append('file',f);
        const r=await fetch('/api/upload-motion-asset?kind='+encodeURIComponent(this.motionAssetKind),{method:'POST',body:fd});
        const d=await r.json().catch(()=>({}));
        if(r.ok&&d.ok){ this.motionAssets.push({kind:this.motionAssetKind,name:d.name,size:d.size}); this.notify('✅',this.tr('mvAssetOk'),d.name); }
        else this.notify('⚠️',this.tr('notifyFailed'),(d&&d.error)||('HTTP '+r.status));
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.motionAssetBusy=false; }
    },
    removeMotionAsset(i){ this.motionAssets.splice(i,1); },
    motionAddRef(){
      const u=(this.motionRefDraft||'').trim();
      if(!u)return;
      if(!/^https?:\/\/\S+$/i.test(u)){ this.notify('⚠️',this.tr('needInput'),this.tr('mvRefsInvalid')); return; }
      if(this.motionRefCount>=5){ this.notify('⚠️',this.tr('needInput'),this.tr('mvRefsFull')); return; }
      if(this.motionRefs.includes(u))return;
      this.motionRefs.push(u); this.motionRefDraft='';
    },
    motionRemoveRef(i){ this.motionRefs.splice(i,1); },
    get motionRefCount(){ return (this.motionRefs||[]).length+(this.motionRefFiles||[]).length; },
    motionRemoveRefFile(i){ this.motionRefFiles.splice(i,1); },
    async motionUploadRef(input){
      const f=input&&input.files&&input.files[0];
      if(input)input.value='';
      if(!f||this.motionRefBusy)return;
      if(this.motionRefCount>=5){ this.notify('⚠️',this.tr('needInput'),this.tr('mvRefsFull')); return; }
      this.motionRefBusy=true;
      try{
        const fd=new FormData(); fd.append('file',f);
        const r=await fetch('/api/upload-motion-asset?kind=ref',{method:'POST',body:fd});
        const d=await r.json().catch(()=>({}));
        if(r.ok&&d.ok){ this.motionRefFiles.push({name:d.name,size:d.size}); this.notify('✅',this.tr('mvAssetOk'),d.name); }
        else this.notify('⚠️',this.tr('notifyFailed'),(d&&d.error)||('HTTP '+r.status));
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.motionRefBusy=false; }
    },
    motionRefPayload(){
      const items=(this.motionRefs||[]).map(u=>({kind:'link',url:u}))
        .concat((this.motionRefFiles||[]).map(f=>({kind:'file',file:f.name})));
      return JSON.stringify(items);
    },
    motionAssetPayload(){
      const items=this.motionAssets.map(a=>({kind:a.kind,file:a.name}))
        .concat((this.motionRefFiles||[]).map(f=>({kind:'ref',file:f.name})));
      return JSON.stringify(items);
    },
    motionProjectConfig(){
      return JSON.stringify({
        template:this.selectedTemplate,title:this.motionTitle,subtitle:this.motionSubtitle,
        brief:this.motionBrief,duration:this.motionDur,style:this.motionStyle,ratio:this.motionRatio,
        accent:this.motionAccent,scenes:this.motionScenes,assets:(this.motionAssets||[]).map(a=>a.kind+':'+a.name),
        refs:(this.motionRefs||[]).concat((this.motionRefFiles||[]).map(f=>f.name)),
      });
    },
    get motionConfigDirty(){
      return !!(this.selectedProject&&this.motionCreatedProject===this.selectedProject
        &&this.motionProjectSig&&this.motionProjectConfig()!==this.motionProjectSig);
    },
    get motionSelectedTemplateData(){
      return (this.motionTemplates||[]).find(t=>t&&t.id===this.selectedTemplate)||null;
    },
    motionAddScene(){
      if((this.motionScenes||[]).length>=12)return;
      this.motionScenes.push({title:'',duration:3,visual:''});
    },
    motionRemoveScene(i){
      if((this.motionScenes||[]).length<=1)return;
      this.motionScenes.splice(i,1);
    },
    motionSceneDurationTotal(){
      return (this.motionScenes||[]).reduce((sum,s)=>sum+Math.max(0,Number(s.duration)||0),0);
    },
    motionStoryboardText(){
      return this.motionScenes.map((scene,i)=>{
        const title=scene.title.trim()||this.tr('mvScene')+' '+(i+1);
        const visual=scene.visual.trim();
        return `${i+1}. ${title} (${scene.duration} ${this.tr('sec')})`+(visual?': '+visual:'');
      }).join('\n');
    },
    motionBriefError(brief=this.motionFullBrief()){
      if(this.motionScenes.some(({duration})=>!Number.isInteger(duration)||duration<1||duration>300)){
        return this.tr('mvSceneDurationInvalid');
      }
      const count=Array.from(brief).length;
      return count>motionBriefLimit?this.tr('mvBriefTooLong',{limit:motionBriefLimit,count}):'';
    },
    motionFullBrief(){
      return [
        this.motionBrief.trim(),
        'Durasi: '+this.motionDur+' detik',
        this.motionSubtitle.trim()&&'Subjudul: '+this.motionSubtitle.trim(),
        this.motionStyle&&'Gaya: '+this.motionStyle,
        (this.motionRefs||[]).length&&'Referensi: '+this.motionRefs.join(', '),
        (this.motionRefFiles||[]).length&&'File referensi: '+this.motionRefFiles.map(f=>f.name).join(', '),
        this.tr('mvStoryboard')+':',this.motionStoryboardText(),
      ].filter(Boolean).join('\n');
    },
    motionAgentPrompt(){
      const tpl=this.motionSelectedTemplateData;
      return 'Susun video HyperFrames di folder '+(this.selectedProject||'-')+' sesuai brief.json'
        +(tpl?' (template '+tpl.id+')':'')+'. Katalog blok lokal tersedia lewat /api/hf-catalog. '
        +'Setelah selesai, jalankan Cek komposisi lalu Render 1080p.\n\n'+this.motionFullBrief();
    },
    async copyAgentPrompt(){
      try{ await navigator.clipboard.writeText(this.motionAgentPrompt()); this.notify('✅',this.tr('mvCopied'),''); }
      catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },

    get motionTplCats(){
      const set=new Set();
      for(const t of (this.motionTemplates||[])){ if(t&&t.category)set.add(t.category); }
      return [...set].sort();
    },
    get motionTplFiltered(){
      const q=(this.motionTplQuery||'').trim().toLowerCase();
      return (this.motionTemplates||[]).filter(t=>{
        if(this.motionTplCat&&t.category!==this.motionTplCat)return false;
        if(!q)return true;
        const hay=((t.name_id||'')+' '+(t.name_en||'')+' '+(t.desc_id||'')+' '+(t.desc_en||'')+' '+(t.category||'')).toLowerCase();
        return hay.includes(q);
      });
    },
    motionProjectMatches(project){
      const selected=String(this.selectedProject||'').replace(/\\/g,'/');
      return !!selected&&String(project||'').replace(/\\/g,'/')===selected;
    },
    get motionRenderJob(){
      const match=j=>j?.type==='render'&&this.motionProjectMatches(j.meta?.project);
      const active=j=>match(j)&&['queued','running'].includes(j.status);
      if(active(this.currentJob))return this.currentJob;
      const jobs=this.jobsOfType('render');
      const pending=jobs.find(active);
      if(pending)return pending;
      if(match(this.currentJob))return this.currentJob;
      return jobs.find(match)||null;
    },
    get motionPreviewJob(){
      const match=j=>j?.type==='render'&&this.motionProjectMatches(j.meta?.project)&&j.status==='completed'
        &&(j.output_path||j.meta?.output);
      if(match(this.currentJob))return this.currentJob;
      return this.jobsOfType('render').find(match)||null;
    },
    get motionRenderActive(){
      return ['queued','running'].includes(this.motionRenderJob?.status);
    },
    get motionPreviewUrl(){
      const j=this.motionPreviewJob; if(!j)return '';
      const raw=j.output_path||(j.meta&&j.meta.output)||'';
      return raw?(this.outputUrl(raw)||'/ui-output/'+this.baseName(raw)):'';
    },
    motionPreviewMeta(){
      const j=this.motionPreviewJob; if(!j)return '';
      const m=j.meta||{};
      return m.project?this.baseName(m.project):this.baseName(m.output);
    },

    catLabel(c){ const k=CAT[c]; return k?this.tr(k):c; },
    tplName(t){ if(!t)return ''; return (this.lang==='en'?(t.name_en||t.name_id):t.name_id)||t.id||''; },
    tplDesc(t){ if(!t)return ''; return (this.lang==='en'?(t.desc_en||t.desc_id):t.desc_id)||''; },
    hexToHsl(hex){
      const m=/^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex).trim());
      if(!m)return null;
      const r=parseInt(m[1],16)/255,g=parseInt(m[2],16)/255,b=parseInt(m[3],16)/255;
      const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn,l=(mx+mn)/2;
      let h=0,s=0;
      if(d>0){
        s=d/(1-Math.abs(2*l-1));
        if(mx===r)h=((g-b)/d)%6;else if(mx===g)h=(b-r)/d+2;else h=(r-g)/d+4;
        h*=60;if(h<0)h+=360;
      }
      return {h:Math.round(h),s:Math.round(s*100),l:Math.round(l*100)};
    },
    hslToHex(h,s,l){
      s/=100;l/=100;
      const a=s*Math.min(l,1-l);
      const f=n=>{const k=(n+h/30)%12;return l-a*Math.max(-1,Math.min(k-3,9-k,1));};
      const t=x=>Math.round(255*x).toString(16).padStart(2,'0');
      return '#'+t(f(0))+t(f(8))+t(f(4));
    },
    syncColorSliders(){
      const v=this.hexToHsl(this.motionAccent);
      if(v){this.colorHue=v.h;this.colorSat=v.s;this.colorLit=v.l;}
    },
    setColorFromSliders(){this.motionAccent=this.hslToHex(this.colorHue,this.colorSat,this.colorLit);},
    motionColorHex(ev){
      const v=ev.target.value.trim();
      if(/^#[0-9a-fA-F]{6}$/.test(v)){this.motionAccent=v.toLowerCase();this.syncColorSliders();}
      else{ev.target.value=this.motionAccent;}
    },

    // Override: muat daftar proyek HF, galeri template motion, dan katalog blok.
    async loadHfProjects(){
      await Promise.all([
        this.loadList('hfProjects','/api/hf-projects'),
        this.loadList('motionTemplates','/api/motion-templates','templates'),
      ]);
      if(this.motionTemplates.length&&!this.motionTemplates.some(t=>t&&t.id===this.selectedTemplate)){
        this.selectedTemplate=this.motionTemplates[0].id;
      }
      if(!this.hfCatalogItems.length&&!this.hfCatalogLoading)this.loadHfCatalog();
    },

    async loadHfCatalog(){
      if(this.hfCatalogLoading)return;
      this.hfCatalogLoading=true; this.hfCatalogErr='';
      try{
        const q=new URLSearchParams();
        const term=(this.hfCatalogQuery||'').trim();
        if(term)q.set('q',term);
        if(this.hfCatalogType&&this.hfCatalogType!=='all')q.set('type',this.hfCatalogType);
        q.set('limit','24');
        const r=await fetch('/api/hf-catalog?'+q.toString());
        const d=await r.json().catch(()=>({}));
        if(r.ok&&Array.isArray(d.items)){
          this.hfCatalogItems=d.items;
          this.hfCatalogTotal=Number(d.total)||0;
          this.hfCatalogCatalogTotal=Number(d.catalog_total)||0;
        }else{
          this.hfCatalogItems=[]; this.hfCatalogTotal=0;
          this.hfCatalogErr=(d&&d.error)||('HTTP '+r.status);
        }
      }catch(e){
        this.hfCatalogItems=[]; this.hfCatalogTotal=0; this.hfCatalogErr=e.message;
      }finally{ this.hfCatalogLoading=false; }
    },
    async copyCatalogName(it){
      if(!it||!it.name)return;
      try{ await navigator.clipboard.writeText(it.name); this.notify('✅',this.tr('mvCatalogCopied'),it.name); }
      catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },

    motionPickProject(){
      this.motionCreatedProject='';
      this.motionPreflight=null;
      this.motionRenderErr='';
      if(!this.selectedProject&&this.motionStep==='results')this.motionStep='render';
    },
    syncRenderSelection(job){
      if(!job||job.type!=='render')return;
      const m=job.meta||{};
      if(m.project)this.selectedProject=m.project;
      if(m.output)this.renderOutput=this.baseName(m.output).replace(/\.mp4$/i,'');
      this.motionPickProject();
    },
    viewRenderJob(job){
      this.syncRenderSelection(job);
      this.viewJob(job);
      this.motionGoStep(job.status==='completed'?'results':'render');
    },
    openJob(job){
      if(!job)return;
      this.selectTab({image:'image',video:'video',render:'motion',system:'system'}[job.type]||'image');
      if(job.type==='render')this.viewRenderJob(job);
      else this.viewJob(job);
    },

    async createMotionProject(){
      if(this.motionBusy)return false;
      if(this.selectedProject&&this.motionCreatedProject===this.selectedProject&&!this.motionConfigDirty){
        this.notify('ℹ️',this.tr('mvCreatedBtn'),'');
        return true;
      }
      if(!this.selectedTemplate){ this.notify('ℹ️',this.tr('needInput'),this.tr('needTpl')); return false; }
      const brief=this.motionFullBrief();
      const briefError=this.motionBriefError(brief);
      if(briefError){ this.notify('⚠️',this.tr('needInput'),briefError); return false; }
      this.motionBusy=true;
      try{
        const d=await this.post('/api/motion-scaffold',{
          template:this.selectedTemplate,title:this.motionTitle,subtitle:this.motionSubtitle,
          brief,duration:this.motionDur,style:this.motionStyle,ratio:this.motionRatio,
          accent:this.motionAccent,assets:this.motionAssetPayload(),
          refs:JSON.stringify(this.motionRefs||[]),
        });
        if(d&&d.project){
          this.notify('✅',this.tr('tplCreated'),this.tr('tplCreatedMsg',{name:d.slug||this.baseName(d.project)}));
          this.motionAssets=[];
          this.motionRefs=[]; this.motionRefDraft=''; this.motionRefFiles=[];
          await this.loadHfProjects();
          this.selectedProject=d.project;
          this.renderOutput=d.default_output?this.baseName(d.default_output).replace(/\.mp4$/i,''):'';
          this.motionCreatedProject=d.project;
          this.motionProjectSig=this.motionProjectConfig();
          this.motionPreflight=null;
          this.motionRenderErr='';
          return true;
        } else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.motionBusy=false; }
      return false;
    },

    async checkMotionComposition(mode){
      if(!this.selectedProject||this.motionPreflightBusy||this.isProcessing)return;
      const project=this.selectedProject;
      this.motionPreflightBusy=true;
      this.motionPreflight=null;
      try{
        const d=await this.post('/api/motion-preflight',{project,mode:mode||'check'});
        if(this.motionProjectMatches(project))this.motionPreflight=d&&typeof d==='object'?d:{ok:false,error:this.tr('mvCheckInvalid')};
      }catch(e){
        if(this.motionProjectMatches(project))this.motionPreflight={ok:false,error:e.message,findings:[],errorCount:0,warningCount:0};
      }finally{ this.motionPreflightBusy=false; }
    },
    get motionPreflightFindings(){
      const p=this.motionPreflight;
      return p&&Array.isArray(p.findings)?p.findings.slice(0,12):[];
    },
    motionPreflightSummary(){
      const p=this.motionPreflight; if(!p)return '';
      if(p.toolError||p.error)return this.tr('mvCheckFail',{error:p.toolError||p.error});
      if(p.ok)return this.tr('mvCheckOk');
      return this.tr('mvCheckIssues',{errors:p.errorCount||0,warnings:p.warningCount||0});
    },
    sevChip(sev){
      return sev==='error'?'c-failed':sev==='warning'?'c-queued':sev==='info'?'c-running':'c-queued';
    },

    // Override: render dengan gate lint server; error ditampilkan di panel Render.
    async startRender(){
      if(!this.selectedProject||this.isProcessing||this.motionPreflightBusy||this.motionRenderActive)return;
      const project=this.selectedProject;
      const output=this.renderOutput;
      this.isProcessing=true;
      this.motionRenderErr='';
      try{
        const d=await this.post('/api/render',{project,output});
        if(d.job_id){
          this.trackJob(d.job_id,false,{job_id:d.job_id,type:'render',status:'queued',meta:{project}});
          if(this.tab==='motion'&&this.motionProjectMatches(project))this.motionGoStep('results');
          await this.loadHistory();
        }
        else if(d.error){
          if(this.motionProjectMatches(project)){
            this.motionRenderErr=d.error;
            if(d.lint)this.motionPreflight=Object.assign({mode:'lint'},d.lint);
          }
          this.notify('⚠️',this.tr('notifyFailed'),d.error);
        }
      }catch(e){
        if(this.motionProjectMatches(project))this.motionRenderErr=e.message;
        this.notify('⚠️',this.tr('notifyFailed'),e.message);
      }finally{ this.isProcessing=false; }
    },
  };
}
