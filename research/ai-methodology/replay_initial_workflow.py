"""IJB-METHOD-0095. Replay the archived listing filters and API error paths offline.

Run at the repository root with Python 3.12, lxml and Node 24, with all three
Git commits locally available. Alternatively pass a directory containing the
unchanged inputs as <commit>/<path>. No HTTP client or browser is invoked.
The old and new filters get the same rows. No app or production code is changed.
"""

from hashlib import sha1
import json
from pathlib import Path
import re
import subprocess
import sys

from lxml import html

NOV10 = "70e039af109d416817c75e40ad58acbf1f0ef8be"
NOV26 = "7484dfbbc9341ccdd0a7cb4721df9b80eb502204"
PR1 = "386657d0bc97cde635e123d32a35f4506d22c66a"
FILES = {
    "oldAPI": (NOV10, "jobboard-frontend/src/api.ts", "3b4841c70be1f71be6ac4fbde9a63320db47c562"),
    "midAPI": (NOV26, "jobboard-frontend/src/api.ts", "258935dd29e33118079a1a05fb7a1c127c15cee7"),
    "midApp": (NOV26, "jobboard-frontend/src/App.tsx", "7c03f151e4706824895396b648274a5f1b602548"),
    "midNav": (NOV26, "jobboard-frontend/src/components/LeftNav.tsx", "f7eb4eaa07cd441a63236f28d457e5d762903d55"),
    "oldRegions": (NOV26, "jobboard-frontend/src/data/japanRegions.ts", "cc9d0e5832162da2eddf6cc437281fc2f8bc2d2c"),
    "page": (PR1, "backend/gaijinpot_dump.html", "4cb31c04e3b498396328a0c7113d7bd6ad495e6a"),
    "newApp": (PR1, "jobboard-frontend/src/App.tsx", "593bb89210fedc25d962046e406f00a716dcd3d8"),
    "newAPI": (PR1, "jobboard-frontend/src/api.ts", "0f824d9dcf7a1abc81809f2d0e0a1102920310eb"),
    "newNav": (PR1, "jobboard-frontend/src/components/LeftNav.tsx", "0440959080e20276ff26e9572de1f1c085f74c75"),
    "newRegions": (PR1, "backend/data/japan_regions.json", "c6ef6ca5663e4fbf5a035e90d67be91470f2f7b6"),
}


def read(key):
    rev, path, expected = FILES[key]
    if len(sys.argv) == 2:
        data = (Path(sys.argv[1]) / rev / path).read_bytes()
    else:
        data = subprocess.check_output(["git", "--no-lazy-fetch", "show", f"{rev}:{path}"])
    if sha1(b"blob %d\0" % len(data) + data).hexdigest() != expected:
        raise ValueError(f"Unexpected source for {key}")
    return data.decode("utf-8")


def saved_rows():
    # Independent extraction from the shared HTML fixture. Retain only the
    # fields used by the filters and reject differences within duplicate IDs.
    page = html.fromstring(read("page"))
    cards = page.xpath('//div[contains(concat(" ", normalize-space(@class), " "), " card ")'
                       ' and contains(concat(" ", normalize-space(@class), " "), " gpjs-open-link ")]')
    rows = {}
    for card in cards:
        link = card.xpath('.//h3[contains(@class,"card-heading")]//a[@href]')[0]
        key = re.search(r"/job/(\d+)(?:/|$)", link.get("href"))[1]
        location = card.xpath('.//dl//dt[normalize-space(.)="Location"]/following-sibling::dd[1]')
        if len(location) != 1:
            raise ValueError("Expected one location per card")
        row = {"id": key, "title": " ".join(link.itertext()).strip(),
               "region": " ".join(location[0].itertext()).strip()}
        if row != rows.setdefault(key, row):
            raise ValueError("Duplicate ID has different filter inputs")
    if (len(cards), len(rows)) != (81, 80):
        raise ValueError("Unexpected saved page")
    return list(rows.values())


