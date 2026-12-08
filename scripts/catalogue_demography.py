"""Inventory the saved dashboard exports, without fetching or transforming sources."""
import argparse
import hashlib
import json
from scripts.prepare_demography import ROOT, OUTPUT, require


def content():
    datasets=[]
    for p in sorted(OUTPUT.glob('*.json')):
        raw=p.read_bytes();d=json.loads(raw)
        datasets.append({'id':d['id'],'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest(),'byte_length':len(raw),
            'years':d['years'],'unit':d['unit_label'],'date_basis':d['date_basis'],'series':len(d['series']),
            'observations':len(d['series'])*len(d['years']),'missing_values':sum(v is None for s in d['series'] for v in s['values']),
            'source_ids':[s['id'] for s in d['sources']],
            'axes':[{'key':a['key'],'label':a['label'],'categories':len(a['options']),'defaults':a['defaults']} for a in d['axes']]})
    require(len(datasets)==30,'Expected thirty reviewed views')
    return json.dumps({'schema_version':1,'datasets':datasets},ensure_ascii=False,indent=2)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
    path=ROOT/'data/population-dashboard-catalogue.json';result=content()
    if args.command=='prepare':path.write_text(result)
    else:require(path.read_text()==result,'Stale dashboard catalogue')

if __name__=='__main__':main()
