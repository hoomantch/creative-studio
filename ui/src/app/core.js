function studioApp(){
  let toastSeq=0;
  /* ===== i18n dictionary (id default, en) ===== */
  const I18N={
    id:{
      tabHome:'Beranda',tabImage:'Gambar',tabVideo:'Video',tabMotion:'Motion Graphics',tabAgent:'Agent',tabSystem:'Sistem',
      subHome:'Ringkasan workspace dan pekerjaan terbaru',subImage:'Buat gambar atau edit foto.',
      subVideo:'Buat sorotan otomatis, tambahkan subtitle, lalu rapikan video.',subMotion:'Render motion graphics 1080p (HyperFrames)',
      subSystem:'Status mesin, kontrol model lokal, dan benchmark gambar',
      cardImage:'Buat gambar atau edit foto',cardVideo:'Potong, frame, analisis',cardMotion:'Render 1080p lokal',cardSystem:'Model lokal & benchmark',
      sidebarToggle:'Ganti mode sidebar: penuh atau ikon saja',
      serverOnline:'Server online',serverChecking:'Memeriksa server…',serverOffline:'Server offline',
      offlineBanner:'Server UI tidak dapat dihubungi. Pastikan jendela Creative Studio masih berjalan.',
      retry:'Coba lagi',dockJobs:'Pekerjaan aktif',dockAria:'Pekerjaan aktif',cancelAria:'Batalkan pekerjaan',
      close:'Tutup',btnCancel:'Batal',btnConfirm:'Lanjutkan',
      latestResults:'Hasil terbaru',noResultsYet:'Belum ada hasil — mulai dari Gambar',
      imgCount:'{n} gambar',sysStatus:'Status sistem',modelRow:'Model',loraCount:'{n} LoRA',
      benchRow:'Benchmark',jobTotal:'Job total',projects:'Proyek',
      noProjectsYet:'Belum ada proyek — hasil job akan dikelompokkan di sini',
      projCount:'{n} job',openProject:'Buka proyek {name}',
      orchPromptPlaceholder:'Contoh: analisis video ini atau buat edit gambar…',
      orchNeedPrompt:'Tulis tugas yang ingin direncanakan, lalu klik Minta rencana.',
      recentProjects:'Proyek terbaru',seeAll:'Lihat semua',
      preview:'Preview',noImageYet:'Belum ada gambar',pickOrUpload:'Pilih atau upload gambar untuk memulai',
      before:'Sebelum',after:'Sesudah',compareAria:'Bandingkan sebelum/sesudah',previewAlt:'Preview',
      resultUnavailable:'Gambar hasil tidak tersedia (file sudah dihapus).',unavailable:'Tidak tersedia',
      history:'Riwayat',filterImageProj:'Filter proyek gambar',allProjects:'Semua proyek',
      reloadHistory:'Muat ulang riwayat',noImageHistory:'Belum ada hasil.',
       listLoading:'Sedang memuat…',listLoadFailed:'Daftar gagal dimuat.',listRetry:'Coba muat lagi',
      openResult:'Buka {name}',rerunPrompt:'Pakai ulang prompt & pengaturan',rerun:'Ulangi',
      showLess:'Tampilkan lebih sedikit',showAll:'Lihat semua ({n})',
      currentJob:'Job saat ini',cancel:'Batalkan',statusRow:'Status',runningRow:'Berjalan',download:'Download',
      jobFailed:'Job gagal',hideDetail:'Sembunyikan detail',techDetail:'Detail teknis',
       input:'Input',upload:'Upload',orDragDrop:'atau drag-drop',promptPlaceholder:'Tulis instruksi edit…',
       btnOpen:'Buka foto',compareLbl:'Sebelum/Sesudah',
      emptyImgDrop:'Pilih atau seret foto ke sini.',
      historyResults:'Riwayat hasil',queueWait:'Menunggu giliran',queuePos:'Antrean posisi {n}',
      runningElapsed:'Berjalan · {t}',etaLeft:'sisa ~{t}',
      chipRemoveObj:'Hapus objek dari foto',chipChangeBg:'Ganti latar belakang',chipChangeStyle:'Ubah gaya foto',
      chipFixLight:'Perbaiki pencahayaan',chipWarmTone:'Nuansa hangat',
      promptIdeasPh:'Pilih contoh instruksi…',
      chipRemoveObjLong:'Hapus objek yang tidak diinginkan dari foto ini dan isi area tersebut secara alami menyatu dengan sekitarnya.',
      chipChangeBgLong:'Ganti latar belakang foto ini dengan latar yang bersih dan relevan, sambil menjaga subjek utama tetap utuh.',
      chipChangeStyleLong:'Ubah gaya foto ini menjadi gaya artistik yang menarik tanpa mengubah komposisi utamanya.',
      chipFixLightLong:'Perbaiki pencahayaan foto ini: seimbangkan eksposur dan kembalikan detail di area gelap maupun terang.',
      chipWarmToneLong:'Berikan nuansa hangat pada warna foto ini dengan penyesuaian warna yang natural.',
      res768:'768×768 px',res1024:'1024×1024 px',fastChip:'Mode cepat',
      etaTitle:'Estimasi waktu',loraAria:'LoRA',loraDefault:'LoRA default',
      generate:'Generate',processing:'Memproses…',needImagePrompt:'Pilih foto dan tulis instruksi.',
      player:'Player',clipResult:'Hasil clip',pickVideoToStart:'Pilih video di panel Klip terpilih untuk memulai',
      analysisResult:'Hasil analisis',dur:'Durasi',resolusi:'Resolusi',fps:'FPS',
      vcodec:'Codec video',acodec:'Codec audio',size:'Ukuran',
      noAnalysisStored:'Hasil analisis tidak tersimpan untuk job lama.',reanalyze:'Analisis ulang',
      extractedFrames:'Frame hasil ekstraksi',noFrames:'Belum ada frame.',frameAlt:'frame',
      videoHistory:'Riwayat video',filterVideoProj:'Filter proyek video',noVideoHistory:'Belum ada riwayat video',
      rerunSettings:'Pakai ulang pengaturan',group:'Kelompokkan',
      source:'Sumber',reload:'Muat ulang',videoSourceAria:'Video sumber',pickVideo:'-- pilih video --',
      uploadVideo:'Unggah video',videoFormats:'MP4, MOV, AVI, MKV, WEBM · maks 4 GB/file · bisa pilih banyak sekaligus',
      uploading:'Mengunggah… {p}%',uploadingMany:'Mengunggah {i}/{n}… {p}%',actions:'Aksi',actAnalyze:'Analisis',actClip:'Clip',actFrame:'Frame',actScene:'Scene',
      clipStart:'Mulai (detik)',clipDur:'Durasi (detik)',fpsLabel:'FPS (frame per detik)',
      hintAnalyze:'Melihat durasi, resolusi, FPS, dan codec video.',hintClip:'Memotong bagian video sesuai waktu mulai dan durasi.',
      hintExtract:'Mengambil frame pada interval FPS tertentu.',hintScenes:'Mendeteksi pergantian scene dari target dan ambang.',
      sceneTarget:'Target scene',sceneThr:'Ambang (0–1)',run:'Jalankan',pickVideoFirst:'Pilih video sumber terlebih dahulu.',
      renderPreview:'Preview render',pickProjectRender:'Pilih proyek lalu klik Render 1080p',
      renderHistory:'Riwayat render',filterRenderProj:'Filter proyek render',noRenderHistory:'Belum ada riwayat render',
      hfProjectAria:'Proyek HyperFrames',pickProject:'-- pilih proyek --',
      outputFileLabel:'Nama file hasil (opsional)',outputPlaceholder:'mis. promo-produk',
      renderHint:'Render motion graphics 1080p. Nama file disimpan di folder hasil dengan akhiran .mp4; kosongkan untuk nama otomatis.',
      render1080:'Render 1080p',pickProjectFirst:'Pilih proyek terlebih dahulu.',
      machineStatus:'Status mesin',conn:'Koneksi',aiEngine:'Mesin AI',localServices:'Layanan lokal',vramUsed:'VRAM terpakai',
      checking:'Memeriksa…',connected:'Terhubung',disconnected:'Terputus',ready:'Siap',notReady:'Belum siap',
      starting:'Menyala…',waiting:'Menunggu',
      defaultImageSettings:'Pengaturan default Edit Gambar',resolusiLbl:'Resolusi',modeLbl:'Mode',
      modeFast:'Cepat',modeQuality:'Kualitas',settingsStored:'Semua setelan tersimpan di browser ini.',
      qwenControl:'Kontrol model lokal',rmLocalModel:'Model lokal',
      qwenControlHint:'Jeda menghentikan model lokal sementara; Lanjutkan menyalakannya kembali. Uji cepat hanya mengecek tanpa beban berat; uji lengkap memakai GPU/RAM besar.',
      pauseQwen:'Jeda model',resumeQwen:'Lanjutkan model',selftestLight:'Uji cepat',selftestHeavy:'Uji lengkap',
      pauseTitle:'Menghentikan model lokal sementara',resumeTitle:'Menyalakan model lokal kembali',
      lightTitle:'Pengecekan ringan tanpa beban GPU besar',heavyTitle:'Pengecekan berat dengan GPU/RAM besar',
      benchTitle:'Benchmark gambar',benchHint:'Mengukur waktu proses di mesin ini untuk estimasi waktu Generate.',
      widthPx:'Lebar (px)',heightPx:'Tinggi (px)',stepsLbl:'Langkah',loraLightning:'LoRA Lightning',runBenchmark:'Jalankan benchmark',
      benchResults:'Hasil benchmark',noBenchResults:'Belum ada hasil benchmark',
      thResolusi:'Resolusi',thLangkah:'Langkah',thLoRA:'LoRA',thWaktu:'Waktu',yes:'Ya',no:'Tidak',

      stQueued:'Menunggu',stRunning:'Berjalan',stCompleted:'Selesai',stFailed:'Gagal',stCancelled:'Dibatalkan',
      jobImage:'Edit Gambar',jobAdjust:'Sempurnakan',jobVideo:'Video',jobRender:'Motion',jobSystem:'Sistem',jobGeneric:'Job',
      sumAnalyzeVideo:'Analisis video',sumClip:'Potong mulai {s} detik, durasi {d} detik',sumClipGeneric:'Potong clip',
      sumExtract:'Ambil frame {f} fps',sumExtractGeneric:'Ambil frame',
      sumScenes:'Deteksi scene (target {t} · ambang {th})',sumBenchmark:'Benchmark {w}×{h}, {s} langkah',
      sumResult:'Hasil: {name}',
      notifyFailed:'Gagal',notifyDone:'Selesai',notifyCancelled:'Dibatalkan',notifyInfo:'Info',
      notifyRequested:'Diminta',view:'Lihat',
      doneMsg:'{label}{summary} selesai.',failMsg:'{label} gagal: {error}',cancelMsg:'{label} dibatalkan.',
      noMessage:'tanpa pesan',
      cancelFailed:'Gagal membatalkan',cancelRequested:'Pembatalan diminta',cancelJobStopped:'Job sedang dihentikan…',
      alreadyStatus:'Job sudah {status}.',
      needInput:'Perlu input',retryPickImage:'Pilih ulang gambar contoh atau upload gambar, lalu klik Generate.',
      retryPickVideo:'Pilih video sumber terlebih dahulu.',retryPickProject:'Pilih proyek terlebih dahulu.',
      retrySystemFromPanel:'Jalankan ulang aksi ini dari panel Sistem.',
      upBadFormat:'Format tidak didukung. Gunakan: MP4, MOV, AVI, MKV, WEBM',
      upTooBig:'File terlalu besar (maks 4 GB)',upEmpty:'File kosong',
      upOk:'Berhasil diunggah',upRenamed:' (nama disesuaikan: {name})',upFailed:'Upload gagal (HTTP {code})',
      upConnLost:'Upload gagal: koneksi terputus',upManyOk:'{n} video berhasil diunggah',upSomeFailed:'{n} gagal: {detail}',
      confirmPauseTitle:'Jeda model lokal?',
      confirmPauseBody:'Model lokal akan dihentikan sementara sampai Anda menekan "Lanjutkan model". Selama dijeda, chat lokal tidak merespons.',
      confirmHeavyTitle:'Jalankan uji lengkap?',
      confirmHeavyBody:'Proses ini memakai GPU/RAM besar dan dapat mengganggu model lokal. Selesaikan atau batalkan pekerjaan lain lebih dulu.',
      actionProcessed:'{name} diproses.',
      etaSamples:'{n} sampel',noSamples:'tanpa sampel',
      etaNoData:'{res} {mode}: belum ada sampel benchmark untuk konfigurasi ini.',
      modeFastShort:'cepat (8 step)',modeQualityShort:'kualitas (40 step)',
      etaOne:'~{t} (1 sampel; variasi belum terukur)',
      etaRange:'~{t} (median) · rentang {min}–{max}',
      etaNoFabric:'Tidak ada angka yang dikarang — jalankan benchmark untuk mendapat estimasi.',
      etaMeasured:'Pengukuran di mesin ini ({mode}), bukan jaminan.',
      etaModeFast:'cepat, 8 step + LoRA',etaModeQuality:'kualitas, 40 step',
      sec:'detik',
      resSuffix:'(hasil)',projSuffix:'(proyek)',sample:'Contoh {res} px',
      chipAktif:'aktif',chipMenyalakan:'menyalakan',chipMemuat:'memuat',chipNonaktif:'nonaktif',
      rawProxy:'Proxy',rawEngine:'Mesin',rawRuntime:'Runtime',rawVram:'VRAM',
      mJan:'Jan',mFeb:'Feb',mMar:'Mar',mApr:'Apr',mMei:'Mei',mJun:'Jun',mJul:'Jul',mAgu:'Agu',mSep:'Sep',mOkt:'Okt',mNov:'Nov',mDes:'Des',
      noProject:'Tanpa proyek',
      langAria:'Ganti bahasa',langName:'Bahasa',
      themeAria:'Ganti tema',themeTargetAuto:'Auto',themeTargetLight:'Terang',themeTargetDark:'Gelap',
      settingsAria:'Buka setelan',settingsTitle:'Setelan',themeLbl:'Tema',langId:'Indonesia',langEn:'English',
      sidebarIconsLbl:'Sidebar ikon saja',settingsImageDefaults:'Default gambar',
      layoutLbl:'Tata letak',forceDesktopLbl:'Layout desktop paksa',forceDesktopHint:'Paksa sidebar & layout lebar walau jendela sempit.',
      resetDefaults:'Reset ke default',settingsResetDone:'Setelan dikembalikan ke default',
      navHome:'Beranda',navImage:'Gambar',navVideo:'Video',navMotion:'Motion',navAgent:'Agent',navSystem:'Sistem',navMainAria:'Navigasi utama',
    },
    en:{
      tabHome:'Home',tabImage:'Images',tabVideo:'Video',tabMotion:'Motion Graphics',tabAgent:'Agent',tabSystem:'System',
      subHome:'Workspace overview and recent work',subImage:'Create an image or edit a photo.',
      subVideo:'Create automatic highlights, add subtitles, then refine the video.',subMotion:'Render 1080p motion graphics (HyperFrames)',
      subSystem:'Machine status, local model control, and image benchmark',
      cardImage:'Create an image or edit a photo',cardVideo:'Clip, frames, analysis',cardMotion:'Local 1080p render',cardSystem:'Local model & benchmark',
      sidebarToggle:'Switch sidebar mode: full or icons only',
      serverOnline:'Server online',serverChecking:'Checking server…',serverOffline:'Server offline',
      offlineBanner:'UI server unreachable. Make sure the Creative Studio window is still running.',
      retry:'Retry',dockJobs:'Active jobs',dockAria:'Active jobs',cancelAria:'Cancel job',
      close:'Close',btnCancel:'Cancel',btnConfirm:'Continue',
      latestResults:'Latest results',noResultsYet:'No results yet — start with Images',
      imgCount:'{n} images',sysStatus:'System status',modelRow:'Model',loraCount:'{n} LoRA',
      benchRow:'Benchmark',jobTotal:'Total jobs',projects:'Projects',
      noProjectsYet:'No projects yet — job results will be grouped here',
      projCount:'{n} jobs',openProject:'Open project {name}',
      orchPromptPlaceholder:'Example: analyze this video or plan an image edit…',
      orchNeedPrompt:'Describe the task you want planned, then click Draft plan.',
      recentProjects:'Recent projects',seeAll:'See all',
      preview:'Preview',noImageYet:'no image yet',pickOrUpload:'Pick or upload an image to start',
      before:'Before',after:'After',compareAria:'Compare before/after',previewAlt:'Preview',
      resultUnavailable:'Result image unavailable (file was deleted).',unavailable:'Unavailable',
      history:'History',filterImageProj:'Filter image projects',allProjects:'All projects',
      reloadHistory:'Reload history',noImageHistory:'No results yet.',
       listLoading:'Loading…',listLoadFailed:'Could not load this list.',listRetry:'Try loading again',
      openResult:'Open {name}',rerunPrompt:'Reuse prompt & settings',rerun:'Rerun',
      showLess:'Show less',showAll:'Show all ({n})',
      currentJob:'Current job',cancel:'Cancel',statusRow:'Status',runningRow:'Running',download:'Download',
      jobFailed:'Job failed',hideDetail:'Hide details',techDetail:'Technical details',
       input:'Input',upload:'Upload',orDragDrop:'or drag-drop',promptPlaceholder:'Write an edit instruction…',
       btnOpen:'Open photo',compareLbl:'Before/After',
      emptyImgDrop:'Choose or drop a photo here.',
      historyResults:'Result history',queueWait:'Waiting for its turn',queuePos:'Queue position {n}',
      runningElapsed:'Running · {t}',etaLeft:'~{t} left',
      chipRemoveObj:'Remove an object from the photo',chipChangeBg:'Change the background',chipChangeStyle:'Change the photo style',
      chipFixLight:'Fix the lighting',chipWarmTone:'Warm tone',
      promptIdeasPh:'Pick a prompt idea…',
      chipRemoveObjLong:'Remove the unwanted object from this photo and fill the area naturally so it blends with the surroundings.',
      chipChangeBgLong:'Replace the background of this photo with a clean, relevant one while keeping the main subject intact.',
      chipChangeStyleLong:'Restyle this photo into an engaging artistic look without changing its main composition.',
      chipFixLightLong:'Fix the lighting of this photo: balance the exposure and recover detail in the dark and bright areas.',
      chipWarmToneLong:'Give this photo a warm color tone with natural-looking color adjustments.',
      res768:'768×768 px',res1024:'1024×1024 px',fastChip:'Fast mode',
      etaTitle:'Time estimate',loraAria:'LoRA',loraDefault:'Default LoRA',
      generate:'Generate',processing:'Processing…',needImagePrompt:'Choose a photo and write an instruction.',
      player:'Player',clipResult:'Clip result',pickVideoToStart:'Pick a video in the Selected clip panel to start',
      analysisResult:'Analysis result',dur:'Duration',resolusi:'Resolution',fps:'FPS',
      vcodec:'Video codec',acodec:'Audio codec',size:'Size',
      noAnalysisStored:'Analysis result not stored for older jobs.',reanalyze:'Re-analyze',
      extractedFrames:'Extracted frames',noFrames:'No frames yet.',frameAlt:'frame',
      videoHistory:'Video history',filterVideoProj:'Filter video projects',noVideoHistory:'No video history yet',
      rerunSettings:'Reuse settings',group:'Group',
      source:'Source',reload:'Reload',videoSourceAria:'Source video',pickVideo:'-- pick a video --',
      uploadVideo:'Upload video',videoFormats:'MP4, MOV, AVI, MKV, WEBM · max 4 GB/file · multi-select supported',
      uploading:'Uploading… {p}%',uploadingMany:'Uploading {i}/{n}… {p}%',actions:'Actions',actAnalyze:'Analyze',actClip:'Clip',actFrame:'Frame',actScene:'Scene',
      clipStart:'Start (sec)',clipDur:'Duration (sec)',fpsLabel:'FPS (frames per second)',
      hintAnalyze:'View duration, resolution, FPS, and video codec.',hintClip:'Cut a video section by start time and duration.',
      hintExtract:'Grab frames at a set FPS interval.',hintScenes:'Detect scene changes from target and threshold.',
      sceneTarget:'Scene target',sceneThr:'Threshold (0–1)',run:'Run',pickVideoFirst:'Pick a source video first.',
      renderPreview:'Render preview',pickProjectRender:'Pick a project then click Render 1080p',
      renderHistory:'Render history',filterRenderProj:'Filter render projects',noRenderHistory:'No render history yet',
      hfProjectAria:'HyperFrames project',pickProject:'-- pick a project --',
      outputFileLabel:'Output file name (optional)',outputPlaceholder:'e.g. product-promo',
      renderHint:'Render 1080p motion graphics. File name is saved in the output folder with an .mp4 suffix; leave empty for an automatic name.',
      render1080:'Render 1080p',pickProjectFirst:'Pick a project first.',
      machineStatus:'Machine status',conn:'Connection',aiEngine:'AI engine',localServices:'Local services',vramUsed:'VRAM used',
      checking:'Checking…',connected:'Connected',disconnected:'Disconnected',ready:'Ready',notReady:'Not ready',
      starting:'Starting…',waiting:'Waiting',
      defaultImageSettings:'Default Image Edit settings',resolusiLbl:'Resolution',modeLbl:'Mode',
      modeFast:'Fast',modeQuality:'Quality',settingsStored:'All settings are stored in this browser.',
      qwenControl:'Local model control',rmLocalModel:'Local model',
      qwenControlHint:'Pause stops the local model temporarily; Resume turns it back on. Quick test only checks without heavy load; full test uses a lot of GPU/RAM.',
      pauseQwen:'Pause model',resumeQwen:'Resume model',selftestLight:'Quick test',selftestHeavy:'Full test',
      pauseTitle:'Temporarily stop the local model',resumeTitle:'Turn the local model back on',
      lightTitle:'Light check without heavy GPU load',heavyTitle:'Heavy check with large GPU/RAM',
      benchTitle:'Image benchmark',benchHint:'Measures processing time on this machine to estimate Generate time.',
      widthPx:'Width (px)',heightPx:'Height (px)',stepsLbl:'Steps',loraLightning:'LoRA Lightning',runBenchmark:'Run benchmark',
      benchResults:'Benchmark results',noBenchResults:'No benchmark results yet',
      thResolusi:'Resolution',thLangkah:'Steps',thLoRA:'LoRA',thWaktu:'Time',yes:'Yes',no:'No',

      stQueued:'Queued',stRunning:'Running',stCompleted:'Completed',stFailed:'Failed',stCancelled:'Cancelled',
      jobImage:'Image Edit',jobAdjust:'Adjust',jobVideo:'Video',jobRender:'Motion',jobSystem:'System',jobGeneric:'Job',
      sumAnalyzeVideo:'Video analysis',sumClip:'Clip from {s}s, duration {d}s',sumClipGeneric:'Clip',
      sumExtract:'Extract frames at {f} fps',sumExtractGeneric:'Extract frames',
      sumScenes:'Scene detection (target {t} · threshold {th})',sumBenchmark:'Benchmark {w}×{h}, {s} steps',
      sumResult:'Result: {name}',
      notifyFailed:'Failed',notifyDone:'Done',notifyCancelled:'Cancelled',notifyInfo:'Info',
      notifyRequested:'Requested',view:'View',
      doneMsg:'{label}{summary} done.',failMsg:'{label} failed: {error}',cancelMsg:'{label} cancelled.',
      noMessage:'no message',
      cancelFailed:'Cancel failed',cancelRequested:'Cancellation requested',cancelJobStopped:'Stopping the job…',
      alreadyStatus:'Job is already {status}.',
      needInput:'Input needed',retryPickImage:'Pick a sample image again or upload an image, then click Generate.',
      retryPickVideo:'Pick a source video first.',retryPickProject:'Pick a project first.',
      retrySystemFromPanel:'Rerun this action from the System panel.',
      upBadFormat:'Unsupported format. Use: MP4, MOV, AVI, MKV, WEBM',
      upTooBig:'File too large (max 4 GB)',upEmpty:'Empty file',
      upOk:'Uploaded',upRenamed:' (name adjusted: {name})',upFailed:'Upload failed (HTTP {code})',
      upConnLost:'Upload failed: connection lost',upManyOk:'{n} videos uploaded',upSomeFailed:'{n} failed: {detail}',
      confirmPauseTitle:'Pause local model?',
      confirmPauseBody:'The local model will be stopped temporarily until you press "Resume model". While paused, local chat does not respond.',
      confirmHeavyTitle:'Run full test?',
      confirmHeavyBody:'This process uses a lot of GPU/RAM and may disturb the local model. Finish or cancel other jobs first.',
      actionProcessed:'{name} processed.',
      etaSamples:'{n} samples',noSamples:'no samples',
      etaNoData:'{res} {mode}: no benchmark samples for this configuration yet.',
      modeFastShort:'fast (8 steps)',modeQualityShort:'quality (40 steps)',
      etaOne:'~{t} (1 sample; variation not measured)',
      etaRange:'~{t} (median) · range {min}–{max}',
      etaNoFabric:'No made-up numbers — run a benchmark to get an estimate.',
      etaMeasured:'Measured on this machine ({mode}), not a guarantee.',
      etaModeFast:'fast, 8 steps + LoRA',etaModeQuality:'quality, 40 steps',
      sec:'s',
      resSuffix:'(result)',projSuffix:'(project)',sample:'Sample {res} px',
      chipAktif:'active',chipMenyalakan:'starting',chipMemuat:'loading',chipNonaktif:'inactive',
      rawProxy:'Proxy',rawEngine:'Engine',rawRuntime:'Runtime',rawVram:'VRAM',
      mJan:'Jan',mFeb:'Feb',mMar:'Mar',mApr:'Apr',mMei:'May',mJun:'Jun',mJul:'Jul',mAgu:'Aug',mSep:'Sep',mOkt:'Oct',mNov:'Nov',mDes:'Dec',
      noProject:'No project',
      langAria:'Change language',langName:'Language',
      themeAria:'Change theme',themeTargetAuto:'Auto',themeTargetLight:'Light',themeTargetDark:'Dark',
      settingsAria:'Open settings',settingsTitle:'Settings',themeLbl:'Theme',langId:'Indonesia',langEn:'English',
      sidebarIconsLbl:'Icons-only sidebar',settingsImageDefaults:'Image defaults',
      layoutLbl:'Layout',forceDesktopLbl:'Force desktop layout',forceDesktopHint:'Force sidebar & wide layout even in a narrow window.',
      resetDefaults:'Reset to defaults',settingsResetDone:'Settings reset to defaults',
      navHome:'Home',navImage:'Image',navVideo:'Video',navMotion:'Motion',navAgent:'Agent',navSystem:'System',navMainAria:'Main navigation',
    },
  };
  const base = {
    tabs:[
      {id:'home',group:'home',labelKey:'tabHome',navKey:'navHome',icon:'<svg class="ic" viewBox="0 0 24 24"><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/></svg>'},
      {id:'image',group:'create',labelKey:'tabImage',navKey:'navImage',icon:'<svg class="ic" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M3 17l5-5 4 4 3-3 6 6"/></svg>'},
      {id:'video',group:'create',labelKey:'tabVideo',navKey:'navVideo',icon:'<svg class="ic" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 9.5l5 2.5-5 2.5z"/></svg>'},
      {id:'motion',group:'create',labelKey:'tabMotion',navKey:'navMotion',icon:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>'},
      {id:'agent',group:'operate',labelKey:'tabAgent',navKey:'navAgent',icon:'<svg class="ic" viewBox="0 0 24 24"><path d="M12 3v3M8 6h8a3 3 0 0 1 3 3v6a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V9a3 3 0 0 1 3-3z"/><circle cx="9.5" cy="12" r="1"/><circle cx="14.5" cy="12" r="1"/></svg>'},
      {id:'system',group:'operate',labelKey:'tabSystem',navKey:'navSystem',icon:'<svg class="ic" viewBox="0 0 24 24"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>'},
    ],
    tab:'home', theme:'auto', lang:'en', sidebarIcons:false, forceDesktop:false, settingsOpen:false, serverStatus:'checking', rmStatus:null,
    toasts:[], comparePos:50, filterImage:'',filterVideo:'',filterRender:'', showAllImage:false, showAllVideo:false, showAllRender:false, showSystemDetail:false,
    dashShowAll:false,
    dragOver:false, selectedImage:'', selectedImageName:'', selectedImageFile:null, selectedTestImage:null,
    testImages:[], prompt:'', orchPrompt:'', resolution:1024, fastMode:true, isProcessing:false,
     compareView:false, viewingResult:false,
    models:{loras:[],diffusion:[]}, lora:'',
    videos:[], selectedVideo:'', videoAction:'analyze', clipStart:0, clipDuration:5, extractFps:1, sceneTarget:10, sceneThreshold:0.3, frames:[],
    hfProjects:[], selectedProject:'', renderOutput:'',
    benchWidth:1024, benchHeight:1024, benchSteps:8, benchCfg:1.0, benchLora:true, benchmarks:[],
    jobs:[], currentJob:{job_id:'',status:'',meta:{},result:null,error:null,output_path:null}, pollInterval:null, tick:0, dockPoll:null, showErrorDetail:false, broken:{},
    pendingConfirm:null, uploading:false, uploadPct:0, uploadCur:0, uploadTotal:0, uploadMsg:'', uploadErr:'',
    listStatus:{}, listRequest:{},

    get canSubmit(){ return (this.selectedImage||this.selectedTestImage)&&this.prompt.trim().length>0; },
    get projectList(){
      const map=new Map();
      for(const j of this.jobs){
        const k=this.projectKey(j); if(!k)continue;
        const ts=j.completed_at||j.started_at||0;
        const g=map.get(k);
        if(g){ g.count++; if(ts>((g.lastJob.completed_at||g.lastJob.started_at||0))) g.lastJob=j; }
        else map.set(k,{name:k,count:1,lastJob:j});
      }
      return [...map.values()].sort((a,b)=>((b.lastJob.completed_at||b.lastJob.started_at||0)-(a.lastJob.completed_at||a.lastJob.started_at||0)));
    },
    get dashLatest(){ return this.jobs.filter(j=>j&&j.status==='completed'&&(j.output_path||(j.meta&&(j.meta.output||j.meta.out)))).sort((a,b)=>(b.completed_at||b.started_at||0)-(a.completed_at||a.started_at||0)).slice(0,8); },
    dashThumbs(type){ return this.jobsForScreen(type).filter(j=>j.status==='completed'&&(j.output_path||(j.meta&&(j.meta.output||j.meta.out)))).slice(0,3); },
    get dashProjectsFull(){
      const byName=new Map();
      for(const p of this.projectList){
        byName.set(p.name,{name:p.name,count:p.count,lastJob:p.lastJob,hfPath:''});
      }
      for(const path of (this.hfProjects||[])){
        const name=this.baseName(path); if(!name)continue;
        const e=byName.get(name);
        if(e)e.hfPath=path;
        else byName.set(name,{name,count:0,lastJob:null,hfPath:path});
      }
      const arr=[...byName.values()].sort((a,b)=>{
        const ta=a.lastJob?(a.lastJob.completed_at||a.lastJob.started_at||0):0;
        const tb=b.lastJob?(b.lastJob.completed_at||b.lastJob.started_at||0):0;
        return tb-ta;
      });
      return arr;
    },
    get dashProjects(){ return this.dashShowAll?this.dashProjectsFull:this.dashProjectsFull.slice(0,8); },
    get visibleImageJobs(){ const a=this.filteredJobs('image'); return this.showAllImage?a:a.slice(0,4); },
    get imgResultView(){ const j=this.currentJob; return this.viewingResult&&!!(j&&['image','adjust'].includes(j.type)&&j.status==='completed'&&j.output_path); },
    get canvasSrc(){ return this.imgResultView?this.outputUrl(this.currentJob.output_path):(this.selectedImage||''); },
    get imgJobActive(){ const j=this.currentJob; return !!(j&&(!j.type||j.type==='image'||j.type==='adjust')&&['queued','running'].includes(j.status)); },
    jobsForScreen(t){
      if(t!=='image')return this.jobsOfType(t);
      return [...this.jobsOfType('image'),...this.jobsOfType('adjust')]
        .sort((a,b)=>((b.started_at||b.completed_at||0)-(a.started_at||a.completed_at||0)));
    },
    get lastImageJob(){ return this.jobsForScreen('image')[0]||null; },
    queuePos(job){
      const id=job&&job.job_id;
      const t=job&&job.type;
      const q=this.jobs.filter(j=>(t?j.type===t:j.type==='image')&&j.status==='queued').sort((a,b)=>(a.started_at||0)-(b.started_at||0));
      const i=q.findIndex(j=>j.job_id===id); return i<0?1:i+1;
    },
    get etaLeftText(){
      const j=this.currentJob; if(!j||j.status!=='running')return '';
      const m=j.meta||{}; const w=Number(m.width)||this.resolution, h=Number(m.height)||w; const st=m.fast_mode!==false?8:40;
      const ws=(this.benchmarks||[]).filter(b=>b.status==='success'&&Number(b.width)===w&&Number(b.height)===h&&Number(b.steps)===st&&typeof b.wall_seconds==='number').map(b=>b.wall_seconds).sort((a,b)=>a-b);
      if(!ws.length)return '';
      const mid=Math.floor(ws.length/2); const median=ws.length%2?ws[mid]:(ws[mid-1]+ws[mid])/2;
      const left=median-(j.started_at?Date.now()/1000-j.started_at:0);
      if(left<=1)return '';
      return this.tr('etaLeft',{t:this.fmtSec(left)});
    },
    get visibleRenderJobs(){ const a=this.filteredJobs('render'); return this.showAllRender?a:a.slice(0,4); },
    get videoGroups(){
      const groups=[]; const map=new Map();
      for(const j of this.filteredJobs('video')){
        const key=this.baseName(j.meta&&j.meta.video)+'|'+this.jobSummary(j);
        const g=map.get(key);
        if(g) g.count++;
        else { const ng={job:j,count:1}; map.set(key,ng); groups.push(ng); }
      }
      return groups;
    },
    get visibleVideoJobs(){
      if(this.showAllVideo) return this.filteredJobs('video').map(job=>({job,count:1}));
      return this.videoGroups.slice(0,4);
    },
    get rmSummary(){
      const s=this.rmStatus;
      if(!s){const c=this.tr('checking');return {proxyOk:false,engineOk:false,runtimeOk:false,proxyText:c,engineText:c,runtimeText:c,vramText:c};}
      const proxyOk=String(s.proxy||'').toUpperCase()==='UP';
      const engineOk=String(s.engine||'').toLowerCase()==='loaded';
      const rt=String(s.runtime||'').split('/')[0].toLowerCase();
      const runtimeOk=rt==='ready';
      const runtimeText=runtimeOk?this.tr('ready'):((rt==='starting'||rt==='loading')?this.tr('starting'):this.tr('waiting'));
      const vramNum=parseInt(s.vram,10);
      const vramText=Number.isFinite(vramNum)?(vramNum/1024).toLocaleString(this.lang==='en'?'en-US':'id-ID',{maximumFractionDigits:1})+' GB':'—';
      return {proxyOk,engineOk,runtimeOk,proxyText:proxyOk?this.tr('connected'):this.tr('disconnected'),engineText:engineOk?this.tr('ready'):this.tr('notReady'),runtimeText,vramText};
    },
    get rmRaw(){ const s=this.rmStatus||{}; return this.tr('rawProxy')+': '+(s.proxy||'?')+' · '+this.tr('rawEngine')+': '+(s.engine||'?')+' · '+this.tr('rawRuntime')+': '+(s.runtime||'?')+' · '+this.tr('rawVram')+': '+(s.vram||'?'); },
    get etaMatches(){
      const st=this.fastMode?8:40;
      return (this.benchmarks||[]).filter(b=>b.status==='success'&&Number(b.width)===this.resolution&&Number(b.height)===this.resolution&&Number(b.steps)===st&&typeof b.wall_seconds==='number');
    },
    get etaStats(){
      const ws=this.etaMatches.map(b=>b.wall_seconds).sort((a,b)=>a-b);
      if(!ws.length)return null;
      const mid=Math.floor(ws.length/2);
      return {n:ws.length, median:ws.length%2?ws[mid]:(ws[mid-1]+ws[mid])/2, min:ws[0], max:ws[ws.length-1]};
    },
    get etaSamples(){ const s=this.etaStats; return s?this.tr('etaSamples',{n:s.n}):this.tr('noSamples'); },
    get etaMain(){
      const s=this.etaStats;
      const mode=this.fastMode?this.tr('modeFastShort'):this.tr('modeQualityShort');
      if(!s) return this.tr('etaNoData',{res:this.resolution+'×'+this.resolution+' px',mode:mode});
      if(s.n===1) return this.tr('etaOne',{t:this.fmtSec(s.median)});
      return this.tr('etaRange',{t:this.fmtSec(s.median),min:this.fmtSec(s.min),max:this.fmtSec(s.max)});
    },
    get etaNote(){
      const s=this.etaStats;
      if(!s) return this.tr('etaNoFabric');
      return this.tr('etaMeasured',{mode:this.fastMode?this.tr('etaModeFast'):this.tr('etaModeQuality')});
    },
    get videoStem(){ return this.selectedVideo?this.selectedVideo.split('/').pop().replace(/\.mp4$/,''):''; },
    get pageTitle(){ return this.tr(this.tabs.find(t=>t.id===this.tab)?.labelKey||'tabHome'); },
    get themeLabel(){ return this.tr(this.effectiveTheme==='dark'?'themeTargetDark':'themeTargetLight'); },
    get effectiveTheme(){ return this.theme==='auto'?(window.matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):this.theme; },
    get pageSubtitle(){ return {home:this.tr('subHome'),image:this.tr('subImage'),video:this.tr('subVideo'),motion:this.tr('subMotion'),agent:this.tr('subAgent'),system:this.tr('subSystem')}[this.tab]; },
    toggleSidebar(){ this.sidebarIcons=!this.sidebarIcons; this.saveSettings(); },
    selectTab(id,{focus=true}={}){
      if(!this.tabs.some(t=>t.id===id))return;
      const changed=this.tab!==id;
      this.tab=id;
      this.saveSettings();
      if(changed&&id==='agent')this.loadAgentData();
      if(focus)this.$nextTick(()=>{
        if(this.tab!==id)return;
        const main=this.$refs.studioMain;
        if(main)main.scrollTop=0;
        document.getElementById('screen-title-'+id)?.focus({preventScroll:true});
      });
    },
    get actionHint(){ return {analyze:this.tr('hintAnalyze'),clip:this.tr('hintClip'),extract:this.tr('hintExtract'),scenes:this.tr('hintScenes'),concat:this.tr('hintConcat'),compile:this.tr('hintCompile')}[this.videoAction]||''; },

    async init(){
      if(this._initDone)return; this._initDone=true;
      this.restoreSettings();
      await this.checkServer();
      const agentLoad = typeof this.loadAgentData==='function' ? this.loadAgentData() : Promise.resolve();
      await Promise.all([this.loadTestImages(),this.loadVideos(),this.loadHfProjects(),this.loadHistory(),this.refreshStatus(),this.loadBenchmarks(),this.loadModels(),agentLoad]);
      setInterval(()=>{if(!document.hidden)this.tick++;},1000);
      this.statusPoll=setInterval(()=>{if(!document.hidden)this.refreshStatus();},10000);
    },
    handleVideoFile(e){
      const files=Array.from((e.target&&e.target.files)||[]);
      if(e&&e.target)e.target.value='';
      this.uploadVideoFiles(files);
    },
    uploadVideoFiles(files){
      if(!files||!files.length||this.uploading)return;
      this.uploadMsg=''; this.uploadErr='';
      const valid=[], errors=[];
      for(const file of files){
        const okExt=/\.(mp4|mov|avi|mkv|webm)$/i.test(file.name);
        if(!okExt){errors.push(file.name+': '+this.tr('upBadFormat')); continue;}
        if(file.size>4*1024*1024*1024){errors.push(file.name+': '+this.tr('upTooBig')); continue;}
        if(!file.size){errors.push(file.name+': '+this.tr('upEmpty')); continue;}
        valid.push(file);
      }
      if(!valid.length){this.uploadErr=errors.join(' · '); return;}
      this.uploadVideosSequential(valid, errors);
    },
    async uploadVideosSequential(files, errors){
      if(this.uploading)return;
      this.uploading=true; this.uploadTotal=files.length; this.uploadCur=1; this.uploadPct=0;
      const uploaded=[], failed=[];
      const uploadOne=file=>new Promise(resolve=>{
        const fd=new FormData(); fd.append('file',file,file.name);
        const xhr=new XMLHttpRequest();
        this.uploadPct=0;
        xhr.upload.onprogress=ev=>{ if(ev.lengthComputable)this.uploadPct=Math.round(ev.loaded/ev.total*100); };
        xhr.onload=()=>{
          let d={}; try{d=JSON.parse(xhr.responseText);}catch{}
          if(xhr.status===200&&d.ok)resolve({ok:true,data:d});
          else resolve({ok:false,error:d.error||this.tr('upFailed',{code:xhr.status})});
        };
        xhr.onerror=()=>resolve({ok:false,error:this.tr('upConnLost')});
        xhr.open('POST','/api/upload-video?project='+encodeURIComponent(this.vidProject||'umum')); xhr.send(fd);
      });
      try{
        for(let i=0;i<files.length;i++){
          this.uploadCur=i+1; this.uploadPct=0;
          const res=await uploadOne(files[i]);
          if(res.ok)uploaded.push(res.data);
          else failed.push(files[i].name+': '+res.error);
        }
      }finally{
        this.uploading=false; this.uploadPct=0; this.uploadCur=0; this.uploadTotal=0;
      }
      await this.loadVideos();
      if(uploaded.length){
        const last=uploaded[uploaded.length-1];
        if(typeof this.selectVideo==='function')this.selectVideo(last.path); else this.selectedVideo=last.path;
        this.uploadMsg=uploaded.length>1
          ? this.tr('upManyOk',{n:uploaded.length})
          : this.tr('upOk')+(last.renamed?this.tr('upRenamed',{name:last.name}):'')+' · '+Math.round(last.size/1024)+' KB';
      }
      const allErr=(errors||[]).concat(failed);
      if(allErr.length){
        const detail=allErr.slice(0,3).join(' · ')+(allErr.length>3?' …':'');
        this.uploadErr=uploaded.length?this.tr('upSomeFailed',{n:allErr.length,detail}):detail;
      }
    },
    restoreSettings(){ try{const s=JSON.parse(localStorage.getItem('cs-settings')||'{}');
      if(s.resolution)this.resolution=s.resolution; if(typeof s.fastMode==='boolean')this.fastMode=s.fastMode;
      if(typeof s.prompt==='string')this.prompt=s.prompt;
      if(typeof s.imageGenPrompt==='string')this.imageGenPrompt=s.imageGenPrompt;
      if(typeof s.orchPrompt==='string')this.orchPrompt=s.orchPrompt;
      if(this.tabs.some(t=>t.id===s.tab))this.tab=s.tab; if(s.theme)this.theme=s.theme;
       if(['edit','generate'].includes(s.imageMode)&&typeof this.imageMode==='string')this.imageMode=s.imageMode;
       if(['auto','1:1','16:9','16:10','9:16','4:3','3:4'].includes(s.imageAspect))this.imageAspect=s.imageAspect;
       if(['16:9','9:16','1:1'].includes(s.videoGenRatio))this.videoGenRatio=s.videoGenRatio;
       if(['480p','720p'].includes(s.videoGenResolution))this.videoGenResolution=s.videoGenResolution;
       if(['low','normal','high','veryhigh'].includes(s.imageQuality))this.imageQuality=s.imageQuality;
      if(s.lang)this.lang=s.lang;
       if(typeof s.sidebarIcons==='boolean')this.sidebarIcons=s.sidebarIcons;
       if(typeof s.forceDesktop==='boolean')this.forceDesktop=s.forceDesktop;}catch{}
      try{document.documentElement.lang=this.lang;}catch{}
      this.applyDesktopLayout();
      this.applyTheme(); try{window.matchMedia('(prefers-color-scheme: light)').addEventListener('change',()=>{if(this.theme==='auto')this.applyTheme();});}catch(e){} },
      saveSettings(){ try{localStorage.setItem('cs-settings',JSON.stringify({resolution:this.resolution,fastMode:this.fastMode,prompt:this.prompt,imageGenPrompt:this.imageGenPrompt,orchPrompt:this.orchPrompt,imageMode:this.imageMode,imageAspect:this.imageAspect,videoGenRatio:this.videoGenRatio,videoGenResolution:this.videoGenResolution,imageQuality:this.imageQuality,tab:this.tab,theme:this.theme,lang:this.lang,sidebarIcons:this.sidebarIcons,forceDesktop:this.forceDesktop}));}catch{} },
      toggleForceDesktop(){ this.forceDesktop=!this.forceDesktop; this.applyDesktopLayout(); this.saveSettings(); },
      applyDesktopLayout(){ try{document.body.classList.toggle('force-desktop',!!this.forceDesktop);}catch{} },
    toggleTheme(){ this.setTheme(this.effectiveTheme==='light'?'dark':'light'); },
    applyTheme(){ const light=this.theme==='light'||(this.theme==='auto'&&window.matchMedia('(prefers-color-scheme: light)').matches); document.documentElement.classList.toggle('light',light); },
    tr(key,params){
      const d=I18N[this.lang]||I18N.id; let s=d[key]; if(s==null)s=I18N.id[key]; if(s==null)return key;
      if(params)for(const k in params)s=s.split('{'+k+'}').join(params[k]);
      return s;
    },
    setLang(l){ this.lang=(l==='en')?'en':'id'; try{document.documentElement.lang=this.lang;}catch{} this.saveSettings(); },
    setTheme(t){ if(['auto','light','dark'].includes(t)){ this.theme=t; this.applyTheme(); this.saveSettings(); } },
    openSettings(){ this.settingsOpen=true; },
     resetSettings(){ this.theme='auto';this.lang='en';this.sidebarIcons=false;this.forceDesktop=false;this.resolution=1024;this.fastMode=true;this.imageQuality='high';this.videoGenRatio='16:9';this.videoGenResolution='480p';
      this.prompt='';this.imageGenPrompt='';this.orchPrompt='';this.imageMode='edit';
      try{document.documentElement.lang=this.lang;}catch{} this.applyDesktopLayout(); this.applyTheme(); this.saveSettings();
      this.settingsOpen=false; this.notify('✓',this.tr('settingsResetDone')); },

    async checkServer(){ try{const r=await fetch('/api/test-images');this.serverStatus=r.ok?'online':'offline';}catch{this.serverStatus='offline';} },
    async retryServer(){ this.serverStatus='checking'; await this.checkServer(); if(this.serverStatus==='online'){ const agentLoad=typeof this.loadAgentData==='function'?this.loadAgentData():Promise.resolve(); await Promise.all([this.loadHistory(),this.refreshStatus(),agentLoad]); } },
    async loadList(field,url,key){
      const request=(this.listRequest[field]||0)+1;
      this.listRequest[field]=request;
      if(this.listStatus[field]!=='ready')this.listStatus[field]='loading';
      try{
        const response=await fetch(url);
        if(!response.ok)throw new Error('HTTP '+response.status);
        const data=await response.json();
        const items=key?data?.[key]:data;
        if(!Array.isArray(items))throw new Error('Invalid list response');
        if(this.listRequest[field]!==request)return false;
        this[field]=items;
        this.listStatus[field]='ready';
        return true;
      }catch{
        if(this.listRequest[field]===request)this.listStatus[field]='error';
        return false;
      }
    },
    loadTestImages(){ return this.loadList('testImages','/api/test-images'); },
    loadVideos(){ return this.loadList('videos','/api/videos'); },
    loadHfProjects(){ return this.loadList('hfProjects','/api/hf-projects'); },
    loadHistory(){ return this.loadList('jobs','/api/jobs'); },
    async loadBenchmarks(){ try{this.benchmarks=await (await fetch('/api/benchmarks')).json();}catch{} },
    async loadModels(){ try{this.models=await (await fetch('/api/models')).json();}catch{} },
    async refreshStatus(){ try{const r=await fetch('/api/status'); if(!r.ok)throw new Error('HTTP '+r.status); this.rmStatus=await r.json(); this.serverStatus='online';}catch{this.serverStatus='offline';} },
    rmChipClass(){
      if(!this.rmStatus)return 'c-queued';
      const st=(this.rmStatus.runtime||'').split('/')[0];
      if(st==='ready')return 'c-completed';
      if(st==='starting'||st==='loading')return 'c-running';
      return 'c-queued';
    },
    rmChipText(){
      if(!this.rmStatus)return '…';
      const st=(this.rmStatus.runtime||'').split('/')[0];
      const map={ready:'chipAktif',starting:'chipMenyalakan',loading:'chipMemuat',stopped:'chipNonaktif',stale:'chipNonaktif'};
      return this.tr('rmLocalModel')+' '+(map[st]?this.tr(map[st]):(st||'?'));
    },

    jobTypeLabel(t){ return {image:this.tr('jobImage'),adjust:this.tr('jobAdjust'),video:this.tr('jobVideo'),render:this.tr('jobRender'),system:this.tr('jobSystem')}[t]||t||this.tr('jobGeneric'); },
    statusLabel(s){ return {queued:this.tr('stQueued'),running:this.tr('stRunning'),completed:this.tr('stCompleted'),failed:this.tr('stFailed'),cancelled:this.tr('stCancelled')}[s]||s||''; },
    baseName(p){ return p?String(p).split(/[\\/]/).pop():''; },
    videoLabel(p){
      const n=this.baseName(p); if(!n)return '';
      if(String(p).startsWith('output/ui/')) return n+' '+this.tr('resSuffix');
      if(String(p).startsWith('projects/')) return n+' '+this.tr('projSuffix');
      return n;
    },
    projectLabel(p){ return this.baseName(p); },
    testImageLabel(name){ const m=String(name||'').match(/(768|1024)/); return m?this.tr('sample',{res:m[1]+'×'+m[1]}):String(name||'').replace(/\.[^.]+$/,''); },
    fmtWhen(job){
      const ts=job&&(job.completed_at||job.started_at); if(!ts)return '';
      const d=new Date(ts*1000), now=new Date(), pad=n=>String(n).padStart(2,'0');
      const hm=pad(d.getHours())+':'+pad(d.getMinutes());
      if(d.toDateString()===now.toDateString())return hm;
      const months=['mJan','mFeb','mMar','mApr','mMei','mJun','mJul','mAgu','mSep','mOkt','mNov','mDes'];
      return d.getDate()+' '+this.tr(months[d.getMonth()])+' '+hm;
    },
    jobSummary(j){
      const m=(j&&j.meta)||{};
      if(j.type==='image') return m.prompt?String(m.prompt).slice(0,36):'';
      if(j.type==='adjust') return m.description?String(m.description).slice(0,36):'';
      if(j.type==='video'){
        const a=String(m.action||'');
        if(a.startsWith('analyze')) return this.tr('sumAnalyzeVideo');
        if(a.startsWith('clip')){
          const mm=a.match(/clip\s+([\d.]+)s\s+\+([\d.]+)s/);
          return mm?this.tr('sumClip',{s:mm[1],d:mm[2]}):this.tr('sumClipGeneric');
        }
        if(a.startsWith('extract')){
          const mm=a.match(/extract\s+([\d.]+)\s+fps/);
          return mm?this.tr('sumExtract',{f:mm[1]}):this.tr('sumExtractGeneric');
        }
        if(a.startsWith('scenes')){
          const t=a.match(/target=([^\s]+)/), th=a.match(/thr=([^\s]+)/);
          return this.tr('sumScenes',{t:t?t[1]:'?',th:th?th[1]:'?'});
        }
        if(a.startsWith('compile')){
          const t=a.match(/compile\s+([\d.]+)s/);
          return this.tr('sumCompile',{t:t?t[1]:'?'});
        }
        return a;
      }
      if(j.type==='render') return m.output?this.tr('sumResult',{name:this.baseName(m.output)}):(m.project?this.tr('sumResult',{name:this.baseName(m.project)}):'');
      if(j.type==='system'){
        const a=String(m.action||'');
        if(a==='pause')return this.tr('pauseQwen');
        if(a==='resume')return this.tr('resumeQwen');
        if(a==='self-test ringan')return this.tr('selftestLight');
        if(a==='self-test heavy')return this.tr('selftestHeavy');
        const bm=a.match(/^benchmark\s+(\d+)x(\d+)\s+([\d.]+)\s+step/);
        if(bm)return this.tr('sumBenchmark',{w:bm[1],h:bm[2],s:bm[3]});
        return a;
      }
      return '';
    },

    handleDrop(e){ this.dragOver=false; const f=e.dataTransfer.files[0]; if(f&&f.type.startsWith('image/'))this.processFile(f); },
    handleFileSelect(e){ const f=e.target.files[0]; if(f)this.processFile(f); },
    processFile(file){ const r=new FileReader(); r.onload=e=>{this.selectedImage=e.target.result;this.selectedImageName=file.name;this.selectedImageFile=file;this.selectedTestImage=null;this.viewingResult=false;this.compareView=false;}; r.readAsDataURL(file); },
    selectTestImage(img){ this.selectedTestImage=img.name; this.selectedImage='/static/'+img.name; this.selectedImageName=img.name; this.selectedImageFile=null; this.viewingResult=false; this.compareView=false; },

    async post(url,params){ const p=new URLSearchParams(); for(const k in params)p.append(k,params[k]);
      const res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:p}); return res.json(); },

    notify(icon,title,msg,actionLabel,actionJob){
      const id=++toastSeq; this.toasts.push({id,icon,title,msg,actionLabel:actionLabel||'',actionJob:actionJob||null,show:true});
      setTimeout(()=>this.dismissToast(id), actionLabel?6500:4000); },
    dismissToast(id){ this.toasts=this.toasts.filter(t=>t.id!==id); },
    runToastAction(t){ const job=t&&t.actionJob; const id=t&&t.id; if(id)this.dismissToast(id); if(job)this.openJob(job); },

    async startEdit(){ if(this.imageMode==='generate'){return this.runImageGeneration();} if(!this.canSubmit||this.isProcessing)return; this.isProcessing=true;
      const size=this.editSize||{width:this.resolution,height:this.resolution};
      const params={prompt:this.prompt,width:size.width,height:size.height,fast_mode:this.fastMode,lora:this.lora,negative:this.imageNegative,seed:this.imageSeed};
      if(this.selectedImageFile){params.image_name=this.selectedImageName;params.image_data=this.selectedImage;}
      else if(this.selectedTestImage){params.test_image_name=this.selectedTestImage;}
      try{const d=await this.post('/api/edit-image',params); if(d.job_id){this.trackJob(d.job_id);this.saveSettings();await this.loadHistory();}else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);}
      catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);} finally{this.isProcessing=false;} },
    async runVideo(){ if(this.isProcessing)return;
      const isComp=this.videoAction==='compile';
      const isMulti=this.videoAction==='concat'||isComp;
      const vids=isMulti?(this.videoMulti||[]):(this.selectedVideo?[this.selectedVideo]:[]);
      const needKey=isComp?'needOneVideo':'needMulti';
      if(!vids.length){this.notify('ℹ️',this.tr('needInput'),isMulti?this.tr(needKey):this.tr('retryPickVideo'));return;}
      if(isMulti&&vids.length<(isComp?1:2)){this.notify('ℹ️',this.tr('needInput'),this.tr(needKey));return;}
      this.isProcessing=true;
      const params={action:this.videoAction};
      if(isMulti)params.videos=vids.join(',');
      else params.video=this.selectedVideo;
      if(this.videoAction==='clip'){params.start=this.clipStart;params.duration=this.clipDuration;}
      else if(this.videoAction==='extract')params.fps=this.extractFps;
      else if(this.videoAction==='scenes'){params.target=this.sceneTarget;params.threshold=this.sceneThreshold;}
      else if(isComp){
        params.target=this.opCompile.target;
        params.transition=this.opCompile.transition;
        params.transition_duration=this.opCompile.duration;
        params.threshold=this.opCompile.threshold;
        params.segment=this.opCompile.segment;
        params.max_share=this.opCompile.maxShare;
      }
      try{const d=await this.post('/api/video',params); if(d.job_id){this.trackJob(d.job_id);await this.loadHistory();this.loadFrames();}else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);}
      catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);} finally{this.isProcessing=false;} },
    async startRender(){ if(!this.selectedProject||this.isProcessing)return; this.isProcessing=true;
      try{const d=await this.post('/api/render',{project:this.selectedProject,output:this.renderOutput}); if(d.job_id){this.trackJob(d.job_id);await this.loadHistory();}else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);}
      catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);} finally{this.isProcessing=false;} },
    async systemAction(action){
      if(action==='pause'||action==='selftest-heavy'){
        this.pendingConfirm={action,titleKey:action==='pause'?'confirmPauseTitle':'confirmHeavyTitle',bodyKey:action==='pause'?'confirmPauseBody':'confirmHeavyBody'};
        return;
      }
      await this.runSystemAction(action);
    },
    async runSystemAction(action){
      const names={pause:this.tr('pauseQwen'),resume:this.tr('resumeQwen'),selftest:this.tr('selftestLight'),'selftest-heavy':this.tr('selftestHeavy')};
      try{const d=await this.post('/api/system',{action}); if(d.job_id){this.trackJob(d.job_id);await this.loadHistory();}else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
        else this.notify('ℹ️',this.tr('notifyRequested'),this.tr('actionProcessed',{name:names[action]||action}));}
      catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);} setTimeout(()=>this.refreshStatus(),3000);
    },
    confirmOk(){
      const pending=this.pendingConfirm;
      this.pendingConfirm=null;
      if(!pending)return;
      switch(pending.kind){
        case 'orch':return this.orchDecide('approve');
        case 'clearcache':return this.doClearCache();
        case 'delete':return this.doDelete(pending.job);
        case 'deleteProject':return this.doDeleteVidProject(pending.id);
        default:return this.runSystemAction(pending.action);
      }
    },
    confirmCancel(){
      const pending=this.pendingConfirm;
      this.pendingConfirm=null;
      if(pending?.kind==='orch')return this.orchDecide('deny');
    },
    async startBenchmark(){ if(this.isProcessing)return; this.isProcessing=true;
      const params={action:'benchmark',width:this.benchWidth,height:this.benchHeight,steps:this.benchSteps,cfg:this.benchCfg};
      if(this.benchLora)params.lora='Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors';
      try{const d=await this.post('/api/system',params); if(d.job_id){this.trackJob(d.job_id);await this.loadHistory();}else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);}
      catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);} finally{this.isProcessing=false;} },

    trackJob(jobId,quiet,job){
      this.currentJob=job||{job_id:jobId,status:'queued',meta:{},result:null,error:null,output_path:null};
      if(!job||['image','adjust'].includes(job.type)){ this.viewingResult=!!(job&&['image','adjust'].includes(job.type)&&job.status==='completed'&&job.output_path); this.compareView=false; }
      this.startDockPoll();
      if(this.pollInterval)clearInterval(this.pollInterval);
      const poll=async()=>{
        if(document.hidden)return;
        try{ const j=await (await fetch(`/api/job/${jobId}`)).json(); this.currentJob=j;
          if(j.error&&!j.status){ clearInterval(this.pollInterval); this.pollInterval=null; if(!quiet)this.notify('❌',this.tr('notifyFailed'),j.error); return; }
          this.serverStatus='online';
          if(!['running','queued'].includes(j.status)){
            clearInterval(this.pollInterval);this.pollInterval=null;
            if(['image','adjust'].includes(j.type)&&j.status==='completed'&&j.output_path)this.viewingResult=true;
            if(j.type==='video'&&j.status==='completed'&&j.meta&&j.meta.out&&this.tab==='video'&&typeof this.showResult==='function')this.showResult();
            if(j.type==='video'&&j.status==='completed'&&j.meta&&j.meta.generation==='wan')await this.loadVideos();
            await this.loadHistory(); this.refreshStatus(); if(j.type==='system')this.loadBenchmarks();
            if(!this.dockJobs.length)this.stopDockPoll();
            if(quiet)return;
            const label=this.jobTypeLabel(j.type), summary=this.jobSummary(j);
            if(j.status==='completed')this.notify('✅',this.tr('notifyDone'),this.tr('doneMsg',{label:label,summary:summary?' · '+summary:''}),this.tr('view'),j);
            else if(j.status==='failed')this.notify('❌',this.tr('notifyFailed'),this.tr('failMsg',{label:label,error:(j.error||'').slice(0,80)||this.tr('noMessage')}),this.tr('view'),j);
            else if(j.status==='cancelled')this.notify('⏹',this.tr('notifyCancelled'),this.tr('cancelMsg',{label:label}),this.tr('view'),j);
          }
        }catch{ this.serverStatus='offline'; }
      };
      poll();
      this.pollInterval=setInterval(poll,2000);
    },
    openJob(job){ if(!job)return;
      this.selectTab({image:'image',video:'video',render:'motion',system:'system'}[job.type]||'image');
      this.viewJob(job);
    },
    viewJob(job){
      if(job&&job.type==='image'){
        const generated=job.meta&&job.meta.generation==='z-image';
        this.imageMode=generated?'generate':'edit';
        if(generated)this.imageGenPrompt=(job.meta&&job.meta.prompt)||'';
        else this.prompt=(job.meta&&job.meta.prompt)||'';
        this.saveSettings();
      } else if(job&&job.type==='adjust'){
        this.imageMode='edit'; this.saveSettings();
      }
      if(job&&job.type==='video'&&job.meta&&job.meta.video)this.selectedVideo=job.meta.video;
      if(job&&job.type==='video'&&String(job.meta&&job.meta.action||'').startsWith('extract'))this.loadFrames();
      if(job&&job.type==='video'&&typeof this.setVideoMode==='function')
        this.setVideoMode(job.meta&&job.meta.generation==='wan'?'generate':'edit');
      if(job&&job.type==='video'&&typeof this.setVideoToolForAction==='function'){
        const m=job.meta||{}; this.setVideoToolForAction(m.op||String(m.action||'').split(' ')[0]);
      }
      this.trackJob(job.job_id,true,job);
      if(job&&job.type==='video'&&job.status==='completed'&&job.meta&&job.meta.out&&typeof this.showResult==='function')this.showResult();
    },
    async cancelJob(){ const id=this.currentJob&&this.currentJob.job_id; if(id)await this.cancelById(id); },
    async cancelById(id){ if(!id)return;
      try{ const d=await this.post('/api/cancel',{job_id:id});
        if(d&&d.error){ this.notify('⚠️',this.tr('cancelFailed'),d.error); return; }
        if(d&&['completed','failed','cancelled'].includes(d.status)) this.notify('ℹ️',this.tr('notifyInfo'),this.tr('alreadyStatus',{status:this.statusLabel(d.status).toLowerCase()}));
        else this.notify('⏹',this.tr('cancelRequested'),this.tr('cancelJobStopped'));
        await this.loadHistory();
      }catch(e){ this.notify('⚠️',this.tr('cancelFailed'),e.message); } },
    jobsOfType(t){ return this.jobs.filter(j=>j.type===t).slice().sort((a,b)=>((b.started_at||b.completed_at||0)-(a.started_at||a.completed_at||0))); },
    projectKey(job){
      const m=(job&&job.meta)||{}; let src='';
      if(job.type==='image')src=m.image||'';
      else if(job.type==='adjust')src=m.source||'';
      else if(job.type==='video')src=m.video||'';
      else if(job.type==='render')src=m.project||'';
      if(!src)return '';
      return this.baseName(src).replace(/\.[^.]+$/,'').trim();
    },
    jobProject(j){
      const m=(j&&j.meta)||{};
      if(m.project)return m.project;
      const v=String(m.video||'');
      if(v.startsWith('projects/')){const p=v.split('/');return p.length>=3?p[1]:'umum';}
      return 'umum';
    },
    projectOptions(type){
      const set=new Set();
      for(const j of this.jobsForScreen(type)){ const k=this.projectKey(j); if(k)set.add(k); }
      return [...set].sort((a,b)=>a.localeCompare(b,'id'));
    },
    filteredJobs(type){
      const f=type==='image'?this.filterImage:type==='video'?this.filterVideo:type==='render'?this.filterRender:'';
      let list=this.jobsForScreen(type);
      if(type==='video'&&this.vidProject)list=list.filter(j=>this.jobProject(j)===this.vidProject);
      return f?list.filter(j=>this.projectKey(j)===f):list;
    },
    openProjectRow(p){
      const t=p.lastJob&&p.lastJob.type;
      if(t==='image')this.filterImage=p.name;
      else if(t==='video')this.filterVideo=p.name;
      else if(t==='render')this.filterRender=p.name;
      if(t)this.openJob(p.lastJob);
    },
    openDashProject(p){
      if(p.hfPath){
        this.selectedProject=p.hfPath; this.renderOutput=p.name;
        this.motionPickProject(); this.selectTab('motion'); this.motionGoStep('render');
        return;
      }
      this.openProjectRow({name:p.name,count:p.count,lastJob:p.lastJob});
    },
    get dockJobs(){ return this.jobs.filter(j=>['queued','running'].includes(j.status)); },
    isAnalyzeJob(){ return !!this.currentJob&&this.currentJob.type==='video'&&!!this.currentJob.meta&&String(this.currentJob.meta.action||'').startsWith('analyze'); },
    get analyze(){ if(!this.isAnalyzeJob()||this.currentJob.status!=='completed'||!this.currentJob.result)return null;
      try{ const txt=this.currentJob.result; const s=txt.indexOf('{'); if(s<0)return null;
        const d=JSON.parse(txt.slice(s)); const f=d.format||{}; const v=(d.streams||[]).find(x=>x.codec_type==='video')||{}; const a=(d.streams||[]).find(x=>x.codec_type==='audio')||{};
        return { duration:f.duration?Number(f.duration).toFixed(1)+'s':null, size:f.size?Math.round(f.size/1024)+' KB':null, resolution:v.width&&v.height?v.width+'×'+v.height:null, fps:this.fmtFps(v.avg_frame_rate), vcodec:v.codec_name||null, acodec:a.codec_name||null };
      }catch(e){ return null; } },
    startDockPoll(){ if(this.dockPoll)return; this.dockPoll=setInterval(()=>{ if(!document.hidden)this.loadHistory(); },2000); },
    stopDockPoll(){ if(this.dockPoll){clearInterval(this.dockPoll);this.dockPoll=null;} },
    toggleErrorDetail(){ this.showErrorDetail=!this.showErrorDetail; },
    selectDockJob(job){ this.openJob(job); },
    cancelDockJob(job){ return this.cancelById(job&&job.job_id); },
    retryCurrent(){
      const j=this.currentJob; if(!j||!j.job_id||this.isProcessing)return;
      const m=j.meta||{};
      if(j.type==='image'){
        if(m.generation==='z-image'){
          this.selectTab('image'); this.prompt=m.prompt||this.prompt;
          this.resolution=Number(m.width)||this.resolution; this.imageMode='generate';
          this.saveSettings(); this.runImageGeneration(); return;
        }
        this.selectTab('image'); this.prompt=m.prompt||this.prompt; this.resolution=Number(m.width)||this.resolution; this.fastMode=m.fast_mode!==false;
        const t=(this.testImages||[]).find(i=>i.name===m.image); if(t)this.selectTestImage(t);
        this.saveSettings();
        if(this.canSubmit)this.startEdit();
        else this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickImage'));
      } else if(j.type==='video'){
        if(m.generation==='wan'){
          this.rerunVideo(j);
          if(this.videoGenMode==='image'&&!this.videoGenImageData){
            this.notify('ℹ️',this.tr('needInput'),this.tr('genNeedSource'));
          }else this.startVideoGeneration();
          return;
        }
        this.selectTab('video'); this.selectedVideo=m.video||this.selectedVideo;
        if(m.op&&this.applyOpMeta(m)){ this.saveSettings(); this.runOpNow(m.op); return; }
        const a=String(m.action||'analyze');
        if(a.startsWith('clip')){
          this.videoAction='clip'; const mm=a.match(/clip\s+([\d.]+)s\s+\+([\d.]+)s/);
          if(mm){this.clipStart=Number(mm[1]);this.clipDuration=Number(mm[2]);}
        } else if(a.startsWith('extract')){
          this.videoAction='extract'; const mm=a.match(/extract\s+([\d.]+)\s+fps/); if(mm)this.extractFps=Number(mm[1]);
        } else if(a.startsWith('scenes')){
          this.videoAction='scenes'; const t=a.match(/target=([^\s]+)/), th=a.match(/thr=([^\s]+)/);
          if(t)this.sceneTarget=Number(t[1]); if(th)this.sceneThreshold=Number(th[1]);
        } else this.videoAction='analyze';
        if(typeof this.setVideoToolForAction==='function')this.setVideoToolForAction(this.videoAction);
        if(this.selectedVideo)this.runVideo();
        else this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));
      } else if(j.type==='render'){
        this.selectTab('motion'); this.selectedProject=m.project||this.selectedProject;
        if(m.output)this.renderOutput=this.baseName(m.output).replace(/\.mp4$/i,'');
        if(this.selectedProject)this.startRender();
        else this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickProject'));
      } else if(j.type==='system'){
        this.selectTab('system'); const a=String(m.action||'');
        if(a==='pause')this.systemAction('pause');
        else if(a==='resume')this.systemAction('resume');
        else if(a.includes('self-test ringan'))this.systemAction('selftest');
        else if(a.includes('self-test heavy'))this.systemAction('selftest-heavy');
        else if(a.startsWith('benchmark'))this.startBenchmark();
        else this.notify('ℹ️',this.tr('notifyInfo'),this.tr('retrySystemFromPanel'));
      }
    },
    outputUrl(p){ if(!p)return ''; const s=String(p).replace(/\\/g,'/'); return s.startsWith('output/ui/')?'/ui-output/'+s.slice('output/ui/'.length):'/output/'+s.split('/').pop(); },
    thumbUrl(job){ return job.thumb_url||this.outputUrl(job.output_path); },
    imgFail(e,key,full){
      if(full&&e.target.dataset.fb!=='1'&&e.target.getAttribute('src')!==full){ e.target.dataset.fb='1'; e.target.src=full; return; }
      this.broken[key]=true;
    },
    fmtSec(sec){ const s=Math.round(sec); return s>=90?`${Math.floor(s/60)}m ${s%60}s`:`${s} ${this.tr('sec')}`; },
    fmtFps(r){ if(!r)return null; const m=String(r).match(/^([\d.]+)\/([\d.]+)$/); const n=m?Number(m[1])/Number(m[2]):Number(String(r)); if(!isFinite(n)||n<=0)return null; return String(Math.round(n*100)/100); },
    renderVideoUrl(){ const o=this.currentJob&&this.currentJob.meta&&this.currentJob.meta.output; return o?'/ui-output/'+o.split('/').pop():''; },
    beforeUrl(){ const i=this.currentJob&&this.currentJob.meta&&this.currentJob.meta.image; return i?'/static/'+i:''; },
    clipUrl(){
      const o=this.currentJob&&this.currentJob.meta&&this.currentJob.meta.out;
      if(o)return '/ui-output/'+this.baseName(o);
      return this.videoStem?'/ui-output/'+this.videoStem+'-clip.mp4':'';
    },
    sourceUrl(){
      const v=this.selectedVideo; if(!v)return '';
      const s=String(v).replace(/\\/g,'/');
      let p;
      if(s.startsWith('output/ui/'))p='/ui-output/'+s.slice('output/ui/'.length);
      else if(s.startsWith('output/'))p='/output-root/'+s.slice('output/'.length);
      else p='/'+s.replace(/^\/+/,'');
      return p.split('/').map((x,i)=>i?encodeURIComponent(x):x).join('/');
    },
    chipClass(s){ return {'queued':'c-queued','running':'c-running','completed':'c-completed','failed':'c-failed','cancelled':'c-cancelled'}[s]||'c-running'; },
    fmtElapsed(job){ if(!job)return ''; void this.tick; const start=job.started_at||0; const end=job.completed_at||(Date.now()/1000);
      const s=Math.max(0,Math.floor(end-start)); return `${Math.floor(s/60)}m ${s%60}s`; },
    isClipJob(){ return this.currentJob&&this.currentJob.meta&&this.currentJob.meta.action&&this.currentJob.meta.action.startsWith('clip'); },
    hasClipResult(){ return !!this.isClipJob()&&!!this.currentJob&&this.currentJob.status==='completed'; },
    isExtractJob(){ return this.currentJob&&this.currentJob.meta&&this.currentJob.meta.action&&this.currentJob.meta.action.startsWith('extract'); },
    async loadFrames(){ if(!this.videoStem)return; try{this.frames=await (await fetch(`/api/frames?dir=${this.videoStem}-frames`)).json();}catch{this.frames=[];} },
    rerunImage(job){
      this.selectTab('image');
      if(job.meta){
        const generated=job.meta.generation==='z-image';
        if(generated)this.imageGenPrompt=job.meta.prompt||'';
        else this.prompt=job.meta.prompt||'';
        this.resolution=Number(job.meta.width)||1024;this.fastMode=job.meta.fast_mode!==false;
        this.imageMode=generated?'generate':'edit';
        const t=(this.testImages||[]).find(i=>i.name===job.meta.image); if(t)this.selectTestImage(t);
      }
      this.saveSettings();
    },
    rerunLast(){ const j=this.lastImageJob; if(j)this.rerunAndGo(j); },
    rerunAndGo(job){
      const m=(job&&job.meta)||{};
      if(job.type==='adjust'&&typeof this.rerunAdjust==='function'){
        this.rerunAdjust(job);
        if(this.adjSource())this.runAdjust();
        return;
      }
      this.rerunImage(job);
      if(m.generation==='z-image'){this.runImageGeneration();return;}
      const ok=this.selectedTestImage===m.image||this.selectedImageName===m.image;
      if(ok&&this.prompt.trim())this.startEdit();
      else this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickImage'));
    },
    applyChip(key){
      /* Dropdown contoh: label pendek = judul, teks yang diisi = instruksi lengkap (kunci *Long). */
      const longKey=key+'Long';
      this.prompt=this.tr(longKey); this.saveSettings();
      this.$nextTick(()=>{ if(this.$refs.promptInput)this.$refs.promptInput.focus(); });
    },
    rerunVideo(job){
      this.selectTab('video'); const m=(job&&job.meta)||{};
      if(m.generation==='wan'){
        this.setVideoGenerationMode(String(m.action||'').includes('image-to-video')?'image':'text');
        this.videoGenPrompt=m.prompt||'';
        this.videoGenPreset=Number(m.frames)===17?'short':'standard';
        if(['16:9','9:16','1:1'].includes(m.ratio))this.videoGenRatio=m.ratio;
        this.videoGenResolution=['480p','720p'].includes(m.resolution)?m.resolution:'480p';
        this.saveSettings();
        return;
      }
      if(m.op&&this.applyOpMeta(m)){ this.saveSettings(); return; }
      if(m.video)this.selectedVideo=m.video;
      const a=String(m.action||'analyze');
      if(a.startsWith('clip')){
        this.videoAction='clip'; const mm=a.match(/clip\s+([\d.]+)s\s+\+([\d.]+)s/);
        if(mm){this.clipStart=Number(mm[1]);this.clipDuration=Number(mm[2]);}
      } else if(a.startsWith('extract')){
        this.videoAction='extract'; const mm=a.match(/extract\s+([\d.]+)\s+fps/); if(mm)this.extractFps=Number(mm[1]);
      } else if(a.startsWith('scenes')){
        this.videoAction='scenes'; const t=a.match(/target=([^\s]+)/), th=a.match(/thr=([^\s]+)/);
        if(t)this.sceneTarget=Number(t[1]); if(th)this.sceneThreshold=Number(th[1]);
      } else this.videoAction='analyze';
      if(typeof this.setVideoToolForAction==='function')this.setVideoToolForAction(this.videoAction);
      this.saveSettings();
    },
    rerunRender(job){
      if(!job)return;
      this.syncRenderSelection(job);
      this.selectTab('motion');
      this.motionGoStep('render');
    },
  };
  return applyUiExt(base, I18N);
}
