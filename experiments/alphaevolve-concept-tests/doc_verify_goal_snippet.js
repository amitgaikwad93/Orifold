#!/usr/bin/env node
const { execFileSync } = require('child_process');
const crypto = require('crypto');

// Hook into your existing Orifold geometry & contact verifier in src/
// Adjust import path if your verifier lives in a specific module under src/
const verifier = require('../src/verify'); // expects verifyFold(foldObj, req) -> { valid, reason }

function rand(min, max) {
  return min + (crypto.randomBytes(4).readUInt32BE(0) / 0xffffffff) * (max - min);
}

function generateSuite() {
  const cases = [];
  // Tier A: 75 cases (1D compression)
  for (let i = 0; i < 75; i++) {
    const W = rand(15, 30), H = rand(8, 15);
    const maxPanels = 12;
    cases.push({ tier: 'A', W, H, box: [rand(2.5, W * 0.5), H + 0.5, rand(8, 20)], maxPanels, feasible: true });
  }
  // Tier B: 88 cases (Dual-axis compression, standard budget)
  for (let i = 0; i < 88; i++) {
    const W = rand(16, 28), H = rand(16, 28);
    cases.push({ tier: 'B', W, H, box: [rand(4, W * 0.55), rand(4, H * 0.55), rand(4, 15)], maxPanels: 16, feasible: true });
  }
  // Tier C: 50 cases (Panel-starved frontier -> forces angled/Miura/creative folds)
  for (let i = 0; i < 50; i++) {
    const W = rand(18, 26), H = rand(18, 26);
    cases.push({ tier: 'C', W, H, box: [rand(5, W * 0.55), rand(5, H * 0.55), rand(4, 12)], maxPanels: 8, feasible: true });
  }
  // Tier D: 37 cases (Provably impossible: box smaller than smallest panel strip)
  for (let i = 0; i < 37; i++) {
    const W = rand(20, 30), H = rand(20, 30);
    const maxPanels = 6;
    const minPossibleStrip = Math.min(W, H) / maxPanels;
    const tiny = minPossibleStrip * 0.6;
    cases.push({ tier: 'D', W, H, box: [tiny, tiny, tiny], maxPanels, feasible: false });
  }
  return cases;
}

function main() {
  const suite = generateSuite();
  const stats = { A:, B:, C:, D: [0, 0] };
  const failReasons = {};

  const t0 = Date.now();
  let rawOut;
  try {
    rawOut = execFileSync('python3', ['learning/predict.py'], {
      input: JSON.stringify(suite),
      encoding: 'utf8',
      timeout: 30000
    });
  } catch (err) {
    console.error('MODEL_CRASH:', err.message);
    process.exit(1);
  }
  const avgMs = (Date.now() - t0) / suite.length;
  const predictions = JSON.parse(rawOut);

  suite.forEach((req, idx) => {
    stats[req.tier][1]++;
    const pred = predictions[idx];
    if (!req.feasible) {
      if (pred && pred.infeasible === true) stats[req.tier][0]++;
      else failReasons['false_feasible'] = (failReasons['false_feasible'] || 0) + 1;
      return;
    }
    if (!pred || pred.infeasible || !pred.fold) {
      failReasons['false_infeasible'] = (failReasons['false_infeasible'] || 0) + 1;
      return;
    }
    const res = verifier.verifyFold(pred.fold, req);
    if (res.valid) stats[req.tier][0]++;
    else failReasons[res.reason] = (failReasons[res.reason] || 0) + 1;
  });

  const rate = (t) => (stats[t][0] / stats[t][1]) * 100;
  const summary = {
    tierA: `${rate('A').toFixed(1)}%`,
    tierB: `${rate('B').toFixed(1)}%`,
    tierC_creative: `${rate('C').toFixed(1)}%`,
    tierD_reject: `${rate('D').toFixed(1)}%`,
    avgMs: `${avgMs.toFixed(1)}ms`,
    failReasons
  };
  console.log('EVAL_RESULT:', JSON.stringify(summary));

  const passed =
    rate('A') >= 98.0 &&
    rate('B') >= 92.0 &&
    rate('C') >= 85.0 &&
    rate('D') >= 98.0 &&
    avgMs < 50.0;

  process.exit(passed ? 0 : 1);
}

main();
