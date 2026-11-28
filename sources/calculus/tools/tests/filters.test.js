/* tests/filters.test.js — 筛选面板的**分面计数**（2026-11-29 新增）
 *
 * 【这个测试在防什么】
 * 2026-11-29 浏览器实答抓到：勾了「填空」之后，同一个面板上同时出现
 * 「当前筛选命中 30 题」和「基础(229)」—— 229 > 30，数学上不可能。
 * 根因：chip 上的括号数字统计的是**全库题量**，不是「按其余筛选条件统计」。
 * 修法：标准分面计数（faceted count）——每个维度的题量只按**其余**维度的
 *       当前筛选统计。
 *
 * 【为什么必须驱动真实代码】
 * 「grep 源码里有没有 facetCounts」＝拿参数重放自己：把函数改名门禁就瞎了。
 * 这里装载**真实的 core/session.js 与 ui/filters.js**，真的改筛选条件、
 * 真的调用 filters.build()，然后断言**面板上渲染出来的那个数**。
 *
 * 口径（写在这里，免得以后又有人按自己的理解改）：
 *   · 没动过的那一行，几个选项的数加起来＝当前筛选命中数；
 *   · 正在改的那一行，数字是 what-if（切到这个选项会得到多少题）。
 */
'use strict';

const test = require('node:test');
const assert = require('node:assert');
const H = require('./harness.js');

const CATALOG = {
  chapters: [{ n: 1, title: '第1章' }, { n: 2, title: '第2章' }],
  secKeys: ['1.1'],
  typeGroups: [
    { key: 'single', label: '单选', rank: 0 },
    { key: 'multi', label: '多选', rank: 1 },
    { key: 'blank', label: '填空', rank: 2 }
  ],
  diffs: [
    { key: 'basic', label: '基础', rank: 0 },
    { key: 'medium', label: '中等', rank: 1 },
    { key: 'hard', label: '困难', rank: 2 }
  ],
  kinds: ['textbook'],
  knowledgePoints: [{ key: '1.1', label: '函数与极限', chapter: 1 }]
};

/** 全库 6 题：单选 3（基础1/中等2）、多选 3（基础1/困难2） */
function bank() {
  const mk = (id, typeGroup, difficulty, chapter) => H.mkQ({
    id: id, type: typeGroup, typeGroup: typeGroup, difficulty: difficulty,
    chapter: chapter, knowledgePoint: '1.1', knowledgePoints: ['1.1'],
    stem: '题干 ' + id
  });
  return [
    mk('t1', 'single', 'basic', 1),
    mk('t2', 'single', 'medium', 1),
    mk('t3', 'multi', 'basic', 1),
    mk('t4', 'multi', 'hard', 2),
    mk('t5', 'multi', 'hard', 2),
    mk('t6', 'single', 'medium', 2)
  ];
}

function setup() {
  global.document = H.fakeDocument();
  const QX = H.loadCoreAndUi();
  QX.store.load('b');
  QX.session.init({ store: QX.store, bus: QX.bus, judge: QX.judge, catalog: CATALOG });
  QX.stats.init({ store: QX.store, session: QX.session });
  const questions = bank();
  QX.session.setQuestions(questions);
  QX.session.ensureSession();
  QX.filters.init({
    dom: QX.dom, session: QX.session, store: QX.store,
    catalog: CATALOG, onChange: function () {}
  });
  QX.filters.tally(questions);
  QX.filters.build();
  return { QX: QX, questions: questions };
}

/** 读某个维度下**渲染出来**的 chip：[{label, count}]，count 是 '(N)' 里的 N */
function readChips(id) {
  const box = document.getElementById(id);
  return (box.children || []).map((b) => ({
    label: b.children[0] ? String(b.children[0].nodeValue || '') : '',
    count: b.children[1] ? parseInt(String(b.children[1].textContent || '').replace(/[^\d]/g, ''), 10) : NaN
  }));
}

function sum(list) {
  return list.reduce((s, c) => s + (c.count || 0), 0);
}

test('filters：没筛选时 chip 计数＝全库题量', () => {
  const { QX } = setup();
  assert.strictEqual(QX.filters.countOf('diffs', 'basic'), 2);
  assert.strictEqual(QX.filters.countOf('diffs', 'medium'), 2);
  assert.strictEqual(QX.filters.countOf('diffs', 'hard'), 2);
});

test('filters：勾了「多选」后难度计数只算多选那几题（分面计数）', () => {
  const { QX } = setup();
  QX.session.raw.filter.types = ['multi'];
  QX.filters.build();                     // 真实路径：筛选变了就重绘面板
  assert.strictEqual(QX.filters.countOf('diffs', 'basic'), 1,
    '「基础」应只数多选题里的基础题（1 题），不是全库的 2 题');
  assert.strictEqual(QX.filters.countOf('diffs', 'hard'), 2);
  assert.strictEqual(QX.filters.countOf('diffs', 'medium'), 0);
});

test('filters：面板上渲染出来的难度 chip 之和＝当前筛选命中数', () => {
  const { QX } = setup();
  QX.session.raw.filter.types = ['multi'];
  QX.filters.build();
  const diffs = readChips('f-diffs');
  assert.strictEqual(sum(diffs), 3, '难度行之和应＝当前筛选命中数（3），实际：' + JSON.stringify(diffs));
  const types = readChips('f-types');
  const multi = types.filter((c) => c.label === '多选')[0];
  assert.ok(multi, '「多选」chip 必须在');
  assert.strictEqual(multi.count, 3, '「多选」chip 上的数应＝当前筛选命中数');
});

test('filters：章节维度同样按分面口径统计', () => {
  const { QX } = setup();
  QX.session.raw.filter.types = ['multi'];
  QX.filters.build();
  assert.strictEqual(QX.filters.countOf('chapters', '1'), 1);
  assert.strictEqual(QX.filters.countOf('chapters', '2'), 2);
});

test('session.passes：ignoreDim 会跳过该维度的约束（分面计数的前提）', () => {
  const { QX, questions } = setup();
  const f = QX.session.raw.filter;
  f.types = ['multi'];
  assert.strictEqual(QX.session.passes(questions[0], f), false,
    '不忽略时：单选题不该命中「多选」筛选');
  assert.strictEqual(QX.session.passes(questions[0], f, 'types'), true,
    '忽略题型维度时：单选题应通过（分面计数用它统计别的维度）');
  assert.strictEqual(QX.session.passes(questions[2], f, 'types'), true);
});

test('session.facetCounts：按其余维度统计，且各维度之和自洽', () => {
  const { QX, questions } = setup();
  const f = QX.session.raw.filter;
  f.types = ['multi'];
  const diffs = QX.session.facetCounts(questions, f, 'diffs');
  // 没有多选题落在「中等」上 ⇒ 这个键根本不会出现（界面上按 0 显示）
  assert.deepStrictEqual(diffs, { basic: 1, hard: 2 });
  QX.filters.recount();
  assert.strictEqual(QX.filters.countOf('diffs', 'medium'), 0);
  const total = Object.keys(diffs).reduce((s, k) => s + diffs[k], 0);
  assert.strictEqual(total, 3, '难度维度之和应＝当前筛选命中数');
});

test('filters：已选中的 chip 即使变成 0 题也必须留着（用户还得能取消它）', () => {
  const { QX } = setup();
  QX.session.raw.filter.types = ['multi'];
  QX.session.raw.filter.diffs = ['basic'];
  QX.filters.build();
  const labels = readChips('f-diffs').map((c) => c.label);
  assert.ok(labels.indexOf('基础') >= 0, '已选中的「基础」不得被隐藏');
});
