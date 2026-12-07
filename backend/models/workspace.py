"""Application contracts extending the original marketplace schema."""
import base64
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from models.schemas import ListingIn, ListingOut, FacilityIn, FacilityOut, AssistantIn, BookingOut, RequirementIn, RequirementOut, CropReferenceOut

class RuntimeOut(BaseModel):
    mode:str
    persistent_accounts:bool
    groq_configured:bool
    today:str
    poll_seconds:int
    notice:str

class Photos(BaseModel):
    photos:list[str]=Field(default_factory=list,max_length=3)
    @field_validator('photos')
    @classmethod
    def safe_images(cls,values):
        for value in values:
            prefix,sep,encoded=value.partition(',')
            if not sep or prefix not in ('data:image/jpeg;base64','data:image/png;base64','data:image/webp;base64') or len(encoded)>700_000:raise ValueError('Use JPEG, PNG or WebP photos smaller than 500 KB each')
            try:raw=base64.b64decode(encoded,validate=True)
            except Exception:raise ValueError('Invalid photo')
            if not (raw.startswith(b'\xff\xd8\xff') or raw.startswith(b'\x89PNG\r\n\x1a\n') or (raw.startswith(b'RIFF') and raw[8:12]==b'WEBP')):raise ValueError('Invalid image content')
        return values
class PhotoListingIn(ListingIn,Photos):pass
class PhotoListingOut(ListingOut,Photos):pass
class PhotoFacilityIn(FacilityIn,Photos):
    supported_crop_ids:list[int]=Field(default_factory=list,max_length=30)
class PhotoFacilityOut(FacilityOut,Photos):
    supported_crop_ids:list[int]=Field(default_factory=list)
class PriceRangeIn(RequirementIn):
    price_min_per_qtl:float|None=Field(default=None,ge=0)
    price_max_per_qtl:float|None=Field(default=None,ge=0)
    @model_validator(mode='after')
    def price_order(self):
        if self.price_min_per_qtl is not None and self.price_max_per_qtl is not None and self.price_min_per_qtl>self.price_max_per_qtl:raise ValueError('Minimum price cannot exceed maximum')
        return self
class PriceRangeOut(RequirementOut):
    price_min_per_qtl:float|None=None
    price_max_per_qtl:float|None=None
class DealStatusIn(BaseModel):status:Literal['in_fulfilment','completed']
class ConnectionIn(BaseModel):
    buyer_id:str
    message:str=Field(default='',max_length=500)
class ConnectionOut(BaseModel):
    id:str
    buyer_id:str
    buyer_name:str
    requester_id:str
    requester_name:str
    recipient_id:str
    message:str
    status:str
    created_at:str
class ReviewIn(BaseModel):
    transaction_id:str
    rating:int=Field(ge=1,le=5)
    comment:str=Field(default='',max_length=500)
class ReviewOut(BaseModel):
    id:str
    transaction_id:str
    author_id:str
    author_name:str
    subject_id:str
    rating:int
    comment:str
    created_at:str
class BusinessIn(Photos):
    name:str=Field(min_length=3,max_length=160)
    category:Literal['Restaurant','Institutional buyer','Retail buyer','Wholesaler']
    location:str=Field(min_length=2,max_length=200)
    description:str=Field(default='',max_length=1500)
    crop_ids:list[int]=Field(default_factory=list,max_length=30)
class BuyerOut(BusinessIn):
    id:str
    owner_id:str
    verification:str
    average_rating:float|None
    review_count:int
    connection:ConnectionOut|None
    reviews:list[ReviewOut]
class BookingChangeIn(BaseModel):
    start_date:date
    end_date:date
    qty_kg:float=Field(gt=0)
    note:str=Field(min_length=3,max_length=1000)
    @model_validator(mode='after')
    def dates(self):
        if self.start_date>=self.end_date:raise ValueError('End date must be after start date')
        return self
class BookingDetailsOut(BookingOut):
    suggested_change:BookingChangeIn|None=None
class MessageIn(BaseModel):content:str=Field(min_length=1,max_length=2000)
class MessageOut(BaseModel):
    id:str
    sender_id:str
    sender_name:str
    content:str
    created_at:str
class ChatIn(AssistantIn):language:Literal['en','mr','hi']='en'
class TranscriptOut(BaseModel):
    text:str
    language:str
class ReferenceIn(BaseModel):
    crop_id:int
    source_name:str=Field(min_length=3,max_length=200)
    source_url:str=Field(pattern=r'^https://',max_length=500)
    source_citation:str=Field(min_length=10,max_length=2000)
    maturity_indicators_en:str=Field(min_length=10,max_length=2000)
    maturity_indicators_mr:str|None=Field(default=None,max_length=2000)
    storage_temp_c_min:float|None=None
    storage_temp_c_max:float|None=None
    storage_rh_min:int|None=Field(default=None,ge=0,le=100)
    storage_rh_max:int|None=Field(default=None,ge=0,le=100)
    storage_life_days_min:int|None=Field(default=None,ge=0)
    storage_life_days_max:int|None=Field(default=None,ge=0)
    @model_validator(mode='after')
    def ranges(self):
        for prefix in ['storage_temp_c','storage_rh','storage_life_days']:
            lo,hi=getattr(self,prefix+'_min'),getattr(self,prefix+'_max')
            if lo is not None and hi is not None and lo>hi:raise ValueError('Reference minimum exceeds maximum')
        return self