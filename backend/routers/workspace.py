"""Database-independent adapter for existing FarmGrow APIs, with real Clerk auth.
All business records originate from authenticated user actions. No seed/demo API.
"""
import os
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Request
from clerk_auth import configured
from models.schemas import *
from models.workspace import *
from lib.workspace_store import *
from lib.calc import sell_vs_store

router=APIRouter()

@router.get('/runtime',response_model=RuntimeOut)
async def runtime():
    return RuntimeOut(mode='memory',persistent_accounts=configured(),groq_configured=bool(os.environ.get('GROQ_API_KEY')),today=day(),poll_seconds=3,notice='Application records and photos currently use server memory and are lost if the server restarts. Sign-in accounts are managed separately by the original identity provider. Updates refresh every 3 seconds; this is polling, not guaranteed instant delivery.')

@router.get('/reference',response_model=ReferenceOut)
async def reference():return REFERENCE
@router.get('/me',response_model=MeOut)
async def me(ctx=Depends(context)):return ctx[1]

@router.post('/me/onboarding',response_model=MeOut)
async def onboard(b:OnboardingIn,ctx=Depends(context)):
    r,u=ctx
    if u['onboarded']:raise HTTPException(409,'Profile already completed; use profile settings')
    data=b.model_dump(mode='json');validate_refs(data);details=data['details']
    if b.role in ['trader','storage_manager'] and not all(str(details.get(k) or '').strip() for k in ['city','address']):raise HTTPException(422,'Business city and address are required')
    if b.role=='farmer' and not details.get('main_crops'):raise HTTPException(422,'Enter the crops you grow')
    if b.role=='storage_manager':
        try:capacity_value=float(details.get('capacity_tonnes') or 0)
        except (TypeError,ValueError):raise HTTPException(422,'Enter a valid storage capacity')
        if not details.get('facility_name') or not details.get('supported_commodities') or not 0<capacity_value<=100000:raise HTTPException(422,'Facility name, supported crops and positive capacity are required')
    u.update(full_name=b.full_name.strip(),phone=b.phone,role=b.role,district_id=b.district_id,language=b.language,onboarded=True,trader_verification='pending' if b.role=='trader' else None,details={**details,**{k:data[k] for k in ['village','taluka','land_acres','fpo_name','business_name','gstin','apmc_license_no']}})
    notify(r,u['id'],'Profile completed. You can now use your FarmGrow dashboard.','/app')
    return u

@router.patch('/me',response_model=MeOut)
async def patch_me(b:MePatch,ctx=Depends(context)):
    r,u=ctx;changes=b.model_dump(exclude_none=True)
    if 'details' in changes:
        changes['details']={k:v for k,v in changes['details'].items() if k not in ['role','status','verified','trader_verification','photos']}
        if len(json.dumps(changes['details']))>20000:raise HTTPException(413,'Profile details are too large')
        changes['details']={**u['details'],**changes['details']}
    u.update(changes);return u

@router.post('/me/photos',response_model=MeOut)
async def profile_photos(b:Photos,ctx=Depends(context)):
    ensure_space(ctx[0],b.model_dump());ctx[1]['details']['photos']=b.photos;return ctx[1]

@router.get('/dashboard',response_model=DashboardOut)
async def dashboard(ctx=Depends(context)):
    r,u=ctx;ident=u['id'];offers=[o for o in r['offers'].values() if ident in [o['farmer_id'],o['trader_id']]];deals=[d for d in r['deals'].values() if ident in [d['farmer_id'],d['trader_id']]];fs=[f for f in r['facilities'].values() if f['manager_id']==ident]
    return {'counts':{'declarations':sum(d['farmer_id']==ident for d in r['declarations'].values()),'active_listings':sum(l['farmer_id']==ident and l['status']=='active' for l in r['listings'].values()),'open_offers':sum(o['status'] in ['pending','countered'] for o in offers),'deals':len(deals),'bookings':sum(b['requester_id']==ident for b in r['bookings'].values()),'pool_contributions':sum(c['farmer_id']==ident and c['status'] not in ['withdrawn','declined'] for c in r['contributions'].values()),'open_requirements':sum(q['trader_id']==ident and q['status']=='open' for q in r['requirements'].values()),'contracted_kg':sum(d['qty_kg'] for d in deals),'active_listings_market':sum(l['status']=='active' for l in r['listings'].values()),'facilities':len(fs),'pending_bookings':sum(b['facility_id'] in [f['id'] for f in fs] and b['status']=='requested' for b in r['bookings'].values()),'active_lots':sum(l['facility_id'] in [f['id'] for f in fs] and l['current_qty_kg']>0 for l in r['lots'].values()),'open_alerts':sum(a['facility_id'] in [f['id'] for f in fs] and not a['resolved_at'] for a in r['alerts'].values())}}

@router.get('/declarations/mine',response_model=list[DeclarationOut])
async def declarations_mine(ctx=Depends(context)):
    r,u=ctx;role(u,'farmer');return [d for d in r['declarations'].values() if d['farmer_id']==u['id']]
@router.get('/declarations/upcoming',response_model=list[DeclarationOut])
async def upcoming(crop_id:int|None=None,district_id:int|None=None,ctx=Depends(context)):
    r,u=ctx;role(u,'trader','farmer');return [d for d in r['declarations'].values() if d['visible_to_buyers'] and d['status']=='declared' and (not crop_id or d['crop_id']==crop_id) and (not district_id or d['district_id']==district_id)]
