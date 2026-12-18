#!/usr/bin/env python3
from pathlib import Path
from urllib.request import Request,urlopen
from datetime import datetime,timezone,timedelta
from statistics import median
from concurrent.futures import ThreadPoolExecutor,as_completed
import json,hashlib,math,time

BASE=Path(__file__).resolve().parent; OUT=BASE/"data"; OUT.mkdir(exist_ok=True)
UA={"User-Agent":"Sebastien-Spiess-Scientific-Observatory/1.0"}
def get(url):
 with urlopen(Request(url,headers=UA),timeout=90) as r:return json.load(r)
def paged(url,step=1000):
 out=[]; skip=0
 while True:
  sep='&' if '?' in url else '?'; d=get(f"{url}{sep}limit={step}&skip={skip}"); rows=d.get('data',[]); out+=rows
  if len(rows)<step:break
  skip+=step
 return out

cable_url="https://raw.githubusercontent.com/JesseCallahanBryant/undersea-cables/main/data/cable-geo.json"
landing_url="https://raw.githubusercontent.com/JesseCallahanBryant/undersea-cables/main/data/landing-point-geo.json"
cables=get(cable_url); landings=get(landing_url)
prior={}
if (OUT/"internet.json").exists():
 try: prior=json.loads((OUT/"internet.json").read_text(encoding='utf-8'))
 except: prior={}
peering_status="retrieved live"
try:
 facilities=paged("https://www.peeringdb.com/api/fac",500)
 exchanges=paged("https://www.peeringdb.com/api/ix",500)
except Exception as exc:
 if not prior: raise
 facilities=[]; exchanges=[]; peering_status=f"preserved from prior release after source error: {type(exc).__name__}"
probe_doc=get("https://atlas.ripe.net/api/v2/probes/?status=1&page_size=500")
probes=[]
while True:
 probes+=probe_doc.get('results',[]); nxt=probe_doc.get('next')
 if not nxt:break
 probe_doc=get(nxt)
quakes=get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_month.geojson")

def percentile(values,p):
 values=sorted(values)
 if not values:return None
 i=(len(values)-1)*p; lo=math.floor(i); hi=math.ceil(i)
 return values[lo] if lo==hi else values[lo]*(hi-i)+values[hi]*(i-lo)

def point(f):
 g=f.get('geometry') or {}; c=g.get('coordinates') or [None,None]; p=f.get('properties') or {}
 return {"name":p.get('name') or p.get('landing_point') or p.get('id') or 'Landing point',"country":p.get('country') or p.get('country_name'),"lon":c[0],"lat":c[1],"cables":p.get('cables') if p.get('cables') is not None else p.get('cable_count')}
landing_rows=[point(f) for f in landings.get('features',[]) if (f.get('geometry') or {}).get('type')=='Point']
fac_rows=[{"id":x.get('id'),"name":x.get('name'),"city":x.get('city'),"country":x.get('country'),"lat":x.get('latitude'),"lon":x.get('longitude')} for x in facilities if x.get('latitude') is not None and x.get('longitude') is not None] if facilities else prior.get('facilities',[])
ix_rows=[{"id":x.get('id'),"name":x.get('name'),"city":x.get('city'),"country":x.get('country'),"networks":x.get('net_count')} for x in exchanges] if exchanges else prior.get('exchanges',[])
probe_rows=[]
probe_country={}
for x in probes:
 c=(x.get('geometry') or {}).get('coordinates') or []
 if len(c)>=2:
  row={"id":x.get('id'),"country":x.get('country_code'),"asn":x.get('asn_v4') or x.get('asn_v6'),"lon":c[0],"lat":c[1],"status":x.get('status',{}).get('name') if isinstance(x.get('status'),dict) else x.get('status')}
  probe_rows.append(row); probe_country[row['id']]=row['country']
quake_rows=[]
for f in quakes.get('features',[]):
 c=f.get('geometry',{}).get('coordinates',[]); p=f.get('properties',{})
 if len(c)>=2:quake_rows.append({"id":f.get('id'),"title":p.get('title'),"magnitude":p.get('mag'),"time":datetime.fromtimestamp(p.get('time',0)/1000,timezone.utc).isoformat(),"url":p.get('url'),"lon":c[0],"lat":c[1],"depth_km":c[2] if len(c)>2 else None})
