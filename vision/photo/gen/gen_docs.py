import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','pages')
FONT='"PingFang SC","Hiragino Sans GB",sans-serif'
BG={
 'wood':'background:#8a5a34;background-image:repeating-linear-gradient(92deg,rgba(0,0,0,.10) 0 3px,rgba(255,255,255,.04) 3px 9px,rgba(0,0,0,.06) 9px 15px),linear-gradient(180deg,#9b6a40,#74482a);',
 'gray':'background:#6f7378;background-image:radial-gradient(rgba(255,255,255,.07) 1px,transparent 1px),radial-gradient(ellipse at 30% 20%,#868a90,#55595e);background-size:4px 4px,100% 100%;',
 'white':'background:#e9e6e1;background-image:radial-gradient(ellipse at 70% 10%,#f6f4f0,#cfcac2);',
 'marble':'background:#ddd;background-image:linear-gradient(115deg,transparent 40%,rgba(120,120,120,.18) 41%,transparent 43%),linear-gradient(60deg,transparent 65%,rgba(120,120,120,.12) 66%,transparent 68%),radial-gradient(ellipse at 40% 40%,#f2f2f2,#c9c9c9);',
 'darkwood':'background:#4a3020;background-image:repeating-linear-gradient(88deg,rgba(0,0,0,.18) 0 2px,rgba(255,255,255,.03) 2px 11px),linear-gradient(160deg,#5b3b27,#3a2416);',
}
def page(name,bg,rot,inner,extra_css='',size='1400x1050',light=True):
    shade='<div class="light"></div>' if light else ''
    html=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="shot" content="{size}"><meta name="shot-full" content="no">
