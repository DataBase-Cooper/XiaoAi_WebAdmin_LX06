/* Synthetic accessors only, no production registration. */
int rkh_test_arm(void) {return rkh_arm();}
int rkh_test_active(void) {return !!rkh_active;}
int rkh_test_busy(void) {return rkh_active&&rkh_active->checking;}
int rkh_test_loaded(void) {
    if(!rec_unbind_active) return -1;
    struct ctl_owner_edit *o=&rec_unbind_active->owner;
    return o->compare_loaded->record_ready&&o->compare_loaded->record_present==1&&
        !strcmp(o->current,o->compare_loaded->record)&&!strcmp(o->current,o->committed_record);
}
#include "test-extension-intent-handoff-native.inc"
