"""Replace only the deployment diagram; preserve class and sequence models."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root=Path('submission'); path=root/'WEB_ALL_IN_ONE_fixed.mdj'
project=json.loads(path.read_text(encoding='utf-8'))
def walk(x):
    if isinstance(x,dict):
        yield x
        for v in x.values():yield from walk(v)
    elif isinstance(x,list):
        for v in x:yield from walk(v)
nodes=list(walk(project)); diagram=next(x for x in nodes if x.get('_type')=='UMLDeploymentDiagram')
parent=next(x for x in nodes if x.get('_id')==diagram['_parent']['$ref'])
old={v['model']['$ref'] for v in diagram['ownedViews'] if 'model' in v}
parent['ownedElements']=[x for x in parent['ownedElements'] if x.get('_id') not in old]
diagram['ownedViews']=[]; serial=0
def ref(x):return {'$ref':x['_id']}
def obj(t,p,**kw):
    global serial
    serial+=1
    return dict(_type=t,_id=f'BATDEP20261203{serial:05d}',_parent=ref(p),**kw)
im=Image.new('RGB',(1800,1200),'white'); draw=ImageDraw.Draw(im)
def font(n,b=False):return ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if b else '')+'.ttf',n)
def box(name,lines,xy,device=False,owner=None):
    x,y,w,h=xy; typ='UMLNode' if device else 'UMLComponent'
    element=obj(typ,owner[0] if owner else parent,name=name)
    (owner[0].setdefault('ownedElements',[]) if owner else parent['ownedElements']).append(element)
    view=obj(typ+'View',diagram,model=ref(element),left=x,top=y,width=w,height=h,font='Arial;16;0',subViews=[])
    compartment=obj('UMLNameCompartmentView',view,model=ref(element),left=x,top=y,width=w,height=40,subViews=[])
    for key,text in [('nameLabel',name),('stereotypeLabel',''),('namespaceLabel',''),('propertyLabel','')]:
        label=obj('LabelView',compartment,text=text,left=x+8,top=y+8,width=w-16,height=30,font='Arial;16;0',visible=key=='nameLabel',horizontalAlignment=2)
        compartment['subViews'].append(label);compartment[key]=ref(label)
    view['subViews'].append(compartment);view['nameCompartment']=ref(compartment)
    if owner:
        view['containerView']=ref(owner[1]);owner[1].setdefault('containedViews',[]).append(ref(view))
    diagram['ownedViews'].append(view)
    draw.rectangle((x,y,x+w,y+h),outline='black',width=3,fill='#f4f4f4' if device else 'white')
    draw.text((x+14,y+12),name,font=font(27,True),fill='black')
    for i,line in enumerate(lines):draw.text((x+14,y+52+i*33),line,font=font(24),fill='black')
    return element,view
def arrow(a,b,label,points):
    e=obj('UMLDependency',parent,name=label,source=ref(a[0]),target=ref(b[0]));parent['ownedElements'].append(e)
    diagram['ownedViews'].append(obj('UMLDependencyView',diagram,model=ref(e),tail=ref(a[1]),head=ref(b[1]),points=';'.join(f'{x}:{y}' for x,y in points)))
    draw.line(points,fill='black',width=3)
    (x,y),(xx,yy)=points[-2:];theta=math.atan2(yy-y,xx-x)
    for d in (-.4,.4):draw.line((xx,yy,xx-16*math.cos(theta+d),yy-16*math.sin(theta+d)),fill='black',width=3)
    position={'HTTP /api':(65,385),'POST task / PUT callback':(565,400),'HTTP TCP 5400':(315,680),'SQL / Redis / S3':(1160,760),'HTTPS TCP 5401':(270,895)}[label]
    draw.text(position,label,font=font(22),fill='black')
draw.text((35,20),'Развёртывание battery_type и сетевые соединения',font=font(34,True),fill='black')
windows=box('Устройство 1 — Windows 10/11',['SERVER_LAN_IPv4 — адрес компьютера'],(30,90,1030,760),True)
vite=box('Vite HTTPS reverse proxy',['TCP 5401; /api → NestJS', '/battery_type_media → MinIO'],(65,195,465,170),owner=windows)
api=box('Node.js / NestJS API',['TCP 5400; HTTP REST', 'Сессии, каталог, права, callback'],(560,195,460,170),owner=windows)
native=box('Tauri / WebView2 / CLIP',['Гостевой клиент; LAN HTTP :5400', 'Порт клиента назначает Windows'],(65,460,465,170),owner=windows)
asyncio=box('Python asyncio',['TCP 5402; POST задачи', 'PUT результата через 7 секунд'],(560,460,460,170),owner=windows)
vm=box('Linux VM — WSL2 / Docker',['На том же физическом компьютере', 'VM_IPv4 — адрес виртуальной машины'],(1120,90,650,760),True)
relay=box('TCP-прокси проверки Tauri',['VM :5400 → Windows API :5400', 'Только маршрут сетевой проверки'],(1150,240,590,160),owner=vm)
storage=box('Контейнеры хранения',['PostgreSQL 5432 → host 55432', 'Redis 6379 → host 56379', 'MinIO 9000 → host 59000'],(1150,505,590,200),owner=vm)
mobile=box('Устройство 2 — мобильный клиент',['Браузер / PWA → HTTPS :5401', 'CLIENT_LAN_IPv4; проверка на телефоне ещё не выполнена'],(30,940,1030,160),True)
external=box('Внешние HTTPS-сервисы',['GitHub Pages — гостевая mock-сборка', 'Hugging Face — веса CLIP; TCP 443'],(1120,940,650,160),True)
arrow(vite,api,'HTTP /api',[(530,290),(560,290)])
arrow(api,asyncio,'POST task / PUT callback',[(800,365),(800,460)])
arrow(native,relay,'HTTP TCP 5400',[(300,630),(300,775),(1090,775),(1090,420),(1440,420),(1440,400)])
arrow(api,storage,'SQL / Redis / S3',[(1020,340),(1080,340),(1080,735),(1450,735),(1450,705)])
arrow(mobile,vite,'HTTPS TCP 5401',[(250,940),(250,890),(15,890),(15,280),(65,280)])
draw.text((35,1140),'CLIP исполняется на клиенте. Asyncio работает с данными только через HTTP API.',font=font(25),fill='black')
im.save(root/'diagrams/deployment.png')
ids=[x['_id'] for x in walk(project) if '_id' in x]
assert len(ids)==len(set(ids))
assert not {x['$ref'] for x in walk(project) if '$ref' in x}-set(ids)
path.write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding='utf-8')
print('Deployment updated; all model IDs and references valid')
