"""Explicit acquisition for health dashboard supplementary survey sources."""
import argparse
import json
from scripts.fetch_health_sources import fetch
from scripts.fetch_housing_sources import ROOT, read_resource

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--missing',action='store_true',required=True)
    parser.parse_args()
    for r in json.loads((ROOT/'data/health-supplement-catalogue.json').read_text())['resources']:
        if any((ROOT/r[k]).exists() for k in ['path','manifest_path']):
            read_resource(r)
        else: fetch(r)

if __name__=='__main__':main()