country_fac={}
for x in fac_rows:country_fac[x['country']]=country_fac.get(x['country'],0)+1

# Observed network conditions: latest public RIPE Atlas built-in ping measurement.
# Aggregation is country-of-probe, not a population-weighted national estimate.
atlas_status="retrieved live"; atlas_measurement=1001; atlas_rows=[]
try:
 latest=get(f"https://atlas.ripe.net/api/v2/measurements/{atlas_measurement}/latest/?format=json")
 buckets={}
 for r in latest:
  cc=probe_country.get(r.get('prb_id'))
  if not cc:continue
  b=buckets.setdefault(cc,{"rtt":[],"sent":0,"received":0,"timestamps":[],"probes":set()})
  if isinstance(r.get('avg'),(int,float)) and r['avg']>=0:b['rtt'].append(float(r['avg']))
  b['sent']+=int(r.get('sent') or 0); b['received']+=int(r.get('rcvd') or 0)
  b['timestamps'].append(int(r.get('timestamp') or 0)); b['probes'].add(r.get('prb_id'))
 for cc,b in buckets.items():
  if not b['rtt'] and not b['sent']:continue
  atlas_rows.append({"country":cc,"probe_count":len(b['probes']),"sample_count":len(b['rtt']),"median_rtt_ms":round(median(b['rtt']),1) if b['rtt'] else None,"p10_rtt_ms":round(percentile(b['rtt'],.1),1) if b['rtt'] else None,"p90_rtt_ms":round(percentile(b['rtt'],.9),1) if b['rtt'] else None,"packet_loss_pct":round(100*(1-b['received']/b['sent']),2) if b['sent'] else None,"observed_at":datetime.fromtimestamp(max(b['timestamps']),timezone.utc).isoformat() if b['timestamps'] else None})
 atlas_rows.sort(key=lambda x:(x['probe_count'],x['sample_count']),reverse=True)
except Exception as exc:
 atlas_status=f"unavailable during update: {type(exc).__name__}"
 if prior:atlas_rows=prior.get('atlas_conditions',[])

# Logical routing layer from RIPE RIS via RIPEstat. Coverage is deliberately
# restricted to countries with the strongest public facility/probe evidence.
country_probe={}
for x in probe_rows:
 if x.get('country'):country_probe[x['country']]=country_probe.get(x['country'],0)+1
ranked_cc=sorted(set(country_fac)|set(country_probe),key=lambda cc:country_fac.get(cc,0)+country_probe.get(cc,0),reverse=True)[:45]
ris_rows=[]; ris_status="retrieved live"
try:
 peer=get("https://stat.ripe.net/data/ris-peer-count/data.json").get('data',{})
 def ris_country(cc):
  try:
   d=get(f"https://stat.ripe.net/data/country-asns/data.json?resource={cc}").get('data',{})
   c=(d.get('countries') or [{}])[0]; s=c.get('stats') or {}
   return {"country":cc,"registered_asns":s.get('registered'),"routed_asns":s.get('routed'),"observed_at":d.get('query_time') or d.get('latest_time')}
  except Exception:return None
 with ThreadPoolExecutor(max_workers=8) as pool:
  for row in pool.map(ris_country,ranked_cc):
   if row:ris_rows.append(row)
except Exception as exc:
 ris_status=f"preserved from prior release after source error: {type(exc).__name__}"
 ris_rows=prior.get('ris_countries',[]) if prior else []; peer=prior.get('ris_collectors',{}) if prior else {}

# Transparent physical dependency graph. Cable-to-country associations are
# inferred from the nearest published landing point to each route endpoint.
def hav(a,b,c,d):
 p=math.pi/180; q=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
 return 12742*math.asin(min(1,math.sqrt(q)))
def landing_country(row):
 return (row.get('country') or (row.get('name','').rsplit(',',1)[-1].strip() if ',' in row.get('name','') else None))
for x in landing_rows:x['country']=landing_country(x)
country_dep={}
for x in landing_rows:
 if x.get('country'):
  b=country_dep.setdefault(x['country'],{"landing_points":0,"cable_systems":set()}); b['landing_points']+=1
