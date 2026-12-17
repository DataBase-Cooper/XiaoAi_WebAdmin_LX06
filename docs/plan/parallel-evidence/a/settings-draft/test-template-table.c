/* Private runner includes plan-derived candidates.generated.h from TMP.
 * No runtime script, file/IPC/HTTP registration or second matching engine. */
#ifndef LX06_REV11_TEMPLATE_FIXTURE
#error "revision11 runner is fixture-only"
#endif
#include "template-matcher.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "candidates.generated.h"

int main(void) {
    struct lx06_match_result result;
    struct lx06_match_candidate duplicate[560];
    assert(sizeof(channel)/sizeof(channel[0])==280);
    assert(sizeof(control)/sizeof(control[0])==292);
    memcpy(duplicate,channel,sizeof(channel));
    memcpy(duplicate+280,channel,sizeof(channel));
    for(int i=280;i<560;i++) duplicate[i].script="other.sh";
    for(int n=0;n<200;n++) {
        assert(!lx06_template_match("点播晴天",channel,280,&result));
        assert(result.kind==LX06_MATCH_TEMPLATE&&result.index==223&&result.var_count==1);
        assert(!strcmp(result.vars[0].name,"query")&&!strcmp(result.vars[0].value,"晴天"));
        assert(!lx06_template_match("点播歌曲",channel,280,&result));
        assert(result.kind==LX06_MATCH_EXACT&&result.index==279&&!result.var_count);
        assert(!lx06_template_match("点播歌曲",control,292,&result));
        assert(result.kind==LX06_MATCH_EXACT&&!result.var_count);
        assert(!lx06_template_match("点播晴天",duplicate,560,&result));
        assert(result.kind==LX06_MATCH_REJECT&&result.index==-1&&!result.var_count);
        assert(!lx06_template_match("点播歌曲",duplicate,560,&result));
        assert(result.kind==LX06_MATCH_AMBIGUOUS&&result.index==-1&&!result.var_count);
    }
    printf("1000 full-candidate matches; candidate=%zu result=%zu\n",
           sizeof(channel[0]),sizeof(result));
    return 0;
}
