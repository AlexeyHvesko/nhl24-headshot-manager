"""Kuznechiki texture editor: GUID-resolved color maps and reversible pointer edits."""
import json,mmap,re,struct,threading,uuid,subprocess
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import Image
from headshot_manager import ROOT_DIR,oodle_decompress
from logos_manager import _find_hdr132_offsets
import frostbite_tex as ft
ROOT=Path(ROOT_DIR)
BACK=ROOT/'user/mods_backup/kuznechiki_uniform_editor'
SOURCES=[('superbundlelayout/nhl_installpackage_05/cas_05.cas','contentsb.toc','superbundlelayout/nhl_installpackage_05/cas_02.cas'),('superbundlelayout/nhl_installpackage_02/cas_03.cas','contentlaunchsb.toc','superbundlelayout/nhl_installpackage_02/cas_03.cas')]
def catalog():
    found={}
    pattern=re.compile(rb'content/character/skater/league/nhl/arizona/[^\x00]{1,140}/(?:jersey|pant|sock)_[^\x00]{1,120}_color\x00')
    for cas,toc,update in SOURCES:
        p=ROOT/'game/Data/Gen4b'/cas
        with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
            for match in pattern.finditer(data):
                asset=match.group()[:-1].decode();bits=asset.split('/');part=bits[-1].split('_')[0];key='/'.join(bits[6:-1])
                found.setdefault(key,{})[part]=(asset,cas,toc,update)
    return found

def resolve(spec):
    asset,cas,toc,update=spec
    # Cache must not outlive edits to TOC/CAS.
    for value in vars(ft).values():
        if isinstance(value,dict) and value is not ft.FMT_INFO and any(isinstance(k,str) and ('.toc' in k or '.cas' in k) for k in value):value.clear()
    try:
        slots=ft.resolve_asset_textures(asset,cas,toc,update,toc,root_dir=str(ROOT))
    except (RuntimeError, ValueError):
        slots=[]
    up=ROOT/'game-UPDATE/Patch/Gen4b'/update
    source=ROOT/'game/Data/Gen4b'/cas
    if up.exists():
        with up.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
            if asset.encode()+b'\0' in d:source=up
    with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        pos=d.find(asset.encode()+b'\0');headers=[];header_locations={}
        while pos>=0:
            hs=_find_hdr132_offsets(d,pos,16384)
            if hs:
                group=hs
                for h in group:
                    unc,_,codec,c16=struct.unpack_from('>IBBH',d,h);n=((codec&15)<<16)|c16
                    r=oodle_decompress(d[h+8:h+8+n],unc);headers.append(r);header_locations[r]=(h,n+8)
                break
            pos=d.find(asset.encode()+b'\0',pos+1)
    colors=[r for r in headers if r[12] in (0x37,0x3d,0x43)]
    part=asset.rsplit('/',1)[1].split('_')[0].encode()
    named=[r for r in colors if part in r[116:]]
    if named:colors=named
    if len(colors)>1:
        area=max(struct.unpack_from('<H',r,22)[0]*struct.unpack_from('<H',r,24)[0] for r in colors)
        colors=[r for r in colors if struct.unpack_from('<H',r,22)[0]*struct.unpack_from('<H',r,24)[0]==area]
        if len(colors)>1 and all(r[32:48]==colors[0][32:48] for r in colors):colors=colors[:1]
    if len(colors)!=1:raise RuntimeError('Неоднозначная цветовая карта: '+asset)
    r=colors[0];guid=r[32:48][::-1];targets=[];slot=None;blocks_cache=None
    for candidate in (ROOT/'game/Data/Gen4b'/toc,ROOT/'game-UPDATE/Patch/Gen4b'/toc):
        if not candidate.exists():continue
        t=candidate.read_bytes();h=struct.unpack_from('>16I',t,556);gp=t.find(guid,556+h[4],556+h[4]+h[5]*20)
        dp=None
        if gp>=0:
            index=struct.unpack_from('>I',t,gp+16)[0]&0xffffff;dp=556+h[6]+index*4
            is_upd,cid,off,size=struct.unpack_from('>HHII',t,dp)
        elif slot is not None:
            pair=struct.pack('>II',slot['orig_full_off'],slot['orig_full_sz'])
            fp=t.find(pair,556+h[6],556+h[8])
            if fp>=4:
                dp=fp-4;is_upd,cid,off,size=struct.unpack_from('>HHII',t,dp)
            else:
                off,size=slot['orig_full_off'],slot['orig_full_sz']
        else:
            continue
        if slot is None:
            base=ROOT/('game-UPDATE/Patch/Gen4b' if is_upd else 'game/Data/Gen4b')
            pixel=base/f'superbundlelayout/nhl_installpackage_{cid>>8:02d}/cas_{cid&255:02d}.cas'
            if not pixel.exists():
                alt_base=ROOT/('game/Data/Gen4b' if is_upd else 'game-UPDATE/Patch/Gen4b')
                pixel=alt_base/f'superbundlelayout/nhl_installpackage_{cid>>8:02d}/cas_{cid&255:02d}.cas'
            if not pixel.exists():continue
            with pixel.open('rb') as pf:pf.seek(off);packed=pf.read(size)
            raw,blocks_cache=ft.unpack_kraken_chunk(packed,0,len(packed))
            w,hh=struct.unpack_from('<HH',r,22)
            if len(raw)<w*hh*ft.FMT_INFO[r[12]][0]//16:continue
            slot={'cas_path':str(pixel),'orig_full_off':off,'orig_full_sz':size,'unc_sum':len(raw)}
            cur_blocks=blocks_cache
        elif (off,size)!=(slot['orig_full_off'],slot['orig_full_sz']):
            with Path(slot['cas_path']).open('rb') as pf:pf.seek(off);packed=pf.read(size)
            _,cur_blocks=ft.unpack_kraken_chunk(packed,0,len(packed))
        else:
            cur_blocks=blocks_cache
        stream_start=556+h[8];found=[];relative=0
        for bi,block in enumerate(cur_blocks):
            pair=struct.pack('>II',off+relative,size-relative)
            pos_s=t.find(pair,stream_start)
            while pos_s>=0:
                found.append((pos_s,bi))
                pos_s=t.find(pair,pos_s+8)
            relative+=block[1]
        if dp is None and not found:continue
        if found:
            for bp,bi in found:
                targets.append((candidate,dp,bp,bi))
        else:
            targets.append((candidate,dp,None,None))
    if slot is None or not targets:raise RuntimeError('Не найдена активная привязка '+asset)
    slot['fmt']=r[12];slot['w'],slot['h']=struct.unpack_from('<HH',r,22)
    return slot,targets

