// Review D pattern test for chem1211-final-game.html (findings 1-22 and 24 of tools/final/review-D-levels-17-32.md).
// Usage: node tools/final/test_review_d_patterns.mjs chem1211-final-game.html
// Loads the BUILT page's own norm and question data, finds each fixed typed question by its stem, checks that
// its pattern is the reviewed one, that every correct form is accepted and every wrong form (wrong value, sign,
// power of ten, unit or sig figs) is rejected.
// Failing control: the same check run with the OLD pattern of four questions must reject at least one correct
// form each. If an old pattern passes the check, the test has gone blind and the run fails.
import fs from 'fs';

const html = fs.readFileSync(process.argv[2] || 'chem1211-final-game.html', 'utf8');
const js = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
const a = js.indexOf('// YouTube oEmbed-verified'), b = js.indexOf('const ICON = {');
const { Q } = new Function(js.slice(a, b) + '\nreturn { Q };')();
const norm = new Function(js.match(/const norm = .*;/)[0] + '\nreturn norm;')();

const E = '((valence)?electrons?|e)?';
// [finding, stem fragment, reviewed pattern, correct forms, wrong forms]
const CASES = [
  [1, 'Molarity of 0.653 g NaOH', '^(0?\\.0466|4\\.66[x*]10\\^-2)(m|molar|mol/l)?(naoh)?$',
    ['0.0466', '.0466', '0.0466 M', '0.0466 M NaOH', '0.0466 mol/L', '0.0466 molar', '4.66 x 10^-2', '4.66 × 10^-2', '4.66*10^-2', '4.66 x 10^−2', '4.66 x 10^–2', '4.66 x 10^-2 M'],
    ['0.047', '0.466', '4.66 x 10^2', '4.66 x 10^-3', '4.66 x 10^–3', '0.0466 g', '-0.0466', '0.04660']],
  [2, 'Mass of glucose (180.16 g/mol)', '^(18\\.0|1\\.80[x*]10\\^1)((g|grams?)(of)?(glucose|c6h12o6)?)?$',
    ['18.0', '18.0 g', '18.0 grams', '18.0 g glucose', '18.0 g of glucose', '1.80 x 10^1', '18.0 g.'],
    ['18', '180', '1.80', '18.0 mol', '-18.0', '1.80 x 10^-1', '18.02']],
  [3, '25.0 mL of 2.00 M NaCl is diluted', '^(0?\\.500|5\\.00[x*]10\\^-1)(m|molar|mol/l)?(nacl)?$',
    ['0.500', '.500', '0.500 M', '0.500 M NaCl', '0.500 mol/L', '5.00 x 10^-1', '5.00 × 10^−1'],
    ['0.5', '8.00', '0.0500', '5.00 x 10^1', '-0.500', '0.500 g']],
  [4, 'Mass of NaCl, in g, for 150. mL', '^7\\.50((g|grams?)(of)?(nacl)?)?$',
    ['7.50', '7.50 g', '7.50 grams', '7.50 g NaCl', '7.50 g of NaCl', '7.50g.'],
    ['7.5', '75.0', '0.750', '7.495', '7.50 mol', '-7.50']],
  [5, 'Volume of 6.0 M HCl', '^(75|7\\.5[x*]10\\^1)\\.?((ml|milliliters?|millilitres?)(of)?(hcl)?)?$',
    ['75', '75.', '75 mL', '75. mL', '75 milliliters', '75 mL of HCl', '75 ml HCl', '7.5 x 10^1'],
    ['75.0', '7.5', '0.075', '300', '750', '75 L', '-75', '7.5 x 10^-1']],
  [6, 'Mass percent of V in V2O5', '^56\\.0[12](%|percent)?$',
    ['56.02', '56.02%', '56.02 %', '56.02 percent', '56.01'],
    ['43.98', '-56.02', '5.602', '56', '56.0', '56.03']],
  [7, 'Mass percent of C in CH4', '^74\\.87(%|percent)?$', ['74.87', '74.87 %', '74.87 percent'], ['74.88', '25.13', '74.9', '-74.87']],
  [8, '15.0 g of NaCl in 135.0 g of water', '^10\\.0(%|percent)?$', ['10.0', '10.0 %', '10.0 percent'], ['10', '100', '-10.0']],
  [9, 'A 1.15 M NaBr solution', '^11\\.0(%|percent)?$', ['11.0', '11.0 %', '11.0 percent'], ['11', '10.9', '-11.0']],
  [10, 'carbonate ion, CO3^2-', '^(24|twentyfour)' + E + '$', ['24', '24 electrons', '24 valence electrons', '24 e-', 'twenty-four'], ['22', '-24', '26', '240']],
  [11, 'valence electrons are in SO4^2-', '^(32|thirtytwo)' + E + '$', ['32', '32 electrons', '32 valence electrons'], ['30', '-32', '320']],
  [12, 'valence electrons are in CO2', '^(16|sixteen)' + E + '$', ['16', '16 electrons', 'sixteen'], ['14', '-16', '160']],
  [13, 'valence electrons are in NO2', '^(17|seventeen)' + E + '$', ['17', '17 electrons', 'seventeen'], ['18', '-17', '16']],
  [14, 'surround S in SF6', '^(12|twelve)' + E + '$', ['12', '12 electrons', 'twelve'], ['8', '-12', '6']],
  [15, 'surround P in PCl5', '^(10|ten)' + E + '$', ['10', '10 electrons', 'ten'], ['8', '-10', '5']],
  [16, 'Lewis structure of H2', '^(2|two)' + E + '$', ['2', 'two', '2 electrons'], ['1', '-2', '4']],
  [17, 'bonds does carbon usually make', '^(4|four)(bonds?)?$', ['4', 'four', '4 bonds', 'four bonds'], ['3', '-4', '5']],
  [18, 'bonds does sulfur usually make', '^(2|two)(bonds?)?$', ['2', 'two', '2 bonds'], ['6', '-2', '4']],
  [19, 'dots surround Mg', '^(0|zero|none|no)(dots?)?$', ['0', 'zero', 'none', '0 dots', 'no dots'], ['2', '8']],
  [20, 'lone pairs are on Cl in ClF3', '^(2|two)(lonepairs?|lps?)?$', ['2', 'two', '2 lone pairs'], ['1', '3', '-2']],
  [21, 'Ideal bond angle of a tetrahedral', '^109\\.5(°|degrees?|deg)?$', ['109.5', '109.5°', '109.5 degrees', '109.5 deg'], ['109', '-109.5', '120']],
  [22, 'Bond angle in a linear molecule', '^180(°|degrees?|deg)?$', ['180', '180°', '180 degrees', '180 deg'], ['120', '-180', '18']],
];

