/* HOST ONLY A30 mount INSIDE the mechanically extracted original modal.
 * Uses the existing complete recognition/CTL form and original extension API.
 * No product registration. No secrets in state, messages or public readback. */
(function(scope) {
  'use strict';
  const forms=typeof module==='object'&&module.exports?require('./target-settings-form.js'):scope.LX06TargetSettingsFormDraft;
  const keys=new Set(['host','port','ca_file','spki','token','phone_allowlist','speaker_allowlist']);
  function mount({fixtureOnly,root,document,api,name,inputs,dirty,schema,feedback}) {
    if(fixtureOnly!==true)throw Error('fixture_only');
    // Original modal registries are reused by the next dialog. Retain ONLY
    // this mount's elements, so a late finally cannot clear new input fields.
    inputs=new Map(inputs);
    let closed=false,busy=false;
    const call=async(action,body)=>{
      if(closed)throw Error('closed');
      const result=await api('/api/apps/extension/action',{name,action,values:{edit:JSON.stringify(body)}});
      if(closed||!result?.ok)throw Error('entry_unavailable');
      return result;
    };
    const connection=()=>{
      const out=Object.create(null);
      for(const key of keys)if(dirty.has(key)) {
        const input=inputs.get(key),field=schema.fields.find(f=>f.name===key);
        if(!input||!field||!input.reportValidity())throw Error('invalid_input');
        if(field.maxBytes&&new TextEncoder().encode(input.value).length>field.maxBytes)throw Error('invalid_input');
        if(key==='token'&&(!input.value||input.value==='@@TOKEN@@'))continue;
        out[key]=input.value;
      }
      return out;
    };
    const service={load:()=>call('entry_load',{}),readback:()=>call('entry_readback',{}),
      adoptReadback:async r=>{
        const result=await call('entry_adopt',r);
        for(const key of keys){dirty.delete(key);if(inputs.has(key))inputs.get(key).value='';}
        return result;
      },
      review:r=>call('entry_review',{...r,connection:connection()}),
      writeObserved:async r=>{
        try {
          // The complete form freezes this request after review. This same
          // immutable dirty projection is used for the unique write attempt.
          const result=await call('save',r);
          const messages={caps_ready:'已保存，同步校验通过',token_invalid:'token 已失效，请在手机管理 App 复制新 token 后点『同步 token』',
            failed:'已保存，同步未通过，请核对连接',unconfirmed:'已保存，同步未确认，请读取当前状态'};
          if(!closed)feedback(messages[result.sync]||'保存未确认，请读取当前状态',
            result.rc===0&&result.sync==='caps_ready'?'ready':'error');
          return result;
        } catch(e) {if(!closed)feedback('保存结果未知，请读取当前状态','error');throw e;}
        finally {for(const key of keys)if(schema.fields.find(f=>f.name===key)?.type==='password'&&inputs.has(key))inputs.get(key).value='';}
      }};
    // Freeze the connection into the SAME request stored by the existing
    // composer, rather than capturing it again after an asynchronous preview.
    let prepared=null;
    service.review=async r=>{
      const values=connection();prepared=null;
      const result=await call('entry_review',{...r,connection:values});
      prepared={key:JSON.stringify(r),connection:structuredClone(values)};return result;
    };
    const write=service.writeObserved;
    service.writeObserved=r=>{
      if(!prepared||prepared.key!==JSON.stringify(r))throw Error('unprepared');
      const held=prepared;prepared=null;return write({...r,connection:held.connection});
    };
    const mounted=forms.mount({fixtureOnly:true,jointObservation:true,root,document,service,
      codec:{encodeRow:async row=>(await call('entry_encode',row)).row},
      hasExternalChanges:()=>Array.from(dirty).some(k=>keys.has(k)),
      changed:s=>{for(const key of keys)if(inputs.has(key))inputs.get(key).disabled=
        s.busy||s.uncertain||s.readbackRequired||!s.view;}});
    for(const key of keys) {
      const input=inputs.get(key);if(!input)continue;
      const edited=()=>{
        prepared=null;
        if(!closed&&!input.disabled)mounted.controller.recognition.companionChanged();
      };
      input.addEventListener('input',edited);input.addEventListener('change',edited);
    }
    return {controller:mounted.controller,
      load:()=>mounted.load(),
      execute:async(action,automatic)=>{
        if(closed||busy||automatic||action.id!=='save')return false;
        busy=true;
        try{return await mounted.controller.save();}finally{busy=false;}
      },dispose:()=>{
        closed=true;prepared=null;
        for(const key of keys)if(schema.fields.find(f=>f.name===key)?.type==='password'&&inputs.has(key))inputs.get(key).value='';
        mounted.dispose();
      }};
  }
  const exported={mount};
  if(typeof module==='object'&&module.exports)module.exports=exported;else scope.LX06TokenEntryDraft=exported;
})(globalThis);
