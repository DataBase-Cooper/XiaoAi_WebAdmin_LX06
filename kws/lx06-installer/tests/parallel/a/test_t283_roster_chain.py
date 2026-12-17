"""A09 actual original reader/store/API/modal and preparation composition.

Synthetic host inputs exercise source behavior, not production acceptance.
Historical failed prerequisites remain in their original evidence directories.
"""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from copy import deepcopy
import sys

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT / 'docs/plan/parallel-evidence/a/settings-draft'
WEB = ROOT / 'kws/lx06-installer/hooks/webd'


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def roster_schema():
    """Local row registry only: no invented caps, op or mapping authority."""
    rows = [dict(id='member_a', fields=dict(name='示例成员甲', detail='示例资料甲')),
            dict(id='member_b', fields=dict(name='示例成员乙', detail='示例资料乙'))]
    return dict(version=1, title='示例名单', fields=[
        dict(name='use_members', label='使用名单', type='select', options=['0', '1'], default='1'),
        dict(name='members', label='名单', type='textarea', maxBytes=2048, default=encoded(rows))],
        actions=[dict(id='save', label='保存', fields=['use_members', 'members']),
                 dict(id='inspect', label='查看', fields=[])],
        conditions=[dict(id='enabled', source='settings.use_members', equals='1')],
        visibility=[dict(target='repeat_inputs.members', conditions=['enabled']),
                    dict(target='actions.inspect', conditions=['enabled'])],
        row_types=[dict(id='member_row', fields=[
            dict(name='name', label='姓名', type='text', required=True, maxBytes=64),
            dict(name='detail', label='资料', type='text', required=True, maxBytes=64)])],
        repeat_inputs=[dict(id='members', row_type='member_row', minRows=0, maxRows=2,
                            display_field='name', reorder=True, default=rows)])


def bound_schema(multiple=True):
    s=roster_schema()
    s['row_types'][0]['fields'].append(dict(name='alias', label='示例别名', type='text', display_only=True, maxBytes=64))
    s['repeat_inputs'][0]['alias_fields']=['alias']
    s['default_bindings']=[dict(id='members_binding',source='repeat_inputs.members',
        enabled_conditions=['enabled'],role='members',selection=dict(mode='multiple' if multiple else 'single',
        minSelected=1,maxSelected=2 if multiple else 1,
        answer_patterns=[dict(pattern='给{names*}',result=dict(slot='names'))],
        all_patterns=[dict(pattern='全部',result='all'),dict(pattern='两个都',result='all',expected_count=2)]),
        map=[dict(field=f,target=dict(kind='op_param',app='example',op='inspect',
            name='members' if multiple else f,**({'item_field':f} if multiple else {}))) for f in ('name','detail')])]
    s['list_slots']=dict(names=dict(binding='members_binding',separators=['，',',','、','和','还有'],minChars=1,maxChars=64,itemMaxChars=32))
    return s


class RosterChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != 'posix' or not Path('/proc/sys/kernel/osrelease').exists():
            raise AssertionError('real Linux required; no NTFS permission simulation')
        for tool in ('gcc', 'node', 'stat'):
            if not shutil.which(tool):
                raise AssertionError('required tool missing: ' + tool)
        cls.temp = tempfile.TemporaryDirectory(prefix='a09-roster-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.compilations=[]
        fs = subprocess.check_output(['stat', '-f', '-c', '%T', str(cls.work)], text=True).strip()
        if fs not in ('tmpfs', 'ext2/ext3', 'ext4'):
            raise AssertionError('ext4/tmpfs required, actual filesystem: ' + fs)
        cls.store = cls.work/'settings'
        cls.store.mkdir(mode=0o700)
        # Exact original matcher + its existing WT1/declaration patches. Only
        # this isolated Linux dependency copy is patched, never the worktree.
        wt1=DRAFT.parent/'wt1-draft'
        pins=json.loads((wt1/'inputs.json').read_text())['source_refs']
        for name, expected in pins.items():
            data=(ROOT/name).read_bytes()
            assert hashlib.sha256(data).hexdigest()==expected, name
            (cls.work/Path(name).name).write_bytes(data)
        for name in ('ctl-config.h','ctl-config.c','template-expression.h','template-expression.inc','template-runtime.h','template-runtime.inc'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        for path in [*DRAFT.glob('*.h'),*DRAFT.glob('*.inc'),DRAFT/'test-t283-roster-chain.c',DRAFT/'declaration-reader.c']:
            (cls.work/path.name).write_bytes(path.read_bytes())
        (cls.work/'channel-route.h').write_bytes((ROOT/'kws/lx06-installer/hooks/xiaoai/channel-route.h').read_bytes())
        record=(DRAFT/'recognition-record.inc').read_text()
        (cls.work/'a09-record-type.inc').write_text(record[record.index('struct rec_record {'):record.index('static void rec_record_close')])
        for patch in (wt1/'matcher-listen.patch',DRAFT/'rev11-matcher-capacity.patch',DRAFT/'rev11-declaration-capacity.patch',
                      DRAFT/'rev12-expression.patch',DRAFT/'rev12-runtime.patch',DRAFT/'rev12-declaration.patch',
                      DRAFT/'rev12-window.patch',DRAFT/'rev12-recognition-window.patch'):
            result=subprocess.run(['patch','--batch','--fuzz=0','-p1','-i',str(patch)],cwd=cls.work,capture_output=True,text=True)
            assert result.returncode==0,result.stdout+result.stderr
        flags = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                 '-Wno-unused-function', '-Wno-misleading-indentation', '-Wno-sign-compare']
        fixture = Path(__file__).parent/'shared/t283_roster_chain_fixture.c'
        native=[*flags, '-DLX06_SETTINGS_DRAFT_FIXTURE','-DLX06_REV11_DECLARATION_FIXTURE',
                     '-DLX06_REV12_DECLARATION_FIXTURE','-DLX06_REV12_EXPRESSION_FIXTURE','-DLX06_REV12_RUNTIME_FIXTURE',
                     '-DLX06_SETTINGS_DIR="'+str(cls.store)+'"',
                     '-I'+str(cls.work),'-I'+str(WEB), '-I'+str(DRAFT),'-I'+str(wt1),
                     str(fixture),str(cls.work/'ctl-config.c'), '-Wl,-z,defs', '-lm']
        cls.compile([*native,'-shared','-fPIC','-o',str(cls.work/'roster.so')])
        cls.compile([*native,'-DA09_ROSTER_SANITIZER','-fsanitize=address,undefined','-fno-omit-frame-pointer',
                     '-fno-pie','-no-pie','-g','-O1','-o',str(cls.work/'roster-sanitized')])
        cls.lib = C.CDLL(str(cls.work/'roster.so'))
        cls.lib.a09_read.argtypes = [C.c_char_p]
        cls.lib.a09_request.argtypes = [C.c_char_p, C.c_char_p]
        cls.lib.a09_source_open.argtypes=[C.c_char_p]
        cls.lib.a09_scalar_source_open.argtypes=[C.c_char_p]
        cls.lib.a09_scalar_prepare.argtypes=[C.c_char_p,C.c_char_p,C.c_int]
        cls.lib.a09_select.argtypes=[C.c_char_p]
        cls.lib.a09_answer.argtypes=[C.c_char_p]
        cls.lib.a09_output.restype=C.c_char_p
        cls.lib.a09_notice.restype=C.c_char_p
        cls.lib.a09_params.restype=C.c_char_p
        cls.lib.a09_prepare.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,C.c_int]
        cls.lib.a09_prepare_scoped.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,C.c_char_p,C.c_char_p,C.c_int]
        cls.lib.a09_reply.argtypes=[C.c_char_p,C.c_char_p,C.c_int]
        cls.lib.a09_reply_with_detail.argtypes=[C.c_char_p,C.c_char_p,C.c_int,C.c_char_p]
        cls.helper = cls.work/'script-settings'
        cls.compile([*flags, '-DLX06_SETTINGS_DIR="'+str(cls.store)+'"',
                     '-DLX06_REV12_EXPRESSION_FIXTURE','-DLX06_REV12_RUNTIME_FIXTURE',
                     '-DLX06_REV11_TEMPLATE_FIXTURE','-I'+str(cls.work),
                     str(ROOT/'kws/lx06-installer/runtime/model-adapter/script-settings.c'),
                     str(cls.work/'template-matcher.c'),
                     '-lm', '-o', str(cls.helper)])
        # Verbatim original action pre-dispatch block; only I/O around script
        # lookup/cache/job availability is substituted, never saved conditions.
        api=(WEB/'app-extension-api.h').read_text()
        a=api.index('static void h_extension_action(')
        b=api.index('    /* The legacy account mode',a)
        prefix=api[a:b]+'    a09_accepted++;free(s);\n}\n'
        source=r'''
#define _GNU_SOURCE
#include "app-extension.h"
#include "app-extension-options.h"
struct lk_request {int unused;};struct lk_reply {int unused;};
static const char *a09_path;static int a09_status,a09_accepted;
static int lx06_scripts_allowed(void){return 1;}
static int ext_same_origin(const char*h){return !strcmp(h,"synthetic-same-origin");}
static int app_name_safe(const char*n){return settings_name(n);}
static int deploy_lock_active(char*h,size_t n){(void)h;(void)n;return 0;}
static int ext_running(const char*n){(void)n;return 0;}
static int ext_schema_load(const char*n,struct ext_schema*s){
 const char*base=strrchr(a09_path,'/');if(!base||strcmp(base+1,n))return -1;
 int fd=open(a09_path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;
 int rc=ext_read(fd,s);close(fd);return rc;}
static int ext_dir_open(const char*n,int c,char*p,size_t z){(void)n;(void)c;(void)p;(void)z;errno=ENOENT;return -1;}
static void app_http_error(int fd,int status,const char*m){(void)fd;(void)m;a09_status=status;}
'''+prefix+r'''
int a09_api(const char*path,const char*body){a09_path=path;a09_status=a09_accepted=0;
 h_extension_action(-1,"synthetic-same-origin",body);return a09_status?a09_status:a09_accepted;}
'''
        (cls.work/'api-prefix.c').write_text(source)
        cls.compile([*flags,'-Wno-unused-variable','-shared','-fPIC','-I'+str(WEB),'-I'+str(cls.work),
            '-DLX06_REV12_EXPRESSION_FIXTURE','-DLX06_REV12_RUNTIME_FIXTURE','-DLX06_REV11_TEMPLATE_FIXTURE',
            str(cls.work/'template-matcher.c'),
            '-DLX06_SETTINGS_DIR="'+str(cls.store)+'"',str(cls.work/'api-prefix.c'),'-lm','-o',str(cls.work/'api.so')])
        cls.api=C.CDLL(str(cls.work/'api.so'));cls.api.a09_api.argtypes=[C.c_char_p,C.c_char_p]

    @classmethod
    def compile(cls, command):
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
        cls.compilations.append(dict(command=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        if result.returncode:
            raise AssertionError(encoded(command)+'\n'+result.stdout+result.stderr)

    @classmethod
    def tearDownClass(cls):
        folder=os.environ.get('LX06_A09_REPORT_DIR')
        if folder:
            target=Path(folder);target.mkdir()
            artifacts={}
            for name in ('roster.so','roster-sanitized','script-settings','api.so','api-prefix.c'):
                raw=(cls.work/name).read_bytes();(target/name).write_bytes(raw)
                artifacts[name]=hashlib.sha256(raw).hexdigest()
            (target/'compiled.json').write_text(encoded(dict(commands=cls.compilations,artifacts=artifacts,
                runtime_authorized=False,closed_t=[]))+'\n')

    def setUp(self):
        # Unique script/record per test, exclusively in this test's Linux TMP.
        self.script = self.work/('example-'+hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12]+'.sh')
        self.record = self.store/(self.script.name+'.json')

    def script_for(self, schema):
        self.script.write_text('#!/bin/sh\n# LX06-LOCAL-CHANNEL: 检查|补充{query}\n# LX06-EXTENSION-BEGIN\n# '+encoded(schema)+
                               '\n# LX06-EXTENSION-END\nexit 2\n', encoding='utf-8')
        self.script.chmod(0o600)

    @staticmethod
    def scalar_schema():
        return dict(version=1, title='示例设置', fields=[dict(name='value', label='示例值',
            type='text', maxBytes=64, default='示例成员甲')],
            actions=[dict(id='save', label='保存', fields=['value'])])

    def helper_call(self, command, values=None, extra=()):
        body = encoded(dict(name=self.script.name, action='save', values=values or {}))
        return subprocess.run([str(self.helper), command, str(self.script), *extra],
            input=body, capture_output=True, text=True, timeout=10,
            env=dict(PATH='/usr/bin:/bin', LANG='C.UTF-8'))

    def test_original_scalar_save_reload_and_invalid_transaction_preserve_bytes(self):
        self.script_for(self.scalar_schema())
        self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), 1)
        result = self.helper_call('save', dict(value='示例成员乙'))
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        before = self.record.read_bytes(), self.record.stat().st_ino
        result = self.helper_call('show')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(json.loads(result.stdout)['values']['value'], '示例成员乙')
        self.assertEqual(self.helper_call('save', dict(value='x'*65)).returncode, 2)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_original_settings_lock_rejects_concurrent_write(self):
        self.script_for(self.scalar_schema())
        lock = self.store/'.lock'
        lock.touch(mode=0o600, exist_ok=True)
        with lock.open('rb') as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertEqual(self.helper_call('save', dict(value='示例成员乙')).returncode, 2)
        self.assertFalse(self.record.exists())

    def test_registered_roster_metadata_reaches_original_reader(self):
        self.script_for(roster_schema())
        self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), 1,
            'A09 prerequisite missing: ext_read/ext_parse rejects the rev13 roster registry; '
            'no effective row/selection object can reach the same prepared intent')

    def test_original_roster_transaction_save_and_reload(self):
        schema = roster_schema()
        self.script_for(schema)
        result = self.helper_call('save', dict(use_members='1', members=schema['fields'][1]['default']))
        self.assertEqual(result.returncode, 0,
            'A09 owner prerequisite missing: original script-settings save rejected the '
            'roster declaration before its original lock/transaction: '+result.stdout)
        result = self.helper_call('show')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(json.loads(result.stdout)['values']['members'], schema['fields'][1]['default'])

    def test_unsupported_registry_cannot_start_original_settings_consumer(self):
        schema=roster_schema()
        schema['repeat_inputs'][0]['row_type']='unsupported_missing_type'
        self.script_for(schema)
        marker = self.work/'must-not-run'
        result = self.helper_call('run', extra=('/usr/bin/touch', str(marker)))
        self.assertEqual(result.returncode, 2, result.stdout+result.stderr)
        self.assertFalse(marker.exists(), 'unsupported declaration must not launch a consumer')
        self.assertFalse(self.record.exists())

    def test_supported_frozen_registry_can_start_original_consumer(self):
        self.script_for(roster_schema())
        marker=self.work/'supported-consumer'
        result=self.helper_call('run',extra=('/usr/bin/touch',str(marker)))
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertTrue(marker.exists())

    def test_empty_and_combined_keys_refused_at_original_declaration_boundaries(self):
        schema, values = self.save_roster()
        before = self.record.read_bytes(), self.record.stat().st_ino
        # Every object below reaches the original ext_keys, including nested
        # frozen selection/mapping/condition objects. Keep a valid control.
        objects = [
            ((), 'version||title'), (('row_types', 0), 'id||fields'),
            (('row_types', 0, 'fields', 0), 'name||label'),
            (('repeat_inputs', 0), 'id||row_type'),
            (('conditions', 0), 'id||source'),
            (('visibility', 0), 'target||conditions'),
            (('default_bindings', 0), 'id||source'),
            (('default_bindings', 0, 'selection'), 'mode||minSelected'),
            (('default_bindings', 0, 'selection', 'answer_patterns', 0), 'pattern||result'),
            (('default_bindings', 0, 'selection', 'answer_patterns', 0, 'result'), '|slot'),
            (('default_bindings', 0, 'selection', 'all_patterns', 0), 'pattern||result'),
            (('default_bindings', 0, 'map', 0), 'field||target'),
            (('default_bindings', 0, 'map', 0, 'target'), 'kind||name'),
            (('list_slots', 'names'), 'binding||separators')]
        marker = self.work/'invalid-key-consumer'
        for path, combined in objects:
            for key in ('', combined, 'undeclared'):
                with self.subTest(path=path, key=key):
                    bad = deepcopy(schema); obj = bad
                    for part in path: obj = obj[part]
                    obj[key] = 'example'
                    self.script_for(bad)
                    self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), -1)
                    for command, extra in [('show', ()), ('save', ()),
                                           ('run', ('/usr/bin/touch', str(marker)))]:
                        result = self.helper_call(command, values, extra)
                        self.assertEqual(result.returncode, 2, result.stdout+result.stderr)
                    self.assertFalse(marker.exists())
                    self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.script_for(schema)
        self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), 1)
        self.assertEqual(self.helper_call('show').returncode, 0)

    def test_declared_name_and_alias_separators_rejected_before_punctuation_strip(self):
        schema, values = self.save_roster()
        before = self.record.read_bytes(), self.record.stat().st_ino
        for field in ('name', 'alias'):
            for separator in schema['list_slots']['names']['separators']:
                for value in ('示例成员甲'+separator, separator+'示例成员甲',
                              '示例'+separator+'成员甲', '示例成员甲'+separator+'\u3000'):
                    with self.subTest(field=field, value=value):
                        bad = deepcopy(schema)
                        bad['repeat_inputs'][0]['default'][0]['fields'][field] = value
                        bad['fields'][1]['default'] = encoded(bad['repeat_inputs'][0]['default'])
                        self.script_for(bad)
                        self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), -1)
                        self.assertEqual(self.helper_call('show').returncode, 2)
                        self.script_for(schema)
                        candidate = dict(values, members=bad['fields'][1]['default'])
                        result = self.helper_call('save', candidate)
                        self.assertEqual(result.returncode, 2, result.stdout+result.stderr)
                        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_original_matcher_preserves_captured_empty_items_and_whole_utterance_punctuation(self):
        self.save_roster(); self.open_source()
        for text in ('给示例成员甲检查', '给示例成员甲检查，', '给示例成员甲检查,',
                     '给示例成员甲检查。'):
            with self.subTest(valid=text):
                self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script), text.encode(), b'', 1), 1)
                self.assertEqual(json.loads(self.lib.a09_output()), [dict(name='示例成员甲', detail='示例资料甲')])
                self.assertEqual(self.lib.a09_export(), -1, 'online scalar consumer still rejects arrays')
        for separator in (',', '，', '、', '和'):
            for capture in (separator+'示例成员甲', '示例成员甲'+separator,
                            '示例成员甲'+separator+separator+'示例成员乙'):
                with self.subTest(invalid=capture):
                    self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),
                        ('给'+capture+'检查').encode(), b'', 1), -1)
                    self.assertEqual(self.lib.a09_state(), 2, 'one correction remains; no prepared business output')
                    self.assertEqual(self.lib.a09_export(), -1)
                    self.assertEqual(json.loads(self.lib.a09_params()), {})

    def test_a_defaults_source_without_saved_record_is_read_only(self):
        self.script_for(bound_schema());self.open_source()
        self.assertEqual(self.lib.a09_select('示例成员乙'.encode()),0)
        self.assertFalse(self.record.exists())

    def save_roster(self,s=None,rows=None,enabled='1'):
        s=deepcopy(s or bound_schema());self.script_for(s)
        values=dict(use_members=enabled,members=encoded(rows if rows is not None else s['repeat_inputs'][0]['default']))
        result=self.helper_call('save',values)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        return s,values

    def open_source(self):
        self.assertEqual(self.lib.a09_source_open(os.fsencode(self.script)),0)
        self.addCleanup(self.lib.a09_source_close)

    def test_same_record_ordered_complete_array_and_real_scalar_export_refusal(self):
        self.save_roster();self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员乙和示例成员甲检查'.encode(),b'',1),1)
        self.assertEqual(json.loads(self.lib.a09_output()),[
            dict(name='示例成员乙',detail='示例资料乙'),dict(name='示例成员甲',detail='示例资料甲')])
        self.assertEqual(self.lib.a09_export(),-1,'unsupported online scalar consumer must refuse array')

    def test_actual_original_native_roster_under_address_and_undefined_sanitizers(self):
        self.save_roster()
        result=subprocess.run([str(self.work/'roster-sanitized'),str(self.script)],capture_output=True,text=True,timeout=20,
                              env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn('sanitizer checks passed',result.stdout)

    def test_native_typed_cells_keep_int_bool_and_whole_row(self):
        s=bound_schema()
        s['row_types'][0]['fields'].extend([
            dict(name='count',label='示例数值',type='number',required=True,min=-12,max=12,step=1,maxBytes=3),
            dict(name='active',label='示例开关',type='checkbox',required=True)])
        for row in s['repeat_inputs'][0]['default']:row['fields'].update(count='-3',active='true')
        s['fields'][1]['default']=encoded(s['repeat_inputs'][0]['default'])
        for f in ('count','active'):
            s['default_bindings'][0]['map'].append(dict(field=f,target=dict(kind='op_param',app='example',op='inspect',name='members',item_field=f)))
        self.save_roster(s);self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员甲检查'.encode(),b'',1),1)
        self.assertEqual(json.loads(self.lib.a09_output()),[dict(name='示例成员甲',detail='示例资料甲',count=-3,active=True)])
        self.assertEqual(self.lib.a09_export(),-1)

    def test_row_condition_uses_saved_same_row_and_hidden_required_still_validated(self):
        s=bound_schema();s['row_types'][0]['fields'].append(dict(name='active',label='示例启用',type='select',options=['0','1'],display_only=True))
        s['conditions'].append(dict(id='active_row',source='row.active',equals='1'))
        s['default_bindings'][0]['enabled_conditions'].append('active_row')
        s['visibility'].append(dict(target='row_types.member_row.fields.detail',conditions=['active_row']))
        for i,row in enumerate(s['repeat_inputs'][0]['default']):row['fields']['active']=str(i)
        s['fields'][1]['default']=encoded(s['repeat_inputs'][0]['default'])
        _,v=self.save_roster(s);self.open_source();self.assertEqual(self.lib.a09_select(b''),0)
        self.assertEqual(json.loads(self.lib.a09_output())[0]['name'],'示例成员乙')
        self.lib.a09_source_close();rows=deepcopy(s['repeat_inputs'][0]['default']);del rows[0]['fields']['detail'];v['members']=encoded(rows)
        self.assertEqual(self.helper_call('save',v).returncode,2)

    def test_exact_alias_unknown_duplicate_empty_and_limits(self):
        s=bound_schema();rows=deepcopy(s['repeat_inputs'][0]['default']);rows[1]['fields']['alias']='示例乙'
        self.save_roster(s,rows);self.open_source()
        self.assertEqual(self.lib.a09_select('示例乙，示例成员甲'.encode()),0)
        self.assertEqual([v['name'] for v in json.loads(self.lib.a09_output())],['示例成员乙','示例成员甲'])
        for text,expected in [('示例乙和示例成员乙',-4),('示例乙和和示例成员甲',-1),
                              ('示例乙,',-1),(',示例乙',-1),('示例乙、',-1),
                              ('示例乙和示例未知甲和示例未知乙',-2),('示例乙和示例乙和示例未知甲',-2),('示例',-2),('示例乙及示例成员甲',-2)]:
            with self.subTest(text=text):
                self.assertEqual(self.lib.a09_select(text.encode()),expected)
        self.assertEqual(self.lib.a09_select(b''),1,'two rows must ask, never default to first/all')

    def test_invalid_first_selection_retains_one_correction_unknown_names_end(self):
        self.save_roster();self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员甲和示例成员甲检查'.encode(),b'',1),-1)
        self.assertEqual(self.lib.a09_state(),2,'invalid first choice uses original pending reply state')
        self.assertEqual(self.lib.a09_export(),-1)
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例未知甲和示例未知乙检查'.encode(),b'',1),-1)
        self.assertEqual(self.lib.a09_state(),4)
        notice=self.lib.a09_notice().decode();self.assertIn('示例未知甲',notice);self.assertIn('示例未知乙',notice);self.assertIn('后台',notice)
        self.assertEqual(self.lib.a09_export(),-1)

    def test_original_answer_patterns_and_explicit_all_count(self):
        self.save_roster();self.open_source()
        for text in ('给示例成员乙和示例成员甲','全部','两个都'):
            self.assertEqual(self.lib.a09_answer(text.encode()),0,text)
        self.assertEqual(self.lib.a09_answer('都要'.encode()),-1)

    def test_actual_projection_once_only_reply_and_timeout(self):
        self.save_roster();self.open_source()
        for text in ('给示例成员乙和示例成员甲','全部'):
            self.assertEqual(self.lib.a09_reply(os.fsencode(self.script),text.encode(),0),1)
            self.assertEqual(len(json.loads(self.lib.a09_output())),2)
        for text,mode in [('给示例未知',0),('给示例成员甲',1),('',2)]:
            self.assertEqual(self.lib.a09_reply(os.fsencode(self.script),text.encode(),mode),-1)
            if text=='给示例未知':
                self.assertIn('示例未知',self.lib.a09_notice().decode());self.assertIn('后台',self.lib.a09_notice().decode())

    def test_original_scalar_projection_same_row_and_spoken_user_value(self):
        self.save_roster(bound_schema(False)); self.open_source()
        self.assertEqual(self.lib.a09_reply(os.fsencode(self.script), '给示例成员乙'.encode(), 0), 1)
        self.assertEqual(json.loads(self.lib.a09_params()), dict(name='示例成员乙', detail='示例资料乙'))
        self.assertEqual(self.lib.a09_export(), 0)
        self.assertEqual(self.lib.a09_reply_with_detail(os.fsencode(self.script), '给示例成员甲'.encode(),
                         0, '示例用户明确资料'.encode()), 1)
        self.assertEqual(json.loads(self.lib.a09_params()), dict(name='示例成员甲', detail='示例用户明确资料'))
        self.assertEqual(self.lib.a09_export(), 0)

    def test_original_scalar_projection_optional_and_typed_row_fields(self):
        for kind, value in (('optional', None), ('number', '-3'), ('checkbox', 'true')):
            with self.subTest(kind=kind):
                # Independent declaration cases must not reinterpret a prior
                # saved row under a new type (that refusal is tested below).
                self.script = self.work/('example-typed-'+kind+'.sh')
                self.record = self.store/(self.script.name+'.json')
                self.assertFalse(self.record.exists())
                s = bound_schema(False)
                field = s['row_types'][0]['fields'][1]
                if kind == 'optional': field['required'] = False
                else:
                    field['type'] = kind
                    if kind == 'number': field.update(min=-12, max=12, step=1)
                for row in s['repeat_inputs'][0]['default']:
                    if value is None: del row['fields']['detail']
                    else: row['fields']['detail'] = value
                s['fields'][1]['default'] = encoded(s['repeat_inputs'][0]['default'])
                self.save_roster(s); self.open_source()
                self.assertEqual(self.lib.a09_reply(os.fsencode(self.script), '给示例成员乙'.encode(), 0), 1)
                expected = dict(name='示例成员乙')
                if value is not None: expected['detail'] = value
                self.assertEqual(json.loads(self.lib.a09_params()), expected)
                self.assertEqual(self.lib.a09_export(), 0)
                self.lib.a09_source_close()

    def test_typed_view_rechecks_source_and_cancel_erases_pending_values(self):
        for change in ('record', 'cancel'):
            with self.subTest(change=change):
                _, values = self.save_roster(); self.open_source()
                self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script), '给示例成员甲检查'.encode(), b'', 1), 1)
                if change == 'record':
                    values['use_members'] = '0'
                    self.assertEqual(self.helper_call('save', values).returncode, 0)
                else: self.lib.a09_cancel()
                self.assertEqual(self.lib.a09_view(), -1)
                self.assertEqual(self.lib.a09_state(), 4)
                self.assertEqual(self.lib.a09_export(), -1)
                self.assertEqual(json.loads(self.lib.a09_params()), {})
                self.lib.a09_source_close()

    def test_current_helper_invalid_saved_rows_refuse_and_targeted_restore_recovers(self):
        schema, values = self.save_roster()
        invalid = json.loads(self.record.read_bytes())
        invalid['members'] = encoded([dict(id='member_a', fields=dict(name='示例成员甲'))])
        self.record.write_text(encoded(invalid)); self.record.chmod(0o600)
        before = self.record.read_bytes(), self.record.stat().st_ino
        for command, extra in [('show', ()), ('save', ()), ('forget', ()),
                               ('run', ('/usr/bin/true',)), ('restore', ('use_members',)),
                               ('restore', ('undeclared',))]:
            with self.subTest(command=command, extra=extra):
                self.assertEqual(self.helper_call(command, values, extra).returncode, 2)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(self.helper_call('restore', extra=('members',)).returncode, 0)
        self.assertEqual(json.loads(self.record.read_bytes()), dict(use_members='1'))
        shown = self.helper_call('show'); self.assertEqual(shown.returncode, 0)
        self.assertEqual(json.loads(shown.stdout)['values']['members'], schema['fields'][1]['default'])
        self.assertEqual(self.helper_call('forget').returncode, 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.helper_call('show').returncode, 0)
        self.assertFalse(self.record.exists(), 'show defaults must not recreate a forgotten record')

    def test_prepared_scalar_is_erased_when_saved_source_changes(self):
        _,values=self.save_roster(bound_schema(False));self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员乙检查'.encode(),b'',0),1)
        values['members']=encoded(list(reversed(json.loads(values['members']))))
        self.assertEqual(self.helper_call('save',values).returncode,0)
        self.assertEqual(self.lib.a09_export(),-1)
        self.assertEqual(self.lib.a09_state(),4)
        self.assertEqual(json.loads(self.lib.a09_params()),{})

    def test_original_action_refuses_unreadable_saved_condition_context(self):
        self.save_roster(enabled='0')
        body=encoded(dict(name=self.script.name,action='inspect',values={})).encode()
        self.store.chmod(0o755)
        try:self.assertEqual(self.api.a09_api(os.fsencode(self.script),body),400)
        finally:self.store.chmod(0o700)

    def test_single_row_atomic_fields_and_user_spoken_value_wins(self):
        self.save_roster(bound_schema(False));self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员乙检查资料示例用户资料'.encode(),b'present',0),1)
        self.assertEqual(json.loads(self.lib.a09_params()),dict(name='示例成员乙',detail='示例用户资料'))
        self.assertEqual(self.lib.a09_export(),0)

    def test_single_binding_without_multiselect_declaration_uses_exact_names(self):
        s=bound_schema(False);del s['list_slots'];del s['default_bindings'][0]['selection']
        self.save_roster(s);self.open_source()
        self.assertEqual(self.lib.a09_select(b''),1)
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员乙检查'.encode(),b'',0),1)
        self.assertEqual(json.loads(self.lib.a09_params()),dict(name='示例成员乙',detail='示例资料乙'))
        self.assertEqual(self.lib.a09_export(),0)
        self.assertEqual(self.lib.a09_answer('示例成员甲'.encode()),0)
        self.assertEqual(self.lib.a09_answer('示例未知'.encode()),-2)
        self.assertEqual(self.lib.a09_answer('全部'.encode()),-2,'no implicit all declaration')

    def test_complete_user_parameters_do_not_bypass_spoken_unknown_selection(self):
        self.save_roster(bound_schema(False));self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例未知检查资料示例用户资料'.encode(),b'present',-1),-1)
        self.assertEqual(self.lib.a09_state(),4);self.assertEqual(self.lib.a09_export(),-1)
        self.assertIn('示例未知',self.lib.a09_notice().decode())
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员乙检查资料示例用户资料'.encode(),b'present',-1),1)
        self.assertEqual(json.loads(self.lib.a09_params()),dict(name='示例显式常量',detail='示例用户资料'))
        self.assertEqual(self.lib.a09_export(),0)

    def test_optional_mapped_field_absence_and_field_default(self):
        s=bound_schema();s['row_types'][0]['fields'][1]['required']=False
        for row in s['repeat_inputs'][0]['default']:del row['fields']['detail']
        s['fields'][1]['default']=encoded(s['repeat_inputs'][0]['default'])
        self.save_roster(s);self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员甲检查'.encode(),b'',1),1)
        self.assertEqual(json.loads(self.lib.a09_output()),[dict(name='示例成员甲')])
        self.lib.a09_source_close()
        s['row_types'][0]['fields'][1]['default']='示例字段默认'
        self.save_roster(s);self.open_source()
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),'给示例成员甲检查'.encode(),b'',1),1)
        self.assertEqual(json.loads(self.lib.a09_output()),[dict(name='示例成员甲',detail='示例字段默认')])

    def test_original_preparation_checks_local_flow_and_step_target_scope(self):
        for kind,step in [('flow_input',''),('step_param','inspect_step')]:
            with self.subTest(kind=kind):
                s=bound_schema()
                for mapping in s['default_bindings'][0]['map']:
                    mapping['target']=dict(kind=kind,flow='example_flow',name='members',item_field=mapping['field'],**({'step':step} if step else {}))
                self.save_roster(s);self.open_source()
                self.assertEqual(self.lib.a09_prepare_scoped(os.fsencode(self.script),'给示例成员乙和示例成员甲检查'.encode(),kind.encode(),b'example_flow',step.encode(),1),1)
                self.assertEqual([v['name'] for v in json.loads(self.lib.a09_output())],['示例成员乙','示例成员甲'])
                self.assertEqual(self.lib.a09_export(),-1)
                self.assertEqual(self.lib.a09_prepare_scoped(os.fsencode(self.script),'给示例成员甲检查'.encode(),kind.encode(),b'wrong_flow',step.encode(),1),-1)
                self.assertEqual(self.lib.a09_state(),4)
                self.lib.a09_source_close()

    def test_targeted_restore_does_not_materialize_unrelated_defaults(self):
        self.script_for(roster_schema())
        self.record.write_text(encoded(dict(members='[]')));self.record.chmod(0o600)
        self.assertEqual(self.helper_call('restore',extra=('members',)).returncode,0)
        self.assertEqual(json.loads(self.record.read_text()),{})
        self.assertEqual(json.loads(self.helper_call('show').stdout)['values']['use_members'],'1')

    def test_named_scalar_binding_reads_original_settings_and_user_capture_wins(self):
        s=self.scalar_schema();s['default_bindings']=[dict(id='scalar_binding',source='settings.value',
            map=[dict(target=dict(kind='op_param',app='example',op='inspect',name='detail'))])]
        self.script_for(s);self.assertEqual(self.helper_call('save',dict(value='示例已保存资料')).returncode,0)
        self.assertEqual(self.lib.a09_scalar_source_open(os.fsencode(self.script)),0);self.addCleanup(self.lib.a09_source_close)
        for text,captured,expected in [('检查',0,'示例已保存资料'),('检查资料示例用户资料',1,'示例用户资料')]:
            self.assertEqual(self.lib.a09_scalar_prepare(os.fsencode(self.script),text.encode(),captured),1)
            self.assertEqual(json.loads(self.lib.a09_params()),dict(detail=expected));self.assertEqual(self.lib.a09_export(),0)

    def test_declared_list_capture_bound_exceeds_scalar_default_without_truncation(self):
        s=bound_schema();rows=s['repeat_inputs'][0]['default'];rows[0]['fields']['name']='example_a'*5;rows[1]['fields']['name']='example_b'*5
        s['fields'][1]['default']=encoded(rows);s['list_slots']['names'].update(maxChars=100,itemMaxChars=64)
        self.save_roster(s);self.open_source()
        text='给'+rows[1]['fields']['name']+','+rows[0]['fields']['name']+'检查'
        self.assertEqual(self.lib.a09_prepare(os.fsencode(self.script),text.encode(),b'',1),1)
        self.assertEqual([r['name'] for r in json.loads(self.lib.a09_output())],[rows[1]['fields']['name'],rows[0]['fields']['name']])
        self.assertEqual(self.lib.a09_export(),-1)

    def test_unique_default_minimum_disabled_and_explicit_all(self):
        s=bound_schema();one=s['repeat_inputs'][0]['default'][:1]
        self.save_roster(s,one);self.open_source()
        self.assertEqual(self.lib.a09_select(b''),0)
        self.assertEqual(json.loads(self.lib.a09_output()),[dict(name='示例成员甲',detail='示例资料甲')])
        self.assertEqual(self.lib.a09_answer('两个都'.encode()),-5)
        self.lib.a09_source_close()
        s['default_bindings'][0]['selection']['minSelected']=2
        self.save_roster(s,one);self.open_source();self.assertEqual(self.lib.a09_select(b''),-5)
        self.lib.a09_source_close()
        self.save_roster(bound_schema(),enabled='0');self.open_source();self.assertEqual(self.lib.a09_select(b''),1)

    def test_bad_alias_separator_condition_and_mapping_declarations_refused(self):
        mutations=[]
        s=bound_schema();s['default_bindings'][0]['map'].pop();mutations.append(s)
        s=bound_schema();s['default_bindings'].append(deepcopy(s['default_bindings'][0]));s['default_bindings'][1]['id']='other';mutations.append(s)
        s=bound_schema();s['conditions'][0]['source']='settings.missing';mutations.append(s)
        s=bound_schema();s['visibility'].append(dict(target='fields.use_members',conditions=['enabled']));mutations.append(s)
        s=bound_schema();s['default_bindings'][0]['selection']['answer_patterns'][0]['result']['slot']='missing';mutations.append(s)
        for pattern in ('给{names*','给{other*}','给{names}','给{names*}和{names*}','给{names*} OR 全部'):
            s=bound_schema();s['default_bindings'][0]['selection']['answer_patterns'][0]['pattern']=pattern;mutations.append(s)
        s=bound_schema();s['default_bindings'][0]['map'][0]['target']['flow']='wrong_scope';mutations.append(s)
        s=bound_schema(False);s['default_bindings'][0]['map'][0]['target']['item_field']='name';mutations.append(s)
        for i,s in enumerate(mutations):
            with self.subTest(case=i):
                self.script_for(s);self.assertEqual(self.lib.a09_read(os.fsencode(self.script)),-1)
                self.assertEqual(self.helper_call('show').returncode,2)
                self.assertEqual(self.helper_call('run',extra=('/bin/true',)).returncode,2)
        s,v=self.save_roster();before=self.record.read_bytes()
        for value in ('示例成员甲','示例甲和乙'):
            rows=deepcopy(s['repeat_inputs'][0]['default']);rows[1]['fields']['alias']=value;v['members']=encoded(rows)
            self.assertEqual(self.helper_call('save',v).returncode,2)
            self.assertEqual(self.record.read_bytes(),before)

    def test_edit_delete_reorder_condition_and_script_invalidate_source(self):
        for change in ('reorder','condition','delete','script'):
            with self.subTest(change=change):
                s,v=self.save_roster();self.open_source()
                if change=='delete':self.assertEqual(self.helper_call('forget').returncode,0)
                elif change=='script':
                    s['title']='示例新声明';self.script_for(s)
                else:
                    if change=='reorder':v['members']=encoded(list(reversed(s['repeat_inputs'][0]['default'])))
                    else:v['use_members']='0'
                    self.assertEqual(self.helper_call('save',v).returncode,0)
                self.assertEqual(self.lib.a09_source_current(),0)
                self.assertEqual(self.lib.a09_select('示例成员甲'.encode()),-6)
                self.lib.a09_source_close()

    def test_native_hidden_action_uses_saved_conditions_not_forged_values(self):
        s=roster_schema();s['actions'][1]['fields']=['use_members']
        _,v=self.save_roster(s,enabled='0')
        request=encoded(dict(name=self.script.name,action='inspect',values=dict(use_members='1'))).encode()
        self.assertEqual(self.lib.a09_request(os.fsencode(self.script),request),0)
        self.assertEqual(self.api.a09_api(os.fsencode(self.script),request),400)
        v['use_members']='1';self.assertEqual(self.helper_call('save',v).returncode,0)
        self.assertEqual(self.lib.a09_request(os.fsencode(self.script),request),1)
        self.assertEqual(self.api.a09_api(os.fsencode(self.script),request),1)

    def test_invalid_rows_preserve_record_inode_and_whole_record(self):
        s,v=self.save_roster();before=(self.record.read_bytes(),self.record.stat().st_ino)
        original=s['repeat_inputs'][0]['default']
        bads=[]
        for mutation in ('missing','duplicate_id','duplicate_name','unknown','wrong_type','empty','oversize','too_many'):
            rows=deepcopy(original)
            if mutation=='missing':del rows[0]['fields']['detail']
            elif mutation=='duplicate_id':rows[1]['id']=rows[0]['id']
            elif mutation=='duplicate_name':rows[1]['fields']['name']=rows[0]['fields']['name']
            elif mutation=='unknown':rows[0]['fields']['surprise']='example'
            elif mutation=='wrong_type':rows[0]['fields']['detail']=1
            elif mutation=='empty':rows[0]['fields']={}
            elif mutation=='oversize':rows[0]['fields']['detail']='a'*65
            elif mutation=='too_many':rows.append(dict(id='member_c',fields=dict(name='示例丙',detail='示例资料丙')))
            bads.append((mutation,rows))
        for mutation,rows in bads:
            with self.subTest(mutation=mutation):
                v['members']=encoded(rows);self.assertEqual(self.helper_call('save',v).returncode,2)
                self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)

    def test_empty_combined_row_and_post_keys_refuse_original_consumers(self):
        schema, values = self.save_roster()
        before = self.record.read_bytes(), self.record.stat().st_ino
        for key in ('', 'id||fields', 'undeclared'):
            with self.subTest(row_key=key):
                bad = deepcopy(schema)
                bad['repeat_inputs'][0]['default'][0][key] = 'example'
                bad['fields'][1]['default'] = encoded(bad['repeat_inputs'][0]['default'])
                self.script_for(bad)
                self.assertEqual(self.lib.a09_read(os.fsencode(self.script)), -1)
                self.script_for(schema)
                self.assertEqual(self.helper_call('save', dict(values, members=bad['fields'][1]['default'])).returncode, 2)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        for key in ('', 'name||action', 'undeclared'):
            with self.subTest(post_key=key):
                body = encoded(dict(name=self.script.name, action='inspect', values={}, **{key:'example'})).encode()
                self.assertEqual(self.lib.a09_request(os.fsencode(self.script), body), 0)
                self.assertEqual(self.api.a09_api(os.fsencode(self.script), body), 400)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_new_empty_row_pruned_existing_empty_refused_and_target_restore(self):
        s,v=self.save_roster();rows=s['repeat_inputs'][0]['default'][:1]
        rows.append(dict(id='new_empty',fields=dict(name='',detail='')));v['members']=encoded(rows)
        self.assertEqual(self.helper_call('save',v).returncode,0)
        self.assertEqual(len(json.loads(json.loads(self.helper_call('show').stdout)['values']['members'])),1)
        self.assertEqual(self.helper_call('restore',extra=('members',)).returncode,0)
        record=json.loads(self.record.read_bytes());self.assertNotIn('members',record)
        self.assertEqual(record['use_members'],'1')
        self.assertEqual(len(json.loads(json.loads(self.helper_call('show').stdout)['values']['members'])),2)

    def test_generator_delegates_to_original_parser(self):
        sys.path.insert(0,str(ROOT/'kws/lx06-installer/scripts/bridge-generator'))
        from roster_selection_draft import declaration
        self.assertEqual(json.loads(declaration(bound_schema(),self.helper)),bound_schema())
        bad=bound_schema();bad['default_bindings'][0]['selection']['maxSelected']=3
        with self.assertRaises(ValueError):declaration(bad,self.helper)

    def test_original_8192_record_unknown_values_and_atomic_capacity(self):
        s,v=self.save_roster();record=json.loads(self.record.read_bytes())
        record['synthetic_reserved']=''
        record['synthetic_reserved']='x'*(8192-len(encoded(record).encode())-10)
        self.record.write_text(encoded(record));self.record.chmod(0o600)
        before=self.record.read_bytes(),self.record.stat().st_ino
        rows=deepcopy(s['repeat_inputs'][0]['default']);rows[0]['fields']['detail']='example '*8
        v['members']=encoded(rows)
        self.assertEqual(self.helper_call('save',v).returncode,2)
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),before)
        self.assertEqual(self.helper_call('show').returncode,0)

    def test_original_signed_gain_control_and_run_environment_preserved(self):
        s=roster_schema();s['fields'].extend([
            dict(name='gain',label='示例增益',type='number',widget='slider',min=-12,max=12,step=0.01,
                 precision=2,default='0.00',env='EXAMPLE_GAIN'),
            dict(name='interrupt',label='示例打断',type='select',options=['0','1'],default='0',env='EXAMPLE_INTERRUPT')])
        s['actions'][0]['fields'].extend(['gain','interrupt']);self.script_for(s)
        v=dict(use_members='1',members=s['fields'][1]['default'],gain='-3.25',interrupt='1')
        self.assertEqual(self.helper_call('save',v).returncode,0)
        result=self.helper_call('run',extra=('/usr/bin/printenv','EXAMPLE_GAIN','EXAMPLE_INTERRUPT'))
        self.assertEqual(result.returncode,0);self.assertEqual(result.stdout,'-3.25\n1\n')
        before=self.record.read_bytes();v['gain']='12.01'
        self.assertEqual(self.helper_call('save',v).returncode,2);self.assertEqual(self.record.read_bytes(),before)

    def test_reupload_preserves_saved_empty_roster_and_incompatible_type_bytes(self):
        s,v=self.save_roster(rows=[]);before=self.record.read_bytes()
        s['title']='示例重新生成';self.script_for(s)
        result=self.helper_call('show');self.assertEqual(result.returncode,0)
        self.assertEqual(json.loads(result.stdout)['values']['members'],'[]')
        self.assertEqual(self.record.read_bytes(),before)
        s['fields'][0]['options']=['yes','no'];s['fields'][0]['default']='yes';s['conditions'][0]['equals']='yes'
        self.script_for(s);self.assertEqual(self.helper_call('run',extra=('/usr/bin/true',)).returncode,2)
        self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual(self.helper_call('restore',extra=('use_members',)).returncode,0)
        self.assertEqual(json.loads(self.helper_call('show').stdout)['values']['members'],'[]')

    def test_original_dirty_preview_preserves_edit_in_actual_node_modal(self):
        self.node_modal(hidden_action=False)

    def test_hidden_action_invocation_is_rejected_in_actual_node_modal(self):
        self.node_modal(hidden_action=True)

    def test_actual_repeat_editor_dirty_load_and_saved_condition_gate(self):
        self.node_modal(hidden_action=False,roster=True)

    def test_actual_row_conditions_and_default_preview_preserve_dirty_rows(self):
        self.node_modal(hidden_action=False,roster=True,row_conditions=True)

    def node_modal(self, hidden_action,roster=False,row_conditions=False):
        # Execute the verbatim modal. The only substitutes are DOM and API I/O,
        # not a copied renderer, parser, preparation object or permission check.
        page = (WEB/'index.html').read_text(encoding='utf-8')
        start = page.index('  let tokenEntry = null;')
        end = page.index('  /* ---------- End script extension modal ---------- */', start)
        modal = page[start:end]+'''\n globalThis.entry = {
          open:openExtension, close:closeExtension, execute:extensionExecute,
          result:extensionRenderResult, inputs:extensionInputs, dirty:extensionDirty,
          expect:()=>{extensionExpectValues=true;}, get schema(){return extensionSchema;}
        };'''
        source = r'''
const assert=require('node:assert/strict'),vm=require('node:vm');
const data=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
class Element {
 constructor(tag='div'){this.tagName=tag.toUpperCase();this.children=[];this.dataset={};
  this.value='';this.hidden=false;this.disabled=false;this.type='';this.attrs={};this.events={};}
 append(...nodes){this.children.push(...nodes);} replaceChildren(...nodes){this.children=[];this.append(...nodes);}
 addEventListener(k,fn){(this.events[k]??=[]).push(fn);} setAttribute(k,v){this.attrs[k]=String(v);}
 removeAttribute(k){delete this.attrs[k];} getAttribute(k){return this.attrs[k]??null;}
 querySelectorAll(selector){const tags=selector.split(',').map(x=>x.toUpperCase()),out=[];
  for(const n of this.children)if(typeof n==='object'){if(tags.includes(n.tagName))out.push(n);out.push(...n.querySelectorAll(selector));}return out;}
 focus(){} reportValidity(){return true;} scrollIntoView(){} getClientRects(){return [1];}
}
(async()=>{
 const nodes=new Map(),$=id=>{if(!nodes.has(id))nodes.set(id,new Element());return nodes.get(id);};
 const schema=data.schema || {version:1,title:'示例设置',fields:[{name:'value',label:'示例值',type:'text',default:'示例成员甲'}],
  actions:[{id:'save',label:'保存',fields:['value']},{id:'inspect',label:'查看',fields:[]}],
  flow:{initial:'edit',steps:[{id:'edit',title:'编辑',fields:['value'],actions:['save']},
                             {id:'inspect',title:'查看',fields:[],actions:['inspect']}]}};
 const calls=[];
 const context={$,TextEncoder,URL,structuredClone,document:{createElement:t=>new Element(t),addEventListener(){}},
  codeCopyButton:()=>new Element('button'),poller:{cancel(){},every(){throw Error('unexpected background work');}},
  api:async(path,body)=>{if(body){calls.push(body);return {ok:true};}
    return path.includes('/state?')?{ok:true,running:false,exit:0}:{ok:true,schema};}};
 vm.createContext(context);vm.runInContext(data.modal,context);
 const e=context.entry;await e.open('example.sh',new Element('button'));
 if(data.schema){
  const input=e.inputs.get('members'),control=e.inputs.get('use_members');
  assert.equal(input.hidden,true,'encoded storage is replaced by row controls');
  const label=input.extensionLabel,box=label.children[2];
  assert.equal(box.children.length,2);
  const name=box.children[0].children[0].children[1];name.value='示例编辑甲';
  for(const fn of name.events.input)fn();
  assert.equal(JSON.parse(input.value)[0].fields.name,'示例编辑甲');
  e.expect();e.result({running:false,exit:0,event:{values:{members:JSON.stringify(schema.repeat_inputs[0].default),use_members:'0'}}});
  assert.equal(JSON.parse(input.value)[0].fields.name,'示例编辑甲','load must preserve edited row objects');
  assert.equal(label.hidden,true);const add=label.children[3];assert.equal(add.disabled,true);
  const before=input.value;for(const fn of add.events.click)fn();assert.equal(input.value,before);
  control.value='1';for(const fn of control.events.change)fn();assert.equal(label.hidden,false);
  await e.execute(e.schema.actions.find(a=>a.id==='inspect'));
  assert.equal(calls.length,0,'unsaved preview must not enable saved-condition action');
  const remove=box.children[1].children.find(c=>c.tagName==='BUTTON'&&c.textContent==='减一行');
  for(const fn of remove.events.click)fn();assert.equal(JSON.parse(input.value).length,1);
  for(const fn of add.events.click)fn();assert.equal(JSON.parse(input.value).length,2);
  assert.equal(new Set(JSON.parse(input.value).map(r=>r.id)).size,2);
  assert.equal(input.extensionValidate(),true,'new entirely empty draft row may be pruned at save');
  if(data.row_conditions){
    const newRow=box.children[1],details=newRow.children[1],active=newRow.children[2].children[1];
    assert.equal(details.hidden,true,'new row applies its own saved-declaration condition');
    active.value='1';for(const fn of active.events.change)fn();
    assert.equal(details.hidden,false,'same-row draft change updates field/group visibility');
    active.value='0';for(const fn of active.events.change)fn();assert.equal(details.hidden,true);
    const restore=label.children[4];for(const fn of restore.events.click)fn();
    assert.equal(input.value,JSON.stringify(schema.repeat_inputs[0].default));
    assert.equal(e.dirty.has('members'),true,'defaults remain an unsaved explicit preview');
    e.expect();e.result({running:false,exit:0,event:{values:{members:'[]'}}});
    assert.equal(input.value,JSON.stringify(schema.repeat_inputs[0].default),'later load preserves preview');
    assert.equal(calls.length,0,'preview is never an implicit save or execution');
  }
 } else if(data.hidden){
  const button=$('extensionActions').children.find(b=>b.extensionAction==='inspect');
  assert.equal(button.hidden,true,'original flow actually hides the action');
  await e.execute(e.schema.actions.find(a=>a.id==='inspect'));
  assert.equal(calls.length,0,'hidden action must be rejected before original API invocation');
 } else {
  const input=e.inputs.get('value');input.value='示例成员乙';e.dirty.add('value');e.expect();
  e.result({running:false,exit:0,event:{values:{value:'示例成员甲'}}});
  assert.equal(input.value,'示例成员乙');assert.equal(calls.length,0);
 }
 e.close();process.stdout.write('original modal assertion passed\n');
})().catch(e=>{process.stderr.write(e.stack+'\n');process.exitCode=1;});
'''
        schema=roster_schema() if roster else None
        if row_conditions:
            schema['row_types'][0]['fields'].append(dict(name='active',label='示例显示',type='select',options=['0','1'],display_only=True))
            schema['row_types'][0]['fields'][1]['group']='example_details'
            schema['conditions'].append(dict(id='active_row',source='row.active',equals='1'))
            schema['visibility'].append(dict(target='row_types.member_row.groups.example_details',conditions=['active_row']))
            for i,row in enumerate(schema['repeat_inputs'][0]['default']):row['fields']['active']=str(1-i)
            schema['fields'][1]['default']=encoded(schema['repeat_inputs'][0]['default'])
            self.script_for(schema)
            self.assertEqual(self.lib.a09_read(os.fsencode(self.script)),1,'UI uses a declaration accepted by the actual native parser')
        result = subprocess.run(['node', '-e', source],
            input=encoded(dict(modal=modal, hidden=hidden_action,schema=schema,row_conditions=row_conditions)), capture_output=True,
            text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)


if __name__ == '__main__':
    unittest.main()