// pre-fix patterns for the failing control (the shipped Exam 3 versions)
const OLD = { 1: '^0?\\.0466(m|mnaoh)?$', 2: '^18\\.0(g)?$', 5: '^75(ml)?$', 10: '^24$' };

function check(re, good, wrong) {
  const r = new RegExp(re);
  return { rej: good.filter(x => !r.test(norm(x))), acc: wrong.filter(x => r.test(norm(x))) };
}

let pass = 0, fail = 0;
for (const [f, stem, want, good, wrong] of CASES) {
  const qs = Q.filter(q => q.t === 'type' && q.q.includes(stem));
  if (qs.length !== 1) { fail++; console.log(`FAIL #${f} "${stem}": ${qs.length} typed questions match the stem`); continue; }
  const q = qs[0], probs = [];
  if (q.re !== want) probs.push(`pattern is ${q.re}, review says ${want}`);
  if (!new RegExp(q.re).test(norm(q.ans))) probs.push(`rejects its own answer ${q.ans}`);
  const { rej, acc } = check(q.re, good, wrong);
  if (rej.length) probs.push('rejects correct ' + JSON.stringify(rej));
  if (acc.length) probs.push('accepts wrong ' + JSON.stringify(acc));
  if (probs.length) { fail++; console.log(`FAIL #${f} lv ${q.lv} "${q.q.slice(0, 50)}": ${probs.join('; ')}`); }
  else { pass++; console.log(`ok   #${f} lv ${q.lv} "${q.q.slice(0, 50)}": ${good.length} correct accepted, ${wrong.length} wrong rejected`); }
}

for (const [f, old] of Object.entries(OLD)) {
  const [, , , good, wrong] = CASES.find(c => c[0] === +f);
  const { rej } = check(old, good, wrong);
  if (rej.length) { pass++; console.log(`ok   control #${f}: old pattern ${old} rejects ${rej.length} correct forms, so the check fails on it as it should`); }
  else { fail++; console.log(`FAIL control #${f}: old pattern ${old} passed the check, so the test cannot fail`); }
}

console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
