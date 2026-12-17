"""Same official result -> explicit scalar defaults -> owner caps -> original take."""
import ctypes as C
import inspect
import os
import subprocess
import unittest

import test_recognition_instruction_draft as prior
from test_expression_declaration_draft import Param

DRAFT=prior.DRAFT
Delivery=prior.prior.Delivery


class Field(C.Structure):
    _fields_=[('name',C.c_char*17),('captured',C.c_int),('completion',C.c_int),
              ('required',C.c_int),('has_default',C.c_int),('scalar_type',C.c_int),('default_value',C.c_char*257)]


class Arg(C.Structure):
    _fields_=[('key',C.c_char*81),('field',C.c_int),('required',C.c_int),
              ('has_default',C.c_int),('scalar_type',C.c_int),('constant',C.c_char*257),('default_value',C.c_char*257)]


class Plan(C.Structure):
    _fields_=[('script',C.c_char*65),('app',C.c_char*81),('op',C.c_char*81),
              ('index',C.c_int),('line',C.c_int),('branch',C.c_int),
              ('fields',C.c_size_t),('args',C.c_size_t),('field',Field*8),
              ('arg',Arg*32),('prompt',C.c_char*257)]


class Values(C.Structure):
    _fields_=[('app',C.c_char*81),('op',C.c_char*81),('count',C.c_size_t),
              ('params',Param*32),('scalar_types',C.c_int*32),('missing_fields',C.c_uint),('missing_args',C.c_uint)]