@router.post('/declarations',response_model=DeclarationOut)
async def declare(b:DeclarationIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer');data=b.model_dump(mode='json');validate_refs(data)
    d=add(r,'declarations',{**data,'farmer_id':u['id'],'farmer_name':u['full_name'],'status':'declared','is_demo':False});notify(r,u['id'],f'Harvest plan recorded: {crop(b.crop_id)}; expected {b.expected_from}.','/app/harvests');return d
@router.patch('/declarations/{ident}/status',response_model=DeclarationOut)
async def declaration_status(ident:str,b:DeclarationStatusIn,ctx=Depends(context)):
    d=own(get(ctx[0],'declarations',ident),ctx[1],'farmer_id')
    if d['status'] not in ['declared','harvested'] or b.status=='listed':raise HTTPException(409,'Create an actual listing to confirm harvested quantity; closed declarations cannot be changed')
    d['status']=b.status;return d

@router.get('/listings/mine',response_model=list[PhotoListingOut])
async def my_listings(ctx=Depends(context)):
    r,u=ctx;role(u,'farmer');return [listing_out(l) for l in r['listings'].values() if l['farmer_id']==u['id']]
@router.get('/listings',response_model=list[PhotoListingOut])
async def listings(crop_id:int|None=None,district_id:int|None=None,grade:str|None=None,min_qty:float=0,available_on:str|None=None,search:str='',ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','admin')
    return [listing_out(l) for l in reversed(list(r['listings'].values())) if l['status']=='active' and listing_out(l)['available_qty_kg']>0 and listing_out(l)['available_qty_kg']>=min_qty and (not crop_id or l['crop_id']==crop_id) and (not district_id or l['district_id']==district_id) and (not grade or l['grade']==grade) and (not available_on or l['available_from']<=available_on<=(l['available_to'] or '9999-12-31')) and (not search or search.lower() in f"{l['variety']} {l['farmer_name']} {l['pickup_location']} {crop(l['crop_id'])}".lower())]
@router.post('/listings',response_model=PhotoListingOut)
async def create_listing(b:PhotoListingIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer');data=b.model_dump(mode='json');validate_refs(data);d=None
    if b.declaration_id:
        d=own(get(r,'declarations',b.declaration_id),u,'farmer_id')
        if d['crop_id']!=b.crop_id or d['status'] not in ['declared','harvested']:raise HTTPException(409,'Select an unlisted harvest plan for the same crop')
    l=add(r,'listings',{**data,'farmer_id':u['id'],'farmer_name':u['full_name'],'committed_qty_kg':0,'status':'active','is_demo':False})
    if d:d['status']='listed'
    for t in r['users'].values():
        if t['role']=='trader':notify(r,t['id'],f'New harvest: {crop(b.crop_id)}, {b.total_qty_kg:g} kg','/app/supply')
    return listing_out(l)
@router.patch('/listings/{ident}',response_model=PhotoListingOut)
async def edit_listing(ident:str,b:PhotoListingIn,ctx=Depends(context)):
    r,u=ctx;l=own(get(r,'listings',ident),u,'farmer_id')
    if l['status']!='active' or l['committed_qty_kg'] or any(o['listing_id']==ident and o['status'] in ['pending','countered'] for o in r['offers'].values()):raise HTTPException(409,'Resolve open offers and commitments before editing this listing')
    if b.declaration_id!=l['declaration_id']:raise HTTPException(422,'A listing cannot be moved to another harvest plan')
    data=b.model_dump(mode='json');validate_refs(data);ensure_space(r,data);l.update(data);return listing_out(l)
@router.get('/listings/{ident}',response_model=PhotoListingOut)
async def listing_detail(ident:str,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','admin');l=get(r,'listings',ident)
    if l['status']!='active' and l['farmer_id']!=u['id'] and not any(o['listing_id']==ident and o['trader_id']==u['id'] for o in r['offers'].values()):raise HTTPException(404,'Listing not found')
    return listing_out(l)
@router.post('/listings/{ident}/withdraw',response_model=OkOut)
async def withdraw_listing(ident:str,ctx=Depends(context)):
    r,u=ctx;l=own(get(r,'listings',ident),u,'farmer_id')
    if l['committed_qty_kg']:raise HTTPException(409,'A committed listing cannot be withdrawn')
    l['status']='withdrawn'
    for o in r['offers'].values():
        if o['listing_id']==ident and o['status'] in ['pending','countered']:o['status']='withdrawn';notify(r,o['trader_id'],'Harvest listing was withdrawn','/app/offers')
    return OkOut()

@router.get('/requirements/mine',response_model=list[PriceRangeOut])
async def my_requirements(ctx=Depends(context)):
    r,u=ctx;role(u,'trader');return [requirement_out(r,q) for q in r['requirements'].values() if q['trader_id']==u['id']]
@router.get('/requirements',response_model=list[PriceRangeOut])
async def requirements(crop_id:int|None=None,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','admin');return [requirement_out(r,q) for q in r['requirements'].values() if q['status']=='open' and (not crop_id or crop_id==q['crop_id'])]
@router.post('/requirements',response_model=PriceRangeOut)
async def create_requirement(b:PriceRangeIn,ctx=Depends(context)):
    r,u=ctx;role(u,'trader')
    if u['trader_verification']!='verified':raise HTTPException(403,'An administrator must verify your trader account before publishing requirements')
    data=b.model_dump(mode='json');validate_refs(data)
    if b.allow_collective and not b.target_price_per_qtl:raise HTTPException(422,'Collective supply requires an explicit target price before farmers commit')
    q=add(r,'requirements',{**data,'trader_id':u['id'],'trader_name':u['full_name'],'status':'open','is_demo':False,'pool_id':None})
    if b.allow_collective:
        p=add(r,'pools',{'requirement_id':q['id'],'target_qty_kg':b.required_qty_kg,'min_contribution_kg':b.min_contribution_kg,'commit_deadline':str(b.delivery_to),'status':'forming'});q['pool_id']=p['id']
    for f in r['users'].values():
        if f['role']=='farmer':notify(r,f['id'],f'New buyer requirement: {crop(b.crop_id)}, {b.required_qty_kg:g} kg','/app/requirements')
    return requirement_out(r,q)
@router.post('/requirements/{ident}/close',response_model=OkOut)
async def close_requirement(ident:str,ctx=Depends(context)):
    r,u=ctx;q=own(get(r,'requirements',ident),u,'trader_id')
    if any(c['pool_id']==q.get('pool_id') and c['status']=='committed' for c in r['contributions'].values()):raise HTTPException(409,'Confirm outstanding collective commitments before closing')
    q['status']='closed';return OkOut()
def match_out(item,kind):
    return {'kind':kind,'id':item['id'],'crop_id':item['crop_id'],'counterparty_name':item.get('farmer_name',item.get('trader_name')),'district_id':item.get('district_id',item.get('delivery_district_id')),'qty_kg':item.get('available_qty_kg',item.get('required_qty_kg',item.get('expected_qty_kg',0))),'price_per_qtl':item.get('asking_price_per_qtl',item.get('target_price_per_qtl')),'date_from':item.get('available_from',item.get('delivery_from',item.get('expected_from'))),'date_to':item.get('available_to',item.get('delivery_to',item.get('expected_to'))),'grade':item.get('grade'),'variety':item.get('variety'),'score':60,'breakdown':{'crop':60},'is_demo':False}
@router.get('/listings/{ident}/matches',response_model=list[MatchOut])
async def listing_matches(ident:str,ctx=Depends(context)):
    r,u=ctx;l=own(get(r,'listings',ident),u,'farmer_id');return [match_out(q,'requirement') for q in r['requirements'].values() if q['crop_id']==l['crop_id'] and q['status']=='open' and (not q['grade'] or q['grade']==l['grade'])]
@router.get('/requirements/{ident}/matches',response_model=list[MatchOut])
async def req_matches(ident:str,ctx=Depends(context)):
    r,u=ctx;q=own(get(r,'requirements',ident),u,'trader_id');return [match_out(listing_out(l),'listing') for l in r['listings'].values() if l['crop_id']==q['crop_id'] and l['status']=='active' and listing_out(l)['available_qty_kg']>0 and (not q['grade'] or q['grade']==l['grade'])]

@router.post('/offers',response_model=OfferOut)
async def create_offer(b:OfferIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader');l=get(r,'listings',b.listing_id);q=get(r,'requirements',b.requirement_id) if b.requirement_id else None
    if u['role']=='farmer':
        own(l,u,'farmer_id')
        if not q:raise HTTPException(422,'Choose a buyer requirement')
        trader=q['trader_id']
    else:trader=u['id']
    if trader==l['farmer_id']:raise HTTPException(422,'You cannot trade with yourself')
    if r['users'][trader]['trader_verification']!='verified':raise HTTPException(403,'Trader verification required')
    if q and (q['crop_id']!=l['crop_id'] or q['trader_id']!=trader or q['status']!='open'):raise HTTPException(409,'Requirement is not a compatible open demand')
    if l['status']!='active' or b.qty_kg>listing_out(l)['available_qty_kg']:raise HTTPException(409,'Insufficient available harvest')
    rev={'id':uid(),'revision_no':1,'proposed_by':u['id'],'created_at':now(),**b.model_dump(mode='json',exclude={'listing_id','requirement_id'})}
    o=add(r,'offers',{'listing_id':l['id'],'requirement_id':b.requirement_id,'farmer_id':l['farmer_id'],'trader_id':trader,'farmer_name':l['farmer_name'],'trader_name':r['users'][trader]['full_name'],'crop_id':l['crop_id'],'status':'pending','current_revision':1,'last_actor_id':u['id'],'expires_at':None,'updated_at':now(),'latest':rev,'revisions':[rev]})
    notify(r,trader if u['role']=='farmer' else l['farmer_id'],f'New offer for {crop(l["crop_id"])}',f'/app/offers/{o["id"]}');return offer_out(o,u)
def private_offer(r,u,ident):
    o=get(r,'offers',ident)
    if u['id'] not in [o['farmer_id'],o['trader_id']]:raise HTTPException(404,'Offer not found')
    return o
@router.get('/offers',response_model=list[OfferOut])
async def offers(ctx=Depends(context)):
    r,u=ctx;return [offer_out(o,u) for o in reversed(list(r['offers'].values())) if u['id'] in [o['farmer_id'],o['trader_id']]]
@router.get('/offers/{ident}',response_model=OfferOut)
async def offer(ident:str,ctx=Depends(context)):return offer_out(private_offer(*ctx,ident),ctx[1])
@router.post('/offers/{ident}/counter',response_model=OfferOut)
async def counter(ident:str,b:CounterIn,ctx=Depends(context)):
    r,u=ctx;o=private_offer(r,u,ident)
    if not offer_out(o,u)['can_respond']:raise HTTPException(409,'Wait for the other party, or this offer is closed')
    if o['current_revision']>=4:raise HTTPException(409,'Maximum three counteroffers reached')
    l=get(r,'listings',o['listing_id'])
    if b.qty_kg>listing_out(l)['available_qty_kg'] or l['status']!='active':raise HTTPException(409,'Insufficient harvest quantity')
    rev={'id':uid(),'revision_no':o['current_revision']+1,'proposed_by':u['id'],'created_at':now(),**b.model_dump(mode='json')};o.update(status='countered',current_revision=rev['revision_no'],last_actor_id=u['id'],latest=rev,updated_at=now());o['revisions'].append(rev)
    notify(r,o['trader_id'] if u['id']==o['farmer_id'] else o['farmer_id'],'Counteroffer received',f'/app/offers/{ident}');return offer_out(o,u)
@router.post('/offers/{ident}/{action}',response_model=OfferOut)
async def offer_action(ident:str,action:Literal['accept','reject','withdraw'],ctx=Depends(context)):
    r,u=ctx;o=private_offer(r,u,ident)
    if o['status'] not in ['pending','countered']:raise HTTPException(409,'Offer is already closed')
    if (action=='withdraw')!=(o['last_actor_id']==u['id']):raise HTTPException(403,'Only the appropriate party can perform this action')
    if action=='accept':
        l=get(r,'listings',o['listing_id']);rev=o['latest'];q=get(r,'requirements',o['requirement_id']) if o['requirement_id'] else None
        if l['status']!='active' or rev['qty_kg']>listing_out(l)['available_qty_kg']:raise HTTPException(409,'Harvest is no longer available in this quantity')
        if q and (q['status']!='open' or rev['qty_kg']+requirement_out(r,q)['contracted_qty_kg']+requirement_out(r,q)['pool_committed_qty_kg']>q['required_qty_kg']):raise HTTPException(409,'Requirement no longer has enough uncommitted demand')
        new_deal(r,farmer_id=o['farmer_id'],trader_id=o['trader_id'],crop_id=o['crop_id'],qty_kg=rev['qty_kg'],price_per_qtl=rev['price_per_qtl'],listing_id=l['id'],requirement_id=o['requirement_id'],offer_id=o['id'],delivery_date=rev['delivery_date']);l['committed_qty_kg']+=rev['qty_kg']
        if not listing_out(l)['available_qty_kg']:l['status']='sold_out'
    o.update(status={'accept':'accepted','reject':'rejected','withdraw':'withdrawn'}[action],updated_at=now())
    for who in [o['farmer_id'],o['trader_id']]:notify(r,who,f'Offer {o["status"]}: {crop(o["crop_id"])}',f'/app/offers/{ident}')
    return offer_out(o,u)

@router.get('/deals',response_model=list[DealOut])
async def deals(ctx=Depends(context)):
    r,u=ctx;return [d for d in r['deals'].values() if u['id'] in [d['farmer_id'],d['trader_id']]]
@router.patch('/deals/{ident}/status',response_model=DealOut)
async def deal_status(ident:str,b:DealStatusIn,ctx=Depends(context)):
    r,u=ctx;d=get(r,'deals',ident)
    own(d,u,'farmer_id' if b.status=='in_fulfilment' else 'trader_id')
    if (d['status'],b.status) not in [('confirmed','in_fulfilment'),('in_fulfilment','completed')]:raise HTTPException(409,'Invalid delivery progression')
    d['status']=b.status
    for who in [d['farmer_id'],d['trader_id']]:notify(r,who,f'Deal status: {b.status}','/app/deals')
    return d

@router.get('/pools/mine',response_model=list[PoolOut])
async def pools(ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader');return [pool_out(r,p,u) for p in r['pools'].values() if u['role']=='farmer' or r['requirements'][p['requirement_id']]['trader_id']==u['id']]
@router.get('/pools/{ident}',response_model=PoolOut)
async def pool(ident:str,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','admin');p=get(r,'pools',ident)
    if u['role']=='trader':own(get(r,'requirements',p['requirement_id']),u,'trader_id')
    return pool_out(r,p,u)
@router.post('/pools/{ident}/interest',response_model=PoolOut)
async def interest(ident:str,b:InterestIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer');p=get(r,'pools',ident);q=get(r,'requirements',p['requirement_id'])
    if p['status'] not in ['forming','target_reached'] or q['status']!='open' or (p['commit_deadline'] and p['commit_deadline']<day()):raise HTTPException(409,'Pool is closed')
    if b.qty_kg<(p['min_contribution_kg'] or 0) or b.qty_kg>p['target_qty_kg']:raise HTTPException(422,'Quantity must meet the minimum and not exceed the pool target')
    existing=next((c for c in r['contributions'].values() if c['pool_id']==ident and c['farmer_id']==u['id']),None)
    if existing and existing['status'] not in ['withdrawn','declined']:raise HTTPException(409,'Your interest is already recorded')
    data={'pool_id':ident,'farmer_id':u['id'],'farmer_name':u['full_name'],'farmer_district_id':u['district_id'],'listing_id':None,'qty_kg':b.qty_kg,'status':'interested','interested_at':now(),'committed_at':None,'note':b.note}
    if existing:existing.update(data)
    else:add(r,'contributions',data)
    notify(r,q['trader_id'],'A farmer expressed interest — not yet committed',f'/app/pools/{ident}');return pool_out(r,p,u)
@router.post('/contributions/{ident}/commit',response_model=PoolOut)
async def commit(ident:str,b:CommitIn,ctx=Depends(context)):
    r,u=ctx;c=own(get(r,'contributions',ident),u,'farmer_id');p=get(r,'pools',c['pool_id']);q=get(r,'requirements',p['requirement_id']);l=own(get(r,'listings',b.listing_id),u,'farmer_id')
    remaining=p['target_qty_kg']-pool_out(r,p,u)['committed_qty_kg']-requirement_out(r,q)['contracted_qty_kg']
    if c['status']!='invited' or p['status'] not in ['forming','target_reached'] or q['status']!='open' or (p['commit_deadline'] and p['commit_deadline']<day()):raise HTTPException(409,'A current trader invitation is required')
    if l['crop_id']!=q['crop_id'] or (q['grade'] and l['grade']!=q['grade']) or l['status']!='active' or b.qty_kg>listing_out(l)['available_qty_kg'] or b.qty_kg>remaining or b.qty_kg<(p['min_contribution_kg'] or 0):raise HTTPException(409,'Quantity, crop or quality does not fit available harvest and remaining demand')
    l['committed_qty_kg']+=b.qty_kg;c.update(status='committed',listing_id=l['id'],qty_kg=b.qty_kg,committed_at=now())
    if pool_out(r,p,u)['committed_qty_kg']>=p['target_qty_kg']:p['status']='target_reached'
    notify(r,q['trader_id'],'Farmer confirmed a supply commitment',f'/app/pools/{p["id"]}');return pool_out(r,p,u)
@router.post('/contributions/{ident}/{action}',response_model=PoolOut)
async def contribution_action(ident:str,action:Literal['invite','decline','withdraw'],ctx=Depends(context)):
    r,u=ctx;c=get(r,'contributions',ident);p=get(r,'pools',c['pool_id']);q=get(r,'requirements',p['requirement_id'])
    if p['status']=='buyer_confirmed':raise HTTPException(409,'Pool already confirmed')
    if action=='withdraw':
        own(c,u,'farmer_id')
        if c['status'] not in ['interested','invited','committed']:raise HTTPException(409,'Contribution is not active')
        if c['status']=='committed':r['listings'][c['listing_id']]['committed_qty_kg']-=c['qty_kg']
        c['status']='withdrawn';p['status']='forming'
    else:
        own(q,u,'trader_id')
        if c['status'] not in (['interested'] if action=='invite' else ['interested','invited']):raise HTTPException(409,'Invalid contribution transition')
        c['status']='invited' if action=='invite' else 'declined'
    for who in [c['farmer_id'],q['trader_id']]:notify(r,who,f'Collective supply: {c["status"]}',f'/app/pools/{p["id"]}')
    return pool_out(r,p,u)
@router.post('/pools/{ident}/confirm',response_model=PoolOut)
async def confirm_pool(ident:str,ctx=Depends(context)):
    r,u=ctx;p=get(r,'pools',ident);q=own(get(r,'requirements',p['requirement_id']),u,'trader_id');cs=[c for c in r['contributions'].values() if c['pool_id']==ident and c['status']=='committed']
    if p['status']=='buyer_confirmed' or q['status']!='open' or not cs:raise HTTPException(409,'No unconfirmed commitments in an open pool')
    if not q['target_price_per_qtl']:raise HTTPException(409,'An agreed target price is required')
    for c in cs:
        new_deal(r,farmer_id=c['farmer_id'],trader_id=u['id'],crop_id=q['crop_id'],qty_kg=c['qty_kg'],price_per_qtl=q['target_price_per_qtl'],listing_id=c['listing_id'],requirement_id=q['id'],contribution_id=c['id'],delivery_date=q['delivery_from']);c['status']='confirmed';notify(r,c['farmer_id'],'Buyer confirmed your collective supply','/app/deals')
    p['status']='buyer_confirmed';return pool_out(r,p,u)

@router.get('/storage/facilities',response_model=list[PhotoFacilityOut])
async def facilities(district_id:int|None=None,start:str|None=None,end:str|None=None,ctx=Depends(context)):
    r,u=ctx;return [facility_out(r,f,start,end) for f in r['facilities'].values() if f['status']=='approved' and (not district_id or f['district_id']==district_id)]
@router.get('/manager/facilities',response_model=list[PhotoFacilityOut])
async def manager_facilities(ctx=Depends(context)):
    r,u=ctx;role(u,'storage_manager');return [facility_out(r,f) for f in r['facilities'].values() if f['manager_id']==u['id']]
@router.post('/manager/facilities',response_model=PhotoFacilityOut)
async def create_facility(b:PhotoFacilityIn,ctx=Depends(context)):
    r,u=ctx;role(u,'storage_manager');data=b.model_dump(mode='json');validate_refs(data)
    for c in data['chambers']:
        if c['temp_c_min'] is not None and c['temp_c_max'] is not None and c['temp_c_min']>c['temp_c_max']:raise HTTPException(422,'Temperature minimum exceeds maximum')
    f=add(r,'facilities',{**data,'manager_id':u['id'],'manager_name':u['full_name'],'status':'pending','review_note':None,'is_demo':False});f['chambers']=[{**c,'id':uid(),'facility_id':f['id'],'status':'active'} for c in data['chambers']];return facility_out(r,f)
@router.patch('/manager/facilities/{ident}',response_model=PhotoFacilityOut)
async def update_facility(ident:str,b:FacilityPatch,ctx=Depends(context)):
    r,u=ctx;f=own(get(r,'facilities',ident),u,'manager_id');f.update(b.model_dump(exclude_none=True));return facility_out(r,f)
@router.post('/manager/facilities/{ident}/photos',response_model=PhotoFacilityOut)
async def facility_photos(ident:str,b:Photos,ctx=Depends(context)):
    r,u=ctx;f=own(get(r,'facilities',ident),u,'manager_id');ensure_space(r,b.model_dump());f['photos']=b.photos;return facility_out(r,f)
@router.get('/storage/bookings/mine',response_model=list[BookingDetailsOut])
async def my_bookings(ctx=Depends(context)):
    r,u=ctx;return [b for b in r['bookings'].values() if b['requester_id']==u['id']]
def booking_valid(r,f,chamber_id,start,end,qty,crop_id):
    c=next((c for c in f['chambers'] if c['id']==chamber_id),None)
    if not c or f['status']!='approved':raise HTTPException(409,'Facility or chamber is not available')
    if start<date.fromisoformat(day()) or (end-start).days<f['min_duration_days']:raise HTTPException(422,'Choose current dates and meet the minimum storage duration')
    if f.get('supported_crop_ids') and crop_id not in f['supported_crop_ids']:raise HTTPException(422,'This crop is not listed as supported by the facility')
    if qty>capacity(r,c,str(start),str(end))['available_kg']:raise HTTPException(409,'Insufficient capacity for these dates')
    return c
@router.post('/storage/bookings',response_model=BookingDetailsOut)
async def book(b:BookingIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader');f=get(r,'facilities',b.facility_id);validate_refs(b.model_dump());c=booking_valid(r,f,b.chamber_id,b.start_date,b.end_date,b.qty_kg,b.crop_id)
    item=add(r,'bookings',{**b.model_dump(mode='json'),'facility_name':f['name'],'chamber_name':c['name'],'requester_id':u['id'],'requester_name':u['full_name'],'requester_phone':u['phone'],'received_qty_kg':0,'rate_per_tonne_month':f['rate_per_tonne_month'],'estimated_cost':round(b.qty_kg/1000*f['rate_per_tonne_month']*(b.end_date-b.start_date).days/30,2),'status':'requested','decision_note':None,'decided_at':None,'suggested_change':None,'is_demo':False});notify(r,f['manager_id'],'New cold-storage booking request','/app/storage/bookings');return item
@router.post('/storage/bookings/{ident}/cancel',response_model=OkOut)
async def cancel_booking(ident:str,ctx=Depends(context)):
    r,u=ctx;b=own(get(r,'bookings',ident),u,'requester_id')
    if b['status'] not in ['requested','changes_proposed','approved'] or b['received_qty_kg']:raise HTTPException(409,'This booking cannot be cancelled')
    b['status']='cancelled';notify(r,r['facilities'][b['facility_id']]['manager_id'],'Booking cancelled','/app/storage/bookings');return OkOut()
@router.get('/manager/bookings',response_model=list[BookingDetailsOut])
async def manager_bookings(status:str|None=None,ctx=Depends(context)):
    r,u=ctx;role(u,'storage_manager');return [b for b in r['bookings'].values() if r['facilities'][b['facility_id']]['manager_id']==u['id'] and (not status or status==b['status'])]
def managed_booking(r,u,ident):
    role(u,'storage_manager');b=get(r,'bookings',ident);f=own(get(r,'facilities',b['facility_id']),u,'manager_id');return b,f
@router.post('/manager/bookings/{ident}/suggest',response_model=BookingDetailsOut)
async def suggest_booking(ident:str,b:BookingChangeIn,ctx=Depends(context)):
    r,u=ctx;item,f=managed_booking(r,u,ident)
    if item['status'] not in ['requested','changes_proposed']:raise HTTPException(409,'Only an unapproved request can be revised')
    booking_valid(r,f,item['chamber_id'],b.start_date,b.end_date,b.qty_kg,item['crop_id']);item.update(status='changes_proposed',suggested_change=b.model_dump(mode='json'),decision_note=b.note)
    notify(r,item['requester_id'],'Storage manager proposed new booking terms. Review before agreeing.','/app/storage');return item
@router.post('/storage/bookings/{ident}/accept-change',response_model=BookingDetailsOut)
async def accept_change(ident:str,ctx=Depends(context)):
    r,u=ctx;item=own(get(r,'bookings',ident),u,'requester_id');f=get(r,'facilities',item['facility_id']);change=item.get('suggested_change')
    if item['status']!='changes_proposed' or not change:raise HTTPException(409,'No current proposed change')
    b=BookingChangeIn(**change);booking_valid(r,f,item['chamber_id'],b.start_date,b.end_date,b.qty_kg,item['crop_id'])
    item.update(start_date=str(b.start_date),end_date=str(b.end_date),qty_kg=b.qty_kg,estimated_cost=round(b.qty_kg/1000*item['rate_per_tonne_month']*(b.end_date-b.start_date).days/30,2),status='requested',suggested_change=None)
    notify(r,f['manager_id'],'Requester agreed to revised booking terms; approval required','/app/storage/bookings');return item
@router.post('/manager/bookings/{ident}/approve',response_model=BookingDetailsOut)
async def approve_booking(ident:str,b:DecisionIn,ctx=Depends(context)):
    r,u=ctx;item,f=managed_booking(r,u,ident)
    if item['status']!='requested':raise HTTPException(409,'Only requested bookings can be approved')
    booking_valid(r,f,item['chamber_id'],date.fromisoformat(item['start_date']),date.fromisoformat(item['end_date']),item['qty_kg'],item['crop_id'])
    item.update(status='approved',decision_note=b.note,decided_at=now());notify(r,item['requester_id'],'Your cold-storage booking was approved','/app/storage');return item
@router.post('/manager/bookings/{ident}/reject',response_model=BookingDetailsOut)
async def reject_booking(ident:str,b:DecisionIn,ctx=Depends(context)):
    r,u=ctx;item,f=managed_booking(r,u,ident)
    if item['status'] not in ['requested','changes_proposed']:raise HTTPException(409,'Only an unapproved request can be rejected')
    item.update(status='rejected',decision_note=b.note,decided_at=now());notify(r,item['requester_id'],'Storage request rejected; review the manager note','/app/storage');return item
@router.post('/manager/bookings/{ident}/intake',response_model=LotOut)
async def intake(ident:str,b:IntakeIn,ctx=Depends(context)):
    r,u=ctx;item,f=managed_booking(r,u,ident)
    if item['status'] not in ['approved','active'] or b.qty_kg>item['qty_kg']-item['received_qty_kg']:raise HTTPException(409,'Intake exceeds approved remaining quantity')
    if str(b.received_on)>day() or not item['start_date']<=str(b.received_on)<item['end_date']:raise HTTPException(422,'Receipt date must be within booking dates and not in the future')
    c=next(c for c in f['chambers'] if c['id']==item['chamber_id']);cap=capacity(r,c)
    if cap['occupied_kg']+b.qty_kg>c['capacity_kg']:raise HTTPException(409,'Physical intake would exceed chamber capacity')
    l=add(r,'lots',{**b.model_dump(mode='json',exclude={'qty_kg'}),'booking_id':ident,'chamber_id':item['chamber_id'],'chamber_name':item['chamber_name'],'facility_id':f['id'],'crop_id':item['crop_id'],'lot_code':'FG-'+uid()[:8].upper(),'received_qty_kg':b.qty_kg,'current_qty_kg':b.qty_kg,'status':'in_storage','owner_name':item['requester_name'],'last_inspected_on':None,'storage_life':{'status':'no_verified_reference'},'is_demo':False})
    item['received_qty_kg']+=b.qty_kg;item['status']='active';notify(r,item['requester_id'],'Produce intake recorded in storage','/app/storage')
    add(r,'alerts',{'facility_id':f['id'],'lot_id':l['id'],'booking_id':ident,'type':f'Inspect new intake {l["lot_code"]}; follow your operating review schedule.','severity':'info','params':{},'resolved_at':None});return l
@router.post('/manager/bookings/{ident}/complete',response_model=BookingDetailsOut)
async def complete_booking(ident:str,ctx=Depends(context)):
    r,u=ctx;item,f=managed_booking(r,u,ident)
    if item['status']!='active' or any(l['booking_id']==ident and l['current_qty_kg'] for l in r['lots'].values()):raise HTTPException(409,'Release all received stock before completing the booking')
    item['status']='completed';notify(r,item['requester_id'],'Storage booking completed','/app/storage');return item
@router.get('/manager/lots',response_model=list[LotOut])
async def lots(include_released:bool=False,ctx=Depends(context)):
    r,u=ctx;role(u,'storage_manager');return [l for l in r['lots'].values() if r['facilities'][l['facility_id']]['manager_id']==u['id'] and (include_released or l['current_qty_kg']>0)]
@router.get('/storage/lots/mine',response_model=list[LotOut])
async def my_lots(ctx=Depends(context)):
    r,u=ctx;return [l for l in r['lots'].values() if r['bookings'][l['booking_id']]['requester_id']==u['id']]
@router.post('/manager/lots/{ident}/release',response_model=LotOut)
async def release(ident:str,b:ReleaseIn,ctx=Depends(context)):
    r,u=ctx;l=get(r,'lots',ident);own(get(r,'facilities',l['facility_id']),u,'manager_id')
    if b.qty_kg>l['current_qty_kg']:raise HTTPException(409,'Release exceeds stock in storage')
    l['current_qty_kg']-=b.qty_kg;l['status']='released' if not l['current_qty_kg'] else 'partially_released';notify(r,r['bookings'][l['booking_id']]['requester_id'],f'Released {b.qty_kg:g} kg from storage','/app/storage');return l
@router.post('/manager/lots/{ident}/inspections',response_model=LotOut)
async def inspect(ident:str,b:InspectionIn,ctx=Depends(context)):
    r,u=ctx;l=get(r,'lots',ident);f=own(get(r,'facilities',l['facility_id']),u,'manager_id');c=next(c for c in f['chambers'] if c['id']==l['chamber_id'])
    if not l['current_qty_kg'] or str(b.inspected_on)>day() or str(b.inspected_on)<l['received_on']:raise HTTPException(422,'Choose a valid inspection date for active stock')
    l.update(last_inspected_on=str(b.inspected_on),recorded_temp_c=b.temp_c,recorded_rh=b.rh);l['storage_life']['latest_condition']=b.condition
    temp_deviation=b.temp_c is not None and ((c['temp_c_min'] is not None and b.temp_c<c['temp_c_min']) or (c['temp_c_max'] is not None and b.temp_c>c['temp_c_max']))
    ref=next((x for x in r['references'].values() if x['crop_id']==l['crop_id'] and x['status']=='verified'),None)
    humidity_deviation=ref and b.rh is not None and ((ref['storage_rh_min'] is not None and b.rh<ref['storage_rh_min']) or (ref['storage_rh_max'] is not None and b.rh>ref['storage_rh_max']))
    if b.condition!='good' or temp_deviation or humidity_deviation:
        add(r,'alerts',{'facility_id':f['id'],'lot_id':ident,'booking_id':l['booking_id'],'type':f'{l["lot_code"]}: condition {b.condition}; temperature deviation {bool(temp_deviation)}; humidity deviation {bool(humidity_deviation)}','severity':'warning','params':{},'resolved_at':None});notify(r,r['bookings'][l['booking_id']]['requester_id'],'Storage inspection reported an issue; contact your manager','/app/storage')
    return l
@router.get('/manager/alerts',response_model=list[AlertOut])
async def alerts(ctx=Depends(context)):
    r,u=ctx;role(u,'storage_manager');return [a for a in r['alerts'].values() if r['facilities'][a['facility_id']]['manager_id']==u['id'] and not a['resolved_at']]
@router.post('/manager/alerts/{ident}/resolve',response_model=OkOut)
async def resolve_alert(ident:str,ctx=Depends(context)):
    r,u=ctx;a=get(r,'alerts',ident);own(get(r,'facilities',a['facility_id']),u,'manager_id');a['resolved_at']=now();return OkOut()
@router.get('/manager/dashboard',response_model=ManagerDashboardOut)
async def manager_dashboard(ctx=Depends(context)):
    fs=await manager_facilities(ctx);c=(await dashboard(ctx))['counts'];return {'facilities':fs,'pending_bookings':c['pending_bookings'],'active_lots':c['active_lots'],'open_alerts':c['open_alerts']}

@router.get('/notifications',response_model=NotificationListOut)
async def notifications(ctx=Depends(context)):
    r,u=ctx;items=[n for n in reversed(list(r['notifications'].values())) if n['user_id']==u['id']];return {'items':items,'unread':sum(not n['read_at'] for n in items)}
@router.post('/notifications/read-all',response_model=OkOut)
async def read_all(ctx=Depends(context)):
    for n in ctx[0]['notifications'].values():
        if n['user_id']==ctx[1]['id']:n['read_at']=now()
    return OkOut()
@router.post('/notifications/{ident}/read',response_model=OkOut)
async def read_notification(ident:str,ctx=Depends(context)):
    own(get(ctx[0],'notifications',ident),ctx[1],'user_id')['read_at']=now();return OkOut()
@router.post('/calc/sell-vs-store',response_model=SellStoreOut)
async def calculate(b:SellStoreIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader');out=sell_vs_store(b);r['calculations'][u['id']]={'inputs':b.model_dump(),'result':out.model_dump(),'calculated_at':now()};return out
@router.get('/crops/{ident}/guidance',response_model=CropReferenceOut|None)
async def guidance(ident:int):return next((x for x in STATE['references'].values() if x['crop_id']==ident and x['status']=='verified'),None)

@router.get('/admin/overview',response_model=AdminOverviewOut)
async def overview(ctx=Depends(context)):
    r,u=ctx;role(u,'admin');return {'users_by_role':{rol:sum(x['role']==rol for x in r['users'].values()) for rol in ROLES},'pending_traders':sum(x['trader_verification']=='pending' for x in r['users'].values()),'pending_facilities':sum(f['status']=='pending' for f in r['facilities'].values()),'open_requirements':sum(q['status']=='open' for q in r['requirements'].values()),'active_listings':sum(l['status']=='active' for l in r['listings'].values()),'deals':len(r['deals']),'draft_references':sum(x['status']=='draft' for x in r['references'].values())}
@router.get('/admin/users',response_model=list[AdminUserOut])
async def users(request:Request,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');rol=request.query_params.get('role');return [{**x,'business_name':x['details'].get('business_name')} for x in r['users'].values() if x['onboarded'] and (not rol or x['role']==rol)]
@router.patch('/admin/users/{ident}/role',response_model=OkOut)
async def set_role(ident:str,b:RoleIn,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');x=get(r,'users',ident)
    if b.role=='admin' or x['role']=='admin':raise HTTPException(403,'Administrator access is granted only by the configured verified-email allowlist')
    if any(xid in [ident] for table,fields in [('listings',['farmer_id']),('requirements',['trader_id']),('facilities',['manager_id'])] for row in r[table].values() for xid in [row[fields[0]]]):raise HTTPException(409,'Role changes are blocked while this user owns business records')
    x['role']=b.role;x['trader_verification']='pending' if b.role=='trader' else None;return OkOut()
@router.patch('/admin/users/{ident}/status',response_model=OkOut)
async def set_status(ident:str,b:UserStatusIn,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');x=get(r,'users',ident)
    if x['role']=='admin':raise HTTPException(409,'Administrator access cannot be suspended here')
    x['status']=b.status;return OkOut()
@router.post('/admin/traders/{ident}/{action}',response_model=OkOut)
async def verify_trader(ident:str,action:Literal['verify','reject'],b:DecisionIn,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');x=get(r,'users',ident)
    if x['role']!='trader':raise HTTPException(422,'Select a trader account')
    x['trader_verification']='verified' if action=='verify' else 'rejected';x['trader_verification_note']=b.note;notify(r,ident,f'Trader verification: {x["trader_verification"]}','/app');return OkOut()
@router.get('/admin/facilities',response_model=list[PhotoFacilityOut])
async def admin_facilities(ctx=Depends(context)):
    r,u=ctx;role(u,'admin');return [facility_out(r,f) for f in r['facilities'].values()]
@router.post('/admin/facilities/{ident}/{action}',response_model=OkOut)
async def review_facility(ident:str,action:Literal['approve','reject','suspend'],b:DecisionIn,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');f=get(r,'facilities',ident);f['status']={'approve':'approved','reject':'rejected','suspend':'suspended'}[action];f['review_note']=b.note;notify(r,f['manager_id'],f'Facility {f["status"]}','/app/storage/facilities');return OkOut()
@router.get('/admin/crop-reference',response_model=list[CropReferenceOut])
async def refs(ctx=Depends(context)):
    role(ctx[1],'admin');return list(ctx[0]['references'].values())
@router.post('/admin/crop-reference',response_model=CropReferenceOut)
async def new_reference(b:ReferenceIn,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');validate_refs(b.model_dump());return add(r,'references',{**b.model_dump(),'crop_duration_days_min':None,'crop_duration_days_max':None,'status':'draft','version':1,'verified_at':None})
@router.post('/admin/crop-reference/{ident}/verify',response_model=CropReferenceOut)
async def verify_reference(ident:str,ctx=Depends(context)):
    r,u=ctx;role(u,'admin');item=get(r,'references',ident)
    for x in r['references'].values():
        if x['crop_id']==item['crop_id'] and x['status']=='verified':x['status']='retired'
    item.update(status='verified',verified_at=now());return item

def buyer_out(r,b,u):
    vs=[v for v in r['reviews'].values() if v['subject_id']==b['id']]
    return {**b,'average_rating':round(sum(v['rating'] for v in vs)/len(vs),2) if vs else None,'review_count':len(vs),'reviews':vs,'connection':next((c for c in r['connections'].values() if c['buyer_id']==b['id'] and c['requester_id']==u['id']),None)}
@router.get('/buyers',response_model=list[BuyerOut])
async def buyers(ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','storage_manager','admin');return [buyer_out(r,b,u) for b in r['buyers'].values()]
@router.post('/buyers',response_model=BuyerOut)
async def publish_business(b:BusinessIn,ctx=Depends(context)):
    r,u=ctx;role(u,'trader');data=b.model_dump();validate_refs(data);existing=next((x for x in r['buyers'].values() if x['owner_id']==u['id']),None)
    if existing:ensure_space(r,data);existing.update(data);item=existing
    else:item=add(r,'buyers',{**data,'owner_id':u['id'],'verification':'Owner-entered · not independently verified'})
    return buyer_out(r,item,u)
@router.post('/connections',response_model=ConnectionOut)
async def connect(b:ConnectionIn,ctx=Depends(context)):
    r,u=ctx;role(u,'farmer','trader','storage_manager');buyer=get(r,'buyers',b.buyer_id)
    if buyer['owner_id']==u['id']:raise HTTPException(422,'You cannot request a connection to yourself')
    if any(c['buyer_id']==b.buyer_id and c['requester_id']==u['id'] for c in r['connections'].values()):raise HTTPException(409,'A request already exists for this business')
    c=add(r,'connections',{'buyer_id':b.buyer_id,'buyer_name':buyer['name'],'requester_id':u['id'],'requester_name':u['full_name'],'recipient_id':buyer['owner_id'],'message':b.message,'status':'requested'});notify(r,buyer['owner_id'],'New business connection request','/app/buyers');return c
@router.get('/connections',response_model=list[ConnectionOut])
async def connections(ctx=Depends(context)):
    r,u=ctx;return [c for c in r['connections'].values() if u['id'] in [c['requester_id'],c['recipient_id']]]
@router.post('/connections/{ident}/{action}',response_model=ConnectionOut)
async def connection_action(ident:str,action:Literal['accept','complete','reject'],ctx=Depends(context)):
    r,u=ctx;c=get(r,'connections',ident);own(c,u,'recipient_id');old,new={'accept':('requested','accepted'),'complete':('accepted','completed'),'reject':('requested','rejected')}[action]
    if c['status']!=old:raise HTTPException(409,'Invalid connection transition')
    c['status']=new;notify(r,c['requester_id'],f'Business connection {new}','/app/buyers');return c
def thread_access(r,u,kind,ident):
    if kind=='offer':return private_offer(r,u,ident)
    if kind=='connection':item=get(r,'connections',ident);participants=[item['requester_id'],item['recipient_id']]
    else:item=get(r,'bookings',ident);participants=[item['requester_id'],r['facilities'][item['facility_id']]['manager_id']]
    if u['id'] not in participants:raise HTTPException(404,'Conversation not found')
    return item
@router.get('/conversations/{kind}/{ident}',response_model=list[MessageOut])
async def thread(kind:Literal['offer','connection','booking'],ident:str,ctx=Depends(context)):
    r,u=ctx;thread_access(r,u,kind,ident);return [x for x in r['threads'].values() if x['thread']==f'{kind}:{ident}']
@router.post('/conversations/{kind}/{ident}',response_model=MessageOut)
async def send_message(kind:Literal['offer','connection','booking'],ident:str,b:MessageIn,ctx=Depends(context)):
    r,u=ctx;item=thread_access(r,u,kind,ident)
    if not b.content.strip():raise HTTPException(422,'Message cannot be blank')
    msg=add(r,'threads',{'thread':f'{kind}:{ident}','sender_id':u['id'],'sender_name':u['full_name'],'content':b.content.strip()})
    participants=([item['farmer_id'],item['trader_id']] if kind=='offer' else [item['requester_id'],item['recipient_id']] if kind=='connection' else [item['requester_id'],r['facilities'][item['facility_id']]['manager_id']])
    for who in participants:
        if who!=u['id']:notify(r,who,'New message from '+u['full_name'],'/app/buyers' if kind=='connection' else f'/app/offers/{ident}' if kind=='offer' else '/app/storage/bookings' if r['users'][who]['role']=='storage_manager' else '/app/storage')
    return msg
@router.post('/reviews',response_model=ReviewOut)
async def review(b:ReviewIn,ctx=Depends(context)):
    r,u=ctx;t=r['connections'].get(b.transaction_id) or r['deals'].get(b.transaction_id) or r['bookings'].get(b.transaction_id)
    if not t or t['status']!='completed':raise HTTPException(409,'Complete the interaction before reviewing it')
    if 'buyer_id' in t:own(t,u,'requester_id');subject=t['buyer_id']
    elif 'farmer_id' in t:
        if u['id'] not in [t['farmer_id'],t['trader_id']]:raise HTTPException(404,'Interaction not found')
        subject=t['trader_id'] if u['id']==t['farmer_id'] else t['farmer_id']
    else:
        manager=r['facilities'][t['facility_id']]['manager_id']
        if u['id'] not in [t['requester_id'],manager]:raise HTTPException(404,'Interaction not found')
        subject=manager if u['id']==t['requester_id'] else t['requester_id']
    if subject==u['id']:raise HTTPException(422,'Self reviews are not allowed')
    if any(v['transaction_id']==b.transaction_id and v['author_id']==u['id'] for v in r['reviews'].values()):raise HTTPException(409,'You already reviewed this interaction')
    return add(r,'reviews',{**b.model_dump(),'author_id':u['id'],'author_name':u['full_name'],'subject_id':subject})
@router.get('/reviews/{subject_id}',response_model=list[ReviewOut])
async def reviews(subject_id:str,ctx=Depends(context)):return [v for v in ctx[0]['reviews'].values() if v['subject_id']==subject_id]