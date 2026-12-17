#ifndef LX06_EXTENSION_RESERVED_SCHEMA_FIXTURE
#error "reserved schema native tests are fixture-only"
#endif
#define _GNU_SOURCE
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmisleading-indentation"
#include "reserved-app-extension.generated.h"
#pragma GCC diagnostic pop
#include <assert.h>

static struct ext_schema schema;
static int parse(const char *name,int dynamic) {
    memset(&schema,0,sizeof(schema));
    int n=snprintf(schema.json,sizeof(schema.json),
        "{\"version\":1,\"title\":\"Synthetic\",\"fields\":[{\"name\":\"%s\","
        "\"label\":\"Field\",\"type\":\"%s\"%s}],\"actions\":[{\"id\":\"save\","
        "\"label\":\"Save\",\"fields\":[]}]}",name,
        dynamic?"select":"text",dynamic?",\"dynamic\":true,\"options\":[]":"");
    assert(n>0&&(size_t)n<sizeof(schema.json));
    return ext_parse(&schema);
}
int main(void) {
    const char *blocked[]={"lx06_ctl_v1","lx06_extension_intent_v1",
        "lx06_\\u0063tl_v1","lx06_extension_\\u0069ntent_v1"};
    const char *allowed[]={"lx06_ctl_v10","lx06_extension_intent_v10",
        "LX06_extension_intent_v1","lx06_extension_intent","model"};
    int rejected=0,accepted=0;
    for(int cycle=0;cycle<100;cycle++) for(int dynamic=0;dynamic<2;dynamic++) {
        for(size_t i=0;i<sizeof(blocked)/sizeof(*blocked);i++) {
            assert(parse(blocked[i],dynamic)==-1);rejected++;
        }
        for(size_t i=0;i<sizeof(allowed)/sizeof(*allowed);i++) {
            assert(parse(allowed[i],dynamic)==1);accepted++;
        }
    }
    printf("reserved_schema_native=1 rejected=%d accepted=%d parser=original\n",rejected,accepted);
    return 0;
}
