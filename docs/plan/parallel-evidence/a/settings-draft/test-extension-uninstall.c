/* Synthetic responsibility owner only; no device/process or script action. */
static int rkn_test_mode,rkn_test_checks;
static int rkn_test_owner(void *ctx) {
    (void)ctx;rkn_test_checks++;
    if(rkn_test_mode==2) (void)rkn_checkpoint();
    return rkn_test_mode==1?-1:0;
}
void rkn_test_config(int mode) {rkn_test_mode=mode;rkn_test_checks=0;}
int rkn_test_active(void) {return !!rkn_active+!!rkn_options+!!rkm_active+!!rhn_active;}
int rkn_test_count(void) {return rkn_test_checks;}
int rkn_test_pending(int version,char out[CFG_BYTES+1]) {
    struct rkd_intent intent;rki_test_sample(&intent);
    if(version==1) return rki_encode(&intent,out);
    struct rkj_record record={.intent=intent};rkj_test_sample_job(&intent,&record.job);
    return rkj_encode(&record,out);
}
