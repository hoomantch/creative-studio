/* ext/home.js — screen extension for the home screen (unit work area).
   Convention: keep function homeExt(I18N); add i18n keys via Object.assign(I18N.id, {...})
   and Object.assign(I18N.en, {...}); return the screen's extra state/getters/methods object.
   Build: python scripts\build_ui.py  (then python scripts\gen_ui_css.py if utility tokens changed) */
function homeExt(I18N){
  Object.assign(I18N.id,{
    chipUploadImg:'Unggah gambar',
    dashResHint:'Resolusi target untuk job gambar — klik untuk ganti',
  });
  Object.assign(I18N.en,{
    chipUploadImg:'Upload image',
    dashResHint:'Target resolution for image jobs — click to change',
  });
  return {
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
  };
}