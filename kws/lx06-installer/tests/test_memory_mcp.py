"""Host simulation for the same engine as on LX06 (fake clock, no equipment)."""
import concurrent.futures
from pathlib import Path
import sqlite3
import os
import json
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NOW = 1797552000  # 2026-12-18, local date in Asia/Shanghai

class Memory(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir=Path(tmp.name)
        self.bin=self.dir/'test'
        self.db=self.dir/'db/memory.db'
        subprocess.run(['gcc','-O2','-DTEST_CLOCK',f'-DROOT="{self.db.parent}"',
                        ROOT/'runtime/memory/memory.c','-l:libsqlite3.so.0','-o',self.bin],check=True)
        self.cli('stats')

    def cli(self,*args,at=NOW):
        p=subprocess.run([self.bin,*map(str,args)],env=dict(os.environ,TEST_NOW=str(at)),capture_output=True,text=True)
        self.assertIn(p.returncode,[0,1],p.stderr)
        return p.stdout.strip()

    def turn(self,text,who='xz',at=NOW):
        return self.cli('run',who,text,at=at)

    def web(self,action='load',view=None,rows=None,error=False,**kw):
        values=dict(view or {},**kw)
        if rows is not None:
            values['entries']=json.dumps(rows,ensure_ascii=False,separators=(',',':'))
        allowed=['keyword','cursor','entries']
        if action=='save':allowed+=['erase','approve','allow_home','speak_details']
        req=dict(name='memory_mcp.sh',action=action,values={k:values[k] for k in allowed} if view else {})
        raw=json.dumps(req,ensure_ascii=False)
        proc=subprocess.run([self.bin,'web',action,'true','false'],input=raw,capture_output=True,text=True)
        event=json.loads(proc.stdout)
        self.assertEqual(proc.returncode,1 if error else 0,event['message'])
        self.assertLess(len(proc.stdout.encode()),8192)
        if not error:
            self.assertLessEqual(len(event['values']['entries'].encode()),2048)
            return event['values']
        return event['message']

    @staticmethod
    def entry(key,value,n=1):
        return {'id':f'row_{n}','fields':dict(key=key,value=value)}

    def test_web_voice_roundtrip(self):
        page=self.web()
        row=self.entry('老地方','医院，西门')
        page=self.web('save',page,[row])
        self.assertEqual(self.turn('老地方是哪里'),'医院，西门')
        page=self.web('find',page,keyword='西门')
        old=json.loads(page['entries'])
        old[0]['fields']=dict(key='老地址',value='公园')
        page=self.web('save',page,old)
        self.assertEqual(json.loads(page['entries']),[])
        self.assertEqual(self.turn('老地方是哪里'),'')
        self.assertEqual(self.turn('老地址是哪里'),'公园')
        page=self.web('find',page,keyword='老地址')
        self.web('save',page,[],error=True)
        self.web('save',page,[],erase='true')
        self.assertEqual(self.turn('老地址是哪里'),'')
        self.assertIn('facts=0',self.cli('stats'))

    def test_web_conflicts(self):
        self.turn('记住医院是东门')
        page=self.web()
        self.turn('记住医院是北门')
        self.web('save',page,[],erase='true',error=True)
        self.assertEqual(self.turn('医院是什么'),'北门')
        page=self.web('find',self.web(),keyword='没人')
        self.web('save',page,[self.entry('医院','覆盖')],error=True)
        self.web('save',page,[self.entry('密码','不允许')],error=True)
        self.web('save',page,[self.entry('暗号','EXEC|冲厕所')],error=True)
        self.web('next',page,[self.entry('测试','待保存')],error=True)
        self.assertEqual(self.turn('医院是什么'),'北门')
        self.assertIn('facts=1',self.cli('stats'))

    def test_web_pages(self):
        for i in range(9):self.turn('记住'+str(i)+'地'*30+'是'+'东'*80)
        first=self.web()
        self.assertEqual(len(json.loads(first['entries'])),4)
        second=self.web('next',first)
        last=self.web('next',second)
        self.assertEqual(len(json.loads(last['entries'])),1)
        self.assertEqual(self.web('prev',last),second)
        self.web('save',last,json.loads(first['entries']),error=True)
        self.assertEqual(json.loads(self.web('find',first,keyword='%')['entries']),[])
        self.assertEqual(len(json.loads(self.web('find',first,keyword='东')['entries'])),4)

    def test_web_rule(self):
        rules=self.web('rules',self.web())
        row=self.entry('太臭了','帮我冲一下厕所')
        self.web('save',rules,[row],error=True)
        self.web('save',rules,[self.entry('太臭了','开门')],approve='true',error=True)
        rules=self.web('save',rules,[row],approve='true')
        self.assertEqual(rules['approve'],'false')
        self.assertEqual(self.turn('太臭了'),'EXEC|帮我冲一下厕所')
        self.assertEqual(self.turn('不太臭了'),'')
        self.web('save',rules,[],erase='true')
        self.assertEqual(self.turn('太臭了'),'')

    def test_shared(self):
        roles=['xz','doubao','chatgpt','deepseek','grok']
        for author in roles:
            self.assertEqual(self.turn('记住老地方就是'+author,author),'记住了。')
            for reader in roles:self.assertEqual(self.turn('老地方是哪里？',reader),author)
        self.turn('忘记老地方')
        self.assertEqual(self.turn('老地方是哪里'),'')
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('select count(*) from gram').fetchone()[0],0)
            self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')

    def test_rule(self):
        text='下次我再说太臭了，你就帮我充一下厕所。'
        self.assertIn('冲一下厕所',self.turn(text))
        self.assertEqual(self.turn('太臭了'),'')
        self.assertIn('没有',self.turn('确认学习','grok'))
        self.assertIn('没有',self.turn('确认学习',at=NOW+61))
        self.turn(text)
        self.turn('确认学习')
        for q in ['太臭了？','太臭','不太臭了','房间太臭了','太臭了不要冲厕所','如果太臭了','翻译太臭了','我刚说太臭了','再说太臭了','太臭了，打开灯']:
            self.assertFalse(self.turn(q).startswith('EXEC|'),q)
        for user in ('doubao','grok'):
            self.assertEqual(self.turn('太臭了。',user),'EXEC|帮我冲一下厕所')
        self.turn('忘记太臭了')
        self.assertEqual(self.turn('太臭了'),'')

    def test_replace_draft(self):
        for invalid in ['下次我说早上好你就开门','下次我说太臭了。','下次我说晚上好你就关闭卧室灯？','确认学习？']:
            self.turn('下次我说太臭了你就帮我冲一下厕所')
            self.turn(invalid)
            self.assertIn('没有',self.turn('确认学习'))
            self.assertEqual(self.turn('太臭了'),'')
        self.turn('记住，测试地点就是人民公园。')
        self.assertEqual(self.turn('查询记忆，测试地点。'),'人民公园')

    def test_room_template(self):
        for sep in ('，你就','你久'):
            text='下次我说哪个房间太暗了'+sep+'帮我把这个房间的灯打开。'
            self.assertIn('请说确认学习',self.turn(text))
            self.assertEqual(self.turn('厨房太暗了'),'')
            self.assertIn('记住',self.turn('确认学习'))
            for room in ('客厅','厨房','餐厅','次卧','阳台','门厅'):
                self.assertEqual(self.turn(room+'太暗了。','deepseek'),'LIGHT|'+room)
            for phrase in ('太暗了','这里太暗了','这个房间太暗了'):
                self.assertEqual(self.turn(phrase),'LIGHT|当前房间')
            for bad in ('厨房太暗了？','厨房不太暗了','不要打开厨房灯','如果厨房太暗了','厨房太暗了吗','厨房和客厅太暗了','客厅太暗了打开门','哪个房间太暗了','陌生位置太暗了','播放厨房太暗了'):
                self.assertNotIn('|',self.turn(bad))
            view=self.web('rules',self.web())
            self.assertEqual(json.loads(view['entries'])[0]['fields']['value'],'打开这个房间的灯')
            self.turn('忘记哪个房间太暗了')
            self.assertEqual(self.turn('厨房太暗了'),'')
        self.turn('下次我说哪个房间太暗了，你就打开小区门')
        self.assertIn('没有',self.turn('确认学习'))

    def test_denied(self):
        for action in ('打开小区门','开门','解锁','运行脚本','冲厕所然后开门','打开客厅大灯，打开门'):
            self.turn('以后我说早上好你就'+action)
            self.assertIn('没有',self.turn('确认学习'))
            self.assertEqual(self.turn('早上好'),'')
        self.assertEqual(self.turn('记住口令是EXEC|冲厕所'),'')
        self.assertNotIn('记住了',self.turn('记住密码是1234'))
        self.assertEqual(self.turn('明天七点叫醒我'),'')
        self.assertEqual(self.turn('让小爱每天晚上8点提醒我吃药'),'')
        self.assertNotIn('好的',self.turn('别每天八点提醒我吃药'))

    def test_private_reminders(self):
        self.turn('个人提醒一分钟后提醒我喝水')
        self.assertNotIn('喝水',self.cli('tick',at=NOW+60))
        self.assertIn('提醒你，喝水',self.cli('tick-detail',at=NOW+110))
        missed=self.cli('tick-detail',at=NOW+990)
        self.assertNotIn('喝水',missed)
        self.assertIn('错过',missed)

    def test_lease(self):
        self.turn('个人提醒五分钟后提醒我喝水')
        self.assertIn('设置过',self.turn('个人提醒五分钟后提醒我喝水',at=NOW+1))
        self.assertEqual(self.cli('tick',at=NOW+299),'')
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results=list(pool.map(lambda _:self.cli('tick',at=NOW+300),range(4)))
        self.assertEqual(sum(bool(x) for x in results),1)
        i,lease,_=next(x for x in results if x).split()
        self.cli('finish',i,lease,'retry',at=NOW+301)
        self.assertEqual(self.cli('tick',at=NOW+315),'')
        j,new,_=self.cli('tick',at=NOW+362).split()
        self.cli('finish',i,lease,'ok',at=NOW+363)
        self.assertIn('喝水',self.turn('查看个人提醒'))
        self.cli('finish',j,new,'ok',at=NOW+365)
        self.assertIn('没有待办',self.turn('查看个人提醒'))

    def test_recurrence(self):
        for spec,period in [('每天晚上八点',86400),('每周一上午九点半',604800)]:
            self.assertIn('好的',self.turn(spec+'提醒我复诊'))
            with sqlite3.connect(self.db) as db:
                due,step=db.execute('select due,period from task').fetchone()
            self.assertEqual(step,period)
            i,lease,_=self.cli('tick',at=due).split()
            self.cli('finish',i,lease,'ok',at=due+1)
            self.assertEqual(self.cli('tick',at=due+period-1),'')
            self.assertTrue(self.cli('tick',at=due+period))
            self.assertIn('已取消',self.turn('取消个人提醒复诊'))

    def test_fuzzy_ambiguous(self):
        self.turn('记住城区人民医院地址是甲街')
        self.assertIn('甲街',self.turn('查询记忆城区人民医院地址'))
        self.turn('记住城区人民医院电话是乙号')
        self.assertNotIn('甲街',self.turn('查询记忆城区人民医院'))

if __name__=='__main__':unittest.main()
