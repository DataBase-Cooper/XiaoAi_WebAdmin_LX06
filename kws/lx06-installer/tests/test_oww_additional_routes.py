"""Verify extended wake-word routes without touching installed configuration."""
from pathlib import Path
import subprocess
import tempfile
import unittest


HOOKS = Path(__file__).resolve().parents[1] / 'hooks/wakeword'
PROBE = r'''
#define _GNU_SOURCE
#include <assert.h>
#include "openwakeword/routes.h"

int main(void) {
    struct oww_routes routes;
    int thresholds[OWW_MODELS];
    oww_read_routes(&routes);
    oww_read_thresholds(thresholds);
    unsigned near=oww_read_near_mask(), active=oww_enabled_mask();
    assert(OWW_MODELS==11);
    assert(!strcmp(oww_label(OWW_HEY_NOVA),"hey_nova"));
    assert(!oww_model_active(2));
    assert(!(active&(1u<<2)) && !(active&(1u<<OWW_HEY_GROK)));
    assert(!strcmp(routes.target[0],"official") && thresholds[0]==46);
    assert(!strcmp(routes.target[OWW_HEY_GROK],"official") && thresholds[OWW_HEY_GROK]==61);
    assert(!strcmp(routes.target[OWW_HAIBAO],"script:custom.sh"));
    assert(!(near&(1u<<OWW_HEY_GROK)) && (near&(1u<<OWW_HAIBAO)));
    assert(!strcmp(routes.target[OWW_HEY_NOVA],"disabled"));
    assert(!strcmp(routes.target[OWW_NIHAO_GUANJIA],"disabled"));
    assert(oww_near_supported(OWW_NIHAO_GUANJIA));
    assert(!oww_model_active(OWW_RETIRED_SLOT_6) && !oww_model_active(OWW_RETIRED_SLOT_8));
    FILE *f=fopen(OWW_ROUTE_DIR "/" OWW_ADDITIONAL_ROUTE_FILE,"w");
    assert(f && fputs("official\ndisabled\nofficial\ndisabled\ndisabled\n",f)>=0 && !fclose(f));
    f=fopen(OWW_ROUTE_DIR "/" OWW_ADDITIONAL_NEAR_FILE,"w");
    assert(f && fputs("10011\n",f)>=0 && !fclose(f));
    near=oww_read_near_mask();
    active=oww_enabled_mask();
    assert((near&(1u<<OWW_HEY_NOVA)) && !(near&(1u<<OWW_RETIRED_SLOT_8)));
    assert(!(active&(1u<<OWW_RETIRED_SLOT_6)) && !(active&(1u<<OWW_RETIRED_SLOT_8)));
    assert(!(active&(1u<<OWW_HEY_NOVA)) && !(active&(1u<<2)));
}
'''


class AdditionalWakeRoutes(unittest.TestCase):
    def test_original_settings_and_new_defaults(self):
        with tempfile.TemporaryDirectory(prefix='lx06-wake-routes-') as temp:
            path = Path(temp)
            (path/'openwakeword-routes').write_text('official\ndisabled\nofficial\ndisabled\n')
            (path/'openwakeword-thresholds').write_text('46\n36\n48\n46\n')
            (path/'openwakeword-extra-routes').write_text('official\nscript:custom.sh\n')
            (path/'openwakeword-extra-thresholds').write_text('61\n45\n')
            (path/'openwakeword-extra-near').write_text('01\n')
            source = path/'verify.c'
            source.write_text(PROBE)
            dest = path/'verify'
            subprocess.run(['gcc','-Wall','-Wextra','-Werror','-I',HOOKS,'-DOWW_NIHAO',
                            '-DLX06_OWW_ROM_ONLY','-DLX06_OWW_EXTRA','-DLX06_OWW_EXTENDED',
                            '-DLX06_OWW_EXTRA_VERIFIERS',f'-DOWW_ROUTE_DIR="{path}"',
                            source,'-o',dest],check=True,timeout=10)
            subprocess.run([dest],check=True,timeout=3)


if __name__=='__main__':
    unittest.main()

