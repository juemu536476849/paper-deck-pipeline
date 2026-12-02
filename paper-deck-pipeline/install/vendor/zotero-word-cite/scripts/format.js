// 用 citeproc-js + 指定 CSL 样式排版一组引文簇
// 输入 job JSON: { styleCsl, lang, items: [...CSL-JSON], clusters: [[itemId, ...], ...] }
// 输出: { citations: ["[1,2]", ...], bibliography: ["[1] …", ...], plain: [...] }
const fs = require('fs');
const path = require('path');

const here = __dirname;
const CSL = require(path.join(here, '..', 'assets', 'citeproc_commonjs.js'));

const jobPath = process.argv[2];
const outPath = process.argv[3];
const job = JSON.parse(fs.readFileSync(jobPath, 'utf8'));

const byId = {};
for (const it of job.items) byId[it.id] = it;

const sys = {
  retrieveItem: (id) => byId[id],
  retrieveLocale: (lang) => {
    const loc = path.join(here, '..', 'assets', 'locales');
    const cands = [lang, String(lang).split('-')[0], 'en-US'];
    for (const c of cands) {
      const f = path.join(loc, `locales-${c}.xml`);
      if (fs.existsSync(f)) return fs.readFileSync(f, 'utf8');
    }
    throw new Error('locale not found: ' + lang);
  },
};

const style = fs.readFileSync(job.styleCsl, 'utf8');
const engine = new CSL.Engine(sys, style, job.lang || 'zh-CN');
engine.setOutputFormat('text');

const used = [...new Set(job.clusters.flat())];
engine.updateItems(used);

const citations = job.clusters.map((cl) =>
  engine.makeCitationCluster(cl.map((id) => ({ id })))
);

const bib = engine.makeBibliography();
const mTitle = style.match(/<title>([^<]*)<\/title>/);
const out = {
  styleName: mTitle ? mTitle[1] : '',
  citations,
  bibliography: bib[1].map((s) => s.trim()),
};
fs.writeFileSync(outPath, JSON.stringify(out, null, 2), 'utf8');
console.log(JSON.stringify({ citations: out.citations, entries: out.bibliography.length }));