def endpoints(g):
 c=g.get('coordinates') or []; typ=g.get('type')
 lines=c if typ=='MultiLineString' else [c] if typ=='LineString' else []
 return [p for line in lines for p in ([line[0],line[-1]] if line else [])]
for f in cables.get('features',[]):
 name=(f.get('properties') or {}).get('name') or (f.get('properties') or {}).get('id') or 'unknown'
 for p in endpoints(f.get('geometry') or {}):
  if len(p)<2:continue
  near=min(landing_rows,key=lambda x:hav(p[1],p[0],x['lat'],x['lon']))
  cc=near.get('country')
  if cc and hav(p[1],p[0],near['lat'],near['lon'])<=100:country_dep.setdefault(cc,{"landing_points":0,"cable_systems":set()})['cable_systems'].add(name)
dependency_rows=[{"country":cc,"landing_points":b['landing_points'],"cable_systems":len(b['cable_systems']),"evidence_class":"endpoint-to-nearest-landing inference"} for cc,b in country_dep.items()]
dependency_rows.sort(key=lambda x:(x['cable_systems'],x['landing_points']),reverse=True)

# Observed disruption history from Georgia Tech IODA. These are measurement
# events, not automatically verified causes or cable failures.
ioda_rows=[]; ioda_status="retrieved live"
try:
 until=int(time.time()); start=until-730*86400
 def ioda_country(cc):
  try:
   d=get(f"https://api.ioda.inetintel.cc.gatech.edu/v2/outages/events?entityType=country&entityCode={cc}&from={start}&until={until}&limit=20&page=1")
   rows=d.get('data') or []
   if isinstance(rows,dict):rows=rows.get('events') or rows.get('items') or []
   return [{"country":cc,"event":x} for x in rows] if isinstance(rows,list) else []
  except Exception:return []
 with ThreadPoolExecutor(max_workers=8) as pool:
  for rows in pool.map(ioda_country,['IR','UA','SD','ET','KE','PK','IN','BD','MM','SY','IQ','PS','YE','VE','CU','HT','NG','ZA','TR','ID']):ioda_rows.extend(rows)
except Exception as exc:
 ioda_status=f"preserved from prior release after source error: {type(exc).__name__}"
 ioda_rows=prior.get('disruptions',[]) if prior else []
