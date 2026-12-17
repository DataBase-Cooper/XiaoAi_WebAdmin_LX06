"""Exercise both native ASR routers without connections or real device actions."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
XZ = ROOT.parent / "scratch/xz-client-rewrite/src"
DB = ROOT / "runtime/doubao/src"

XZ_TEST = r'''
#include "home_mcp.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int xz_ws_send_text(xz_ws *ws, const char *text) { return 0; }
int main(int argc, char **argv) {
    xz_home_mcp state={0};
    xz_ws ws={.fd=-1};
    xz_local_mcp_configure(&state,"[{\"fields\":{\"script\":\"mijia_mcp.sh\"}}]");
    if(!xz_local_home_binding(&state,argv[1])){puts("none");return 0;}
    const char *tool=xz_early_direct(&state,&ws,argv[1],1000);
    if(tool){
        assert(!strcmp(tool,"self.smart_home.control"));
        assert(!xz_early_direct(&state,&ws,argv[1],1010));
        puts("early");
    }else{
        assert(xz_home_mcp_voice(&state,&ws,argv[1],1100)==1);
        puts("primary");
    }
    assert(state.worker_starts==1);
    xz_home_mcp_close(&state);
    return 0;
}
'''
DB_TEST = r'''
#include "web_tool.h"
#include <stdio.h>
int main(int argc,char **argv){
    const char *tool=db_local_intent("[\"mijia_mcp.sh\"]",argv[1]);
    puts(tool?tool:"none");
    return 0;
}
'''


class LocalBindings(unittest.TestCase):
    def test_routing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = ROOT / "runtime/model-adapter/mijia_mcp.sh"
            (root/"mijia_mcp.sh").write_text(source.read_text().split("# LX06-EXTENSION-BEGIN")[0] +
                                             "echo '{\"code\":0,\"message\":\"模拟受理\"}'\n")
            (root/"xz.c").write_text(XZ_TEST)
            (root/"db.c").write_text(DB_TEST)
            flags = ["gcc","-std=c11","-D_POSIX_C_SOURCE=200809L","-O2",'-DLX06_ROUTE_DIR="."']
            sp.run(flags + ["-I",XZ,'-DXZ_HOME_MCP_SETTINGS="."','-DXZ_HOME_MCP_APPS="."',
                    "xz.c",XZ/"json.c",XZ/"home_mcp.c",XZ/"protocol.c",XZ/"text_match.c",
                    "-o","xz"], cwd=root,check=True)
            sp.run(flags + ["-I",DB,"db.c",DB/"json.c",DB/"web_tool.c","-ldl","-lpthread",
                    "-ffunction-sections","-Wl,--gc-sections","-o","db"],cwd=root,check=True)

            def run(app, text):
                return sp.check_output([root/app,text],cwd=root,env=dict(os.environ,DB_APPS_DIR=tmp),
                                       timeout=4,text=True).strip()

            rows = [dict(id=str(i), fields=dict(name=name, target=target, kind=""))
                    for i,(name,target) in enumerate([
                        ("帮我冲一下厕所，冲水测试","native"), ("今天天气怎么样","native_query"),
                        ("启动模拟功能","unsupported"), ("打开模拟设备","fixture.sh")])]
            for route in ("local","ai"):
                (root/"mijia_mcp.sh.json").write_text(json.dumps(dict(
                    mcp_route=route, manual_devices=json.dumps(rows,ensure_ascii=False)),ensure_ascii=False))
                for q in ["帮我冲一下厕所。","请帮我冲一下厕所","冲水测试","今天天气怎么样？","启动模拟功能","打开模拟设备"]:
                    with self.subTest(route=route, q=q):
                        self.assertEqual(run("db",q),"mijia_home_control" if route=="local" else "none")
                        kind = "primary" if q=="打开模拟设备" else "early"
                        self.assertEqual(run("xz",q),kind if route=="local" else "none")
                for q in ["厕所","帮我冲一下","不要帮我冲一下厕所","翻译帮我冲一下厕所","打开模拟设备？"]:
                    for app in ("db","xz"):
                        self.assertEqual(run(app,q),"none")


if __name__ == "__main__":
    unittest.main()
