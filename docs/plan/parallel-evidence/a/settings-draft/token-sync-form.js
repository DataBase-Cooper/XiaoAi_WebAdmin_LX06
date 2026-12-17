/* A22 HOST FIXTURE ONLY. Original HTTP operation shapes, no saved secrets or
 * automatic replays. Mounting/product settings composition remains pending. */
'use strict';
class TokenSyncForm {
  constructor(request) { this.request=request;this.revision=null;this.busy=false;this.result=null; }
  async readback() {
    if(this.busy)throw Error('busy');this.busy=true;this.revision=null;
    try {
      const observed=await this.request(3,{});
      await this.request(4,{revision:observed.view.revision});
      this.revision=observed.view.revision;return observed.view;
    } finally {this.busy=false;}
  }
  async save(values) {
    if(this.busy||!this.revision)throw Error('readback_required');
    this.busy=true;const revision=this.revision;this.revision=null;
    try {
      const review=await this.request(1,{revision,values});
      this.result=await this.request(2,{approval:review.approval});
      return this.result;
    } catch(e) {
      this.result={saved:'unconfirmed',sync:'unconfirmed'};throw e;
    } finally {this.busy=false;}
  }
}
if(typeof module!=='undefined')module.exports={TokenSyncForm};