# Use only pinned source, remove type annotations, and supply controlled input
# in place of React state, import.meta.env and fetch. No application imports.
JS = r"""
const assert = require('node:assert/strict');
const {stripTypeScriptTypes} = require('node:module');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const plain = text => stripTypeScriptTypes(text.replace(/^export /gm, ''));
const extract = (s, a, b) => {
  const start = s.indexOf(a), end = s.indexOf(b, start);
  assert(start >= 0 && end > start);
  return s.slice(start, end);
};
assert(input.midNav.includes('onRegionSelect(p.code)'));
assert(input.newNav.includes('onRegion(item)'));
const oldRegions = Function(plain(input.oldRegions) + '\nreturn japanRegions.flatMap(x => x.prefectures)')();
const regions = JSON.parse(input.newRegions).flatMap(x => x.regions);
const pairs = a => a.map(r => [r.code,r.name]).sort();
assert.deepEqual(pairs(oldRegions),pairs(regions));
assert.equal(new Set(regions.map(x=>x.code)).size,47);
const oldFilter = Function('allJobs','region',
  extract(input.midApp,'const regionLower =','setJobs(filtered);') + '\nreturn filtered;');
const newFilter = Function('listings','region',
  extract(input.newApp,'const terms = region','const pages =') + '\nreturn jobs;');
const counts = {name: [0,0], code: [0,0], titleOnlyCode: [0,0]};
const matchCounts = new Map(input.rows.map(r=>[r.id,0]));
let oldSelections = 0;
for (const region of regions) {
  const {code, name} = region;
  const candidates = {
    name: {title:'Role',region:name},
    code: {title:'Role',region:code},
    titleOnlyCode: {title:'Role '+code,region:'Elsewhere'}
  };
  for (const [key,row] of Object.entries(candidates)) {
    counts[key][0] += oldFilter([row],code).length;
    counts[key][1] += newFilter({data:[row]},region).length;
  }
  oldSelections += oldFilter(input.rows, code).length;
  for (const row of newFilter({data:input.rows}, region)) {
    matchCounts.set(row.id, matchCounts.get(row.id) + 1);
  }
}
assert.deepEqual(counts, {name:[0,47],code:[47,47],titleOnlyCode:[47,0]});
const histogram = [0,1,2].map(i=>[...matchCounts.values()].filter(n=>n===i).length);
assert.deepEqual(histogram,[6,73,1]);
assert.equal(oldSelections,0);
const unmatched = input.rows.filter(r=>!matchCounts.get(r.id));
assert.equal(unmatched.filter(r=>/nationwide/i.test(r.region)).length,4);
assert.equal(unmatched.filter(r=>r.region === ', Japan').length,2);
const tokyo = regions.find(x => x.code === 'JP-13');
assert.equal(tokyo.name, 'Tokyo');
const earlier = oldFilter(input.rows, tokyo.code);
const later = newFilter({data:input.rows}, tokyo);
const locationOnly = input.rows.filter(r => r.region.toLowerCase().includes('tokyo'));
assert.equal(earlier.length,0);
assert.equal(later.length,39);
assert.deepEqual(later,locationOnly);
const titleOrName = oldFilter(input.rows, tokyo.name);
assert.equal(titleOrName.length,41);
assert(later.every(r=>titleOrName.includes(r)));
assert(titleOrName.filter(r=>!later.includes(r)).every(r=>/tokyo/i.test(r.title)));

async function call(api, mode, local) {
  const requests = [];
  const stub = async url => {
    requests.push(url);
    if (mode === 'reject') throw Error('controlled rejection');
    const ok = mode === 'empty';
    return {ok, status:ok?200:503, json:async()=>ok?[]:{}};
  };
  const src = plain(input[api].replaceAll('import.meta.env.VITE_API_URL','base'));
  const fn = Function('fetch','console','base',src+'\nreturn getJobs;')(
    stub, {warn(){}}, mode === 'unset' ? undefined : 'https://invalid.example');
  const params = local ? {country:'Germany'} : {country:'Japan',source:'gaijinpot'};
  try {
    const result = await fn(params);
    if (mode === 'unset') assert.equal(requests.length,0);
    if (result.length === 0) return 'empty';
    assert.equal(result.length,1);
    assert.equal(result[0].apply_url,'https://example.com/apply/software-engineer');
    return 'sample';
  } catch (err) {
    if (err.status === 503) {
      assert.equal(requests.length,1);
      if (mode === 'unset') assert(requests[0].startsWith('/api/'));
      return 'HTTP error';
    }
    if (err.message === 'controlled rejection') return 'rejection';
    throw err;
  }
}
(async()=>{
  const calls = {};
  for (const [mode,local] of [['empty',false],['503',false],['reject',false],
                             ['unset',false],['503',true]]) {
    const name = (local?'local':'provider') + '-' + mode;
    calls[name] = await Promise.all(['oldAPI','midAPI','newAPI'].map(a=>call(a,mode,local)));
  }
  assert.deepEqual(calls,{
    'provider-empty':['empty','empty','empty'],
    'provider-503':['sample','empty','HTTP error'],
    'provider-reject':['sample','empty','rejection'],
    'provider-unset':['sample','sample','HTTP error'],
    'local-503':['sample','sample','HTTP error']
  });
  console.log(JSON.stringify({cards:81, unique:input.rows.length,
    tokyo:[earlier.length,later.length], oldWithName:titleOrName.length,
    oldSelections, newMatchesPerId:{zero:histogram[0],one:histogram[1],two:histogram[2]},
    controls:counts, calls},null,2));
})().catch(err=>{console.error(err);process.exitCode=1;});
"""

if __name__ == "__main__":
    source = {key: read(key) for key in FILES if key != "page"}
    source["rows"] = saved_rows()
    subprocess.run(["node", "--disable-warning=ExperimentalWarning", "-e", JS],
                   input=json.dumps(source), text=True, check=True)
