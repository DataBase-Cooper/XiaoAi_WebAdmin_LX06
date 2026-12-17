"""Feed deterministic pages to the production news parser without network traffic."""
import subprocess
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / 'runtime/doubao/src'

FIXTURE = r'''
#include "web_tool.c"
#include <assert.h>

int main(void) {
    char today[16], yesterday[16], subject[128], page[8192];
    assert(!weather_date(today,0,"%Y-%m-%d"));
    assert(!weather_date(yesterday,-1,"%Y-%m-%d"));
    const char *forms[]={"给我介绍一下甘肃地震的新闻","帮我搜索甘肃地震的新闻。","甘肃地震最新消息",
                         "请问今天有没有关于甘肃地震的最新消息？",
                         "帮我查一下甘肃最新的地震的新闻","帮我查一下甘肃的地震的新闻",
                         "帮我查一下甘肃地震的新闻","帮我查一下甘肃的最新地震新闻。",
                         "甘肃刚刚发生的地震的相关新闻","甘肃 最新的 地震的新闻",NULL};
    for(int i=0;forms[i];i++){
        strcpy(subject,forms[i]);
        news_subject(subject);
        assert(!strcmp(subject,"甘肃地震"));
    }
    char other[128]="介绍一下台湾的台风的新闻";
    news_subject(other);assert(!strcmp(other,"台湾台风"));
    strcpy(other,"美的集团的最新消息");
    news_subject(other);assert(!strcmp(other,"美的集团"));
    strcpy(other,"我的世界新闻");
    news_subject(other);assert(!strcmp(other,"我的世界"));
    strcpy(other,"的士司机的新闻");
    news_subject(other);assert(!strcmp(other,"的士司机"));
    assert(news_related(subject,"甘肃会宁发生5.8级地震",""));
    assert(!news_related(subject,"甘肃气温下降","无关内容"));
    assert(!news_related(subject,"其他地区发生地震","无关内容"));
    assert(!news_related("甘肃地震","甘肃地质调查","无关内容"));
    assert(!pick_sina_lid("国际空间站") && pick_sina_lid("国际"));
    static const char block[]="<a id=\"web_content_0\">%s</a>"
      "<p class=\"bre\">当地发布了相关通报，正在开展现场排查工作。</p>"
      "<span>发布时间：%s %02d:00:00</span>";
    static const char *titles[]={"<font>甘肃</font>会宁地震消息","甘肃地震发布会","甘肃地震发布会","甘肃地震旧闻","四川发生地震"};
    page[0]=0;
    for(int i=0;i<5;i++) {
        size_t n=strlen(page);
        snprintf(page+n,sizeof(page)-n,block,titles[i],yesterday,8+i);
        char *p=strstr(page+n,"当地");if(i>0 && i<3)memcpy(p,"本地",6);
    }
    struct news_list list={.first=0,.last=0};
    news_collect(&list,subject,page,0);
    assert(list.count==0);
    list.first=-1;
    news_collect(&list,subject,page,0);
    assert(list.count==2 && !strcmp(list.items[0].title,"甘肃地震发布会"));
    assert(!strcmp(list.items[0].source,"央视网"));
    assert(news_stamp("invalid",1,-1,0)==-1);
    char local[64],gmt[80];
    snprintf(local,sizeof local,"%s 08:15:00",yesterday);
    struct tm tm;
    time_t t=time(NULL)+8*3600-86400;
    assert(gmtime_r(&t,&tm));
    strftime(gmt,sizeof gmt,"%a, %d %b %Y 00:15:00 GMT",&tm);
    assert(news_stamp(gmt,1,-1,0)==news_stamp(local,0,-1,0));
    snprintf(page,sizeof page,"<item><title>甘肃地震通报</title>"
        "<description>当地正在开展现场排查工作。第二句话。</description>"
        "<pubDate>%s</pubDate><News:Source>测试媒体 on MSN</News:Source></item>",gmt);
    for(int src=1;src<=2;src++){
        list.count=0;
        news_collect(&list,subject,page,src);
        assert(list.count==1);
        assert(!strcmp(list.items[0].source,src==1?"中国新闻网":"测试媒体"));
        assert(!strstr(list.items[0].summary,"第二句话"));
    }
    return 0;
}
'''


class TopicNews(unittest.TestCase):
    def test_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "test.c"
            fixture.write_text(FIXTURE)
            subprocess.run(["gcc", "-std=c11", "-I", SRC, fixture, SRC/"json.c",
                            "-ldl", "-lpthread", "-o", Path(tmp)/"check"],check=True)
            subprocess.run([Path(tmp)/"check"],cwd=tmp,check=True)


if __name__ == "__main__":
    unittest.main()
