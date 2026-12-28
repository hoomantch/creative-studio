/* ext/home.js — screen extension for the home screen (unit work area).
   Convention: keep function homeExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function homeExt(I18N){
  Object.assign(I18N.id,{
    chipUploadImg:'Unggah gambar',
    dashResHint:'Resolusi target untuk job gambar — klik untuk ganti',
    /* Adaptive AI Orchestrator (home) */
    orchTitle:'Orkestrator AI',
    orchSubmit:'Rencanakan',
    orchThinking:'Menganalisis prompt dan menyusun rencana…',
    orchNeedsApproval:'Perlu persetujuan',orchNeedsClarify:'Perlu klarifikasi',
    orchApprove:'Setujui & jalankan',orchRun:'Jalankan',orchCancel:'Batalkan',orchClose:'Tutup',
    orchNextAction:'Buka tab {tab}',
    orchConfirmTitle:'Setujui aksi ini?',
    orchConfirmBody:'Aksi persis seperti rencana akan dijalankan (job berat lewat Resource Manager). Pilih Batal untuk menolak tanpa aksi.',
    orchRunTitle:'Jalankan aksi ini?',
    orchRunBody:'Aksi ringan ini berjalan tanpa persetujuan tambahan. Pilih Batal untuk membatalkan.',
    orchDenied:'Ditolak — tidak ada aksi yang dijalankan.',
    orchDoneJob:'Job dibuat: {job}. Pantau di dock tugas.',
    orchDoneProject:'Proyek dibuat: {name}.',
    orchDoneOk:'Selesai.',
    orchFbSummary:'{label} — rencana deterministik ({mode}).',
    orchSrcQwen:'Qwen4 lokal',
    orchSrcFreeOff:'Mode free: AI eksternal belum terintegrasi (tidak ada data keluar)',
    orchSrcManual:'Mode manual: AI tidak dipanggil',
    orchSrcFallback:'Fallback deterministik ({why})',
    orchWhy_hold:'Qwen4 ditahan job heavy',orchWhy_offline:'Qwen4 tidak merespons',
    'orchWhy_not-loaded':'mesin Qwen4 belum aktif',orchWhy_unavailable:'Qwen4 tidak tersedia',
    'orchWhy_bad-json':'jawaban AI tidak valid',orchWhy_error:'kesalahan orkestrator',
    orchWhy_heavy:'job heavy (Qwen4 di-pause sementara oleh Resource Manager)',
    orchWhy_overwrite:'menimpa file yang sudah ada',
    'orchMode_local-ai':'Mode Local AI',orchMode_free:'Mode OpenCode Free',orchMode_manual:'Mode Manual',
    orchIntent_image_edit:'Edit gambar (AI)',orchIntent_image_adjust:'Penyesuaian gambar',
    orchIntent_video_analyze:'Analisis video',orchIntent_video_clip:'Potong klip video',
    orchIntent_video_extract:'Ekstrak frame',orchIntent_video_scenes:'Deteksi adegan',
    orchIntent_video_op:'Operasi video',orchIntent_motion_scaffold:'Proyek motion',
    orchIntent_system_status:'Status sistem',orchIntent_unknown:'Perlu klarifikasi',
    orchClarifyGeneric:'Bisa diperjelas maksudnya?',
    orchClarifyUnknown:'Perintah belum dikenali. Sebutkan aksi dan file yang dimaksud (mis. "potong video output/ui/x.mp4 mulai 5 selama 10 detik").',
    orchClarifyAmbiguous:'Perintah cocok dengan beberapa aksi. Pilih satu: sebutkan aksi utama dan file yang dimaksud.',
    orchClarifyFormat:'Format rencana AI tidak valid. Coba ulangi prompt.',
    orchClarifyFix:'Rencana AI belum lolos validasi — lihat detail di bawah dan perjelas prompt.',
    orchClarifyPickVideo:'Video mana yang dimaksud? Sebutkan salah satu: {opts}',
    orchClarifyPickImage:'Gambar mana yang dimaksud? Sebutkan salah satu: {opts}',
    orchClarifyClipDur:'Sebutkan waktu mulai dan durasi klip, mis. "mulai 5 selama 10 detik".',
    orchClarifyOpParam:'Sebutkan nilai parameter operasi video (mis. 1.5x, 80%, 9:16, atau teks dalam tanda kutip).',
    orchClarifyTemplate:'Template motion mana? Pilihan: {opts}',
    orchClarifyAdjust:'Sebutkan penyesuaian gambar yang diinginkan (mis. "lebih terang", "crop 1:1", "rotasi 90").',
    orchApprovalNote:'Perlu persetujuan: {why}. ID berlaku {min} menit; aksi hanya jalan setelah Anda menekan Setujui.',
    orchLightNote:'Aksi ringan (tanpa job heavy). Rencana berlaku {min} menit.',
    orchStatusNote:'Tidak ada job — status sistem bisa disegarkan tanpa approval.',
    orchStepImgEdit:'Jalankan edit gambar AI pada {file} (heavy, lewat Resource Manager).',
    orchStepImgAdjust:'Sesuaikan gambar {file} (ringan, Pillow).',
    orchStepVidAnalyze:'Analisis video {file}.',
    orchStepVidClip:'Potong klip dari {file}.',
    orchStepVidExtract:'Ekstrak frame dari {file}.',
    orchStepVidScenes:'Deteksi adegan pada {file}.',
    orchStepVidOp:'Jalankan operasi {op} pada {file}.',
    orchStepMotion:'Buat proyek motion dari template {file}.',
    orchStepStatus:'Segarkan status sistem.',
    orchStepWaitApproval:'Tunggu persetujuan Anda sebelum dijalankan.',
    orchStepRun:'Siap dijalankan setelah Anda menekan Jalankan.',
    /* Ringkasan agregat dashboard */
    aggAria:'Ringkasan studio',
    aggProjects:'Proyek aktif',
    aggJobs:'Job berjalan',
    aggAssets:'Aset media',
    aggExports:'Ekspor selesai',
  });
  Object.assign(I18N.en,{
    chipUploadImg:'Upload image',
    dashResHint:'Target resolution for image jobs — click to change',
    /* Adaptive AI Orchestrator (home) */
    orchTitle:'AI Orchestrator',
    orchSubmit:'Plan',
    orchThinking:'Analyzing the prompt and drafting a plan…',
    orchNeedsApproval:'Approval needed',orchNeedsClarify:'Needs clarification',
    orchApprove:'Approve & run',orchRun:'Run',orchCancel:'Cancel',orchClose:'Close',
    orchNextAction:'Open {tab} tab',
    orchConfirmTitle:'Approve this action?',
    orchConfirmBody:'The action exactly as planned will run (heavy jobs go through Resource Manager). Choose Cancel to deny with no action.',
    orchRunTitle:'Run this action?',
    orchRunBody:'This light action runs without extra approval. Choose Cancel to dismiss.',
    orchDenied:'Denied — no action was taken.',
    orchDoneJob:'Job created: {job}. Track it in the task dock.',
    orchDoneProject:'Project created: {name}.',
    orchDoneOk:'Done.',
    orchFbSummary:'{label} — deterministic plan ({mode}).',
    orchSrcQwen:'Local Qwen4',
    orchSrcFreeOff:'Free mode: external AI not integrated yet (no data leaves)',
    orchSrcManual:'Manual mode: no AI call',
    orchSrcFallback:'Deterministic fallback ({why})',
    orchWhy_hold:'Qwen4 held by a heavy job',orchWhy_offline:'Qwen4 not responding',
    'orchWhy_not-loaded':'Qwen4 engine not loaded',orchWhy_unavailable:'Qwen4 unavailable',
    'orchWhy_bad-json':'AI answer invalid',orchWhy_error:'orchestrator error',
    orchWhy_heavy:'heavy job (Qwen4 is paused briefly by Resource Manager)',
    orchWhy_overwrite:'overwrites an existing file',
    'orchMode_local-ai':'Local AI mode',orchMode_free:'OpenCode Free mode',orchMode_manual:'Manual mode',
    orchIntent_image_edit:'Image edit (AI)',orchIntent_image_adjust:'Image adjust',
    orchIntent_video_analyze:'Video analyze',orchIntent_video_clip:'Video clip',
    orchIntent_video_extract:'Extract frames',orchIntent_video_scenes:'Detect scenes',
    orchIntent_video_op:'Video operation',orchIntent_motion_scaffold:'Motion project',
    orchIntent_system_status:'System status',orchIntent_unknown:'Needs clarification',
    orchClarifyGeneric:'Could you clarify?',
    orchClarifyUnknown:'Command not recognized yet. Name the action and file (e.g. "clip output/ui/x.mp4 from 5 for 10 seconds").',
    orchClarifyAmbiguous:'The command matches several actions. Pick one: name the main action and file.',
    orchClarifyFormat:'AI plan format invalid. Try the prompt again.',
    orchClarifyFix:'AI plan failed validation — see details below and refine the prompt.',
    orchClarifyPickVideo:'Which video do you mean? Name one of: {opts}',
    orchClarifyPickImage:'Which image do you mean? Name one of: {opts}',
    orchClarifyClipDur:'Specify clip start and duration, e.g. "from 5 for 10 seconds".',
    orchClarifyOpParam:'Give the video operation parameter (e.g. 1.5x, 80%, 9:16, or quoted text).',
    orchClarifyTemplate:'Which motion template? Options: {opts}',
    orchClarifyAdjust:'Describe the image adjustment (e.g. "brighter", "crop 1:1", "rotate 90").',
    orchApprovalNote:'Approval required: {why}. ID valid for {min} min; the action runs only after you press Approve.',
    orchLightNote:'Light action (no heavy job). Plan valid for {min} min.',
    orchStatusNote:'No job — system status can be refreshed without approval.',
    orchStepImgEdit:'Run AI image edit on {file} (heavy, via Resource Manager).',
    orchStepImgAdjust:'Adjust image {file} (light, Pillow).',
    orchStepVidAnalyze:'Analyze video {file}.',
    orchStepVidClip:'Clip from {file}.',
    orchStepVidExtract:'Extract frames from {file}.',
    orchStepVidScenes:'Detect scenes in {file}.',
    orchStepVidOp:'Run {op} on {file}.',
    orchStepMotion:'Create motion project from template {file}.',
    orchStepStatus:'Refresh system status.',
    orchStepWaitApproval:'Waiting for your approval before running.',
    orchStepRun:'Ready to run after you press Run.',
    /* Dashboard aggregate summary */
    aggAria:'Studio summary',
    aggProjects:'Active projects',
    aggJobs:'Running jobs',
    aggAssets:'Media assets',
    aggExports:'Exports',
  });
  return {
    /* State orkestrator di dashboard */
    orchPlan:null, orchBusy:false, orchError:'', orchDone:false, orchResult:'', orchDoneTab:'',

    /* Ringkasan agregat lokal: dihitung dari data klien yang sudah dimuat
       (dashProjectsFull, jobs, videos). Getter dipertahankan build lewat
       Object.getOwnPropertyDescriptors, jadi nilai selalu segar. */
    get dashAgg(){
      const jobs=this.jobs||[];
      const hasOut=j=>!!(j&&(j.output_path||(j.meta&&(j.meta.output||j.meta.out))));
      return [
        {key:'projects',label:this.tr('aggProjects'),value:this.dashProjectsFull?this.dashProjectsFull.length:0},
        {key:'jobs',label:this.tr('aggJobs'),value:jobs.filter(j=>j&&['queued','running'].includes(j.status)).length},
        {key:'assets',label:this.tr('aggAssets'),value:(this.videos||[]).length},
        {key:'exports',label:this.tr('aggExports'),value:jobs.filter(j=>j&&j.status==='completed'&&hasOut(j)).length},
      ];
    },

    /* Thumbnail kartu fitur: hasil terbaru dari data nyata.
       image → thumb job gambar terakhir, jika kosong pakai foto contoh statis;
       video/motion → frame video dari job selesai terakhir (tanpa thumbnail server);
       system → tanpa media, placeholder ikon. */
    featMedia(type){
      const outOf=j=>j?(j.output_path||(j.meta&&(j.meta.output||j.meta.out))||''):'';
      if(type==='image'){
        const j=this.dashThumbs('image')[0];
        const u=j?this.thumbUrl(j):null;
        return {img:u||'/static/photo-1024.jpg'};
      }
      const j=this.dashThumbs(type==='motion'?'render':'video')[0];
      const p=outOf(j);
      const src=p?this.outputUrl(p):null;
      return {video:(src&&!src.split('/').pop().startsWith('.'))?src:null};
    },
    /* Thumbnail kartu proyek: output job terakhir bila berupa gambar/video yang selesai. */
    projThumb(p){
      if(!p||!p.lastJob||p.lastJob.status!=='completed'||!['image','adjust'].includes(p.lastJob.type))return null;
      return this.thumbUrl(p.lastJob);
    },
    projVideo(p){
      if(!p||!p.lastJob||p.lastJob.status!=='completed')return null;
      const t=p.lastJob.type;
      if(t!=='video'&&t!=='render')return null;
      const raw=p.lastJob.output_path||(p.lastJob.meta&&(p.lastJob.meta.output||p.lastJob.meta.out))||'';
      const u=raw?this.outputUrl(raw):null;
      if(!u||u.split('/').pop().startsWith('.'))return null;
      return u;
    },
    /* Chip "Unggah gambar": lompat ke tab Edit Gambar dan buka dialog file. */
    dashUpload(){
      this.tab='image'; this.saveSettings();
      this.$nextTick(()=>{ if(this.$refs.fileInput)this.$refs.fileInput.click(); });
    },

    /* ---------- Adaptive AI Orchestrator: minta rencana (tidak menjalankan job) ---------- */
    async orchRun(){
      const text=(this.prompt||'').trim();
      if(!text){ this.notify('ℹ️',this.tr('needInput'),this.tr('dashNeedPrompt')); if(this.$refs.dashPrompt)this.$refs.dashPrompt.focus(); return; }
      if(this.orchBusy)return;
      this.orchBusy=true; this.orchError=''; this.orchPlan=null;
      this.orchDone=false; this.orchResult=''; this.orchDoneTab='';
      try{
        const res=await fetch('/api/orchestrate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:text})});
        const d=await res.json();
        if(!res.ok||!d.ok||d.error){ this.orchError=d.error||('HTTP '+res.status); return; }
        this.orchPlan=d;
      }catch(e){ this.orchError=e.message||String(e); }
      finally{ this.orchBusy=false; }
    },
    orchSourceLabel(){
      const p=this.orchPlan; if(!p)return '';
      const mode=this.tr('orchMode_'+(p.mode||'local-ai'));
      let src;
      if(p.source==='qwen4') src=this.tr('orchSrcQwen');
      else if(p.note==='free-ai-unavailable') src=this.tr('orchSrcFreeOff');
      else if(p.note==='manual-no-ai') src=this.tr('orchSrcManual');
      else src=this.tr('orchSrcFallback',{why:this.tr('orchWhy_'+(p.fallback_reason||'offline'))});
      return mode+' · '+src;
    },
    orchSummary(){
      const p=this.orchPlan; if(!p)return '';
      if(p.summary) return p.summary;
      if(p.clarify) return '';
      return this.tr('orchFbSummary',{label:this.tr('orchIntent_'+p.intent),mode:this.tr('orchMode_'+(p.mode||'local-ai'))});
    },
    orchSteps(){
      const p=this.orchPlan; if(!p||p.clarify)return [];
      if(p.steps&&p.steps.length) return p.steps;
      const labels={image_edit:'orchStepImgEdit',image_adjust:'orchStepImgAdjust',video_analyze:'orchStepVidAnalyze',
        video_clip:'orchStepVidClip',video_extract:'orchStepVidExtract',video_scenes:'orchStepVidScenes',
        video_op:'orchStepVidOp',motion_scaffold:'orchStepMotion',system_status:'orchStepStatus'};
      const pr=p.params||{};
      const file=pr.video||pr.source||pr.test_image_name||pr.template||'';
      const out=[];
      if(labels[p.intent]) out.push(this.tr(labels[p.intent],{file,op:pr.action||pr.op||''}));
      if(p.approval) out.push(this.tr(p.needs_approval?'orchStepWaitApproval':'orchStepRun'));
      return out;
    },
    orchClarify(){
      const p=this.orchPlan; if(!p||!p.clarify)return '';
      if(p.clarify_question) return p.clarify_question;
      const opts=(p.clarify_options||[]).slice(0,6).map(f=>this.baseName?this.baseName(f):f).join(', ');
      return this.tr(p.clarify_key||'orchClarifyGeneric',{opts:opts||'—'});
    },
    orchApprovalNote(){
      const p=this.orchPlan; if(!p||p.clarify)return '';
      if(p.intent==='system_status') return this.tr('orchStatusNote');
      if(p.approval){
        const min=Math.max(1,Math.round((Number(p.approval.expires_in)||300)/60));
        if(p.needs_approval) return this.tr('orchApprovalNote',{why:this.tr('orchWhy_'+(p.approval_reason||'heavy')),min});
        return this.tr('orchLightNote',{min});
      }
      return '';
    },
    orchAskApprove(){
      const p=this.orchPlan; if(!p||!p.approval||this.orchBusy)return;
      this.pendingConfirm={kind:'orch',titleKey:p.needs_approval?'orchConfirmTitle':'orchRunTitle',
        bodyKey:p.needs_approval?'orchConfirmBody':'orchRunBody'};
    },
    orchCancel(){ if(this.orchBusy)return; this.orchDecide('deny'); },
    async orchDecide(decision){
      const p=this.orchPlan; if(!p||!p.approval||this.orchBusy)return;
      this.orchBusy=true; this.orchError='';
      try{
        const d=await this.post('/api/approval',{id:p.approval.id,decision});
        if(!d||d.error||d.ok===false){
          this.orchError=(d&&d.error)?d.error:this.tr('notifyFailed');
          if(d&&['denied','expired','approved'].includes(d.status))this.orchDone=true;
          return;
        }
        this.orchDone=true;
        if(decision==='deny'){ this.orchResult=this.tr('orchDenied'); this.orchDoneTab=''; return; }
        this.orchResult=this.orchDoneText(d);
        if(d.job_id){ await this.loadHistory(); this.trackJob(d.job_id); }
        else if(d.project){ this.loadHfProjects(); }
        this.orchDoneTab=this.orchNextTab(p.intent);
      }catch(e){ this.orchError=e.message||String(e); }
      finally{ this.orchBusy=false; }
    },
    async orchStatusGo(){
      if(this.orchBusy)return;
      await this.refreshStatus();
      this.orchDone=true; this.orchResult=this.tr('orchDoneOk'); this.orchDoneTab='system';
    },
    orchDoneText(d){
      if(d.job_id) return this.tr('orchDoneJob',{job:d.job_id});
      if(d.project) return this.tr('orchDoneProject',{name:d.project});
      return this.tr('orchDoneOk');
    },
    orchNextTab(intent){
      if(intent==='image_edit'||intent==='image_adjust')return 'image';
      if(intent==='motion_scaffold')return 'motion';
      if(intent==='system_status')return 'system';
      if(String(intent).startsWith('video_'))return 'video';
      return '';
    },
    orchNextLabel(){
      const t=this.orchDoneTab; if(!t)return '';
      return this.tr('orchNextAction',{tab:this.tr('nav'+t.charAt(0).toUpperCase()+t.slice(1))});
    },
    orchGoNext(){
      if(!this.orchDoneTab)return;
      this.tab=this.orchDoneTab; this.saveSettings();
    },
    orchReset(){
      if(this.orchBusy)return;
      this.orchPlan=null; this.orchError=''; this.orchDone=false; this.orchResult=''; this.orchDoneTab='';
    },
  };
}
