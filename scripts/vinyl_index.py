"""Find documented vinyl finishes in MusicBrainz release metadata, not random artwork colours."""
import argparse,datetime as dt,json,re
from pathlib import Path
from zoneinfo import ZoneInfo
from discovery import SourceClient,UUID
from share_art import SITE
SEED=Path(__file__).with_name('vinyl_seed.json')
COLORS=('red','orange','yellow','green','blue','purple','pink','white','silver','gold','brown','grey','gray','clear','black','turquoise','cream')

def variant(release):
    if release.get('status')!='Official' or not UUID.fullmatch(str(release.get('id',''))):return None
    if not any('vinyl' in str(m.get('format','')).lower() for m in release.get('media',[])):return None
    text=str(release.get('disambiguation') or '').strip(); s=text.lower()
    # Do not mistake a coloured sleeve, label, obi, cover or sticker for the record.
    if re.search(r'\b(sleeve|label|cover|jacket|obi|sticker|packaging)\b',s):return None
    if not re.search(r'\b(vinyl|lp|pressing)\b',s):return None
    if re.search(r'\bpicture disc\b',s):return None # actual printed image unknown
    colors=list(dict.fromkeys('grey' if c=='gray' else c for c in COLORS if re.search(r'\b'+c+r'\b',s)))
    if not colors:return None
    transparent=bool(re.search(r'\b(clear|transparent|translucent)\b',s))
    # Only use a two-colour finish when the description makes base and splatter explicit.
    splatter=re.search(r'\b('+'|'.join(COLORS)+r')\s+(?:vinyl|lp|pressing)\s+with\s+('+'|'.join(COLORS)+r')\s+splatter\b',s)
    if splatter and len(colors)==2:
        base,accent=(('grey' if c=='gray' else c) for c in splatter.groups())
        return {'color':base,'accent':accent,'finish':'splatter','description':text[:160],'source':'https://musicbrainz.org/release/'+release['id']}
    if len(colors)>1 and 'clear' in colors:colors.remove('clear')
    if len(colors)>1:return None # cannot infer which is base or which disc
    color=colors[0];finish='marble' if re.search(r'\b(marble|marbled|swirl)\b',s) else 'clear' if transparent else 'solid'
    if re.search(r'\b(splatter|split|half|multicolou?r|rainbow|smoke|speckle)\b',s):return None
    if color=='black' and finish=='solid':return None
    return {'color':color,'finish':finish,'description':text[:160],'source':'https://musicbrainz.org/release/'+release['id']}

def build(site, today, budget, client=None):
    p=site/'data/vinyl-index.json'; index=json.loads(p.read_text()) if p.exists() else {'editions':{},'checked':{}}
    editions=index.setdefault('editions',{}); checked=index.setdefault('checked',{})
    seed=json.loads(SEED.read_text());catalog=json.loads((site/'data/catalog.json').read_text());agenda=json.loads((site/'data/agenda.json').read_text()); albums={a['id']:a for a in catalog}
    for a in catalog:
        gid=a.get('mbid');
        if gid in seed:editions[a['id']]=seed[gid]
    # Prepare the upcoming public edition first; then rotating candidates, including personalized draws.
    priority=[albums.get(v.get('id')) for d,v in sorted(agenda.items()) if d>=today.isoformat()]
    rest=sorted(catalog,key=lambda a:(checked.get(a['id'],''),a.get('id','')))
    # Avoid restarting a broken MusicBrainz session directly after the main collector.
    if client is None:
        for name in ('discovery-health.json','enrichment-health.json'):
            try:
                health=json.loads((site/'data'/name).read_text())
                if health.get('date')==today.isoformat() and ('musicbrainz.org' in health.get('blocked_hosts',[]) or health.get('status')=='deferred'):budget=0
            except (OSError,ValueError):pass
    c=client or SourceClient(); c.stage_limit('vinyl',budget);attempted=0
    for a in [*priority,*rest]:
        if not a or attempted>=budget:continue
        id=a['id'];gid=a.get('mbid','')
        if id in editions or not UUID.fullmatch(str(gid)) or checked.get(id,'')>(today-dt.timedelta(days=45)).isoformat():continue
        attempted+=1
        try:
            doc=c.mb('release',{'release-group':gid,'inc':'media','limit':100})
            if not isinstance(doc.get('releases'),list):raise ValueError('release response unparsed')
            found=[v for r in doc['releases'] if (v:=variant(r))]
            if found:editions[id]=sorted(found,key=lambda v:(v['finish']=='solid',v['source']))[0]
            checked[id]=today.isoformat()
        except Exception as e:
            print('Vinyl lookup unavailable:',id,e)
            if 'musicbrainz.org' in c.blocked or 'budget' in str(e).lower():break
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(index,ensure_ascii=False,indent=2));tmp.replace(p)
    print(f'Vinyl editions: {len(editions)} documented; {attempted} albums attempted.');return index

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--budget',type=int,default=6);a=p.parse_args();build(SITE,dt.datetime.now(ZoneInfo('Europe/Lisbon')).date(),max(0,a.budget))
