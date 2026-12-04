import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','pages')
FONT='"PingFang SC","Hiragino Sans GB",sans-serif'
def sb(time='10:24',dark=False):
    c='#fff' if dark else '#111'
    return f'<div class="sb" style="color:{c}"><b>{time}</b><span>▂▄▆ 5G <span class="bat"></span></span></div>'
BASE='''*{box-sizing:border-box;margin:0;padding:0}body{font-family:%s;width:390px;height:844px;overflow:hidden;position:relative}
.sb{height:47px;display:flex;justify-content:space-between;align-items:center;padding:0 28px 0 34px;font-size:15px}
.bat{display:inline-block;width:24px;height:11px;border:1.5px solid currentColor;border-radius:3px;margin-left:4px;vertical-align:-1px;background:linear-gradient(90deg,currentColor 70%%,transparent 70%%)}
.home{position:absolute;bottom:8px;left:50%%;transform:translateX(-50%%);width:134px;height:5px;border-radius:3px;background:#111}
''' % FONT
def page(name,css,body,dark_home=False):
    h=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="shot" content="phone"><meta name="shot-full" content="no">
<title>{name}</title><style>{BASE}{css}{'.home{background:#fff}' if dark_home else ''}</style></head><body>{body}<div class="home"></div></body></html>'''
    open(os.path.join(OUT,name+'.html'),'w',encoding='utf-8').write(h)

# chat
msgs=[('l','周末去爬青岚山吗？天气预报说周六晴 ☀️','18:02'),('r','好啊！几点出发','18:05'),('l','早上 7 点半，在云杉公园南门集合','18:05'),
('l','记得带水和充电宝','18:06'),('r','收到👌 我叫上小周','18:10'),('l','[图片]','18:11'),('r','哈哈这张好看','18:12'),('l','那就这么定了，周六见！','18:15')]
b=''.join(f'<div class="m {s}"><div class="av">{"禾" if s=="l" else "我"}</div><div class="bb">{t}</div></div>' for s,t,_ in msgs)
page('ph_shot_chat','''body{background:#f4f5fa}.nav{height:48px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;font-size:17px;font-weight:600;background:#fff;border-bottom:1px solid #e6e8f0}.nav small{display:block;font-size:11px;color:#3aa776;font-weight:400;text-align:center}
.list{padding:10px 12px}.time{text-align:center;color:#999;font-size:12px;margin:8px 0}.m{display:flex;gap:8px;margin:10px 0;align-items:flex-start}.m.r{flex-direction:row-reverse}
.av{width:38px;height:38px;border-radius:50%;background:#7fb3d5;color:#fff;display:flex;align-items:center;justify-content:center;flex:none}.r .av{background:#e8a87c}
.bb{max-width:250px;background:#fff;padding:9px 13px;border-radius:4px 16px 16px 16px;font-size:16px;line-height:1.45;box-shadow:0 1px 2px rgba(0,0,0,.06)}.r .bb{background:#5b6cf0;color:#fff;border-radius:16px 4px 16px 16px}
.bar{position:absolute;bottom:0;left:0;right:0;height:104px;background:#fff;border-top:1px solid #e6e8f0;padding:8px 12px}
.in{height:38px;background:#f0f1f6;border-radius:19px;color:#aaa;font-size:15px;padding:9px 16px;display:flex;justify-content:space-between}.in b{color:#5b6cf0;font-weight:600}.ics{display:flex;justify-content:space-around;margin-top:8px;font-size:20px}''',
sb('18:16')+'<div class="nav"><span>‹</span><span>林小禾<small>● 在线</small></span><span>☰</span></div><div class="list"><div class="time">18:02</div>'+b+'</div><div class="bar"><div class="in"><span>说点什么…</span><b>发送</b></div><div class="ics"><span>📷</span><span>🖼️</span><span>😀</span><span>📍</span><span>📁</span></div></div>')

# map navigation
page('ph_shot_map','''body{background:#eef0e8}
.map{position:absolute;inset:0;background:#eef0e8;background-image:linear-gradient(0deg,transparent 48%,#fff 48% 52%,transparent 52%),linear-gradient(90deg,transparent 30%,#fff 30% 33%,transparent 33%),linear-gradient(35deg,transparent 60%,#fde7a8 60% 63%,transparent 63%);}
.park{position:absolute;left:220px;top:180px;width:140px;height:120px;background:#cfe8c2;border-radius:20px}.water{position:absolute;left:-20px;top:520px;width:200px;height:90px;background:#b8d8f0;border-radius:40px;transform:rotate(-10deg)}
.route{position:absolute;left:117px;top:416px;width:12px;height:214px;background:#2f7cf6;border-radius:6px}.route2{position:absolute;left:117px;top:416px;width:170px;height:12px;background:#2f7cf6;border-radius:6px}
.pin{position:absolute;left:272px;top:384px;font-size:34px}.me{position:absolute;left:107px;top:618px;width:28px;height:28px;border-radius:50%;background:#2f7cf6;border:4px solid #fff;box-shadow:0 0 0 8px rgba(47,124,246,.2)}
.lbl{position:absolute;font-size:12px;color:#666}
.top{position:absolute;top:52px;left:12px;right:12px;background:#1f5fd1;color:#fff;border-radius:14px;padding:14px 16px}
.top .d{font-size:30px;font-weight:700}.top .s{font-size:15px;opacity:.9}
.bot{position:absolute;bottom:0;left:0;right:0;background:#fff;border-radius:18px 18px 0 0;padding:16px 20px 34px;box-shadow:0 -4px 16px rgba(0,0,0,.12)}
.bot .t{font-size:24px;font-weight:700}.bot .t span{color:#1a9b4b}.bot .s{color:#888;font-size:14px;margin-top:4px}.btns{display:flex;gap:10px;margin-top:14px}.btns div{flex:1;text-align:center;padding:10px;border-radius:10px;background:#f1f1f1;font-size:15px}.btns .x{background:#ffe9e9;color:#d33}''',
'<div class="map"></div><div class="park"></div><div class="water"></div><div class="route"></div><div class="route2"></div><div class="pin">📍</div><div class="me"></div>'
'<div class="lbl" style="left:240px;top:236px">云杉公园</div><div class="lbl" style="left:30px;top:548px">青澜湖</div><div class="lbl" style="left:300px;top:415px">青柚一路</div>'
+'<div style="position:relative;z-index:2">'+sb('08:41')+'</div><div class="top"><div class="d">↱ 300 米</div><div class="s">右转进入 青柚一路</div></div>'
'<div class="bot"><div class="t">12 分钟 <span>· 1.8 公里</span></div><div class="s">预计 08:53 到达 · 路况畅通</div><div class="btns"><div class="x">退出</div><div>路线</div><div>🔊 播报</div></div></div>')

# music player
page('ph_shot_music','''body{background:linear-gradient(180deg,#3b2a5a,#1a1426);color:#fff}
.nav{display:flex;justify-content:space-between;padding:6px 20px;font-size:16px;opacity:.85}.tabs span{margin:0 8px}.tabs .on{font-weight:700;border-bottom:2px solid #fff}
.cover{width:290px;height:290px;margin:34px auto 0;border-radius:50%;background:radial-gradient(circle,#222 0 18%,#c96b8a 19% 60%,#2b2b2b 61%);box-shadow:0 0 0 12px rgba(255,255,255,.08)}
.t{margin:40px 30px 0;font-size:24px;font-weight:700}.a{margin:6px 30px;opacity:.7;font-size:15px}
.lyr{margin:18px 30px;font-size:15px;opacity:.6;line-height:1.8}.lyr b{opacity:1;color:#fff}
.bar{margin:16px 30px 4px;height:4px;background:rgba(255,255,255,.25);border-radius:2px}.bar i{display:block;width:38%;height:100%;background:#fff;border-radius:2px}
.tm{display:flex;justify-content:space-between;margin:0 30px;font-size:12px;opacity:.6}
.ctl{display:flex;justify-content:space-around;align-items:center;margin:22px 26px;font-size:28px}.ctl .p{width:66px;height:66px;border-radius:50%;background:#fff;color:#2a1d40;display:flex;align-items:center;justify-content:center}''',
sb('22:07',True)+'<div class="nav"><span>⌄</span><span class="tabs"><span class="on">歌曲</span><span>歌词</span></span><span>⤴</span></div><div class="cover"></div>'
'<div class="t">晚风经过的街</div><div class="a">夏栀乐队 · 专辑《慢慢走》</div><div class="lyr">路灯一盏一盏亮起来<br><b>我们走过这条晚风经过的街</b></div>'
'<div class="bar"><i></i></div><div class="tm"><span>01:32</span><span>04:05</span></div><div class="ctl"><span>🔀</span><span>⏮</span><span class="p">❚❚</span><span>⏭</span><span>☰</span></div>',True)

# calendar
days=''
import calendar
cal=calendar.Calendar(firstweekday=0)
ev={3:'#e57373',10:'#64b5f6',12:'#81c784',24:'#ffb74d',27:'#64b5f6'}
for d in cal.itermonthdays(2026,11):
    if d==0: days+='<div></div>';continue
    cls='today' if d==24 else ''
    dot=f'<i style="background:{ev[d]}"></i>' if d in ev else ''
    days+=f'<div class="{cls}"><span>{d}</span>{dot}</div>'
page('ph_shot_calendar','''body{background:#fff}.hd{display:flex;justify-content:space-between;align-items:center;padding:6px 18px 10px}.hd b{font-size:26px}.hd span{color:#e2483d;font-size:22px}
.wk,.grid{display:grid;grid-template-columns:repeat(7,1fr);text-align:center}.wk{font-size:12px;color:#999;padding-bottom:6px;border-bottom:1px solid #eee}
.grid div{height:50px;padding-top:8px;font-size:17px;position:relative}.grid i{position:absolute;left:50%;bottom:8px;width:6px;height:6px;border-radius:50%;margin-left:-3px}
.grid .today span{display:inline-block;width:32px;height:32px;line-height:32px;border-radius:50%;background:#e2483d;color:#fff;font-weight:700;margin-top:-5px}
.ag{border-top:8px solid #f4f4f4;padding:12px 18px}.ag h3{font-size:15px;color:#888;font-weight:500;margin-bottom:8px}
.e{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid #f0f0f0}.e .c{width:4px;border-radius:2px}.e .tt{font-size:16px}.e .s{font-size:13px;color:#999;margin-top:3px}.e .tm{width:52px;font-size:13px;color:#555}''',
sb('09:03')+'<div class="hd"><b>2026年11月</b><span>＋</span></div><div class="wk"><div>一</div><div>二</div><div>三</div><div>四</div><div>五</div><div>六</div><div>日</div></div><div class="grid">'+days+'</div>'
'<div class="ag"><h3>11月24日 周二 · 今天</h3>'
'<div class="e"><div class="tm">10:00<br>11:00</div><div class="c" style="background:#ffb74d"></div><div><div class="tt">项目周会</div><div class="s">杭州 · 青澜会议中心 3 楼 302</div></div></div>'
'<div class="e"><div class="tm">15:30<br>16:00</div><div class="c" style="background:#64b5f6"></div><div><div class="tt">牙医复诊</div><div class="s">提前 30 分钟提醒</div></div></div>'
'<div class="e"><div class="tm">全天</div><div class="c" style="background:#81c784"></div><div><div class="tt">妈妈生日 🎂</div><div class="s">每年重复</div></div></div></div>')

# shopping product page
page('ph_shot_shop','''body{background:#f5f5f5}.img{height:330px;background:linear-gradient(160deg,#f8e9d8,#efd3b6);display:flex;align-items:center;justify-content:center;font-size:150px;position:relative}
.img .n{position:absolute;right:14px;bottom:12px;font-size:12px;background:rgba(0,0,0,.35);color:#fff;padding:2px 8px;border-radius:10px}
.tb{position:absolute;top:50px;left:12px;right:12px;display:flex;justify-content:space-between;font-size:18px}.tb span{background:rgba(0,0,0,.25);color:#fff;width:32px;height:32px;border-radius:50%;text-align:center;line-height:32px}
.card{background:#fff;margin:8px;border-radius:12px;padding:14px}.pr{color:#ff4d2d;font-size:30px;font-weight:700}.pr small{font-size:16px}.pr s{font-size:14px;color:#aaa;font-weight:400;margin-left:8px}
.tag{display:inline-block;font-size:12px;color:#ff4d2d;border:1px solid #ff4d2d;border-radius:3px;padding:0 4px;margin-right:6px}
.nm{font-size:17px;font-weight:600;margin-top:8px;line-height:1.4}.sold{font-size:13px;color:#999;margin-top:6px}
.row{display:flex;justify-content:space-between;font-size:14px;padding:8px 0;color:#333}.row span:first-child{color:#999;width:50px}
.bar{position:absolute;bottom:0;left:0;right:0;height:86px;background:#fff;display:flex;align-items:flex-start;padding:10px 12px;gap:10px;border-top:1px solid #eee}
.ic{font-size:11px;text-align:center;width:44px;color:#555}.ic b{display:block;font-size:20px}.btn{flex:1;height:42px;border-radius:21px;color:#fff;display:flex;align-items:center;justify-content:center;font-size:16px}''',
'<div class="img">☕<span class="n">1/6</span></div><div class="tb"><span>‹</span><span>⋯</span></div><div style="position:absolute;top:0;left:0;right:0">'+sb('14:26')+'</div>'
'<div class="card"><div class="pr"><small>¥</small>89<small>.00</small><s>¥139</s></div><div><span class="tag">满199减30</span><span class="tag">包邮</span></div>'
'<div class="nm">小禾家居 陶瓷马克杯 大容量 450ml 带盖带勺 办公室咖啡杯 情侣款</div><div class="sold">已售 1万+ · 好评率 98%</div></div>'
'<div class="card"><div class="row"><span>发货</span><span>广州 · 快递 免运费 · 48 小时内发货</span></div><div class="row"><span>选择</span><span>已选：奶白色 450ml ›</span></div><div class="row"><span>保障</span><span>7 天无理由退货 · 假一赔四</span></div></div>'
'<div class="card"><div class="row"><span style="width:auto;color:#333;font-weight:600">评价 (3200+)</span><span style="color:#999">查看全部 ›</span></div><div style="font-size:14px;color:#555;line-height:1.5">杯子很厚实，颜色和图片一样，装咖啡刚好。</div></div>'
'<div class="bar"><div class="ic"><b>🏪</b>店铺</div><div class="ic"><b>💬</b>客服</div><div class="ic"><b>🛒</b>购物车</div><div class="btn" style="background:#ffb02e">加入购物车</div><div class="btn" style="background:#ff4d2d">立即购买</div></div>')

# settings
rows=[('📶','#3d7cf2','WLAN','家里的网络 ›'),('📱','#3d7cf2','移动网络','›'),('🔵','#3d7cf2','蓝牙','已开启 ›'),('✈️','#ff9f43','飞行模式','toggle0')]
rows2=[('☀️','#20bf6b','显示和亮度','›'),('🔊','#20bf6b','声音和振动','›'),('🔔','#eb3b5a','通知和状态栏','›'),('🔋','#20bf6b','电池','›')]
rows3=[('🔒','#8854d0','密码与安全','›'),('🛡️','#8854d0','隐私','›'),('🧩','#4b6584','应用管理','›'),('ℹ️','#4b6584','关于手机','›')]
def grp(rs):
    o='<div class="g">'
    for e,c,t,r in rs:
        rr='<span class="tg"></span>' if r=='toggle0' else f'<span class="v">{r}</span>'
        o+=f'<div class="r"><span class="i" style="background:{c}">{e}</span><span class="t">{t}</span>{rr}</div>'
    return o+'</div>'
page('ph_shot_settings','''body{background:#f5f6f8}h1{font-size:28px;padding:10px 20px 12px;display:flex;justify-content:space-between}h1 span{font-size:20px;color:#666}.s{margin:0 16px 14px;background:#e3e3e8;border-radius:10px;height:36px;color:#888;padding:8px 12px;font-size:15px}
.me{margin:0 16px 22px;background:#fff;border-radius:12px;padding:12px;display:flex;gap:12px;align-items:center}.me .a{width:58px;height:58px;border-radius:50%;background:#a3c4bc;color:#fff;font-size:24px;display:flex;align-items:center;justify-content:center}.me b{font-size:19px}.me small{display:block;color:#888;font-size:13px;margin-top:3px}
.g{margin:0 16px 22px;background:#fff;border-radius:12px;overflow:hidden}.r{display:flex;align-items:center;height:46px;padding:0 12px;border-bottom:1px solid #eee;font-size:16px}.r:last-child{border:0}
.i{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:15px;margin-right:12px}.t{flex:1}.v{color:#999;font-size:15px}
.tg{width:50px;height:30px;border-radius:15px;background:#e5e5ea;position:relative}.tg:after{content:"";position:absolute;left:2px;top:2px;width:26px;height:26px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.3)}''',
sb('21:15')+'<h1>设置<span>🔍</span></h1><div class="me"><div class="a">苏</div><div><b>苏小满</b><small>账号与同步 · 已登录</small></div></div>'+grp(rows)+grp(rows2)+grp(rows3))

# weather
hrs=''.join(f'<div><small>{h}</small><b>{e}</b><span>{t}°</span></div>' for h,e,t in [('现在','☀️',16),('11时','☀️',17),('12时','⛅',18),('13时','⛅',19),('14时','☁️',18),('15时','☁️',17)])
dys=''.join(f'<div class="d"><span>{d}</span><b>{e}</b><span class="lo">{lo}°</span><i></i><span>{hi}°</span></div>' for d,e,lo,hi in [('今天','☀️',9,19),('周三','🌧️',8,14),('周四','🌧️',7,12),('周五','⛅',6,13),('周六','☀️',5,15),('周日','☀️',6,16)])
page('ph_shot_weather','''body{background:linear-gradient(180deg,#4a90d9,#7fb6ea);color:#fff}.c{text-align:center;margin-top:30px}.c .city{font-size:30px}.c .tmp{font-size:96px;font-weight:200;line-height:1.1}.c .s{font-size:18px}
.box{margin:18px 16px 0;background:rgba(255,255,255,.18);border-radius:16px;padding:12px 14px}.box h4{font-size:13px;font-weight:500;opacity:.8;border-bottom:1px solid rgba(255,255,255,.3);padding-bottom:8px;margin-bottom:8px}
.hr{display:flex;justify-content:space-between;text-align:center}.hr div{display:flex;flex-direction:column;gap:6px;font-size:16px}.hr small{font-size:13px}
.d{display:flex;align-items:center;height:40px;font-size:17px}.d span:first-child{width:60px}.d b{width:40px}.d .lo{opacity:.7;width:36px}.d i{flex:1;height:5px;border-radius:3px;background:linear-gradient(90deg,#9fd8ff,#ffd36a);margin:0 10px}''',
sb('10:12',True)+'<div class="c"><div class="city">杭州</div><div class="tmp">16°</div><div class="s">晴　最高 19° 最低 9°</div></div>'
'<div class="box"><h4>明天起有小雨，气温下降，注意添衣。</h4><div class="hr">'+hrs+'</div></div><div class="box"><h4>📅 未来 6 天预报</h4>'+dys+'</div>'
'<div class="box" style="display:flex;justify-content:space-between;font-size:15px"><span>💧 湿度 62%</span><span>🌬 东北风 2级</span><span>空气 良</span></div>',True)

# calculator
keys=[('AC','f'),('+/-','f'),('%','f'),('÷','o'),('7',''),('8',''),('9',''),('×','o'),('4',''),('5',''),('6',''),('−','o'),('1',''),('2',''),('3',''),('+','o'),('0','z'),('.',''),('=','o')]
kb=''.join(f'<div class="k {c}">{t}</div>' for t,c in keys)
page('ph_shot_calc','''body{background:#000;color:#fff}.hist{text-align:right;padding:70px 26px 0;font-size:22px;color:#8e8e93;line-height:1.6}
.disp{text-align:right;padding:0 24px;font-size:80px;font-weight:300;letter-spacing:-1px}
.kp{position:absolute;left:14px;right:14px;bottom:40px;display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.k{height:80px;border-radius:40px;background:#333;display:flex;align-items:center;justify-content:center;font-size:34px}.k.f{background:#a5a5a5;color:#000;font-size:28px}.k.o{background:#ff9f0a;font-size:38px}.k.z{grid-column:span 2;justify-content:flex-start;padding-left:32px}
.mode{position:absolute;top:58px;left:20px;font-size:22px;color:#ff9f0a}''',
sb('12:38',True)+'<div class="mode">☰</div><div class="hist">368 × 3 = 1,104<br>1,104 + 182.5</div><div class="disp">1,286.5</div><div class="kp">'+kb+'</div>',True)

# bookkeeping
ents=[('今天 11月24日 周二','支出 68.50',[('🍜','#ff8a65','餐饮','午饭 牛肉面','-26.00'),('🚇','#4fc3f7','交通','地铁','-4.00'),('🛒','#ffb74d','日用','洗衣液、纸巾','-38.50')]),
('昨天 11月23日 周一','支出 156.00 收入 12,000.00',[('💰','#81c784','工资','11月工资','+12,000.00'),('🎬','#ba68c8','娱乐','电影票两张','-76.00'),('🍲','#ff8a65','餐饮','晚饭 火锅','-80.00')]),
('11月22日 周日','支出 245.80',[('👕','#f06292','服饰','冬季外套','-219.00'),('☕','#ff8a65','餐饮','咖啡','-26.80')])]
lst=''
for d,s,rs in ents:
    lst+=f'<div class="dh"><span>{d}</span><span>{s}</span></div>'
    for e,c,cat,note,amt in rs:
        lst+=f'<div class="it"><span class="ic" style="background:{c}">{e}</span><div class="tx"><b>{cat}</b><small>{note}</small></div><span class="am {"in" if amt[0]=="+" else ""}">{amt}</span></div>'
page('ph_shot_ledger','''body{background:#f6f7f9}.hd{background:#ffd54f;padding:0 0 18px}.ttl{display:flex;justify-content:space-between;padding:4px 18px 12px;font-size:18px;font-weight:600}
.sm3{display:flex;padding:0 18px;gap:24px}.sm3 div{font-size:13px;color:#6d5a1a}.sm3 b{display:block;font-size:24px;color:#2b2200;margin-top:2px}.sm3 .m{font-size:15px;color:#2b2200;font-weight:600}
.bud{margin:14px 18px 0;background:rgba(255,255,255,.55);border-radius:10px;padding:8px 12px;font-size:13px;color:#5a4a10}.bud i{display:block;height:6px;border-radius:3px;background:#fff;margin-top:6px}.bud i:after{content:"";display:block;width:61%;height:100%;border-radius:3px;background:#ff8f00}
.dh{display:flex;justify-content:space-between;padding:12px 18px 6px;font-size:13px;color:#999}
.it{display:flex;align-items:center;background:#fff;padding:10px 18px;border-bottom:1px solid #f0f0f0}.ic{width:36px;height:36px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:18px;margin-right:12px}
.tx{flex:1}.tx b{font-size:16px;font-weight:500}.tx small{display:block;font-size:12px;color:#aaa;margin-top:2px}.am{font-size:17px;font-weight:600;color:#333}.am.in{color:#2e9d5b}
.tab{position:absolute;bottom:0;left:0;right:0;height:84px;background:#fff;border-top:1px solid #eee;display:flex;justify-content:space-around;padding-top:8px;font-size:11px;color:#999;text-align:center}.tab b{display:block;font-size:22px;font-weight:400}.tab .on{color:#e0a800}
.add{width:52px;height:52px;border-radius:50%;background:#ffd54f;color:#2b2200;font-size:34px;line-height:50px;margin-top:-22px;box-shadow:0 2px 8px rgba(0,0,0,.15)}''',
'<div class="hd">'+sb('21:46')+'<div class="ttl"><span>豆子记账</span><span>📅 2026年11月 ▾</span></div><div class="sm3"><div>本月支出<b>3,286.40</b></div><div>本月收入<b>12,000.00</b></div><div>结余<br><span class="m">8,713.60</span></div></div>'
'<div class="bud">本月预算 5,000.00 · 剩余 1,713.60<i></i></div></div>'+lst+
'<div class="tab"><div class="on"><b>📒</b>明细</div><div><b>📊</b>图表</div><div><div class="add">+</div></div><div><b>🎯</b>预算</div><div><b>👤</b>我的</div></div>')

# ride hailing (a map on top, but the app is for calling a car)
page('ph_shot_taxi','''body{background:#e9ecef}
.map{position:absolute;inset:0;background:#eceee6;background-image:linear-gradient(90deg,transparent 46%,#fff 46% 50%,transparent 50%),linear-gradient(0deg,transparent 58%,#fff 58% 61%,transparent 61%),linear-gradient(150deg,transparent 30%,#fff 30% 32%,transparent 32%),linear-gradient(0deg,transparent 22%,#fdeab0 22% 25%,transparent 25%)}
.blk{position:absolute;background:#dfe3d8;border-radius:6px}.gr{position:absolute;background:#cfe6c4;border-radius:14px}
.path{position:absolute;left:186px;top:200px;width:6px;height:190px;background:repeating-linear-gradient(180deg,#19a974 0 10px,transparent 10px 16px);border-radius:3px}
.car{position:absolute;left:173px;top:172px;font-size:28px}.car2{position:absolute;font-size:22px;opacity:.55}
.me{position:absolute;left:170px;top:380px;text-align:center}.me b{display:inline-block;background:#19a974;color:#fff;font-size:12px;padding:3px 8px;border-radius:10px;white-space:nowrap}.me i{display:block;width:14px;height:14px;border-radius:50%;background:#19a974;border:3px solid #fff;margin:4px auto 0}
.lbl{position:absolute;font-size:11px;color:#777}
.back{position:absolute;top:56px;left:14px;width:38px;height:38px;border-radius:50%;background:#fff;box-shadow:0 2px 6px rgba(0,0,0,.15);text-align:center;line-height:38px;font-size:20px}
.sheet{position:absolute;bottom:0;left:0;right:0;background:#fff;border-radius:18px 18px 0 0;padding:16px 18px 30px;box-shadow:0 -4px 16px rgba(0,0,0,.12)}
.st{font-size:20px;font-weight:700}.st span{color:#19a974}.sub{font-size:13px;color:#888;margin-top:4px}
.drv{display:flex;align-items:center;gap:12px;margin-top:14px;padding:12px;background:#f6f7f8;border-radius:12px}.av{width:46px;height:46px;border-radius:50%;background:#9bb5c9;color:#fff;font-size:20px;display:flex;align-items:center;justify-content:center}
.drv .pl{font-size:22px;font-weight:700;letter-spacing:1px}.drv small{display:block;font-size:13px;color:#777}.drv .ph{margin-left:auto;width:40px;height:40px;border-radius:50%;background:#e3f6ee;text-align:center;line-height:40px;font-size:18px}
.rt{margin-top:12px;font-size:14px;line-height:1.9;color:#333}.rt i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px}
.btns{display:flex;gap:10px;margin-top:12px}.btns div{flex:1;text-align:center;padding:11px;border-radius:10px;background:#f1f1f1;font-size:15px}''',
'<div class="map"></div><div class="blk" style="left:20px;top:110px;width:140px;height:80px"></div><div class="blk" style="left:220px;top:280px;width:150px;height:70px"></div><div class="gr" style="left:230px;top:110px;width:130px;height:110px"></div>'
'<div class="lbl" style="left:250px;top:160px">云杉公园</div><div class="lbl" style="left:28px;top:300px">文三路</div><div class="lbl" style="left:200px;top:440px">学院路</div>'
'<div class="car2" style="left:60px;top:240px">🚗</div><div class="car2" style="left:300px;top:420px">🚗</div><div class="path"></div><div class="car">🚘</div><div class="me"><b>在这里上车</b><i></i></div>'
'<div style="position:relative;z-index:2">'+sb('08:12')+'</div><div class="back">‹</div>'
'<div class="sheet"><div class="st">司机正在赶来 · 约 <span>3 分钟</span></div><div class="sub">距你 0.9 公里 · 请到上车点等候</div>'
'<div class="drv"><div class="av">王</div><div><div class="pl">浙A·0D000</div><small>白色 · 新能源轿车 · 王师傅 ★4.9</small></div><div class="ph">📞</div></div>'
'<div class="rt"><i style="background:#19a974"></i>青澜花园 东门<br><i style="background:#ff7043"></i>杭州东站 · 西广场</div>'
'<div class="btns"><div>取消订单</div><div>分享行程</div><div>🛡 安全</div></div></div>')

# e-book reader
page('ph_shot_reader','''body{background:#f3ead7;color:#3b3226}.top{display:flex;justify-content:space-between;padding:2px 22px 0;font-size:12px;color:#9a8b70}
.ch{font-size:22px;font-weight:700;padding:18px 26px 8px}.tx{padding:0 26px;font-size:18px;line-height:1.95;text-align:justify}.tx p{text-indent:2em;margin-bottom:4px}
.ft{position:absolute;bottom:26px;left:26px;right:26px;display:flex;justify-content:space-between;font-size:12px;color:#9a8b70}''',
sb('23:05')+'<div class="top"><span>雨落青石巷</span><span>第三章</span></div><div class="ch">第三章　巷口的旧书摊</div><div class="tx">'
'<p>雨是从午后开始下的，起先只是细细的一层，落在青石板上几乎听不见声音。等到傍晚，屋檐下已经挂起了一串一串的水帘。</p>'
'<p>阿满撑着那把掉了一根骨的旧伞，站在巷口的书摊前。摊主老陈正忙着把塑料布往书堆上盖，见她来了，只抬了抬下巴：“今天没有新货。”</p>'
'<p>“我不找新的。”阿满把伞往肩上一靠，弯腰翻起最底下那一摞，“上回您说的那本地图册，还在吗？”</p>'
'<p>老陈停下手，看了她一眼，像是想起了什么，又像是什么也没想起。他从摊子后面拖出一只纸箱，箱角已经被雨水泡软了。</p>'
'<p>“在是在，”他说，“就是缺了最后几页。”</p>'
'</div><div class="ft"><span>本章 12/31 页</span><span>37.4%</span><span>☰ 目录</span></div>')
print('ok')
