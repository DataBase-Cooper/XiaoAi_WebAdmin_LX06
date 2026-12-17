const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(process.argv[2] || path.join(__dirname, 'index.html'), 'utf8');
function element() {
  return {classList:{add(){}},setAttribute(){},querySelectorAll(){return []},children: [], append(...items) { this.children.push(...items); },
    appendChild(item) { this.append(item); }, addEventListener() {}};
}
const appsList = element();
const context = {document: {getElementById:element,createElement: element}, appsList, appsCount: element(), refreshAutostart() {}};
const code = html.slice(html.indexOf('  const formatBytes ='), html.indexOf('  /* ---------- Copyable codes:'));
vm.runInNewContext(code + '\nrefreshAppsFromStatus({apps:[{name:"versioned.sh",version:"V20261202-sh66",extension:1},'+
  '{name:"old.sh"},{name:"malformed.sh",version:"<img>"}]});', context);
const part = (index,name) => appsList.children[index].children.find(n=>n.className===name);
const details = index => part(index,'app-meta').children;
assert.equal(details(0)[2].className, 'app-deployed');
assert.equal(details(0)[0].textContent, '版本号 V20261202-sh66');
assert.equal(details(1)[0].textContent, '版本号 未标注');
assert.equal(details(2)[0].textContent, '版本号 未标注');
assert.deepEqual(part(0,'app-acts').children.map(button => button.textContent),['配置','日志','卸载']);
assert.match(html,/\.script-row \.app-version/);
console.log('PASS script version before deployment time, legacy fallback and existing actions');
