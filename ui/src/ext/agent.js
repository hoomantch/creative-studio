/* ext/agent.js - screen extension for the supervised agent operations screen.
   Convention: keep function agentExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function agentExt(I18N){
  const approvalStorageKey='cs-agent-adjust-requests';
  Object.assign(I18N.id,{
    tabAgent:'Agent',subAgent:'Papan tugas, pusat persetujuan, dan inspektur agent terawasi (lokal)',
    navAgent:'Agent',
    agentRefresh:'Muat ulang',
    agentCreateTitle:'Buat tugas agent',
    agentAgent:'Agent',agentTitle:'Judul tugas',agentTitlePh:'Contoh: Perbaiki pencahayaan foto produk',agentWorkflow:'ID workflow (opsional)',agentWorkflowPh:'ID workflow bila ada',
    agentInputRef:'Referensi input (opsional)',agentInputHint:'Contoh gambar: image/test-images/<nama>.png atau output/ui/<file>.png',
    agentCreate:'Buat tugas',agentNeedTitle:'Judul tugas wajib diisi.',
    agentCreated:'Tugas dibuat dengan status draf.',
    agentTasksEmpty:'Belum ada tugas agent. Buat tugas pertama dari formulir di atas.',
    agentNoSelection:'Pilih tugas di papan untuk melihat detail dan riwayat aktivitas.',
    agentNoMatch:'Tidak ada tugas yang cocok dengan filter.',
    agentFilterAll:'Semua',agentFilterActive:'Aktif',agentFilterStatus:'Filter status',agentSearchPh:'Cari judul atau ID…',
    agentStatFilterHint:'Klik untuk memfilter papan',
    agentAuto:'Otomatis',agentAutoHint:'Muat ulang otomatis tiap 5 detik saat tab Agent aktif',
    agentAdvancedOpts:'Opsi lanjutan',agentNoRefOption:'Tanpa referensi',
    agentApprHistoryShow:'Tampilkan riwayat ({n})',agentApprHistoryHide:'Sembunyikan riwayat',
    agentConfirmCancelTitle:'Batalkan tugas ini?',agentConfirmCancelBody:'Tugas "{name}" akan dibatalkan dan tidak bisa dikembalikan ke status sebelumnya.',
    agentTaskBoard:'Papan tugas',agentTaskDetail:'Detail tugas',agentEvents:'Riwayat aktivitas',
    agentNoEvents:'Belum ada aktivitas.',agentAddDep:'Tambah dependensi',agentDepPlaceholder:'Pilih tugas dependensi',
    agentWorkflowId:'Workflow',agentDepends:'Dependensi',agentUpdated:'Diperbarui',agentCreatedAt:'Dibuat',
    agentOutput:'Output',agentInput:'Input',agentRevision:'Revisi',agentAttempts:'Percobaan',
    agentStatusLabel:'Status',agentTransitions:'Aksi status',
    agentActReady:'Tandai siap',agentActBlock:'Blokir',agentActCancel:'Batalkan',
    agentTransitionDone:'Status tugas diperbarui: {status}',
    agentImageTitle:'Jalankan image.adjust (terawasi)',
    agentImageHint:'Tugas harus berstatus siap dan berasal dari agent image. Penyesuaian ringan (Pillow) hanya berjalan setelah persetujuan eksplisit; parameter dan target terikat ke persetujuan.',
    agentAgentLabel:'Agent',agentSource:'Sumber (dari input_ref)',agentNoSource:'Tugas belum memiliki input_ref gambar.',
    agentFormat:'Format',agentRotate:'Rotasi',agentCrop:'Crop rasio',agentFlipH:'Flip horizontal',agentFlipV:'Flip vertikal',
    agentSliderBrightness:'Kecerahan',agentSliderContrast:'Kontras',agentSliderSaturation:'Saturasi',
    agentSliderWarmth:'Kehangatan',agentSliderSharpness:'Ketajaman',agentSliderShadow:'Bayangan',agentSliderHighlight:'Sorotan',
    agentRunAdjust:'Minta persetujuan / jalankan',
    agentNoChange:'Ubah minimal satu slider atau geometri sebelum menjalankan.',
    agentApprovalNeeded:'Butuh persetujuan: permintaan {id} dibuat dan berlaku {min} menit. Setujui lalu jalankan untuk mengeksekusi.',
    agentAdjustDone:'Penyesuaian selesai. Hasil: {path}',agentAdjustResult:'Hasil penyesuaian',
    agentApprovalTitle:'Pusat persetujuan',agentApprovalEmpty:'Belum ada permintaan persetujuan.',
    agentApprove:'Setujui',agentDeny:'Tolak',agentApproveRun:'Setujui & jalankan',agentRunApproved:'Jalankan tindakan',
    agentApprovalTask:'Tugas: {name}',agentOpenTask:'Buka tugas',agentSavedSettings:'Pengaturan yang diminta',
    agentApprovalUnavailable:'Pengaturan asli tidak tersedia atau tugas sudah berubah. Buka tugas untuk meninjau dan meminta persetujuan baru.',
    agentApprovalApproved:'Persetujuan diberikan.',agentApprovalDenied:'Persetujuan ditolak.',
    agentPendingTitle:'Persetujuan tertunda untuk tugas ini',
    agentApprPending:'Menunggu',agentApprApproved:'Disetujui',agentApprDenied:'Ditolak',
    agentApprExpired:'Kedaluwarsa',agentApprUsed:'Terpakai',
    agentRisk:'Risiko',agentTarget:'Target',agentExpires:'Kedaluwarsa',
    agentIntent_image_adjust:'Penyesuaian gambar',agentIntent_image_edit:'Edit gambar AI',
    agentIntent_video_analyze:'Analisis video',agentIntent_video_clip:'Potong klip',
    agentIntent_video_extract:'Ambil frame video',agentIntent_video_scenes:'Deteksi scene',
    agentIntent_video_op:'Operasi video',agentIntent_motion_scaffold:'Scaffold motion',
    agentIntent_system_status:'Status sistem',
    agentProfilesTitle:'Inspektur agent',agentProfilesHint:'Profil dari registri lokal (hanya baca). Semua profil memakai penyedia Strata lokal; tool dan intent yang diizinkan ditampilkan di sini.',
    agentAllowedTools:'Tool',agentAllowedIntents:'Intent',agentProvider:'Penyedia',agentRiskShort:'Risiko',agentDisabled:'Nonaktif',
    agentTaskCount:'Tugas',agentActiveCount:'Aktif',agentPendingCount:'Persetujuan tertunda',agentDoneCount:'Selesai',
    agentLoadFailed:'Gagal memuat data agent: {error}',agentActionFailed:'Aksi gagal: {error}',
    agentSt_draft:'Draf',agentSt_ready:'Siap',agentSt_running:'Berjalan',agentSt_waiting_approval:'Menunggu persetujuan',
    agentSt_blocked:'Diblokir',agentSt_completed:'Selesai',agentSt_failed:'Gagal',agentSt_cancelled:'Dibatalkan',
    agentSt_needs_revision:'Perlu revisi',agentSt_needs_reconciliation:'Perlu rekonsiliasi',
    agentNoProfiles:'Registri agent tidak tersedia.',
  });
  Object.assign(I18N.en,{
    tabAgent:'Agent',subAgent:'Task board, approval center, and inspector for supervised local agents',
    navAgent:'Agent',
    agentRefresh:'Reload',
    agentCreateTitle:'Create agent task',
    agentAgent:'Agent',agentTitle:'Task title',agentTitlePh:'e.g. Fix lighting on a product photo',agentWorkflow:'Workflow ID (optional)',agentWorkflowPh:'Workflow ID if any',
    agentInputRef:'Input reference (optional)',agentInputHint:'Image example: image/test-images/<name>.png or output/ui/<file>.png',
    agentCreate:'Create task',agentNeedTitle:'Task title is required.',
    agentCreated:'Task created with draft status.',
    agentTasksEmpty:'No agent tasks yet. Create the first one from the form above.',
    agentNoSelection:'Select a task on the board to see details and event history.',
    agentNoMatch:'No tasks match the filter.',
    agentFilterAll:'All',agentFilterActive:'Active',agentFilterStatus:'Status filter',agentSearchPh:'Search title or ID…',
    agentStatFilterHint:'Click to filter the board',
    agentAuto:'Auto',agentAutoHint:'Auto-reload every 5 seconds while the Agent tab is active',
    agentAdvancedOpts:'Advanced options',agentNoRefOption:'No reference',
    agentApprHistoryShow:'Show history ({n})',agentApprHistoryHide:'Hide history',
    agentConfirmCancelTitle:'Cancel this task?',agentConfirmCancelBody:'Task "{name}" will be cancelled and cannot be returned to its previous status.',
    agentTaskBoard:'Task board',agentTaskDetail:'Task detail',agentEvents:'Event history',
    agentNoEvents:'No events yet.',agentAddDep:'Add dependency',agentDepPlaceholder:'Choose a dependency task',
    agentWorkflowId:'Workflow',agentDepends:'Dependencies',agentUpdated:'Updated',agentCreatedAt:'Created',
    agentOutput:'Output',agentInput:'Input',agentRevision:'Revision',agentAttempts:'Attempts',
    agentStatusLabel:'Status',agentTransitions:'Status actions',
    agentActReady:'Mark ready',agentActBlock:'Block',agentActCancel:'Cancel',
    agentTransitionDone:'Task status updated: {status}',
    agentImageTitle:'Run image.adjust (supervised)',
    agentImageHint:'The task must be ready and belong to the image agent. Light adjustment (Pillow) runs only after explicit approval; parameters and target are bound to the approval.',
    agentAgentLabel:'Agent',agentSource:'Source (from input_ref)',agentNoSource:'Task has no image input_ref yet.',
    agentFormat:'Format',agentRotate:'Rotate',agentCrop:'Crop ratio',agentFlipH:'Flip horizontal',agentFlipV:'Flip vertical',
    agentSliderBrightness:'Brightness',agentSliderContrast:'Contrast',agentSliderSaturation:'Saturation',
    agentSliderWarmth:'Warmth',agentSliderSharpness:'Sharpness',agentSliderShadow:'Shadow',agentSliderHighlight:'Highlight',
    agentRunAdjust:'Request approval / run',
    agentNoChange:'Change at least one slider or geometry before running.',
    agentApprovalNeeded:'Approval required: approval {id} created and valid for {min} minutes. Approve then run to execute.',
    agentAdjustDone:'Adjustment completed. Output: {path}',agentAdjustResult:'Adjustment result',
    agentApprovalTitle:'Approval center',agentApprovalEmpty:'No approval requests yet.',
    agentApprove:'Approve',agentDeny:'Deny',agentApproveRun:'Approve & run',agentRunApproved:'Run action',
    agentApprovalTask:'Task: {name}',agentOpenTask:'Open task',agentSavedSettings:'Requested settings',
    agentApprovalUnavailable:'The original settings are unavailable or the task has changed. Open the task to review and request a new approval.',
    agentApprovalApproved:'Approval approved.',agentApprovalDenied:'Approval denied.',
    agentPendingTitle:'Pending approval for this task',
    agentApprPending:'Pending',agentApprApproved:'Approved',agentApprDenied:'Denied',
    agentApprExpired:'Expired',agentApprUsed:'Used',
    agentRisk:'Risk',agentTarget:'Target',agentExpires:'Expires',
    agentIntent_image_adjust:'Image adjust',agentIntent_image_edit:'AI image edit',
    agentIntent_video_analyze:'Video analysis',agentIntent_video_clip:'Clip video',
    agentIntent_video_extract:'Extract video frames',agentIntent_video_scenes:'Scene detection',
    agentIntent_video_op:'Video operation',agentIntent_motion_scaffold:'Motion scaffold',
    agentIntent_system_status:'System status',
    agentProfilesTitle:'Agent inspector',agentProfilesHint:'Profiles from the local registry (read-only). All profiles use the local Strata provider; allowed tools and intents are shown here.',
    agentAllowedTools:'Tools',agentAllowedIntents:'Intents',agentProvider:'Provider',agentRiskShort:'Risk',agentDisabled:'Disabled',
    agentTaskCount:'Tasks',agentActiveCount:'Active',agentPendingCount:'Pending approvals',agentDoneCount:'Completed',
    agentLoadFailed:'Failed to load agent data: {error}',agentActionFailed:'Action failed: {error}',
    agentSt_draft:'Draft',agentSt_ready:'Ready',agentSt_running:'Running',agentSt_waiting_approval:'Waiting approval',
    agentSt_blocked:'Blocked',agentSt_completed:'Completed',agentSt_failed:'Failed',agentSt_cancelled:'Cancelled',
    agentSt_needs_revision:'Needs revision',agentSt_needs_reconciliation:'Needs reconciliation',
    agentNoProfiles:'Agent registry unavailable.',
  });
  const AG_SLIDERS=['brightness','contrast','saturation','warmth','sharpness','shadow','highlight'];
  const AG_SLIDER_KEYS={
    brightness:'agentSliderBrightness',contrast:'agentSliderContrast',saturation:'agentSliderSaturation',
    warmth:'agentSliderWarmth',sharpness:'agentSliderSharpness',shadow:'agentSliderShadow',highlight:'agentSliderHighlight',
  };
  const AG_STATUS_CHIP={
    draft:'c-queued',ready:'c-running',running:'c-running',waiting_approval:'c-queued',blocked:'c-queued',
    completed:'c-completed',failed:'c-failed',cancelled:'c-cancelled',
    needs_revision:'c-queued',needs_reconciliation:'c-failed',
  };
  const AG_APPROVAL_CHIP={
    pending:'c-queued',approved:'c-running',denied:'c-failed',expired:'c-failed',used:'c-completed',
  };
  return {
    agentProfiles:[],agentTasks:[],agentApprovals:[],agentSelTask:'',agentDetail:null,
    agentLoading:false,agentError:'',agentNotice:'',agentBusy:false,
    agentForm:{agent_id:'image',title:'',workflow_id:'',input_ref:''},
    agentDepId:'',agentApprovalRequests:{},agentRequestsRestored:false,agentLoadRequest:0,agentResult:null,
    agentTaskFilter:'all',agentTaskQuery:'',agentAdvOpen:false,agentApprovalHistoryOpen:false,agentInspectorOpen:false,agentTitleTouched:false,
    agentAutoRefresh:true,agentAutoRestored:false,agentFetching:false,
    agentAdj:{brightness:0,contrast:0,saturation:0,warmth:0,sharpness:0,shadow:0,highlight:0,
      rotate:0,flipH:false,flipV:false,crop:'',format:'png'},
    agentSliders:AG_SLIDERS.map(key=>({key,labelKey:AG_SLIDER_KEYS[key]})),
    agentCropOptions:['','1:1','4:3','3:2','16:9','9:16','3:4','2:3'],

    get agentProfilesEnabled(){ return (this.agentProfiles||[]).filter(p=>p&&p.enabled!==false); },
    get agentStats(){
      const list=this.agentTasks||[];
      const active=list.filter(t=>['draft','ready','running','waiting_approval','blocked','needs_revision','needs_reconciliation'].includes(t.status)).length;
      const done=list.filter(t=>t.status==='completed').length;
      const pending=(this.agentApprovals||[]).filter(a=>this.agentApprovalState(a)==='pending').length;
      return [
        {key:'tasks',label:this.tr('agentTaskCount'),value:list.length},
        {key:'active',label:this.tr('agentActiveCount'),value:active},
        {key:'pending',label:this.tr('agentPendingCount'),value:pending},
        {key:'done',label:this.tr('agentDoneCount'),value:done},
      ];
    },
    get agentApprovalsActive(){
      const rank=a=>this.agentApprovalRequest(a)?2:this.agentApprovalState(a)==='pending'?1:0;
      return (this.agentApprovals||[]).filter(a=>['pending','approved'].includes(this.agentApprovalState(a))).slice().sort((a,b)=>rank(b)-rank(a)).slice(0,20);
    },
    get agentApprovalsHistory(){
      return (this.agentApprovals||[]).filter(a=>!['pending','approved'].includes(this.agentApprovalState(a)))
        .slice().sort((a,b)=>(Number(b.expires_at)||0)-(Number(a.expires_at)||0)).slice(0,30);
    },
    get agentPendingRecord(){
      return this.agentApprovals.find(a=>a.binding?.task_id===this.agentSelTask&&this.agentApprovalRequest(a))||null;
    },
    get agentImageReady(){
      const task=this.agentDetail&&this.agentDetail.task;
      return !!(task&&task.task_id===this.agentSelTask&&task.agent_id==='image'&&task.status==='ready');
    },
    get agentSampleRefs(){ return (this.testImages||[]).map(i=>'image/test-images/'+(i.name||'')).filter(s=>!s.endsWith('/')); },
    get agentRefOptions(){
      const set=new Set(this.agentSampleRefs||[]);
      for(const j of (this.jobs||[])){
        if(!j||j.status!=='completed')continue;
        const p=String(j.output_path||'').replace(/\\/g,'/');
        if(p.startsWith('output/ui/'))set.add(p);
      }
      return [...set];
    },
    agentRefLabel(ref){
      const s=String(ref||'');
      if(s.startsWith('image/test-images/'))return s.slice('image/test-images/'.length);
      if(s.startsWith('output/ui/'))return 'ui/'+s.slice('output/ui/'.length);
      return s;
    },
    agentRefThumb(ref){
      const s=String(ref||'');
      if(s.startsWith('image/test-images/'))return '/static/'+s.slice('image/test-images/'.length);
      if(s.startsWith('output/ui/'))return '/ui-output/'+s.slice('output/ui/'.length);
      if(s.startsWith('output/'))return '/output/'+s.split('/').pop();
      return '';
    },
    get agentTasksView(){
      const f=this.agentTaskFilter||'all';
      const ACTIVE=['draft','ready','running','waiting_approval','blocked','needs_revision','needs_reconciliation'];
      let list=(this.agentTasks||[]).slice().sort((a,b)=>(Date.parse(b.updated_at||'')||0)-(Date.parse(a.updated_at||'')||0));
      if(f==='active')list=list.filter(t=>ACTIVE.includes(t.status));
      else if(f==='done')list=list.filter(t=>['completed','failed','cancelled'].includes(t.status));
      else if(f!=='all')list=list.filter(t=>t.status===f);
      const q=String(this.agentTaskQuery||'').trim().toLowerCase();
      if(q)list=list.filter(t=>((t.title||'')+' '+(t.task_id||'')+' '+(t.workflow_id||'')).toLowerCase().includes(q));
      return list;
    },
    get agentDependencyOptions(){
      const task=this.agentDetail&&this.agentDetail.task; if(!task)return [];
      const deps=task.depends_on||[];
      return (this.agentTasks||[]).filter(t=>t.task_id!==task.task_id&&!deps.includes(t.task_id));
    },
    agentDependLabels(list){
      return (list||[]).map(id=>{
        const t=(this.agentTasks||[]).find(x=>x.task_id===id);
        return t&&t.title?t.title+' ('+this.agentShortId(id)+')':id;
      }).join(', ')||'-';
    },
    get agentStatFilter(){ return {tasks:'all',active:'active',pending:'waiting_approval',done:'completed'}; },
    filterAgentByStat(key){
      const next=this.agentStatFilter[key]; if(!next)return;
      this.agentTaskFilter=next;
      const board=document.getElementById('agent-board');
      if(board&&typeof board.scrollIntoView==='function')board.scrollIntoView({behavior:'smooth',block:'nearest'});
    },
    requestAgentTransition(taskId,status){
      if(!taskId||!status||this.agentBusy)return;
      if(status==='cancelled'){
        const task=(this.agentTasks||[]).find(t=>t.task_id===taskId)||{};
        this.pendingConfirm={kind:'agentTransition',taskId,status,titleKey:'agentConfirmCancelTitle',bodyKey:'agentConfirmCancelBody',bodyParams:{name:task.title||taskId}};
        return;
      }
      this.transitionAgentTask(taskId,status);
    },

    agentStatusLabel(s){ return this.tr('agentSt_'+(s||'draft'))||s||''; },
    agentStatusChip(s){ return AG_STATUS_CHIP[s]||'c-queued'; },
    agentApprovalState(a){
      if(!a)return '';
      void this.tick;
      if(['pending','approved'].includes(a.status)&&Number(a.expires_at)<=Date.now()/1000)return 'expired';
      return a.status||'pending';
    },
    agentApprovalChip(a){ return AG_APPROVAL_CHIP[this.agentApprovalState(a)]||'c-queued'; },
    agentApprovalLabel(a){
      const st=this.agentApprovalState(a);
      const map={pending:'agentApprPending',approved:'agentApprApproved',denied:'agentApprDenied',expired:'agentApprExpired',used:'agentApprUsed'};
      return this.tr(map[st]||'agentApprPending');
    },
    agentApprovalIntent(a){
      return this.agentIntentLabel((a&&a.binding&&a.binding.intent)||'');
    },
    agentApprovalTask(a){
      return this.agentTasks.find(t=>t.task_id===a?.binding?.task_id)||null;
    },
    agentIsAdjustmentApproval(a){ return a?.binding?.intent==='image_adjust'; },
    agentApprovalRequest(a){
      if(!['pending','approved'].includes(this.agentApprovalState(a)))return null;
      const request=this.agentApprovalRequests[a.approval_id];
      const task=this.agentApprovalTask(a);
      if(!request?.params||!task||!this.agentIsAdjustmentApproval(a)||request.task_id!==task.task_id
          ||task.status!=='ready'||task.revision!==a.binding.task_revision)return null;
      return request;
    },
    saveAgentApprovalRequests(){
      try{ sessionStorage.setItem(approvalStorageKey,JSON.stringify(this.agentApprovalRequests)); }catch{}
    },
    restoreAgentApprovalRequests(){
      if(this.agentRequestsRestored)return;
      this.agentRequestsRestored=true;
      try{
        const requests=JSON.parse(sessionStorage.getItem(approvalStorageKey)||'{}');
        this.agentApprovalRequests=Object.fromEntries(Object.entries(requests)
          .filter(([,p])=>p?.params&&Number(p.expires_at)>Date.now()/1000));
      }catch{}
    },
    pruneAgentApprovalRequests(){
      for(const [id,request] of Object.entries(this.agentApprovalRequests)){
        const record=this.agentApprovals.find(a=>a.approval_id===id);
        if(Number(request.expires_at)<=Date.now()/1000||
           (record&&!['pending','approved'].includes(this.agentApprovalState(record)))){
          delete this.agentApprovalRequests[id];
        }
      }
      this.saveAgentApprovalRequests();
    },
    agentApprovalSettings(a){
      const p=this.agentApprovalRequest(a)?.params;
      if(!p)return [];
      return [
        ...AG_SLIDERS.filter(key=>p[key]).map(key=>this.tr(AG_SLIDER_KEYS[key])+': '+p[key]),
        p.rotate&&this.tr('agentRotate')+': '+p.rotate+'°',
        p.crop&&this.tr('agentCrop')+': '+p.crop,
        p.flipH&&this.tr('agentFlipH'),p.flipV&&this.tr('agentFlipV'),
        this.tr('agentFormat')+': '+String(p.format||'png').toUpperCase(),
      ].filter(Boolean);
    },
    agentIntentList(list){
      return (list||[]).map(i=>this.agentIntentLabel(i)).join(', ');
    },
    agentApprovalTimeLeft(a){
      if(this.agentApprovalState(a)!=='pending')return '';
      const sec=Math.max(0,Math.ceil(Number(a.expires_at)-Date.now()/1000));
      const m=Math.floor(sec/60), s=sec%60;
      return m+':'+String(s).padStart(2,'0');
    },
    get agentSelectedOutput(){
      const task=this.agentDetail?.task;
      if(task?.task_id!==this.agentSelTask||task?.agent_id!=='image')return '';
      return task.output_ref||(this.agentResult?.task_id===task.task_id?this.agentResult.output_ref:'');
    },
    agentExpiryText(a){
      if(this.agentApprovalState(a)==='pending')return this.agentApprovalTimeLeft(a);
      const sec=Number(a&&a.expires_at);
      if(!Number.isFinite(sec)||sec<=0)return '-';
      return this.agentFmtTime(new Date(sec*1000).toISOString());
    },
    agentIntentLabel(intent){
      if(!intent)return '';
      const key='agentIntent_'+intent;
      const label=this.tr(key);
      return label===key?intent:label;
    },
    agentFmtTime(iso){
      if(!iso)return '';
      const d=new Date(iso); if(isNaN(d.getTime()))return String(iso);
      try{ return d.toLocaleString(this.lang==='en'?'en-US':'id-ID',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}); }
      catch{ return d.toISOString().slice(0,16).replace('T',' '); }
    },
    agentShortId(id){ return String(id||'').slice(0,8); },
    agentProfileName(id){
      const p=(this.agentProfiles||[]).find(x=>x.id===id);
      return p?(p.name||p.id):(id||'');
    },
    agentProfileById(id){ return (this.agentProfiles||[]).find(p=>p.id===id)||null; },
    agentTaskTransitions(task){
      if(!task)return [];
      const st=task.status, out=[];
      if(['draft','blocked','needs_revision'].includes(st))out.push({to:'ready',labelKey:'agentActReady',cls:'btn-primary'});
      if(['draft','ready','waiting_approval','needs_reconciliation'].includes(st))out.push({to:'blocked',labelKey:'agentActBlock',cls:'btn-soft'});
      if(!['completed','cancelled'].includes(st))out.push({to:'cancelled',labelKey:'agentActCancel',cls:'btn-soft'});
      return out;
    },

    async agentPost(url, body){
      const res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
      let data={};
      try{ data=await res.json(); }catch{}
      return {ok:res.ok,status:res.status,data:data||{}};
    },
    agentSetError(msg){
      this.agentError=msg; this.agentNotice='';
      if(typeof this.notify==='function')this.notify('⚠️',this.tr('notifyFailed'),msg);
    },
    agentSetNotice(msg){
      this.agentNotice=msg; this.agentError='';
      if(typeof this.notify==='function')this.notify('ℹ️',this.tr('notifyInfo'),msg);
    },

    restoreAgentAutoPref(){
      if(this.agentAutoRestored)return;
      this.agentAutoRestored=true;
      try{ if(localStorage.getItem('cs-agent-autorefresh')==='0')this.agentAutoRefresh=false; }catch{}
    },
    toggleAgentAutoRefresh(){
      this.agentAutoRefresh=!this.agentAutoRefresh;
      try{ localStorage.setItem('cs-agent-autorefresh',this.agentAutoRefresh?'1':'0'); }catch{}
    },
    async loadAgentData(options={}){
      const silent=!!(options&&options.silent);
      this.restoreAgentAutoPref();
      this.restoreAgentApprovalRequests();
      const request=++this.agentLoadRequest;
      this.agentFetching=true;
      if(!silent)this.agentLoading=true;
      try{
        const [tasksRes,profilesRes,approvalsRes]=await Promise.all([
          fetch('/api/agent/tasks'),fetch('/api/agent/profiles'),fetch('/api/agent/approvals?limit=100'),
        ]);
        if(!tasksRes.ok||!profilesRes.ok||!approvalsRes.ok){
          throw new Error('HTTP '+[tasksRes,profilesRes,approvalsRes].map(r=>r.status).join('/'));
        }
        const [tasksData,profilesData,approvalsData]=await Promise.all([
          tasksRes.json(),profilesRes.json(),approvalsRes.json(),
        ]);
        if(request!==this.agentLoadRequest)return;
        this.agentTasks=(tasksData&&tasksData.tasks)||[];
        this.agentProfiles=(profilesData&&profilesData.profiles)||[];
        this.agentApprovals=(approvalsData&&approvalsData.approvals)||[];
        if(this.agentForm&&!this.agentProfilesEnabled.some(p=>p.id===this.agentForm.agent_id)){
          this.agentForm.agent_id=this.agentProfilesEnabled.length?this.agentProfilesEnabled[0].id:'';
        }
        this.pruneAgentApprovalRequests();
        if(this.agentSelTask){
          if(this.agentTasks.some(t=>t.task_id===this.agentSelTask))await this.loadAgentTask(this.agentSelTask);
          else { this.agentSelTask=''; this.agentDetail=null; }
        }
      }catch(e){ if(request===this.agentLoadRequest&&!silent)this.agentSetError(this.tr('agentLoadFailed',{error:(e&&e.message)||String(e)})); }
      finally{ if(request===this.agentLoadRequest){ this.agentLoading=false; this.agentFetching=false; } }
    },
    async loadAgentTask(taskId){
      if(!taskId)return false;
      try{
        const res=await fetch('/api/agent/task/'+encodeURIComponent(taskId));
        const data=await res.json().catch(()=>({}));
        if(!res.ok)throw new Error(data.error||('HTTP '+res.status));
        if(this.agentSelTask===taskId)this.agentDetail={task:data.task,events:data.events||[]};
        return true;
      }catch(e){ if(this.agentSelTask===taskId)this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); return false; }
    },
    async selectAgentTask(taskId,{focus=false}={}){
      if(!taskId)return;
      if(this.agentSelTask!==taskId){ this.agentDetail=null; this.agentDepId=''; }
      this.agentSelTask=taskId;
      const loaded=await this.loadAgentTask(taskId);
      if(focus&&loaded)this.$nextTick(()=>{
        if(this.agentSelTask===taskId)document.getElementById('agent-task-title')?.focus();
      });
    },
    async createAgentTask(){
      if(this.agentBusy)return;
      const f=this.agentForm||{}; const title=String(f.title||'').trim();
      if(!title){ this.agentSetError(this.tr('agentNeedTitle')); return; }
      this.agentBusy=true;
      const body={agent_id:f.agent_id||'image',title};
      if(String(f.workflow_id||'').trim())body.workflow_id=String(f.workflow_id).trim();
      if(String(f.input_ref||'').trim())body.input_ref=String(f.input_ref).trim();
      try{
        const r=await this.agentPost('/api/agent/tasks',body);
        if(!r.ok||!r.data.task)throw new Error(r.data.error||('HTTP '+r.status));
        const created=r.data.task;
        this.agentForm.title=''; this.agentForm.input_ref=''; this.agentTitleTouched=false;
        this.agentSetNotice(this.tr('agentCreated'));
        await this.loadAgentData();
        await this.selectAgentTask(created.task_id);
      }catch(e){ this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); }
      finally{ this.agentBusy=false; }
    },
    async transitionAgentTask(taskId, status){
      if(this.agentBusy||!taskId||!status)return;
      this.agentBusy=true;
      try{
        const r=await this.agentPost('/api/agent/task/'+encodeURIComponent(taskId)+'/status',{status});
        if(!r.ok||r.data.ok!==true)throw new Error(r.data.error||('HTTP '+r.status));
        this.agentSetNotice(this.tr('agentTransitionDone',{status:this.agentStatusLabel(status)}));
        await this.loadAgentData();
      }catch(e){ this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); }
      finally{ this.agentBusy=false; }
    },
    async addAgentDependency(){
      const task=this.agentDetail&&this.agentDetail.task;
      const dep=String(this.agentDepId||'').trim();
      if(!task||!dep||this.agentBusy)return;
      this.agentBusy=true;
      try{
        const r=await this.agentPost('/api/agent/task/'+encodeURIComponent(task.task_id)+'/dependencies',{dependency_id:dep});
        if(!r.ok||r.data.ok!==true)throw new Error(r.data.error||('HTTP '+r.status));
        this.agentDepId='';
        await this.loadAgentData();
      }catch(e){ this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); }
      finally{ this.agentBusy=false; }
    },
    buildAgentAdjParams(){
      const a=this.agentAdj||{};
      const params={format:a.format||'png',rotate:Number(a.rotate)||0};
      let changed=params.rotate!==0||!!a.flipH||!!a.flipV||!!a.crop;
      for(const k of AG_SLIDERS){ const v=Number(a[k])||0; params[k]=v; if(v!==0)changed=true; }
      if(a.flipH)params.flipH=true;
      if(a.flipV)params.flipV=true;
      if(a.crop)params.crop=a.crop;
      return changed?params:null;
    },
    async runAgentImageAdjust(){
      if(this.agentBusy||!this.agentImageReady||this.agentPendingRecord)return;
      const params=this.buildAgentAdjParams();
      if(!params){ this.agentSetError(this.tr('agentNoChange')); return; }
      const task=this.agentDetail&&this.agentDetail.task;
      await this.submitAgentAdjust(params,null,task&&task.task_id);
    },
    async submitAgentAdjust(params, approvalId, taskId){
      if(this.agentBusy||!taskId)return;
      this.agentBusy=true; this.agentResult=null;
      const body={params};
      if(approvalId)body.approval_id=approvalId;
      try{
        const r=await this.agentPost('/api/agent/task/'+encodeURIComponent(taskId)+'/execute-image-adjust',body);
        const d=r.data||{};
        if(d.decision==='requires_approval'){
          this.agentApprovalRequests[d.approval_id]={task_id:taskId,params:{...params},expires_at:d.expires_at};
          this.saveAgentApprovalRequests();
          this.agentSetNotice(this.tr('agentApprovalNeeded',{id:d.approval_id,min:5}));
          await this.loadAgentData();
        }else if(d.decision==='executed'){
          const out=(d.result&&d.result.output_ref)||'';
          if(approvalId)delete this.agentApprovalRequests[approvalId];
          this.saveAgentApprovalRequests();
          this.agentResult={output_ref:out,task_id:taskId};
          this.agentSetNotice(this.tr('agentAdjustDone',{path:out}));
          await this.loadAgentData();
        }else{
          this.agentSetError(this.tr('agentActionFailed',{error:d.reason||d.error||('HTTP '+r.status)}));
          await this.loadAgentData();
        }
      }catch(e){ this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); }
      finally{ this.agentBusy=false; }
    },
    async decideAgentApproval(approvalId, decision){
      if(this.agentBusy||!approvalId)return false;
      this.agentBusy=true;
      try{
        const r=await this.agentPost('/api/agent/approval',{approval_id:approvalId,decision});
        if(!r.ok||r.data.ok!==true)throw new Error(r.data.error||('HTTP '+r.status));
        if(decision==='deny'){
          delete this.agentApprovalRequests[approvalId];
          this.saveAgentApprovalRequests();
        }
        this.agentSetNotice(this.tr(decision==='approve'?'agentApprovalApproved':'agentApprovalDenied'));
        await this.loadAgentData();
        return true;
      }catch(e){ this.agentSetError(this.tr('agentActionFailed',{error:(e&&e.message)||String(e)})); return false; }
      finally{ this.agentBusy=false; }
    },
    async approveAndRunPending(approvalId){
      const a=this.agentApprovals.find(record=>record.approval_id===approvalId);
      if(this.agentBusy||this.agentApprovalState(a)!=='pending'||!this.agentApprovalRequest(a))return;
      if(await this.decideAgentApproval(approvalId,'approve'))await this.runPendingApproved(approvalId);
    },
    async runPendingApproved(approvalId){
      const a=this.agentApprovals.find(record=>record.approval_id===approvalId);
      const p=this.agentApprovalRequest(a);
      if(this.agentBusy||this.agentApprovalState(a)!=='approved'||!p)return;
      await this.submitAgentAdjust(p.params,approvalId,p.task_id);
    },
    async reloadAgentData(){
      this.agentError=''; this.agentNotice='';
      await this.loadAgentData();
    },
  };
}
