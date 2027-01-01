/* ext/image.js — screen extension for the image screen (unit work area).
   Convention: keep function imageExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function imageExt(I18N){
  Object.assign(I18N.id,{
    adjLbl:'Sempurnakan gambar',adjHint:'Geser slider, atur crop/rotasi/flip, lalu terapkan. Hasil tersimpan sebagai versi baru di riwayat.',adjNeedImg:'Pilih gambar atau foto contoh dulu.',adjFmtLbl:'Format keluaran',adjApply:'Terapkan penyesuaian',
    adjGrpLight:'Cahaya',adjGrpColor:'Warna',adjGrpDetail:'Detail',adjGrpBasic:'Dasar',
    slBright:'Kecerahan',slContrast:'Kontras',slSat:'Saturasi',slSharp:'Ketajaman',slWarm:'Kehangatan',slShadow:'Bayangan',slHighlight:'Sorotan',
    presetReset:'Reset',presetWarm:'Hangat',presetCine:'Sinematik',presetProduct:'Produk',
    tabBasic:'Dasar',tabAdjust:'Penyesuaian',cropLbl:'Rasio crop',cropFree:'Bebas',
    rotL:'Putar 90\u00b0 kiri',rotR:'Putar 90\u00b0 kanan',flipH:'Balik horizontal',flipV:'Balik vertikal',geomReset:'Reset transform',
      imageHistoryOpen:'Riwayat',
     clearImgLbl:'Bersihkan',
       imageModeEdit:'Edit foto',imageModeGenerate:'Buat dari teks',imageModeHeading:'Pilih mode',imageRunEdit:'Jalankan edit',imageRunGenerate:'Buat gambar',
       imagePromptEditLabel:'Instruksi edit foto',imagePromptGenerateLabel:'Deskripsikan gambar',
       imagePromptExamples:'Contoh instruksi',imageEditOptions:'Opsi edit',imageGenerateOptions:'Ukuran gambar',
       imageSourceLabel:'Foto sumber',imageResultLabel:'Pratinjau hasil',
       zImagePromptPh:'Jelaskan gambar yang ingin dibuat…',res512:'512×512 px',
       zImageHint:'Perkiraan puncak RAM: 26 GB.',zImageEmpty:'Hasil gambar muncul di sini.',
   });
  Object.assign(I18N.en,{
    adjLbl:'Refine image',adjHint:'Move the sliders, set crop/rotate/flip, then apply. The result is saved as a new version in history.',adjNeedImg:'Pick an image or a sample photo first.',adjFmtLbl:'Output format',adjApply:'Apply adjustments',
    adjGrpLight:'Light',adjGrpColor:'Color',adjGrpDetail:'Detail',adjGrpBasic:'Basic',
    slBright:'Brightness',slContrast:'Contrast',slSat:'Saturation',slSharp:'Sharpness',slWarm:'Warmth',slShadow:'Shadows',slHighlight:'Highlights',
    presetReset:'Reset',presetWarm:'Warm',presetCine:'Cinematic',presetProduct:'Product',
    tabBasic:'Basic',tabAdjust:'Adjust',cropLbl:'Crop ratio',cropFree:'Free',
    rotL:'Rotate 90\u00b0 left',rotR:'Rotate 90\u00b0 right',flipH:'Flip horizontal',flipV:'Flip vertical',geomReset:'Reset transform',
      imageHistoryOpen:'History',
     clearImgLbl:'Clear',
       imageModeEdit:'Edit a photo',imageModeGenerate:'Create from text',imageModeHeading:'Choose a mode',imageRunEdit:'Run edit',imageRunGenerate:'Create image',
       imagePromptEditLabel:'Photo edit instructions',imagePromptGenerateLabel:'Describe the image',
       imagePromptExamples:'Prompt ideas',imageEditOptions:'Edit options',imageGenerateOptions:'Image size',
       imageSourceLabel:'Source photo',imageResultLabel:'Result preview',
       zImagePromptPh:'Describe the image to create…',res512:'512×512 px',
       zImageHint:'Estimated peak RAM: 26 GB.',zImageEmpty:'Your image appears here.',
  });
  const ADJ_KEYS=['brightness','contrast','shadow','highlight','saturation','warmth','sharpness'];
  const ADJ_GROUPS=[
    {titleKey:'adjGrpLight',sliders:[{key:'brightness',labelKey:'slBright'},{key:'contrast',labelKey:'slContrast'},{key:'shadow',labelKey:'slShadow'},{key:'highlight',labelKey:'slHighlight'}]},
    {titleKey:'adjGrpColor',sliders:[{key:'saturation',labelKey:'slSat'},{key:'warmth',labelKey:'slWarm'}]},
    {titleKey:'adjGrpDetail',sliders:[{key:'sharpness',labelKey:'slSharp'}]},
  ];
  /* Tab "Dasar": hanya 3 slider inti; transformasi (crop/rotasi/flip) di atasnya. */
  const ADJ_BASIC=[
    {titleKey:'adjGrpBasic',sliders:[{key:'brightness',labelKey:'slBright'},{key:'contrast',labelKey:'slContrast'},{key:'saturation',labelKey:'slSat'}]},
  ];
  /* Opsi rasio crop; v kosong = Bebas (tanpa crop). */
  const GEOM_RATIOS=[{v:'',k:'cropFree'},{v:'1:1'},{v:'4:3'},{v:'3:2'},{v:'16:9'},{v:'9:16'}];
  const ADJ_PRESETS={
    reset:{brightness:0,contrast:0,shadow:0,highlight:0,saturation:0,warmth:0,sharpness:0},
    hangat:{brightness:5,contrast:0,shadow:10,highlight:0,saturation:5,warmth:35,sharpness:0},
    sinematik:{brightness:0,contrast:25,shadow:-15,highlight:-10,saturation:-20,warmth:10,sharpness:10},
    produk:{brightness:8,contrast:10,shadow:5,highlight:-5,saturation:12,warmth:5,sharpness:15},
  };
  return {
    imageMode:'edit', imageGenPrompt:'', adj:Object.assign({},ADJ_PRESETS.reset), adjFormat:'png', adjGroups:ADJ_GROUPS,
    adjTab:'basic', geom:{rotate:0,flipH:false,flipV:false,crop:''}, geomRatios:GEOM_RATIOS,
    openImageHistory(){
      const dialog=this.$refs.imageHistoryDialog;
      if(!dialog||dialog.open)return;
      dialog.showModal();
      this.loadHistory();
    },
    get adjCanRun(){ return !!(this.adjSource()&&!this.isProcessing); },
    get canSubmit(){ return this.imageMode==='generate'?!!(this.imageGenPrompt.trim()&&!this.isProcessing):!!(this.prompt.trim()&&!this.isProcessing&&(this.selectedImage||this.selectedTestImage)); },
    get adjHint(){ return this.adjSource()?this.tr('adjHint'):this.tr('adjNeedImg'); },
    get imageOutputVisible(){
      const j=this.currentJob||{}, isGenerated=!!(j.meta&&j.meta.generation==='z-image');
      return !!(this.imgResultView&&((this.imageMode==='generate')===isGenerated));
    },
    get imageCanvasSrc(){
      if(this.imageMode==='generate')return this.imageOutputVisible?this.outputUrl(this.currentJob.output_path):'';
      const j=this.currentJob||{};
      if(this.imgResultView&&j.meta&&j.meta.generation==='z-image')return this.selectedImage||'';
      return this.canvasSrc;
    },
    setImageMode(mode){
      if(!['edit','generate'].includes(mode))return;
      if(this.imageMode===mode)return;
      this.imageMode=mode; this.compareView=false;
      if(mode==='generate')this.showSamples=false;
      this.saveSettings();
    },
    get adjShownGroups(){ return this.adjTab==='basic'?ADJ_BASIC:this.adjGroups; },
    get geomDirty(){ return !!(this.geom.rotate||this.geom.flipH||this.geom.flipV||this.geom.crop); },
    /* Pratinjau transformasi kanvas via CSS (backend menerapkan versi pikselnya). */
    get geomTransform(){
      const t=[];
      if(this.geom.flipH)t.push('scaleX(-1)');
      if(this.geom.flipV)t.push('scaleY(-1)');
      if(this.geom.rotate)t.push(`rotate(${this.geom.rotate}deg)`);
      return t.length?t.join(' '):'none';
    },
    rotateGeom(d){ this.geom.rotate=((this.geom.rotate+d)%360+360)%360; },
    toggleFlip(k){ this.geom[k]=!this.geom[k]; },
    resetGeom(){ this.geom={rotate:0,flipH:false,flipV:false,crop:''}; },
    clearImage(){
      this.selectedImage=''; this.selectedImageName=''; this.selectedImageFile=null;
      this.selectedTestImage=null; this.viewingResult=false; this.compareView=false;
      this.resetGeom(); this.applyPreset('reset');
    },
    get adjDirty(){ return ADJ_KEYS.some(k=>this.adj[k]!==0)||this.geomDirty; },
    applyPreset(name){ Object.assign(this.adj,ADJ_PRESETS[name]||ADJ_PRESETS.reset); },
    async runImageGeneration(){
      if(!this.imageGenPrompt.trim()||this.isProcessing)return;
      this.isProcessing=true;
      try{
        const d=await this.post('/api/generate',{model:'z-image',prompt:this.imageGenPrompt,width:this.resolution,height:this.resolution});
        if(d.job_id){this.trackJob(d.job_id);this.saveSettings();await this.loadHistory();}
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
      finally{this.isProcessing=false;}
    },
    /* Muat kembali job adjust: pilih sumbernya dan pulihkan slider + format. */
    rerunAdjust(job){
      const m=(job&&job.meta)||{};
      if(!m.source)return;
      this.selectTab('image');
      this.setImageMode('edit');
      const n=m.source.split(/[\\/]/).pop();
      this.selectedImage=m.source.startsWith('output/ui/')?'/ui-output/'+n
        :m.source.startsWith('image/test-images/')?'/static/'+n
        :'/output/'+n;
      this.selectedImageName=n;this.selectedTestImage=null;
      this.viewingResult=false;this.compareView=false;
      for(const k of ADJ_KEYS){ if(typeof m[k]==='number')this.adj[k]=m[k]; }
      if(m.format==='jpg'||m.format==='png')this.adjFormat=m.format;
      this.geom={rotate:m.rotate||0,flipH:!!m.flip_h,flipV:!!m.flip_v,crop:m.crop||''};
    },
    // Map the current canvas image back to something /api/image-adjust accepts:
    // uploaded file -> base64; test image / stored output -> project-relative source path.
    adjSource(){
      const s=this.selectedImage||'';
      if(!s)return null;
      if(s.startsWith('data:'))return {data:s,name:this.selectedImageName||'upload.png'};
      if(s.startsWith('/static/'))return {source:'image/test-images/'+decodeURIComponent(s.slice(8))};
      if(s.startsWith('/ui-output/'))return {source:'output/ui/'+decodeURIComponent(s.slice(12))};
      if(s.startsWith('/output/'))return {source:'output/'+decodeURIComponent(s.slice(8))};
      return null;
    },
    async runAdjust(){
      if(this.isProcessing)return;
      const src=this.adjSource();
      if(!src){ this.notify('⚠️',this.tr('notifyFailed'),this.tr('adjNeedImg')); return; }
      this.isProcessing=true;
      const params={format:this.adjFormat};
      for(const k of ADJ_KEYS){ if(this.adj[k])params[k]=this.adj[k]; }
      if(this.geomDirty){
        if(this.geom.rotate)params.rotate=this.geom.rotate;
        if(this.geom.flipH)params.flipH=1;
        if(this.geom.flipV)params.flipV=1;
        if(this.geom.crop)params.crop=this.geom.crop;
      }
      if(src.data){ params.image_data=src.data; params.image_name=src.name; }
      else params.source=src.source;
      try{
        const d=await this.post('/api/image-adjust',params);
        if(d.job_id){ this.trackJob(d.job_id); await this.loadHistory(); }
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.isProcessing=false; }
    },
  };
}
