/* ext/image.js — screen extension for the image screen (unit work area).
   Convention: keep function imageExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function imageExt(I18N){
  Object.assign(I18N.id,{
    adjLbl:'Peningkatan',adjHint:'Geser slider, atur crop/rotasi/flip, lalu terapkan. Hasil tersimpan sebagai versi baru di riwayat.',adjNeedImg:'Pilih gambar atau foto contoh dulu.',adjFmtLbl:'Format keluaran',adjApply:'Terapkan penyesuaian',adjPreviewNote:'Pratinjau langsung hanya perkiraan visual; hasil akhir diproses Pillow saat diterapkan.',fastChipTip:'Mode cepat: sampling lebih sedikit sehingga lebih cepat',imgQualityLbl:'Kualitas',qualLow:'Rendah',qualNormal:'Normal',qualHigh:'Tinggi',qualVeryHigh:'Sangat tinggi',imageMetaDuration:'Waktu proses',imageMetaMode:'Mode',modeFast:'Cepat',modeNormal:'Normal',
    adjGrpLight:'Cahaya',adjGrpColor:'Warna',adjGrpDetail:'Detail',adjGrpBasic:'Dasar',adjGrpAtmos:'Suasana',
    slBright:'Kecerahan',slContrast:'Kontras',slSat:'Saturasi',slSharp:'Ketajaman',slWarm:'Kehangatan',slShadow:'Bayangan',slHighlight:'Sorotan',slClarity:'Kejelasan',slDehaze:'Dehaze',slGrain:'Grain',slVignette:'Vinyet',
    presetReset:'Reset',presetWarm:'Hangat',presetCine:'Sinematik',presetProduct:'Produk',
    tabBasic:'Dasar',tabAdjust:'Penyesuaian',cropLbl:'Rasio crop',cropFree:'Bebas',
    rotL:'Putar 90\u00b0 kiri',rotR:'Putar 90\u00b0 kanan',flipH:'Balik horizontal',flipV:'Balik vertikal',geomReset:'Reset transform',
        imageHistoryOpen:'Riwayat',
      clearImgLbl:'Bersihkan',
        imageModeEdit:'Edit gambar',imageModeGenerate:'Generate gambar',imageModeHeading:'Pilih mode',imageRunEdit:'Jalankan edit',imageRunGenerate:'Buat gambar',
        imagePanelTabs:'Panel gambar',imagePromptTab:'Instruksi AI',
        imageMetaResolution:'Resolusi',imageMetaFormat:'Format',imageMetaSize:'Ukuran file',imageMetaCompleted:'Selesai',
        imageZoomLabel:'Zoom',imageZoomOut:'Perkecil',imageZoomIn:'Perbesar',imageZoomFit:'Pas',
        imagePromptEditLabel:'Instruksi edit foto',imagePromptGenerateLabel:'Deskripsikan gambar',
       imagePromptExamples:'Contoh instruksi',imageEditOptions:'Rasio',imageOptionsTitle:'Opsi',
       imageFooterTip1:'Hasil beserta detailnya (resolusi, format, ukuran file) muncul di sini setelah proses selesai.',
       imageFooterTip2:'Buka tombol "Riwayat" di kanan atas untuk memakai hasil sebelumnya.',
       imageAspectLbl:'Rasio keluaran',aspectAuto:'Asli',imageAdvOpts:'Opsi lanjutan',
       negPromptLbl:'Negative prompt',negPromptPh:'Hal yang dihindari model…',
       seedLbl:'Seed',seedPh:'Kosong = acak',
       imageSourceLabel:'Foto sumber',imageResultLabel:'Pratinjau hasil',
       zImagePromptPh:'Jelaskan gambar yang ingin dibuat…',
       zImageHint:'Perkiraan puncak RAM: 26 GB.',zImageEmpty:'Hasil gambar muncul di sini.',
       imageGenIdeasTitle:'Contoh prompt',
       genIdeaProduct:'Foto produk',genIdeaProductLong:'Foto produk kopi di atas meja kayu, cahaya jendela pagi yang lembut, latar belakang buram, detail tajam.',
       genIdeaLandscape:'Pemandangan',genIdeaLandscapeLong:'Danau tenang saat matahari terbit dengan pegunungan berkabut dan pantulan warna hangat di air.',
       genIdeaPortrait:'Potret',genIdeaPortraitLong:'Potret natural seseorang dengan cahaya jendela lembut, latar polos, ekspresi ramah, detail tajam.',
       genIdeaFood:'Makanan',genIdeaFoodLong:'Hidangan hangat di meja kayu rustic, uap lembut, pencahayaan samping, fotografi makanan yang menggugah selera.',
   });
  Object.assign(I18N.en,{
    adjLbl:'Enhance',adjHint:'Move the sliders, set crop/rotate/flip, then apply. The result is saved as a new version in history.',adjNeedImg:'Pick an image or a sample photo first.',adjFmtLbl:'Output format',adjApply:'Apply adjustments',adjPreviewNote:'Live preview is an approximation; the final result is processed with Pillow when applied.',fastChipTip:'Fast mode: fewer sampling steps for quicker results',imgQualityLbl:'Quality',qualLow:'Low',qualNormal:'Normal',qualHigh:'High',qualVeryHigh:'Very high',imageMetaDuration:'Processing time',imageMetaMode:'Mode',modeFast:'Fast',modeNormal:'Normal',
    adjGrpLight:'Light',adjGrpColor:'Color',adjGrpDetail:'Detail',adjGrpBasic:'Basic',adjGrpAtmos:'Atmosphere',
    slBright:'Brightness',slContrast:'Contrast',slSat:'Saturation',slSharp:'Sharpness',slWarm:'Warmth',slShadow:'Shadows',slHighlight:'Highlights',slClarity:'Clarity',slDehaze:'Dehaze',slGrain:'Film grain',slVignette:'Vignette',
    presetReset:'Reset',presetWarm:'Warm',presetCine:'Cinematic',presetProduct:'Product',
    tabBasic:'Basic',tabAdjust:'Adjust',cropLbl:'Crop ratio',cropFree:'Free',
    rotL:'Rotate 90\u00b0 left',rotR:'Rotate 90\u00b0 right',flipH:'Flip horizontal',flipV:'Flip vertical',geomReset:'Reset transform',
      imageHistoryOpen:'History',
     clearImgLbl:'Clear',
         imageModeEdit:'Edit image',imageModeGenerate:'Generate image',imageModeHeading:'Choose a mode',imageRunEdit:'Run edit',imageRunGenerate:'Create image',
        imagePanelTabs:'Image panel',imagePromptTab:'AI instructions',
        imageMetaResolution:'Resolution',imageMetaFormat:'Format',imageMetaSize:'File size',imageMetaCompleted:'Completed',
        imageZoomLabel:'Zoom',imageZoomOut:'Zoom out',imageZoomIn:'Zoom in',imageZoomFit:'Fit',
        imagePromptEditLabel:'Photo edit instructions',imagePromptGenerateLabel:'Describe the image',
       imagePromptExamples:'Prompt ideas',imageEditOptions:'Ratio',imageOptionsTitle:'Options',
       imageFooterTip1:'Results and their details (resolution, format, file size) appear here once processing completes.',
       imageFooterTip2:'Open the "History" button at the top right to reuse a previous result.',
       imageAspectLbl:'Output ratio',aspectAuto:'Original',imageAdvOpts:'Advanced options',
       negPromptLbl:'Negative prompt',negPromptPh:'Things the model should avoid…',
       seedLbl:'Seed',seedPh:'Blank = random',
       imageSourceLabel:'Source photo',imageResultLabel:'Result preview',
       zImagePromptPh:'Describe the image to create…',
       zImageHint:'Estimated peak RAM: 26 GB.',zImageEmpty:'Your image appears here.',
       imageGenIdeasTitle:'Prompt ideas',
       genIdeaProduct:'Product shot',genIdeaProductLong:'A cup of coffee on a wooden table, soft morning window light, blurred background, sharp detail.',
       genIdeaLandscape:'Landscape',genIdeaLandscapeLong:'A calm lake at sunrise with misty mountains and warm colors reflecting on the water.',
       genIdeaPortrait:'Portrait',genIdeaPortraitLong:'A natural portrait lit by soft window light, plain background, friendly expression, sharp detail.',
       genIdeaFood:'Food',genIdeaFoodLong:'A warm dish on a rustic wooden table, gentle steam, side lighting, appetizing food photography.',
  });
  const ADJ_KEYS=['brightness','contrast','shadow','highlight','saturation','warmth','sharpness','clarity','dehaze','grain','vignette'];
  const ADJ_GROUPS=[
    {titleKey:'adjGrpLight',sliders:[{key:'brightness',labelKey:'slBright'},{key:'contrast',labelKey:'slContrast'},{key:'shadow',labelKey:'slShadow'},{key:'highlight',labelKey:'slHighlight'}]},
    {titleKey:'adjGrpColor',sliders:[{key:'saturation',labelKey:'slSat'},{key:'warmth',labelKey:'slWarm'}]},
    {titleKey:'adjGrpDetail',sliders:[{key:'sharpness',labelKey:'slSharp'}]},
    {titleKey:'adjGrpAtmos',sliders:[{key:'clarity',labelKey:'slClarity'},{key:'dehaze',labelKey:'slDehaze'},{key:'grain',labelKey:'slGrain'},{key:'vignette',labelKey:'slVignette'}]},
  ];
  /* Tab "Dasar": hanya 3 slider inti; transformasi (crop/rotasi/flip) di atasnya. */
  const ADJ_BASIC=[
    {titleKey:'adjGrpBasic',sliders:[{key:'brightness',labelKey:'slBright'},{key:'contrast',labelKey:'slContrast'},{key:'saturation',labelKey:'slSat'}]},
  ];
  /* Opsi rasio crop; v kosong = Bebas (tanpa crop). */
  const GEOM_RATIOS=[{v:'',k:'cropFree'},{v:'1:1'},{v:'4:3'},{v:'3:2'},{v:'16:9'},{v:'9:16'}];
  const ADJ_PRESETS={
    reset:{brightness:0,contrast:0,shadow:0,highlight:0,saturation:0,warmth:0,sharpness:0,clarity:0,dehaze:0,grain:0,vignette:0},
    hangat:{brightness:5,contrast:0,shadow:10,highlight:0,saturation:5,warmth:35,sharpness:0,clarity:0,dehaze:0,grain:0,vignette:8},
    sinematik:{brightness:0,contrast:25,shadow:-15,highlight:-10,saturation:-20,warmth:10,sharpness:10,clarity:12,dehaze:8,grain:10,vignette:22},
    produk:{brightness:8,contrast:10,shadow:5,highlight:-5,saturation:12,warmth:5,sharpness:15,clarity:12,dehaze:8,grain:0,vignette:0},
  };
  return {
    imageMode:'edit', imagePanelTab:'prompt', imageGenPrompt:'', imageZoom:100, imageRefinePreviewPath:'', imageRefinePreviewJobId:'', imageOutputSizeBytes:0, imageOutputSizePath:'', adj:Object.assign({},ADJ_PRESETS.reset), adjFormat:'png', adjGroups:ADJ_GROUPS,
    adjTab:'basic', geom:{rotate:0,flipH:false,flipV:false,crop:''}, geomRatios:GEOM_RATIOS,
    imageAspect:'16:10', imageAspectOptions:['auto','1:1','16:9','16:10','9:16','4:3','3:4'], imageQuality:'high', imageNegative:'', imageSeed:'', imageAdvOpen:false, adjOpen:{},
    /* Ukuran keluaran mode edit mengikuti rasio terpilih; "auto" memakai dimensi foto sumber
       (dibulatkan ke kelipatan 16, luas mendekati 1024²). */
    get editSize(){
      const base={low:512,normal:768,high:1024,veryhigh:2048}[this.imageQuality]||1024;
      if(this.imageAspect==='auto'){
        const img=this.$refs.imageCanvas;
        const w=Number(img&&img.naturalWidth)||0, h=Number(img&&img.naturalHeight)||0;
        if(w&&h){ const k=Math.sqrt(base*base/(w*h));
          return {width:Math.max(256,Math.round(w*k/16)*16),height:Math.max(256,Math.round(h*k/16)*16)}; }
        return {width:base,height:base};
      }
      const map={'1:1':[1024,1024],'16:9':[1344,756],'16:10':[1296,810],'9:16':[756,1344],'4:3':[1184,888],'3:4':[888,1184]};
      const v=map[this.imageAspect]; if(!v)return {width:base,height:base};
      const s=base/1024;
      return {width:Math.max(256,Math.round(v[0]*s/16)*16),height:Math.max(256,Math.round(v[1]*s/16)*16)};
    },
    isAdjOpen(k){ return this.adjOpen[k]!==false; },
    get imageIdeaKeys(){
      return this.imageMode==='generate'
        ? ['genIdeaProduct','genIdeaLandscape','genIdeaPortrait','genIdeaFood']
        : ['chipRemoveObj','chipChangeBg','chipChangeStyle','chipFixLight','chipWarmTone'];
    },
    applyImageIdea(key){
      const text=this.tr(key+'Long');
      if(this.imageMode==='generate'){
        this.imageGenPrompt=text; this.saveSettings();
        this.$nextTick(()=>{ const el=this.$refs.imageGenPromptInput; if(el)el.focus(); });
      } else {
        this.prompt=text; this.saveSettings();
        this.$nextTick(()=>{ const el=this.$refs.promptInput; if(el)el.focus(); });
      }
    },
    toggleAdjGroup(k){ this.adjOpen[k]=!this.isAdjOpen(k); },
    setQuality(q){ const base={low:512,normal:768,high:1024,veryhigh:2048}[q]; if(base)this.resolution=base; this.saveSettings(); },
    openImageHistory(){
      const dialog=this.$refs.imageHistoryDialog;
      if(!dialog||dialog.open)return;
      dialog.showModal();
      this.loadHistory();
    },
    get adjCanRun(){ return !!(this.adjSource()&&!this.isProcessing&&!this.imgJobActive); },
    get canSubmit(){ return this.imageMode==='generate'?!!(this.imageGenPrompt.trim()&&!this.isProcessing):!!(this.prompt.trim()&&!this.isProcessing&&(this.selectedImage||this.selectedTestImage)); },
    get adjHint(){ return this.adjSource()?this.tr('adjHint'):this.tr('adjNeedImg'); },
    get imageCanRefine(){ return !!((this.imageOutputVisible||(this.imageMode==='edit'&&this.selectedImage))&&!this.imgJobActive); },
    get imageOutputVisible(){
      const j=this.currentJob||{}, isGenerated=!!(j.meta&&j.meta.generation==='z-image');
      if(j.type==='adjust')return !!this.imgResultView;
      return !!(this.imgResultView&&((this.imageMode==='generate')===isGenerated));
    },
    get imageCanvasSrc(){
      if(this.imageOutputVisible)return this.outputUrl(this.currentJob.output_path);
      const j=this.currentJob||{};
      if(this.imageRefinePreviewPath&&j.job_id===this.imageRefinePreviewJobId&&['queued','running','failed','cancelled'].includes(j.status))return this.outputUrl(this.imageRefinePreviewPath);
      if(this.imageMode==='generate')return '';
      if(this.imgResultView&&j.meta&&j.meta.generation==='z-image')return this.selectedImage||'';
      return this.canvasSrc;
    },
    get imageResultResolution(){
      const meta=(this.currentJob&&this.currentJob.meta)||{}, img=this.$refs.imageCanvas;
      const width=Number(meta.width)||Number(img&&img.naturalWidth), height=Number(meta.height)||Number(img&&img.naturalHeight)||width;
      return width&&height?`${width}×${height} px`:'—';
    },
    get imageResultFormat(){
      const meta=(this.currentJob&&this.currentJob.meta)||{}, path=String((this.currentJob&&this.currentJob.output_path)||'');
      const ext=(path.match(/\.([a-z0-9]+)$/i)||[])[1];
      return String(meta.format||ext||'—').toUpperCase();
    },
    get imageResultSize(){
      const size=Number(this.imageOutputSizeBytes)||0;
      return size>=1048576?`${(size/1048576).toFixed(1)} MB`:size?`${Math.max(1,Math.round(size/1024))} KB`:'—';
    },
    get imageResultCompleted(){ return this.fmtWhen(this.currentJob)||'—'; },
    get imageResultDuration(){
      const j=this.currentJob||{}, st=Number(j.started_at)||0, en=Number(j.completed_at)||0;
      if(!st||!en||en<=st)return '—';
      return this.fmtElapsed(j);
    },
    get imageResultMode(){
      if(!this.currentJob||!this.currentJob.job_id)return '—';
      const m=this.currentJob.meta||{}; return m.fast_mode===false?this.tr('modeNormal'):this.tr('modeFast');
    },
    jobDurLine(job){
      const when=this.fmtWhen(job); if(!when)return '';
      const st=Number(job&&job.started_at)||0, en=Number(job&&job.completed_at)||0;
      return st&&en&&en>st?`${when} · ${this.fmtElapsed(job)}`:when;
    },
    zoomImage(delta){
      this.imageZoom=Math.max(50,Math.min(200,this.imageZoom+delta));
      this.$nextTick(()=>this.centerImagePreview());
    },
    resetImageZoom(){
      this.imageZoom=100;
      this.$nextTick(()=>this.centerImagePreview());
    },
    centerImagePreview(){
      const viewport=this.$refs.imagePreviewViewport;
      if(!viewport)return;
      viewport.scrollLeft=Math.max(0,(viewport.scrollWidth-viewport.clientWidth)/2);
      viewport.scrollTop=Math.max(0,(viewport.scrollHeight-viewport.clientHeight)/2);
    },
    onImagePreviewLoad(){
      this.resetImageZoom();
      this.loadImageOutputSize();
    },
    async loadImageOutputSize(){
      const job=this.currentJob||{}, path=job.output_path;
      if(!this.imageOutputVisible||!path||(this.imageOutputSizePath===path&&this.imageOutputSizeBytes))return;
      this.imageOutputSizePath=path; this.imageOutputSizeBytes=0;
      try{
        const response=await fetch(this.outputUrl(path),{headers:{Range:'bytes=0-0'}});
        const contentRange=response.headers.get('Content-Range')||'';
        const size=Number((contentRange.match(/\/(\d+)$/)||[])[1]||response.headers.get('Content-Length')||0);
        if(response.ok&&Number.isFinite(size)&&size>0)this.imageOutputSizeBytes=size;
        if(response.body)await response.body.cancel();
      }catch{}
    },
    setImageMode(mode){
      if(!['edit','generate'].includes(mode))return;
      if(this.imageMode===mode)return;
      this.imageMode=mode; this.imagePanelTab='prompt'; this.compareView=false;
      this.saveSettings();
    },
    setImagePanelTab(tab){
      if(tab==='prompt'||(tab==='refine'&&this.imageCanRefine))this.imagePanelTab=tab;
    },
    get adjShownGroups(){ return this.adjTab==='basic'?ADJ_BASIC:this.adjGroups; },
    /* Pratinjau langsung slider: filter CSS + overlay (tint/grain/vinyet) di kanvas.
       Hanya perkiraan visual; hasil akhir tetap diproses Pillow saat Apply. */
    get fxPreviewOn(){ return this.imagePanelTab==='refine'&&!!this.imageCanvasSrc&&!this.compareView; },
    get previewImgStyle(){
      let st='';
      if(this.imageMode==='edit'&&this.geomTransform!=='none')st+='transform:'+this.geomTransform+';';
      if(this.fxPreviewOn){
        const a=this.adj;
        const b=Math.max(.2,1+(a.brightness||0)/100);
        const c=Math.max(.2,(1+(a.contrast||0)/100)*(1+Math.max(0,a.clarity||0)/250)*(1+Math.max(0,a.dehaze||0)/300));
        const s=Math.max(0,1+(a.saturation||0)/100);
        let f='brightness('+b.toFixed(3)+') contrast('+c.toFixed(3)+') saturate('+s.toFixed(3)+')';
        if((a.warmth||0)>0)f+=' sepia('+(a.warmth/100*.45).toFixed(3)+')';
        st+='filter:'+f+';';
      }
      return st;
    },
    get fxTintStyle(){
      const w=this.adj.warmth||0;
      if(!w||!this.fxPreviewOn)return '';
      return 'background:'+(w>0?'rgba(255,150,50,':'rgba(90,150,255,')+Math.min(.4,Math.abs(w)/100*.4).toFixed(2)+')';
    },
    get fxGrainOpacity(){ return (!this.fxPreviewOn?0:Math.min(.6,Math.abs(this.adj.grain||0)/100*.55)).toFixed(2); },
    get fxVignetteStyle(){
      const v=this.adj.vignette||0;
      if(!v||!this.fxPreviewOn)return '';
      return v>0?'box-shadow:inset 0 0 '+(v*1.2)+'% rgba(0,0,0,'+(v/100*.85).toFixed(2)+')'
                :'box-shadow:inset 0 0 '+(-v*1.2)+'% rgba(255,255,255,'+(-v/100*.6).toFixed(2)+')';
    },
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
      this.selectedTestImage=null; this.viewingResult=false; this.compareView=false; this.imagePanelTab='prompt';
      this.resetGeom(); this.applyPreset('reset');
    },
    get adjDirty(){ return ADJ_KEYS.some(k=>this.adj[k]!==0)||this.geomDirty; },
    applyPreset(name){ Object.assign(this.adj,ADJ_PRESETS[name]||ADJ_PRESETS.reset); },
    async runImageGeneration(){
      if(!this.imageGenPrompt.trim()||this.isProcessing)return;
      this.imageRefinePreviewPath=''; this.imageRefinePreviewJobId='';
      this.isProcessing=true;
      try{
        const d=await this.post('/api/generate',{model:'z-image',prompt:this.imageGenPrompt,width:this.resolution,height:this.resolution,negative:this.imageNegative,seed:this.imageSeed});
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
      const job=this.currentJob||{};
      if(this.imageOutputVisible){
        const output=this.outputUrl(job.output_path);
        if(output.startsWith('/ui-output/'))return {source:'output/ui/'+decodeURIComponent(output.slice(11))};
        if(output.startsWith('/output/'))return {source:'output/test-image/'+decodeURIComponent(output.slice(8))};
      }
      const s=this.selectedImage||'';
      if(!s)return null;
      if(s.startsWith('data:'))return {data:s,name:this.selectedImageName||'upload.png'};
      if(s.startsWith('/static/'))return {source:'image/test-images/'+decodeURIComponent(s.slice(8))};
      if(s.startsWith('/ui-output/'))return {source:'output/ui/'+decodeURIComponent(s.slice(12))};
      if(s.startsWith('/output/'))return {source:'output/test-image/'+decodeURIComponent(s.slice(8))};
      return null;
    },
    async runAdjust(){
      if(this.isProcessing)return;
      const previewPath=this.imageOutputVisible?this.currentJob.output_path:'';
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
        if(d.job_id){ this.trackJob(d.job_id); this.imageRefinePreviewPath=previewPath; this.imageRefinePreviewJobId=previewPath?d.job_id:''; await this.loadHistory(); }
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
      finally{ this.isProcessing=false; }
    },
  };
}
