const { test, beforeEach, afterEach } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const postComment = require('../scripts/comment.cjs');
let directory;
const keys = ['DEVSCOPE_GRADE', 'DEVSCOPE_COMPACT', 'DEVSCOPE_COMPARISON_REPORT', 'DEVSCOPE_SCAN_TIME'];
let saved;
beforeEach(() => {
  saved = Object.fromEntries(keys.map(key => [key, process.env[key]]));
  directory = fs.mkdtempSync(path.join(os.tmpdir(), 'devscope-comment-'));
  process.env.DEVSCOPE_GRADE = 'B';
  process.env.DEVSCOPE_COMPACT = 'Devscope: B';
  delete process.env.DEVSCOPE_COMPARISON_REPORT;
});
afterEach(() => {
  fs.rmSync(directory, { recursive: true, force: true });
  for (const key of keys) {
    if (saved[key] === undefined) delete process.env[key];
    else process.env[key] = saved[key];
  }
});
function client(comments = []) {
  const calls = { created: [], updated: [], warnings: [] };
  const github = {
    paginate: async () => comments,
    rest: { issues: {
      listComments: () => {},
      createComment: async data => calls.created.push(data),
      updateComment: async data => calls.updated.push(data),
    } },
  };
  return { github, context: { repo: { owner: 'owner', repo: 'repo' }, issue: { number: 7 } },
    core: { warning: message => calls.warnings.push(message) }, calls };
}
function report(text) {
  process.env.DEVSCOPE_COMPARISON_REPORT = path.join(directory, 'comparison.md');
  fs.writeFileSync(process.env.DEVSCOPE_COMPARISON_REPORT, text);
}
test('creates report with literal comparison content', async () => {
  const text = '## Devscope PR comparison\n| Lines | 1 | 3 | +2 |\n`file${notExecuted}.py`';
  report(text);
  const api = client();
  await postComment(api);
  assert.ok(api.calls.created[0].body.includes(text));
  assert.equal(api.calls.created[0].issue_number, 7);
});
test('updates the existing bot report and ignores matching human comments', async () => {
  const api = client([
    { id: 1, user: { type: 'User' }, body: '<!-- devscope-action-comment -->' },
    { id: 2, user: { type: 'Bot' }, body: '<!-- devscope-action-comment -->' },
  ]);
  await postComment(api);
  assert.equal(api.calls.updated[0].comment_id, 2);
  assert.equal(api.calls.created.length, 0);
});
test('without comparison preserves normal report', async () => {
  const api = client();
  await postComment(api);
  assert.ok(api.calls.created[0].body.includes('**Heuristic grade:** B'));
  assert.ok(!api.calls.created[0].body.includes('PR comparison'));
});
test('read-only tokens skip comments without failing analysis', async () => {
  const api = client();
  api.github.paginate = async () => { throw { status: 403 }; };
  await postComment(api);
  assert.equal(api.calls.warnings.length, 1);
});
test('other API failures remain visible', async () => {
  const api = client();
  api.github.paginate = async () => { throw { status: 500 }; };
  await assert.rejects(postComment(api));
});
test('large comparisons fit comment limits and point to the full summary', async () => {
  report('x'.repeat(100000));
  const api = client();
  await postComment(api);
  assert.ok(api.calls.created[0].body.length < 60000);
  assert.ok(api.calls.created[0].body.includes('full job summary'));
});

test('scan time is rounded for readable comments', async () => {
  process.env.DEVSCOPE_SCAN_TIME = '0.01206064224243164';
  const api = client();
  await postComment(api);
  assert.ok(api.calls.created[0].body.includes('**Scan time:** 0.01s'));
  assert.ok(!api.calls.created[0].body.includes('0.01206064224243164'));
});
