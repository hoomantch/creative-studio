/* ext/video.js — screen extension for the video screen (unit work area).
   Convention: keep function videoExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function videoExt(I18N){
  Object.assign(I18N.id,{
    vPlay:'Putar',vDeleteResult:'Hapus hasil',
    secTranscribe:'Subtitle otomatis (Whisper)',trLang:'Bahasa',trBeam:'Beam size',
    trLangPh:'auto = deteksi otomatis',
    trHint:'Transkripsi audio video jadi file .srt (GPU, faster-whisper). Hasilnya bisa langsung dipakai sebagai subtitle.',
    trRun:'Buat subtitle',trUseSrt:'Pakai hasil transkripsi',
    trDownload:'Unduh SRT untuk ditinjau',trOtherSource:'SRT otomatis dipasangkan ke video asalnya. Buat subtitle untuk video ini atau pilih berkas SRT.',
    secNarrate:'Narasi TTS (Supertonic)',narrTextPh:'Teks narasi…',narrVoice:'Suara',
    narrLang:'Kode bahasa (id/en/…)',
    narrVoiceHint:'M1–M5 suara pria, F1–F5 suara wanita.',narrSpeed:'Kecepatan baca (0,7–2,0)',
    narrSteps:'Langkah sintesis (5–12)',narrRun:'Buat narasi',
    narrHint:'Narasi disintesis jadi .wav (Supertonic 3, CPU). Bisa dicampur ke video lewat panel Audio.',
    narrUseAudio:'Pakai sebagai audio video',needNarrText:'Isi teks narasi terlebih dahulu.',
    narrPickResult:'Pilih hasil narasi',narrDownload:'Unduh WAV',
     chipMomen:'Deteksi scene',chipSaveFrames:'Simpan frame jadi gambar',vCut:'Potong',vMerge:'Gabung',
     sceneEdlRun:'Buat draft EDL',sceneEdlHint:'Analisis scene dan susun potongan otomatis. Belum merender MP4.',
     sceneEdlTitle:'Draft EDL',sceneEdlSummary:'{n} segmen dipilih · {duration} / target {target}',
     sceneEdlTargetOk:'Target sesuai',sceneEdlTargetReview:'Perlu tinjau',
     sceneEdlTargetWarning:'Total segmen di luar toleransi target; atur pilihan sebelum dirender.',
      sceneEdlSegment:'Segmen {n}',sceneEdlDuration:'Durasi {d}',sceneEdlScore:'Skor {score}',sceneEdlPreview:'Ke segmen',
     sceneEdlMoveUp:'Naikkan urutan',sceneEdlMoveDown:'Turunkan urutan',sceneEdlSave:'Unduh EDL JSON',
     sceneEdlNeedEntry:'Pilih minimal satu segmen sebelum menyimpan.',
     chipCompile:'Kompilasi',hintCompile:'Pilih video (1–20) dan atur durasi akhir; momen terbaik dipilih otomatis dari adegan, gerakan, dan audio (tepuk tangan/teriakan), lalu digabung dengan transisi halus.',
     compileModeAria:'Mode kompilasi',compileModeAuto:'Pilih momen otomatis',compileModeSequence:'Urutan manual',
      compileSequenceHint:'Potongan dipilih otomatis dari video di trek Urutan, lalu diurutkan mengikuti susunan klip.',
     compileSequenceEmpty:'Tambahkan klip melalui tombol Tambah klip di trek Urutan pada timeline.',
     compileSequenceReady:'{n} klip · durasi sumber {t}',tlSeqConfigure:'Atur kompilasi',
    multiPickCompile:'Pilih video (1–20)',needOneVideo:'Pilih minimal 1 video terlebih dahulu.',compileTarget:'Durasi akhir (detik)',trNone:'Tanpa transisi',
    compileThr:'Ambang deteksi (0–1)',compileSeg:'Ukuran segmen (detik)',compileShare:'Porsi maks per video (0–1)',
    sumCompile:'Kompilasi momen {t} dtk',
    vPlusText:'+ Teks',vPlusAudio:'+ Audio',vActions:'Aksi cepat',hintConcat:'Pilih minimal 2 video untuk digabung (format/codec harus sama).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Teks',tlAudio:'Audio',
    tlPickFirst:'Pilih video dulu untuk melihat timeline.',tlNoText:'Belum ada layer teks.',tlNoAudio:'Belum ada layer audio.',
    tlNote:'Track teks/audio mengikuti job terakhir yang memakai op tersebut.',
     tlSeqTrack:'Urutan',tlSeqAdd:'+ Tambah klip',tlSeqEmpty:'Belum ada urutan — tambah klip dari panel Media.',tlSeqMoveLeft:'Geser ke awal',tlSeqMoveRight:'Geser ke akhir',tlSeqRemove:'Hapus dari urutan',tlSeqTotal:'Total {t}',
    vidPresetLbl:'Preset ekspor',vidPresetTarget:'Durasi target (detik)',vidPresetSave:'Simpan preset',vidPresetOk:'Preset proyek disimpan',tlStoryAria:'Pratinjau storyboard urutan',tlSeqTrans:'Transisi masuk',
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
    /* editor ala CapCut: media | pratinjau + timeline | inspector bertab */
    vidLibrary:'Media',vidResults:'Hasil',vidAddMedia:'Tambah video',vidDropHint:'Tarik & lepas video ke sini atau klik untuk pilih banyak file',
    vidPickHint:'Klik klip untuk memilih · centang untuk pilih banyak (kompilasi/gabung/transisi).',vidSelectAll:'Pilih semua',
    vidNoVideos:'Belum ada video. Unggah untuk mulai.',multiPickAdd:'Pilih {name} untuk multi-pilih',multiMax:'Maksimal 20 video untuk fitur ini.',
    vidFilterAll:'Semua',vidFilterProject:'Proyek',vidFilterResults:'Hasil',vidGroupProject:'Proyek',vidGroupResults:'Hasil render',
    vidSearchPh:'Cari nama video…',vidSearchAria:'Cari video di panel Media',vidSearchGroupAria:'Filter sumber video',
    vidNoMatch:'Tidak ada video yang cocok.',vidShowAllMedia:'Tampilkan semua',
    vidProjectDefault:'Umum',vidNewProject:'+ Proyek',vidProjectAria:'Pilih proyek video',vidCreateProject:'Buat proyek',vidProjectNamePh:'Nama proyek, mis. Promo produk',vidProjCreated:'Proyek dibuat',vidProjNameReq:'Nama proyek wajib diisi',
    vidRename:'Ubah nama',vidRenamePh:'Nama proyek baru…',vidRenameSave:'Simpan',vidDelete:'Hapus',vidRenameOk:'Nama proyek diperbarui',vidProjNeed:'Pilih proyek terlebih dahulu.',
    delProjTitle:'Hapus proyek ini?',delProjBody:'Folder proyek dan media di dalamnya dihapus; hasil render dikembalikan ke proyek Umum.',delProjOk:'Proyek dihapus',
    vidPreview:'Pratinjau',vidSource:'Sumber',vidResult:'Hasil',vidEmptyStage:'Unggah video atau pilih klip di panel Media untuk mulai.',
    vPauseLbl:'Jeda',vidSeekAria:'Posisi pemutaran',vidBack5:'Mundur 5 detik',vidFwd5:'Maju 5 detik',vidFullscreen:'Layar penuh',
    vidSeekHint:'Klik untuk melompat ke posisi',
     vidInspector:'Alat',toolEditGroup:'Edit',toolCreateGroup:'Buat',toolKlip:'Klip',toolMomen:'Momen',toolTransisi:'Transisi',toolWarna:'Warna',toolTeks:'Teks',toolAudio:'Audio',
     secInfo:'Info & analisis',secCut:'Potong',secFrames:'Simpan frame',secCompile:'Kompilasi',
     secScenes:'Scene → draft EDL',secConcat:'Gabung video',usePlayhead:'Pakai playhead',
    vidPickClip:'Pilih klip di panel Media untuk memakai alat ini.',
    transitionHint:'Centang minimal 2 video di panel Media, lalu atur transisi di sini.',
     vidTrackResults:'Hasil',vidBadgeResult:'hasil',vidBadgeUpload:'unggahan',
     toolGenerate:'Generasi AI',genTitle:'Buat video dengan AI',genTextMode:'Teks → video',genImageMode:'Gambar → video',
     genPromptPh:'Jelaskan video yang ingin dibuat…',genImagePick:'Pilih gambar awal',genImageClear:'Hapus gambar',
     genPresetLbl:'Resolusi & durasi',genPresetShort:'Singkat · 512×320 · 17 frame · 20 langkah',
     genPresetStandard:'Standar · 832×480 · 41 frame · 30 langkah',
      genHint:'Model Wan 2.2 lokal. Job berat memakai RAM/GPU besar dan menjeda model lokal sementara.',
      genModelChecking:'Memeriksa tiga berkas model Wan 2.2…',genModelReady:'Model Wan 2.2 siap digunakan.',
      genModelMissing:'Berkas model belum lengkap: {files}. Periksa layar Sistem.',genModelCheckFailed:'Status model tidak dapat diperiksa.',
      genModelRefresh:'Periksa ulang',genPresetTextHint:'Mode teks memakai preset standar. Preset singkat memerlukan gambar sumber.',
      genModelCheckingShort:'Memeriksa',genModelReadyShort:'Siap',genModelMissingShort:'Belum lengkap',genModelCheckFailedShort:'Tak diketahui',
     genNeedPrompt:'Tulis prompt untuk membuat video.',genNeedSource:'Pilih gambar awal untuk mode gambar ke video.',
     genImageTooBig:'Gambar awal terlalu besar (maksimal 15 MB).',
     genImageType:'Gunakan gambar PNG, JPEG, atau WebP.',
  });
  Object.assign(I18N.en,{
    vPlay:'Play',vDeleteResult:'Delete result',
    secTranscribe:'Auto subtitles (Whisper)',trLang:'Language',trBeam:'Beam size',
    trLangPh:'auto = auto-detect',
    trHint:'Transcribe the video audio into an .srt file (GPU, faster-whisper). The result can be used directly as subtitles.',
    trRun:'Generate subtitles',trUseSrt:'Use transcript result',
    trDownload:'Download SRT for review',trOtherSource:'Automatic subtitles are tied to their source video. Generate subtitles for this video or choose an SRT file.',
    secNarrate:'TTS narration (Supertonic)',narrTextPh:'Narration text…',narrVoice:'Voice',
    narrLang:'Language code (id/en/…)',
    narrVoiceHint:'M1–M5 male voices, F1–F5 female voices.',narrSpeed:'Speech speed (0.7–2.0)',
    narrSteps:'Synthesis steps (5–12)',narrRun:'Generate narration',
    narrHint:'Narration is synthesized to .wav (Supertonic 3, CPU). It can be mixed into a video via the Audio panel.',
    narrUseAudio:'Use as video audio',needNarrText:'Type narration text first.',
    narrPickResult:'Choose a narration result',narrDownload:'Download WAV',
     chipMomen:'Scene detection',chipSaveFrames:'Save frames as images',vCut:'Cut',vMerge:'Merge',
     sceneEdlRun:'Build EDL draft',sceneEdlHint:'Analyze scenes and assemble suggested segments. Does not render an MP4.',
     sceneEdlTitle:'EDL draft',sceneEdlSummary:'{n} segments selected · {duration} / target {target}',
     sceneEdlTargetOk:'Target met',sceneEdlTargetReview:'Review',
     sceneEdlTargetWarning:'Segment total is outside the target tolerance; review it before rendering.',
      sceneEdlSegment:'Segment {n}',sceneEdlDuration:'Duration {d}',sceneEdlScore:'Score {score}',sceneEdlPreview:'Go to segment',
     sceneEdlMoveUp:'Move up',sceneEdlMoveDown:'Move down',sceneEdlSave:'Download EDL JSON',
     sceneEdlNeedEntry:'Select at least one segment before saving.',
     chipCompile:'Compile',hintCompile:'Pick videos (1–20) and a final duration; the best moments are chosen automatically from scenes, motion, and audio (claps/cheers), then joined with smooth transitions.',
     compileModeAria:'Compile mode',compileModeAuto:'Auto-select highlights',compileModeSequence:'Manual sequence',
      compileSequenceHint:'Highlights are selected automatically from the Sequence track, then follow the clips’ order.',
     compileSequenceEmpty:'Add clips with Add clip in the Timeline Sequence track first.',
     compileSequenceReady:'{n} clips · {t} source duration',tlSeqConfigure:'Set up compile',
    multiPickCompile:'Pick videos (1–20)',needOneVideo:'Pick at least 1 video first.',compileTarget:'Final duration (sec)',trNone:'No transition',
    compileThr:'Detection threshold (0-1)',compileSeg:'Segment size (sec)',compileShare:'Max share per video (0-1)',
    sumCompile:'Compile highlights {t}s',
    vPlusText:'+ Text',vPlusAudio:'+ Audio',vActions:'Quick actions',hintConcat:'Pick at least 2 videos to merge (same format/codec).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Text',tlAudio:'Audio',
    tlPickFirst:'Pick a video first to see the timeline.',tlNoText:'No text layer yet.',tlNoAudio:'No audio layer yet.',
    tlNote:'Text/audio tracks follow the latest job that used that op.',
     tlSeqTrack:'Sequence',tlSeqAdd:'+ Add clip',tlSeqEmpty:'No sequence yet — add clips from the Media panel.',tlSeqMoveLeft:'Move earlier',tlSeqMoveRight:'Move later',tlSeqRemove:'Remove from sequence',tlSeqTotal:'Total {t}',
    vidPresetLbl:'Export preset',vidPresetTarget:'Target duration (sec)',vidPresetSave:'Save preset',vidPresetOk:'Project preset saved',tlStoryAria:'Sequence storyboard preview',tlSeqTrans:'Enter transition',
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
    /* CapCut-style editor: media | preview + timeline | tabbed inspector */
    vidLibrary:'Media',vidResults:'Results',vidAddMedia:'Add videos',vidDropHint:'Drag & drop videos here or click to choose multiple files',
    vidPickHint:'Click a clip to select · tick to multi-select (compile/merge/transition).',vidSelectAll:'Select all',
    vidNoVideos:'No videos yet. Upload to start.',multiPickAdd:'Select {name} for multi-select',multiMax:'Up to 20 videos for this feature.',
    vidFilterAll:'All',vidFilterProject:'Project',vidFilterResults:'Results',vidGroupProject:'Project',vidGroupResults:'Rendered results',
    vidSearchPh:'Search video name…',vidSearchAria:'Search videos in Media panel',vidSearchGroupAria:'Filter video source',
    vidNoMatch:'No matching videos.',vidShowAllMedia:'Show all',
    vidProjectDefault:'General',vidNewProject:'+ Project',vidProjectAria:'Select video project',vidCreateProject:'Create project',vidProjectNamePh:'Project name, e.g. Product promo',vidProjCreated:'Project created',vidProjNameReq:'Project name is required',
    vidRename:'Rename',vidRenamePh:'New project name…',vidRenameSave:'Save',vidDelete:'Delete',vidRenameOk:'Project name updated',vidProjNeed:'Pick a project first.',
    delProjTitle:'Delete this project?',delProjBody:'The project folder and its media are deleted; rendered results return to the General project.',delProjOk:'Project deleted',
    vidPreview:'Preview',vidSource:'Source',vidResult:'Result',vidEmptyStage:'Upload a video or pick a clip in the Media panel to start.',
    vPauseLbl:'Pause',vidSeekAria:'Playback position',vidBack5:'Back 5 seconds',vidFwd5:'Forward 5 seconds',vidFullscreen:'Fullscreen',
    vidSeekHint:'Click to jump to that position',
     vidInspector:'Tools',toolEditGroup:'Edit',toolCreateGroup:'Create',toolKlip:'Clip',toolMomen:'Highlights',toolTransisi:'Transition',toolWarna:'Color',toolTeks:'Text',toolAudio:'Audio',
     secInfo:'Info & analysis',secCut:'Cut',secFrames:'Save frames',secCompile:'Compile',
     secScenes:'Scene → EDL draft',secConcat:'Merge videos',usePlayhead:'Use playhead',
    vidPickClip:'Pick a clip in the Media panel to use these tools.',
    transitionHint:'Tick at least 2 videos in the Media panel, then set the transition here.',
     vidTrackResults:'Results',vidBadgeResult:'result',vidBadgeUpload:'upload',
     toolGenerate:'AI generation',genTitle:'Generate a video with AI',genTextMode:'Text → video',genImageMode:'Image → video',
     genPromptPh:'Describe the video to create…',genImagePick:'Choose starting image',genImageClear:'Clear image',
     genPresetLbl:'Resolution & length',genPresetShort:'Short · 512×320 · 17 frames · 20 steps',
     genPresetStandard:'Standard · 832×480 · 41 frames · 30 steps',
      genHint:'Local Wan 2.2 model. Heavy jobs use substantial RAM/GPU and pause the local model temporarily.',
      genModelChecking:'Checking the three Wan 2.2 model files…',genModelReady:'Wan 2.2 is ready to use.',
      genModelMissing:'Model files are missing: {files}. Check the System screen.',genModelCheckFailed:'Could not check model status.',
      genModelRefresh:'Check again',genPresetTextHint:'Text mode uses the Standard preset. Short requires a starting image.',
      genModelCheckingShort:'Checking',genModelReadyShort:'Ready',genModelMissingShort:'Incomplete',genModelCheckFailedShort:'Unknown',
     genNeedPrompt:'Write a prompt to generate a video.',genNeedSource:'Choose a starting image for image-to-video.',
     genImageTooBig:'Starting image is too large (maximum 15 MB).',
     genImageType:'Use a PNG, JPEG, or WebP image.',
  });
  return {
    /* ===== state ===== */
    vidTool:'klip', vidPanel:'media', playerView:'source', playerPlaying:false, playerTime:0, playerDur:0,
     videoGenMode:'text',videoGenPreset:'standard',videoGenPrompt:'',videoGenImageData:'',videoGenImageName:'',
     videoGenModelState:'checking',videoGenMissingFiles:[],
     sceneEdlJobId:'',sceneEdlResult:null,sceneEdlEntries:[],
    compileMode:'auto',
    videoDur:{}, videoDragOver:false,
    videoMulti:[], vidLibKind:'project', vidSearch:'', vidSequence:[],
    vidPreset:{ratio:'16:9',target:30,transition:'fade'}, vidSeqTrans:{},
    seqDragIdx:-1, seqDragOver:-1,
    vidProjects:[], vidProject:'', vidNewProj:false, vidNewProjName:'',
    vidRenameProj:false, vidRenameName:'',
    opSpeed:{factor:1,ramp:false,factorEnd:2},
    opVolume:100,
    opTrans:{type:'fade',duration:0.5},
    opCompile:{target:30,transition:'fade',duration:0.4,threshold:0.3,segment:10,maxShare:0.6},
    opColor:{brightness:0,contrast:0,saturation:0,warmth:0},
    opRatio:'16:9',
    opSub:{text:'',srtPath:'',srtName:'',srtSource:'',fontsize:28,position:'bottom'},
    narrationJobId:'',
    opAudio:{path:'',name:'',mix:false},
    opWm:{text:'',fontsize:28,opacity:0.5,position:'bottom-right'},
    opTr:{language:'auto',beam:5},
    opNar:{text:'',voice:'M1',lang:'id',speed:1.0,steps:8},
    auxBusy:'',auxErr:'',auxMsg:'',auxKind:'',

    /* ===== getters ===== */
    vidKind(v){ return String((v&&v.path)||'').startsWith('output/')?'results':'project'; },
    get vidCounts(){
      const c={all:0,project:0,results:0};
      for(const v of (this.videos||[])){
        if(this.vidProject&&this.vidProjectOf(v)!==this.vidProject)continue;
        c.all++; c[this.vidKind(v)]++;
      }
      return c;
    },
    get vidFilteredVideos(){
      const q=String(this.vidSearch||'').trim().toLowerCase();
      return (this.videos||[]).filter(v=>{
        if(this.vidProject&&this.vidProjectOf(v)!==this.vidProject)return false;
        if(this.vidLibKind!=='all'&&this.vidKind(v)!==this.vidLibKind)return false;
        if(!q)return true;
        return (String(v.name||'')+' '+String(v.path||'')).toLowerCase().includes(q);
      });
    },
    get vidGroupedVideos(){
      const list=this.vidFilteredVideos;
      if(!this.vidProject){
        const order=[]; const map=new Map();
        for(const v of list){ const pid=this.vidProjectOf(v); if(!map.has(pid)){map.set(pid,[]);order.push(pid);} map.get(pid).push(v); }
        return order.map(pid=>{
          const p=(this.vidProjects||[]).find(x=>x.id===pid);
          return {key:'proj-'+pid,label:(p&&p.name)||this.tr('vidProjectDefault'),items:map.get(pid)};
        });
      }
      return [
        {key:'project',label:this.tr('vidGroupProject')},
        {key:'results',label:this.tr('vidGroupResults')},
      ].map(g=>Object.assign(g,{items:list.filter(v=>this.vidKind(v)===g.key)}))
       .filter(g=>g.items.length);
    },
    get vidShowingResult(){ return this.playerView==='result'&&!!this.curVideoResultUrl; },
    get vidPlayerSrc(){ return this.vidShowingResult?this.curVideoResultUrl:this.sourceUrl(); },
     get compileVideos(){ return (this.videoMulti&&this.videoMulti.length)?this.videoMulti:(this.selectedVideo?[this.selectedVideo]:[]); },
     get sceneEdlAvailable(){
       return !!(this.sceneEdlJobId&&this.sceneEdlJobId===this.currentJob?.job_id&&this.sceneEdlEntries.length);
     },
     get sceneEdlSelectedCount(){ return this.sceneEdlEntries.filter(e=>e.selected).length; },
     get sceneEdlSelectedDuration(){
       return this.sceneEdlEntries.reduce((sum,e)=>sum+(e.selected?Math.max(0,(Number(e.source_end)||0)-(Number(e.source_start)||0)):0),0);
     },
     get sceneEdlWithinTarget(){
       const target=Number(this.sceneEdlResult?.target_duration)||0;
       const tolerance=Number(this.sceneEdlResult?.tolerance)||0.5;
       return target>0&&Math.abs(this.sceneEdlSelectedDuration-target)<=tolerance;
     },
    get curVideoResultUrl(){
      const j=this.currentJob;
      if(!j||j.type!=='video'||j.status!=='completed')return '';
      const o=j.meta&&j.meta.out;
      return o?this.videoPathUrl(o):'';
    },
    get vidJobActive(){ const j=this.currentJob; return !!(j&&j.type==='video'&&['queued','running'].includes(j.status)); },
    get deletableJob(){
      const ok=j=>!!(j&&j.type==='video'&&j.status==='completed'&&((j.meta&&j.meta.out)||j.output_path));
      if(ok(this.currentJob))return this.currentJob;
      return this.jobsOfType('video').find(ok)||null;
    },
    get exportUrl(){
      const j=this.jobsOfType('video').find(x=>x.status==='completed'&&x.meta&&x.meta.out);
      const u=j?this.videoPathUrl(j.meta.out):'';
      return u||this.curVideoResultUrl;
    },
    get timelineResults(){ return this.jobsOfType('video').filter(j=>j.status==='completed'&&j.meta&&j.meta.out).slice(0,12); },
    get timelineText(){ return this.jobsOfType('video').find(j=>j.status==='completed'&&j.meta&&j.meta.op==='subtitle')||null; },
    get timelineAudio(){ return this.jobsOfType('video').find(j=>j.status==='completed'&&j.meta&&j.meta.op==='audio')||null; },
    get lastTrJob(){
      const source=String(this.selectedVideo||'').replace(/\\/g,'/');
      if(!source)return null;
      return this.jobsOfType('video').find(j=>{
        const m=j.meta;
        return j.status==='completed'&&m?.op==='transcribe'&&m.out
          &&String(m.inputs?.[0]||m.video||'').replace(/\\/g,'/')===source;
      })||null;
    },
    get transcriptSourceMismatch(){
      return !!this.opSub.srtSource&&this.opSub.srtSource!==String(this.selectedVideo||'').replace(/\\/g,'/');
    },
    get narrationJobs(){
      return this.jobsOfType('video').filter(j=>j.status==='completed'&&j.meta?.op==='narrate'&&j.meta.out);
    },
    get selectedNarration(){
      return this.narrationJobs.find(j=>j.job_id===this.narrationJobId)||null;
    },
    narrationLabel(job){
      const project=this.vidProjects.find(p=>p.id===this.jobProject(job));
      return [this.baseName(job.meta.out),project?.name,this.fmtWhen(job)].filter(Boolean).join(' · ');
    },

    /* ===== player / preview (ala CapCut) ===== */
    playSelected(){ const v=this.$refs&&this.$refs.stagePlayer; if(!v)return; try{v.currentTime=0;}catch(e){} v.play().catch(()=>{}); },
    focusPanel(id){ const el=this.$refs&&this.$refs[id]; if(el)el.scrollIntoView({behavior:'smooth',block:'center'}); },
    fmtSigned(x){ const n=Number(x)||0; return (n>0?'+':'')+String(Math.round(n*100)/100); },
    fmtClock(sec){
      const s=Number(sec); if(!isFinite(s)||s<=0)return '0:00';
      const t=Math.floor(s), h=Math.floor(t/3600), m=Math.floor((t%3600)/60), r=t%60;
      return h?`${h}:${String(m).padStart(2,'0')}:${String(r).padStart(2,'0')}`:`${m}:${String(r).padStart(2,'0')}`;
    },
    fmtSize(bytes){
      const n=Number(bytes)||0; if(n<1024)return n+' B'; if(n<1048576)return Math.round(n/1024)+' KB';
      if(n<1073741824)return (n/1048576).toFixed(1)+' MB'; return (n/1073741824).toFixed(2)+' GB';
    },
    videoPathUrl(p){
      if(!p)return '';
      const s=String(p).replace(/\\/g,'/');
      let u;
      if(s.startsWith('output/ui/'))u='/ui-output/'+s.slice('output/ui/'.length);
      else if(s.startsWith('output/'))u='/output-root/'+s.slice('output/'.length);
      else u='/'+s.replace(/^\/+/,'');
      return u.split('/').map((x,i)=>i?encodeURIComponent(x):x).join('/');
    },
    videoDuration(p){ return Number(this.videoDur&&this.videoDur[p])||0; },
    vidMediaMeta(v){
      const parts=[], d=this.videoDuration(v.path);
      if(d>0)parts.push(this.fmtClock(d));
      if(v.size)parts.push(this.fmtSize(v.size));
      const p=String(v.path||'');
      if(p.startsWith('output/ui/'))parts.push(this.tr('vidBadgeResult'));
      else if(p.startsWith('projects/'))parts.push(this.tr('vidBadgeUpload'));
      return parts.join(' · ');
    },
    probeVideoDur(path){
      if(!path)return;
      if(!this._durTried)this._durTried={};
      if(this._durTried[path])return;
      this._durTried[path]=1;
      try{
        const el=document.createElement('video'); el.preload='metadata'; el.muted=true;
        el.onloadedmetadata=()=>{ const d=Number(el.duration); if(isFinite(d)&&d>0){ const m=Object.assign({},this.videoDur); m[path]=d; this.videoDur=m; } el.removeAttribute('src'); try{el.load();}catch(e){} };
        el.onerror=()=>{};
        el.src=this.videoPathUrl(path);
      }catch(e){}
    },
    async loadVideos(){
      if(!this._vidProjLoaded){ this._vidProjLoaded=true; try{const s=localStorage.getItem('cs-vid-project'); if(s!==null)this.vidProject=s;}catch{} this.loadVidProjects(); }
      if(!await this.loadList('videos','/api/videos'))return;
      if(!this._vidKindTouched&&this.vidLibKind==='project'&&!this.vidCounts.project&&this.vidCounts.results)this.vidLibKind='all';
      (this.videos||[]).slice(0,80).forEach(v=>this.probeVideoDur(v.path));
    },
    setVidLibKind(k){ this.vidLibKind=k; this._vidKindTouched=true; },

    /* ===== proyek video (sistem proyek sederhana) ===== */
    vidProjectOf(v){
      if(v&&v.project)return v.project;
      const p=String((v&&v.path)||'');
      if(p.startsWith('projects/')){ const parts=p.split('/'); return parts.length>=3?parts[1]:'umum'; }
      return 'umum';
    },
    vidProjLabel(p){ const n=(p&&p.name)||this.tr('vidProjectDefault'); return p&&p.media?n+' · '+p.media:n; },
    async loadVidProjects(){
      try{ const d=await (await fetch('/api/projects')).json(); this.vidProjects=(d&&d.projects)||[]; }catch(e){ this.vidProjects=this.vidProjects||[]; }
      if(this.vidProject && !this.vidProjects.some(p=>p.id===this.vidProject)) this.vidProject='';
    },
    setVidProject(id){ this.vidProject=id||''; try{localStorage.setItem('cs-vid-project',this.vidProject);}catch{} this.loadVidPreset(); },
    loadVidPreset(){
      const p=(this.vidProjects||[]).find(x=>x.id===this.vidProject);
      this.vidPreset=(p&&p.preset)?Object.assign({},p.preset):{ratio:'16:9',target:30,transition:'fade'};
    },
    setVidPresetRatio(r){ this.vidPreset.ratio=r; },
    setSeqTrans(p,tr){ this.vidSeqTrans[p]=tr; },
    seqDragStart(e,i){ this.seqDragIdx=i; if(e&&e.dataTransfer){ e.dataTransfer.effectAllowed='move'; e.dataTransfer.setData('text/plain',String(i)); } },
    seqDragOverAt(i){ this.seqDragOver=i; },
    seqDragEnd(){ this.seqDragIdx=-1; this.seqDragOver=-1; },
    seqDrop(e,i){
      e.preventDefault();
      let from=this.seqDragIdx;
      if(from<0&&e&&e.dataTransfer)from=Number(e.dataTransfer.getData('text/plain'));
      if(!Number.isInteger(from)||from<0||from>=this.vidSequence.length||from===i){ this.seqDragEnd(); return; }
      const a=[...this.vidSequence]; const [m]=a.splice(from,1); a.splice(i,0,m);
      this.vidSequence=a; this.seqDragEnd();
    },
    saveProjectPreset(){
      if(!this.vidProject){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('vidProjNeed')); return; }
      const pr=this.vidPreset;
      this.post('/api/projects',{action:'preset',id:this.vidProject,ratio:pr.ratio,target:pr.target,transition:pr.transition}).then(d=>{
        if(d&&d.ok){ this.vidProjects=(this.vidProjects||[]).map(x=>x.id===d.id?Object.assign({},x,{preset:d.preset}):x); this.notify('✅',this.tr('vidPresetOk'),this.vidProject); }
        else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }).catch(e=>this.notify('⚠️',this.tr('notifyFailed'),e.message));
    },
    refreshVid(){ this.loadVidProjects(); this.loadVideos(); },
    toggleVidNewProj(){ this.vidNewProj=!this.vidNewProj; if(this.vidNewProj)this.$nextTick(()=>{ const i=this.$refs.vidNewProjInput; if(i)i.focus(); }); },
    async createVidProject(){
      const name=String(this.vidNewProjName||'').trim();
      if(!name){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('vidProjNameReq')); return; }
      try{
        const d=await this.post('/api/projects',{name});
        if(d&&d.id){
          this.vidProjects=[...(this.vidProjects||[]),{id:d.id,name:d.name,media:0}];
          this.setVidProject(d.id); this.vidNewProj=false; this.vidNewProjName='';
          this.notify('✅',this.tr('vidProjCreated'),d.name);
          await this.loadVideos();
        }else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },
    startVidRename(){
      if(!this.vidProject){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('vidProjNeed')); return; }
      const p=(this.vidProjects||[]).find(x=>x.id===this.vidProject);
      this.vidRenameName=(p&&p.name)||''; this.vidRenameProj=true;
      this.$nextTick(()=>{ const i=this.$refs.vidRenameInput; if(i){ i.focus(); i.select(); } });
    },
    cancelVidRename(){ this.vidRenameProj=false; },
    async saveVidRename(){
      const name=String(this.vidRenameName||'').trim();
      if(!name){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('vidProjNameReq')); return; }
      try{
        const d=await this.post('/api/projects',{action:'rename',id:this.vidProject,name});
        if(d&&d.ok){
          this.vidProjects=(this.vidProjects||[]).map(x=>x.id===d.id?Object.assign({},x,{name:d.name}):x);
          this.vidRenameProj=false;
          this.notify('✅',this.tr('vidRenameOk'),d.name);
        }else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },
    askDeleteVidProject(){
      if(!this.vidProject){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('vidProjNeed')); return; }
      this.pendingConfirm={kind:'deleteProject',id:this.vidProject,titleKey:'delProjTitle',bodyKey:'delProjBody'};
    },
    async doDeleteVidProject(id){
      if(!id)return;
      try{
        const d=await this.post('/api/projects',{action:'delete',id});
        if(d&&d.ok){
          this.vidProjects=(this.vidProjects||[]).filter(x=>x.id!==id);
          if(this.vidProject===id)this.vidProject='';
          this.vidRenameProj=false;
          try{ localStorage.setItem('cs-vid-project',this.vidProject); }catch{}
          this.notify('🗑️',this.tr('delProjOk'),id);
          await this.loadVidProjects(); await this.loadVideos();
        }else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },

    /* ===== media bin / tabs ===== */
    openVidPanel(p){ this.vidPanel=p; if(p==='results')this.loadHistory(); },
    setVidTool(t){ this.vidTool=t; },
    setVideoToolForAction(a){
       const m={analyze:'klip',clip:'klip',extract:'klip',speed:'klip',ratio:'klip',scenes:'momen',concat:'momen',compile:'momen',generate:'generate',
                transition:'transisi',color:'warna',subtitle:'teks',watermark:'teks',volume:'audio',audio:'audio'};
       const t=m[a]; if(t)this.vidTool=t;
     },
     sceneEdlTime(value){
       const n=Math.max(0,Number(value)||0);
       return this.fmtClock(n)+'.'+Math.floor(n*10)%10;
     },
     syncSceneEdl(){
       const job=this.currentJob, action=String(job?.meta?.action||'');
       if(!job||job.type!=='video'||job.status!=='completed'||!action.startsWith('scenes')||job.job_id===this.sceneEdlJobId)return;
       let data=job.result;
       if(typeof data==='string'){ try{data=JSON.parse(data);}catch{return;} }
       if(!data||!Array.isArray(data.entries))return;
       this.sceneEdlJobId=job.job_id;
       this.sceneEdlResult=data;
       this.sceneEdlEntries=data.entries.map((entry,index)=>({
         ...entry,
         source_start:Number(entry.source_start)||0,
         source_end:Number(entry.source_end)||0,
         selected:true,
       }));
     },
     sceneEdlMoveEntry(index,delta){
       const next=[...this.sceneEdlEntries], target=index+delta;
       if(target<0||target>=next.length)return;
       const [entry]=next.splice(index,1); next.splice(target,0,entry);
       this.sceneEdlEntries=next;
     },
     sceneEdlToggleEntry(index,selected){
       this.sceneEdlEntries=this.sceneEdlEntries.map((entry,i)=>i===index?{...entry,selected:!!selected}:entry);
     },
     seekSceneEdlEntry(entry){
       const source=String(this.currentJob?.meta?.video||this.sceneEdlResult?.source||'');
       const changed=!!source&&source!==this.selectedVideo;
       if(changed)this.selectVideo(source);
       this.playerView='source';
       const start=Math.max(0,Number(entry?.source_start)||0), player=this.$refs&&this.$refs.stagePlayer;
       this.playerTime=start;
       if(player){
         const seek=()=>{try{player.currentTime=start;}catch{} this.playerTime=start;};
         if(changed||player.readyState<1)player.addEventListener('loadedmetadata',seek,{once:true});
         else seek();
       }
     },
     downloadSceneEdl(){
       if(!this.sceneEdlSelectedCount){this.notify('ℹ️',this.tr('needInput'),this.tr('sceneEdlNeedEntry'));return;}
       const source=String(this.currentJob?.meta?.video||this.sceneEdlResult?.source||'');
       const entries=this.sceneEdlEntries.filter(e=>e.selected).map((entry,index)=>{
         const start=Number(entry.source_start)||0, end=Number(entry.source_end)||start;
         return {index:index+1,order:index+1,source_index:0,source,
           source_start:start,source_end:end,duration:Number(Math.max(0,end-start).toFixed(3)),
           score:Number(entry.score)||0,reason:String(entry.reason||'')};
       });
       const target=Number(this.sceneEdlResult?.target_duration)||0;
       const tolerance=Number(this.sceneEdlResult?.tolerance)||0.5;
       const edl={...this.sceneEdlResult,schema_version:1,source,
         entries,total_duration:Number(this.sceneEdlSelectedDuration.toFixed(3)),
         within_tolerance:target>0&&Math.abs(this.sceneEdlSelectedDuration-target)<=tolerance};
       const blob=new Blob([JSON.stringify(edl,null,2)+'\n'],{type:'application/json'});
       const url=URL.createObjectURL(blob), link=document.createElement('a');
       const stem=(this.baseName(source)||'scene-reel').replace(/\.[^.]+$/,'').replace(/[<>:"/\\|?*]+/g,'_');
       link.href=url; link.download=stem+'.edl.json'; link.click();
       window.setTimeout(()=>URL.revokeObjectURL(url),0);
     },
     setVideoGenerationMode(mode){
      this.videoGenMode=mode;
      if(mode==='text')this.videoGenPreset='standard';
      this.setVidTool('generate');
    },
    videoGenModelStatusText(){
      if(this.videoGenModelState==='ready')return this.tr('genModelReady');
      if(this.videoGenModelState==='missing')return this.tr('genModelMissing',{files:this.videoGenMissingFiles.join(', ')});
      if(this.videoGenModelState==='error')return this.tr('genModelCheckFailed');
      return this.tr('genModelChecking');
    },
    videoGenModelStatusClass(){
      return this.videoGenModelState==='ready'?'c-completed':this.videoGenModelState==='checking'?'c-running':'c-queued';
    },
    async refreshWanModelStatus(){
      this.videoGenModelState='checking';
      try{
        const r=await fetch('/api/models');
        if(!r.ok)throw new Error('HTTP '+r.status);
        const d=await r.json();
        if(!Array.isArray(d&&d.catalog))throw new Error('Model catalog unavailable');
        this.models=d;
        const required=['wan2.2-ti2v-5b-q4km','wan2.2-umt5-encoder-q4km','wan2.2-vae'];
        this.videoGenMissingFiles=required.map(name=>{
          const model=d.catalog.find(item=>item.name===name);
          return !model||!model.installed?(model&&model.target||name):'';
        }).filter(Boolean);
        this.videoGenModelState=this.videoGenMissingFiles.length?'missing':'ready';
      }catch{
        this.videoGenMissingFiles=[];
        this.videoGenModelState='error';
      }
    },
    handleVideoGenerationImage(event){
      const file=event.target.files&&event.target.files[0];
      event.target.value='';
      if(!file)return;
      if(file.size>15*1024*1024){
        this.notify('⚠️',this.tr('notifyFailed'),this.tr('genImageTooBig'));return;
      }
      if(!['image/png','image/jpeg','image/webp'].includes(file.type)){
        this.notify('⚠️',this.tr('notifyFailed'),this.tr('genImageType'));return;
      }
      const reader=new FileReader();
      reader.onload=()=>{this.videoGenImageData=String(reader.result||'');this.videoGenImageName=file.name;};
      reader.onerror=()=>this.notify('⚠️',this.tr('notifyFailed'),this.tr('genImageType'));
      reader.readAsDataURL(file);
    },
    clearVideoGenerationImage(){
      this.videoGenImageData='';
      this.videoGenImageName='';
    },
    async startVideoGeneration(){
      if(this.isProcessing)return;
      if(this.videoGenModelState!=='ready'){
        this.notify('⚠️',this.tr('notifyFailed'),this.videoGenModelStatusText());return;
      }
      if(!this.videoGenPrompt.trim()){
        this.notify('ℹ️',this.tr('needInput'),this.tr('genNeedPrompt'));return;
      }
      if(this.videoGenMode==='image'&&!this.videoGenImageData){
        this.notify('ℹ️',this.tr('needInput'),this.tr('genNeedSource'));return;
      }
      const preset=this.videoGenMode==='image'&&this.videoGenPreset==='short'
        ?{width:512,height:320,frames:17,steps:20}
        :{width:832,height:480,frames:41,steps:30};
      const params={model:'wan',prompt:this.videoGenPrompt,...preset};
      if(this.videoGenMode==='image'){
        params.image_data=this.videoGenImageData;
        params.image_name=this.videoGenImageName;
      }
      this.isProcessing=true;
      this.vidTool='generate';
      try{
        const d=await this.post('/api/generate',params);
        if(d.job_id){this.trackJob(d.job_id);this.vidPanel='results';await this.loadHistory();}
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
      finally{this.isProcessing=false;}
    },
    selectVideo(path){
      this.selectedVideo=path; this.playerView='source'; this.playerTime=0; this.playerDur=this.videoDuration(path); this.vidPanel='media';
    },
    toggleVideoMulti(p){
      const i=this.videoMulti.indexOf(p);
      if(i>=0){ this.videoMulti.splice(i,1); return; }
      if(this.videoMulti.length>=20){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('multiMax')); return; }
      this.videoMulti.push(p);
    },
    selectAllVideos(){
      const list=this.vidFilteredVideos||[];
      this.videoMulti=list.slice(0,20).map(v=>v.path);
      if(list.length>20)this.notify('ℹ️',this.tr('notifyInfo'),this.tr('multiMax'));
    },
    clearVideoMulti(){ this.videoMulti=[]; },
    handleVideoDrop(e){
      this.videoDragOver=false;
      const files=Array.from((e&&e.dataTransfer&&e.dataTransfer.files)||[]);
      if(files.length&&typeof this.uploadVideoFiles==='function')this.uploadVideoFiles(files);
    },

    /* ===== player controls ===== */
    togglePlay(){
      const el=this.$refs&&this.$refs.stagePlayer; if(!el||!this.vidPlayerSrc)return;
      if(el.paused){ el.play().catch(()=>{}); } else el.pause();
    },
    onPlayerMeta(e){
      const el=e.target, d=Number(el.duration);
      this.playerDur=isFinite(d)&&d>0?d:0;
      if(this.playerDur&&!this.vidShowingResult&&this.selectedVideo){
        const m=Object.assign({},this.videoDur); m[this.selectedVideo]=this.playerDur; this.videoDur=m;
      }
      this.playerTime=Number(el.currentTime)||0;
    },
    onPlayerTime(e){
      const el=e.target; this.playerTime=Number(el.currentTime)||0;
      if(isFinite(el.duration)&&el.duration>0&&Math.abs(el.duration-this.playerDur)>0.05)this.playerDur=el.duration;
    },
    seekPlayer(e){
      const el=this.$refs&&this.$refs.stagePlayer; if(!el)return;
      const max=this.playerDur||Number(el.duration)||0;
      const t=Math.max(0,Math.min(max,Number(e.target.value)||0));
      try{ el.currentTime=t; }catch(err){}
      this.playerTime=t;
    },
    stepPlayer(delta){
      const el=this.$refs&&this.$refs.stagePlayer; if(!el)return;
      const max=this.playerDur||Number(el.duration)||0;
      const t=Math.max(0,Math.min(max,(Number(el.currentTime)||0)+delta));
      try{ el.currentTime=t; }catch(err){}
      this.playerTime=t;
    },
    toggleFullscreen(){
      const box=this.$refs&&this.$refs.stageWrap; if(!box)return;
      if(document.fullscreenElement){ document.exitFullscreen().catch(()=>{}); }
      else if(box.requestFullscreen){ box.requestFullscreen().catch(()=>{}); }
    },
    usePlayhead(){ this.clipStart=Math.max(0,Math.round((this.playerTime||0)*10)/10); },
    seekFromTimeline(e){
      const el=this.$refs&&this.$refs.stagePlayer; if(!el||!(this.playerDur>0))return;
      const r=e.currentTarget.getBoundingClientRect();
      const ratio=Math.max(0,Math.min(1,(e.clientX-r.left)/Math.max(1,r.width)));
      const t=ratio*this.playerDur;
      try{ el.currentTime=t; }catch(err){}
      this.playerTime=t;
    },
    showSource(){ this.playerView='source'; this.playerTime=0; this.playerDur=0; },
    showResult(){ this.playerView='result'; this.playerTime=0; this.playerDur=0; },

    /* ===== timeline interaktif: urutan klip ===== */
    get vidSeqTotalText(){ return this.fmtClock(this.vidSequence.reduce((s,p)=>s+(this.videoDuration(p)||0),0)); },
    vidSeqDurText(p){ const d=this.videoDuration(p); return d?this.fmtClock(d):''; },
    addToSequence(p){ if(!p||this.vidSequence.includes(p))return; this.vidSequence=[...this.vidSequence,p]; },
    addSelectedToSequence(){
      const list=(this.videoMulti&&this.videoMulti.length)?this.videoMulti:(this.selectedVideo?[this.selectedVideo]:[]);
      if(!list.length){ this.notify('ℹ️',this.tr('notifyInfo'),this.tr('retryPickVideo')); return; }
      list.forEach(p=>this.addToSequence(p));
    },
    removeFromSequence(i){ this.vidSequence=this.vidSequence.filter((_,k)=>k!==i); },
    moveSequence(i,dir){
      const j=i+dir; if(j<0||j>=this.vidSequence.length)return;
      const a=[...this.vidSequence]; const t=a[i]; a[i]=a[j]; a[j]=t; this.vidSequence=a;
    },
    clearSequence(){ this.vidSequence=[]; },
    /* ===== legacy actions (analyze / clip / extract / scenes / concat) ===== */
    runVideoAction(action){
      if(this.isProcessing)return;
      if(action==='concat'&&(this.videoMulti||[]).length<2){ this.notify('ℹ️',this.tr('needInput'),this.tr('needMulti')); return; }
      this.videoAction=action; this.setVideoToolForAction(action);
      this.runVideo();
    },
    runCompile(){
      if(this.isProcessing)return;
      let vids,params;
      if(this.compileMode==='sequence'){
        vids=this.vidSequence.slice();
        if(!vids.length){ this.notify('ℹ️',this.tr('needInput'),this.tr('compileSequenceEmpty')); return; }
        const transitions=vids.map(p=>this.vidSeqTrans[p]||this.vidPreset.transition||'fade').join(',');
        params={target:this.vidPreset.target||this.opCompile.target,transition:this.vidPreset.transition||this.opCompile.transition,transition_duration:this.opCompile.duration,transitions,order:'source'};
      }else{
        vids=this.compileVideos;
        if(!vids.length){ this.notify('ℹ️',this.tr('needInput'),this.tr('needOneVideo')); return; }
        params={target:this.opCompile.target,transition:this.opCompile.transition,transition_duration:this.opCompile.duration,threshold:this.opCompile.threshold,segment:this.opCompile.segment,max_share:this.opCompile.maxShare};
      }
      this.videoAction='compile'; this.setVideoToolForAction('compile');
      this.runVideoOp('compile',{videos:vids,params});
    },

    /* ===== multi-select (concat / transition) ===== */

    /* ===== generic op runner (registry ops -> POST /api/video) ===== */
    async runVideoOp(action,opt){
      if(this.isProcessing)return;
      const allowEmpty=!!(opt&&opt.allowEmpty);
      const vids=(opt&&opt.videos&&opt.videos.length)?opt.videos:(this.selectedVideo?[this.selectedVideo]:[]);
      if(!vids.length){
        if(!allowEmpty){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      }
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
      if(this.opSub.srtPath&&!this.transcriptSourceMismatch)p.srt=this.opSub.srtPath;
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
    runTranscribe(){
      if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      this.runVideoOp('transcribe',{params:{language:this.opTr.language,beam:this.opTr.beam}});
    },
    runNarrate(){
      const t=String(this.opNar.text||'').trim();
      if(!t){this.notify('ℹ️',this.tr('needInput'),this.tr('needNarrText'));return;}
      this.runVideoOp('narrate',{allowEmpty:true,params:{text:t,voice:this.opNar.voice,lang:this.opNar.lang,speed:this.opNar.speed,steps:this.opNar.steps}});
    },
    useTrSrt(){
      const j=this.lastTrJob;
      if(!j||!(j.meta&&j.meta.out)){this.notify('ℹ️',this.tr('notifyInfo'),this.tr('retryPickVideo'));return;}
      this.opSub.srtPath=j.meta.out; this.opSub.srtName=this.baseName(j.meta.out);
      this.opSub.srtSource=String(this.selectedVideo).replace(/\\/g,'/');
      this.notify('✅',this.tr('trUseSrt'),this.baseName(j.meta.out));
    },
    useNarAudio(){
      const j=this.selectedNarration;
      if(!j)return;
      this.opAudio.path=j.meta.out; this.opAudio.name=this.baseName(j.meta.out);
      this.notify('✅',this.tr('narrUseAudio'),this.baseName(j.meta.out));
    },

    /* ===== aux upload (.srt / audio) ===== */
    uploadAux(e,kind){
      const file=e.target.files&&e.target.files[0]; if(!file)return;
      e.target.value='';
      this.auxErr=''; this.auxMsg=''; this.auxKind=kind;
      if(file.size>100*1024*1024){this.auxErr=this.tr('auxTooBig');return;}
      if(!file.size){this.auxErr=this.tr('upEmpty');return;}
      this.auxBusy=kind;
      const fd=new FormData(); fd.append('file',file,file.name);
      fetch('/api/upload-aux',{method:'POST',body:fd}).then(async r=>{
        let d={}; try{d=await r.json();}catch(err){}
        if(r.ok&&d.ok){
          if(kind==='srt'){this.opSub.srtPath=d.path;this.opSub.srtName=d.name;this.opSub.srtSource='';}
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
    /* ===== restore op state from job meta (rerun / retry) ===== */
    applyOpMeta(m){
      const inp=(m&&m.inputs)||[]; const p=(m&&m.params)||{};
      if(!m.op)return false;
      if(m.op==='narrate'){
        this.vidTool='audio';
        this.opNar={text:p.text||'',voice:p.voice||'M1',lang:p.lang||'id',speed:Number(p.speed)||1.0,steps:Number(p.steps)||8};
        return true;
      }
      if(!inp.length)return false;
      this.selectedVideo=inp[0];
      this.videoMulti=inp.slice();
      switch(m.op){
        case 'speed':
          this.vidTool='klip';
          this.opSpeed={factor:Number(p.factor)||1,ramp:String(p.ramp)==='true',factorEnd:Number(p.factor_end)||2};
          break;
        case 'volume': this.vidTool='audio'; this.opVolume=Number(p.level)||100; break;
        case 'transition': this.vidTool='transisi'; this.opTrans={type:p.type||'fade',duration:Number(p.duration)||0.5}; break;
        case 'color':
          this.vidTool='warna';
          this.opColor={brightness:Number(p.brightness)||0,contrast:Number(p.contrast)||0,saturation:Number(p.saturation)||0,warmth:Number(p.warmth)||0};
          break;
        case 'ratio': this.vidTool='klip'; this.opRatio=p.ratio||'16:9'; break;
        case 'subtitle':
          this.vidTool='teks';
          this.opSub={text:p.text||'',srtPath:p.srt||'',srtName:p.srt?this.baseName(p.srt):'',fontsize:Number(p.fontsize)||28,position:p.position||'bottom'};
          break;
        case 'audio':
          this.vidTool='audio';
          this.opAudio={path:p.audio||'',name:p.audio?this.baseName(p.audio):'',mix:String(p.mix)==='true'};
          break;
        case 'watermark':
          this.vidTool='teks';
          this.opWm={text:p.text||'',fontsize:Number(p.fontsize)||28,opacity:Number(p.opacity)||0.5,position:p.position||'bottom-right'};
          break;
        case 'concat':
          this.vidTool='momen'; this.videoAction='concat';
          break;
        case 'compile':
          this.vidTool='momen'; this.videoAction='compile';
          this.compileMode=typeof p.transitions==='string'&&p.transitions.length?'sequence':'auto';
          if(this.compileMode==='sequence'){
            this.vidSequence=inp.slice();
            const transitions=String(p.transitions).split(',');
            const restored=Object.assign({},this.vidSeqTrans);
            inp.forEach((path,index)=>{restored[path]=transitions[index]||p.transition||'fade';});
            this.vidSeqTrans=restored;
            this.vidPreset=Object.assign({},this.vidPreset,{target:Number(p.target)||this.vidPreset.target,transition:p.transition||this.vidPreset.transition});
          }
          this.opCompile={target:Number(p.target)||30,transition:p.transition||'fade',duration:Number(p.transition_duration)||0.4,threshold:p.threshold!=null?Number(p.threshold):0.3,segment:p.segment!=null?Number(p.segment):10,maxShare:p.max_share!=null?Number(p.max_share):0.6};
          break;
        case 'transcribe':
          this.vidTool='teks';
          this.opTr={language:p.language||'auto',beam:Number(p.beam)||5};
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
        case 'watermark':return this.runWatermark();
        case 'transcribe':return this.runTranscribe();
        case 'narrate':return this.runNarrate();
        case 'concat':return this.runVideoAction('concat');
        case 'compile':return this.runCompile();
      }
    },
  };
}