def ensure_game_closed():
    listing=subprocess.check_output(['powershell','-NoProfile','-Command','Get-Process | Select-Object -ExpandProperty ProcessName'],creationflags=0x08000000).decode('utf-8','replace')
    names=[n.strip().lower() for n in listing.splitlines()]
    if any(n.startswith(('nhl24','shadps4')) for n in names):
        raise RuntimeError('Закройте NHL 24 / shadPS4 перед изменением текстур.')

def install(spec,png):
    ensure_game_closed()
    slot,targets=resolve(spec)
    with Image.open(png) as im:im.load();img=im.convert('RGBA')
    raw=ft.open_and_unpack(slot)
    encoded=ft.build_swizzled_mipchain(img,slot['w'],slot['h'],slot['fmt'],len(raw))
    packed,sizes=ft.compress_kraken_blocks(encoded)
    backup=BACK/(datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);backup.mkdir(parents=True)
    (backup/'source.json').write_text(json.dumps({'asset':spec[0],'png':str(Path(png).resolve()),'size':[slot['w'],slot['h']]},ensure_ascii=False,indent=2),encoding='utf-8')
    cas=Path(slot['cas_path'])
    with cas.open('ab') as f:off=f.tell();assert off+len(packed)<0xffffffff;f.write(packed)
    with cas.open('rb') as f:f.seek(off);check=f.read(len(packed))
    assert ft.unpack_kraken_chunk(check,0,len(check))[0]==encoded
    changes=[];seen_edits=set()
    for toc,dp,bp,tailidx in targets:
        t=toc.read_bytes();u=bytearray(t);edits=[]
        if dp is not None:edits.append((dp+4,struct.pack('>II',off,len(packed))))
        if bp is not None:
            tail=sum(sizes[:tailidx]) if tailidx else 0;edits.append((bp,struct.pack('>II',off+tail,len(packed)-tail)))
        applied=False
        for pos,new in edits:
            key=(str(toc),pos)
            if key in seen_edits:continue
            seen_edits.add(key);applied=True
            changes.append({'file':str(toc),'pos':pos,'old':t[pos:pos+len(new)].hex(),'new':new.hex()});u[pos:pos+len(new)]=new
        if not applied:continue
        (backup/(str(len(changes))+'.toc')).write_bytes(t)
        # Journal is durable before modifying pointers.
        (backup/'changes.json').write_text(json.dumps(changes,indent=2))
        toc.write_bytes(u);assert toc.read_bytes()==u
    return backup

