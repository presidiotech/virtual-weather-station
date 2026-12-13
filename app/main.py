import os, sqlite3, json, time, csv, io
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
import httpx
from astral import moon
app=FastAPI()
BASE=os.path.dirname(__file__)
DATA=os.getenv('DATA_DIR','/app/data'); os.makedirs(DATA,exist_ok=True)
DB=DATA+'/weather.db'
FIELDS='temperature_2m,relative_humidity_2m,apparent_temperature,dew_point_2m,weather_code,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m,rain,showers,uv_index,shortwave_radiation,is_day'
DAILY='weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max,rain_sum,showers_sum'
HOURLY='pressure_msl,temperature_2m,weather_code,precipitation_probability,rain,showers'
TTL=max(300,int(os.getenv('WEATHER_REFRESH_MINUTES','10'))*60)
def db():
 c=sqlite3.connect(DB); c.execute('CREATE TABLE IF NOT EXISTS readings (location TEXT, stamp TEXT, payload TEXT, PRIMARY KEY(location,stamp))'); c.execute('CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, updated REAL, payload TEXT)'); return c
def fetch(url,params=None):
 with httpx.Client(timeout=15,headers={'User-Agent':'VirtualWeatherStation/1.0 (github.com/presidiotech/virtual-weather-station)'}) as c:
  r=c.get(url,params=params); r.raise_for_status(); return r.json()
def key(lat,lon):
 if not (-90<=lat<=90 and -180<=lon<=180): raise HTTPException(400,'Invalid coordinates')
 return f'{lat:.4f},{lon:.4f}'
@app.get('/api/search')
def search(q:str):
 if len(q.strip())<2: return []
 try: return fetch('https://geocoding-api.open-meteo.com/v1/search',{'name':q[:100],'count':8,'language':'en'}).get('results',[])
 except httpx.HTTPError: raise HTTPException(502,'Location service unavailable')
@app.get('/api/weather')
def weather(lat:float=32.2226,lon:float=-110.9747):
 k=key(lat,lon)
 with db() as c: old=c.execute('SELECT updated,payload FROM cache WHERE key=?',(k,)).fetchone()
 if old and time.time()-old[0]<TTL: return json.loads(old[1])
 p={'latitude':lat,'longitude':lon,'timezone':'auto','current':FIELDS,'hourly':HOURLY,'daily':DAILY,'past_days':7,'forecast_days':7}
 try: w=fetch('https://api.open-meteo.com/v1/forecast',p)
 except httpx.HTTPError:
  if old: return dict(json.loads(old[1]),stale=True)
  raise HTTPException(502,'Weather provider unavailable')
 now=datetime.now(ZoneInfo(w['timezone'])); w['moon']=moon.phase(now.date()); w['fetched']=time.time(); w['stale']=False
 try: w['air']=fetch('https://air-quality-api.open-meteo.com/v1/air-quality',{'latitude':lat,'longitude':lon,'current':'us_aqi,pm2_5,pm10'}).get('current',{})
 except httpx.HTTPError: w['air']=None
 try: w['alerts']=[{a:b for a,b in f['properties'].items() if a in ('event','headline','description','instruction','expires')} for f in fetch('https://api.weather.gov/alerts/active',{'point':f'{lat:.4f},{lon:.4f}'}).get('features',[])]; w['alerts_error']=False
 except httpx.HTTPError: w['alerts']=[]; w['alerts_error']=True
 with db() as c:
  c.execute('INSERT OR REPLACE INTO cache VALUES (?,?,?)',(k,time.time(),json.dumps(w)))
  c.execute('INSERT OR REPLACE INTO readings VALUES (?,?,?)',(k,w['current']['time'],json.dumps(w['current'])))
 return w
@app.get('/api/history')
def history(lat:float=32.2226,lon:float=-110.9747):
 with db() as c: rows=c.execute('SELECT payload FROM readings WHERE location=? ORDER BY stamp DESC LIMIT 10000',(key(lat,lon),)).fetchall()
 return [json.loads(r[0]) for r in reversed(rows)]
@app.get('/api/export')
def export(lat:float=32.2226,lon:float=-110.9747):
 rows=history(lat,lon); out=io.StringIO(); writer=csv.DictWriter(out,fieldnames=list(rows[0]) if rows else ['time']); writer.writeheader(); writer.writerows(rows); return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=weather.csv'})
@app.get('/health')
def health(): return {'status':'ok'}
app.mount('/',StaticFiles(directory=BASE+'/static',html=True),name='static')
