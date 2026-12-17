/* LX06_TEST_FIXTURE_ONLY. Patch is applied only to a private TMP copy. */
#include "script-audio-mode.h"
#include <assert.h>
#include <stdio.h>

static struct lx06_script_audio_metadata parse(const char *s) {
    return lx06_script_audio_parse((const unsigned char *)s, strlen(s));
}
int main(void) {
    const char *legacy[] = {"doubao", "grok", "chatgpt"};
    int expected[] = {LX06_PHONE_DOUBAO, LX06_PHONE_GROK, LX06_PHONE_CHATGPT};
    for (int i = 0; i < 3; ++i) {
        char header[160];
        snprintf(header, sizeof(header), "# LX06-AUDIO-MODE: phone-bridge\n# LX06-PHONE-APP: %s\n", legacy[i]);
        struct lx06_script_audio_metadata m = parse(header);
        assert(m.mode == LX06_AUDIO_PHONE_BRIDGE && (int)m.phone_app == expected[i]);
    }
    assert(parse("# unrelated\n").mode == LX06_AUDIO_UNSPECIFIED);
    assert(parse("# LX06-AUDIO-MODE: cloud-e2e\n").mode == LX06_AUDIO_CLOUD_E2E);
    assert(parse("# LX06-AUDIO-MODE: account-text\n").mode == LX06_AUDIO_ACCOUNT_TEXT);
    assert(parse("# LX06-AUDIO-MODE: action\n").mode == LX06_AUDIO_ACTION);
    const char *good[] = {
        "# LX06-AUDIO-MODE: phone-bridge\n# LX06-PHONE-APP: qishui\n",
        "# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n",
        "# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n# LX06-AUDIO-MODE: phone-bridge\n",
        "# LX06-AUDIO-MODE: phone-bridge\n# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n",
        "# LX06-BRIDGE: on\n# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n"
    };
    for (size_t i = 0; i < sizeof(good)/sizeof(*good); ++i) {
        struct lx06_script_audio_metadata m = parse(good[i]);
        assert(m.mode == LX06_AUDIO_PHONE_BRIDGE && m.phone_app == LX06_PHONE_QISHUI);
    }
    const char *bad[] = {
        "# LX06-BRIDGE: on\n",
        "# LX06-BRIDGE: off\n# LX06-PHONE-APP: qishui\n",
        "# LX06-BRIDGE: on\n# LX06-AUDIO-MODE: cloud-e2e\n# LX06-PHONE-APP: qishui\n",
        "# LX06-AUDIO-MODE: account-text\n# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n",
        "# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n# LX06-PHONE-APP: doubao\n",
        "# LX06-BRIDGE: on", /* declaration cut before newline */
        "# LX06-AUDIO-MODE: phone-bridge\n# LX06-PHONE-APP: qishui"
    };
    for (size_t i = 0; i < sizeof(bad)/sizeof(*bad); ++i)
        assert(parse(bad[i]).mode == LX06_AUDIO_INVALID);
    struct lx06_script_audio_metadata multi=parse("# LX06-BRIDGE: on\n# LX06-PHONE-APPS: doubao,qishui\n");
    assert(multi.mode==LX06_AUDIO_PHONE_BRIDGE && multi.phone_app==LX06_PHONE_MULTIPLE);
    struct lx06_script_audio_metadata generic=parse("# LX06-BRIDGE: on\n# LX06-PHONE-APPS: amap\n");
    assert(generic.mode==LX06_AUDIO_PHONE_BRIDGE && generic.phone_app==LX06_PHONE_OTHER);
    assert(parse("# LX06-BRIDGE: on\n# LX06-PHONE-APPS: qishui\n# LX06-PHONE-PORT: @@PORT@@\n").mode==LX06_AUDIO_PHONE_BRIDGE);
    assert(parse("# LX06-AUDIO-MODE: unknown\n").mode==LX06_AUDIO_INVALID);
    /* A body comment cannot opt an ordinary script into bridge handling. */
    assert(parse("#!/bin/sh\nexit 2\n# LX06-BRIDGE: on\n# LX06-PHONE-APP: qishui\n").mode==LX06_AUDIO_UNSPECIFIED);
    puts("isolated C metadata: unique cfg, legacy, multi-App, placeholder and body boundary passed");
    return 0;
}
