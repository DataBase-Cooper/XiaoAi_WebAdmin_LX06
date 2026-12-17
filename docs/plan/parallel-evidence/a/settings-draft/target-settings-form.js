/* LX06_TEST_FIXTURE_ONLY. Existing recognition + CTL editors, one transaction. */
(function (scope) {
  'use strict';
  const recognition=typeof module==='object' && module.exports ? require('./recognition-form.js') : scope.LX06RecognitionFormDraft;
  const ctl=typeof module==='object' && module.exports ? require('./ctl-form.js') : scope.LX06CtlFormDraft;
  const copy=structuredClone;

  function compose({fixtureOnly,service,codec,jointObservation=false,hasExternalChanges=()=>false,changed=()=>{}}, makeRecognition, makeCtl) {
    if (fixtureOnly!==true) throw Error('fixture_only');
    let closed=false, syncing=false, epoch=0, prepared=null, candidate=null;
    let main, child, mainGeneration=-1, childGeneration=-1, installed=null;
    function invalidate() {epoch++;prepared=null;child.controller.setManagedReport(null);}
    const companion=makeCtl({fixtureOnly:true,managed:true,codec,service:{},changed:s=>{
      if (!syncing && s.generation!==childGeneration) {
        childGeneration=s.generation;
        if (main) {invalidate();main.controller.companionChanged();}
      }
    }});
    child=companion;
    function stage(raw) {
      if (closed) throw Error('closed');
      if (!raw?.ctl) throw Error('view');
      child.controller.checkManagedView(raw.ctl);
      candidate={revision:raw.revision,ctl:copy(raw.ctl)};
      return raw;
    }
    async function request(body) {
      const ticket=epoch;
      const addition=await child.controller.draftRequest();
      if (closed || ticket!==epoch) throw Error('stale_draft');
      const hasCtl=addition.action === 'ctl-restore' ? addition.body.keys.length : Object.keys(addition.body.values).length;
      return {...copy(body),...(hasCtl ? {ctl:addition} : {})};
    }
    const combined={
      load:async()=>stage(copy(await service.load())),
      review:async body=>{
        prepared=null;
        const ticket=epoch, full=await request(body);
        const result=copy(await service.review(copy(full)));
        if (closed || ticket!==epoch) throw Error('stale_review');
        prepared={key:JSON.stringify(body),body:full};
        child.controller.setManagedReport(result);
        return result;
      },
      writeObserved:async body=>{
        if (closed || !prepared || prepared.key!==JSON.stringify(body)) throw Error('unprepared');
        const full=prepared.body;prepared=null;
        const result=copy(await service.writeObserved(copy(full)));
        if (closed) throw Error('closed');
        if (result?.review) child.controller.setManagedReport(result.review);
        if (result?.rc===0) stage(result.view);
        return result;
      },
      readback:async()=>{
        prepared=null;candidate=null;
        const result=copy(await service.readback());stage(result.view);return result;
      },
      adoptReadback:body=>service.adoptReadback(copy(body))
    };
    main=makeRecognition({fixtureOnly:true,service:combined,explicitReadback:true,jointObservation,
      hasCompanionChanges:()=>child.controller.snapshot().dirty || hasExternalChanges(),
      changed:s=>{
        if (closed) return;
        let installedNow=false;
        if (s.generation!==mainGeneration) {mainGeneration=s.generation;invalidate();}
        if (s.view && s.view.revision!==installed && candidate?.revision===s.view.revision) {
          syncing=true;
          try {
            child.controller.installManaged(candidate.ctl);
            childGeneration=child.controller.snapshot().generation;
            installed=s.view.revision;candidate=null;
            installedNow=true;
            child.render?.();
          } finally {syncing=false;}
        }
        child.controller.setManagedBlocked(s.busy || s.uncertain || s.readbackRequired || !s.view);
        if (installedNow && main) main.controller.companionChanged(false);
        else changed(s);
      }});
    const controller={recognition:main.controller,ctl:child.controller,
      snapshot:()=>({recognition:main.controller.snapshot(),ctl:child.controller.snapshot()}),
      load:()=>main.load(),preview:()=>main.controller.preview(),save:()=>main.controller.save(),
      readCurrent:()=>main.controller.readCurrent(),adoptReadback:()=>main.controller.adoptReadback(),
      dispose:()=>{closed=true;epoch++;prepared=candidate=null;main.dispose();child.dispose();}};
    return {controller,load:controller.load,dispose:controller.dispose};
  }
  function createController(options) {
    const wrap=module=>settings=>{
      const controller=module.createController(settings);
      return {controller,load:()=>controller.load(),dispose:()=>controller.dispose()};
    };
    return compose(options,wrap(recognition),wrap(ctl)).controller;
  }
  function mount({root,document:doc,...options}) {
    const top=doc.createElement('div'), bottom=doc.createElement('div');root.replaceChildren(top,bottom);
    return compose(options,
      settings=>recognition.mount({...settings,root:top,document:doc}),
      settings=>ctl.mount({...settings,root:bottom,document:doc}));
  }
  const exported={createController,mount};
  if (typeof module==='object' && module.exports) module.exports=exported;
  else scope.LX06TargetSettingsFormDraft=exported;
})(globalThis);