class ParameterPreparation(unittest.TestCase):
    HEADER_STAGE=True
    for _name in ('run_patch','multipart','wire','receive_all','values','attempt','attach',
                  'decode','peer','record_for','bind','send','done','unchanged','hook','put',
                  'source_acquire','source_release','source_send','snapshot_files','assert_free',
                  'effects','run_caller','fixture','poll','take','script_for','policy','start','stats',
                  'run_event'):
        locals()[_name]=inspect.getattr_static(prior.RecognitionInstruction,_name)
    final=prior.prior.RecognitionRouter.final

    @classmethod
    def setUpClass(cls):
        prior.RecognitionInstruction.setUpClass.__func__(cls)
        for name in ('parameter-preparation.h','parameter-preparation.inc','test-parameter-preparation.c'):
            (cls.work/name).write_bytes((DRAFT/name).read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-parameter-preparation.c"\n')
        cls.command+=['-DLX06_PARAMETER_PREPARATION_FIXTURE']
        old=cls.lib;cls.preparation_runners=[]
        for name,flags in (('parameter-preparation.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('parameter-preparation-runner',['-DPARAMETER_PREPARATION_RUNNER']),
            ('parameter-preparation-sanitized',['-DPARAMETER_PREPARATION_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.preparation_runners.append(cls.work/name)
        for name,fn in old.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=fn.argtypes;getattr(cls.lib,name).restype=fn.restype
        cls.lib.ps_set.argtypes=[C.POINTER(Plan)]
        cls.lib.ps_event.argtypes=[C.c_char_p,C.c_size_t]
        for name in ('ps_values','ps_output'):getattr(cls.lib,name).argtypes=[C.POINTER(Values)]
        cls.lib.ps_hit.argtypes=[C.POINTER(Delivery)]

    def setUp(self):
        prior.RecognitionInstruction.setUp(self);self.lib.ps_reset()

    def tearDown(self):
        self.lib.ps_dispose();prior.RecognitionInstruction.tearDown(self)

    def plan(self,captured=True):
        p=Plan(script=b'demo.sh',app=b'demo',op=b'perform',index=1,line=1,branch=1,fields=1,args=1)
        p.field[0]=Field(name=b'query',captured=int(captured),completion=int(not captured))
        p.arg[0]=Arg(key=b'value',field=0,required=1)
        return p

    def add_field(self,p,name,required=0,default=None,captured=False):
        i=p.fields;p.fields+=1
        p.field[i]=Field(name=name.encode(),captured=int(captured),completion=int(not captured),required=required)
        if default is not None:p.field[i].has_default=1;p.field[i].default_value=default.encode()
        return i

    def add_arg(self,p,key,field=-1,required=0,default=None,constant=None):
        i=p.args;p.args+=1;p.arg[i]=Arg(key=key.encode(),field=field,required=required)
        if default is not None:p.arg[i].has_default=1;p.arg[i].default_value=default.encode()
        if constant is not None:p.arg[i].constant=constant.encode()
        return i

    def stage(self,p=None,text='点播 A => B，C！',expected=0,option=0):
        self.start();self.final(text);self.lib.ps_set(C.byref(p or self.plan()));self.lib.ps_option(option)
        self.assertEqual(self.lib.ps_start(),expected)

    def output(self,pending=False):
        out=Values();getattr(self.lib,'ps_values' if pending else 'ps_output')(C.byref(out))
        return out,{v.key.decode():v.value.decode() for v in out.params[:out.count]}

    def assert_failed(self):
        self.assertEqual(self.lib.ps_stat(0),4);self.assertEqual(self.lib.ps_is_erased(),1)
        self.assertEqual(self.lib.ps_stat(3),0)

    def test_raw_capture_constant_and_unique_variable_default_same_result(self):
        p=self.plan();i=self.add_field(p,'from',required=1,default='示例默认出发地')
        self.add_arg(p,'origin',i,required=1);self.add_arg(p,'mode',constant='示例方式')
        self.stage(p);self.assertEqual(self.lib.ps_stat(0),1);self.assertEqual(self.lib.ps_take(),0)
        out,params=self.output()
        self.assertEqual((out.app,out.op,params),(b'demo',b'perform',{
            'value':'A => B，C','origin':'示例默认出发地','mode':'示例方式'}))
        self.assertEqual(self.stats()[-1],1);self.assertEqual(self.lib.ps_is_erased(),1)
        self.assertLess(self.lib.ps_take(),0);self.assertEqual(self.lib.ps_stat(3),1)

    def test_user_value_beats_variable_default_and_is_not_normalized(self):
        p=self.plan();p.field[0].has_default=1;p.field[0].default_value=b'default'
        self.stage(p);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C'})

    def test_parameter_default_is_explicit_and_optional_missing_is_omitted(self):
        p=self.plan();i=self.add_field(p,'address');j=self.add_field(p,'phone')
        self.add_arg(p,'address',i,default='示例地址占位');self.add_arg(p,'phone',j)
        self.stage(p);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C','address':'示例地址占位'})

    def test_missing_arbitrary_required_fields_and_params_share_one_pending_object(self):
        p=self.plan();i=self.add_field(p,'from',required=1);j=self.add_field(p,'channel')
        self.add_arg(p,'origin',i,required=1);self.add_arg(p,'transport',j,required=1)
        p.prompt='请补充示例出发地和通道'.encode();self.stage(p)
        self.assertEqual(self.lib.ps_stat(0),2)
        out,params=self.output(pending=True)
        self.assertEqual((out.missing_fields,out.missing_args,params),(2,6,{'value':'A => B，C'}))
        self.assertLess(self.lib.ps_take(),0);self.assertEqual(self.lib.ps_stat(3),0)

    def test_explicit_exact_residual_can_prepare_missing_required_value(self):
        self.script_for('demo.sh','我要听');self.start();self.final('我要听')
        p=self.plan(False);p.index=p.line=0;p.branch=-1;p.field[0].required=1
        self.lib.ps_set(C.byref(p));self.assertEqual(self.lib.ps_start(),0)
        self.assertEqual(self.lib.ps_stat(0),2);self.assertLess(self.lib.ps_take(),0)

    def test_implicit_incomplete_cannot_be_repaired_by_default(self):
        self.start();self.assertEqual(self.final('点播').status,3)
        p=self.plan();p.field[0].has_default=1;p.field[0].default_value=b'default'
        self.lib.ps_set(C.byref(p));self.assertLess(self.lib.ps_start(),0);self.assert_failed()

    def test_undeclared_capture_or_missing_expected_capture_rejects(self):
        for kind in ('unknown','missing'):
            with self.subTest(kind=kind):
                self.setUp();p=self.plan()
                if kind=='unknown':p.field[0].name=b'other'
                else:self.add_field(p,'other',captured=True,default='never-repair')
                self.stage(p,expected=-1);self.assert_failed()

    def test_missing_unselected_branch_reference_requires_explicit_completion(self):
        p=self.plan();i=self.add_field(p,'who');p.field[i].completion=0
        self.add_arg(p,'recipient',i,required=1);self.stage(p,expected=-1);self.assert_failed()

    def test_variable_and_parameter_default_conflict_rejected_even_with_capture(self):
        p=self.plan();p.field[0].has_default=1;p.field[0].default_value=b'one'
        p.arg[0].has_default=1;p.arg[0].default_value=b'two'
        self.stage(p,expected=-1);self.assert_failed()

    def test_invalid_user_value_is_not_silently_replaced_by_default(self):
        p=self.plan();p.field[0].has_default=1;p.field[0].default_value=b'valid'
        self.stage(p,text='点播INVALID',expected=-1);self.assert_failed()

    def test_invalid_unused_default_still_rejected_by_owner_validation(self):
        p=self.plan();p.field[0].has_default=1;p.field[0].default_value=b'INVALID'
        self.stage(p,expected=-1);self.assert_failed()

    def test_empty_default_duplicate_targets_and_bad_refs_refuse_whole_plan(self):
        for kind in ('empty','duplicate','bad_ref','bad_bool','name','constant_default'):
            with self.subTest(kind=kind):
                self.setUp();p=self.plan()
                if kind=='empty':p.field[0].has_default=1
                elif kind=='duplicate':self.add_arg(p,'value',0)
                elif kind=='bad_ref':p.arg[0].field=7
                elif kind=='bad_bool':p.field[0].completion=2
                elif kind=='name':p.field[0].name=b'Bad'
                else:p.arg[0].field=-1;p.arg[0].constant=b'fixed';p.arg[0].has_default=1;p.arg[0].default_value=b'other'
                self.stage(p,expected=-1);self.assert_failed()

    def test_selected_script_row_index_and_branch_are_bound(self):
        for name,value in (('script',b'other.sh'),('line',9),('index',0),('branch',0)):
            with self.subTest(name=name):
                self.setUp();p=self.plan();setattr(p,name,value)
                self.stage(p,expected=-1);self.assert_failed()

    def test_non_utf8_and_unterminated_plan_and_capture_are_refused(self):
        for kind in ('utf8','name','value','count','incomplete'):
            with self.subTest(kind=kind):
                self.setUp();p=self.plan();self.start();self.final('点播示例')
                if kind=='utf8':p.field[0].has_default=1;p.field[0].default_value=b'\xff'
                self.lib.ps_set(C.byref(p))
                if kind=='utf8':rc=self.lib.ps_start()
                else:rc=self.lib.ps_bad_capture({'name':1,'value':2,'count':3,'incomplete':4}[kind])
                self.assertLess(rc,0);self.assert_failed()

    def test_capacity_is_whole_request_refusal(self):
        for fields,args in ((9,1),(1,33)):
            self.setUp();p=self.plan();p.fields=fields;p.args=args
            self.stage(p,expected=-1);self.assert_failed()

    def test_max_argument_capacity_preserves_order_without_truncation(self):
        p=self.plan()
        for i in range(1,32):self.add_arg(p,f'arg_{i}',constant=f'example_{i}')
        self.stage(p);self.assertEqual(self.lib.ps_take(),0);out,params=self.output()
        self.assertEqual(out.count,32);self.assertEqual(list(params)[-1],'arg_31')

    def test_owner_source_snapshot_mutation_and_callback_cancel_revoke(self):
        for option in (1,4,5,6,8):
            with self.subTest(option=option):
                self.setUp();self.stage(expected=-1,option=option);self.assert_failed()

    def test_callback_reentrant_start_export_and_dispose_are_refused(self):
        for option in (2,7,10):
            with self.subTest(option=option):
                self.setUp();self.stage(option=option);self.assertLess(self.lib.ps_stat(4),0)
                self.assertEqual(self.lib.ps_take(),0);self.assertEqual(self.lib.ps_stat(3),1)

    def test_caller_plan_changes_after_capture_cannot_change_snapshot(self):
        self.stage(option=3);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C'})

    def test_source_change_after_preparation_blocks_export_and_preserves_output(self):
        self.stage();self.put(self.persistent/'other.sh',b'# changed\n')
        before=bytes(self.output()[0]);self.assertLess(self.lib.ps_take(),0)
        self.assertEqual(bytes(self.output()[0]),before);self.assertEqual(self.lib.ps_stat(3),0)

    def test_caps_are_rechecked_at_export_and_failure_cannot_retry(self):
        self.stage();self.lib.ps_option(9);self.assertLess(self.lib.ps_take(),0)
        self.assert_failed();self.assertLess(self.lib.ps_take(),0)

    def test_export_requires_original_consumed_delivery_and_unmodified_fields(self):
        for kind in range(1,6):
            self.setUp();self.stage();before=bytes(self.output()[0])
            self.assertLess(self.lib.ps_export_mutated(kind),0)
            self.assertEqual(bytes(self.output()[0]),before);self.assert_failed()

    def test_cancel_erases_pending_data_and_new_request_does_not_reuse_defaults(self):
        p=self.plan();i=self.add_field(p,'from',required=1)
        self.add_arg(p,'origin',i,required=1);self.stage(p);self.lib.ps_cancel();self.assert_failed()
        self.lib.ps_dispose();self.lib.ps_set(C.byref(self.plan()))
        self.assertEqual(self.lib.ps_start(),0);self.assertEqual(self.lib.ps_take(),0)
        self.assertEqual(self.output()[1],{'value':'A => B，C'})

    def test_missing_current_or_caps_callback_cannot_prepare(self):
        for kind in (1,2):
            self.setUp();self.start();self.final('点播示例');self.lib.ps_set(C.byref(self.plan()))
            self.assertLess(self.lib.ps_missing_callback(kind),0);self.assert_failed()

    def test_official_instruction_prepares_defaults_before_cancel_and_exports_once(self):
        self.start();p=self.plan();i=self.add_field(p,'from',default='示例出发地')
        self.add_arg(p,'origin',i,required=1);self.lib.ps_set(C.byref(p))
        data=rb'{"header":{"namespace":"SpeechRecognizer","name":"RecognizeResult","dialog_id":"prep"},"payload":{"is_final":true,"results":[{"text":"\u70b9\u64adExample"}]}}'
        self.assertEqual(self.lib.ps_event(data,len(data)),0)
        self.assertEqual(self.lib.oi_dialog_state(b'prep'),3);self.assertTrue(self.canceled.exists())
        self.assertEqual(self.output()[1],{'value':'Example','origin':'示例出发地'})
        self.assertEqual((self.lib.ps_stat(0),self.lib.ps_stat(3),self.stats()[-1]),(3,1,1))
        self.assertEqual(self.lib.ps_event(data,len(data)),0);self.assertEqual(self.lib.ps_stat(3),1)

    def test_official_required_missing_or_invalid_stops_before_cancellation(self):
        for invalid in (False,True):
            self.setUp();self.start();p=self.plan()
            i=self.add_field(p,'from',default='INVALID' if invalid else None)
            self.add_arg(p,'origin',i,required=1);self.lib.ps_set(C.byref(p))
            data=rb'{"header":{"namespace":"SpeechRecognizer","name":"RecognizeResult","dialog_id":"missing"},"payload":{"is_final":true,"results":[{"text":"\u70b9\u64adExample"}]}}'
            self.assertEqual(self.lib.ps_event(data,len(data)),0)
            self.assertFalse(self.canceled.exists());self.assertEqual(self.lib.ps_stat(3),0)
            self.assertEqual(self.lib.ps_stat(0),4 if invalid else 2);self.assertEqual(self.stats()[-1],1)

    def test_normal_and_sanitized_scalar_cycles(self):
        for runner in self.preparation_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1',
                     'UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertEqual(p.stderr,b'')
            self.assertIn(b'scalar ready=60 pending=60 caps_recheck_refusal=60 single_match=1 FD_stable=1 no_ASR=1',p.stdout)

    def test_fixture_macro_required(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_PARAMETER_PREPARATION_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-preparation.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'parameter preparation is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
