"""Authenticated application state. No sample records, room codes or expiry timers.

Real Clerk identities are required. Use one worker until a durable adapter is
configured: restarts lose application records, NOT external Clerk accounts.
All check-and-write operations remain synchronous between awaits on one event loop.
"""
import asyncio
import json
import os
import secrets
from datetime import date, datetime, timedelta, timezone
import httpx
from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from clerk_auth import require_user, _secret_key
from lib.dates import today_iso

STATE: dict[str, dict] = {t: {} for t in ['users','declarations','listings','requirements','offers','deals','pools','contributions','facilities','bookings','lots','alerts','notifications','messages','buyers','connections','reviews','references','threads','calculations']}
IDENTITY_LOCK = asyncio.Lock()
ROLES = ['farmer','trader','storage_manager','admin']
def uid(): return secrets.token_hex(12)
def now(): return datetime.now(timezone.utc).isoformat()
def day(offset=0): return (date.fromisoformat(today_iso('Asia/Kolkata'))+timedelta(days=offset)).isoformat()

# Reference vocabulary, not marketplace data. No records/people/transactions are generated.
REFERENCE = {
    'districts': [{'id':i,'code':code,'name_en':en,'name_mr':mr} for i,code,en,mr in [(1,'NSK','Nashik','नाशिक'),(2,'PUN','Pune','पुणे'),(3,'AHM','Ahilyanagar','अहिल्यानगर'),(4,'SAT','Satara','सातारा'),(5,'NAG','Nagpur','नागपूर'),(6,'SOL','Solapur','सोलापूर'),(7,'KOL','Kolhapur','कोल्हापूर'),(8,'SAN','Sangli','सांगली'),(9,'JAL','Jalgaon','जळगाव'),(10,'LAT','Latur','लातूर'),(11,'THN','Thane','ठाणे'),(12,'AKL','Akola','अकोला'),(13,'AMR','Amravati','अमरावती'),(14,'CSN','Chhatrapati Sambhajinagar','छत्रपती संभाजीनगर'),(15,'BED','Beed','बीड'),(16,'BHN','Bhandara','भंडारा'),(17,'BUL','Buldhana','बुलढाणा'),(18,'CHN','Chandrapur','चंद्रपूर'),(19,'DHL','Dhule','धुळे'),(20,'GAD','Gadchiroli','गडचिरोली'),(21,'GON','Gondia','गोंदिया'),(22,'HIN','Hingoli','हिंगोली'),(23,'JLN','Jalna','जालना'),(24,'MUC','Mumbai City','मुंबई शहर'),(25,'MUS','Mumbai Suburban','मुंबई उपनगर'),(26,'NAN','Nanded','नांदेड'),(27,'NDB','Nandurbar','नंदुरबार'),(28,'DHR','Dharashiv','धाराशिव'),(29,'PAL','Palghar','पालघर'),(30,'PBN','Parbhani','परभणी'),(31,'RAI','Raigad','रायगड'),(32,'RTN','Ratnagiri','रत्नागिरी'),(33,'SDG','Sindhudurg','सिंधुदुर्ग'),(34,'WAR','Wardha','वर्धा'),(35,'WSM','Washim','वाशिम'),(36,'YAV','Yavatmal','यवतमाळ')]],
    'crops':[{'id':i,'code':en.lower().replace(' ','_'),'name_en':en,'name_mr':mr,'category':cat} for i,en,mr,cat in [(1,'Onion','कांदा','vegetable'),(2,'Tomato','टोमॅटो','vegetable'),(3,'Potato','बटाटा','vegetable'),(4,'Grapes','द्राक्षे','fruit'),(5,'Pomegranate','डाळिंब','fruit'),(6,'Banana','केळी','fruit'),(7,'Garlic','लसूण','vegetable'),(8,'Green Chilli','हिरवी मिरची','vegetable'),(9,'Cauliflower','फुलकोबी','vegetable'),(10,'Cabbage','कोबी','vegetable'),(11,'Orange','संत्री','fruit'),(12,'Mango','आंबा','fruit'),(13,'Soybean','सोयाबीन','oilseed'),(14,'Cotton','कापूस','fibre'),(15,'Tur','तूर','pulse'),(16,'Chana','हरभरा','pulse'),(17,'Wheat','गहू','cereal'),(18,'Jowar','ज्वारी','cereal'),(19,'Maize','मका','cereal'),(20,'Sugarcane','ऊस','cash')]],
    'markets':[{'id':1,'name_en':'Nashik APMC','name_mr':'नाशिक बाजार','district_id':1},{'id':2,'name_en':'Pune APMC','name_mr':'पुणे बाजार','district_id':2}],
}
def crop(i): return next((c['name_en'] for c in REFERENCE['crops'] if c['id']==i),'Crop')
def validate_refs(data):
    for field,table in [('crop_id','crops'),('district_id','districts'),('delivery_district_id','districts')]:
        if field in data and not any(x['id']==data[field] for x in REFERENCE[table]): raise HTTPException(422,f'Unknown {field}')
    if any(not any(x['id']==v for x in REFERENCE['crops']) for v in data.get('supported_crop_ids',data.get('crop_ids',[]))):raise HTTPException(422,'Unknown crop')
def ensure_space(state,data=None):
    if len(json.dumps(state))+len(json.dumps(data or {}))>100_000_000:raise HTTPException(507,'Application memory capacity reached. Durable storage is required before accepting more records.')
def add(state,table,data):
    ensure_space(state,data)
    if len(state[table])>=5000:raise HTTPException(507,'Record limit reached; configure durable storage')
    data={'id':uid(),'created_at':now(),**data};state[table][data['id']]=data;return data
def get(state,table,key):
    item=state[table].get(key)
    if item is None:raise HTTPException(404,'Record not found')
    return item
