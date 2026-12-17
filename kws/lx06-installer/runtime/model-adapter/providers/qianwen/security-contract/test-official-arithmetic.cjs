/* Offline fixture only. Executes the public SDK arithmetic with synthetic
 * state inside a fresh VM that has no fetch, require, timer, DOM or storage
 * bridge. No init/register/refresh/UMID/fingerprint method is ever called.
 * A synthetic document.cookie supplies only a fixture user-hash string.
 */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../../../../../');
const cached = path.join(root, 'build/rc24-account-research/qianwen-public/7542.js');
let sdk = fs.readFileSync(cached, 'utf8');
assert.equal(crypto.createHash('sha256').update(sdk).digest('hex'),
    'ca861f0343fa9692b7824afd37bbcb11383b843655b3ddc4427693aae2da1825');
const anchor = 'let es=new en;function ea';
assert.equal(sdk.split(anchor).length, 2);
sdk = sdk.replace(anchor, 'let es=new en;t.__fixture=es;function ea');
const context = vm.createContext({TextEncoder,
    navigator: Object.freeze({userAgent:'LX06-offline-arithmetic-fixture',language:'zh-CN',languages:['zh-CN'],plugins:[]}),
    document: {cookie: 'tongyi_sso_ticket_hash=fixture-kp'},
    console: Object.freeze({log() { throw new Error('unexpected SDK log'); }})});
vm.runInContext(sdk, context, {timeout: 1000});
const factory = context.webpackChunk_ali_qianwen_web[0][1][324981];
const exportsFixture = {};
const webpack = () => { throw new Error('dependency access forbidden'); };
webpack.r = () => {};
webpack.d = (target, fields) => Object.keys(fields).forEach(key =>
    Object.defineProperty(target, key, {get: fields[key]}));
try { factory({}, exportsFixture, webpack); }
catch (error) { process.stderr.write(error.name + ': SDK fixture construction failed\n'); process.exit(1); }
const instance = exportsFixture.__fixture;
assert(instance);
assert.equal(vm.runInContext('typeof fetch + ":" + typeof require + ":" + typeof setTimeout', context),
    'undefined:undefined:undefined');
const cases = [
    {name: 'utf8-body', device:'fixture-device', version:'1.0.0', kp:'fixture-kp',
     data: {biz_id:'ai_qwen', req_id:'fixture-request', nonce:'fixture-nonce', timestamp:1900000000123},
     sacsft:'fixture-server-issued-token', timestamp:'1900000000456',
     body:'{"messages":[{"content":"请介绍北京故宫。"}]}'},
    {name: 'no-body', device:'fixture-device', version:'1.0.0', kp:'fixture-kp',
     data: {biz_id:'ai_qwen', nonce:'fixture-next', timestamp:1900000001000},
     sacsft:'fixture-next-token', timestamp:'1900000001123', body:''},
    {name: 'order-and-escaped-bytes', device:'fixture-device-2', version:'1.0.0', kp:'fixture-kp',
     data: {req_id:'fixture-A', biz_id:'ai_qwen', nonce:'fixture-B', timestamp:1900000002000},
     sacsft:'fixture-token/plus+=', timestamp:'1900000002123', body:'{"text":"line\\n\\\"quote\\\""}'},
];
(async () => {
    const output = [];
    for (const input of cases) {
        instance.config.businessScene = 'qwen_web';
        instance.businessSceneInfoList.qwen_web = {'eo-clt-dvidn':input.device,
            'eo-clt-actkn':'fixture-active', 'eo-clt-snver':'fixture-version'};
        instance.config.ve = input.version;
        // These are explicit fixture stubs, not provider-registration results.
        instance.millisTimeStamp = {getTimeStamp: async () => Number(input.timestamp)};
        instance.getBaxiaSacsft = async () => input.sacsft;
        const values = Object.keys(input.data).map(key => input.data[key]).join('');
        const direct = await instance.calculateSignature(input.device, input.version, values,
            input.sacsft, Number(input.timestamp), input.body || undefined);
        const headers = await instance.getAuthData({data:input.data,scene:'qwen_chat',body:input.body || undefined});
        assert.equal(direct.sign, headers.headers['clt-acs-sign']);
        assert.equal(direct.bodySign || '', headers.headers['clt-acs-bfg'] || '');
        assert.equal(headers.headers['clt-acs-request-params'], Object.keys(input.data).join(','));
        output.push({...input, values, sign:direct.sign, body_sign:direct.bodySign || ''});
    }
    assert.equal(instance.triggerInit, false);
    process.stdout.write(JSON.stringify({kind:'official-sdk-arithmetic-only',
        sdk_sha256:'ca861f0343fa9692b7824afd37bbcb11383b843655b3ddc4427693aae2da1825',
        registered_device:false, browser_fingerprint:false, accounts:false, network:false,
        cases:output}, null, 2) + '\n');
})().catch(error => {process.stderr.write(error.name + ': offline fixture failed\n'); process.exitCode=1;});