doc={
 "schema_version":"1.0.0","updated_at":datetime.now(timezone.utc).isoformat(),
 "classification":{"cables":"reported infrastructure geometry","landing_points":"reported infrastructure location","facilities":"self-reported PeeringDB records","probes":"observed RIPE Atlas probe status","earthquakes":"observed USGS events","failure_scenarios":"screening scenarios, not forecasts"},
 "summary":{"cables":len(cables.get('features',[])),"landing_points":len(landing_rows),"facilities":len(fac_rows),"internet_exchanges":len(ix_rows),"active_probes":len(probe_rows),"significant_earthquakes_30d":len(quake_rows),"countries_with_facilities":len(country_fac),"countries_with_atlas_measurements":len(atlas_rows),"countries_with_ris_profiles":len(ris_rows),"ioda_events":len(ioda_rows)},
 "landing_points":landing_rows,"facilities":fac_rows,"exchanges":ix_rows,"probes":probe_rows,"earthquakes":quake_rows,"facility_countries":sorted(country_fac.items(),key=lambda x:x[1],reverse=True),
 "atlas_conditions":atlas_rows,"ris_countries":ris_rows,"ris_collectors":peer,"physical_dependencies":dependency_rows,"disruptions":ioda_rows,
 "evidence":[
  {"publisher":"TeleGeography-derived open dataset","dataset":"Submarine cable routes and landing points","retrieved":datetime.now(timezone.utc).isoformat(),"url":cable_url,"licence":"CC BY-NC-SA 3.0","caveat":"Route geometry is indicative; operator status remains authoritative."},
  {"publisher":"PeeringDB","dataset":"Facilities and Internet exchanges API","retrieved":datetime.now(timezone.utc).isoformat(),"retrieval_status":peering_status,"url":"https://www.peeringdb.com/apidocs/","licence":"Subject to PeeringDB AUP","caveat":"Community and operator maintained; not an exhaustive inventory. A prior verified snapshot is preserved when the API rate-limits an update."},
  {"publisher":"RIPE NCC","dataset":"RIPE Atlas active probes API","retrieved":datetime.now(timezone.utc).isoformat(),"url":"https://atlas.ripe.net/docs/apis/","licence":"RIPE Atlas terms","caveat":"Probe distribution is uneven and does not equal user population."},
  {"publisher":"USGS","dataset":"Significant Earthquakes, Past 30 Days","retrieved":datetime.now(timezone.utc).isoformat(),"url":"https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php","licence":"US Government public data","caveat":"Proximity is exposure context, not evidence of cable damage."}
  ,{"publisher":"RIPE NCC","dataset":"RIPE Atlas built-in ping measurement 1001","retrieved":datetime.now(timezone.utc).isoformat(),"retrieval_status":atlas_status,"url":"https://atlas.ripe.net/measurements/1001/","licence":"RIPE Atlas terms","caveat":"Country-of-probe medians are not population-weighted national latency estimates."}
  ,{"publisher":"RIPE NCC","dataset":"RIPE RIS country ASN observations and collector peer counts","retrieved":datetime.now(timezone.utc).isoformat(),"retrieval_status":ris_status,"url":"https://stat.ripe.net/docs/data-api/","licence":"RIPE NCC terms","caveat":"RIS observes routes from its collectors; unobserved routes and private policy remain outside scope."}
  ,{"publisher":"Georgia Tech Internet Intelligence Lab","dataset":"IODA outage events","retrieved":datetime.now(timezone.utc).isoformat(),"retrieval_status":ioda_status,"url":"https://api.ioda.inetintel.cc.gatech.edu/v2/","licence":"Copyright Georgia Tech Research Corporation","caveat":"IODA events are measurement-detected disruptions; cause and cable involvement require independent verification."}
 ],
 "limitations":["The map does not expose private network topology or traffic volumes.","A cable or landing-point scenario is not an outage prediction.","Geographic proximity to an earthquake does not establish damage or causation.","PeeringDB and RIPE Atlas coverage is voluntary and spatially uneven.","Cable routes are approximate and must not be used for navigation or engineering."]
}
def rounded(value):
 if isinstance(value,float): return round(value,5)
 if isinstance(value,list): return [rounded(x) for x in value]
 if isinstance(value,dict): return {k:rounded(v) for k,v in value.items()}
 return value
def write_json(name,value):
 raw=json.dumps(value,separators=(',',':'),ensure_ascii=False).encode()
 (OUT/name).write_bytes(raw)
 return len(raw)
layer_version=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
overview={k:v for k,v in doc.items() if k not in {'landing_points','facilities','exchanges','probes','earthquakes','atlas_conditions','ris_countries','physical_dependencies','disruptions'}}
overview['layer_version']=layer_version
overview['layers']={
 "cables":"/internet/api/cables","landings":"/internet/api/landings",
 "facilities":"/internet/api/facilities","probes":"/internet/api/probes",
 "quakes":"/internet/api/earthquakes","conditions":"/internet/api/conditions",
 "routing":"/internet/api/routing","dependencies":"/internet/api/dependencies","disruptions":"/internet/api/disruptions"
}
write_json("overview.json",overview)
write_json("landings.json",landing_rows)
write_json("facilities.json",fac_rows)
write_json("probes.json",probe_rows)
write_json("earthquakes.json",quake_rows)
write_json("conditions.json",atlas_rows)
write_json("routing.json",{"countries":ris_rows,"collectors":peer})
write_json("dependencies.json",dependency_rows)
write_json("disruptions.json",ioda_rows)
(OUT/"cables.geojson").write_text(json.dumps(rounded(cables),separators=(',',':')),encoding='utf-8')
raw=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode(); (OUT/"internet.json").write_bytes(raw)
h=hashlib.sha256(raw).hexdigest(); (OUT/"internet.json.sha256").write_text(f"{h}  internet.json\n",encoding='utf-8')
print(doc['summary'],h)
