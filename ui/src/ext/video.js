/* ext/video.js — screen extension for the video screen (unit work area).
   Convention: keep function videoExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function videoExt(I18N){
  const srtTimestampPattern='\\d{2,}:\\d{2}:\\d{2}[,.]\\d{3}';
  const srtTimingLine=new RegExp('^\\s*('+srtTimestampPattern+')\\s+-->\\s+('+srtTimestampPattern+')(\\s.*)?$');
  let srtCache;
  const wanResolutionSpecs={
    '16:9':{
      '480p':{width:832,height:480},
      '720p':{width:1280,height:704},
    },
    '9:16':{
      '480p':{width:480,height:832},
      '720p':{width:704,height:1280},
    },
    '1:1':{
      '480p':{width:480,height:480},
      '720p':{width:704,height:704},
    },
  };
  const wanPresetSpecs={
    short:{frames:17,steps:20},
    standard:{frames:41,steps:30},
  };
  const manualTransitionFrames=[0,9,15,24];
  // xfade names verified against the bundled FFmpeg build; 'fade' is the default.
  const manualTransitionStyles=['fade','fadeblack','fadewhite','wipeleft','slideleft','circlecrop'];
  Object.assign(I18N.id,{
    vPlay:'Putar',vDeleteResult:'Hapus hasil',
    secTranscribe:'1 · Buat subtitle otomatis',secSubtitleStyle:'2 · Atur & tempel subtitle',trLang:'Bahasa',trBeam:'Beam size',
    trLangPh:'auto = deteksi otomatis',
    trHint:'Ubah suara rekaman menjadi file .srt dengan faster-whisper lokal. Setelah selesai, pilih “Pakai hasil transkripsi”, lalu tempel subtitle ke video.',
    trRun:'Transkripsikan video',trUseSrt:'Pakai hasil transkripsi',subBurnRun:'Tempel subtitle ke video',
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
     highlightPlanRun:'Cari momen untuk timeline',highlightPlanHint:'Centang beberapa video di Media, atau pilih satu klip. Saran memakai perubahan adegan, gerakan, dan energi audio; tinjau sebelum ditambahkan.',
     highlightAppend:'Tambahkan pilihan ke timeline',highlightAdded:'{n} potongan ditambahkan',highlightAlreadyAdded:'Potongan terpilih sudah ada di timeline.',
     highlightAppendFull:'Tambahkan klip utuh ke timeline',highlightNeedDuration:'Durasi “{name}” belum tersedia. Buka klip di pratinjau, lalu coba lagi.',
     highlightDraftLimit:'Timeline maksimal 100 potongan, 20 video sumber, dan durasi 2 jam.',
     directVideoTools:'Render sorotan langsung',subtitleOnResult:'Subtitle otomatis untuk hasil ini',
       chipCompile:'Buat video sorotan',hintCompile:'Unggah file rekaman ke Media, lalu pilih 1–20 video. Sistem menilai perubahan scene, gerak, dan level audio, lalu merangkai segmen terbaik sesuai durasi target.',
     compileModeAria:'Mode kompilasi',compileModeAuto:'Sorotan otomatis',compileModeSequence:'Atur urutan video',compileAdvanced:'Pengaturan lanjutan',
       compileSequenceHint:'Susun video di trek Urutan. Tambahkan klip utuh ke timeline untuk digabung sesuai susunan itu.',
     compileSequenceEmpty:'Tambahkan klip melalui tombol Tambah klip di trek Urutan pada timeline.',
      compileSequenceReady:'{n} klip · durasi sumber {t}',tlSeqConfigure:'Atur sorotan',
    multiPickCompile:'Pilih video (1–20)',needOneVideo:'Pilih minimal satu video di panel Media terlebih dahulu.',compileTarget:'Target durasi sorotan (detik)',trNone:'Tanpa transisi',
    compileThr:'Ambang perubahan scene (0–1)',compileSeg:'Panjang segmen maks. (detik)',compileShare:'Batas porsi per video (0–1)',
     sumCompile:'Video sorotan {t} dtk',
     sumHighlightPlan:'Draft sorotan · target {t} dtk',
    vPlusText:'+ Teks',vPlusAudio:'+ Audio',vActions:'Aksi cepat',hintConcat:'Pilih minimal 2 video untuk digabung (format/codec harus sama).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Teks',tlAudio:'Audio',
    tlPickFirst:'Pilih video dulu untuk melihat timeline.',tlNoSelection:'Pilih klip di Media untuk menampilkan trek timeline.',tlNoText:'Belum ada layer teks.',tlNoAudio:'Belum ada layer audio.',
    tlNote:'Track teks/audio mengikuti job terakhir yang memakai op tersebut.',
      tlSeqTrack:'Urutan',tlSeqAdd:'+ Tambah klip',tlSeqEmpty:'Urutan kosong. Pilih klip di Media, lalu tekan “Tambah klip”.',tlSeqMoveLeft:'Geser ke awal',tlSeqMoveRight:'Geser ke akhir',tlSeqRemove:'Hapus dari urutan',tlSeqTotal:'Total {t}',
     tlDraftTrack:'Potongan manual',tlDraftEmpty:'Belum ada potongan. Tandai In/Out pada video lalu tambahkan ke timeline.',
     tlPreviewPlay:'Putar timeline',tlPreviewClose:'Tutup pratinjau timeline',tlPreviewTitle:'Pratinjau timeline',
     tlPreviewPosition:'Posisi di timeline',tlPreviewClip:'Potongan {n}/{total} · {name}',
     tlPreviewLoading:'Memuat potongan…',tlPreviewError:'Pratinjau tidak bisa memutar “{name}”. Periksa file sumber atau pilih potongan lain.',
     tlDraftAdd:'Tambah ke timeline',tlMarkIn:'Tandai In',tlMarkOut:'Tandai Out',
     tlDraftHint:'Tandai In/Out lalu tambah potongan tanpa render. “Potong” membuat file hasil terpisah.',
     tlDraftRange:'{start} – {end} · {duration}',tlDraftTotal:'{n} potongan · {duration}',
     tlDraftExport:'Ekspor EDL JSON',tlDraftClear:'Kosongkan draft',
     tlDraftRender:'Render MP4',tlDraftRenderHint:'Membuat MP4 baru sesuai urutan dan transisi draft; resolusi mengikuti potongan pertama dan sumber tidak ditimpa.',
     tlTransLabel:'Transisi masuk',tlTransHint:'Transisi diterapkan saat Render MP4; pratinjau timeline memperkirakan bentuknya.',
     tlTransNone:'Potong langsung',tlTransShort:'Transisi 0,3 dtk',tlTransMedium:'Transisi 0,5 dtk',tlTransLong:'Transisi 0,8 dtk',
     tlTransStyleLabel:'Jenis transisi',tlTransStyleHint:'Pratinjau hanya memperkirakan bentuk transisi; hasil akhir dibuat saat Render MP4.',
     tlTransStyleFade:'Luntur',tlTransStyleFadeblack:'Luntur ke hitam',tlTransStyleFadewhite:'Luntur ke putih',
     tlTransStyleWipeleft:'Lapu',tlTransStyleSlideleft:'Geser',tlTransStyleCirclecrop:'Lingkaran',
     tlTransEstimate:'Perkiraan ekspor {duration} · {n} transisi',
     tlDraftBadRange:'Rentang tidak valid. Pastikan In sebelum Out dan keduanya berada dalam durasi video.',
     tlDraftSelection:'Potongan terpilih',tlUpdateCut:'Perbarui potongan',tlSplitAtPlayhead:'Pecah di playhead',
     tlClearSelection:'Lepas pilihan',tlSplitHint:'Pilih potongan di timeline. Atur In/Out lalu perbarui, atau pecah di playhead.',
     tlUndo:'Urungkan',tlRedo:'Ulangi',tlEditHistory:'Riwayat edit timeline',
     tlSplitPreviewHint:'Geser playhead ke tengah potongan, lalu pecah di posisi itu.',
     tlDraftMoveEarlier:'Pindahkan potongan lebih awal',tlDraftMoveLater:'Pindahkan potongan lebih akhir',tlDraftRemove:'Hapus potongan',
     tlTextTrack:'Track teks',tlTextAdd:'＋ Teks',tlTextEmpty:'Belum ada teks. Tekan “＋ Teks” untuk menambah teks di posisi playhead.',
     tlTextEdit:'Teks overlay',tlTextPh:'Isi teks overlay…',tlTextStart:'Mulai (dtk)',tlTextEnd:'Selesai (dtk)',
     tlTextApply:'Terapkan',tlTextRemove:'Hapus teks',tlTextDefault:'Teks',
     tlTextHint:'Teks tampil sebagai overlay saat pratinjau timeline dan dibakar ke MP4 saat render.',
     tlTextBadRange:'Rentang teks tidak valid. Mulai harus >= 0 dan selesai setelah mulai, di dalam durasi timeline.',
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
     srtEditorTitle:'Koreksi subtitle SRT',srtEditorHint:'Edit teks atau timestamp. Perubahan disimpan sebagai file SRT lokal.',
     srtCueCount:'Baris {n} dari {total}',srtCuePrev:'Baris sebelumnya',srtCueNext:'Baris berikutnya',
     srtCueStart:'Mulai',srtCueEnd:'Selesai',srtCueText:'Teks subtitle',srtCueApply:'Terapkan koreksi baris',
     srtCueSeek:'Lompat ke baris',srtCueInvalid:'Isi teks dan waktu HH:MM:SS,mmm. Waktu selesai harus setelah waktu mulai.',
     srtCueReset:'Batalkan koreksi baris',srtCuePending:'Terapkan atau batalkan koreksi baris sebelum melanjutkan.',
     srtRawEditor:'Edit SRT mentah',subPreviewToggle:'Tampilkan subtitle di pratinjau',
     srtSave:'Simpan koreksi SRT',srtDirty:'Ada koreksi yang belum disimpan.',srtInvalid:'Format SRT tidak valid atau tidak berisi timestamp.',
     srtLoadFail:'File SRT tidak dapat dibuka atau formatnya tidak valid.',srtSaved:'Koreksi SRT disimpan',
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
     delProjTitle:'Hapus proyek ini?',delProjBody:'Folder proyek “{name}” dan media di dalamnya akan dihapus permanen. Hasil render dikembalikan ke proyek Umum.',delProjOk:'Proyek dihapus',
     vidCloseProject:'Tutup proyek',vidCloseClip:'Tutup klip',vidDeleteProject:'Hapus proyek',vidDeleteMedia:'Hapus media',
     vidDeleteMediaBody:'“{name}” akan dihapus permanen dari penyimpanan lokal. Referensinya juga dihapus dari urutan dan draft potongan.',vidMediaDeleted:'Media dihapus',
     videoModeHeading:'Pilih alur video',videoModeEdit:'Edit video',videoModeGenerate:'Buat video',
     subVideoGenerate:'Buat video dengan model AI lokal Wan 2.2.',
     vidPreview:'Pratinjau',vidSource:'Sumber',vidResult:'Hasil',vidEmptyStage:'Unggah video atau pilih klip di panel Media untuk mulai.',
     videoGenEmptyStage:'Pratinjau hasil video muncul di sini setelah job selesai.',
    vPauseLbl:'Jeda',vidSeekAria:'Posisi pemutaran',vidBack5:'Mundur 5 detik',vidFwd5:'Maju 5 detik',vidFullscreen:'Layar penuh',
    vidSeekHint:'Klik untuk melompat ke posisi',
      vidInspector:'Alat',toolKlip:'Klip',toolMomen:'Sorotan',toolTransisi:'Transisi',toolWarna:'Warna',toolTeks:'Teks & subtitle',toolAudio:'Audio',
      secInfo:'Info & analisis',secCut:'Potong',secFrames:'Simpan frame',secCompile:'Buat sorotan otomatis',
     secScenes:'Scene → draft EDL',secConcat:'Gabung video',usePlayhead:'Pakai playhead',
     vidPickClip:'Pilih klip di panel Media untuk memakai alat ini.',vidNoSelectionTitle:'Pilih klip untuk mulai',vidOpenMedia:'Buka Media',
     clipMore:'Kecepatan, rasio & frame',sceneAdvanced:'Deteksi scene & gabung',
    transitionHint:'Centang minimal 2 video di panel Media, lalu atur transisi di sini.',
     vidTrackResults:'Hasil',vidBadgeResult:'hasil',vidBadgeUpload:'unggahan',
      genTitle:'Wan 2.2',genTextMode:'Teks → video',genImageMode:'Gambar → video',genRun:'Buat video',
      genPromptPh:'Jelaskan video yang ingin dibuat…',genImagePick:'Pilih gambar awal',genImageClear:'Hapus gambar',
      genImageNone:'Belum ada gambar',
       genPresetLbl:'Durasi & langkah',genPresetShort:'Singkat',genPresetStandard:'Standar',
       genRatioLbl:'Rasio aspek',genRatioWide:'16:9 · Lanskap',genRatioTall:'9:16 · Potret',genRatioSquare:'1:1 · Persegi',
       genResolutionLbl:'Resolusi',genResolution480:'480p',genResolution720:'720p',
        genCropHint:'Jika rasio berbeda, gambar sumber dipangkas dari tengah.',
        genPresetInfo:'{width}×{height} · {frames} frame · {steps} langkah',
       genHint:'Job berat memakai banyak RAM/GPU dan menjeda Qwen4 sementara.',
      genModelChecking:'Memeriksa tiga berkas model Wan 2.2…',genModelReady:'Model Wan 2.2 siap digunakan.',
      genModelMissing:'Berkas model belum lengkap: {files}. Periksa layar Sistem.',genModelCheckFailed:'Status model tidak dapat diperiksa.',
       genPresetTextHint:'Mode teks memakai Standar; Singkat perlu gambar.',
     genNeedPrompt:'Tulis prompt untuk membuat video.',genNeedSource:'Pilih gambar awal untuk mode gambar ke video.',
     genImageTooBig:'Gambar awal terlalu besar (maksimal 15 MB).',
     genImageType:'Gunakan gambar PNG, JPEG, atau WebP.',
  });
  Object.assign(I18N.en,{
    vPlay:'Play',vDeleteResult:'Delete result',
    secTranscribe:'1 · Generate subtitles',secSubtitleStyle:'2 · Style & burn subtitles',trLang:'Language',trBeam:'Beam size',
    trLangPh:'auto = auto-detect',
    trHint:'Turn the recording’s speech into an .srt file with local faster-whisper. When it finishes, choose “Use transcript result”, then burn the subtitles into the video.',
    trRun:'Transcribe video',trUseSrt:'Use transcript result',subBurnRun:'Burn subtitles into video',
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
     highlightPlanRun:'Find highlights for the timeline',highlightPlanHint:'Check several videos in Media or select one clip. Suggestions use scene changes, motion, and audio energy; review them before adding.',
     highlightAppend:'Add selection to timeline',highlightAdded:'Added {n} cuts',highlightAlreadyAdded:'The selected cuts are already on the timeline.',
     highlightAppendFull:'Add full clips to timeline',highlightNeedDuration:'The duration of “{name}” is unavailable. Open the clip in the preview and try again.',
     highlightDraftLimit:'The timeline supports up to 100 cuts, 20 video sources, and 2 hours.',
     directVideoTools:'Render highlights directly',subtitleOnResult:'Auto subtitles for this result',
       chipCompile:'Create highlight video',hintCompile:'Import local recording files into Media, then pick 1–20 videos. The system scores scene changes, motion, and audio level, then assembles the best segments to the target duration.',
     compileModeAria:'Compile mode',compileModeAuto:'Automatic highlights',compileModeSequence:'Set clip order',compileAdvanced:'Advanced settings',
      compileSequenceHint:'Arrange videos in the Sequence track. Add full clips to the timeline to join them in that order.',
     compileSequenceEmpty:'Add clips with Add clip in the Timeline Sequence track first.',
      compileSequenceReady:'{n} clips · {t} source duration',tlSeqConfigure:'Set up highlights',
    multiPickCompile:'Pick videos (1–20)',needOneVideo:'Pick at least one video in the Media panel first.',compileTarget:'Highlight target duration (sec)',trNone:'No transition',
    compileThr:'Scene-change threshold (0–1)',compileSeg:'Max segment length (sec)',compileShare:'Max share per video (0–1)',
     sumCompile:'Highlight video {t}s',
     sumHighlightPlan:'Highlight draft · {t}s target',
    vPlusText:'+ Text',vPlusAudio:'+ Audio',vActions:'Quick actions',hintConcat:'Pick at least 2 videos to merge (same format/codec).',
    tlTitle:'Timeline',tlVideo:'Video',tlText:'Text',tlAudio:'Audio',
    tlPickFirst:'Pick a video first to see the timeline.',tlNoSelection:'Select a clip in Media to show the timeline tracks.',tlNoText:'No text layer yet.',tlNoAudio:'No audio layer yet.',
    tlNote:'Text/audio tracks follow the latest job that used that op.',
      tlSeqTrack:'Sequence',tlSeqAdd:'+ Add clip',tlSeqEmpty:'Sequence is empty. Select a clip in Media, then press “Add clip”.',tlSeqMoveLeft:'Move earlier',tlSeqMoveRight:'Move later',tlSeqRemove:'Remove from sequence',tlSeqTotal:'Total {t}',
     tlDraftTrack:'Manual cuts',tlDraftEmpty:'No cuts yet. Mark In/Out on the video, then add the segment to the timeline.',
     tlPreviewPlay:'Play timeline',tlPreviewClose:'Close timeline preview',tlPreviewTitle:'Timeline preview',
     tlPreviewPosition:'Timeline position',tlPreviewClip:'Cut {n}/{total} · {name}',
     tlPreviewLoading:'Loading cut…',tlPreviewError:'Could not preview “{name}”. Check the source file or seek to another cut.',
     tlDraftAdd:'Add to timeline',tlMarkIn:'Mark In',tlMarkOut:'Mark Out',
     tlDraftHint:'Mark In/Out and add a segment without rendering. “Cut” creates a separate output file.',
     tlDraftRange:'{start} – {end} · {duration}',tlDraftTotal:'{n} cuts · {duration}',
     tlDraftExport:'Export EDL JSON',tlDraftClear:'Clear draft',
     tlDraftRender:'Render MP4',tlDraftRenderHint:'Creates a new MP4 in draft order with transitions; resolution follows the first cut and source files remain unchanged.',
     tlTransLabel:'Incoming transition',tlTransHint:'Transitions are applied in Render MP4; the timeline preview approximates their shape.',
     tlTransNone:'Hard cut',tlTransShort:'Transition 0.3s',tlTransMedium:'Transition 0.5s',tlTransLong:'Transition 0.8s',
     tlTransStyleLabel:'Transition style',tlTransStyleHint:'The preview only approximates the transition shape; the final result is produced in Render MP4.',
     tlTransStyleFade:'Dissolve',tlTransStyleFadeblack:'Fade to black',tlTransStyleFadewhite:'Fade to white',
     tlTransStyleWipeleft:'Wipe',tlTransStyleSlideleft:'Slide',tlTransStyleCirclecrop:'Circle',
     tlTransEstimate:'Estimated export {duration} · {n} transitions',
     tlDraftBadRange:'Invalid range. Make sure In is before Out and both points are within the video duration.',
     tlDraftSelection:'Selected cut',tlUpdateCut:'Update cut',tlSplitAtPlayhead:'Split at playhead',
     tlClearSelection:'Clear selection',tlSplitHint:'Select a cut on the timeline. Adjust In/Out and update it, or split at the playhead.',
     tlUndo:'Undo',tlRedo:'Redo',tlEditHistory:'Timeline edit history',
     tlSplitPreviewHint:'Move the playhead inside a cut, then split there.',
     tlDraftMoveEarlier:'Move cut earlier',tlDraftMoveLater:'Move cut later',tlDraftRemove:'Remove cut',
     tlTextTrack:'Text track',tlTextAdd:'+ Text',tlTextEmpty:'No text yet. Press "+ Text" to add text at the playhead.',
     tlTextEdit:'Overlay text',tlTextPh:'Overlay text…',tlTextStart:'Start (s)',tlTextEnd:'End (s)',
     tlTextApply:'Apply',tlTextRemove:'Remove text',tlTextDefault:'Text',
     tlTextHint:'Text appears as an overlay during timeline preview and is burned into the MP4 when rendering.',
     tlTextBadRange:'Invalid text range. Start must be >= 0 and end after start, within the timeline duration.',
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
     srtEditorTitle:'Edit SRT subtitles',srtEditorHint:'Edit the text or timestamps. Changes are saved as a local SRT file.',
     srtCueCount:'Cue {n} of {total}',srtCuePrev:'Previous cue',srtCueNext:'Next cue',
     srtCueStart:'Start',srtCueEnd:'End',srtCueText:'Subtitle text',srtCueApply:'Apply cue edit',
     srtCueSeek:'Jump to cue',srtCueInvalid:'Enter text and HH:MM:SS,mmm timestamps. End must be after start.',
     srtCueReset:'Discard cue edit',srtCuePending:'Apply or discard the cue edit before continuing.',
     srtRawEditor:'Edit raw SRT',subPreviewToggle:'Show subtitles in preview',
     srtSave:'Save SRT edits',srtDirty:'There are unsaved subtitle edits.',srtInvalid:'Invalid SRT format or no timestamps found.',
     srtLoadFail:'The SRT file could not be opened or has an invalid format.',srtSaved:'SRT edits saved',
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
     delProjTitle:'Delete this project?',delProjBody:'The “{name}” project folder and its media will be permanently deleted. Rendered results return to the General project.',delProjOk:'Project deleted',
     vidCloseProject:'Close project',vidCloseClip:'Close clip',vidDeleteProject:'Delete project',vidDeleteMedia:'Delete media',
     vidDeleteMediaBody:'“{name}” will be permanently deleted from local storage. It will also be removed from the sequence and draft cuts.',vidMediaDeleted:'Media deleted',
     videoModeHeading:'Choose a video workflow',videoModeEdit:'Edit video',videoModeGenerate:'Generate video',
     subVideoGenerate:'Create video with the local Wan 2.2 AI model.',
     vidPreview:'Preview',vidSource:'Source',vidResult:'Result',vidEmptyStage:'Upload a video or pick a clip in the Media panel to start.',
     videoGenEmptyStage:'The generated video preview will appear here when the job completes.',
    vPauseLbl:'Pause',vidSeekAria:'Playback position',vidBack5:'Back 5 seconds',vidFwd5:'Forward 5 seconds',vidFullscreen:'Fullscreen',
    vidSeekHint:'Click to jump to that position',
      vidInspector:'Tools',toolKlip:'Clip',toolMomen:'Highlights',toolTransisi:'Transition',toolWarna:'Color',toolTeks:'Text & subtitles',toolAudio:'Audio',
      secInfo:'Info & analysis',secCut:'Cut',secFrames:'Save frames',secCompile:'Create automatic highlights',
     secScenes:'Scene → EDL draft',secConcat:'Merge videos',usePlayhead:'Use playhead',
     vidPickClip:'Pick a clip in the Media panel to use these tools.',vidNoSelectionTitle:'Pick a clip to start',vidOpenMedia:'Open Media',
     clipMore:'Speed, ratio & frames',sceneAdvanced:'Scene detection & merge',
    transitionHint:'Tick at least 2 videos in the Media panel, then set the transition here.',
     vidTrackResults:'Results',vidBadgeResult:'result',vidBadgeUpload:'upload',
      genTitle:'Wan 2.2',genTextMode:'Text → video',genImageMode:'Image → video',genRun:'Generate video',
      genPromptPh:'Describe the video to create…',genImagePick:'Choose starting image',genImageClear:'Clear image',
      genImageNone:'No image selected',
       genPresetLbl:'Duration & steps',genPresetShort:'Short',genPresetStandard:'Standard',
       genRatioLbl:'Aspect ratio',genRatioWide:'16:9 · Landscape',genRatioTall:'9:16 · Portrait',genRatioSquare:'1:1 · Square',
       genResolutionLbl:'Resolution',genResolution480:'480p',genResolution720:'720p',
        genCropHint:'If ratios differ, the source image is center-cropped.',
        genPresetInfo:'{width}×{height} · {frames} frames · {steps} steps',
       genHint:'Heavy jobs use substantial RAM/GPU and pause Qwen4 temporarily.',
      genModelChecking:'Checking the three Wan 2.2 model files…',genModelReady:'Wan 2.2 is ready to use.',
      genModelMissing:'Model files are missing: {files}. Check the System screen.',genModelCheckFailed:'Could not check model status.',
        genPresetTextHint:'Text uses Standard; Short needs an image.',
     genNeedPrompt:'Write a prompt to generate a video.',genNeedSource:'Choose a starting image for image-to-video.',
     genImageTooBig:'Starting image is too large (maximum 15 MB).',
     genImageType:'Use a PNG, JPEG, or WebP image.',
  });
  return {
    /* ===== state ===== */
      videoMode:'edit',videoEditTool:'momen',vidTool:'momen', vidPanel:'media', playerView:'source', playerPlaying:false, playerTime:0, playerDur:0,
      videoGenMode:'text',videoGenPreset:'standard',videoGenRatio:'16:9',videoGenResolution:'480p',videoGenPrompt:'',videoGenImageData:'',videoGenImageName:'',
     videoGenModelState:'checking',videoGenMissingFiles:[],
     sceneEdlJobId:'',sceneEdlResult:null,sceneEdlEntries:[],
    compileMode:'auto',
    videoDur:{}, videoDragOver:false,
     videoMulti:[], vidLibKind:'project', vidSearch:'', vidSequence:[],
      manualEdlEntries:[],manualEdlNextId:1,manualEdlSelectedId:0,manualEdlDragIdx:-1,manualEdlDragOver:-1,
      manualEdlPast:[],manualEdlFuture:[],
      textTracks:[],textTrackNextId:1,textTrackSelectedId:0,textTrackDraft:{text:'',start:0,end:0},
      draftPreview:{index:-1,time:0,offset:0,pending:null,playing:false,error:false,revision:0,frame:null,ghostIndex:-1,ghostPending:null,ghostProgress:0},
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
     opSub:{text:'',srtPath:'',srtName:'',srtSource:'',srtText:'',srtDirty:false,fontsize:28,position:'bottom'},
      srtEditorError:'',
      srtCueIndex:0,srtCueDirty:false,subtitlePreview:true,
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
    get vidShowingResult(){ return (this.videoMode==='generate'||this.playerView==='result')&&!!this.curVideoResultUrl; },
    get vidPlayerSrc(){
      if(this.videoMode==='generate')return this.curVideoResultUrl;
      return this.vidShowingResult?this.curVideoResultUrl:this.sourceUrl();
    },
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
     get manualEdlDuration(){
       return this.manualEdlEntries.reduce((sum,entry)=>sum+Math.max(0,(Number(entry.source_end)||0)-(Number(entry.source_start)||0)),0);
     },
     get manualEdlFramePlan(){
       // mirror of video_tools._manual_timeline_plan (30 fps, round to frames, half-length overlap cap)
       const frames=this.manualEdlEntries.map(entry=>{
         const duration=Math.max(0,Math.round((Number(entry.source_end)-Number(entry.source_start))*1000)/1000);
         return Math.max(1,Math.round(duration*30));
       });
       const overlaps=[0];
       for(let i=1;i<this.manualEdlEntries.length;i++){
         const requested=Number(this.manualEdlEntries[i].transition_in_frames)||0;
         overlaps.push(requested?Math.min(requested,Math.floor(Math.min(frames[i-1],frames[i])/2)):0);
       }
       return {frames,overlaps};
     },
     get manualEdlTransitionCount(){
       return this.manualEdlFramePlan.overlaps.reduce((count,value)=>count+(value>0?1:0),0);
     },
     get manualEdlExportDuration(){
       const {frames,overlaps}=this.manualEdlFramePlan;
       const total=frames.reduce((sum,value)=>sum+value,0)-overlaps.reduce((sum,value)=>sum+value,0);
       return Math.max(0,total/30);
     },
      get manualEdlSelectedEntry(){
        return this.manualEdlEntries.find(entry=>entry.id===this.manualEdlSelectedId)||null;
      },
      get selectedTextTrack(){
        return this.textTracks.find(track=>track.id===this.textTrackSelectedId)||null;
      },
      get draftPreviewActive(){ return this.draftPreview.index>=0; },
      get draftPreviewEntry(){ return this.manualEdlEntries[this.draftPreview.index]; },
      get manualEdlSplitTime(){
        const preview=this.draftPreview;
        const entry=this.draftPreviewActive?this.draftPreviewEntry:this.manualEdlSelectedEntry;
        if(!entry)return null;
        if(this.draftPreviewActive?(preview.error||preview.pending!==null):(this.vidShowingResult||this.selectedVideo!==entry.source))return null;
        const time=this.draftPreviewActive?entry.source_start+(preview.time-preview.offset):this.playerTime;
        const at=Math.round(time*1000)/1000;
        return at>entry.source_start&&at<entry.source_end?at:null;
      },
      get vidPreviewPlaying(){ return this.draftPreviewActive?this.draftPreview.playing:this.playerPlaying; },
      get vidPreviewTime(){ return this.draftPreviewActive?this.draftPreview.time:this.playerTime; },
      get vidPreviewDuration(){ return this.draftPreviewActive?this.manualEdlExportDuration:this.playerDur; },
     get curVideoResultUrl(){
       const path=this.videoResultPath(this.currentJob);
       if(!path||(this.videoMode==='generate'&&this.currentJob.meta?.generation!=='wan'))return '';
       return this.videoPathUrl(path);
     },
     videoResultPath(job){
       const path=job?.meta?.out;
       return job?.type==='video'&&job.status==='completed'&&/\.(mp4|webm|mov|mkv|avi)$/i.test(path||'')?path:'';
     },
     editResultSubtitles(){
       const path=this.videoResultPath(this.currentJob);
       if(!path)return;
       this.selectVideo(path);
       this.setVidTool('teks');
     },
    get vidJobActive(){ const j=this.currentJob; return !!(j&&j.type==='video'&&(this.videoMode!=='generate'||j.meta?.generation==='wan')&&['queued','running'].includes(j.status)); },
    get deletableJob(){
      const ok=j=>!!(j&&j.type==='video'&&j.status==='completed'&&((j.meta&&j.meta.out)||j.output_path));
      if(ok(this.currentJob))return this.currentJob;
      return this.jobsOfType('video').find(ok)||null;
    },
    get exportUrl(){
      if(this.videoMode==='generate')return this.curVideoResultUrl;
       const j=this.jobsOfType('video').find(x=>this.videoResultPath(x));
      const u=j?this.videoPathUrl(j.meta.out):'';
      return u||this.curVideoResultUrl;
    },
     get timelineResults(){ return this.jobsOfType('video').filter(j=>this.videoResultPath(j)).slice(0,12); },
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
     get srtCues(){ return this.parseSrt(this.opSub.srtText).cues; },
     get selectedSrtCue(){ return this.srtCues[Math.min(this.srtCueIndex,this.srtCues.length-1)]; },
     get subtitlePreviewText(){
       if(!this.subtitlePreview||this.videoMode!=='edit'||this.vidTool!=='teks'
           ||!this.selectedVideo||this.vidShowingResult||this.draftPreviewActive)return '';
       if(this.transcriptSourceMismatch||!this.opSub.srtPath)return this.opSub.text.trim();
       return this.srtCues.filter(cue=>cue.start<=this.playerTime&&this.playerTime<cue.end)
         .map(cue=>cue.text.replace(/<\/?(?:i|b|u|font)(?: [^<>]*)?>/gi,'')).join('\n');
     },
     get activeTextOverlay(){
       if(!this.draftPreviewActive)return '';
       const time=this.draftPreview.time;
       const hit=this.textTracks.find(item=>item.start<=time&&time<item.end);
       return hit?hit.text:'';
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
      if(!this._vidProjLoaded){
        this._vidProjLoaded=true;
        try{const s=localStorage.getItem('cs-vid-project'); if(s!==null)this.vidProject=s;}catch{}
        await this.loadVidProjects();
        this.loadManualEdl();
      }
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
      const previous=this.vidProject;
      try{ const d=await (await fetch('/api/projects')).json(); this.vidProjects=(d&&d.projects)||[]; }catch(e){ this.vidProjects=this.vidProjects||[]; }
      if(this.vidProject && !this.vidProjects.some(p=>p.id===this.vidProject)) this.vidProject='';
      if(previous!==this.vidProject)this.loadManualEdl();
    },
     setVidProject(id){ this.vidProject=id||''; try{localStorage.setItem('cs-vid-project',this.vidProject);}catch{} this.loadVidPreset(); this.loadManualEdl(); },
     closeVidProject(){
       this.closeVidClip();
       this.clearVideoMulti();
       this.vidSearch='';
       this.vidNewProj=false;
       this.vidRenameProj=false;
       this.setVidProject('');
     },
    manualEdlStorageKey(){ return 'cs-vid-edl:'+(this.vidProject||'umum'); },
      loadManualEdl(){
        this.closeDraftPreview();
        this.manualEdlPast=[];
        this.manualEdlFuture=[];
      let entries=[];
      try{
        const raw=localStorage.getItem(this.manualEdlStorageKey());
        const parsed=raw?JSON.parse(raw):[];
        if(Array.isArray(parsed))entries=parsed;
      }catch{}
      this.manualEdlEntries=entries.map((entry,index)=>({
        id:Number.isInteger(Number(entry?.id))&&Number(entry.id)>0?Number(entry.id):index+1,
        source:String(entry?.source||''),
        source_start:Number(entry?.source_start),
        source_end:Number(entry?.source_end),
        transition_in_frames:manualTransitionFrames.includes(Number(entry?.transition_in_frames))?Number(entry.transition_in_frames):0,
        transition_in_style:manualTransitionStyles.includes(String(entry?.transition_in_style||'').toLowerCase())?String(entry.transition_in_style).toLowerCase():'fade',
      })).filter(entry=>entry.source&&Number.isFinite(entry.source_start)&&Number.isFinite(entry.source_end)&&entry.source_start>=0&&entry.source_end>entry.source_start);
      this.manualEdlNextId=this.manualEdlEntries.reduce((max,entry)=>Math.max(max,entry.id),0)+1;
      this.manualEdlSelectedId=0;
      let tracks=[];
      try{
        const raw=localStorage.getItem(this.textTrackStorageKey());
        const parsed=raw?JSON.parse(raw):[];
        if(Array.isArray(parsed))tracks=parsed;
      }catch{}
      this.textTracks=tracks.map((track,index)=>({
        id:Number.isInteger(Number(track?.id))&&Number(track.id)>0?Number(track.id):index+1,
        text:String(track?.text||''),
        start:Number(track?.start),
        end:Number(track?.end),
      })).filter(track=>track.text&&Number.isFinite(track.start)&&Number.isFinite(track.end)&&track.start>=0&&track.end>track.start);
      this.textTrackNextId=this.textTracks.reduce((max,track)=>Math.max(max,track.id),0)+1;
      this.textTrackSelectedId=0;
      this.syncTextTrackDraft();
    },
      saveManualEdl(){
       try{
         localStorage.setItem(this.manualEdlStorageKey(),JSON.stringify(this.manualEdlEntries.map(({id,source,source_start,source_end,transition_in_frames,transition_in_style})=>{
           const saved={id,source,source_start,source_end};
           if(transition_in_frames)saved.transition_in_frames=transition_in_frames;
           if(transition_in_frames&&transition_in_style&&transition_in_style!=='fade')saved.transition_in_style=transition_in_style;
           return saved;
         })));
       }catch{}
     },
      applyManualEdl(entries,selectedId,previewTime=null){
        if(previewTime===null||!entries.length)this.closeDraftPreview();
        this.manualEdlEntries=entries;
        this.manualEdlSelectedId=selectedId;
        this.manualEdlDragEnd();
        this.saveManualEdl();
        if(previewTime!==null&&entries.length)this.seekDraftPreview(previewTime,false);
      },
      commitManualEdl(entries,selectedId=this.manualEdlSelectedId,previewTime=null){
        this.manualEdlPast=[...this.manualEdlPast.slice(-49),this.manualEdlEntries];
        this.manualEdlFuture=[];
        this.applyManualEdl(entries,selectedId,previewTime);
      },
      restoreManualEdl(redo=false){
        const from=redo?this.manualEdlFuture:this.manualEdlPast;
        const to=redo?this.manualEdlPast:this.manualEdlFuture;
        if(!from.length)return;
        to.push(this.manualEdlEntries);
        this.applyManualEdl(from.pop(),0,this.draftPreviewActive?this.draftPreview.time:null);
      },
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
       if(!this.vidProject||this.vidProject==='umum')return;
       const name=this.vidProjects.find(project=>project.id===this.vidProject)?.name||this.vidProject;
       this.pendingConfirm={kind:'deleteProject',id:this.vidProject,titleKey:'delProjTitle',bodyKey:'delProjBody',bodyParams:{name}};
    },
    async doDeleteVidProject(id){
      if(!id)return;
      try{
        const d=await this.post('/api/projects',{action:'delete',id});
        if(d&&d.ok){
          this.vidProjects=(this.vidProjects||[]).filter(x=>x.id!==id);
           this.removeVidMediaReferences(path=>path.startsWith('projects/'+id+'/'));
           try{ localStorage.removeItem('cs-vid-edl:'+id); }catch{}
           try{ localStorage.removeItem('cs-vid-text:'+id); }catch{}
           if(this.vidProject===id)this.closeVidProject();
          this.notify('🗑️',this.tr('delProjOk'),id);
          await this.loadVidProjects(); await this.loadVideos();
        }else if(d&&d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){ this.notify('⚠️',this.tr('notifyFailed'),e.message); }
    },

    /* ===== media bin / tabs ===== */
    openVidPanel(p){ this.vidPanel=p; if(p==='results')this.loadHistory(); },
     setVideoMode(mode){
       if(!['edit','generate'].includes(mode))return;
       if(mode==='generate'&&this.vidTool!=='generate')this.videoEditTool=this.vidTool;
       this.videoMode=mode;
       if(mode==='generate')this.vidTool='generate';
       else this.vidTool=this.videoEditTool||'klip';
     },
     setVidTool(t){
       this.vidTool=t;
       this.videoMode=t==='generate'?'generate':'edit';
       if(t!=='generate')this.videoEditTool=t;
     },
    setVideoToolForAction(a){
        const m={analyze:'klip',clip:'klip',extract:'klip',speed:'klip',ratio:'klip',render_edl:'klip',scenes:'momen',plan_highlights:'momen',concat:'momen',compile:'momen',generate:'generate',
                 transition:'transisi',color:'warna',subtitle:'teks',transcribe:'teks',watermark:'teks',volume:'audio',audio:'audio'};
       const t=m[a]; if(t){
         this.vidTool=t;
         this.videoMode=t==='generate'?'generate':'edit';
         if(t!=='generate')this.videoEditTool=t;
       }
     },
     sceneEdlTime(value){
       const n=Math.max(0,Number(value)||0);
       return this.fmtClock(n)+'.'+Math.floor(n*10)%10;
     },
     syncSceneEdl(){
       const job=this.currentJob, action=String(job?.meta?.action||'');
        const plan=job?.meta?.op==='plan_highlights';
        if(!job||job.type!=='video'||job.status!=='completed'||(!plan&&!action.startsWith('scenes'))||job.job_id===this.sceneEdlJobId)return;
       let data=job.result;
       if(typeof data==='string'){ try{data=JSON.parse(data);}catch{return;} }
       if(!data||!Array.isArray(data.entries))return;
       this.sceneEdlJobId=job.job_id;
       this.sceneEdlResult=data;
        this.sceneEdlEntries=data.entries.map(entry=>({
          ...entry,
          source:plan?job.meta.inputs?.[entry.source_index]:job.meta.video||data.source,
          source_start:Number(entry.source_start),
          source_end:Number(entry.source_end),
          selected:true,
        })).filter(entry=>entry.source&&Number.isFinite(entry.source_start)&&Number.isFinite(entry.source_end)
          &&entry.source_start>=0&&entry.source_end>entry.source_start);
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
        this.closeDraftPreview();
        const source=entry.source;
        const changed=source!==this.selectedVideo||this.vidShowingResult;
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
        const selected=this.sceneEdlEntries.filter(e=>e.selected);
        const sources=[...new Set(selected.map(entry=>entry.source))];
        const source=sources.length===1?sources[0]:undefined;
        const entries=selected.map((entry,index)=>{
          const start=Number(entry.source_start)||0, end=Number(entry.source_end)||start;
          return {index:index+1,order:index+1,source_index:sources.indexOf(entry.source),source:entry.source,
           source_start:start,source_end:end,duration:Number(Math.max(0,end-start).toFixed(3)),
           score:Number(entry.score)||0,reason:String(entry.reason||'')};
       });
       const target=Number(this.sceneEdlResult?.target_duration)||0;
       const tolerance=Number(this.sceneEdlResult?.tolerance)||0.5;
        const edl={...this.sceneEdlResult,schema_version:1,source,sources,
         entries,total_duration:Number(this.sceneEdlSelectedDuration.toFixed(3)),
         within_tolerance:target>0&&Math.abs(this.sceneEdlSelectedDuration-target)<=tolerance};
       const blob=new Blob([JSON.stringify(edl,null,2)+'\n'],{type:'application/json'});
       const url=URL.createObjectURL(blob), link=document.createElement('a');
        const stem=(source?this.baseName(source):'scene-reel').replace(/\.[^.]+$/,'').replace(/[<>:"/\\|?*]+/g,'_');
       link.href=url; link.download=stem+'.edl.json'; link.click();
        window.setTimeout(()=>URL.revokeObjectURL(url),0);
      },
      appendSceneEdl(){
        if(!this.sceneEdlAvailable||!this.sceneEdlSelectedCount)return;
        this.appendTimelineCuts(this.sceneEdlEntries.filter(entry=>entry.selected));
      },
      appendSequenceToTimeline(){
        const entries=[];
        for(const source of this.vidSequence){
          const duration=this.videoDuration(source)||(source===this.selectedVideo&&!this.vidShowingResult?this.playerDur:0);
          const end=Math.floor(duration*1000)/1000;
          if(!Number.isFinite(end)||end<=0){
            this.notify('ℹ️',this.tr('notifyInfo'),this.tr('highlightNeedDuration',{name:this.baseName(source)}));return;
          }
          entries.push({source,source_start:0,source_end:end});
        }
        if(entries.length)this.appendTimelineCuts(entries);
      },
      appendTimelineCuts(cuts){
        const key=entry=>JSON.stringify([entry.source,entry.source_start,entry.source_end]);
        const seen=new Set(this.manualEdlEntries.map(key));
        const entries=[];
        for(const {source,source_start,source_end} of cuts){
          const entry={source,source_start,source_end};
          const id=key(entry);
          if(seen.has(id))continue;
          seen.add(id);
          entries.push(entry);
        }
        if(!entries.length){this.notify('ℹ️',this.tr('notifyInfo'),this.tr('highlightAlreadyAdded'));return;}
        const combined=[...this.manualEdlEntries,...entries];
        const duration=combined.reduce((sum,entry)=>sum+entry.source_end-entry.source_start,0);
        if(combined.length>100||new Set(combined.map(entry=>entry.source)).size>20||duration>7200){
          this.notify('ℹ️',this.tr('notifyInfo'),this.tr('highlightDraftLimit'));return;
        }
         this.commitManualEdl([...this.manualEdlEntries,...entries.map(entry=>({...entry,id:this.manualEdlNextId++}))]);
        this.notify('✅',this.tr('highlightAdded',{n:entries.length}),'');
      },
      setVideoGenerationMode(mode){
        this.videoGenMode=mode;
        if(mode==='text')this.videoGenPreset='standard';
        this.setVidTool('generate');
      },
      videoGenPresetConfig(preset=this.videoGenPreset,ratio=this.videoGenRatio,resolution=this.videoGenResolution){
        const byRatio=wanResolutionSpecs[ratio]||wanResolutionSpecs['16:9'];
        const size=byRatio[resolution]||byRatio['480p'];
        return {...size,...(wanPresetSpecs[preset]||wanPresetSpecs.standard)};
      },
      videoGenPresetSummary(preset=this.videoGenPreset){
        return this.tr('genPresetInfo',this.videoGenPresetConfig(preset));
      },
    videoGenModelStatusText(){
      if(this.videoGenModelState==='ready')return this.tr('genModelReady');
      if(this.videoGenModelState==='missing')return this.tr('genModelMissing',{files:this.videoGenMissingFiles.join(', ')});
      if(this.videoGenModelState==='error')return this.tr('genModelCheckFailed');
      return this.tr('genModelChecking');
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
      const preset=this.videoGenMode==='image'&&this.videoGenPreset==='short'?'short':'standard';
      const params={model:'wan',prompt:this.videoGenPrompt,ratio:this.videoGenRatio,resolution:this.videoGenResolution,preset,...this.videoGenPresetConfig(preset)};
      if(this.videoGenMode==='image'){
        params.image_data=this.videoGenImageData;
        params.image_name=this.videoGenImageName;
      }
      this.isProcessing=true;
       this.setVideoMode('generate');
      try{
        const d=await this.post('/api/generate',params);
        if(d.job_id){this.trackJob(d.job_id);this.vidPanel='results';await this.loadHistory();}
        else if(d.error)this.notify('⚠️',this.tr('notifyFailed'),d.error);
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
      finally{this.isProcessing=false;}
    },
      selectVideo(path){
       this.closeDraftPreview();
      if(path!==this.selectedVideo)this.manualEdlSelectedId=0;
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
     playDraftPreview(){
       if(this.videoMode!=='edit'||!this.manualEdlEntries.length)return;
       this.$refs.stagePlayer?.pause();
       this.seekDraftPreview(0,true);
     },
     draftTimelinePlan(){
       // Export timeline in seconds: clips overlap by their transition frames.
       const {frames,overlaps}=this.manualEdlFramePlan;
       const starts=[],ends=[];
       for(let i=0;i<frames.length;i++){
         const start=i===0?0:ends[i-1]-overlaps[i]/30;
         starts.push(start);
         ends.push(start+frames[i]/30);
       }
       return {starts,ends};
     },
     seekDraftPreview(time,play=this.draftPreview.playing){
       const el=this.$refs.draftPlayer, entries=this.manualEdlEntries;
       if(!el||!entries.length)return;
       const preview=this.draftPreview;
       const {starts,ends}=this.draftTimelinePlan();
       const total=this.manualEdlExportDuration;
       const target=Math.max(0,Math.min(total,Number(time)||0));
       let index=0;
       for(let i=0;i<starts.length;i++){ if(starts[i]<=target+1e-6)index=i; else break; }
       // Inside an overlap window the outgoing clip stays on the main player.
       let mainIndex=index, ghostIndex=-1, ghostProgress=0;
       if(index>0&&target<ends[index-1]-1e-6){
         mainIndex=index-1; ghostIndex=index;
         const span=ends[index-1]-starts[index];
         ghostProgress=span>0?Math.min(1,Math.max(0,(target-starts[index])/span)):1;
       }
       this.cancelDraftPreviewFrame();
       Object.assign(preview,{index:mainIndex,time:target,offset:starts[mainIndex],
         pending:entries[mainIndex].source_start+(target-starts[mainIndex]),
         ghostIndex,ghostPending:ghostIndex>=0?entries[ghostIndex].source_start+(target-starts[ghostIndex]):null,
         ghostProgress,playing:play&&target<total-1e-6,error:false,revision:preview.revision+1});
       this.applyDraftGhost();
       const src=this.videoPathUrl(entries[mainIndex].source);
       if(el.getAttribute('src')!==src||el.error){
         el.pause();
         el.src=src;
       }else if(el.readyState>=1){
         this.onDraftPreviewMeta(el);
       }
     },
     onDraftPreviewMeta(el){
       const preview=this.draftPreview, entry=this.manualEdlEntries[preview.index];
       if(!entry||preview.pending===null||el.currentSrc!==el.src)return;
       if(Number.isFinite(el.duration)&&entry.source_start>=el.duration){
         this.failDraftPreview();
         return;
       }
       el.currentTime=Math.min(preview.pending,Number.isFinite(el.duration)?el.duration:preview.pending);
       preview.pending=null;
       if(preview.playing)this.resumeDraftPreview(el);
       else el.pause();
     },
     onDraftGhostMeta(el){
       const preview=this.draftPreview;
       if(preview.ghostIndex<0||preview.ghostPending===null)return;
       try{el.currentTime=preview.ghostPending;}catch{}
       preview.ghostPending=null;
       if(preview.playing)el.play().catch(()=>{});
     },
     applyDraftGhost(){
       const ghost=this.$refs.draftGhost, overlay=this.$refs.draftGhostFade;
       const preview=this.draftPreview;
       if(!ghost)return;
       const index=preview.ghostIndex;
       if(index<0){
         ghost.style.opacity='0';
         ghost.style.clipPath='';
         ghost.style.transform='';
         if(overlay)overlay.style.opacity='0';
         return;
       }
       const entry=this.manualEdlEntries[index];
       if(!entry)return;
       const src=this.videoPathUrl(entry.source);
       if(ghost.getAttribute('src')!==src){ghost.pause();ghost.src=src;}
       const progress=Math.min(1,Math.max(0,Number(preview.ghostProgress)||0));
       const style=String(entry.transition_in_style||'fade');
       let opacity='1', clipPath='', transform='';
       if(style==='fade'){
         opacity=String(progress);
       }else if(style==='fadeblack'||style==='fadewhite'){
         opacity=String(Math.max(0,(progress-0.5)*2));
         if(overlay){
           overlay.style.background=style==='fadeblack'?'#000':'#fff';
           overlay.style.opacity=String(progress<0.5?progress*2:(1-progress)*2);
         }
       }else if(style==='wipeleft'){
         clipPath='inset(0 '+((1-progress)*100).toFixed(2)+'% 0 0)';
       }else if(style==='slideleft'){
         transform='translateX('+((1-progress)*100).toFixed(2)+'%)';
       }else if(style==='circlecrop'){
         clipPath='circle('+(progress*71).toFixed(2)+'% at 50% 50%)';
       }
       ghost.style.opacity=opacity;
       ghost.style.clipPath=clipPath;
       ghost.style.transform=transform;
       if(overlay&&style!=='fadeblack'&&style!=='fadewhite')overlay.style.opacity='0';
     },
     resumeDraftPreview(el){
       const revision=this.draftPreview.revision;
       el.play().then(()=>{
         if(this.draftPreview.revision===revision)this.watchDraftPreviewFrame(el);
       }).catch(()=>{
         if(this.draftPreview.revision===revision&&this.draftPreview.playing)this.failDraftPreview();
       });
       const ghost=this.$refs.draftGhost;
       if(ghost&&this.draftPreview.ghostIndex>=0&&ghost.readyState>=1){
         try{ghost.currentTime=this.draftPreview.ghostPending;}catch{}
         ghost.play().catch(()=>{});
       }
     },
     watchDraftPreviewFrame(el){
       const preview=this.draftPreview;
       if(!preview.playing||el.paused||preview.frame!==null||!el.requestVideoFrameCallback)return;
       const revision=preview.revision;
       preview.frame=el.requestVideoFrameCallback((_,frame)=>{
         preview.frame=null;
         if(revision!==preview.revision)return;
         this.updateDraftPreviewTime(frame.mediaTime);
         if(this.draftPreview.playing&&this.draftPreview.ghostIndex>=0)this.syncDraftGhostFrame();
         if(revision===this.draftPreview.revision)this.watchDraftPreviewFrame(el);
       });
     },
     syncDraftGhostFrame(){
       const ghost=this.$refs.draftGhost, preview=this.draftPreview;
       if(!ghost||preview.ghostIndex<0)return;
       const {starts,ends}=this.draftTimelinePlan();
       const span=ends[preview.ghostIndex-1]-starts[preview.ghostIndex];
       preview.ghostProgress=span>0?Math.min(1,Math.max(0,(preview.time-starts[preview.ghostIndex])/span)):1;
       this.applyDraftGhost();
       const entry=this.manualEdlEntries[preview.ghostIndex];
       if(!entry)return;
       const want=entry.source_start+(preview.time-starts[preview.ghostIndex]);
       if(Math.abs((Number(ghost.currentTime)||0)-want)>0.2){
         try{ghost.currentTime=want;}catch{}
       }
     },
     cancelDraftPreviewFrame(){
       const preview=this.draftPreview;
       if(preview.frame===null)return;
       this.$refs.draftPlayer?.cancelVideoFrameCallback(preview.frame);
       preview.frame=null;
     },
     updateDraftPreviewTime(time,ended=false){
       const preview=this.draftPreview, entry=this.draftPreviewEntry;
       if(!entry||preview.pending!==null||preview.error)return;
       const end=this.draftTimelinePlan().ends[preview.index];
       if(preview.playing&&(ended||time>=entry.source_end)){
         if(preview.index+1<this.manualEdlEntries.length){
           this.seekDraftPreview(end,true);
         }else{
           this.seekDraftPreview(this.manualEdlExportDuration,false);
         }
       }else{
         preview.time=Math.min(end,preview.offset+Math.max(0,time-entry.source_start));
         if(preview.ghostIndex>=0)this.syncDraftGhostFrame();
       }
     },
     toggleDraftPreview(){
       const preview=this.draftPreview;
       if(preview.playing){
         preview.playing=false;
         this.cancelDraftPreviewFrame();
         this.$refs.draftPlayer.pause();
         this.$refs.draftGhost?.pause();
       }else{
         this.seekDraftPreview(preview.time>=this.manualEdlExportDuration?0:preview.time,true);
       }
     },
     failDraftPreview(){
       if(!this.draftPreviewActive)return;
       this.cancelDraftPreviewFrame();
       Object.assign(this.draftPreview,{playing:false,pending:null,error:true});
       this.$refs.draftPlayer.pause();
       this.$refs.draftGhost?.pause();
     },
     closeDraftPreview(){
       const preview=this.draftPreview;
       if(!this.draftPreviewActive)return;
       this.cancelDraftPreviewFrame();
       Object.assign(preview,{index:-1,time:0,offset:0,pending:null,ghostIndex:-1,ghostPending:null,ghostProgress:0,playing:false,error:false,revision:preview.revision+1});
       const el=this.$refs.draftPlayer;
       el.pause();
       el.removeAttribute('src');
       el.load();
       const ghost=this.$refs.draftGhost;
       if(ghost){
         ghost.pause();
         ghost.removeAttribute('src');
         ghost.load();
         ghost.style.opacity='0';
         ghost.style.clipPath='';
         ghost.style.transform='';
       }
       const overlay=this.$refs.draftGhostFade;
       if(overlay)overlay.style.opacity='0';
     },
     togglePlay(){
       if(this.draftPreviewActive){ this.toggleDraftPreview(); return; }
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
       if(this.draftPreviewActive){ this.seekDraftPreview(e.target.value); return; }
      const el=this.$refs&&this.$refs.stagePlayer; if(!el)return;
      const max=this.playerDur||Number(el.duration)||0;
      const t=Math.max(0,Math.min(max,Number(e.target.value)||0));
      try{ el.currentTime=t; }catch(err){}
      this.playerTime=t;
    },
     stepPlayer(delta){
       if(this.draftPreviewActive){ this.seekDraftPreview(this.draftPreview.time+delta); return; }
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
     usePlayhead(){ this.clipStart=Math.max(0,Math.round((this.playerTime||0)*1000)/1000); },
     usePlayheadOut(){
       const start=Math.max(0,Number(this.clipStart)||0), end=Math.max(0,Number(this.playerTime)||0);
       if(end<=start){ this.notify('ℹ️',this.tr('needInput'),this.tr('tlDraftBadRange')); return; }
       this.clipDuration=Number((end-start).toFixed(3));
     },
     closeVidClip(){
       this.selectVideo('');
       this.playerPlaying=false;
     },
     askDeleteVideoMedia(media){
       if(media.kind!=='project')return;
       this.pendingConfirm={kind:'deleteVideoMedia',path:media.path,titleKey:'vidDeleteMedia',
         bodyKey:'vidDeleteMediaBody',bodyParams:{name:media.name||this.baseName(media.path)}};
     },
     async doDeleteVideoMedia(path){
       try{
         const d=await this.post('/api/delete-video-media',{path});
         if(!d?.ok){ this.notify('⚠️',this.tr('notifyFailed'),d?.error||''); return; }
         this.removeVidMediaReferences(source=>source===path);
         this.videos=this.videos.filter(media=>media.path!==path);
         this.notify('🗑️',this.tr('vidMediaDeleted'),this.baseName(path));
         await this.loadVidProjects();
         await this.loadVideos();
       }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
     },
     removeVidMediaReferences(matches){
       if(matches(this.selectedVideo||''))this.closeVidClip();
       this.videoMulti=this.videoMulti.filter(path=>!matches(path));
       this.vidSequence=this.vidSequence.filter(path=>!matches(path));
       for(const path of Object.keys(this.vidSeqTrans)){
         if(matches(path))delete this.vidSeqTrans[path];
       }
        if([...this.manualEdlPast,...this.manualEdlFuture].some(entries=>entries.some(entry=>matches(entry.source)))){
          this.manualEdlPast=[];
          this.manualEdlFuture=[];
        }
        const keptEntries=this.manualEdlEntries.filter(entry=>!matches(entry.source));
        if(keptEntries.length!==this.manualEdlEntries.length){
          const selectedId=keptEntries.some(entry=>entry.id===this.manualEdlSelectedId)?this.manualEdlSelectedId:0;
          this.applyManualEdl(keptEntries,selectedId);
       }
       try{
         for(const key of Object.keys(localStorage)){
           if(!key.startsWith('cs-vid-edl:')||key===this.manualEdlStorageKey())continue;
           let entries;
           try{entries=JSON.parse(localStorage.getItem(key));}catch{continue;}
           if(!Array.isArray(entries))continue;
           const kept=entries.filter(entry=>!matches(String(entry?.source||'')));
           if(kept.length!==entries.length)localStorage.setItem(key,JSON.stringify(kept));
         }
       }catch{}
     },
     addManualEdlEntry(){
       const source=String(this.selectedVideo||''), start=Number(this.clipStart), duration=Number(this.clipDuration);
       const end=start+duration, sourceDuration=this.videoDuration(source)||(this.playerView==='source'?this.playerDur:0);
       if(!source){ this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo')); return; }
       if(!Number.isFinite(start)||!Number.isFinite(duration)||start<0||duration<=0||end<=start||(sourceDuration>0&&end>sourceDuration+0.01)){
         this.notify('ℹ️',this.tr('needInput'),this.tr('tlDraftBadRange')); return;
       }
       const entry={id:this.manualEdlNextId++,source,source_start:Number(start.toFixed(3)),source_end:Number(end.toFixed(3)),transition_in_frames:0,transition_in_style:'fade'};
        this.commitManualEdl([...this.manualEdlEntries,entry],entry.id);
     },
     updateManualEdlEntry(){
       const entry=this.manualEdlSelectedEntry;
       if(!entry)return;
       const start=Number(this.clipStart), duration=Number(this.clipDuration), end=start+duration;
       const sourceDuration=this.videoDuration(entry.source)||(this.selectedVideo===entry.source&&this.playerView==='source'?this.playerDur:0);
       if(!Number.isFinite(start)||!Number.isFinite(duration)||start<0||duration<=0||end<=start||(sourceDuration>0&&end>sourceDuration+0.01)){
         this.notify('ℹ️',this.tr('needInput'),this.tr('tlDraftBadRange')); return;
       }
        const source_start=Number(start.toFixed(3)), source_end=Number(end.toFixed(3));
        if(source_start===entry.source_start&&source_end===entry.source_end)return;
        this.commitManualEdl(this.manualEdlEntries.map(item=>item.id===entry.id?{...item,source_start,source_end}:item));
     },
     splitManualEdlEntry(){
        const at=this.manualEdlSplitTime, preview=this.draftPreviewActive;
        if(at===null)return;
        if(this.manualEdlEntries.length>=100){
          this.notify('ℹ️',this.tr('notifyInfo'),this.tr('highlightDraftLimit'));return;
        }
        const index=preview?this.draftPreview.index:this.manualEdlEntries.findIndex(entry=>entry.id===this.manualEdlSelectedId);
        const entry=this.manualEdlEntries[index];
        const right={...entry,id:this.manualEdlNextId++,source_start:at,transition_in_frames:0,transition_in_style:'fade'};
        const left={...entry,source_end:at};
        const entries=[...this.manualEdlEntries]; entries.splice(index,1,left,right);
        const previewTime=preview?this.draftPreview.offset+(at-entry.source_start):null;
        if(!preview){
          this.clipStart=at;
          this.clipDuration=Number((right.source_end-at).toFixed(3));
        }
        this.commitManualEdl(entries,preview?0:right.id,previewTime);
     },
     clearManualEdlSelection(){ this.manualEdlSelectedId=0; },
     textTrackStorageKey(){ return 'cs-vid-text:'+(this.vidProject||'umum'); },
     saveTextTracks(){
       try{ localStorage.setItem(this.textTrackStorageKey(),JSON.stringify(this.textTracks.map(({id,text,start,end})=>({id,text,start,end})))); }catch{}
     },
     syncTextTrackDraft(){
       const track=this.selectedTextTrack;
       this.textTrackDraft=track?{text:track.text,start:track.start,end:track.end}:{text:'',start:0,end:0};
     },
     selectTextTrack(id){
       if(this.textTrackSelectedId===id){ this.textTrackSelectedId=0; this.syncTextTrackDraft(); return; }
       this.textTrackSelectedId=id;
       this.syncTextTrackDraft();
     },
     addTextTrack(){
       const total=this.manualEdlExportDuration;
       if(!(total>0))return;
       const playhead=this.draftPreviewActive?this.draftPreview.time:this.manualEdlSplitTime;
       let start=playhead!==null&&Number.isFinite(playhead)?playhead:0;
       // sisakan >= 0.1 dtk di ujung timeline agar blok tidak pernah berlebar nol
       start=Math.min(Math.max(0,start),Math.max(0,total-0.1));
       // durasi default 2 dtk: cukup terbaca saat pratinjau, mudah digeser setelahnya
       const track={id:this.textTrackNextId++,text:this.tr('tlTextDefault'),start:Number(start.toFixed(3)),end:Number(Math.min(start+2,total).toFixed(3))};
       this.textTracks=[...this.textTracks,track];
       this.textTrackSelectedId=track.id;
       this.syncTextTrackDraft();
       this.saveTextTracks();
     },
     updateTextTrack(){
       const track=this.selectedTextTrack;
       if(!track)return;
       const text=String(this.textTrackDraft.text||'').trim();
       const start=typeof this.textTrackDraft.start==='number'?Number(this.textTrackDraft.start.toFixed(3)):NaN;
       const end=typeof this.textTrackDraft.end==='number'?Number(this.textTrackDraft.end.toFixed(3)):NaN;
       const total=this.manualEdlExportDuration;
       // epsilon 0.001: toleransi pembulatan float, end yang dibulatkan ke total tidak ditolak
       if(!text||!Number.isFinite(start)||!Number.isFinite(end)||start<0||end<=start||(total>0&&end>total+0.001)){
         this.notify('ℹ️',this.tr('needInput'),this.tr('tlTextBadRange')); return;
       }
       track.text=text;
       track.start=start;
       track.end=total>0?Math.min(end,total):end;
       this.syncTextTrackDraft();
       this.saveTextTracks();
     },
     removeTextTrack(){
       if(!this.textTrackSelectedId)return;
       this.textTracks=this.textTracks.filter(track=>track.id!==this.textTrackSelectedId);
       this.textTrackSelectedId=0;
       this.syncTextTrackDraft();
       this.saveTextTracks();
     },
     textBlockStyle(track){
       const total=this.manualEdlExportDuration;
       if(!(total>0))return 'display:none';
       const left=Math.max(0,Math.min(100,track.start/total*100));
       const width=Math.max(0.5,Math.min(100-left,(track.end-track.start)/total*100));
       return 'left:'+left.toFixed(2)+'%;width:'+width.toFixed(2)+'%';
     },
     manualEdlRangeText(entry){
       const start=Number(entry?.source_start)||0, end=Number(entry?.source_end)||0;
       return this.tr('tlDraftRange',{start:this.sceneEdlTime(start),end:this.sceneEdlTime(end),duration:this.sceneEdlTime(Math.max(0,end-start))});
     },
     manualEdlMoveEntry(index,delta){
       const target=index+delta;
       if(index<0||target<0||target>=this.manualEdlEntries.length)return;
       const entries=[...this.manualEdlEntries], [entry]=entries.splice(index,1);
        entries.splice(target,0,entry); this.commitManualEdl(entries);
     },
     manualEdlRemoveEntry(index){
        const entry=this.manualEdlEntries[index];
        if(!entry)return;
        this.commitManualEdl(this.manualEdlEntries.filter((_,i)=>i!==index),entry.id===this.manualEdlSelectedId?0:this.manualEdlSelectedId);
      },
      clearManualEdl(){ if(this.manualEdlEntries.length)this.commitManualEdl([],0); },
      setManualEdlTransition(entry,value){
        const frames=Number(value), id=Number(entry?.id)||Number(entry);
        if(!manualTransitionFrames.includes(frames))return;
        const target=this.manualEdlEntries.find(item=>item.id===id);
        if(!target||(Number(target.transition_in_frames)||0)===frames)return;
        const previewTime=this.draftPreviewActive?this.draftPreview.time:null;
        this.commitManualEdl(this.manualEdlEntries.map(item=>item.id===id?{...item,transition_in_frames:frames}:item),this.manualEdlSelectedId,previewTime);
      },
      setManualEdlTransitionStyle(entry,value){
        const style=String(value||'').toLowerCase(), id=Number(entry?.id)||Number(entry);
        if(!manualTransitionStyles.includes(style))return;
        const target=this.manualEdlEntries.find(item=>item.id===id);
        if(!target||(target.transition_in_style||'fade')===style)return;
        const previewTime=this.draftPreviewActive?this.draftPreview.time:null;
        this.commitManualEdl(this.manualEdlEntries.map(item=>item.id===id?{...item,transition_in_style:style}:item),this.manualEdlSelectedId,previewTime);
      },
     manualEdlDragStart(e,index){
       this.manualEdlDragIdx=index;
       if(e?.dataTransfer){e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',String(index));}
     },
     manualEdlDragOverAt(index){ this.manualEdlDragOver=index; },
     manualEdlDragEnd(){ this.manualEdlDragIdx=-1; this.manualEdlDragOver=-1; },
     manualEdlDrop(e,index){
       e.preventDefault();
       let from=this.manualEdlDragIdx;
       if(from<0&&e?.dataTransfer)from=Number(e.dataTransfer.getData('text/plain'));
       if(!Number.isInteger(from)||from<0||from>=this.manualEdlEntries.length||from===index){this.manualEdlDragEnd();return;}
       const entries=[...this.manualEdlEntries], [entry]=entries.splice(from,1);
        entries.splice(index,0,entry); this.commitManualEdl(entries);
     },
      seekManualEdlEntry(entry){
        this.closeDraftPreview();
       const source=String(entry?.source||''), changed=!!source&&source!==this.selectedVideo;
       if(changed)this.selectVideo(source);
       this.manualEdlSelectedId=Number(entry?.id)||0;
       this.clipStart=Math.max(0,Number(entry?.source_start)||0);
       this.clipDuration=Math.max(0,Number(entry?.source_end)-Number(entry?.source_start));
       this.playerView='source';
       const start=Math.max(0,Number(entry?.source_start)||0), player=this.$refs&&this.$refs.stagePlayer;
       this.playerTime=start;
       if(player){
         const seek=()=>{try{player.currentTime=start;}catch{} this.playerTime=start;};
         if(changed||player.readyState<1)player.addEventListener('loadedmetadata',seek,{once:true});
         else seek();
       }
     },
     manualEdlData(){
       const sources=[...new Set(this.manualEdlEntries.map(entry=>entry.source))];
       const sourceIndexes=new Map(sources.map((source,index)=>[source,index]));
       const entries=this.manualEdlEntries.map((entry,index)=>{
         const start=Number(entry.source_start)||0, end=Number(entry.source_end)||start;
         const out={index:index+1,order:index+1,source_index:sourceIndexes.get(entry.source),source:entry.source,
           source_start:start,source_end:end,duration:Number(Math.max(0,end-start).toFixed(3))};
         const frames=Number(entry.transition_in_frames)||0;
         if(manualTransitionFrames.includes(frames)&&frames){
           out.transition_in_frames=frames;
           const style=String(entry.transition_in_style||'fade').toLowerCase();
           if(manualTransitionStyles.includes(style))out.transition_in_style=style;
         }
         return out;
       });
       const edl={schema_version:1,type:'manual_timeline',project:this.vidProject||'umum',sources,entries,
         total_duration:Number(this.manualEdlDuration.toFixed(3))};
       if(sources.length===1)edl.source=sources[0];
       if(this.textTracks.length)edl.text_tracks=this.textTracks.map(track=>({text:track.text,start:track.start,end:track.end}));
       return edl;
     },
     downloadManualEdl(){
       if(!this.manualEdlEntries.length)return;
       const edl=this.manualEdlData(),sources=edl.sources;
       const blob=new Blob([JSON.stringify(edl,null,2)+'\n'],{type:'application/json'});
       const url=URL.createObjectURL(blob),link=document.createElement('a');
       const stem=(sources.length===1?this.baseName(sources[0]):'video-timeline').replace(/\.[^.]+$/,'').replace(/[<>:"/\\|?*]+/g,'_');
       link.href=url;link.download=stem+'.edl.json';link.click();
       window.setTimeout(()=>URL.revokeObjectURL(url),0);
     },
     renderManualEdl(){
       if(this.isProcessing||!this.manualEdlEntries.length)return;
       const edl=this.manualEdlData();
       this.videoAction='render_edl';this.setVideoToolForAction('render_edl');
       this.runVideoOp('render_edl',{videos:edl.sources,params:{edl:JSON.stringify(edl)}});
     },
      seekFromTimeline(e){
       if(this.draftPreviewActive)return;
      const el=this.$refs&&this.$refs.stagePlayer; if(!el||!(this.playerDur>0))return;
      const r=e.currentTarget.getBoundingClientRect();
      const ratio=Math.max(0,Math.min(1,(e.clientX-r.left)/Math.max(1,r.width)));
      const t=ratio*this.playerDur;
      try{ el.currentTime=t; }catch(err){}
      this.playerTime=t;
    },
     showSource(){ this.closeDraftPreview(); this.playerView='source'; this.playerTime=0; this.playerDur=0; },
      showResult(){ if(this.curVideoResultUrl){this.closeDraftPreview();this.playerView='result'; this.playerTime=0; this.playerDur=0;} },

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
     runHighlightPlan(){
       const videos=this.compileVideos;
       if(!videos.length||this.isProcessing||this.vidJobActive)return;
       const {target,threshold,segment,maxShare}=this.opCompile;
       this.runVideoOp('plan_highlights',{videos,params:{target,threshold,segment,max_share:maxShare}});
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
       const p={action,videos:vids.join(','),sources:JSON.stringify(vids)};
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
     async runSubtitle(){
       const source=this.selectedVideo;
       if(!source){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
       if(this.auxBusy==='srt'||this.vidJobActive||(this.srtCueDirty&&!this.transcriptSourceMismatch))return;
      if(this.opSub.srtDirty){
        if(this.transcriptSourceMismatch){this.notify('ℹ️',this.tr('needInput'),this.tr('trOtherSource'));return;}
         if(!await this.saveSubtitleEdits())return;
         if(source!==this.selectedVideo)return;
      }
      const p={fontsize:this.opSub.fontsize,position:this.opSub.position};
      if(this.opSub.srtPath&&!this.transcriptSourceMismatch)p.srt=this.opSub.srtPath;
      else if(String(this.opSub.text||'').trim())p.text=String(this.opSub.text).trim();
      else{this.notify('ℹ️',this.tr('needInput'),this.tr('needSubSource'));return;}
       this.runVideoOp('subtitle',{videos:[source],params:p});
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
       if(this.vidJobActive)return;
       if(!this.selectedVideo){this.notify('ℹ️',this.tr('needInput'),this.tr('retryPickVideo'));return;}
      this.runVideoOp('transcribe',{params:{language:this.opTr.language,beam:this.opTr.beam}});
    },
    runNarrate(){
      const t=String(this.opNar.text||'').trim();
      if(!t){this.notify('ℹ️',this.tr('needInput'),this.tr('needNarrText'));return;}
      this.runVideoOp('narrate',{allowEmpty:true,params:{text:t,voice:this.opNar.voice,lang:this.opNar.lang,speed:this.opNar.speed,steps:this.opNar.steps}});
    },
     subtitleTimestamp(value){
       const match=/^(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})$/.exec(value.trim());
       if(!match)return NaN;
       return Number(match[1])*3600+Number(match[2])*60+Number(match[3])+Number(match[4])/1000;
     },
     parseSrt(value){
       const text=String(value||'');
       if(srtCache?.text===text)return srtCache;
       const blocks=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trimStart().split(/(\n(?:[ \t]*\n)+)/);
       const cues=[];
       for(let blockIndex=0;blockIndex<blocks.length;blockIndex+=2){
         const lines=blocks[blockIndex].split('\n');
         const timingIndex=/^\s*\d+\s*$/.test(lines[0])?1:0;
         const timing=srtTimingLine.exec(lines[timingIndex]||'');
         if(!timing)continue;
         const [,from,to,suffix='']=timing;
         const start=this.subtitleTimestamp(from),end=this.subtitleTimestamp(to);
         const cueText=lines.slice(timingIndex+1).join('\n').trim();
         if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start||!cueText)continue;
         cues.push({index:cues.length,blockIndex,header:lines.slice(0,timingIndex),from,to,suffix,start,end,text:cueText});
       }
       srtCache={text,blocks,cues};
       return srtCache;
     },
     editSrtCue(form){
       const cue=this.selectedSrtCue;
       if(!cue||this.transcriptSourceMismatch||this.auxBusy==='srt')return;
       const values=new FormData(form);
       const from=String(values.get('from')||'').trim(),to=String(values.get('to')||'').trim();
       const text=String(values.get('text')||'').trim();
       const start=this.subtitleTimestamp(from),end=this.subtitleTimestamp(to);
       if(!text||/\n[ \t]*\n/.test(text)||!Number.isFinite(start)||!Number.isFinite(end)||end<=start){
         this.srtEditorError=this.tr('srtCueInvalid');return;
       }
       const blocks=[...this.parseSrt(this.opSub.srtText).blocks];
       blocks[cue.blockIndex]=[...cue.header,from.replace('.',',')+' --> '+to.replace('.',',')+cue.suffix,text].join('\n');
       this.editRawSrt(blocks.join(''));
       this.srtCueDirty=false;
       this.srtEditorError='';
     },
     resetSrtCue(form){
       const cue=this.selectedSrtCue;
       if(!cue)return;
       for(const field of ['from','to','text'])form.elements.namedItem(field).value=cue[field];
       this.srtCueDirty=false;
       this.srtEditorError='';
     },
     editRawSrt(text){
       if(text===this.opSub.srtText)return;
       this.opSub.srtText=text;
       this.opSub.srtDirty=true;
       this.srtEditorError='';
     },
     seekSrtCue(cue){
       const source=this.selectedVideo,player=this.$refs.stagePlayer;
       if(!source||!player||!cue||this.transcriptSourceMismatch)return;
       if(this.vidShowingResult||this.draftPreviewActive)this.showSource();
       this.subtitlePreview=true;
       player.pause();
       this.$nextTick(()=>{
         const seek=()=>{
           if(this.selectedVideo!==source||this.vidShowingResult||this.draftPreviewActive)return;
           const time=Number.isFinite(player.duration)?Math.min(cue.start,player.duration):cue.start;
           player.currentTime=time;
           this.playerTime=time;
         };
         if(player.readyState>=1)seek();
         else player.addEventListener('loadedmetadata',seek,{once:true});
       });
     },
     async useTrSrt(){
        if(this.auxBusy||this.srtCueDirty)return false;
        const j=this.lastTrJob;
        if(!j||!(j.meta&&j.meta.out)){this.notify('ℹ️',this.tr('notifyInfo'),this.tr('retryPickVideo'));return;}
        const source=String(this.selectedVideo).replace(/\\/g,'/');
        const subtitle=this.opSub;
        this.auxBusy='srt';
        try{
        const response=await fetch(this.outputUrl(j.meta.out));
        if(!response.ok)throw new Error('HTTP '+response.status);
         const text=await response.text();
          if(this.opSub!==subtitle||source!==String(this.selectedVideo).replace(/\\/g,'/'))return;
         if(!this.parseSrt(text).cues.length)throw new Error(this.tr('srtInvalid'));
        this.opSub.srtPath=j.meta.out; this.opSub.srtName=this.baseName(j.meta.out);
         this.opSub.srtSource=source;
          this.opSub.srtText=text; this.opSub.srtDirty=false; this.srtEditorError='';
          this.srtCueIndex=0;
          this.srtCueDirty=false;
          this.subtitlePreview=true;
         this.notify('✅',this.tr('trUseSrt'),this.baseName(j.meta.out));
         return true;
       }catch(e){this.srtEditorError=e.message||this.tr('srtLoadFail');}
       finally{this.auxBusy='';}
    },
     async saveSubtitleEdits(){
       if(this.auxBusy==='srt'||this.transcriptSourceMismatch||this.srtCueDirty)return false;
       const subtitle=this.opSub;
       const text=String(this.opSub.srtText||'').replace(/\r\n?/g,'\n').trim();
       if(!this.parseSrt(text).cues.length){this.srtEditorError=this.tr('srtInvalid');return false;}
      const safeBase=String(this.opSub.srtName||'subtitles.srt').replace(/[<>:"/\\|?*\u0000-\u001f]/g,'_');
      const filename=safeBase.toLowerCase().endsWith('.srt')?safeBase:safeBase+'.srt';
      const file=new File([text+'\n'],filename,{type:'application/x-subrip'});
      if(file.size>100*1024*1024){this.srtEditorError=this.tr('auxTooBig');return false;}
      this.auxBusy='srt';this.auxErr='';this.auxMsg='';this.auxKind='srt';this.srtEditorError='';
      try{
        const fd=new FormData();fd.append('file',file,file.name);
        const response=await fetch('/api/upload-aux',{method:'POST',body:fd});
         let data={};try{data=await response.json();}catch{}
         if(!response.ok||!data.ok)throw new Error(data.error||this.tr('upFailed',{code:response.status}));
         if(this.opSub!==subtitle)return false;
        this.opSub.srtPath=data.path;this.opSub.srtName=data.name;this.opSub.srtText=text;this.opSub.srtDirty=false;
        this.auxMsg=this.tr('srtSaved')+(data.renamed?this.tr('upRenamed',{name:data.name}):'');
        return true;
      }catch(e){
        this.srtEditorError=e.message||this.tr('upConnLost');
        return false;
      }finally{this.auxBusy='';}
    },
    useNarAudio(){
      const j=this.selectedNarration;
      if(!j)return;
      this.opAudio.path=j.meta.out; this.opAudio.name=this.baseName(j.meta.out);
      this.notify('✅',this.tr('narrUseAudio'),this.baseName(j.meta.out));
    },

    /* ===== aux upload (.srt / audio) ===== */
     async uploadAux(e,kind){
       const file=e.target.files&&e.target.files[0]; if(!file)return;
       e.target.value='';
       if(this.auxBusy||(kind==='srt'&&this.srtCueDirty))return;
      this.auxErr=''; this.auxMsg=''; this.auxKind=kind;
      if(file.size>100*1024*1024){this.auxErr=this.tr('auxTooBig');return;}
       if(!file.size){this.auxErr=this.tr('upEmpty');return;}
       const source=String(this.selectedVideo||'').replace(/\\/g,'/');
      this.auxBusy=kind;
      try{
        const srtText=kind==='srt'?await file.text():'';
         if(kind==='srt'&&!this.parseSrt(srtText).cues.length){this.auxErr=this.tr('srtInvalid');return;}
        const fd=new FormData();fd.append('file',file,file.name);
        const response=await fetch('/api/upload-aux',{method:'POST',body:fd});
        let data={};try{data=await response.json();}catch{}
        if(response.ok&&data.ok){
          if(kind==='srt'){
             this.opSub.srtPath=data.path;this.opSub.srtName=data.name;this.opSub.srtSource=source;
             this.opSub.srtText=srtText;this.opSub.srtDirty=false;this.srtEditorError='';
             this.srtCueIndex=0;
             this.srtCueDirty=false;
             this.subtitlePreview=true;
          }else{this.opAudio.path=data.path;this.opAudio.name=data.name;}
          this.auxMsg=this.tr('upOk')+(data.renamed?this.tr('upRenamed',{name:data.name}):'')+' · '+Math.round((data.size||0)/1024)+' KB';
        }else this.auxErr=data.error||this.tr('upFailed',{code:response.status});
      }catch{this.auxErr=this.tr('upConnLost');}
      finally{this.auxBusy='';}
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
         if(!d?.ok){this.notify('⚠️',this.tr('notifyFailed'),d?.error||''); return;}
         this.notify('🗑️',this.tr('delOk'),this.baseName(path));
         this.removeVidMediaReferences(source=>source===path.replace(/\\/g,'/'));
         await this.loadVideos();
        if(this.currentJob&&job&&this.currentJob.job_id===job.job_id)
          this.currentJob={job_id:'',status:'',meta:{},result:null,error:null,output_path:null};
        await this.loadHistory();
      }catch(e){this.notify('⚠️',this.tr('notifyFailed'),e.message);}
    },
    /* ===== restore op state from job meta (rerun / retry) ===== */
     applyOpMeta(m){
       const inp=(m&&m.inputs)||[]; const p=(m&&m.params)||{};
       if(!m.op)return false;
       this.videoMode='edit';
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
           this.opSub={text:p.text||'',srtPath:p.srt||'',srtName:p.srt?this.baseName(p.srt):'',srtSource:'',srtText:'',srtDirty:false,fontsize:Number(p.fontsize)||28,position:p.position||'bottom'};
           this.srtCueIndex=0;this.srtCueDirty=false;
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
         case 'plan_highlights':
         case 'compile':
           this.vidTool='momen'; this.videoAction=m.op;
           this.compileMode=m.op==='compile'&&p.transitions?'sequence':'auto';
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
         case 'plan_highlights':return this.runHighlightPlan();
      }
    },
  };
}
