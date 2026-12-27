/* ext/motion.js — screen extension for the motion screen (unit work area).
   Convention: keep function motionExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function motionExt(I18N){
  Object.assign(I18N.id,{
    tplGallery:'Galeri template',tplSearchPh:'Cari template…',tplAll:'Semua',tplEmpty:'Template tidak ditemukan.',
    catJudul:'Judul',catKutipan:'Kutipan',catPromo:'Promo',catSosial:'Sosial',catUmum:'Umum',
    motionTitleLbl:'Judul video',motionTitlePh:'mis. Promo Akhir Tahun',
    motionBriefLbl:'Ceritakan isi videonya (opsional)',motionBriefPh:'Gaya, pesan, atau detail produk…',
    motionNewVideo:'Buat video baru',motionScaffoldHint:'Membuat proyek starter dari template yang dipilih, lalu tekan Render 1080p.',
    needTpl:'Pilih template terlebih dahulu.',tplCreated:'Proyek dibuat',tplCreatedMsg:'Proyek {name} siap dirender.',
    videoResultUnavailable:'Video hasil tidak tersedia (file sudah dihapus).',
  });
  Object.assign(I18N.en,{
    tplGallery:'Template gallery',tplSearchPh:'Search templates…',tplAll:'All',tplEmpty:'No templates found.',
    catJudul:'Title',catKutipan:'Quote',catPromo:'Promo',catSosial:'Social',catUmum:'General',
    motionTitleLbl:'Video title',motionTitlePh:'e.g. Year-End Promo',
    motionBriefLbl:'Describe the video (optional)',motionBriefPh:'Style, message, or product details…',
    motionNewVideo:'Create new video',motionScaffoldHint:'Creates a starter project from the selected template, then press Render 1080p.',
    needTpl:'Pick a template first.',tplCreated:'Project created',tplCreatedMsg:'Project {name} is ready to render.',
    videoResultUnavailable:'Result video unavailable (file was deleted).',
  });
  Object.assign(I18N.id,{mvCreate:'Buat video',mvBack:'Template dan proyek lama',mvBrief:'Brief',mvStory:'Arah cerita',mvCompose:'Susun',mvPreview:'Pratinjau',mvRender:'Render',mvPrev:'Sebelumnya',mvNext:'Berikutnya',mvAbout:'Videonya tentang apa?',mvDur:'Durasi (detik)',mvStyle:'Gaya (opsional)',mvFree:'Bebas',mvBrand:'Materi brand (opsional)',mvColor:'Warna',mvLogo:'Logo',mvMedia:'Gambar / footage',mvMusic:'Musik',mvAssetOk:'Materi ditambahkan',mvAssetRemove:'Hapus materi',mvAssetsHint:'Materi dipindah ke folder proyek saat tombol Buat video ditekan.',mvMake:'Buat video',mvStoryHint:'Pilih template sebagai dasar. Jika tidak dipilih, template pertama dipakai.',mvNoProject:'Buat proyek dari tab Brief dulu.',mvComposeHint:'Proyek starter sudah dibuat. Salin instruksi ini ke Claude atau opencode untuk menyusun adegannya.',mvCopy:'Salin instruksi',mvCopied:'Instruksi disalin'});
  Object.assign(I18N.en,{mvCreate:'Create video',mvBack:'Templates and projects',mvBrief:'Brief',mvStory:'Direction',mvCompose:'Compose',mvPreview:'Preview',mvRender:'Render',mvPrev:'Previous',mvNext:'Next',mvAbout:'What is the video about?',mvDur:'Duration (seconds)',mvStyle:'Style (optional)',mvFree:'Free',mvBrand:'Brand assets (optional)',mvColor:'Color',mvLogo:'Logo',mvMedia:'Images / footage',mvMusic:'Music',mvAssetOk:'Asset added',mvAssetRemove:'Remove asset',mvAssetsHint:'Assets move into the project folder when you press Create video.',mvMake:'Create video',mvStoryHint:'Pick a base template. If none is picked, the first one is used.',mvNoProject:'Create a project from the Brief tab first.',mvComposeHint:'Starter project created. Copy this into Claude or opencode to compose the scenes.',mvCopy:'Copy instructions',mvCopied:'Instructions copied'});
  const CAT={judul:'catJudul',kutipan:'catKutipan',promo:'catPromo',sosial:'catSosial',umum:'catUmum'};
  const ASSET_ACCEPT={logo:'.png,.jpg,.jpeg,.webp,.svg,.gif',
    media:'.png,.jpg,.jpeg,.webp,.gif,.mp4,.mov,.webm,.mkv,.avi',
    music:'.mp3,.wav,.m4a,.aac,.ogg,.flac'};
  return {
    motionTemplates:[], motionTplQuery:'', motionTplCat:'', selectedTemplate:'', motionTitle:'', motionBrief:'', motionBusy:false,
    motionView:'gallery', motionStep:0, motionDur:15, motionStyle:'', motionAccent:'#d1fe17',
    motionAssets:[], motionAssetBusy:false, motionAssetKind:'logo',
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
    motionAssetPayload(){ return JSON.stringify(this.motionAssets.map(a=>({kind:a.kind,file:a.name}))); },
    motionFullBrief(){
      return [this.motionBrief.trim(),'Durasi: '+this.motionDur+' detik',this.motionStyle&&'Gaya: '+this.motionStyle].filter(Boolean).join('\n');
    },
    motionAgentPrompt(){
      return 'Susun video HyperFrames di folder '+this.selectedProject+' sesuai brief.json. Sesuaikan durasi komposisi, lalu cek sebelum render.\n\n'+this.motionFullBrief();
    },
    async copyAgentPrompt(){
      try{ await navigator.clipboard.writeText(this.motionAgentPrompt()); this.notify('✅',this.tr('mvCopied'),''); }
      catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },
    async createFromBrief(){
      if(!this.selectedTemplate&&this.motionTemplates.length)this.selectedTemplate=this.motionTemplates[0].id;
      if(await this.createMotionProject())this.motionStep=2;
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
    get motionPreviewJob(){
      const hasOut=x=>!!(x&&x.type==='render'&&x.status==='completed'&&(x.output_path||(x.meta&&x.meta.output)));
      const j=this.currentJob;
      if(hasOut(j))return j;
      return (this.jobs||[])
        .filter(hasOut)
        .sort((a,b)=>(b.completed_at||b.started_at||0)-(a.completed_at||a.started_at||0))[0]||null;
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
    tplBadge(t){ if(!t)return ''; return (t.width||'?')+'×'+(t.height||'?')+' px · '+(t.duration||'?')+' '+this.tr('sec'); },

    // Override: muat daftar proyek HF sekaligus galeri template motion.
    async loadHfProjects(){
      try{ this.hfProjects=await (await fetch('/api/hf-projects')).json(); }catch{}
      try{ const d=await (await fetch('/api/motion-templates')).json(); this.motionTemplates=(d&&d.templates)||[]; }
      catch{ this.motionTemplates=[]; }
    },

    async createMotionProject(){
      if(this.motionBusy)return;
      if(!this.selectedTemplate){ this.notify('ℹ️',this.tr('needInput'),this.tr('needTpl')); return; }
      this.motionBusy=true;
      try{
        const d=await this.post('/api/motion-scaffold',{template:this.selectedTemplate,title:this.motionTitle,brief:this.motionFullBrief(),accent:this.motionAccent,assets:this.motionAssetPayload()});
        if(d&&d.project){
          this.notify('✅',this.tr('tplCreated'),this.tr('tplCreatedMsg',{name:d.slug||this.baseName(d.project)}));
          this.motionAssets=[];
          await this.loadHfProjects();
          this.selectedProject=d.project;
          this.renderOutput=d.default_output?this.baseName(d.default_output).replace(/\.mp4$/i,''):'';
          return true;
        } else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.motionBusy=false; }
    },
  };
}