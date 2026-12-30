import json,datetime as D
S=json.load(open('samples.json')); A='Adam, Savills Dubai'; EX='Example Q&A. General information, not legal advice.'
def mp(m,frm,title,sub,off): return dict(layout='map',map=m,**{'from':frm},title=title,sub=sub,off=off,foot=A,src='Straight-line distances, not driving. Imagery: Esri, Maxar')
maps=[mp('m1','Burj Khalifa','How close is<br>everything?','In a straight line from the Burj Khalifa',{'Burj Al Arab':[-60,40],'Atlantis, The Palm':[-95,-180],'Dubai Airport T3':[-215,-150]}),
 mp('m3','Al Marjan Island','How far is<br>Al Marjan?','In a straight line, from Ras Al Khaimah',{'RAK Airport':[-130,40],'Dubai Airport T3':[-60,-180]}),
 mp('m2','Dubai Marina','What’s near<br>the Marina?','In a straight line from Dubai Marina',{'Burj Al Arab':[-330,-90],'Burj Khalifa':[40,-60],'Expo City':[40,-60]}),
 mp('m4','Atlantis, The Palm','How far out<br>is the Palm?','In a straight line from Atlantis',{'Burj Al Arab':[45,-20],'Burj Khalifa':[-120,45],'Museum of the Future':[-280,-170]})]
def tk(h,a,b,st,src,c): return dict(layout='ticket',head=h,a=a,b=b,steps=st,src=src,bgc=c)
tix=[dict(S[1],bgc='#0e3b43'),
 tk('OFF-PLAN RESALE, DUBAI',['HOLD','You own the contract'],['SOLD','Buyer takes over'],[['Check your contract','Look for the resale clause and any fees'],['Reach the paid share','Developers set their own minimum'],['Agree a price','Get the terms in writing with the buyer'],['Ask for the NOC','The developer confirms it has no objection'],['Transfer','The new buyer is registered with the DLD']],'Typical route. Thresholds, fees and order vary by developer. Check your own contract.','#7a1f2b'),
 tk('PAPERWORK, DUBAI',['JARGON','What agents say'],['PLAIN','What it means'],[['SPA','The sales contract between you and the developer'],['Oqood','The interim register for off-plan homes'],['NOC','The developer’s letter of no objection'],['Escrow','A project account that holds buyers’ payments'],['Title deed','Your proof of ownership after handover']],'Sources: Dubai Land Department, Property Finder.','#1d2b57'),
 tk('HANDOVER DAY, DUBAI',['KEYS','Before you sign'],['HOME','Before you move in'],[['Read the notice','Check dates, final payments and what to bring'],['Test everything','Air conditioning, water and electrics'],['Take photos','Record any defect, room by room'],['Report it','Send your list through the snagging process'],['Then sign','Read the acceptance papers first']],'Source: Bayut handover guide, updated Oct 2026.','#3b2f1e')]
def ph(b,pos,n,f,s): return dict(layout='photo',bg=b+'.jpg',pos=pos,note=n,fact=f,src=s)
pho=[ph('IMG_4878','50% 35%','Still the best sail<br>in the city.','Burj Al Arab opened in December 1999. It stands 321 metres tall on its own man-made island.','Source: Gulf News. My own photo.'),
 ph('IMG_8107','50% 55%','Still makes me<br>look up.','Burj Khalifa opened in January 2010. It’s 828 metres tall, with 163 floors above ground.','Source: Gulf News. My own photo.'),
 ph('IMG_6826','50% 45%','The Marina looks<br>best from the water.','Dubai has more than 70 designated freehold zones where expats can buy a home.','Source: The National, Aug 2025. My own photo.'),
 ph('IMG_0252','50% 45%','End of the Palm.','Atlantis sits on the outer crescent of Palm Jumeirah, about 18 km from the Burj Khalifa in a straight line.','Measured on a map. My own photo.')]
def ch(m,c,acc,src=EX): return dict(layout='chat',title='Quick<br>question.',msgs=m,foot=A,src=src,bgc=c,acc=acc)
cha=[ch(S[3]['msgs'],'#e9edf5','#1f4fff'),
 ch([['q','Do I pay the developer directly when I buy off-plan?'],['a','No.'],['a','Your payments should go into the project’s escrow account. That’s Dubai law, not a favour.'],['q','How do I check it?'],['a','Ask for the escrow details in the contract, then confirm the project with the Land Department.']],'#f3e9df','#0b6b4f','Dubai Law No. 8 of 2007. General information, not legal advice.'),
 ch([['q','What’s the biggest fee people forget?'],['a','The Land Department fee.'],['a','It’s 4% of the price, and it’s usually due when you sign the contract.'],['q','So on AED 2 million?'],['a','AED 80,000. Budget for it on top of your first payment.']],'#e6f0ea','#c2410c','Source: Gulf News. Some developers cover it, so ask.'),
 ch([['q','Can I buy in Ras Al Khaimah if I’m not a UAE national?'],['a','Yes, in designated areas.'],['a','Al Marjan Island and Mina Al Arab are two of them.'],['q','Is it freehold?'],['a','In those areas it usually is. Confirm it for the exact unit before you pay anything.']],'#ece8f6','#5b21b6','Example Q&A. Source: Bhomes, Mar 2026.')]
def vs(a,b,ia,pa,ib,pb,rows,src,c): return dict(layout='versus',a=a,b=b,ia=ia+'.jpg',pa=pa,ib=ib+'.jpg',pb=pb,rows=rows,src=src,bgc=c)
ver=[dict(S[4],bgc='#FFE000'),
 vs('SHORT LET','LONG LET','IMG_0240','50% 40%','IMG_7892','50% 70%',[['Gross income','Often quoted 20% to 30% higher','Lower, but steadier'],['Management fee','Usually 15% to 25%','Usually lower'],['Paperwork','Holiday home permit','Ejari tenancy contract'],['Empty periods','More likely in summer','Less likely mid-contract']],'Dubai. Typical figures, they vary by property. Sources: Westgate Dubai, Engel & Völkers, dubizzle.','#ffb38a'),
 vs('GROSS','NET','IMG_8584','50% 50%','IMG_3871','50% 60%',[['What it counts','Rent only','Rent after costs'],['On AED 70,000 rent','70,000','50,000 after 20,000 of costs'],['On a AED 1m home','7% yield','5% yield'],['Which to compare','Good for a quick look','Better for a decision']],'Worked example, not a real property. Costs include service charges, management and repairs.','#9fd8d2'),
 vs('FREEHOLD','LEASEHOLD','IMG_8767','50% 40%','IMG_3886','50% 60%',[['What you own','The home and its share of land','The right to use the home'],['How long for','No expiry','A fixed term'],['What to check','That the area is designated','How many years are left']],'Dubai. Source: The National, Aug 2025. General information. Photos illustrative.','#c9c2f2')]
it=[];d=D.date(2026,12,31)
for r in range(4):
    for L in ([maps,cha,pho,ver,tix] if r%2==0 else [ver,maps,tix,pho,cha]):
        x=dict(L[r]); x['date']=d.isoformat(); x['out']=f'out20/{d.isoformat()}.jpg'; it.append(x); d+=D.timedelta(1)
for a,b in zip(it,it[1:]): assert a['layout']!=b['layout']
json.dump(it,open('items20.json','w'),ensure_ascii=False); 
import re; assert not re.search('[—–]',json.dumps(it,ensure_ascii=False))
