import { useEffect, useMemo, useState } from 'react'
import { Building2, CheckCircle2, Copy, ExternalLink, Image, Save, UploadCloud } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { resources } from '../lib/api'
import PageHeader from '../components/PageHeader'

const defaults = { name:'Mi Tienda',legalName:'',slogan:'',slug:'',logoUrl:'',logoUrlExternal:'',email:'',taxId:'',phone:'',whatsapp:'',address:'',currency:'USD',taxLabel:'IVA',taxRate:0,accentColor:'#6366f1',catalogPublic:true }

export default function Settings(){
  const {store,reloadStore}=useAuth()
  const [form,setForm]=useState(defaults),[status,setStatus]=useState(''),[error,setError]=useState(''),[saving,setSaving]=useState(false),[pendingLogo,setPendingLogo]=useState(null),[preview,setPreview]=useState('')
  useEffect(()=>{ const next={...defaults,...(store||{})}; setForm(next); setPreview(next.logoUrl||'') },[store])
  useEffect(()=>()=>{ if(preview?.startsWith('blob:')) URL.revokeObjectURL(preview) },[preview])
  const catalogUrl=useMemo(()=>`${window.location.origin}/catalogo/${form.slug||store?.slug||''}`,[form.slug,store?.slug])

  function chooseLogo(file){
    setError(''); if(!file)return
    if(!file.type.startsWith('image/'))return setError('Selecciona un archivo de imagen válido.')
    if(file.size>5*1024*1024)return setError('El logo no debe superar 5 MB.')
    setPendingLogo(file); setPreview(URL.createObjectURL(file)); setStatus('Logo listo. Guarda los cambios para subirlo a Django.')
  }

  async function save(e){
    e.preventDefault();setSaving(true);setError('');setStatus('Guardando…')
    try{
      const fd=new FormData()
      const values={name:form.name||'Mi Tienda',legalName:form.legalName||'',slogan:form.slogan||'',slug:form.slug||'',logoUrlExternal:form.logoUrlExternal||'',email:form.email||'',taxId:form.taxId||'',phone:form.phone||'',whatsapp:(form.whatsapp||'').replace(/\D/g,''),address:form.address||'',currency:form.currency||'USD',taxLabel:form.taxLabel||'IVA',taxRate:Number(form.taxRate||0),accentColor:form.accentColor||'#6366f1',catalogPublic:Boolean(form.catalogPublic)}
      Object.entries(values).forEach(([k,v])=>fd.append(k,String(v)))
      if(pendingLogo)fd.append('logoFile',pendingLogo)
      await resources.update('store','current',fd,true)
      const updated=await reloadStore(); setForm({...defaults,...updated}); setPreview(updated.logoUrl||''); setPendingLogo(null);setStatus('Configuración guardada correctamente.')
    }catch(err){setStatus('');setError(`No se pudo guardar: ${err.message}`)}finally{setSaving(false)}
  }

  const effectiveLogo=preview || form.logoUrlExternal || form.logoUrl || ''
  return <>
    <PageHeader title="Configuración de la tienda" subtitle="Todos estos datos ahora se guardan en Django y se reutilizan en catálogo, documentos, POS y marketing."/>
    <div className="settings-layout">
      <section className="card brand-preview-card" style={{'--store-accent':form.accentColor||'#6366f1'}}><div className="brand-preview-cover"/><div className="brand-preview-logo">{effectiveLogo?<img src={effectiveLogo} alt="Logo"/>:<Building2 size={34}/>}</div><h2>{form.name||'Mi Tienda'}</h2><p>{form.slogan||'Tu negocio, tu identidad.'}</p><div className="brand-preview-meta"><span>{form.phone||'Teléfono'}</span><span>{form.address||'Dirección'}</span></div></section>
      <form className="card form-grid settings-form" onSubmit={save}>
        <div className="span-2 settings-section-title"><strong>Identidad del negocio</strong><small>La información queda asociada al usuario autenticado en Django.</small></div>
        <label>Nombre de la tienda<input required value={form.name||''} onChange={e=>setForm({...form,name:e.target.value})}/></label><label>Razón social / nombre legal<input value={form.legalName||''} onChange={e=>setForm({...form,legalName:e.target.value})}/></label><label className="span-2">Eslogan<input value={form.slogan||''} onChange={e=>setForm({...form,slogan:e.target.value})}/></label>
        <div className="span-2 logo-uploader"><div className="logo-uploader-preview">{effectiveLogo?<img src={effectiveLogo} alt="Vista previa"/>:<Image size={30}/>}</div><div className="logo-uploader-copy"><strong>Logo de la tienda</strong><small>PNG/JPG/WebP. El archivo se guarda en <code>backend/media/</code> mediante Django.</small><div className="button-row"><label className="btn ghost upload-label"><UploadCloud size={17}/>Subir logo<input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={e=>chooseLogo(e.target.files?.[0])}/></label></div></div></div>
        <label className="span-2">O usa una URL externa<input placeholder="https://.../logo.png" value={form.logoUrlExternal||''} onChange={e=>{setForm({...form,logoUrlExternal:e.target.value});if(!pendingLogo)setPreview(e.target.value)}}/></label>
        <div className="span-2 settings-section-title"><strong>Contacto y facturación</strong></div>
        <label>Correo del negocio<input type="email" value={form.email||''} onChange={e=>setForm({...form,email:e.target.value})}/></label><label>RUC / identificación fiscal<input value={form.taxId||''} onChange={e=>setForm({...form,taxId:e.target.value})}/></label><label>Teléfono<input value={form.phone||''} onChange={e=>setForm({...form,phone:e.target.value})}/></label><label>WhatsApp<input value={form.whatsapp||''} onChange={e=>setForm({...form,whatsapp:e.target.value.replace(/\D/g,'')})}/></label><label className="span-2">Dirección<input value={form.address||''} onChange={e=>setForm({...form,address:e.target.value})}/></label>
        <div className="span-2 settings-section-title"><strong>Operación y catálogo</strong></div>
        <label>Moneda<select value={form.currency||'USD'} onChange={e=>setForm({...form,currency:e.target.value})}><option>USD</option><option>NIO</option><option>EUR</option><option>MXN</option><option>COP</option></select></label><label>Color principal<input type="color" value={form.accentColor||'#6366f1'} onChange={e=>setForm({...form,accentColor:e.target.value})}/></label><label>Nombre del impuesto<input value={form.taxLabel||'IVA'} onChange={e=>setForm({...form,taxLabel:e.target.value})}/></label><label>Impuesto (%)<input type="number" step="0.01" min="0" value={form.taxRate??0} onChange={e=>setForm({...form,taxRate:e.target.value})}/></label><label className="span-2">Slug del catálogo<input value={form.slug||''} onChange={e=>setForm({...form,slug:e.target.value})}/></label><label className="check span-2"><input type="checkbox" checked={Boolean(form.catalogPublic)} onChange={e=>setForm({...form,catalogPublic:e.target.checked})}/> Catálogo público habilitado</label>
        <div className="span-2"><div className="share-box"><span>{catalogUrl}</span><button type="button" className="btn ghost" onClick={()=>navigator.clipboard.writeText(catalogUrl)}><Copy size={17}/> Copiar</button><a className="btn ghost" href={catalogUrl} target="_blank" rel="noreferrer"><ExternalLink size={17}/> Abrir</a></div></div>
        {error&&<div className="span-2 alert error">{error}</div>}{status&&<div className="span-2 alert success"><CheckCircle2 size={16}/>{status}</div>}
        <div className="span-2 form-footer"><button className="btn primary" disabled={saving}><Save size={18}/>{saving?'Guardando…':'Guardar cambios'}</button></div>
      </form>
    </div>
  </>
}