def role(user,*roles):
    if user['role'] not in roles:raise HTTPException(403,'This action is not available to your role')
def own(item,user,field):
    if item[field]!=user['id']:raise HTTPException(404,'Record not found')
    return item
def notify(state,user_id,text,link):
    add(state,'notifications',{'user_id':user_id,'type':text,'params':{},'link_path':link,'read_at':None})

async def context(request:Request):
    identity=await run_in_threadpool(require_user,request)
    ident=identity['user_id'];user=STATE['users'].get(ident)
    if user is None:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response=await client.get(f'https://api.clerk.com/v1/users/{ident}',headers={'Authorization':'Bearer '+_secret_key(),'User-Agent':'FarmGrow'})
            if response.status_code!=200:raise HTTPException(503,'Unable to verify your original sign-in account. Contact the application owner.')
            info=response.json()
        except httpx.RequestError:raise HTTPException(503,'Account verification is unavailable. Please retry.')
        verified=[e for e in info.get('email_addresses',[]) if (e.get('verification') or {}).get('status')=='verified']
        primary=next((e for e in verified if e.get('id')==info.get('primary_email_address_id')),None)
        if not primary:raise HTTPException(403,'Verify your primary email address before using FarmGrow')
        admins={e.strip().casefold() for e in os.environ.get('ADMIN_EMAIL','').split(',') if e.strip()}
        is_admin=any(e.get('email_address','').casefold() in admins for e in verified)
        async with IDENTITY_LOCK:
            user=STATE['users'].get(ident)
            if user is None:
                user=add(STATE,'users',{'id':ident,'email':primary['email_address'],'full_name':' '.join(p for p in [info.get('first_name'),info.get('last_name')] if p) or None,'phone':None,'role':'admin' if is_admin else None,'language':'en','status':'active','district_id':None,'onboarded':is_admin,'trader_verification':None,'trader_verification_note':None,'is_demo':False,'details':{}})
    if user['status']!='active':raise HTTPException(403,'Your account is suspended. Contact the administrator.')
    if not user['onboarded'] and request.url.path not in ['/api/me','/api/me/onboarding']:raise HTTPException(403,'Complete your FarmGrow profile first')
    return STATE,user

def listing_out(l):return {**l,'available_qty_kg':max(0,l['total_qty_kg']-l['committed_qty_kg'])}
def requirement_out(r,q):
    cs=[c for c in r['contributions'].values() if c['pool_id']==q.get('pool_id')]
    return {**q,'contracted_qty_kg':sum(d['qty_kg'] for d in r['deals'].values() if d['requirement_id']==q['id']),'pool_committed_qty_kg':sum(c['qty_kg'] for c in cs if c['status']=='committed'),'pool_interested_qty_kg':sum(c['qty_kg'] for c in cs if c['status'] in ['interested','invited'])}
def offer_out(o,u):return {**o,'can_respond':o['status'] in ['pending','countered'] and o['last_actor_id']!=u['id']}
def pool_out(r,p,u):
    cs=[c for c in r['contributions'].values() if c['pool_id']==p['id']];q=get(r,'requirements',p['requirement_id']);mine=next((c for c in cs if c['farmer_id']==u['id']),None)
    return {**p,'committed_qty_kg':sum(c['qty_kg'] for c in cs if c['status'] in ['committed','confirmed']),'interested_qty_kg':sum(c['qty_kg'] for c in cs if c['status'] in ['interested','invited']),'contributor_count':sum(c['status'] in ['committed','confirmed'] for c in cs),'requirement':requirement_out(r,q),'contributions':cs if q['trader_id']==u['id'] or u['role']=='admin' else ([mine] if mine else []),'my_contribution':mine}
def capacity(r,c,start=None,end=None):
    occupied=sum(l['current_qty_kg'] for l in r['lots'].values() if l['chamber_id']==c['id'])
    start=start or day()
    bookings=[b for b in r['bookings'].values() if b['chamber_id']==c['id'] and b['end_date']>start and (not end or b['start_date']<end)]
    points={start};points.update(max(start,b['start_date']) for b in bookings)
    reserved=max([sum(max(0,b['qty_kg']-b['received_qty_kg']) for b in bookings if b['status'] in ['approved','active'] and b['start_date']<=d<b['end_date']) for d in points] or [0])
    return {'capacity_kg':c['capacity_kg'],'occupied_kg':occupied,'reserved_kg':reserved,'available_kg':max(0,c['capacity_kg']-occupied-reserved),'pending_kg':sum(b['qty_kg'] for b in bookings if b['status']=='requested')}
def facility_out(r,f,start=None,end=None):
    cs=[{**c,'capacity':capacity(r,c,start,end)} for c in f['chambers']]
    return {**f,'chambers':cs,'capacity':{k:sum(c['capacity'][k] for c in cs) for k in ['capacity_kg','occupied_kg','reserved_kg','available_kg','pending_kg']}}
def new_deal(r,*,farmer_id,trader_id,crop_id,qty_kg,price_per_qtl,listing_id=None,requirement_id=None,offer_id=None,contribution_id=None,delivery_date=None):
    return add(r,'deals',{'source_type':'offer' if offer_id else 'pool','offer_id':offer_id,'contribution_id':contribution_id,'requirement_id':requirement_id,'listing_id':listing_id,'farmer_id':farmer_id,'trader_id':trader_id,'farmer_name':r['users'][farmer_id]['full_name'],'trader_name':r['users'][trader_id]['full_name'],'farmer_phone':r['users'][farmer_id]['phone'],'trader_phone':r['users'][trader_id]['phone'],'crop_id':crop_id,'qty_kg':qty_kg,'price_per_qtl':price_per_qtl,'delivery_date':delivery_date,'status':'confirmed'})