def undo(folder):
    ensure_game_closed()
    changes=json.loads((folder/'changes.json').read_text());buffers={}
    for c in changes:
        p=Path(c['file']);b=buffers.setdefault(p,bytearray(p.read_bytes()));pos=c['pos'];new=bytes.fromhex(c['new'])
        if b[pos:pos+len(new)]!=new:raise RuntimeError('После этой установки ресурс менялся. Автоматический откат остановлен.')
        b[pos:pos+len(new)]=bytes.fromhex(c['old'])
    for p,b in buffers.items():p.write_bytes(b)
    (folder/'restored').touch()

class KuznechikiTab(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent,padding=18);self.forms=catalog();self.jobs=[];self.busy=False
        ttk.Label(self,text='Кузнечики — текстуры всех комплектов',font=('Segoe UI',15,'bold')).pack(anchor='w')
        ttk.Label(self,text='Выберите форму и PNG для нужных элементов. Пустое поле оставляет элемент прежним.').pack(anchor='w',pady=8)
        self.names={self.label(k):k for k in sorted(self.forms, key=lambda x:(x not in ('rbk/home','rbk/away'),x!='rbk/home',x))};self.choice=tk.StringVar()
        self.combo=ttk.Combobox(self,textvariable=self.choice,values=list(self.names),state='readonly',width=65);self.combo.pack(anchor='w',pady=8);self.combo.bind('<<ComboboxSelected>>',self.selected)
        self.paths={};self.buttons={}
        for part,label in [('jersey','Свитер'),('pant','Шорты'),('sock','Гамаши')]:
            row=ttk.Frame(self);row.pack(fill='x',pady=8);ttk.Label(row,text=label,width=12).pack(side='left')
            v=tk.StringVar();self.paths[part]=v;ttk.Entry(row,textvariable=v).pack(side='left',fill='x',expand=True)
            b=ttk.Button(row,text='Выбрать PNG',command=lambda p=part:self.pick(p));b.pack(side='left',padx=8);self.buttons[part]=b
        bar=ttk.Frame(self);bar.pack(anchor='w',pady=15)
        self.apply=ttk.Button(bar,text='Установить выбранные текстуры',command=self.run);self.apply.pack(side='left')
        self.restore=ttk.Button(bar,text='Откатить последний элемент',command=self.rollback);self.restore.pack(side='left',padx=12)
        self.status=tk.StringVar(value='Перед установкой закройте игру. Каждая замена сохраняет отдельную точку отката.')
        ttk.Label(self,textvariable=self.status,wraplength=850).pack(anchor='w')
        if self.names:self.combo.current(0);self.selected()
    def label(self,k):
        return {'rbk/home':'ХОЗЯЕВА — основной комплект','rbk/away':'ГОСТИ — основной комплект','nineties/home':'Домашняя 2006–07','nineties/away':'Гостевая 2006–07'}.get(k, {'rbk':'Reebok','nineties':'Историческая','adidas':'Adidas'}.get(k.split('/')[0],k.split('/')[0])+' — '+{'home':'домашняя','away':'гостевая','two':'комплект 2','three':'комплект 3','four':'комплект 4','five':'комплект 5','twentytwo':'2022','twentythree':'2023'}.get(k.split('/')[-1],k.split('/')[-1]))
    def selected(self,*args):
        parts=self.forms[self.names[self.choice.get()]]
        for p,v in self.paths.items():v.set('');self.buttons[p].configure(state='normal' if p in parts else 'disabled')
    def pick(self,p):
        name=filedialog.askopenfilename(filetypes=[('PNG','*.png')]);
        if name:self.paths[p].set(name)
    def run(self):
        if self.busy:return
        specs=self.forms[self.names[self.choice.get()]];work=[(specs[p],v.get()) for p,v in self.paths.items() if v.get() and p in specs]
        if not work:return
        self.busy=True;self.apply.configure(state='disabled');self.combo.configure(state='disabled');self.restore.configure(state='disabled');self.status.set('Установка и проверка текстур…')
        def worker():
            error=None
            try:
                for spec,path in work:
                    self.after(0,lambda name=Path(path).name:self.status.set('Устанавливаю: '+name))
                    self.jobs.append(install(spec,path))
            except Exception as e:error=str(e)
            self.after(0,lambda:self.done(error))
        threading.Thread(target=worker,daemon=True).start()
    def done(self,error):
        self.busy=False;self.apply.configure(state='normal');self.combo.configure(state='readonly');self.restore.configure(state='normal')
        self.status.set('Ошибка: '+error+' Успешные замены доступны для отката.' if error else 'Готово. Записанные текстуры проверены. Перезапустите игру.')
    def rollback(self):
        folders=sorted([p for p in BACK.glob('*') if (p/'changes.json').exists() and not (p/'restored').exists()],reverse=True) if BACK.exists() else []
        if not folders:return
        try:undo(folders[0]);self.status.set('Последняя замена одного элемента отменена.')
        except Exception as e:messagebox.showerror('Откат',str(e))
