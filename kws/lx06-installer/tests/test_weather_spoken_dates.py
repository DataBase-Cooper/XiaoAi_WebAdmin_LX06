"""Calendar normalization is independent of a provider and the host timezone."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class SpokenDates(unittest.TestCase):
    def test_explicit_weekday_beats_model_date(self):
        source = (ROOT / 'runtime/doubao/src/dated-query.inc').read_text('utf-8')
        # Isolate the pure date parser. Exercise every possible weekday today.
        data = r"""
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
static int today;
static int weather_date(char d[16], int delta, const char *fmt) {
    if (!strcmp(fmt,"%u")) snprintf(d,16,"%d",today);
    else snprintf(d,16,"2026-12-%02d",13+delta);
    return 0;
}
""" + source[:source.index('static void archive_news')] + r"""
int main(void) {
    const char *q[]={"查询下周二的天气","查一下下个星期二的天气","查询下下周二的天气",
        "下个礼拜二会下雨吗","下个周二","下星期2","查一下下周二","下周2"};
    for(today=1;today<=7;today++){
        int a,b;
        for (unsigned j=0;j<sizeof(q)/sizeof(*q);j++) {
            assert(!requested_dates(q[j],"2026-12-13","2026-12-13",&a,&b));
            assert(a==9-today && b==a);
        }
        assert(!requested_dates("下下周二","","",&a,&b) && a==16-today && b==a);
        assert(!requested_dates("上个礼拜二","","",&a,&b) && a==-5-today && b==a);
        assert(!requested_dates("下周末","","",&a,&b) && a==13-today && b==a+1);
        assert(!requested_dates("天气预报明天","","",&a,&b) && a==1 && b==a);
    }
}
"""
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/'dates'
            subprocess.run(['cc','-x','c','-std=c11','-o',str(exe),'-'],input=data,text=True,check=True)
            subprocess.run([exe],check=True)

if __name__ == '__main__':
    unittest.main()