<title>{name}</title><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden}}
body{{{BG[bg]}font-family:{FONT};display:flex;align-items:center;justify-content:center;position:relative}}
.obj{{transform:rotate({rot}deg);box-shadow:0 18px 40px rgba(0,0,0,.45),0 3px 8px rgba(0,0,0,.3);position:relative}}
.light{{position:absolute;inset:0;background:radial-gradient(ellipse at 25% 15%,rgba(255,255,255,.18),transparent 55%),radial-gradient(ellipse at 90% 95%,rgba(0,0,0,.28),transparent 50%);pointer-events:none}}
{extra_css}
</style></head><body>{inner}{shade}</body></html>'''
    open(os.path.join(OUT,name+'.html'),'w',encoding='utf-8').write(html)

def barcode(n=48,h=60):
    import random
    r=random.Random(n*7+h)
    bars=''.join(f'<i style="width:{r.choice([1,2,2,3,4])}px;margin-right:{r.choice([1,2,3])}px"></i>' for _ in range(n))
    return f'<div class="bc" style="height:{h}px">{bars}</div>'
BC_CSS='.bc{display:flex;align-items:stretch}.bc i{display:block;background:#111}'

# 1 gym membership card
page('ph_doc_member','wood',-7,'''
<div class="obj card"><div class="top"><span class="logo">◆</span> 青柚健身 <small>QINGYOU FITNESS</small></div>
<div class="lvl">年卡会员</div>
<div class="no">NO. 0000 0000 1234</div>
<div class="row"><span>持卡人：林小禾</span><span>有效期至 2027/11/30</span></div>
<div class="chip"></div><div class="foot">本卡仅限本人使用 · 入场请刷卡</div></div>''','''
.card{width:640px;height:400px;border-radius:22px;padding:34px 40px;color:#fff;
background:linear-gradient(135deg,#1f7a6b,#0f4a5a 60%,#122f3e)}
.top{font-size:34px;font-weight:700;letter-spacing:2px}.top small{font-size:15px;opacity:.7;font-weight:400;margin-left:8px}
.logo{color:#ffd36a}.lvl{margin-top:24px;font-size:26px;color:#ffd36a;letter-spacing:6px}
.no{margin-top:58px;font-family:Menlo,monospace;font-size:30px;letter-spacing:3px}
.row{margin-top:18px;display:flex;justify-content:space-between;font-size:18px;opacity:.9}
.chip{position:absolute;right:44px;top:120px;width:70px;height:52px;border-radius:8px;background:linear-gradient(135deg,#e8d08a,#b8923c)}
.foot{position:absolute;bottom:16px;left:40px;font-size:14px;opacity:.6}''')

# 2 outpatient registration slip
page('ph_doc_clinic','white',4,f'''
<div class="obj slip"><h1>杭州 · 云杉医院</h1><h2>门诊挂号单</h2>
<table>
<tr><td>就诊科室</td><td>呼吸内科（普通门诊）</td></tr>
<tr><td>就诊序号</td><td><b>023</b> 号</td></tr>
<tr><td>患者姓名</td><td>周**</td></tr>
<tr><td>就诊日期</td><td>2026-11-24 上午</td></tr>
<tr><td>就诊位置</td><td>门诊楼 2 层 B 区 208 诊室</td></tr>
<tr><td>挂号费</td><td>¥10.00</td></tr>
<tr><td>病历号</td><td>0000-000-0000</td></tr>
</table>{barcode(40,46)}
<p class="tip">请按序号候诊，过号请到分诊台重新登记。<br>此单为就诊凭证，请妥善保管。</p></div>''',BC_CSS+'''
.slip{width:520px;background:#fffefb;padding:34px 38px 30px;color:#222}
h1{font-size:28px;text-align:center}h2{font-size:22px;text-align:center;font-weight:500;margin:6px 0 18px;letter-spacing:6px}
table{width:100%;font-size:19px;border-top:1px dashed #999;border-bottom:1px dashed #999;padding:10px 0;margin-bottom:16px}
td{padding:6px 0}td:first-child{color:#666;width:120px}
.tip{font-size:14px;color:#777;margin-top:14px;line-height:1.6}''')

# 3 parking receipt (thermal paper)
page('ph_doc_parking','darkwood',-11,f'''
<div class="obj slip"><h1>停 车 凭 证</h1><p class="c">成都 · 云杉广场地下停车场</p><hr>
<p>车　　牌：川A·00000</p><p>入场时间：2026-11-24 09:12</p><p>出场时间：2026-11-24 11:47</p>
<p>停车时长：2小时35分</p><p>收费标准：首小时 5 元，之后每小时 3 元</p><hr>
<p class="big">应收金额：¥11.00</p><p>实收金额：¥11.00</p><p>支付方式：扫码支付</p><hr>
<div class="c">{barcode(36,40)}</div><p class="c sm">请保留小票，出口凭此放行<br>谢谢光临，祝您一路顺风</p></div>''',BC_CSS+'''
.slip{width:360px;background:#f4f3ee;padding:26px 24px;color:#333;font-size:17px;line-height:1.75;font-family:Menlo,"PingFang SC",monospace}
.slip h1{font-size:26px;text-align:center}.c{text-align:center}.c .bc{justify-content:center;margin:6px 0}
hr{border:0;border-top:2px dashed #888;margin:8px 0}.big{font-size:21px;font-weight:700}.sm{font-size:14px;color:#666}''')

# 4 express waybill on a cardboard box
page('ph_doc_express','wood',3,f'''
<div class="box"><div class="tape"></div><div class="obj bill">
<div class="hd"><b>行旅速运</b><span>标准快递</span></div>
{barcode(60,70)}<p class="no">运单号 XL0000 0000 0000</p>
<div class="sec"><span class="tag">收</span><div><b>陈** 138 0000 5678</b><br>杭州市 青澜花园 6 幢 1201</div></div>
<div class="sec"><span class="tag g">寄</span><div><b>小禾生活馆 138 0000 2233</b><br>广州市 白芷仓储中心 3 号库</div></div>
<div class="ft"><span>件数：1</span><span>重量：1.2kg</span><span>寄件日期：11-22</span></div>
<div class="sign">签收人：____________</div></div></div>''',BC_CSS+'''
.box{width:1100px;height:820px;background:#c79a62;background-image:repeating-linear-gradient(0deg,rgba(0,0,0,.04) 0 2px,transparent 2px 6px);display:flex;align-items:center;justify-content:center;position:relative;transform:rotate(-2deg);box-shadow:0 20px 50px rgba(0,0,0,.4)}
.tape{position:absolute;left:0;right:0;top:360px;height:90px;background:rgba(220,200,150,.55)}
.bill{width:520px;background:#fff;padding:22px 26px;color:#111;font-size:18px}
.hd{display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #111;padding-bottom:8px;margin-bottom:12px;font-size:28px}.hd span{font-size:18px;border:2px solid #111;padding:2px 8px}
.no{font-family:Menlo,monospace;font-size:18px;margin:6px 0 10px}
.sec{display:flex;gap:14px;border-top:1px solid #333;padding:10px 0;line-height:1.6}.tag{background:#111;color:#fff;width:36px;height:36px;display:flex;align-items:center;justify-content:center;font-size:20px;flex:none}.tag.g{background:#666}
.ft{display:flex;justify-content:space-between;border-top:1px solid #333;padding-top:8px;font-size:16px}.sign{margin-top:10px;font-size:16px;color:#444}''',light=True)

# 5 movie ticket
page('ph_doc_movie','gray',-5,'''
<div class="obj tk"><div class="l"><p class="brand">青柚影城 · 杭州店</p><h1>《海上的灯塔》</h1>
<p>2026-11-23（周一） 19:30</p><p class="big">5号厅 · 7排 12座</p><p>国语 2D · 时长 118 分钟</p>
<p class="sm">请提前 15 分钟入场，开场后 30 分钟停止检票</p></div>
<div class="r"><p>副券</p><p>5号厅</p><p>7排12座</p><p>11-23</p><p>19:30</p></div></div>''','''
.tk{width:760px;height:330px;display:flex;background:#fbf3e4;color:#3a2a1a;border-radius:10px;overflow:hidden}
.l{flex:1;padding:28px 34px;border-right:3px dashed #b9a88c;line-height:1.8;font-size:19px;background:linear-gradient(90deg,#fbf3e4,#f5e7cd)}
.brand{color:#b5302a;font-weight:700;font-size:18px;letter-spacing:2px}h1{font-size:34px;margin:4px 0 6px}
.big{font-size:24px;font-weight:700}.sm{font-size:13px;color:#8a7a62}
.r{width:150px;padding:28px 10px;text-align:center;font-size:18px;line-height:1.9;background:#f1dfc0}''')

# 6 supermarket receipt
page('ph_doc_receipt','marble',6,f'''
<div class="obj slip"><h1>禾青生鲜超市</h1><p class="c">成都 · 青石店　 电话：028-0000 0000</p>
<p>收银台：03　收银员：0217</p><p>时间：2026-11-24 18:42</p><hr>
<table><tr><th>商品</th><th>数量</th><th>金额</th></tr>
<tr><td>纯牛奶 250ml×12</td><td>1</td><td>39.90</td></tr>
<tr><td>红富士苹果</td><td>1.36kg</td><td>13.46</td></tr>
<tr><td>挂面 1kg</td><td>2</td><td>15.80</td></tr>
<tr><td>鸡蛋 30枚</td><td>1</td><td>22.50</td></tr>
<tr><td>大葱</td><td>0.52kg</td><td>2.60</td></tr>
<tr><td>抽纸 3包装</td><td>1</td><td>12.90</td></tr>
<tr><td>酸奶 原味</td><td>4</td><td>11.60</td></tr></table><hr>
<p>件数：11　　　合计：<b>118.76</b></p><p>会员优惠：-3.76</p><p class="big">实付：¥115.00</p><p>支付方式：移动支付</p><hr>
<div class="c">{barcode(44,42)}</div><p class="c sm">凭此单 7 日内可退换　谢谢惠顾</p></div>''',BC_CSS+'''
.slip{width:400px;background:#fbfbf8;padding:24px 24px;color:#333;font-size:16px;line-height:1.7;font-family:Menlo,"PingFang SC",monospace}
h1{text-align:center;font-size:24px}.c{text-align:center;font-size:14px}.c .bc{justify-content:center;margin:6px 0}
table{width:100%;border-collapse:collapse;font-size:15px}th{text-align:left;font-weight:400;color:#777}td:nth-child(2),td:nth-child(3),th:nth-child(2),th:nth-child(3){text-align:right}
hr{border:0;border-top:2px dashed #999;margin:6px 0}.big{font-size:20px;font-weight:700}.sm{color:#777}''')

# 7 library card (paper borrowing card in a book pocket)
page('ph_doc_library','wood',-3,'''
<div class="obj card"><h1>杭州 · 云杉图书馆 借阅卡</h1><p class="sub">读者证号 0000000 　 读者：苏**</p>
<table><tr><th>借出日期</th><th>书名</th><th>应还日期</th><th>经手</th></tr>
<tr><td>2026-09-03</td><td>城南旧事</td><td>2026-10-03</td><td>王</td></tr>
<tr><td>2026-10-08</td><td>小王子</td><td>2026-11-07</td><td>李</td></tr>
<tr><td>2026-11-10</td><td>海底两万里</td><td>2026-12-10</td><td>王</td></tr>
<tr><td></td><td></td><td></td><td></td></tr><tr><td></td><td></td><td></td><td></td></tr></table>
<p class="sm">每次限借 5 册，借期 30 天，逾期每册每天 0.1 元</p><div class="stamp">云杉图书馆<br>流通部</div></div>''','''
.card{width:620px;background:#f6edd6;padding:26px 30px;color:#2d2a24;border:1px solid #d9c9a0}
h1{font-size:26px;text-align:center;color:#7a2d1d}.sub{text-align:center;font-size:16px;margin:6px 0 14px;color:#555}
table{width:100%;border-collapse:collapse;font-size:17px}th,td{border:1px solid #a89870;height:40px;padding:0 8px;text-align:center}th{background:#ead9b0;font-weight:600}
td{font-family:"Kaiti SC","STKaiti","PingFang SC";color:#1b3d8a;font-size:19px}
.sm{font-size:13px;color:#777;margin-top:10px}.stamp{position:absolute;right:36px;bottom:30px;border:3px solid rgba(200,40,40,.75);color:rgba(200,40,40,.75);border-radius:50%;width:110px;height:110px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:15px;transform:rotate(-15deg)}''')

# 8 scenic spot ticket (for album)
page('ph_doc_scenic','white',-8,f'''
<div class="obj tk"><div class="pic"><span>青岚山风景区</span></div>
<div class="body"><h1>青岚山风景区 · 门票</h1><p>成人票　¥80　　限当日有效</p><p>游览日期：2026-11-21</p>
<p class="sm">票号 0000000000 · 一票一人，入园请出示</p>{barcode(40,36)}</div></div>''',BC_CSS+'''
.tk{width:720px;display:flex;background:#fff;border-radius:8px;overflow:hidden}
.pic{width:230px;background:linear-gradient(180deg,#9fd0e8 0 40%,#6fa36a 40% 70%,#3f7a4a 70%);display:flex;align-items:flex-end;padding:14px;color:#fff;font-weight:700;font-size:20px;text-shadow:0 1px 3px rgba(0,0,0,.5);
 clip-path:none;position:relative}
.pic:before{content:"";position:absolute;left:30px;top:60px;border-left:70px solid transparent;border-right:70px solid transparent;border-bottom:90px solid #4d7f5a}
.body{flex:1;padding:22px 26px;line-height:1.8;font-size:18px;color:#333}h1{font-size:26px;color:#1e5a3a}.sm{font-size:13px;color:#888}''')

# 9 train ticket (paper, on a gray table)
def qr(n=21,seed=5,px=5):
    import random
    r=random.Random(seed)
    cells=''
    for y in range(n):
        for x in range(n):
            fx=x if x<7 else x-(n-7); fy=y if y<7 else y-(n-7)
            if (x<7 or x>=n-7) and (y<7 or y>=n-7) and not (x>=n-7 and y>=n-7):
                on=fx in (0,6) or fy in (0,6) or (2<=fx<=4 and 2<=fy<=4)
            else:
                on=r.random()<0.5
            if on: cells+=f'<i style="left:{x*px}px;top:{y*px}px;width:{px}px;height:{px}px"></i>'
    return f'<div class="qr" style="width:{n*px}px;height:{n*px}px">{cells}</div>'
QR_CSS='.qr{position:relative;background:#fff}.qr i{position:absolute;background:#111}'
page('ph_doc_train','gray',-4,f'''
<div class="obj tk"><div class="top"><span class="red">C 0000000</span><span>杭州东售</span></div>
<div class="st"><div><b>杭州东</b><small>Hangzhoudong</small></div><div class="no"><b>G7512</b><span>────────▶</span></div><div><b>上海虹桥</b><small>Shanghaihongqiao</small></div></div>
<div class="row"><span>2026年11月26日 08:15开</span><span>05车12F号</span></div>
<div class="row"><span>¥73.00元</span><span>二等座</span></div>
<p class="sm">限乘当日当次车</p>
<p>3301**********1234 周**</p>
<div class="bot"><span class="sm">买票请到售票窗口 · 改签请在开车前办理<br>0000 0000 0000 0000 0000 杭州东</span>{qr()}</div></div>''',QR_CSS+'''
.tk{width:640px;height:400px;background:#b9dcef;background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.25) 0 2px,transparent 2px 7px);border-radius:8px;padding:22px 34px;color:#1a1a1a;font-size:21px;line-height:1.6}
.top{display:flex;justify-content:space-between;font-size:17px}.red{color:#c62828;font-family:Menlo,monospace;letter-spacing:1px}
.st{display:flex;justify-content:space-between;align-items:center;margin:10px 0 6px}.st b{font-size:32px;letter-spacing:4px}.st small{display:block;font-size:13px;color:#333;letter-spacing:0}
.no{text-align:center}.no b{font-size:28px;display:block}.no span{font-size:12px;letter-spacing:-1px}
.row{display:flex;justify-content:space-between;font-size:22px}.sm{font-size:14px;color:#333}
.bot{position:absolute;left:34px;right:28px;bottom:20px;display:flex;justify-content:space-between;align-items:flex-end}''')

# 10 electricity bill (notice on a wooden table; the words for "electricity fee" are never printed)
page('ph_doc_bill','wood',5,'''
<div class="obj bill"><h1>云杉供电服务中心</h1><h2>缴 费 通 知 单</h2>
<div class="meta"><span>户号：0000 0000 21</span><span>账期：2026年10月</span></div>
<p class="addr">户名：周**　　地址：杭州市 西湖区 文三路 青澜花园 6 幢 1201</p>
<table><tr><th>时段</th><th>上月示数</th><th>本月示数</th><th>用量（千瓦时）</th><th>单价（元）</th><th>金额（元）</th></tr>
<tr><td>峰时段</td><td>4821</td><td>4977</td><td>156</td><td>0.568</td><td>88.61</td></tr>
<tr><td>谷时段</td><td>2310</td><td>2390</td><td>80</td><td>0.288</td><td>23.04</td></tr>
<tr><td>合计</td><td></td><td></td><td>236</td><td></td><td>111.65</td></tr></table>
<div class="sum"><span>上期欠费：15.79</span><span class="big">本期应缴：¥127.44</span></div>
<p class="sm">请于 2026 年 11 月 30 日前缴清，逾期将按日加收违约金。可在营业厅、银行网点或手机扫码缴纳。<br>服务热线：0571-0000 0000　　抄表员：0316</p>
<div class="stamp">云杉供电<br>收费专用</div></div>''','''
.bill{width:780px;background:#fbfaf5;padding:30px 36px;color:#222;font-size:17px;line-height:1.7}
h1{font-size:22px;text-align:center;color:#2c5d8f}h2{font-size:30px;text-align:center;letter-spacing:8px;margin:2px 0 14px}
.meta{display:flex;justify-content:space-between;font-size:16px;color:#444}.addr{font-size:16px;color:#444;border-bottom:2px solid #2c5d8f;padding-bottom:8px;margin-bottom:10px}
table{width:100%;border-collapse:collapse;font-size:16px;text-align:center}th{background:#e3edf6;font-weight:600}th,td{border:1px solid #9fb3c8;padding:5px 4px}
.sum{display:flex;justify-content:space-between;align-items:baseline;margin:12px 0 8px}.big{font-size:26px;font-weight:700;color:#b3261e}
.sm{font-size:13px;color:#666;line-height:1.6}
.stamp{position:absolute;left:470px;bottom:6px;border:3px solid rgba(200,40,40,.7);color:rgba(200,40,40,.7);border-radius:50%;width:104px;height:104px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:15px;transform:rotate(12deg)}''')

# 11 business cards on a marble table (one face up, one face down)
page('ph_doc_card','marble',0,'''
<div class="obj back"><span>青石</span></div>
<div class="obj card"><div class="lg">▲ 青石室内设计</div>
<div class="nm">林晓舟</div><div class="tt">首席设计师</div>
<div class="ct">📱 138 0000 4521<br>✉ linxz@qingshi.example<br>📍 成都市 武侯区 玉林南路 18 号 3 楼</div></div>''','''
body{display:block}
.card{position:absolute;left:470px;top:400px;width:540px;height:320px;background:#fffdf8;padding:34px 40px;color:#2b2b2b;transform:rotate(-9deg)}
.lg{font-size:18px;color:#7a6a52;letter-spacing:3px}.nm{font-size:42px;font-weight:600;margin-top:46px;letter-spacing:10px}.tt{font-size:17px;color:#7a6a52;margin-top:2px}
.ct{position:absolute;right:36px;bottom:28px;font-size:15px;line-height:1.75;text-align:right;color:#444}
.back{position:absolute;left:300px;top:250px;width:540px;height:320px;background:#2f3e3a;transform:rotate(14deg);display:flex;align-items:center;justify-content:center;color:#c9b88a;font-size:44px;letter-spacing:16px}''')
print('ok')
